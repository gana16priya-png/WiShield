"""Offline, one engine per link. Only independently verified quiet batches may adapt."""

from dataclasses import asdict, replace
from statistics import fmean, median
from typing import Callable

from ..ml.data import recording, validate, RATE, SIZE, HOP
from ..ml.events import Detector, infer
from .profile import Link, Profile, Settings, measure

REQUIRED = "calibration_required"
BUSY = "calibrating"
VALID = "calibration_valid"
POOR = "poor_signal_quality"
RECAL = "recalibration_recommended"


def capture(stream, link: Link, session: str, participant: str, label="unknown") -> dict:
    packets = list(stream)
    if any((p.device_id, p.link_id, p.channel, p.bandwidth_mhz, p.source) !=
           (link.rx, link.link, link.channel, link.bandwidth, link.source) for p in packets):
        raise ValueError("device mismatch")
    row = recording(packets, session, participant, link.room, label)
    row["link_metadata"] = asdict(link)
    if all(p.rssi_dbm is not None for p in packets):
        row["min_rssi"] = min(p.rssi_dbm for p in packets)
    return row


def excursion(x: list, center: tuple) -> float:
    return max(median(abs(a-b) for a, b in zip(frame, center)) for frame in x)


class Engine:
    def __init__(self, link: Link, settings: Settings = Settings()):
        self.link, self.settings = link, settings
        self.profile = self.anchor = None
        self.version = self.strikes = 0
        self.state, self.reason = REQUIRED, "no_profile"
        self.latched = False
        self.used = set()

    def restore(self, profile: Profile) -> None:
        if profile.link != self.link or profile.quality < self.settings.min_quality or not profile.usable:
            raise ValueError("incompatible profile")
        self.version = max(self.version, profile.version)
        self.profile = self.anchor = profile
        self.used.add(profile.session)
        self.strikes, self.latched = 0, False
        self.state, self.reason = VALID, "restored"

    def calibrate(self, row: dict, *, vacant: bool, emergency=False,
                  suspected=False, uncertain=False) -> Profile:
        self.state = BUSY
        try:
            p = measure(row, self.link, self.settings, self.version+1)
            if (vacant is not True or emergency or suspected or uncertain or p.session in self.used
                    or len(row["frames"]) < self.settings.seconds*RATE or not p.usable
                    or p.quality < self.settings.min_quality or p.consistency < .5
                    or excursion(validate(row), p.center) >= self.settings.motion):
                raise ValueError("unsafe or insufficient baseline")
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            self.state, self.reason = POOR, "rejected_baseline"
            raise ValueError(self.reason) from exc
        self.restore(p)
        self.reason = "new_baseline"
        return p

    def process(self, row: dict, predict: Callable, *, vacant=False, emergency=False,
                suspected=False, uncertain=False) -> dict:
        """Process a complete independent clip, preserving the untouched Phase 4 timeline."""
        try:
            raw = infer(row, predict)
        except (IndexError, KeyError, TypeError, OverflowError):
            raw = [dict(state="degraded", label="unknown", reason="malformed recording")]
        result = dict(raw=raw, adaptive=[], updated=False, quality=0, drift=None,
                      review=suspected or emergency, loss=None)
        cfg, base = self.settings, self.profile
        try:
            frames = row["frames"]
            span = frames[-1][0]-frames[0][0]+1
            if span > 0:
                result["loss"] = max(row.get("packet_loss", 0), 1-len(frames)/span, 0)
            p = measure(row, self.link, cfg, self.version+1)
            x = validate(row)
        except (KeyError, IndexError, TypeError, ValueError):
            self.state, self.reason = POOR, "invalid_or_unstable_link"
            return dict(result, state=self.state, reason=self.reason, review=True)
        result.update(quality=p.quality, loss=p.loss)
        if base is None:
            self.state, self.reason = REQUIRED, "no_profile"
            return dict(result, state=self.state, reason=self.reason, review=True)
        delta = median(abs(a-b) for a, b in zip(self.anchor.center, p.center))
        peak = excursion(x, base.center)
        limit = min(cfg.motion, cfg.noise_multiplier*max(1, median(base.noise)))
        result.update(drift=delta, threshold=limit, version=base.version)
        if delta >= cfg.drift:
            self.strikes += 1
        else:
            self.strikes = 0
        self.latched |= delta >= cfg.step or self.strikes >= cfg.persistence
        if p.loss:
            self.state, self.reason = POOR, "packet_loss"
        elif peak >= cfg.motion and not self.latched:
            self.state, self.reason = RECAL, "sudden_disturbance"
        elif not p.usable or p.quality < cfg.min_quality:
            self.state, self.reason = POOR, "loss_or_instability"
        elif self.latched:
            self.state, self.reason = RECAL, "step_or_persistent_drift"
        elif peak >= limit or delta >= cfg.drift:
            self.state, self.reason = RECAL, "transient_or_drift"
        else:
            self.state, self.reason = VALID, "stable"

        # Adaptive scores are advisory. They cannot veto raw events.
        detector = Detector()
        for i in range(0, len(x)-SIZE+1, HOP):
            clip = base.transform(x[i:i+SIZE])
            result["adaptive"].append(detector.update(
                frames[i+SIZE-1][1], predict(clip), list(map(fmean, clip))))
        decisions = raw + result["adaptive"]
        unsafe = any(r["state"] != "monitoring" or r["label"] != "empty_room"
                     for r in decisions)
        result["review"] |= self.state != VALID or any(
            r["state"] != "monitoring" or r["label"] in ("unknown", "fall_like")
            for r in decisions) or uncertain
        if (self.state == VALID and vacant is True and not unsafe and not result["review"]
                and p.session not in self.used and len(x) >= cfg.seconds*RATE
                and p.consistency >= .5 and all(p.reliability)
                and max(abs(a-b) for a, b in zip(p.center, self.anchor.center)) < cfg.drift):
            def blend(key):
                return tuple((1-cfg.alpha)*a+cfg.alpha*b
                             for a, b in zip(getattr(base, key), getattr(p, key)))
            self.profile = replace(p, **{key: blend(key) for key in
                                   ("center", "variance", "noise", "reliability")})
            self.version = p.version
            result["updated"] = True
        self.used.add(p.session)
        return dict(result, state=self.state, reason=self.reason)
