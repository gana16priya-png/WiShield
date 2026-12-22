"""Live terminal monitor. Mock by default. No file recording unless requested."""

import argparse
from collections import deque
from collections.abc import Iterator
from contextlib import closing, nullcontext
import math
from pathlib import Path
from struct import pack
import sys
import time
from zlib import crc32

from .acquisition.packet import Packet
from .acquisition.serial_io import MockSerial, WindowsSerial
from .acquisition.session import Session
from .acquisition.stream import SerialSource, aligned_window
from .acquisition.synthetic import packets
from .acquisition.wire import CARRIERS
from .signal_processing.pipeline import analyze, Config


def mock_line(p: Packet) -> bytes:
    if len(p.samples) != 64 or p.source != "simulated":
        raise ValueError("expected 64 simulated bins")
    qi = b"".join(pack("bb", int(z.imag), int(z.real)) for z in p.samples)
    body = f"WS1,42,1,{p.sequence},{p.timestamp_us},{p.rate_hz},6,-55,0,0,{qi.hex()}".encode()
    return body + f",{crc32(body):08x}\n".encode()


def mock_stream(count: int, paced: bool) -> Iterator[bytes]:
    for p in packets(count=count, rate_hz=50, bins=64, activity="walking"):
        if paced:
            time.sleep(0.02)
        yield mock_line(p)


def spark(values: list[float]) -> str:
    levels = " .:-=+*#%@"
    return "".join(levels[min(9, max(0, int(x/12)))] for x in values)


def monitor(source: SerialSource, carrier: int, limit: int = 0) -> None:
    cfg = Config(size=64, hop=16)
    history = deque(maxlen=cfg.size)
    segment = -1
    last_draw = -math.inf
    with closing(iter(source)) as stream:
        for index, p in enumerate(stream, 1):
            if source.segment != segment:
                history.clear()
                segment = source.segment
            history.append(p)
            now = time.monotonic()
            if now-last_draw >= 0.125 or index == limit:
                last_draw = now
                raw = [abs(row.samples[row.subcarriers.index(carrier)]) for row in history]
                detail = f"warming {len(raw)}/64"
                if len(history) == cfg.size:
                    try:
                        aligned = aligned_window(list(history), carrier)
                    except ValueError:
                        history.clear()
                        source.fault("window_drift")
                        detail = "window rejected"
                    else:
                        analysis = analyze(aligned, cfg)
                        rms = analysis.statistics[0][0][1]["rms"]
                        detail = f"filtered |{spark(analysis.filtered[0])}| RMS {rms:.1f}"
                print(f"{p.source.upper()} seq={p.sequence} ch={p.channel} RSSI={p.rssi_dbm} "
                      f"rx_drops={source.counts['device_drops_latest']} bin={carrier} raw |{spark(raw)}| {detail}", flush=True)
            if index == limit:
                break


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Explicit Windows COM port. Omit for mock.")
    parser.add_argument("--count", type=int, help="Accepted packets, default mock 160, hardware unlimited")
    parser.add_argument("--fast", action="store_true", help="Unpaced mock only")
    parser.add_argument("--carrier", type=int, default=2)
    parser.add_argument("--record", type=Path, help="New JSONL file on approved encrypted local storage")
    args = parser.parse_args()
    simulated = args.port is None
    if args.count is not None and args.count < 1 or args.carrier not in CARRIERS:
        parser.error("positive count and available LLTF carrier required")
    if not simulated and (args.fast or not args.port.strip()):
        parser.error("invalid hardware mode")
    count = args.count or (160 if simulated else 0)

    def connect():
        if simulated:
            return MockSerial(mock_stream(count, not args.fast))
        return WindowsSerial(args.port)

    destination = args.record.open("x", encoding="utf8") if args.record else nullcontext()
    with destination as file:
        session = Session(file, simulated) if file else None
        source = SerialSource(connect, simulated=simulated, session=session,
                              notify=lambda reason: print(f"fault: {reason}", file=sys.stderr))
        try:
            monitor(source, args.carrier, count)
        except KeyboardInterrupt:
            print("Stopped", file=sys.stderr)
        finally:
            print(dict(source.counts), file=sys.stderr)


if __name__ == "__main__":
    main()
