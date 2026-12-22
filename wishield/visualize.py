"""Build an offline HTML gallery of explicitly simulated signals."""

import argparse
import math
from pathlib import Path

from .acquisition.synthetic import ACTIVITIES, packets
from .signal_processing.pipeline import Config, analyze

RATE = 64
COUNT = 320
BINS = 16
CONFIG = Config(size=64, hop=8)


def chart(title: str, label: str, x_label: str, body: str) -> str:
    return f"""<figure><h3>{title}</h3><small>{label}</small>
    <svg role="img" aria-label="{title}" viewBox="0 0 800 160"
    preserveAspectRatio="none">{body}</svg><footer>{x_label}</footer></figure>"""


def trace(values: list[float], title: str, color: str) -> str:
    points = " ".join(f"{799*i/(len(values)-1):.2f},{160-2*(v-24):.2f}"
                      for i, v in enumerate(values))
    grid = ''.join(f'<path d="M0 {y}H800" stroke="#31505c"/>' for y in (40, 80, 120))
    line = f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{points}"/>'
    return chart(title, "Amplitude 24 to 104 a.u. / center line 64",
                 "0 s &nbsp; &rarr; &nbsp; 4.984 s", grid + line)


def heat(matrix: list[list[float]], title: str, label: str, legend: str,
         low: float, high: float) -> str:
    # Group cells by palette level to keep the standalone SVG small.
    groups = [[] for _ in range(32)]
    height, width = len(matrix), len(matrix[0])
    for y, row in enumerate(reversed(matrix)):
        for x, value in enumerate(row):
            index = round(31 * max(0, min(1, (value-low)/(high-low))))
            groups[index].append(f"M{x} {y}h1v1h-1Z")
    paths = "".join(f'<path fill="rgb({15+7*i},{30+7*i},{80+3*i})" d="{"".join(g)}"/>'
                    for i, g in enumerate(groups) if g)
    body = f'<g shape-rendering="crispEdges" transform="scale({800/width} {160/height})">{paths}</g>'
    return chart(title, label, legend, body)


def gallery(seed: int = 7) -> str:
    overview, detail = [], []
    for activity in ACTIVITIES:
        data = analyze(packets(count=COUNT, bins=BINS, rate_hz=RATE,
                               activity=activity, seed=seed), CONFIG)
        title = activity.replace("_", " ").title()
        overview.append(f'<a href="#{activity}">' +
                        trace(data.amplitude[0], title, "#6de1cd") + "</a>")
        slices = data.spectrogram(0, CONFIG)
        db = [[20*math.log10(max(1e-6, mag)) for _, mag in spec] for _, spec in slices]
        plots = [
            trace(data.amplitude[0], "Raw amplitude / bin 0", "#6de1cd"),
            trace(data.filtered[0], "Filtered amplitude / bin 0", "#ffbf78"),
            heat(data.amplitude, "Subcarrier amplitude", "Bin 15 at top to 0 at bottom",
                 "0 to 5 s / dark 24 to light 104 a.u.", 24, 104),
            heat(list(zip(*db)), "Spectrogram / raw bin 0", "32 Hz at top to DC at bottom",
                 f"Centers {slices[0][0]:.2f} to {slices[-1][0]:.2f} s / dark -25 to light +25 dB re 1 a.u.",
                 -25, 25),
        ]
        detail.append(f'<section id="{activity}"><a href="#top">Back to comparison</a>'
                      f'<h2>{title} / simulated</h2>{"".join(plots)}</section>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>WiShield | Synthetic CSI</title><style>
    body{{background:#081923;color:#eef8fc;font:16px system-ui;margin:auto;padding:4vw;max-width:1040px}}
    a{{color:#6de1cd;text-decoration:none}} a:hover{{text-decoration:underline}}
    section{{padding:32px 0;border-top:1px solid #31505c}}
    main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:14px}}
    figure{{padding:16px;background:#102b39;margin:12px 0;border-radius:10px}}
    h3{{margin:0 0 6px}}svg{{display:block;width:100%;height:160px;background:#0a202c;margin:12px 0}}
    footer,small{{font-size:13px;color:#b8d1dd}}strong{{color:#ffbf78}}
    </style><body id="top"><strong>WISHIELD / SIMULATED DATA ONLY</strong>
    <h1>Eight synthetic CSI patterns</h1>
    <p>Software fixtures only. No hardware measurements or human observations.</p>
    <p>Seed {seed} / 64 Hz logical clock / 16 bins / 5 seconds. Select a raw bin 0 trace for details.</p>
    <main>{"".join(overview)}</main>{"".join(detail)}</body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    page = gallery(args.seed)
    try:
        with args.output.open("x", encoding="utf8") as stream:
            stream.write(page)
    except OSError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
