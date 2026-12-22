"""Synthetic overlays on the existing packet generator. No measured signatures."""
from dataclasses import replace
import math
import random

from ..acquisition.synthetic import packets
from ..calibration.engine import capture
from ..ml.data import RATE

EFFECTS = ("clean", "tap", "shower", "door", "fan", "reflection", "drift",
           "fluctuation", "loss", "unstable")


def disturbed(activity: str, effect: str, seed: int, count: int = 256):
    if effect not in EFFECTS:
        raise ValueError("unknown effect")
    rng = random.Random(seed+92000)
    for p in packets(activity=activity, count=count, seed=seed, rate_hz=RATE, bins=8):
        i = p.sequence
        if effect == "loss" and i % 31 == 7:
            continue
        t = i/RATE
        common = rng.uniform(-1, 1)
        samples = []
        for j, z in enumerate(p.samples):
            local = rng.uniform(-1, 1)
            delta = {
                "clean": 0,
                "tap": 5*math.sin(math.tau*9*t)+4*common,
                "shower": 9*common+8*local,
                "fan": 6*math.sin(math.tau*12*t+.1*j),
                "door": 16*(1.6 <= t < 3.4),
                "reflection": 9*math.cos(j+t*3),
                "drift": 2*t,
                "fluctuation": 12*local,
                "loss": 0,
                "unstable": 3*local,
            }[effect]
            v = z*(1+delta/max(1, abs(z)))
            samples.append(complex(round(v.real), round(v.imag)))
        weak = effect == "unstable" and i % 5 == 0
        yield replace(p, samples=tuple(samples), activity=f"simulated/{activity}/{effect}",
                      rssi_dbm=-94 if weak else None if effect != "unstable" else -65,
                      timestamp_us=p.timestamp_us+9000*weak)


def scenario(link, activity: str, effect: str, seed: int) -> dict:
    if link.source != "simulated":
        raise ValueError("synthetic link required")
    row = capture(disturbed(activity, effect, seed), link, f"bath-sim-{seed}",
                  f"virtual-{seed}", activity)
    row["simulation"] = dict(effect=effect, seed=seed, activity=activity)
    return row
