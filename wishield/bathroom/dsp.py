"""Independent transforms on one Phase 4 amplitude window."""
from itertools import combinations
from math import log2, sqrt
from statistics import correlation, fmean, median, pvariance

from ..ml.data import RATE, SIZE, HOP
from ..signal_processing.spectral import fft, _fft

METHODS = ("adaptive", "haar", "pca", "weight", "frequency", "robust")


def analyze(x: list) -> dict:
    trace = list(map(fmean, x))
    cols = list(zip(*x))
    power = [a*a for _, a in fft([a-fmean(trace) for a in trace], RATE, hann=True)[1:]]
    total = sum(power) or 1
    probs = [v/total for v in power]
    entropy = -sum(p*log2(p) for p in probs if p)/log2(len(power))
    high = sum(p for k, p in enumerate(probs, 1) if k*RATE/SIZE >= 8)
    corr = fmean(correlation(a,b) if max(a)>min(a) and max(b)>min(b) else 0
                 for a,b in combinations(cols, 2))
    short = pvariance(trace[-HOP:])
    long = pvariance(trace)
    rapid = max(abs(a-b) for a,b in zip(trace, trace[8:]))
    variation = fmean(abs(a-b) for a,b in zip(trace, trace[1:]))
    sustained = sum(pvariance(trace[i:i+HOP]) > 8 for i in range(0,SIZE,HOP))/4
    likelihood = min(1, variation/4)*(.35*high+.2*entropy+.15*(1-abs(corr))
                                      +.15*sustained+.15*min(1, short/(long+1)))
    quality = sum(0 < pvariance(c) < 600 for c in cols)/len(cols)
    return dict(likelihood=likelihood, quality=quality, rapid=rapid, short=short,
                long=long, entropy=entropy, high=high, correlation=corr,
                variation=variation, sustained=sustained, power=power)


def principal(x):
    """Remove the dominant centered spatial projection by power iteration."""
    means = list(map(fmean, zip(*x)))
    rows = [[a-b for a,b in zip(row, means)] for row in x]
    def dot(a,b):
        return sum(u*v for u,v in zip(a,b))
    axis = max(rows, key=lambda r: dot(r,r))
    for _ in range(12):
        scores = [dot(r,axis) for r in rows]
        axis = [dot(c,scores) for c in zip(*rows)]
        norm = sqrt(dot(axis,axis)) or 1
        axis = [v/norm for v in axis]
    return [[a-dot(r,axis)*v for a,v in zip(row,axis)] for r,row in zip(rows,x)]


def filter_window(x: list, method: str, likelihood: float, weights: tuple) -> list:
    if method == "pca":
        return principal(x)
    if method not in METHODS:
        raise ValueError("unknown filter")

    def column(c, weight):
        if method == "adaptive":
            out = [c[0]]
            for a in c[1:]:
                out.append(out[-1]+(1-.8*likelihood)*(a-out[-1]))
            return out
        if method == "weight":
            return [64+(a-64)*weight for a in c]
        if method == "frequency":
            spec = [v.conjugate() if min(k,SIZE-k)*RATE/SIZE < 8 else 0
                    for k,v in enumerate(_fft(c))]
            return [v.real/SIZE for v in _fft(spec)]
        if method == "robust":
            return [median(c[max(0,i-2):i+3]) for i in range(SIZE)]
        out = []
        for a,b in zip(c[::2],c[1::2]):
            low, detail = (a+b)/2, (a-b)/2
            if abs(detail) < 4:
                detail = 0
            out.extend((low+detail, low-detail))
        return out

    return list(map(list, zip(*(column(c,w) for c,w in zip(zip(*x), weights, strict=True)))))
