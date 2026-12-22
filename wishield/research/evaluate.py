"""Held-out trial replay and descriptive paired edge comparison."""
import argparse
import csv
from dataclasses import asdict
import json
from math import sqrt
from pathlib import Path
from statistics import median

from ..bathroom.monitor import replay
from ..calibration.engine import Engine
from ..calibration.profile import Link
from ..ml import cnn
from ..ml.data import load, SIZE, HOP
from .collect import private_path
from .train import check, digest, write


def trial(row, arm, times):
    first, last = (row["frames"][i][1] for i in (0, -1))
    onset = row.get("onset_us")
    positive = row["label"] == "fall_like"
    if positive and (onset is None or not first <= onset <= last):
        raise ValueError("independent marker required")
    match = next((t for t in sorted(times) if positive and onset <= t <= onset+10_000_000), None)
    result = ("TP" if match is not None else "FN") if positive else ("FP" if times else "TN")
    return dict(source=row["source"], session=row["session_id"], segment=row["segment"],
                room=row["room_id"], task=row["task"], arm=arm, result=result,
                duration_s=(last-first+20000)/1e6, unmatched=len(times)-int(match is not None),
                delay_ms=None if match is None else (match-onset)/1000,
                session_gap_fraction=row["gap_fraction"])


def summary(records):
    def ratio(a,b):
        return a/b if b else None
    tp,tn,fp,fn = [sum(r["result"] == k for r in records) for k in ("TP","TN","FP","FN")]
    delays = [r["delay_ms"] for r in records if r["delay_ms"] is not None]
    hours = sum(r["duration_s"] for r in records)/3600
    n = tp+fn
    interval = None
    if n:
        z = 1.96
        radius = z*sqrt(tp*fn/n+z*z/4)
        interval = [(tp+z*z/2+s*radius)/(n+z*z) for s in (-1,1)]
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,accuracy=ratio(tp+tn,len(records)),
                precision=ratio(tp,tp+fp),recall=ratio(tp,n),sensitivity=ratio(tp,n),
                sensitivity_wilson95=interval,specificity=ratio(tn,tn+fp),
                f1=ratio(2*tp,2*tp+fp+fn),fpr=ratio(fp,tn+fp),fnr=ratio(fn,n),
                hours=hours,false_alarms_per_hour=ratio(sum(r["unmatched"] for r in records),hours),
                median_delay_ms=median(delays) if delays else None)


def link(r):
    return Link(r["room_id"],r["kind"],r["device"]+"-tx",r["device"]+"-rx",
                r["link"],r["source"],r["channel"],r["bandwidth"],r["placement"])


def complete_edge(row):
    """Require a full time/sequence-matched grid. Exclude partial telemetry."""
    reports = row["edge"]
    expected = [tuple(frame[:2]) for frame in row["frames"][SIZE-1::HOP]]
    return bool(reports) and expected == [(r["sequence"],r["time_us"]) for r in reports] and all(
        r["boot"] == row["boot"] and r["model"] == 901 and r["mode"] == 3 and
        r["state"] in (1,2,3) and r["lost"] == reports[0]["lost"] for r in reports)


def compare(row, quiet, predict):
    key = link(row)
    if (link(quiet)!=key or quiet["label"]!="empty_room" or quiet["gap_fraction"]
            or quiet["started_ns"]>=row["started_ns"] or quiet["session_id"]==row["session_id"]):
        raise ValueError("need separate prior clean baseline")
    results = []
    for arm in "ABCD":
        engine = Engine(key)
        if arm in "BD":
            engine.calibrate(dict(quiet,link_metadata=asdict(key)),vacant=True)
        out = replay(dict(row,link_metadata=asdict(key)),predict,engine,arm)
        result = trial(row,arm,out["events"])
        result["review"] = out["review"]
        results.append(result)
    reports = row["edge"]
    if complete_edge(row):
        result = trial(row,"E901",[r["time_us"] for r in reports if r["state"]==3])
        result["review"] = True
        results.append(result)
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("data","baselines","run","out"):
        p.add_argument("--"+field,type=Path,required=True)
    p.add_argument("--verified-vacant",action="store_true",required=True)
    args = p.parse_args()
    run = json.loads((args.run/"run.json").read_text())
    if run["source"]=="hardware":
        for path in (args.run,args.data,args.baselines,args.out):
            private_path(path)
    model = args.run/"cnn.json"
    if digest(args.data)!=run["dataset_sha256"] or digest(model)!=run["artifacts"]["cnn.json"]:
        raise ValueError("run mismatch")
    weights = json.loads(model.read_text())["weights"]
    rows, quiet = load(args.data), load(args.baselines)
    check(rows+quiet)
    if {r["session_id"] for r in rows} & {r["session_id"] for r in quiet}:
        raise ValueError("baseline leakage")
    records, telemetry = [], []
    for row in rows:
        if row["session_id"] not in run["sessions"]["test"]:
            continue
        candidates = [q for q in quiet if link(q)==link(row) and q["started_ns"]<row["started_ns"]]
        baseline = max(candidates,key=lambda q:q["started_ns"])
        records.extend(compare(row,baseline,lambda x:cnn.predict(weights,x)))
        telemetry.extend(row["edge"])
    if not records:
        raise ValueError("no held-out trials")
    args.out.mkdir(parents=True,exist_ok=False)
    for name,group in (("trials",records),("failures",[r for r in records
                         if r["result"]=="FN" or r["unmatched"]])):
        with (args.out/(name+".csv")).open("x",newline="") as f:
            writer = csv.DictWriter(f,fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(group)
    arms = {k:summary([r for r in records if r["arm"]==k])
            for k in sorted({r["arm"] for r in records})}
    paired = {(r["session"],r["segment"]) for r in records if r["arm"]=="E901"}
    host = [r for r in records if r["arm"]=="D" and (r["session"],r["segment"]) in paired]
    write(args.out/"metrics.json",dict(source=run["source"],version=run["version"],
          paired_host_D=summary(host) if host else None,paired_trials=len(host),
          baseline_sha256=digest(args.baselines),arms=arms,edge_reports=len(telemetry),
          min_free_heap=min((e["heap_free"] for e in telemetry),default=None),
          median_edge_us=median(e["latency_us"] for e in telemetry) if telemetry else None))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 270">',
           '<rect width="600" height="270" fill="white"/>',
           f'<text x="20" y="26">{run["source"]} / binary trial accuracy (0–1)</text>']
    for i,(arm,m) in enumerate(arms.items()):
        y = 45+i*42
        svg.append(f'<rect x="80" y="{y}" width="{400*m["accuracy"]}" height="22" fill="#005c78"/>')
        svg.append(f'<text x="20" y="{y+17}">{arm}</text><text x="495" y="{y+17}">{m["accuracy"]:.3f}</text>')
    (args.out/"accuracy.svg").write_text("\n".join(svg+["</svg>"]),encoding="utf8")


if __name__=="__main__":
    main()
