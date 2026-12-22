"""Synthetic and mocked offline calibration tests."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from wishield.calibration.engine import Engine, VALID, REQUIRED, RECAL, POOR
from wishield.calibration.evaluate import fixture, rooms, prepare, evaluate
from wishield.calibration.profile import Profile, Settings
from wishield.ml.data import validate
from wishield.ml.events import infer
from wishield.ml.run import restore


def empty(_):
    return [1]+[0]*7


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.link, self.quiet, self.clips = next(rooms())
        self.engine = Engine(self.link)
        self.p = self.engine.calibrate(self.quiet, vacant=True)

    def batch(self, seed=900, offset=0):
        return fixture(self.link, seed, offset-8)

    def test_baseline(self):
        self.assertTrue(all(53 < v < 59 for v in self.p.center))
        self.assertTrue(all(1 < v < 6 for v in self.p.variance))
        self.assertGreater(self.p.quality, .7)
        x = validate(self.quiet)
        self.assertIs(self.p.transform(x, "fixed"), x)
        self.assertAlmostEqual(self.p.transform([self.p.center])[0][0], 64)

    def test_unreliable_carrier(self):
        row = self.batch()
        for i, (_, _, pairs) in enumerate(row["frames"]):
            pairs[0] = [40+30*(i%2), 0]
        p = self.engine.calibrate(row, vacant=True)
        self.assertEqual(p.reliability[0], 0)
        self.assertEqual(p.transform(validate(row))[0][0], 64)

    def test_quality_and_config(self):
        with self.assertRaises(ValueError):
            Settings(alpha=1.1)
        e = Engine(self.link, Settings(seconds=6))
        self.assertEqual(e.process(self.quiet, empty)["state"], REQUIRED)
        with self.assertRaises(ValueError):
            e.calibrate(self.quiet, vacant=True)
        for field, value in (("min_rssi", -90), ("packet_loss", .01)):
            r = self.engine.process(dict(self.quiet, **{field:value}), empty)
            self.assertEqual(r["state"], POOR)
            self.assertFalse(r["updated"])

    def test_persistence_rollback(self):
        with TemporaryDirectory() as folder:
            path = self.p.save(Path(folder))
            with self.assertRaises(FileExistsError):
                self.p.save(Path(folder))
            with self.assertRaises(ValueError):
                Profile.load(path, replace(self.link, tx="different"))
            self.engine.process(self.batch(), empty, vacant=True)
            self.engine.restore(Profile.load(path, self.link))
            self.assertEqual(self.engine.profile, self.p)
            self.assertEqual(self.engine.version, 2)
            path.write_text(path.read_text().replace("stim", "bad"))
            with self.assertRaises(ValueError):
                Profile.load(path, self.link)

    def test_contamination(self):
        for row, vacant in [(self.batch(), False),
                            (fixture(self.link, 201, -8, "walking"), True),
                            (fixture(self.link, 202, -8, "fall_like"), True)]:
            with self.assertRaises(ValueError):
                self.engine.calibrate(row, vacant=vacant)
            self.assertIs(self.p, self.engine.profile)

    def test_noise_and_replay(self):
        row = self.batch()
        r = self.engine.process(row, empty, vacant=True)
        self.assertTrue(r["updated"])
        self.assertEqual(r["state"], VALID)
        self.assertNotEqual(self.engine.profile.noise, self.p.noise)
        self.assertEqual(self.engine.profile.version, 2)
        self.assertFalse(self.engine.process(row, empty, vacant=True)["updated"])

    def test_freeze(self):
        for i, flag in enumerate(("emergency", "suspected", "uncertain")):
            r = self.engine.process(self.batch(901+i), empty, vacant=True, **{flag:True})
            self.assertFalse(r["updated"])
        for i in (1, 5, 7):
            r = self.engine.process(self.batch(910+i), lambda _: [int(j == i) for j in range(8)],
                                    vacant=True)
            self.assertFalse(r["updated"])
        self.assertIs(self.p, self.engine.profile)

    def test_drift_latch(self):
        for i in range(3):
            self.engine.process(self.batch(910+i, 6), empty)
        self.assertTrue(self.engine.latched)
        self.assertEqual(self.engine.process(self.batch(), empty)["state"], RECAL)

    def test_step_and_transient(self):
        row = self.batch()
        row["frames"][99][2] = [[90, 0]]*4
        self.assertEqual(self.engine.process(row, empty)["reason"], "sudden_disturbance")
        self.assertFalse(self.engine.latched)
        self.assertEqual(self.engine.process(self.batch(910, 14), empty)["state"], RECAL)
        self.assertTrue(self.engine.latched)

    def test_gap_and_corruption(self):
        row = self.batch()
        row["frames"].pop(30)
        r = self.engine.process(row, empty, vacant=True)
        self.assertAlmostEqual(r["loss"], 1/240)
        for bad in (row, {}, dict(row, frames=[]), self.batch()):
            if bad.get("frames") and len(bad["frames"]) == 240:
                bad["frames"][1][2][2][0] = float("nan")
            r = self.engine.process(bad, empty, vacant=True)
            self.assertEqual(r["state"], POOR)
            self.assertTrue(r["review"])
            self.assertFalse(r["updated"])

    def test_raw_event_preserved(self):
        row = fixture(self.link, 303, -8, "fall_like", 256)
        scores = lambda _: [0]*5+[1, 0, 0]
        r = self.engine.process(row, scores, vacant=True)
        self.assertEqual(r["raw"], infer(row, scores))
        self.assertTrue(any("event" in item for item in r["raw"]))
        self.assertTrue(r["review"])
        self.assertFalse(r["updated"])

    def test_saved_models(self):
        paths = [Path("backend/demo")/f"{kind}.json" for kind in ("forest", "cnn")]
        if not all(p.is_file() for p in paths):
            self.skipTest("generate Phase 4 checkpoints first")
        for path in paths:
            predict = restore(path)
            row = fixture(self.link, 303, -8, "fall_like", 256)
            r = self.engine.process(row, predict)
            self.assertEqual(r["raw"], infer(row, predict))
            self.assertEqual(len(r["adaptive"]), len(r["raw"]))
            self.assertTrue(r["review"])

    def test_fold_guards(self):
        groups = list(rooms())[:3]
        for field in ("participant_id", "session_id", "frames"):
            changed = deepcopy(groups)
            changed[1][2][0][field] = groups[0][2][0][field]
            with self.assertRaises(ValueError):
                prepare(changed)

    def test_cross_room(self):
        data = prepare(list(rooms())[:3])
        for result in evaluate(data).values():
            self.assertEqual(set(result["folds"]), set(data))
            self.assertEqual(sum(map(sum, result["matrix"])), 72)
