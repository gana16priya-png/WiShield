"""Record validated raw WS1 lines with separate host and device clocks."""

from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
import json
from typing import TextIO
import time
import uuid

from .wire import Record, parse


class Session:
    def __init__(self, file: TextIO, simulated: bool):
        self.file = file
        self.simulated = simulated
        self.write("session", schema="wishield.session.v1", id=uuid.uuid4().hex,
                   source="simulated" if simulated else "hardware",
                   started=datetime.now(timezone.utc).isoformat(),
                   baud=921600, layout="WS1 LLTF20 QI signed8")

    def write(self, kind: str, **fields: object) -> None:
        self.file.write(json.dumps(dict(kind=kind, host_ns=time.time_ns(), **fields)) + "\n")
        self.file.flush()

    def frame(self, record: Record, segment: int) -> None:
        p = record.packet
        if (p.source == "simulated") != self.simulated:
            raise ValueError("session source mismatch")
        self.write("frame", source=p.source, segment=segment, device_us=p.timestamp_us,
                   sequence=p.sequence, wire=record.wire.decode("ascii"))


def replay_session(lines: Iterable[str]) -> Iterator[tuple[int, Record]]:
    stream = iter(lines)
    header = json.loads(next(stream, "null"))
    if (not isinstance(header, dict) or header.get("schema") != "wishield.session.v1"
            or header.get("kind") != "session" or header.get("source") not in ("simulated", "hardware")):
        raise ValueError("invalid session")
    for line in stream:
        row = json.loads(line)
        if row["kind"] == "event":
            continue
        if row["kind"] != "frame" or row["source"] != header["source"]:
            raise ValueError("invalid frame provenance")
        record = parse(row["wire"].encode("ascii"), simulated=row["source"] == "simulated")
        if (record.packet.sequence, record.packet.timestamp_us) != (row["sequence"], row["device_us"]):
            raise ValueError("inconsistent session metadata")
        yield row["segment"], record
