"""Standalone charts for synthetic experiments only."""

from statistics import fmean
from .data import LABELS, vector


def render(out, report, timelines, samples):
    page = ["""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>WiShield | Synthetic model comparison</title>
    <style>
    body{font:16px system-ui;background:#f0f5f6;color:#142e40;max-width:1050px;margin:auto;padding:4vw}
    section{background:white;border-radius:16px;padding:22px;margin:20px 0;overflow:auto}
    h1{font-size:clamp(28px,5vw,52px);letter-spacing:-1px;margin:8px 0}
    h2{font-size:20px}strong{color:#ac4219}b{color:#087a72}
    td,th{text-align:center;padding:8px;font-variant-numeric:tabular-nums}
    table{width:100%;font-size:14px}th:first-child{text-align:left}
    i{display:block;height:9px;border-radius:4px;margin:5px 0}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:12px}
    svg{width:100%;max-width:800px}small{color:#405565}
    </style><body><strong>WISHIELD / SIMULATED FIXTURES ONLY</strong>
    <h1>Activity classification</h1>
    <p>Software experiment only. No participants, physical rooms, radio captures or device timings.</p>"""]
    results = report["results"]
    page.append(f'<section><h2>Held-out windows / {report["counts"]["test"]}</h2>'
                '<p><b>Random Forest</b> &nbsp; <strong>1D-CNN</strong> / unthresholded predictions</p>')
    page.append('<div class="grid">')
    for metric in ("accuracy", "precision", "recall", "f1", "sensitivity", "specificity"):
        page.append(f'<div>{metric.title()}')
        for values, color in zip(results.values(), ("#087a72", "#c55329")):
            page.append(f'<i style="background:{color};width:{values[metric]:.3%}"></i>'
                        f'<small>{values[metric]:.2%}</small>')
        page.append('</div>')
    page.append('</div><p>Macro precision, recall and F1. Sensitivity and specificity use fall-like windows versus the rest.</p></section>')
    history = report["history"]
    peak = max(max(pair) for pair in history)
    page.append('<section><h2>CNN cross-entropy loss</h2><b>Training</b> / <strong>Validation</strong>'
                '<br><svg viewBox="0 0 720 248" role="img" aria-label="Loss by epoch">')
    for j in range(5):
        y = 16+j*50
        page.append(f'<path d="M55 {y}H700" stroke="#c4d3dc"/><text x="2" y="{y+4}">{peak*(4-j)/4:.2f}</text>')
    for col, color in enumerate(("#087a72", "#c55329")):
        points = " ".join(f"{55+645*i/max(1,len(history)-1):.2f},{216-200*v[col]/max(peak,1e-12):.2f}"
                          for i, v in enumerate(history))
        page.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
    page.append(f'</svg><p>Epochs 1 to {len(history)} / selected epoch {report["best_epoch"]}</p></section>')
    for name, values in results.items():
        page.append(f'<section><h2>{name.upper()} confusion matrix</h2>'
                    '<p>Rows are true fixture labels. Columns are predictions in the same order.</p>'
                    '<table><tr><th>Label</th>'+''.join(f'<th>{i}</th>' for i in range(1,9))+'</tr>')
        for i, row in enumerate(values["matrix"]):
            page.append(f'<tr><th>{i+1} {LABELS[i]}</th>')
            for j, value in enumerate(row):
                color = "17,160,145" if i == j else "231,113,67"
                page.append(f'<td style="background:rgba({color},{value/sum(row):.3f})">{value}</td>')
            page.append('</tr>')
        page.append('</table></section>')
    page.append('<section><h2>Mean CSI features by fixture</h2><p>Color scaled within each column.</p>'
                '<table><tr><th>Pattern</th><th>SD</th><th>Range</th><th>Max step</th><th>Peak Hz</th></tr>')
    values = [([s.label, vector(s.x)]) for s in samples]
    means = [[fmean(v[j] for label, v in values if label == i) for j in (0,1,4,8)] for i in range(8)]
    for label, row in zip(LABELS, means):
        page.append(f'<tr><th>{label}</th>')
        for value, col in zip(row, zip(*means)):
            page.append(f'<td style="background:rgba(72,156,210,{value/max(max(col),1e-9):.3f})">{value:.2f}</td>')
        page.append('</tr>')
    page.append('</table></section><section><h2>Fall-like fixture / decision timeline</h2>'
                '<p>One independent simulated pulse at 2.56 s. Times indicate window end. No notifications sent.</p>')
    for name, entries in timelines.items():
        strip = []
        for e in entries:
            color = {"pending":"#efab32", "confirmed":"#c55329", "cooldown":"#087a72"}.get(e["state"],"#cedbe2")
            strip.append(f'<span style="flex:1;background:{color}" title="{e["timestamp_us"]/1e6:.2f}s {e["state"]}"></span>')
        page.append(f'<h3>{name.upper()}</h3><div style="display:flex;height:28px;gap:2px">{"".join(strip)}</div>'
                    '<small>Gray monitoring / amber pending / orange confirmed / teal cooldown</small><table><tr><th>Seconds</th><th>Class</th><th>Score</th><th>State</th></tr>')
        for e in entries:
            color = {"pending":"#ffdda8","confirmed":"#ffa586","cooldown":"#bde4de"}.get(e["state"],"#edf3f5")
            page.append(f'<tr><td>{e["timestamp_us"]/1e6:.2f}</td><td>{e["label"]}</td>'
                        f'<td>{e.get("confidence",0):.2f}</td><td style="background:{color}">{e["state"]}</td></tr>')
        page.append('</table>')
    page.append('</section></body></html>')
    (out/"report.html").write_text("".join(page), encoding="utf8")
