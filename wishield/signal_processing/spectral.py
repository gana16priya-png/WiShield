"""One-sided amplitude spectra in cycles per second."""

from collections.abc import Iterable
import cmath
import math
from statistics import fmean

from .filters import finite, windows


def _fft(x: list[float]) -> list[complex]:
    n = len(x)
    if n == 1:
        return [complex(x[0])]
    even, odd = _fft(x[::2]), _fft(x[1::2])
    rotated = [v * cmath.exp(-2j * math.pi * k / n) for k, v in enumerate(odd)]
    return ([a+b for a, b in zip(even, rotated)] +
            [a-b for a, b in zip(even, rotated)])


def fft(values: Iterable[float], rate_hz: float, *, hann: bool = False) -> list[tuple[float, float]]:
    x = finite(values)
    n = len(x)
    if not math.isfinite(rate_hz) or rate_hz <= 0 or n < 2 or n & (n-1):
        raise ValueError("positive rate and power-of-two FFT length >= 2 required")
    weights = [0.5 - 0.5 * math.cos(math.tau*i/n) for i in range(n)] if hann else [1.0]*n
    transform = _fft([v*w for v, w in zip(x, weights)])
    gain = sum(weights)
    return [(k*rate_hz/n, abs(transform[k]) * (1 if k in (0, n//2) else 2) / gain)
            for k in range(n//2+1)]


def stft(values: Iterable[float], rate_hz: float, size: int = 64,
         hop: int = 16) -> list[tuple[float, list[tuple[float, float]]]]:
    result = []
    for start, segment in windows(values, size, hop):
        center = fmean(segment)
        spectrum = fft([v-center for v in segment], rate_hz, hann=True)
        result.append(((start + (size-1)/2) / rate_hz, spectrum))
    if not result:
        raise ValueError("no complete STFT window")
    return result
