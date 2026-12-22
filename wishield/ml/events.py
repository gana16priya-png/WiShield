"""Stateful offline inference. Produces review records only."""

from dataclasses import dataclass
import math
from statistics import fmean, pstdev

from .data import FALL, HOP, LABELS, SIZE, validate


@dataclass(frozen=True)
class Policy:
    confidence: float = 0.55
    impact: float = 22.0
    quiet_std: float = 3.0
    quiet_windows: int = 3
    expiry_us: int = 4_000_000
    cooldown_us: int = 15_000_000

    def __post_init__(self):
        if (not 0 < self.confidence <= 1 or type(self.quiet_windows) is not int
                or any(not math.isfinite(v) or v <= 0 for v in
                       (self.impact, self.quiet_std, self.quiet_windows,
                        self.expiry_us, self.cooldown_us))):
            raise ValueError("invalid event policy")


class Detector:
    def __init__(self, policy=Policy()):
        self.policy = policy
        self.last = self.trigger = None
        self.quiet = self.until = 0

    def update(self, t, scores, trace, healthy=True):
        p = self.policy
        result = dict(timestamp_us=t, label="unknown", state="degraded")
        if (not healthy or type(t) is not int or t < 0
                or self.last is not None and abs(t-self.last-HOP*20000) > 8000
                or len(trace) != SIZE or not all(type(v) in (int, float) and math.isfinite(v) for v in trace)
                or max(trace) == min(trace) or len(scores) != len(LABELS)
                or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in scores) or abs(sum(scores)-1) > 1e-6):
            self.trigger, self.last, self.quiet = None, None, 0
            return result
        self.last = t
        idx = max(range(len(scores)), key=scores.__getitem__)
        label = LABELS[idx] if scores[idx] >= p.confidence else "unknown"
        result.update(label=label, confidence=scores[idx], state="monitoring")
        if t < self.until:
            return dict(result, state="cooldown")
        if self.trigger and t-self.trigger[0] > p.expiry_us:
            self.trigger, self.quiet = None, 0
        # A large excursion within eight samples is necessary even with a high score.
        rapid = max(abs(a-b) for a, b in zip(trace, trace[8:]))
        if label == LABELS[FALL] and rapid >= p.impact and self.trigger is None:
            self.trigger = (t, scores[idx])
        if self.trigger:
            result["state"] = "pending"
            if t > self.trigger[0] and pstdev(trace[-HOP:]) <= p.quiet_std:
                self.quiet += 1
            else:
                self.quiet = 0
            if self.quiet >= p.quiet_windows:
                result.update(state="confirmed", event="potential_fall",
                              trigger_us=self.trigger[0], trigger_confidence=self.trigger[1],
                              quiet_windows=self.quiet, action="review_only")
                self.trigger, self.quiet, self.until = None, 0, t+p.cooldown_us
        return result


def infer(row, predict, policy=Policy()):
    try:
        x = validate(row)
    except ValueError:
        return [dict(state="degraded", label="unknown", reason="invalid recording")]
    detector = Detector(policy)
    timeline = []
    for start in range(0, len(x)-SIZE+1, HOP):
        window = x[start:start+SIZE]
        t = row["frames"][start+SIZE-1][1]
        healthy = all(max(c) > min(c) for c in zip(*window))
        result = detector.update(t, predict(window), list(map(fmean, window)), healthy)
        result.update(source=row["source"], session_id=row["session_id"])
        if "event" in result:
            result["event_id"] = f"{row['session_id']}-{result['trigger_us']}"
        timeline.append(result)
    return timeline
