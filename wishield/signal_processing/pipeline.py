"""Process one finite contiguous recording at a time."""

from dataclasses import dataclass
import cmath

from ..acquisition.packet import Packet, PacketSource
from .filters import features, hampel, normalize, smooth, windows
from .spectral import stft


@dataclass(frozen=True)
class Config:
    radius: int = 3
    threshold: float = 3
    width: int = 5
    size: int = 64
    hop: int = 16


def polar(packet: Packet) -> tuple[list[float], list[float | None]]:
    return ([abs(z) for z in packet.samples],
            [cmath.phase(z) if z else None for z in packet.samples])


def contiguous(source: PacketSource) -> list[Packet]:
    rows = []
    for p in source:
        if not isinstance(p, Packet):
            raise ValueError("missing or invalid packet")
        if rows:
            first = rows[0]
            for field in ("source", "device_id", "link_id", "subcarriers", "rate_hz",
                          "channel", "bandwidth_mhz", "activity"):
                if getattr(p, field) != getattr(first, field):
                    raise ValueError(f"changed {field}")
            elapsed = p.timestamp_us - first.timestamp_us
            if (p.sequence != rows[-1].sequence + 1 or p.timestamp_us <= rows[-1].timestamp_us
                    or abs(elapsed*p.rate_hz - len(rows)*1_000_000) >= p.rate_hz):
                raise ValueError("sequence gap or irregular clock")
        rows.append(p)
    if not rows:
        raise ValueError("empty recording")
    return rows


@dataclass
class Analysis:
    packet: Packet
    amplitude: list[list[float]]
    phase: list[list[float | None]]
    filtered: list[list[float]]
    normalized: list[list[float]]
    statistics: list[list[tuple[int, dict[str, float]]]]

    def spectrogram(self, carrier: int, config: Config) -> list[tuple[float, list[tuple[float, float]]]]:
        index = self.packet.subcarriers.index(carrier)
        return stft(self.amplitude[index], self.packet.rate_hz, config.size, config.hop)


def analyze(source: PacketSource, config: Config = Config()) -> Analysis:
    rows = contiguous(source)
    amplitudes, phases = zip(*(polar(p) for p in rows))
    raw = [list(col) for col in zip(*amplitudes)]
    angles = [list(col) for col in zip(*phases)]
    filtered = [smooth(hampel(col, config.radius, config.threshold), config.width)
                for col in raw]
    normalized = [normalize(col) for col in filtered]
    stats = [[(i, features(segment)) for i, segment in windows(col, config.size, config.hop)]
             for col in filtered]
    return Analysis(rows[0], raw, angles, filtered, normalized, stats)
