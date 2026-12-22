"""Offline event fusion with an independent original detector."""
from dataclasses import asdict, dataclass
from statistics import fmean, median

from ..calibration.engine import Engine, VALID
from ..ml.data import FALL, HOP, SIZE, validate
from ..ml.events import Detector, Policy
from .dsp import METHODS, analyze, filter_window


@dataclass(frozen=True)
class Mode:
    method: str = "adaptive"
    confidence: float = .55
    impact: float = 22
    interference: float = .45
    quality: float = .75
    repeats: int = 3
    timeout_us: int = 2_000_000

    def __post_init__(self):
        Policy(confidence=self.confidence, impact=self.impact)
        if (self.method not in METHODS or not 0 < self.interference <= 1
                or not 0 < self.quality <= 1 or type(self.repeats) != int
                or self.repeats < 2 or self.timeout_us <= 0):
            raise ValueError("invalid mode")


def disconnected(last_us: int, now_us: int, mode=Mode()) -> bool:
    return not 0 <= now_us-last_us < mode.timeout_us


def fault(reason):
    return dict(state="monitoring_degraded", reason=reason, review=True,
                recalibrate=True, timeline=[], events=[])


class Confirmation:
    def __init__(self, mode: Mode):
        self.mode = mode
        self.streak = self.quiet = self.until = 0
        self.trigger = None
        self.previous = None

    def update(self, t, confidence, stats, raw, other):
        m = self.mode
        noisy = stats["likelihood"] >= m.interference
        strong = confidence >= m.confidence and stats["rapid"] >= m.impact
        transition = self.previous != raw["label"]
        self.previous = raw["label"]
        if self.trigger is not None and t-self.trigger > 4_000_000:
            self.trigger = None
            self.streak = self.quiet = 0
        if strong and self.trigger is None:
            self.trigger = t
        self.streak = self.streak+1 if strong else 0
        self.quiet = self.quiet+1 if self.trigger is not None and t > self.trigger and stats["short"] <= 9 else 0
        confirmed = ("event" in raw or "event" in other or self.quiet >= 3
                     or self.streak >= m.repeats+int(noisy))
        if confirmed and t >= self.until:
            self.until = t+15_000_000
            self.trigger = None
            self.streak = self.quiet = 0
            return "temporally_confirmed_potential_fall"
        if self.trigger is not None or "pending" in (raw["state"], other["state"]):
            return "suspected_fall"
        if stats["quality"] < m.quality or raw["state"] == "degraded":
            return "monitoring_degraded"
        if (raw["label"] in ("unknown", "fall_like") or other["label"] == "unknown"
                or transition and raw["label"] != other["label"]):
            return "uncertain_activity"
        return "environmental_disturbance" if noisy else "normal_activity"


def replay(row: dict, predict, engine: Engine, arm="D", mode=Mode(), *, now_us=None) -> dict:
    """One complete recording. Callers must retain raw evidence and review flags."""
    if arm not in "ABCD" or len(arm) != 1:
        raise ValueError("unknown arm")
    try:
        x = validate(row)
        if (row.get("link_metadata") != asdict(engine.link) or row["room_id"] != engine.link.room
                or row["source"] != engine.link.source):
            return fault("link mismatch")
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return fault("missing or corrupt recording")
    profile = engine.profile if arm in ("B","D") else None
    rssi = row.get("min_rssi", -200 if row["source"] == "hardware" else 0)
    stale = now_us is not None and disconnected(row["frames"][-1][1], now_us, mode)
    weak = (type(rssi) not in (float,int) or not engine.settings.min_rssi <= rssi <= 0
            or bool(row.get("packet_loss")) or stale)
    missing = arm in ("B","D") and (profile is None or engine.state != VALID)
    weights = engine.profile.reliability if engine.profile else (1,)*4
    raw_detector, detector = Detector(), Detector(Policy(confidence=mode.confidence, impact=mode.impact))
    fusion = Confirmation(mode)
    timeline, events = [], []
    recalibrate = bool(missing or weak)
    for i in range(0,len(x)-SIZE+1,HOP):
        t = row["frames"][i+SIZE-1][1]
        clip = x[i:i+SIZE]
        stats = analyze(clip)
        raw_scores = predict(clip)
        raw = raw_detector.update(t, raw_scores, list(map(fmean,clip)),
                                  all(max(c)>min(c) for c in zip(*clip)))
        y = profile.transform(clip, "adaptive" if mode.method == "weight" and arm == "D"
                              else "weighted") if profile else clip
        if arm in ("C","D"):
            y = filter_window(y, mode.method, stats["likelihood"], weights)
        scores = raw_scores if y is clip else predict(y)
        other = raw if arm == "A" else detector.update(t, scores, list(map(fmean,y)))
        confidence = max(raw_scores[FALL], scores[FALL])
        state = fusion.update(t, confidence, stats, raw, other) if arm == "D" else other["state"]
        degraded = weak or missing or stats["quality"] < mode.quality
        if degraded and state not in ("suspected_fall","temporally_confirmed_potential_fall"):
            state = "monitoring_degraded"
        if (arm == "D" and state == "temporally_confirmed_potential_fall"
                or arm != "D" and "event" in other):
            events.append(t)
        timeline.append(dict(t=t, state=state, raw=raw, processed=other, confidence=confidence,
                             stats=stats, degraded=bool(degraded), trace=list(map(fmean,y))))
    if profile:
        shift = median(abs(median(c)-b) for c,b in zip(zip(*x),profile.center))
        recalibrate |= shift >= engine.settings.drift
    review = any(v["degraded"] or v["raw"]["state"] != "monitoring" or
                 v["state"] in ("uncertain_activity","suspected_fall","monitoring_degraded")
                 for v in timeline)
    return dict(state=timeline[-1]["state"], disconnected=stale, events=events, timeline=timeline,
                review=bool(review or events or recalibrate), recalibrate=recalibrate)
