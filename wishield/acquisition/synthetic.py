"""Stream simulated I/Q fixtures as JSON Lines. No device access."""

import argparse
from collections.abc import Iterator
import json
import math
import random

from .packet import Packet, decode

ACTIVITIES = ("empty_room", "standing", "walking", "sitting", "lying_down",
              "fall_like", "running_water", "environmental_noise")


def _pattern(activity: str, t: float, offset: float, rng: random.Random) -> float:
    """Arbitrary amplitude envelopes, with t and midpoint offset in seconds."""
    cycle = math.tau * t
    if activity == "standing":
        return 3 * math.sin(0.4 * cycle)
    if activity == "walking":
        return 15 * math.sin(1.75 * cycle) + 5 * math.sin(3.5 * cycle)
    if activity == "sitting":
        return -8 * math.tanh(5 * offset)
    if activity == "lying_down":
        return -14 * math.tanh(1.8 * offset)
    if activity == "fall_like":
        return 38 * math.exp(-100 * offset**2) + 9 * math.tanh(20 * offset)
    if activity == "running_water":
        return 6 * math.sin(11 * cycle) + rng.uniform(-7, 7)
    if activity == "environmental_noise":
        return rng.uniform(-19, 19)
    return 0.0


def packets(**options: object) -> Iterator[Packet]:
    for frame in frames(**options):
        yield decode(frame)


def frames(
    count: int = 5, *, bins: int = 32, rate_hz: int = 100, seed: int = 0,
    activity: str = "baseline"
) -> Iterator[dict[str, object]]:
    """Yield deterministic synthetic frames using a relative microsecond clock."""
    if activity not in (*ACTIVITIES, "baseline"):
        raise ValueError("unknown activity")
    if any(type(x) is not int for x in (count, bins, rate_hz, seed)):
        raise ValueError("integer parameters required")
    if count < 1:
        raise ValueError("count must be positive")
    if not 1 <= bins <= 1024:
        raise ValueError("bins must be between 1 and 1024")
    if not 1 <= rate_hz <= 1_000_000:
        raise ValueError("rate_hz must be between 1 and 1000000")

    rng = random.Random(seed)
    phases = [rng.uniform(-math.pi, math.pi) for _ in range(bins)]
    for sequence in range(count):
        # A slow phase wobble plus bounded noise exercises complex data paths.
        wobble = 0.25 * math.sin(math.tau * sequence / rate_hz)
        delta = _pattern(activity, sequence / rate_hz, (sequence - count / 2) / rate_hz, rng)
        iq = []
        for phase in phases:
            amplitude = 64 + delta * (0.8 + 0.2 * math.cos(phase))
            angle = phase + (0 if activity == "empty_room" else wobble) + delta / 80
            iq.append([
                round(amplitude * math.cos(angle)) + rng.randint(-3, 3),
                round(amplitude * math.sin(angle)) + rng.randint(-3, 3),
            ])
        yield {
            "schema": "wishield.synthetic.v1",
            "source": "simulated",
            "seed": seed,
            "activity": activity,
            "device_id": "fixture",
            "subcarriers": list(range(bins)),
            "sequence": sequence,
            "timestamp_us": sequence * 1_000_000 // rate_hz,
            "rate_hz": rate_hz,
            "link_id": "synthetic-01",
            "channel": None,
            "bandwidth_mhz": None,
            "rssi_dbm": None,
            "agc_gain": None,
            "fft_gain": None,
            "valid": True,
            "sample_layout": "signed_i8_iq_pairs",
            "bin_count": bins,
            "length_bytes": 2 * bins,
            "iq": iq,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--bins", type=int, default=32)
    parser.add_argument("--rate-hz", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--activity", choices=(*ACTIVITIES, "baseline"), default="baseline")
    args = parser.parse_args()
    try:
        for frame in frames(**vars(args)):
            print(json.dumps(frame, separators=(",", ":")))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
