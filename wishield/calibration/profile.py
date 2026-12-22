"""Immutable per-link snapshots and robust batch measurements."""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean, median, pvariance

from ..ml.data import CARRIERS, RATE, SIZE, validate

ROOMS = ("bedroom", "living_room", "washroom", "corridor", "custom")
MODES = ("fixed", "room", "adaptive", "weighted")


@dataclass(frozen=True)
class Link:
    room: str
    kind: str
    tx: str
    rx: str
    link: str
    source: str = "simulated"
    channel: int | None = None
    bandwidth: int | None = None
    setup: str = "default"

    def __post_init__(self):
        if (self.kind not in ROOMS or self.source not in ("hardware", "simulated")
                or any(not isinstance(v, str) or not v.strip()
                       for v in (self.room, self.tx, self.rx, self.link, self.setup))
                or self.source == "hardware" and (self.channel is None or self.bandwidth is None)
                or any(v is not None and (type(v) is not int or v <= 0)
                       for v in (self.channel, self.bandwidth))):
            raise ValueError("invalid link metadata")


@dataclass(frozen=True)
class Settings:
    seconds: float = 4
    noise_limit: float = 5
    motion: float = 10
    drift: float = 4
    step: float = 10
    persistence: int = 3
    alpha: float = .1
    min_quality: float = .55
    noise_multiplier: float = 3
    min_rssi: float = -85

    def __post_init__(self):
        if (not all(math.isfinite(v) and (v > 0 if k != "min_rssi" else v <= 0)
                    for k, v in asdict(self).items()) or type(self.persistence) != int
                or self.alpha > 1 or self.min_quality > 1 or self.seconds*RATE < SIZE):
            raise ValueError("invalid calibration settings")


@dataclass(frozen=True)
class Profile:
    link: Link
    version: int
    session: str
    center: tuple
    variance: tuple
    noise: tuple
    reliability: tuple
    consistency: float
    loss: float
    quality: float

    def __post_init__(self):
        if (type(self.version) != int or self.version < 1 or not self.session
                or any(len(col) != len(CARRIERS) or
                       any(not math.isfinite(v) or v < 0 for v in col)
                       for col in (self.center, self.variance, self.noise, self.reliability))
                or not all(0 <= v <= 1 for v in
                           (*self.reliability, self.consistency, self.loss, self.quality))
                ):
            raise ValueError("invalid profile")

    @property
    def usable(self) -> bool:
        return sum(w > 0 for w in self.reliability) >= 3 and not self.loss

    def transform(self, x: list, mode: str = "weighted") -> list:
        if mode not in MODES:
            raise ValueError("unknown normalization")
        if mode == "fixed":
            return x
        scale = [1 if mode == "room" else 2/max(1, n) for n in self.noise]
        if mode == "weighted":
            scale = [s*w for s, w in zip(scale, self.reliability)]
        return [[64+(a-b)*s for a, b, s in zip(row, self.center, scale, strict=True)]
                for row in x]

    def save(self, folder: Path) -> Path:
        if not self.usable:
            raise ValueError("unusable profile")
        folder.mkdir(parents=True, exist_ok=True)
        key = digest(asdict(self.link))
        path = folder / f"{key}-v{self.version}.json"
        body = asdict(self)
        with path.open("x", encoding="utf8") as stream:
            json.dump(dict(schema=1, profile=body, checksum=digest(body)), stream)
        return path

    @classmethod
    def load(cls, path: Path, link: Link) -> "Profile":
        record = json.loads(path.read_text(encoding="utf8"))
        body = record["profile"]
        if (record["schema"] != 1 or record["checksum"] != digest(body)
                or body["link"] != asdict(link)):
            raise ValueError("corrupt or mismatched profile")
        body["link"] = link
        for key in ("center", "variance", "noise", "reliability"):
            body[key] = tuple(body[key])
        return cls(**body)


def digest(value: dict) -> str:
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def measure(row: dict, link: Link, settings: Settings, version: int) -> Profile:
    if (row["room_id"] != link.room or row["source"] != link.source
            or row.get("link_metadata") != asdict(link)
            or link.source == "hardware" and "min_rssi" not in row
            or not settings.min_rssi <= row.get("min_rssi", 0) <= 0):
        raise ValueError("link mismatch or weak reception")
    x = validate(row)
    cols = list(zip(*x))
    center = tuple(map(median, cols))
    variance = tuple(map(pvariance, cols))
    noise = tuple(1.4826*median(abs(a-m) for a in col) for col, m in zip(cols, center))
    reliability = tuple(1/(1+v/settings.noise_limit**2)
                        if 0 < v <= settings.noise_limit**2 and n <= settings.noise_limit
                        and m > settings.noise_limit else 0
                        for v, n, m in zip(variance, noise, center))
    mid = len(x)//2
    shift = median(abs(median(c[:mid])-median(c[mid:])) for c in cols)
    consistency = max(0, 1-shift/settings.drift)
    stability = fmean(reliability)
    loss = row.get("packet_loss", 0)
    if not 0 <= loss <= 1:
        raise ValueError("invalid packet loss")
    quality = (1-loss)*fmean([stability, consistency, sum(w > 0 for w in reliability)/len(cols),
                              max(0, 1-median(noise)/settings.noise_limit)])
    return Profile(link, version, row["session_id"], center, variance, noise,
                   reliability, consistency, loss, quality)
