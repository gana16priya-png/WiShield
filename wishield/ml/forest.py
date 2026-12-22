"""Bootstrap CART forest, Gini splits and leaf probability averaging."""

import random

from .data import LABELS, vector

K = len(LABELS)


def train(samples, seed, trees=32, depth=9, leaf=2, candidates=4):
    if min(trees, depth, leaf, candidates) < 1:
        raise ValueError("positive forest settings required")
    rng = random.Random(seed)
    x = [vector(s.x) for s in samples]
    y = [s.label for s in samples]

    def grow(ids, level):
        counts = [0]*K
        for i in ids:
            counts[y[i]] += 1
        n = len(ids)
        prediction = [v/n for v in counts]
        if level >= depth or max(counts) == n or n < 2*leaf:
            return prediction
        best, rule = sum(v*v for v in counts)/n, None
        for j in rng.sample(range(len(x[0])), min(candidates, len(x[0]))):
            order = sorted(ids, key=lambda i: x[i][j])
            left, right = [0]*K, counts.copy()
            a, b = 0, sum(v*v for v in right)
            for m, i in enumerate(order[:-1], 1):
                c = y[i]
                a += 2*left[c]+1
                b += 1-2*right[c]
                left[c] += 1
                right[c] -= 1
                low, high = x[i][j], x[order[m]][j]
                if min(m, n-m) < leaf or low == high:
                    continue
                score = a/m + b/(n-m)
                if score > best:
                    best, rule = score, (j, (low+high)/2, order, m)
        if rule is None:
            return prediction
        j, cut, order, m = rule
        return [j, cut, grow(order[:m], level+1), grow(order[m:], level+1)]

    return [grow(rng.choices(range(len(y)), k=len(y)), 0) for _ in range(trees)]


def predict(model, clip):
    x = vector(clip)
    scores = [0.0]*K
    for node in model:
        while len(node) == 4:
            node = node[2 if x[node[0]] <= node[1] else 3]
        for i, value in enumerate(node):
            scores[i] += value / len(model)
    return scores
