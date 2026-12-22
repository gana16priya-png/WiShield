"""Convert original v1 CNN weights using the LiteRT schema. Run from WiShield."""
import json
from pathlib import Path
import sys
from statistics import median
from time import perf_counter_ns

sys.path.insert(0,str(Path(".venv/edge").resolve()))
import flatbuffers
import numpy as np
from ai_edge_litert import schema_py_generated as s
from ai_edge_litert.interpreter import Interpreter
from ..ml import cnn, forest
from ..ml.data import load, split, LABELS
from ..ml.run import metrics, PREPROCESS

ROOT=Path("runs/phase4")
OUT=Path("runs/phase9")


def obj(cls,**fields):
    value=cls()
    for k,v in fields.items():
        assert hasattr(value,k),k
        setattr(value,k,v)
    return value


def quantize(weights,train):
    conv,head=[np.asarray(w) for w in weights]
    sx=max(abs((a-64)/16) for sample in train for row in sample.x for a in row)/127
    peaks=np.array([cnn.forward(weights,cnn.patches(sample.x))[1] for sample in train])
    sp=peaks.max()/127
    sl=np.max(np.abs(peaks@head[:,:-1].T+head[:,-1]))/127
    def layer(matrix,scale):
        sw=np.abs(matrix[:,:-1]).max()/127
        return (np.rint(matrix[:,:-1]/sw).astype('i1'),
                np.rint(matrix[:,-1]/(scale*sw)).astype('<i4'),sw)
    return sx,sp,sl,layer(conv,sx),layer(head,sp)


def convert(weights,q=None,half=False):
    """NHWC 1x1x64x4, valid convolution, unequal temporal maxima and dense head."""
    tensors,ops,codes,buffers=[],[],[],[s.BufferT()]
    def tensor(shape,dtype=s.TensorType.FLOAT32,data=None,scale=None,zero=0):
        if data is not None:
            buffers.append(obj(s.BufferT,data=np.asarray(data).tobytes()))
        quant=None if scale is None else obj(s.QuantizationParametersT,scale=[float(scale)],zeroPoint=[zero])
        tensors.append(obj(s.TensorT,shape=shape,type=dtype,buffer=0 if data is None else len(buffers)-1,
                           name='v'+str(len(tensors)),quantization=quant))
        return len(tensors)-1
    def ints(values):
        return tensor([len(values)],s.TensorType.INT32,np.asarray(values,dtype='<i4'))
    def op(name,inputs,outputs,options=None,version=1):
        code=getattr(s.BuiltinOperator,name)
        codes.append(obj(s.OperatorCodeT,builtinCode=code,deprecatedBuiltinCode=code,version=version))
        opt=getattr(s.BuiltinOptions,type(options).__name__[:-1]) if options else 0
        ops.append(obj(s.OperatorT,opcodeIndex=len(codes)-1,inputs=inputs,outputs=outputs,
                       builtinOptionsType=opt,builtinOptions=options))
    dtype=s.TensorType.INT8 if q else s.TensorType.FLOAT32
    def constant(shape,kind,values,scale):
        if not half:
            return tensor(shape,kind,values,scale)
        if q:
            raise ValueError("choose a single storage precision")
        packed=tensor(shape,s.TensorType.FLOAT16,values.astype('<f2'))
        decoded=tensor(shape,s.TensorType.FLOAT32)
        op('DEQUANTIZE',[packed],[decoded],version=3)
        return decoded
    if q:
        sx,sp,sl,(k,b,sk),(h,c,sh)=q
    else:
        sx=sp=sl=sk=sh=None
        k,b,h,c=[np.asarray(m,dtype='<f4') for layer in weights for m in
                 ([r[:-1] for r in layer],[r[-1] for r in layer])]
    bias=s.TensorType.INT32 if q else dtype
    x=tensor([1,1,64,4],dtype,scale=sx)
    conv=tensor([1,1,30,8],dtype,scale=sp)
    op('CONV_2D',[x,constant([8,1,5,4],dtype,k,sk),constant([8],bias,b,sx*sk if q else None)],
       [conv],obj(s.Conv2DOptionsT,padding=s.Padding.VALID,strideH=1,strideW=2,
                  fusedActivationFunction=s.ActivationFunctionType.RELU),3 if q else 1)
    lengths=[7,8,7,8]
    parts=[tensor([1,1,n,8],dtype,scale=sp) for n in lengths]
    op('SPLIT_V',[conv,ints(lengths),ints([2])],parts,obj(s.SplitVOptionsT,numSplits=4))
    pools=[]
    for part in parts:
        pools.append(tensor([1,8],dtype,scale=sp))
        op('REDUCE_MAX',[part,ints([1,2])],[pools[-1]],s.ReducerOptionsT(),2 if q else 1)
    joined=tensor([1,32],dtype,scale=sp)
    op('CONCATENATION',pools,[joined],obj(s.ConcatenationOptionsT,axis=1),2 if q else 1)
    logits=tensor([1,8],dtype,scale=sl)
    h=h.reshape(8,8,4).transpose(0,2,1).copy()
    op('FULLY_CONNECTED',[joined,constant([8,32],dtype,h,sh),constant([8],bias,c,sp*sh if q else None)],
       [logits],s.FullyConnectedOptionsT(),4 if q else 1)
    y=tensor([1,8],dtype,scale=1/256 if q else None,zero=-128 if q else 0)
    op('SOFTMAX',[logits],[y],obj(s.SoftmaxOptionsT,beta=1.),2 if q else 1)
    graph=obj(s.SubGraphT,tensors=tensors,inputs=[x],outputs=[y],operators=ops,name='wishield')
    model=obj(s.ModelT,version=3,operatorCodes=codes,subgraphs=[graph],buffers=buffers)
    builder=flatbuffers.Builder(4096)
    builder.Finish(model.Pack(builder),file_identifier=b'TFL3')
    return bytes(builder.Output())


