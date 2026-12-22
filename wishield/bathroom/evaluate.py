"""Frozen Phase 4 CNN. Synthetic sessions only."""
import argparse
import json
from pathlib import Path
from statistics import fmean, median
from time import perf_counter

from ..calibration.engine import Engine
from ..calibration.evaluate import fixture
from ..calibration.profile import Link
from ..ml.data import validate
from ..ml.run import restore
from ..visualize import heat
from ..calibration.evaluate import plot
from .simulation import scenario, EFFECTS
from .monitor import replay, Mode
from .dsp import METHODS, filter_window, analyze

ONSET = 2_400_000


def summarize(rows):
    tp = sum(r["hit"] for r in rows)
    pos = sum(r["fall"] for r in rows)
    neg = len(rows)-pos
    fp = sum(bool(r["events"]) and not r["fall"] for r in rows)
    alarms = sum(len(r["events"])-r["hit"] for r in rows)
    delays = [r["delay_ms"] for r in rows if r["hit"]]
    return dict(tp=tp, fp=fp, fn=pos-tp, alarms=alarms, recall=tp/pos,
                precision=tp/(tp+alarms) if tp+alarms else None,
                f1=2*tp/(tp+pos+alarms), fpr=fp/neg, fnr=1-tp/pos,
                latency_ms=median(delays) if delays else None,
                host_ms=median(r["host_ms"] for r in rows),
                retention=median(r["retention"] for r in rows if r["fall"] and r["retention"] is not None))


def swing(trace):
    return max(abs(a-b) for a,b in zip(trace, trace[8:]))


def report(example, profile, summary, retention):
    x, result = example
    timeline = result["timeline"]
    raw = list(map(fmean,x))
    denoised = timeline[0]["trace"]+sum([w["trace"][-16:] for w in timeline[1:]],[])
    html = """<!doctype html><meta charset=utf-8><title>WiShield | Synthetic interference</title>
    <style>body{font:17px system-ui;max-width:900px;margin:auto;color:#14384a}svg{width:100%;background:#eef4f7}
    figure{margin:32px 0}footer{font-size:14px}</style><h1>Simulated shower and fall-like pulse</h1>
    Offline software checks only. Pulse center 2.56 s. No measured water signatures."""
    html += plot("Amplitude", {"Raw":raw,"Adaptive":denoised}, "0 to 5.10 s / overlapping filter tails")
    html += heat(list(zip(*(w["stats"]["power"] for w in timeline))), "Window spectra",
                 "0.78 to 25 Hz from bottom up", "13 windows / squared amplitude 0 to 30, clipped",0,30)
    for name, values in (("Interference likelihood",[w["stats"]["likelihood"] for w in timeline]),
                         ("Fall score",[w["confidence"] for w in timeline])):
        html += plot(name,{name:values},"Window ends 1.26 to 5.10 s")
    html += heat([[v] for v in profile.reliability],"Calibration reliability","Bins 2 to 5 bottom up",
                 "Single washroom profile / 0 dark to 1 light",0,1)
    clip = x[96:160]
    html += plot("Failure case / common motion removed",{"Raw":list(map(fmean,clip)),
                 "PCA":list(map(fmean,filter_window(clip,"pca",0,profile.reliability)))},
                 "Frames 96 to 159")
    for title, items in (("Event F1",{k:v["f1"] for k,v in summary.items()}),
                         ("Median peak change ratio",retention)):
        html += f"<h2>{title}</h2>"
        for k,v in items.items():
            html += f'<p>{k} {v:.3f}</p><div style="height:10px;background:#087f78;width:{min(100,v*100)}%"></div>'
    return html


def run(out: Path):
    predict = restore(Path("runs/phase4/cnn.json"))
    link = Link("sim-bath","washroom","stim","fixture","synthetic-01")
    engine = Engine(link)
    profile = engine.calibrate(fixture(link,620000),vacant=True)
    rows = {a:[] for a in (*"ABCD", *METHODS)}
    ratios = {m:[] for m in METHODS}
    for j,effect in enumerate(EFFECTS):
        for k,activity in enumerate(("empty_room","walking","sitting","lying_down","fall_like")):
            seed = 630000+10*j+k
            row = scenario(link,activity,effect,seed)
            fall = activity == "fall_like"
            for arm in rows:
                start = perf_counter()
                result = (replay(row,predict,engine,"C",Mode(method=arm)) if arm in METHODS
                          else replay(row,predict,engine,arm))
                elapsed = (perf_counter()-start)*1000
                matched = [t for t in result["events"] if t >= ONSET]
                hit = int(fall and bool(matched))
                ratio = None
                if fall and result["timeline"]:
                    x = validate(row)
                    clip = x[96:160]
                    peak = swing(list(map(fmean,clip)))
                    ratio = swing(result["timeline"][6]["trace"])/peak
                    if arm == "D":
                        if effect == "shower":
                            example = x,result
                        for method in METHODS:
                            y = filter_window(clip,method,analyze(clip)["likelihood"],profile.reliability)
                            ratios[method].append(swing(list(map(fmean,y)))/peak)
                rows[arm].append(dict(seed=seed, effect=effect, activity=activity, fall=fall,
                    events=result["events"], hit=hit, delay_ms=(matched[0]-ONSET)/1000 if hit else None,
                    host_ms=elapsed, retention=ratio, degraded=not result["timeline"]))
    summary = {a:summarize(batch) for a,batch in rows.items()}
    retention = {k:median(v) for k,v in ratios.items()}
    out.mkdir(parents=True,exist_ok=False)
    (out/"metrics.json").write_text(json.dumps(dict(summary=summary,ratios=ratios,rows=rows),indent=2))
    (out/"report.html").write_text(report(example,profile,summary,retention),encoding="utf8")
    print(summary,retention)
    for a,batch in rows.items():
        print(a,[r["effect"] for r in batch if r["hit"]],sum(r["degraded"] for r in batch))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
