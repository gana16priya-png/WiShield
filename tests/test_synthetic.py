import json
from pathlib import Path
import subprocess
import sys
import unittest

from wishield.acquisition.synthetic import frames


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-m", "wishield.acquisition.synthetic", *args],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=10, check=False,
    )


class SyntheticTests(unittest.TestCase):
    def test_seed_replay(self):
        first = list(frames(3, seed=42))
        self.assertEqual(first, list(frames(3, seed=42)))
        self.assertNotEqual(first[0]["iq"], next(frames(seed=43))["iq"])

    def test_clock_and_sequence(self):
        records = list(frames(4, rate_hz=3))
        self.assertEqual([f["sequence"] for f in records], [0, 1, 2, 3])
        self.assertEqual([f["timestamp_us"] for f in records],
                         [0, 333333, 666666, 1000000])

    def test_sample_bounds_and_size(self):
        for bins in (1, 32, 1024):
            frame = next(frames(bins=bins))
            self.assertEqual(len(frame["iq"]), bins)
            self.assertEqual(frame["length_bytes"], 2 * bins)
            for pair in frame["iq"]:
                self.assertEqual(len(pair), 2)
                self.assertTrue(all(type(v) is int and -128 <= v <= 127 for v in pair))

    def test_invalid_dimensions(self):
        for options in ({"count": 0}, {"bins": 0}, {"bins": 1025},
                        {"rate_hz": 0}, {"rate_hz": 1000001}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                next(frames(**options))

    def test_cli_labels_every_record(self):
        result = run_cli("--count", "3", "--bins", "4", "--seed", "7")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(rows, list(frames(3, bins=4, seed=7)))
        for row in rows:
            self.assertEqual(row["source"], "simulated")
            self.assertEqual(row["schema"], "wishield.synthetic.v1")
            self.assertIsNone(row["rssi_dbm"])

    def test_cli_rejects_invalid_rate(self):
        result = run_cli("--rate-hz", "0")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("rate_hz", result.stderr)