def interpreter(blob):
    runtime=Interpreter(model_content=blob,num_threads=1)
    runtime.allocate_tensors()
    x=runtime.get_input_details()[0]
    y=runtime.get_output_details()[0]
    def predict(clip):
        a=(np.asarray(clip,dtype='f4').reshape(1,1,64,4)-64)/16
        if x['dtype']==np.int8:
            a=np.rint(a/x['quantization'][0]).clip(-127,127).astype('i1')
        runtime.set_tensor(x['index'],a)
        runtime.invoke()
        out=runtime.get_tensor(y['index'])[0]
        return ((out.astype(float)+128)/256 if out.dtype==np.int8 else out).tolist()
    return predict


def header(q):
    sx,sp,sl,(k,b,sk),(h,c,sh)=q
    lines=['#pragma once','#include <stdint.h>','#define WS_MODEL_VERSION 901']
    for name,v in [('SX',sx),('POOL_GAIN',sx*sk/sp),('LOGIT_GAIN',sp*sh)]:
        lines.append(f'#define WS_{name} {v:.10e}f')
    for name,v in [('kernels',k),('bias',b),('head',h),('offsets',c)]:
        values=','.join(map(str,v.flatten()))
        lines.append(f'static const int{v.itemsize*8}_t ws_{name}[] = '+ '{'+values+'};')
    return '\n'.join(lines)+'\n'


def benchmark():
    OUT.mkdir(exist_ok=True)
    folds=split(load(ROOT/'synthetic.jsonl'),17)
    model=json.loads((ROOT/'cnn.json').read_text())
    if (model['kind']!='cnn' or model['source']!='simulated' or
            model['labels']!=list(LABELS) or model['preprocess']!=PREPROCESS):
        raise ValueError("unexpected CNN contract")
    if any(v['source']!='simulated' for v in load(ROOT/'synthetic.jsonl')):
        raise ValueError("synthetic calibration only")
    recorded=json.loads((ROOT/'metrics.json').read_text())['sessions']
    for group,samples in folds.items():
        if {v.session for v in samples}!=set(recorded[group]):
            raise ValueError("split mismatch")
    weights=model['weights']
    trees=json.loads((ROOT/'forest.json').read_text())['weights']
    q=quantize(weights,folds['train'])
    Path('firmware/receiver/main/model.h').write_text(header(q))
    results={}
    def run(name,predict,size,count):
        guesses,times=[],[]
        for sample in folds['test']:
            start=perf_counter_ns()
            scores=predict(sample.x)
            times.append((perf_counter_ns()-start)/1e6)
            guesses.append(scores.index(max(scores)))
        result=metrics([v.label for v in folds['test']],guesses)
        result.update(bytes=size,parameters=count,median_ms=median(times))
        results[name]=result
        print(name,size,count,result['accuracy'],result['fn'],result['median_ms'])
    def count(t):
        return 1+count(t[2])+count(t[3]) if len(t)==4 else 1
    nodes=sum(map(count,trees))
    run('forest',lambda x:forest.predict(trees,x),(ROOT/'forest.json').stat().st_size,nodes)
    run('cnn',lambda x:cnn.predict(weights,x),(ROOT/'cnn.json').stat().st_size,432)
    half=[np.asarray(layer,dtype='f2').astype(float).tolist() for layer in weights]
    run('fp16_storage',lambda x:cnn.predict(half,x),864,432)
    # Prune two low L1 filters with corresponding dense columns.
    keep=sorted(sorted(range(8),key=lambda j:sum(map(abs,weights[0][j][:-1])))[2:])
    pruned=[[weights[0][j] for j in keep],[[r[4*j+i] for j in keep for i in range(4)]+[r[-1]] for r in weights[1]]]
    run('six_filters',lambda x:cnn.predict(pruned,x),326*4,326)
    def reduced(x):
        patches=[[sum(row)/4 for row in x[i:i+5]] for i in range(0,60,2)]
        return cnn.forward(reduced_weights,[[(a-64)/16 for a in row] for row in patches])[0]
    reduced_weights=[[[sum(r[i:i+4]) for i in range(0,20,4)]+[r[-1]] for r in weights[0]],weights[1]]
    run('one_channel',reduced,312*4,312)
    for name,quant in [('float32',None),('float16',None),('int8',q)]:
        blob=convert(weights,quant,half=name=='float16')
        (OUT/(name+'.tflite')).write_bytes(blob)
        run(name,interpreter(blob),len(blob),432)
    (OUT/'metrics.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    benchmark()
