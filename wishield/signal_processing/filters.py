"""Finite, offline time-domain operations."""

from collections.abc import Iterable, Iterator
import math
from statistics import fmean, median, pstdev


def finite(values: Iterable[float]) -> list[float]:
    x = list(values)
    if not x or any(type(v) not in (int, float) or not math.isfinite(v) for v in x):
        raise ValueError("nonempty finite series required")
    return x


def hampel(values: Iterable[float], radius: int = 3, threshold: float = 3) -> list[float]:
    x = finite(values)
    if type(radius) is not int or radius < 1 or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("invalid Hampel parameters")
    result = []
    for i, value in enumerate(x):
        neighborhood = x[max(0, i - radius):i + radius + 1]
        center = median(neighborhood)
        mad = median(abs(v - center) for v in neighborhood)
        result.append(center if abs(value - center) > threshold * 1.4826 * mad else value)
    return result


def smooth(values: Iterable[float], width: int = 5) -> list[float]:
    x = finite(values)
    if type(width) is not int or width <= 0 or width % 2 == 0:
        raise ValueError("smoothing width must be positive and odd")
    r = width // 2
    return [fmean(x[max(0, i-r):i+r+1]) for i in range(len(x))]


def normalize(values: Iterable[float]) -> list[float]:
    x = finite(values)
    mean, scale = fmean(x), pstdev(x)
    return [(v - mean) / scale if scale else 0.0 for v in x]


def windows(values: Iterable[float], size: int, hop: int) -> Iterator[tuple[int, list[float]]]:
    x = finite(values)
    if any(type(v) is not int or v <= 0 for v in (size, hop)):
        raise ValueError("positive window and hop required")
    for start in range(0, len(x) - size + 1, hop):
        yield start, x[start:start+size]


def features(values: Iterable[float]) -> dict[str, float]:
    x = finite(values)
    return dict(mean=fmean(x), median=median(x), std=pstdev(x), minimum=min(x),
                maximum=max(x), peak_to_peak=max(x)-min(x),
                rms=math.sqrt(fmean(v*v for v in x)))
