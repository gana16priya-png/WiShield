"""Fault-aware serial source. Timeouts and faults never generate placeholder CSI."""

from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import suppress
from dataclasses import replace
import time

from .packet import Packet
from .serial_io import Port
from .session import Session
from .wire import Framer, Record, parse
from ..edge.protocol import decode


class SerialSource:
    def __init__(self, connect: Callable[[], Port], *, simulated: bool,
                 session: Session | None = None, timeout: float = 3,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep,
                 notify: Callable[[str], None] | None = None,
                 stop: Callable[[], bool] = lambda: False):
        self.stop = stop
        if not 0 < timeout <= 3600:
            raise ValueError("invalid idle timeout")
        self.connect, self.simulated, self.session = connect, simulated, session
        self.timeout, self.clock, self.sleep = timeout, clock, sleep
        self.notify = notify
        self.counts = Counter()
        self.segment = 0
        self.previous: Record | None = None
        self.edge = None

    def fault(self, reason: str, amount: int = 1) -> None:
        self.segment += 1
        self.counts[reason] += amount
        if self.session:
            self.session.write("event", reason=reason, amount=amount, segment=self.segment)
        if self.notify:
            self.notify(reason)

    def accept(self, line: bytes) -> Packet | None:
        if line.startswith(b"WE1,"):
            try:
                self.edge = decode(line)
                self.counts["edge_reports"] += 1
                if self.notify:
                    self.notify(line.decode("ascii").strip())
            except ValueError:
                self.counts["invalid_edge"] += 1
            return None
        try:
            record = parse(line, simulated=self.simulated)
        except ValueError:
            self.fault("corrupt")
            return None
        p = record.packet
        if self.previous:
            before = self.previous.packet
            if record.boot != self.previous.boot:
                self.fault("restart")
            elif (p.link_id, p.rate_hz, p.channel) != (before.link_id, before.rate_hz, before.channel):
                self.fault("configuration")
            elif p.sequence <= before.sequence:
                self.fault("duplicate_or_reordered")
                return None
            elif p.timestamp_us <= before.timestamp_us:
                self.fault("clock_regression")
                return None
            else:
                delta = p.sequence - before.sequence
                if delta > 1:
                    self.fault("sequence_missing", delta - 1)
                elapsed = p.timestamp_us - before.timestamp_us
                if abs(elapsed*p.rate_hz - delta*1_000_000) > 200_000:
                    self.fault("timing_jump")
        self.counts["device_drops_latest"] = record.dropped
        self.previous = record
        self.counts["accepted"] += 1
        if self.session:
            self.session.frame(record, self.segment)
        return p

    def __iter__(self) -> Iterator[Packet]:
        delay = 0.25
        while not self.stop():
            port = None
            framer = Framer()
            self.previous = None
            try:
                try:
                    port = self.connect()
                except OSError:
                    self.fault("open_failed")
                if port is not None:
                    self.counts["connections"] += 1
                    last = self.clock()
                    while not self.stop():
                        try:
                            data = port.read(1024)
                        except StopIteration:  # finite mock
                            if framer.buffer or framer.discard:
                                self.fault("truncated")
                            return
                        except OSError:
                            self.fault("disconnect")
                            break
                        for line in framer.feed(data):
                            previous_reports = self.counts["edge_reports"]
                            packet = self.accept(line)
                            if previous_reports != self.counts["edge_reports"]:
                                last = self.clock()
                            if packet is not None:
                                delay, last = 0.25, self.clock()
                                yield packet
                        if self.clock() - last >= self.timeout:
                            self.fault("idle")
                            break
            finally:
                if port:
                    with suppress(OSError):
                        port.close()
            if self.stop():
                return
            self.sleep(delay)
            delay = min(5.0, delay*2)


def aligned_window(rows: list[Packet], carrier: int) -> list[Packet]:
    """Project one carrier onto a nominal grid only inside a 20% jitter budget."""
    if not rows:
        raise ValueError("empty window")
    first = rows[0]
    index = first.subcarriers.index(carrier)
    output = []
    for i, p in enumerate(rows):
        expected = first.timestamp_us + i*1_000_000 // first.rate_hz
        if (p.sequence != first.sequence+i or p.subcarriers != first.subcarriers
                or abs(p.timestamp_us-expected)*first.rate_hz > 200_000):
            raise ValueError("discontinuous analysis window")
        output.append(replace(p, timestamp_us=expected, samples=(p.samples[index],),
                              subcarriers=(carrier,)))
    return output
