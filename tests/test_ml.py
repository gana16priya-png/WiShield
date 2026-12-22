from copy import deepcopy
import math
import unittest

from wishield.ml import cnn, forest
from wishield.ml.data import FALL, fixtures, split, validate, vector
from wishield.ml.events import Detector, Policy, infer
from wishield.ml.run import metrics


def score(index):
    return [float(k == index) for k in range(8)]


QUIET = [63, 65]*32
PULSE = QUIET[:24]+[102]*8+QUIET[32:]


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(fixtures(groups=5))
        cls.folds = split(cls.rows, 17)

    def test_groups_and_windows(self):
        ids = {}
        for fold, items in self.folds.items():
            for s in items:
                self.assertEqual(ids.setdefault(s.session, fold), fold)
                self.assertEqual(len(s.x), 64)
        self.assertEqual(len(ids), 40)
        self.assertEqual(sum(map(len, self.folds.values())), 120)
        self.assertEqual(split(self.rows, 17), self.folds)

    def test_shared_identity_connects_groups(self):
        for key in ("participant_id", "room_id", "session_id"):
            rows = deepcopy(self.rows[:24])
            rows[0][key] = rows[8][key]
            with self.assertRaisesRegex(ValueError, "disjoint"):
                split(rows, 17)

    def test_duplicate_window(self):
        rows = deepcopy(self.rows[:24])
        rows[0]["frames"] = rows[8]["frames"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            split(rows, 17)

    def test_invalid_metadata(self):
        for key, value in (("label", "fall"), ("room_id", ""), ("source", "test"),
                           ("participant_id", None), ("rate_hz", 0), ("frames", [])):
            with self.assertRaises(ValueError):
                validate({**self.rows[0], key: value})

    def test_signal_faults(self):
        for issue in ("nan", "gap", "clock", "flat", "shape", "clipped"):
            row = deepcopy(self.rows[0])
            frames = row["frames"]
            if issue == "nan":
                frames[0][2][0][1] = math.nan
            elif issue == "gap":
                frames.pop(40)
            elif issue == "clock":
                frames[20][1] -= 6000
            elif issue == "shape":
                frames[10][2].pop()
            else:
                for f in frames:
                    f[2][0] = [0, 0] if issue == "flat" else [127, f[2][0][1]]
            with self.subTest(issue=issue):
                self.assertEqual(infer(row, None)[0]["state"], "degraded")

    def test_mixed_provenance(self):
        with self.assertRaisesRegex(ValueError, "provenance"):
            split(self.rows[:-1]+[{**self.rows[-1], "source": "hardware"}], 17)

    def test_model_replay(self):
        train, valid = self.folds["train"], self.folds["validation"]
        x = valid[0].x
        self.assertEqual(len(vector(x)), 12)
        rf = forest.train(train, 11, trees=3)
        self.assertEqual(rf, forest.train(train, 11, trees=3))
        self.assertAlmostEqual(sum(forest.predict(rf, x)), 1)
        saved = []
        for _ in range(2):
            cnn.train(train, valid, 11, lambda w, e: saved.append(deepcopy(w)),
                      filters=2, epochs=1)
        self.assertEqual(saved[0], saved[1])
        self.assertAlmostEqual(sum(cnn.predict(saved[0], x)), 1)
        self.assertEqual(len(infer(self.rows[0], lambda z: cnn.predict(saved[0], z))), 3)

    def test_gradient(self):
        x = cnn.patches(self.folds["train"][0].x)
        weights = [[[0.01]*20+[2.0]], [[0.1*i]*4+[0.0] for i in range(8)]]
        grad = cnn.zeros(weights)
        cnn.accumulate(weights, x, 4, grad)
        for layer, unit, param in ((0, 0, 2), (1, 3, 0)):
            row = weights[layer][unit]
            original = row[param]
            row[param] = original+1e-6
            hi = cnn.loss(weights, [(x, 4)])
            row[param] = original-1e-6
            lo = cnn.loss(weights, [(x, 4)])
            row[param] = original
            self.assertAlmostEqual((hi-lo)/2e-6, grad[layer][unit][param], places=5)

    def test_metrics(self):
        pred = list(range(8))
        pred[0], pred[FALL] = FALL, 0
        result = metrics(list(range(8)), pred)
        self.assertEqual((result["fp"], result["fn"]), (1, 1))
        self.assertEqual(result["accuracy"], 0.75)
        self.assertAlmostEqual(result["specificity"], 6/7)


class EventTests(unittest.TestCase):
    def test_confirmation_and_cooldown(self):
        engine = Detector()
        steps = [engine.update(i*320000, score(FALL), PULSE if i % 4 == 0 else QUIET)
                 for i in range(8)]
        self.assertEqual(steps[0]["state"], "pending")
        self.assertEqual(steps[3]["action"], "review_only")
        self.assertEqual(sum("event" in step for step in steps), 1)
        self.assertEqual(steps[4]["state"], "cooldown")

    def test_lying_and_uncertainty(self):
        engine = Detector()
        self.assertEqual(engine.update(0, score(4), PULSE)["state"], "monitoring")
        self.assertEqual(engine.update(320000, [1/8]*8, PULSE)["label"], "unknown")
        self.assertEqual(engine.update(640000, score(FALL), QUIET)["state"], "monitoring")

    def test_gap_cancels_pending(self):
        engine = Detector()
        engine.update(0, score(FALL), PULSE)
        self.assertEqual(engine.update(640000, score(4), QUIET)["state"], "degraded")
        self.assertIsNone(engine.trigger)
        self.assertEqual(engine.update(960000, score(FALL), [1]*64)["state"], "degraded")

    def test_expiry(self):
        engine = Detector(Policy(expiry_us=500000))
        engine.update(0, score(FALL), PULSE)
        engine.update(320000, score(4), QUIET)
        self.assertEqual(engine.update(640000, score(4), QUIET)["state"], "monitoring")
