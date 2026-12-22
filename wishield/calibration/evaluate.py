"""Leave one room out with dedicated, pre-activity vacancy recordings."""

import argparse
import json
from pathlib import Path
from statistics import fmean

from ..acquisition.synthetic import packets, ACTIVITIES
from ..ml import forest
from ..ml.data import Sample, LABELS, RATE, SIZE, HOP, validate
from ..ml.run import metrics
from ..signal_processing.filters import windows
from ..visualize import chart, heat
from .engine import Engine, capture
from .profile import Link, ROOMS, MODES


def fixture(link: Link, seed: int, shift=0, activity="empty_room", count=240) -> dict:
    stream = packets(count=count, bins=8, rate_hz=RATE, seed=seed, activity=activity)
    label = LABELS[ACTIVITIES.index(activity)]
    row = capture(stream, link, f"sim-{seed}", link.room+"-actor", label)
    for _, _, pairs in row["frames"]:
        for j, pair in enumerate(pairs):
            gain = 1+(shift+j-1.5)/64
            pair[:] = [v*gain for v in pair]
    return row


def rooms():
    for i, kind in enumerate(ROOMS):
        link = Link(f"virtual-{i}", kind, "stim", "fixture", "synthetic-01")
        shift = (i-2)*4
        quiet = fixture(link, 500+i, shift)
        clips = [fixture(link, 600+i*10+j, shift, a, 96) for j, a in enumerate(ACTIVITIES)]
        yield link, quiet, clips


def prepare(groups: list) -> dict:
    """One link per room. Reject shared actors, clips or exact repeated windows."""
    prepared, owners, sessions, seen = {}, {}, set(), set()
    for link, quiet, clips in groups:
        room = link.room
        if room in prepared or link.source != groups[0][0].source:
            raise ValueError("duplicate room or mixed source")
        engine = Engine(link)
        profile = engine.calibrate(quiet, vacant=True)
        samples = []
        for row in [quiet, *clips]:
            if (row["session_id"] in sessions or row["room_id"] != room
                    or row["link_metadata"] != quiet["link_metadata"]
                    or row["source"] != link.source
                    or owners.setdefault(row["participant_id"], room) != room):
                raise ValueError("shared session, actor or mismatched link")
            sessions.add(row["session_id"])
            x = validate(row)
            for start, _ in windows(range(len(x)), SIZE, HOP):
                clip = x[start:start+SIZE]
                key = tuple(map(tuple, clip))
                if key in seen:
                    raise ValueError("repeated window")
                seen.add(key)
                if row is not quiet:
                    samples.append(Sample(row["session_id"], LABELS.index(row["label"]),
                                          clip, row["frames"][start][1]))
        if {s.label for s in samples} != set(range(len(LABELS))):
            raise ValueError("incomplete room")
        prepared[room] = profile, samples
    if len(prepared) < 3:
        raise ValueError("need three independent rooms")
    return prepared


def adapt(prepared: dict, updates: dict, predict) -> tuple:
    """Apply separate verified vacancy sessions before any scored activity."""
    updated, accepted = {}, []
    seen = {s.session for _, samples in prepared.values() for s in samples}
    seen.update(p.session for p, _ in prepared.values())
    for room, (profile, samples) in prepared.items():
        row = updates[room]
        if row["session_id"] in seen:
            raise ValueError("reused update session")
        seen.add(row["session_id"])
        engine = Engine(profile.link)
        engine.restore(profile)
        outcome = engine.process(row, predict, vacant=True)
        if outcome["updated"]:
            accepted.append(room)
        updated[room] = engine.profile, samples
    return updated, accepted


def evaluate(prepared: dict) -> dict:
    results = {}
    for mode in MODES:
        data = {room: [Sample(s.session, s.label, profile.transform(s.x, mode), s.start_us)
                       for s in samples] for room, (profile, samples) in prepared.items()}
        actual, guesses, folds = [], [], {}
        for held, test in data.items():
            train = [s for room, samples in data.items() if room != held for s in samples]
            model = forest.train(train, 17)
            scores = [forest.predict(model, s.x) for s in test]
            y, pred = [s.label for s in test], [v.index(max(v)) for v in scores]
            folds[held] = metrics(y, pred)
            actual.extend(y)
            guesses.extend(pred)
        results[mode] = dict(metrics(actual, guesses), folds=folds)
    return results


