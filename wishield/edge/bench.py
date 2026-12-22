"""Run the target C sources as a Windows DLL against held-out synthetic recordings."""
import ctypes as c
import json
from statistics import median
from time import perf_counter_ns

from .export import ROOT, OUT, interpreter, load, split, metrics
from ..ml.run import restore

Float=c.c_float


class Profile(c.Structure):
    _fields_=[(k,c.c_uint32) for k in ("version","link","channel")]+[
        (k,Float*4) for k in ("center","noise","weight")]


def library():
    lib=c.CDLL(str((OUT/"edge.dll").resolve()))
    lib.ws_predict.argtypes=[c.POINTER(Float),c.c_size_t,c.POINTER(Float)]
    lib.ws_predict.restype=c.c_bool
    lib.ws_prepare.argtypes=[c.POINTER(c.c_int8),c.c_size_t,c.POINTER(Profile),c.POINTER(Float)]
    lib.ws_prepare.restype=c.c_bool
    if lib.ws_version()!=901:
        raise ValueError("incompatible model")
    return lib


def evaluate():
    lib=library()
    ref=restore(ROOT/"cnn.json")
    fp=interpreter((OUT/"float32.tflite").read_bytes())
    quant=interpreter((OUT/"int8.tflite").read_bytes())
    samples=split(load(ROOT/"synthetic.jsonl"),17)["test"]
    times,guesses,errors,float_errors,changes=[],[],[],[],0
    for sample in samples:
        data=(Float*256)(*(a for row in sample.x for a in row))
        out=(Float*8)()
        start=perf_counter_ns()
        if not lib.ws_predict(data,256,out):
            raise ValueError("rejected window")
        times.append((perf_counter_ns()-start)/1e6)
        guesses.append(list(out).index(max(out)))
        scores=quant(sample.x)
        changes+=int(guesses[-1]!=scores.index(max(scores)))
        errors.extend(abs(a-b) for a,b in zip(out,scores))
        float_errors.extend(abs(a-b) for a,b in zip(ref(sample.x),fp(sample.x)))
    report=metrics([v.label for v in samples],guesses)
    report.update(median_ms=median(times),bytes=400+16*4+3*4,parameters=432,
                  max_lite_error=max(errors),different_labels=changes,max_float_error=max(float_errors))
    print(report)
    (OUT/"portable.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    evaluate()
