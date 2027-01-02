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


def _session_object(line: str, number: int) -> dict:
    try:
        row = json.loads(line)
    except (TypeError, ValueError) as error:
        raise ValueError(f"line {number}: invalid session JSON") from error
    if not isinstance(row, dict):
        raise ValueError(f"line {number}: expected a session object")
    return row


def replay_session(lines: Iterable[str]) -> Iterator[tuple[int, Record]]:
    stream = iter(lines)
    header = _session_object(next(stream, "null"), 1)
    if (header.get("schema") != "wishield.session.v1"
            or header.get("kind") != "session" or header.get("source") not in ("simulated", "hardware")):
        raise ValueError("line 1: invalid session")
    for number, line in enumerate(stream, 2):
        row = _session_object(line, number)
        if row.get("kind") == "event":
            continue
        if row.get("kind") != "frame" or row.get("source") != header["source"]:
            raise ValueError(f"line {number}: invalid frame provenance")
        if any(type(row.get(field)) is not int or row[field] < 0
               for field in ("sequence", "device_us", "segment")):
            raise ValueError(f"line {number}: invalid frame metadata")
        wire = row.get("wire")
        if not isinstance(wire, str) or not wire.isascii():
            raise ValueError(f"line {number}: invalid wire text")
        try:
            record = parse(wire.encode("ascii"), simulated=row["source"] == "simulated")
        except ValueError as error:
            raise ValueError(f"line {number}: invalid wire frame") from error
        if (record.packet.sequence, record.packet.timestamp_us) != (row["sequence"], row["device_us"]):
            raise ValueError(f"line {number}: inconsistent session metadata")
        yield row["segment"], record