def experiment():
    groups = list(rooms())
    data = prepare(groups)
    # A fixed Phase 4 model trained on separate synthetic seeds guards updates.
    from ..ml.run import restore
    guard = restore(Path("runs/phase4/forest.json"))
    updates = {link.room: fixture(link, 800+i, (i-2)*4+.5)
               for i, (link, _, _) in enumerate(groups)}
    updated, accepted = adapt(data, updates, guard)
    print("accepted vacancy updates", accepted)
    return data, updated, accepted


def plot(title, series, unit):
    values = [v for line in series.values() for v in line]
    low, high = min(values), max(values)
    body, legend = "", ""
    for color, (name, line) in zip(("#087f78", "#c14319", "#3849af", "#794180"), series.items()):
        points = " ".join(f"{4+792*i/(len(line)-1):.1f},{155-150*(v-low)/max(.00001,high-low):.1f}"
                          for i, v in enumerate(line))
        body += f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>'
        legend += f'<b style="color:{color}">{name}</b> &nbsp; '
    return chart(title, f"{legend} | {low:.2f} to {high:.2f} bottom to top", unit, body)


def render(data, results):
    profiles = [p for p, _ in data.values()]
    p, samples = next(iter(data.values()))
    x = next(s.x for s in samples if s.label == 2)
    html = """<!doctype html><meta charset=utf-8><title>WiShield simulated rooms</title>
    <style>body{font:17px system-ui;color:#17354b;max-width:900px;margin:auto;padding:24px}
    figure{margin:28px 0}svg{background:#eff6f8;margin:8px 0;width:100%}footer{font-size:14px}</style>
    <h1>WiShield / Five simulated rooms</h1>Software fixtures only. No physical measurements.
    <p>Each room has a different imposed amplitude gain. Room order follows the setup guide.</p>"""
    html += plot("Walking fixture / mean amplitude", {"Raw": list(map(fmean, x)),
                 "Weighted": list(map(fmean, p.transform(x)))}, "Frame 0 to 63")
    html += plot("Baseline amplitude", {f"Bin {j+2}": [q.center[j] for q in profiles]
                                        for j in range(4)}, "Room 0 to 4")
    html += heat(list(zip(*(q.reliability for q in profiles))), "Reliability",
                 "Bins 2 to 5 from bottom up", "Rooms 0 to 4 / dark 0 to light 1", 0, 1)
    engine = Engine(p.link)
    engine.restore(p)
    history = [engine.process(fixture(p.link, 900+i, i-8), lambda _: [0]*7+[1])
               for i in range(14)]
    html += plot("Distance from original baseline", {"Median shift": [r["drift"] for r in history]},
                 "Batch 0 to 13 / imposed increasing gain")
    html += plot("Batch quality", {"Score": [r["quality"] for r in history]},
                 "Batch 0 to 13 / stable batches can still drift")
    for mode, m in results.items():
        html += f'<p>{mode} &middot; {m["accuracy"]:.1%} correct &middot; {m["fn"]} missed fall-like windows</p>'
        html += f'<div style="background:#087f78;height:12px;width:{100*m["accuracy"]}%"></div>'
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data, updated, accepted = experiment()
    results = evaluate(data)
    after = evaluate(updated)
    args.out.mkdir(parents=True, exist_ok=False)
    for p, _ in data.values():
        p.save(args.out)
    for p, _ in updated.values():
        if p.version > 1:
            p.save(args.out)
    (args.out/"updated.json").write_text(json.dumps(dict(accepted=accepted, results=after),
                                                    indent=2), encoding="utf8")
    (args.out/"metrics.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    (args.out/"report.html").write_text(render(data, results), encoding="utf8")
    for stage in (results, after):
        for mode, m in stage.items():
            print(mode, m["accuracy"], m["f1"], m["fp"], m["fn"])


if __name__ == "__main__":
    main()
