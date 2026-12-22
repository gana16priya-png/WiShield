import ctypes as c
import json
from pathlib import Path
import subprocess
import unittest

from wishield.edge.protocol import decode
from wishield.acquisition.stream import SerialSource
from wishield.ml.run import demo_clip
from wishield.ml.data import validate


class Protocol(unittest.TestCase):
    line=b'WE1,100,3,901,64,1280000,3,5,0.95000,0.95000,345,56000,0,0,0,0\n'

    def test_mixed(self):
        source=SerialSource(lambda:None,simulated=True)
        self.assertIsNone(source.accept(self.line))
        self.assertEqual(source.edge["state"],3)
        self.assertEqual(source.segment,0)
        self.assertEqual(decode(self.line.replace(b',3,901',b',2,901'))['mode'],2)

    def test_incompatible(self):
        for bad in (self.line[:-1],self.line.replace(b'901',b'902'),self.line.replace(b'0.95000',b'nan')):
            with self.assertRaises(ValueError):
                decode(bad)

    def test_host_edge_hybrid_disconnect(self):
        from wishield.live import mock_stream
        from wishield.acquisition.serial_io import MockSerial
        frames=list(mock_stream(2,False))
        for script,count,reports in ((frames,2,0),([self.line],0,1),
                                     ([frames[0],self.line,frames[1]],2,1)):
            ports=iter([MockSerial([OSError("offline")]),MockSerial(script)])
            source=SerialSource(lambda:next(ports),simulated=True,sleep=lambda _:None)
            self.assertEqual(len(list(source)),count)
            self.assertEqual(source.counts["edge_reports"],reports)
            self.assertEqual(source.counts["disconnect"],1)


@unittest.skipUnless(Path('runs/phase9/edge.dll').exists(),'build edge fixture first')
class Portable(unittest.TestCase):
    def test_stream_and_outbox(self):
        data=' '.join(str(a) for r in validate(demo_clip()) for a in r)
        result=subprocess.run(['runs/phase9/fixture.exe'],input=data,text=True,check=True,capture_output=True)
        self.assertIn('events=1 windows=13',result.stdout)

    def test_shared_vectors(self):
        from wishield.edge.bench import library,Profile,Float
        from wishield.calibration.evaluate import rooms
        from wishield.calibration.engine import Engine
        link,quiet,_=next(rooms())
        p=Engine(link).calibrate(quiet,vacant=True)
        profile=Profile(1,1,6,*[(Float*4)(*a) for a in (p.center,p.noise,p.reliability)])
        lib=library()
        row=(Float*4)()
        source=demo_clip()
        for frame,expected in zip(source['frames'],p.transform(validate(source))):
            qi=(c.c_int8*8)(*(int(v) for pair in frame[2] for v in reversed(pair)))
            self.assertTrue(lib.ws_prepare(qi,8,c.byref(profile),row))
            self.assertLess(max(abs(x-y) for x,y in zip(row,expected)),.0001)
        profile.noise[0]=-1
        self.assertFalse(lib.ws_prepare(qi,8,c.byref(profile),row))
        self.assertFalse(lib.ws_prepare(qi,7,None,row))

    def test_lite(self):
        from wishield.edge.export import ROOT,OUT,load,split,quantize,convert,header,interpreter
        from wishield.edge.bench import library,Float
        train=split(load(ROOT/'synthetic.jsonl'),17)['train']
        w=json.loads((ROOT/'cnn.json').read_text())['weights']
        q=quantize(w,train)
        self.assertEqual(header(q),Path('firmware/receiver/main/model.h').read_text())
        blob=convert(w,q)
        self.assertEqual(blob,(OUT/'int8.tflite').read_bytes())
        clip=validate(demo_clip())[96:160]
        scores=interpreter(blob)(clip)
        values=(Float*256)(*(a for row in clip for a in row))
        out=(Float*8)()
        self.assertTrue(library().ws_predict(values,256,out))
        self.assertEqual(list(out).index(max(out)),scores.index(max(scores)))
        self.assertEqual(scores.index(max(scores)),5)
        for name,half in (("float16",True),("float32",False)):
            graph=convert(w,half=half)
            self.assertEqual(graph,(OUT/(name+".tflite")).read_bytes())
            prediction=interpreter(graph)(clip)
            self.assertEqual(prediction.index(max(prediction)),5)
