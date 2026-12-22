"""Hardware-independent, validated acquisition boundary."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import json
import math
from typing import Protocol


@dataclass(frozen=True)
class Packet:
    sequence: int
    timestamp_us: int
    rate_hz: int
    link_id: str
    device_id: str
    source: str
    subcarriers: tuple[int, ...]
    samples: tuple[complex, ...]
    activity: str | None = None
    rssi_dbm: float | None = None
    channel: int | None = None
    bandwidth_mhz: int | None = None
    agc_gain: int | None = None
    fft_gain: int | None = None

    def __post_init__(self) -> None:
        if any(type(x) is not int or x < 0 for x in (self.sequence, self.timestamp_us)):
            raise ValueError("invalid sequence or timestamp")
        if type(self.rate_hz) is not int or not 1 <= self.rate_hz <= 1_000_000:
            raise ValueError("invalid sample rate")
        if not all(isinstance(x, str) and x.strip() for x in (self.link_id, self.device_id)):
            raise ValueError("device and link aliases required")
        if self.source not in ("simulated", "hardware"):
            raise ValueError("unknown source")
        if self.source == "simulated" and not (isinstance(self.activity, str) and self.activity.strip()):
            raise ValueError("simulation label required")
        ids = self.subcarriers
        if (not isinstance(ids, tuple) or not 1 <= len(ids) <= 1024
                or any(type(i) is not int for i in ids) or len(set(ids)) != len(ids)):
            raise ValueError("invalid subcarrier IDs")
        if (not isinstance(self.samples, tuple) or len(self.samples) != len(ids)
                or any(not isinstance(z, complex) or not math.isfinite(abs(z)) for z in self.samples)):
            raise ValueError("invalid complex samples")
        for x in (self.channel, self.bandwidth_mhz):
            if x is not None and (type(x) is not int or x <= 0):
                raise ValueError("invalid channel or bandwidth")
        for x in (self.agc_gain, self.fft_gain):
            if x is not None and type(x) is not int:
                raise ValueError("invalid gain")
        r = self.rssi_dbm
        if r is not None and (type(r) not in (float, int) or not -200 <= r <= 0):
            raise ValueError("invalid RSSI")


class PacketSource(Protocol):
    def __iter__(self) -> Iterator[Packet]: ...


def decode(row: dict) -> Packet:
    """Decode a synthetic v1 row, including legacy Phase 2B fixtures."""
    if not isinstance(row, dict):
        raise ValueError("expected an object")
    n = row.get("bin_count")
    pairs = row.get("iq")
    if (row.get("schema") != "wishield.synthetic.v1" or row.get("source") != "simulated"
            or row.get("valid") is not True or row.get("sample_layout") != "signed_i8_iq_pairs"
            or type(n) is not int or not 1 <= n <= 1024 or type(row.get("length_bytes")) is not int
            or row["length_bytes"] != 2 * n or type(row.get("seed")) is not int
            or not isinstance(pairs, list) or len(pairs) != n):
        raise ValueError("invalid synthetic frame header or size")
    if any(not isinstance(p, list) or len(p) != 2 or
           any(type(v) is not int or not -128 <= v <= 127 for v in p) for p in pairs):
        raise ValueError("invalid I/Q")
    ids = row.get("subcarriers", list(range(n)))
    if not isinstance(ids, list):
        raise ValueError("expected subcarrier list")
    return Packet(row.get("sequence"), row.get("timestamp_us"), row.get("rate_hz"),
                  row.get("link_id"), row.get("device_id", "fixture"), "simulated",
                  tuple(ids), tuple(complex(*p) for p in pairs), row.get("activity", "baseline"),
                  row.get("rssi_dbm"), row.get("channel"), row.get("bandwidth_mhz"),
                  row.get("agc_gain"), row.get("fft_gain"))


def replay(lines: Iterable[str]) -> Iterator[Packet]:
    for number, line in enumerate(lines, 1):
        try:
            yield decode(json.loads(line))
        except (TypeError, ValueError) as error:
            raise ValueError(f"line {number}: {error}") from error
