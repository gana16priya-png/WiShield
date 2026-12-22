"""Train, reload and benchmark original offline classifiers."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from . import cnn, forest
from .data import CARRIERS, FALL, HOP, LABELS, RATE, SIZE, fixtures, load, split, recording
from ..acquisition.synthetic import packets
from .events import Policy, infer

MODELS = {"forest": forest, "cnn": cnn}
PREPROCESS = dict(rate_hz=RATE, size=SIZE, hop=HOP, carriers=list(CARRIERS),
                  input="amplitude", cnn_offset=64, cnn_scale=16, features="v1")


def write(path, value):
    path.write_text(json.dumps(value, allow_nan=False, separators=(",", ":")), encoding="utf8")


def restore(path):
    obj = json.loads(path.read_text(encoding="utf8"))
    if obj["preprocess"] != PREPROCESS or obj["labels"] != list(LABELS):
        raise ValueError("model contract mismatch")
    return lambda x: MODELS[obj["kind"]].predict(obj["weights"], x)


def metrics(actual, predicted):
    k = len(LABELS)
    matrix = [[0]*k for _ in LABELS]
    for y, guess in zip(actual, predicted, strict=True):
        matrix[y][guess] += 1
    total = len(actual)
    if not total or any(not sum(row) for row in matrix):
        raise ValueError("need every class")
    tp = [matrix[i][i] for i in range(k)]
    precision = [v/max(1, sum(col)) for v, col in zip(tp, zip(*matrix))]
    recall = [v/sum(row) for v, row in zip(tp, matrix)]
    f1 = [2*p*r/(p+r) if p+r else 0 for p, r in zip(precision, recall)]
    fp = sum(row[FALL] for row in matrix)-tp[FALL]
    fn = sum(matrix[FALL])-tp[FALL]
    tn = total-fp-fn-tp[FALL]
    return dict(accuracy=sum(tp)/total, precision=sum(precision)/k, recall=sum(recall)/k,
                f1=sum(f1)/k, sensitivity=recall[FALL], specificity=tn/(tn+fp),
                tp=tp[FALL], tn=tn, fp=fp, fn=fn, matrix=matrix)


def evaluate(path, samples):
    predict = restore(path)
    predict(samples[0].x)
    times, guesses = [], []
    for sample in samples:
        start = perf_counter_ns()
        scores = predict(sample.x)
        times.append((perf_counter_ns()-start)/1e6)
        guesses.append(scores.index(max(scores)))
    result = metrics([s.label for s in samples], guesses)
    result.update(bytes=path.stat().st_size, median_ms=median(times),
                  p95_ms=sorted(times)[int(0.95*(len(times)-1))])
    return result


def demo_clip():
    stream = packets(count=256, rate_hz=RATE, bins=8, activity="fall_like", seed=-777)
    return recording(stream, "synthetic-demo", "demo", "demo", "fall_like")


def train(args):
    rows = load(args.data) if args.data else list(fixtures(args.seed))
    folds = split(rows, args.seed)
    source = rows[0]["source"]
    if source != "simulated" and not args.authorized_data:
        raise ValueError("hardware training requires separately authorized data")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    options = {key: getattr(args, key) for key in
               ("seed", "trees", "depth", "leaf", "candidates", "epochs",
                "filters", "batch", "lr", "patience")}

    def save(kind, weights, epoch=None):
        write(out/(kind+".json"), dict(kind=kind, source=source, weights=weights,
              epoch=epoch, labels=LABELS, preprocess=PREPROCESS, settings=options))

    save("forest", forest.train(folds["train"], args.seed, args.trees,
                               args.depth, args.leaf, args.candidates))
    history, best = cnn.train(folds["train"], folds["validation"], args.seed,
                              lambda weights, epoch: save("cnn", weights, epoch),
                              args.filters, args.epochs, args.patience, args.batch, args.lr)
    results = {kind: evaluate(out/(kind+".json"), folds["test"]) for kind in MODELS}
    weights = json.loads((out/"cnn.json").read_text())["weights"]
    results["cnn"]["parameters"] = sum(len(row) for layer in weights for row in layer)
    report = dict(source=source, settings=options, labels=LABELS, preprocessing=PREPROCESS,
                  counts={k: len(v) for k, v in folds.items()},
                  sessions={k: sorted({s.session for s in v}) for k, v in folds.items()},
                  history=history, best_epoch=best, results=results, policy=asdict(Policy()))
    write(out/"metrics.json", report)
    if source == "simulated":
        from .charts import render
        demo = demo_clip()
        timelines = {kind: infer(demo, restore(out/(kind+".json"))) for kind in MODELS}
        write(out/"timeline.json", timelines)
        render(out, report, timelines, folds["test"])
    print(source, report["counts"], "epochs", len(history), "best", best)
    for name, result in results.items():
        print(name, {k: v for k, v in result.items() if k != "matrix"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    export = commands.add_parser("fixtures")
    export.add_argument("path", type=Path)
    export.add_argument("--seed", type=int, default=17)
    fit = commands.add_parser("train")
    fit.add_argument("--out", type=Path, required=True)
    fit.add_argument("--data", type=Path)
    fit.add_argument("--authorized-data", action="store_true")
    for key, default in dict(seed=17, trees=32, depth=9, leaf=2, candidates=4,
                             epochs=24, filters=8, batch=16, lr=0.01, patience=5).items():
        fit.add_argument("--"+key, type=type(default), default=default)
    run = commands.add_parser("infer")
    run.add_argument("model", type=Path)
    run.add_argument("--data", type=Path)
    run.add_argument("--confidence", type=float, default=0.55)
    run.add_argument("--quiet-windows", type=int, default=3)
    args = parser.parse_args()
    if args.action == "fixtures":
        with args.path.open("x", encoding="utf8") as stream:
            for row in fixtures(args.seed):
                stream.write(json.dumps(row)+"\n")
    elif args.action == "train":
        train(args)
    else:
        predict = restore(args.model)
        policy = Policy(confidence=args.confidence, quiet_windows=args.quiet_windows)
        rows = load(args.data) if args.data else [demo_clip()]
        model_source = json.loads(args.model.read_text(encoding="utf8"))["source"]
        for row in rows:
            if not isinstance(row, dict) or row.get("source") != model_source:
                raise ValueError("recording and model provenance must match")
            for entry in infer(row, predict, policy):
                print(json.dumps(entry))


if __name__ == "__main__":
    main()
