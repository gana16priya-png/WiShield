"""Small temporal CNN with explicit backpropagation and mini-batch Adam."""

import math
import random

from .data import LABELS

K = len(LABELS)
TAPS = 5
WIDTH = TAPS*4
POOLS = 4


def patches(x):
    if len(x) != 64 or any(len(frame) != 4 for frame in x):
        raise ValueError("expected 64 by 4")
    scaled = [(a-64)/16 for frame in x for a in frame]
    return [scaled[i:i+WIDTH] for i in range(0, len(scaled)-WIDTH+1, 8)]


def forward(weights, data):
    kernels, head = weights
    pooled, routes = [], []
    for j, kernel in enumerate(kernels):
        activations = [max(0.0, sum(map(float.__mul__, kernel, patch))+kernel[-1])
                       for patch in data]
        for region in range(POOLS):
            lo, hi = region*len(data)//POOLS, (region+1)*len(data)//POOLS
            peak = max(range(lo, hi), key=activations.__getitem__)
            pooled.append(activations[peak])
            routes.append((j, peak))
    logits = [sum(map(float.__mul__, row, pooled))+row[-1] for row in head]
    top = max(logits)
    scores = [math.exp(z-top) for z in logits]
    total = sum(scores)
    return [p/total for p in scores], pooled, routes


def predict(weights, x):
    return forward(weights, patches(x))[0]


def loss(weights, data):
    return -sum(math.log(max(1e-15, forward(weights, x)[0][y])) for x, y in data)/len(data)


def zeros(weights):
    return [[[0.0]*len(row) for row in layer] for layer in weights]


def accumulate(weights, x, y, grad):
    scores, pooled, routes = forward(weights, x)
    scores[y] -= 1
    for j, error in enumerate(scores):
        grad[1][j][-1] += error
        for k, value in enumerate(pooled):
            grad[1][j][k] += error*value
    for k, (j, i) in enumerate(routes):
        if pooled[k] == 0:
            continue
        error = sum(scores[c]*weights[1][c][k] for c in range(K))
        grad[0][j][-1] += error
        for t, value in enumerate(x[i]):
            grad[0][j][t] += error*value


def train(train_set, validation, seed, checkpoint, filters=8, epochs=24,
          patience=5, batch=16, lr=0.01):
    if min(filters, epochs, patience, batch) < 1 or not 0 < lr <= 1:
        raise ValueError("invalid network settings")
    rng = random.Random(seed)

    def layer(width, units):
        return [[rng.gauss(0, math.sqrt(2/width)) for _ in range(width)]+[0.0]
                for _ in range(units)]

    weights = [layer(WIDTH, filters), layer(POOLS*filters, K)]
    m, v = zeros(weights), zeros(weights)
    training = [(patches(s.x), s.label) for s in train_set]
    valid = [(patches(s.x), s.label) for s in validation]
    history = []
    step, best_epoch, best = 0, 0, math.inf
    for epoch in range(1, epochs+1):
        rng.shuffle(training)
        for start in range(0, len(training), batch):
            chunk = training[start:start+batch]
            grad = zeros(weights)
            for x, y in chunk:
                accumulate(weights, x, y, grad)
            step += 1
            scale = lr*math.sqrt(1-0.999**step)/(1-0.9**step)
            for l, matrix in enumerate(weights):
                for j, row in enumerate(matrix):
                    for k in range(len(row)):
                        g = grad[l][j][k]/len(chunk)
                        m[l][j][k] = 0.9*m[l][j][k]+0.1*g
                        v[l][j][k] = 0.999*v[l][j][k]+0.001*g*g
                        row[k] -= scale*m[l][j][k]/(math.sqrt(v[l][j][k])+1e-8)
        valid_loss = loss(weights, valid)
        history.append([loss(weights, training), valid_loss])
        if valid_loss < best:
            best, best_epoch = valid_loss, epoch
            checkpoint(weights, epoch)
        if epoch-best_epoch >= patience:
            break
    return history, best_epoch
