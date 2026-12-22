from dataclasses import replace
import json
import math
import unittest
from xml.etree import ElementTree
import re

from wishield.acquisition.packet import decode, replay
from wishield.acquisition.synthetic import ACTIVITIES, frames, packets
from wishield.signal_processing.filters import features, hampel, normalize, smooth, windows
from wishield.signal_processing.pipeline import Config, analyze, contiguous, polar
from wishield.signal_processing.spectral import fft, stft
from wishield.visualize import gallery


class Acquisition(unittest.TestCase):
    def setUp(self):
        self.row = next(frames(bins=2))
        self.packet = decode(self.row)

    def test_metadata(self):
        p = replace(self.packet, subcarriers=(-1, 1), rssi_dbm=-65.5, channel=6,
                    bandwidth_mhz=20, agc_gain=3, fft_gain=-1, device_id="unit-a")
        self.assertEqual(p.subcarriers, (-1, 1))
        self.assertEqual(p.rssi_dbm, -65.5)
        self.assertEqual(p.samples[0], complex(*self.row["iq"][0]))

    def test_invalid_packet(self):
        for key, value in [("sequence", True), ("timestamp_us", -1), ("rate_hz", 0),
                           ("samples", (1j, complex(math.nan))), ("activity", ""),
                           ("link_id", " "), ("device_id", None), ("rssi_dbm", math.inf),
                           ("channel", -2), ("subcarriers", (1, 1)), ("samples", ())]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                replace(self.packet, **{key: value})

    def test_invalid_records(self):
        for key, value in [("valid", False), ("seed", None), ("length_bytes", 2), ("iq", None),
                           ("iq", [[128, 0], [0, 1]]), ("iq", [[1], [1, 2]]),
                           ("source", "hardware"), ("schema", "other"), ("subcarriers", [0])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                decode({**self.row, key: value})

    def test_replay_errors(self):
        for bad in ("", "null", "{", "{}", "[]"):
            with self.assertRaisesRegex(ValueError, "line 2"):
                list(replay([json.dumps(self.row), bad]))

    def test_legacy_replay(self):
        old = {k: v for k, v in self.row.items() if k not in ("activity", "device_id", "subcarriers")}
        self.assertEqual(list(replay([json.dumps(old)])), [self.packet])

    def test_missing_and_mixed(self):
        a, b, c = packets(count=3)
        for seq in ([], [a, None], [a, c], [a, a], [a, replace(b, timestamp_us=1)],
                    [a, replace(b, device_id="other")], [a, replace(b, source="hardware")]):
            with self.assertRaises(ValueError):
                contiguous(seq)

    def test_patterns(self):
        signatures = set()
        for name in ACTIVITIES:
            opts = dict(count=64, bins=2, rate_hz=64, seed=3, activity=name)
            records = list(packets(**opts))
            self.assertEqual(records, list(packets(**opts)))
            self.assertTrue(all(p.source == "simulated" and p.activity == name for p in records))
            signatures.add(tuple(p.samples for p in records))
        self.assertEqual(len(signatures), 8)
        with self.assertRaises(ValueError):
            next(frames(activity="unknown"))


class Processing(unittest.TestCase):
    def test_polar(self):
        p = replace(next(packets(bins=3)), samples=(3+4j, -1j, 0j))
        magnitude, phase = polar(p)
        self.assertEqual(magnitude, [5, 1, 0])
        self.assertEqual(phase, [math.atan2(4, 3), -math.pi/2, None])

    def test_hampel(self):
        self.assertEqual(hampel([1, 1, 1, 90, 1, 1, 1]), [1]*7)
        self.assertEqual(hampel([1, 2, 3, 4, 5]), [1, 2, 3, 4, 5])

    def test_smoothing(self):
        self.assertEqual(smooth([0, 3, 0], 3), [1.5, 1, 1.5])
        self.assertEqual(smooth([1, 4], 1), [1, 4])

    def test_normalization(self):
        self.assertEqual(normalize([4, 4]), [0, 0])
        self.assertEqual(normalize([1, 3]), [-1, 1])

    def test_features(self):
        stats = features([-2, 0, 2])
        self.assertEqual(stats["median"], 0)
        self.assertEqual(stats["mean"], 0)
        self.assertEqual(stats["peak_to_peak"], 4)
        self.assertAlmostEqual(stats["rms"], math.sqrt(8/3))
        self.assertAlmostEqual(stats["std"], math.sqrt(8/3))

    def test_segmentation(self):
        self.assertEqual(list(windows(range(6), 3, 2)), [(0, [0, 1, 2]), (2, [2, 3, 4])])
        self.assertEqual(list(windows([1], 3, 1)), [])

    def test_missing_data(self):
        for func in (hampel, smooth, normalize, features):
            for x in ([], [None], [math.nan], [math.inf]):
                with self.subTest(func=func, x=x), self.assertRaises(ValueError):
                    func(x)

    def test_invalid_options(self):
        for func in (lambda: smooth([0], 2), lambda: hampel([0], 0),
                     lambda: list(windows([1], 1, 0)), lambda: fft([1]*3, 3),
                     lambda: stft([1], 10), lambda: fft([1, 2], 0)):
            with self.assertRaises(ValueError):
                func()

    def test_fft_scale(self):
        self.assertEqual(fft([3]*4, 4)[0], (0, 3))
        self.assertEqual(fft([2, -2]*4, 8)[-1], (4, 2))
        tone = [3*math.sin(math.tau*7*i/64) for i in range(64)]
        freq, amp = max(fft(tone, 64), key=lambda pair: pair[1])
        self.assertEqual(freq, 7)
        self.assertAlmostEqual(amp, 3)

    def test_stft_localizes_change(self):
        x = [10 + math.cos(math.tau*f*i/64) for f in (4, 12) for i in range(64)]
        slices = stft(x, 64, 64, 64)
        self.assertEqual([t for t, _ in slices], [31.5/64, 95.5/64])
        for (_, spectrum), expected in zip(slices, (4, 12)):
            freq, amp = max(spectrum, key=lambda pair: pair[1])
            self.assertEqual(freq, expected)
            self.assertAlmostEqual(amp, 1)

    def test_pipeline(self):
        cfg = Config(width=3, size=16, hop=8)
        result = analyze(packets(count=32, bins=3, activity="walking"), cfg)
        self.assertEqual(len(result.filtered), 3)
        self.assertEqual(len(result.normalized[0]), 32)
        self.assertEqual([i for i, _ in result.statistics[1]], [0, 8, 16])
        self.assertEqual(len(result.spectrogram(1, cfg)), 3)

    def test_gallery(self):
        page = gallery()
        self.assertIn("SIMULATED DATA ONLY", page)
        charts = re.findall(r"<svg.*?</svg>", page, re.S)
        self.assertEqual(len(charts), 40)
        for chart in charts:
            ElementTree.fromstring(chart)
        for name in ACTIVITIES:
            self.assertIn(f'id="{name}"', page)
        self.assertNotIn("<script", page)
