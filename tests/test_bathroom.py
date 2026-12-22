"""Only simulated recordings and controlled scores."""
from pathlib import Path
from statistics import fmean
import unittest

from wishield.bathroom.dsp import METHODS, analyze, filter_window
from wishield.bathroom.monitor import Confirmation, Mode, replay
from wishield.bathroom.simulation import EFFECTS, scenario
from wishield.calibration.engine import Engine
from wishield.calibration.evaluate import fixture
from wishield.calibration.profile import Link, ROOMS
from wishield.ml.data import validate
from wishield.ml.events import infer
from wishield.ml.run import restore


def empty(_):
    return [1]+[0]*7


class Bathroom(unittest.TestCase):
    def setUp(self):
        self.link = Link("test","washroom","stim","fixture","synthetic-01")
        self.engine = Engine(self.link)
        self.profile = self.engine.calibrate(fixture(self.link,620000),vacant=True)
        self.row = scenario(self.link,"fall_like","shower",630024)

    def test_simulation(self):
        for effect in EFFECTS:
            row = scenario(self.link,"walking",effect,777)
            self.assertEqual(row["source"], "simulated")
            self.assertEqual(row["simulation"]["effect"], effect)
            self.assertEqual(row,scenario(self.link,"walking",effect,777))

    def test_spectral(self):
        def stats(effect):
            return analyze(validate(scenario(self.link,"empty_room",effect,901))[:64])
        self.assertGreater(stats("fan")["likelihood"],stats("clean")["likelihood"])
        self.assertGreater(stats("fan")["high"],.8)

    def test_filters(self):
        x = validate(self.row)[96:160]
        for method in METHODS:
            y = filter_window(x,method,.8,self.profile.reliability)
            self.assertEqual((len(y),len(y[0])),(64,4))
            self.assertNotEqual(y,x)
        self.assertEqual(filter_window(x,"adaptive",0,(1,)*4),x)

    def test_pca_failure(self):
        x = validate(self.row)[96:160]
        y = filter_window(x,"pca",1,self.profile.reliability)
        self.assertLess(analyze(y)["rapid"],analyze(x)["rapid"]/4)

    def test_compatibility(self):
        with self.assertRaises(ValueError):
            Mode(method="unknown")
        for kind in ROOMS:
            link = Link("test",kind,"stim","fixture","synthetic-01")
            engine = Engine(link)
            engine.calibrate(fixture(link,620000),vacant=True)
            r = replay(scenario(link,"walking","tap",13),empty,engine)
            self.assertEqual(len(r["timeline"]),13)
            self.assertFalse(r["events"])

    def test_gap(self):
        for effect in ("loss","unstable"):
            r = replay(scenario(self.link,"walking",effect,91),empty,self.engine)
            self.assertEqual(r["state"],"monitoring_degraded")
            self.assertTrue(r["review"])

    def test_corruption(self):
        self.row["frames"][4][2][0][0] = float("nan")
        for row in (self.row,{},dict(self.row,frames=[])):
            self.assertEqual(replay(row,empty,self.engine)["state"],"monitoring_degraded")

    def test_weak_and_disconnect(self):
        row = scenario(self.link,"empty_room","clean",44)
        r = replay(dict(row,min_rssi=-97),empty,self.engine)
        self.assertTrue(r["review"])
        self.assertTrue(replay(row,empty,self.engine,now_us=10_000_000)["disconnected"])

    def test_unavailable_profile(self):
        r = replay(self.row,empty,Engine(self.link))
        self.assertTrue(r["recalibrate"] and r["review"])

    def test_confirmation(self):
        stats = dict(likelihood=.9,rapid=30,short=24,quality=1)
        raw = dict(state="monitoring",label="walking")
        c = Confirmation(Mode())
        states = [c.update(i*320000,.9,stats,raw,raw) for i in range(8)]
        self.assertEqual(states[0],"suspected_fall")
        self.assertEqual(states.count("temporally_confirmed_potential_fall"),1)
        self.assertEqual(states[3],"temporally_confirmed_potential_fall")

    def test_ambiguity(self):
        uncertain = lambda _: [.125]*8
        r = replay(self.row,uncertain,self.engine)
        self.assertTrue(r["review"])
        self.assertFalse(r["events"])
        self.assertEqual(r["state"],"uncertain_activity")

    def test_models(self):
        for name in ("cnn","forest"):
            path = Path("backend/demo")/(name+".json")
            if not path.exists():
                self.skipTest("Phase 4 checkpoints required")
            predict = restore(path)
            r = replay(self.row,predict,self.engine)
            self.assertEqual([w["raw"]["state"] for w in r["timeline"]],
                             [w["state"] for w in infer(self.row,predict)])
            self.assertIs(self.profile,self.engine.profile)
            if name == "cnn":
                self.assertTrue(r["events"])
                self.assertTrue(replay(scenario(self.link,"fall_like","tap",630014),
                                       predict,self.engine)["events"])

    def test_raw_confirmation_survives_pca(self):
        row = scenario(self.link,"fall_like","clean",630004)
        scores = lambda _: [0]*5+[1,0,0]
        r = replay(row,scores,self.engine,mode=Mode(method="pca"))
        self.assertTrue(any("event" in w["raw"] for w in r["timeline"]))
        self.assertTrue(r["events"] and r["review"])
