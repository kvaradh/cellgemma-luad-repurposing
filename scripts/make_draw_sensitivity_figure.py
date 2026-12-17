#!/usr/bin/env python3
"""Render docs/draw_sensitivity.svg: how many draws the ranking needs.

A standalone result, not a methods note. Every benchmark compound has 30 draws,
so subsampling them answers "how many samples does a generative perturbation
model need before its ranking stabilises" at zero GPU cost -- a question every
user of such a model faces and almost nobody publishes.

Two things are plotted because they answer different questions. SPREAD is what
sampling buys: it falls steeply, which is the behaviour anyone would predict.
TOP-100 RECALL is what the screen actually needs, and it is already 0.97 at a
single draw -- which is the surprising part, and the reason the figure leads
with recall rather than with spread.

Numbers are arguments, not hardcoded, so the figure cannot drift from the run.

    python scripts/make_draw_sensitivity_figure.py \\
        --draws 1,2,4,8,15,30 --spread 0.045,0.032,0.023,0.014,0.009,0 \\
        --top20 0.80,0.85,0.90,0.90,0.95,1.00 \\
        --top100 0.97,0.96,0.98,0.99,0.99,1.00 --n 186
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S1, S2 = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
FONT = 'system-ui,-apple-system,Segoe UI,sans-serif'


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", required=True)
    ap.add_argument("--spread", required=True)
    ap.add_argument("--top20", required=True)
    ap.add_argument("--top100", required=True)
    ap.add_argument("--n", type=int, required=True, help="compounds resampled")
    ap.add_argument("--resamples", type=int, default=20)
    ap.add_argument("--headline",
                    help="one line stating the complete-arm endpoints, which "
                         "come from a different run than the curve below")
    ap.add_argument("--out", default="docs/draw_sensitivity.svg")
    a = ap.parse_args()

    draws = [int(v) for v in a.draws.split(",")]
    series = {k: [float(v) for v in getattr(a, k).split(",")]
              for k in ("spread", "top20", "top100")}
    if any(len(v) != len(draws) for v in series.values()):
        raise SystemExit("every series must have one value per --draws entry")

    W, H = 940, 500
    PX, PY, PW, PH = 70, 130, 560, 230
    n = len(draws)
    xs = [PX + i * (PW / (n - 1)) for i in range(n)]

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="34" y="38" font-size="18" font-weight="600" fill="{INK}">'
         'Depth buys ranking stability, not accuracy</text>',
         f'<text x="34" y="61" font-size="13" fill="{MUTED}">'
         f'Subsampling the 30 draws every benchmark compound already has. '
         f'{a.n} compounds, {a.resamples} resamples per point, no extra GPU '
         f'time.</text>',
         f'<text x="34" y="84" font-size="13" fill="{INK}">'
         + (a.headline or 'Sampling shrinks the spread, as expected. It barely '
            'moves which compounds reach the top, which is what a screen '
            'needs.')
         + '</text>']

    # Gridlines at 0, 0.5, 1.0 of the shared 0-1 axis.
    for frac, lab in [(0.0, "0"), (0.5, "0.5"), (1.0, "1.0")]:
        y = PY + PH - frac * PH
        p += [f'<line x1="{PX}" y1="{y}" x2="{PX + PW}" y2="{y}" stroke="{GRID}" '
              f'stroke-width="1.5"/>',
              f'<text x="{PX - 12}" y="{y + 4}" font-size="11.5" '
              f'text-anchor="end" fill="{MUTED}">{lab}</text>']

    for key, col, label in [("top100", S1, "Top-100 recall"),
                            ("top20", S2, "Top-20 recall")]:
        pts = " ".join(f"{xs[i]:.1f},{PY + PH - series[key][i] * PH:.1f}"
                       for i in range(n))
        p.append(f'<polyline points="{pts}" fill="none" stroke="{col}" '
                 f'stroke-width="2"/>')
        for i in range(n):
            cy = PY + PH - series[key][i] * PH
            p.append(f'<circle cx="{xs[i]:.1f}" cy="{cy:.1f}" r="4.5" '
                     f'fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        # The two series converge at 30 draws, so their end labels land on the
        # same baseline and overprint each other into something unreadable.
        # Nudge them apart and colour them to match their line, so the figure
        # still says which is which.
        ey = PY + PH - series[key][-1] * PH
        nudge = -9 if key == "top100" else 11
        p.append(f'<text x="{PX + PW + 14}" y="{ey + 4 + nudge}" font-size="12.5" '
                 f'font-weight="600" fill="{col}">{label}</text>')
        p.append(f'<text x="{xs[0]:.1f}" y="{PY + PH - series[key][0] * PH - 13:.1f}" '
                 f'font-size="12" font-weight="600" text-anchor="middle" '
                 f'fill="{INK}">{series[key][0]:.2f}</text>')

    # Spread, on the same axis so the contrast is visible without a second scale.
    pts = " ".join(f"{xs[i]:.1f},{PY + PH - series['spread'][i] * PH:.1f}"
                   for i in range(n))
    p += [f'<polyline points="{pts}" fill="none" stroke="{MUTED}" '
          f'stroke-width="2" stroke-dasharray="5 4"/>',
          f'<text x="{PX + PW + 14}" y="{PY + PH - series["spread"][-1] * PH + 4}" '
          f'font-size="12.5" fill="{MUTED}">Spread of the score</text>',
          # On a 0-to-1 axis this series is a flat line just above zero, which
          # is the point being made, but it hides the fall the text leads with.
          # The two end values are printed so the reader can see it.
          f'<text x="{xs[0]:.1f}" y="{PY + PH - series["spread"][0] * PH - 10:.1f}" '
          f'font-size="12" text-anchor="middle" fill="{MUTED}">'
          f'{series["spread"][0]:.3f}</text>',
          f'<text x="{xs[-2]:.1f}" y="{PY + PH - series["spread"][-2] * PH - 10:.1f}" '
          f'font-size="12" text-anchor="middle" fill="{MUTED}">'
          f'{series["spread"][-2]:.3f}</text>']

    for i, d in enumerate(draws):
        p.append(f'<text x="{xs[i]:.1f}" y="{PY + PH + 24}" font-size="12.5" '
                 f'text-anchor="middle" fill="{MUTED}">{d}</text>')
    p.append(f'<text x="{PX + PW / 2}" y="{PY + PH + 48}" font-size="12.5" '
             f'text-anchor="middle" fill="{MUTED}">draws per compound</text>')

    notes = [
        f'Read the recall values as coarse: top-20 recall over {a.n} compounds '
        f'moves 5 points per compound missed,',
        'so 0.80 and 0.90 are one or two compounds apart. Draw-to-draw variance '
        'is in which genes get named,',
        'not in whether the aggregate direction is right.',
    ]
    for k, ln in enumerate(notes):
        p.append(f'<text x="34" y="{PY + PH + 86 + k * 19}" font-size="12.5" '
                 f'fill="{MUTED}">{ln}</text>')
    p.append('</svg>')

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
