"""Versioned recordings, disjoint splits and fixed window transforms."""

from dataclasses import dataclass
import json
import math
import random
from statistics import fmean, pstdev

from ..acquisition.synthetic import ACTIVITIES, packets
from ..signal_processing.filters import features, windows
from ..signal_processing.spectral import fft

LABELS = ACTIVITIES[:-1] + ("unknown",)
FALL = LABELS.index("fall_like")
CARRIERS = (2, 3, 4, 5)
RATE, SIZE, HOP = 50, 64, 16
SCHEMA = "wishield.recording.v1"


@dataclass(frozen=True)
class Sample:
    session: str
    label: int
    x: list[list[float]]
    start_us: int


def recording(stream, session_id, participant_id, room_id, label):
    """Adapt one contiguous, separately annotated clip from a PacketSource."""
    rows = list(stream)
    if not rows:
        raise ValueError("empty clip")
    first = rows[0]
    frames = []
    for p in rows:
        if any(getattr(p, key) != getattr(first, key) for key in
               ("device_id", "link_id", "source", "subcarriers", "channel", "rate_hz", "bandwidth_mhz")):
            raise ValueError("source changed")
        values = [p.samples[p.subcarriers.index(k)] for k in CARRIERS]
        frames.append([p.sequence, p.timestamp_us, [[v.real, v.imag] for v in values]])
    return dict(schema=SCHEMA, source=first.source, session_id=session_id,
                participant_id=participant_id, room_id=room_id, rate_hz=first.rate_hz,
                label=label, carriers=list(CARRIERS), frames=frames)


def fixtures(seed=17, groups=20):
    for group in range(groups):
        for j, activity in enumerate(ACTIVITIES):
            stream = packets(count=96, bins=8, rate_hz=RATE,
                             activity=activity, seed=seed*10000+group*8+j)
            yield recording(stream, f"sim-{group}-{j}", f"fixture-{group}",
                            f"virtual-{group}", LABELS[j])


def validate(row):
    if (not isinstance(row, dict) or row.get("schema") != SCHEMA
            or row.get("source") not in ("hardware", "simulated")
            or row.get("label") not in LABELS or row.get("rate_hz") != RATE
            or row.get("carriers") != list(CARRIERS)):
        raise ValueError("schema, label, rate or carrier mismatch")
    for key in ("session_id", "participant_id", "room_id"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError("missing " + key)
    frames = row.get("frames")
    if not isinstance(frames, list) or len(frames) < SIZE:
        raise ValueError("short recording")
    x = []
    for i, frame in enumerate(frames):
        if not isinstance(frame, list) or len(frame) != 3:
            raise ValueError("malformed frame")
        seq, time_us, iq = frame
        if (type(seq) is not int or type(time_us) is not int or seq < 0 or time_us < 0
                or seq != frames[0][0]+i or abs(time_us-frames[0][1]-20000*i) > 4000):
            raise ValueError("packet gap or timestamp drift")
        if (not isinstance(iq, list) or len(iq) != len(CARRIERS) or
                any(not isinstance(pair, list) or len(pair) != 2 or
                    any(type(v) not in (float, int) or not -128 <= v <= 127 for v in pair)
                    for pair in iq)):
            raise ValueError("malformed IQ")
        if any(v in (-128, 127) for pair in iq for v in pair):
            raise ValueError("possible CSI byte clipping")
        x.append([math.hypot(*pair) for pair in iq])
    if any(max(col) == min(col) for col in zip(*x)):
        raise ValueError("flat carrier")
    return x


def split(rows, seed):
    """Connected components keep shared session, participant or room in one fold."""
    rows = list(rows)
    parent = list(range(len(rows)))
    owners = {}

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, row in enumerate(rows):
        validate(row)
        if row["source"] != rows[0]["source"]:
            raise ValueError("mixed provenance")
        for key in ("session_id", "participant_id", "room_id"):
            other = owners.setdefault((key, row[key]), i)
            parent[root(i)] = root(other)
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(root(i), []).append(row)
    blocks = sorted(groups.values(), key=lambda g: min(r["session_id"] for r in g))
    if len(blocks) < 3:
        raise ValueError("need three disjoint groups")
    random.Random(seed).shuffle(blocks)
    hold = max(1, len(blocks)//5)
    folds = {}
    seen = {}
    for name, section in zip(("train", "validation", "test"),
                             (blocks[2*hold:], blocks[hold:2*hold], blocks[:hold])):
        samples = []
        for block in section:
            for row in block:
                x = validate(row)
                for start, _ in windows(range(len(x)), SIZE, HOP):
                    clip = x[start:start+SIZE]
                    key = tuple(map(tuple, clip))
                    if seen.setdefault(key, name) != name:
                        raise ValueError("duplicate window across folds")
                    samples.append(Sample(row["session_id"], LABELS.index(row["label"]),
                                          clip, row["frames"][start][1]))
        if {s.label for s in samples} != set(range(len(LABELS))):
            raise ValueError(f"missing class in {name}")
        folds[name] = samples
    return folds


def vector(x):
    """Statistics, temporal variation and amplitude spectrum of the mean trace."""
    trace = list(map(fmean, x))
    stats = features(trace)
    delta = [b-a for a, b in zip(trace, trace[1:])]
    spectrum = fft([v-stats["mean"] for v in trace], RATE, hann=True)[1:]
    return [stats["std"], stats["peak_to_peak"], stats["median"], stats["rms"],
            max(map(abs, delta)), fmean(map(abs, delta)), trace[-1]-trace[0],
            fmean(map(pstdev, x)), max(spectrum, key=lambda pair: pair[1])[0],
            *[sum(a*a for f, a in spectrum if lo < f <= hi)
              for lo, hi in ((0, 2), (2, 6), (6, 25))]]


def load(path):
    with path.open(encoding="utf8") as stream:
        return [json.loads(line) for line in stream]
