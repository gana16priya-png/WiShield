import ctypes
from dataclasses import replace
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from zlib import crc32

from wishield.acquisition.serial_io import MockSerial, WindowsSerial, _DCB
from wishield.acquisition.session import Session, replay_session
from wishield.acquisition.stream import SerialSource, aligned_window
from wishield.acquisition.wire import Framer, parse
from wishield.live import mock_stream
from wishield.signal_processing.pipeline import analyze


def change(line, index, value):
    parts = line.split(b",")[:-1]
    parts[index] = str(value).encode()
    body = b",".join(parts)
    return body + f",{crc32(body):08x}\n".encode()


def source(events, **options):
    return SerialSource(lambda: MockSerial(events), simulated=True, **options)


class WireTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = mock_stream(3, False)

    def test_fragments_and_crlf(self):
        framer = Framer()
        self.assertEqual(framer.feed(self.a[:100]), [])
        self.assertEqual(framer.feed(self.a[100:] + self.b), [self.a, self.b])
        p = parse(self.a[:-1] + b"\r\n", simulated=True).packet
        self.assertEqual(p.source, "simulated")
        self.assertEqual(p.subcarriers[0], 2)
        self.assertEqual(len(p.samples), 51)

    def test_truncation_and_overflow(self):
        src = source([b"x"*800, b"\n" + self.a + self.b[:27]])
        self.assertEqual(len(list(src)), 1)
        self.assertEqual(src.counts["truncated"], 1)
        self.assertEqual(src.counts["corrupt"], 1)

    def test_crc_and_bounds(self):
        for bad in [self.a[:-1], b"garbage\n", self.a.replace(b"WS1", b"WS2"),
                    change(self.a, 0, "other"), change(self.a, 1, 2**32),
                    change(self.a, 5, 0), change(self.a, 6, 12), change(self.a, 7, -129),
                    change(self.a, 8, 2), change(self.a, 9, 90), change(self.a, 10, "zz")]:
            with self.subTest(bad=bad[:35]), self.assertRaises(ValueError):
                parse(bad, simulated=True)

    def test_loss_duplicate_corrupt(self):
        src = source([self.a, self.a, self.b.replace(b"WS1", b"BAD"), self.c])
        self.assertEqual([p.sequence for p in src], [0, 2])
        for fault in ("corrupt", "duplicate_or_reordered", "sequence_missing"):
            self.assertEqual(src.counts[fault], 1)

    def test_timing_restart_and_configuration(self):
        src = source([self.a, change(self.b, 4, 0), change(self.c, 4, 99000),
                      change(self.a, 1, 43), change(change(self.b, 1, 43), 6, 8)])
        self.assertEqual(len(list(src)), 4)
        for reason in ("clock_regression", "timing_jump", "restart", "configuration"):
            self.assertEqual(src.counts[reason], 1)

    def test_reconnect_and_fragment_isolation(self):
        first = MockSerial([self.a, self.b[:5], OSError("unplug")])
        second = MockSerial([self.b, self.c])
        ports = iter([first, None, second])
        waits = []

        def open_port():
            port = next(ports)
            if port is None:
                raise OSError("missing")
            return port

        src = SerialSource(open_port, simulated=True, sleep=waits.append)
        self.assertEqual([p.sequence for p in src], [0, 1, 2])
        self.assertEqual(waits, [0.25, 0.5])
        self.assertEqual(src.counts["disconnect"], 1)
        self.assertEqual(src.counts["open_failed"], 1)
        self.assertTrue(first.closed and second.closed)

    def test_idle_timeout(self):
        ports = iter([MockSerial([b""]), MockSerial([self.a])])
        times = iter([0, 4, 5, 5, 5])
        src = SerialSource(lambda: next(ports), simulated=True, clock=lambda: next(times),
                           sleep=lambda delay: None)
        self.assertEqual(len(list(src)), 1)
        self.assertEqual(src.counts["idle"], 1)

    def test_session_round_trip_and_events(self):
        file = StringIO()
        src = source([self.a, b"bad\n", self.c], session=Session(file, True))
        expected = list(src)
        rows = file.getvalue().splitlines()
        self.assertEqual(json.loads(rows[0])["source"], "simulated")
        self.assertEqual(json.loads(rows[1])["wire"].encode(), self.a)
        data = list(replay_session(rows))
        self.assertEqual([r.packet for _, r in data], expected)
        self.assertNotEqual(data[0][0], data[1][0])
        rows[-1] = json.dumps({**json.loads(rows[-1]), "sequence": 111})
        with self.assertRaises(ValueError):
            list(replay_session(rows))

    def test_session_invalid_header_reports_line(self):
        for bad in ("", "null", "[]", "{}", "{"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, r"line 1:"):
                list(replay_session([bad]))
        with self.assertRaisesRegex(ValueError, r"line 1:"):
            list(replay_session([]))

    def test_session_invalid_frame_reports_line(self):
        file = StringIO()
        list(source([self.a], session=Session(file, True)))
        header, frame = file.getvalue().splitlines()
        row = json.loads(frame)
        for field in ("kind", "source", "sequence", "device_us", "segment", "wire"):
            missing = {key: value for key, value in row.items() if key != field}
            with self.subTest(missing=field), self.assertRaisesRegex(ValueError, r"line 3:"):
                list(replay_session([header, '{"kind":"event"}', json.dumps(missing)]))
        for field, value in (
            ("kind", "unknown"), ("source", "hardware"),
            ("sequence", False), ("device_us", False), ("segment", True),
            ("sequence", 0.0), ("device_us", "0"), ("segment", -1),
            ("segment", "0"), ("wire", None), ("wire", "é"),
            ("wire", row["wire"].replace("WS1", "WS2")),
            ("sequence", 99), ("device_us", 99),
        ):
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, r"line 2:"):
                list(replay_session([header, json.dumps({**row, field: value})]))
        for bad in ("", "null", "[]", "{"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, r"line 2:"):
                list(replay_session([header, bad]))

    def test_recording_failure_is_not_a_disconnect(self):
        file = StringIO()
        session = Session(file, True)
        file.write = lambda text: (_ for _ in ()).throw(OSError("disk full"))
        src = source([self.a], session=session)
        with self.assertRaisesRegex(OSError, "disk full"):
            list(src)
        self.assertEqual(src.counts["disconnect"], 0)

    def test_stream_analysis(self):
        rows = list(source(mock_stream(64, False)))
        rows[2] = replace(rows[2], timestamp_us=40200)
        result = analyze(aligned_window(rows, 2))
        self.assertEqual(len(result.statistics[0]), 1)
        self.assertEqual(rows[2].timestamp_us, 40200)
        rows[2] = replace(rows[2], timestamp_us=45000)
        with self.assertRaises(ValueError):
            aligned_window(rows, 2)

    def test_no_device_access(self):
        with self.assertRaises(ValueError):
            WindowsSerial("not-a-port")
        if os.name == "nt":
            self.assertEqual(ctypes.sizeof(_DCB), 28)

    @unittest.skipUnless(os.name == "nt", "Win32 adapter")
    def test_mock_win32_calls(self):
        def read(handle, buffer, size, received, overlap):
            ctypes.memmove(buffer, self.a, len(self.a))
            received._obj.value = len(self.a)
            return 1

        with patch("ctypes.WinDLL") as dll:
            api = dll.return_value
            api.CreateFileW.return_value = 99
            api.ReadFile.side_effect = read
            port = WindowsSerial("COM17")
            self.assertEqual(port.read(1024), self.a)
            dcb = api.SetCommState.call_args.args[1]._obj
            self.assertEqual((dcb.baud, dcb.bits, dcb.parity, dcb.stop), (921600, 8, 0, 0))
            port.close()
            api.CloseHandle.assert_called_once_with(99)

    def test_terminal(self):
        run = subprocess.run([sys.executable, "-B", "-m", "wishield.live", "--fast",
                              "--count", "80"], capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("SIMULATED seq=79", run.stdout)
        self.assertIn("filtered", run.stdout)

    def test_host_c_encoder(self):
        # Explicit opt-in: never run an arbitrary pre-existing binary by default.
        exe = os.getenv("WISHIELD_C_FIXTURE")
        if not exe:
            self.skipTest("set WISHIELD_C_FIXTURE to the locally compiled wire_fixture")
        data = subprocess.check_output([str(Path(exe).resolve())], timeout=10)
        records = [parse(line, simulated=True) for line in data.splitlines(keepends=True)]
        self.assertEqual(len(records), 80)
        self.assertTrue(records[1].first_word_invalid)
        src = source([data])
        rows = list(src)
        self.assertEqual(rows[0].samples[0], complex(5, -3))
        self.assertEqual(rows[0].samples[-1], complex(127, 126))
        self.assertEqual(rows[-1].timestamp_us, 1580000)
        self.assertEqual(len(analyze(rows).statistics), 51)
