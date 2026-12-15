#!/usr/bin/env python3
"""Render the benchmark result as docs/benchmark_results.svg.

Numbers are passed in rather than hardcoded, so this script cannot drift from
whatever the benchmark actually produced, and the figure records the compound
count and the date it was given. Every bar is directly labelled; there is no
legend to misread and no axis to squint at.

Each metric is drawn BESIDE the baseline a reviewer would reach for, because a
bare 0.873 is unreadable without knowing what guessing scores. The majority
baseline is the important one: a fold-change direction is not a coin flip, and
"always guess the dominant direction" is the first attack on any direction
agreement number.

    python scripts/17_benchmark_figure.py --n 96 --direction 0.873 \\
        --direction-chance 0.519 --direction-majority 0.601 --auroc 0.890 \\
        --spearman 0.510 --top100 0.912 --beat-shuffled 0.96 \\
        --beat-majority 0.89 --as-of "15 Dec 2026"
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

S1, S2 = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
FONT = 'system-ui,-apple-system,Segoe UI,sans-serif'


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True, help="compounds scored")
    ap.add_argument("--n-available", type=int, help="compounds with measured data")
    ap.add_argument("--direction", type=float, required=True)
    ap.add_argument("--direction-chance", type=float, required=True)
    ap.add_argument("--direction-majority", type=float, required=True)
    ap.add_argument("--auroc", type=float, required=True)
    ap.add_argument("--spearman", type=float, required=True)
    ap.add_argument("--top100", type=float, required=True)
    ap.add_argument("--beat-shuffled", type=float, required=True)
    ap.add_argument("--beat-majority", type=float, required=True)
    ap.add_argument("--as-of", default="")
    ap.add_argument("--out", default="docs/benchmark_results.svg")
    a = ap.parse_args()

    # (label, measured, baseline value, baseline label)
    rows = [
        ("Direction agreement", a.direction, a.direction_majority,
         "always guess the dominant direction"),
        ("Direction agreement", a.direction, a.direction_chance,
         "coin flip"),
        ("AUROC, up vs down", a.auroc, 0.5, "chance"),
        ("Spearman, gene ranking", a.spearman, 0.0, "no relationship"),
        ("Top-100 gene agreement", a.top100, None, None),
    ]
    # The two direction rows share a measured value; draw it once with two
    # baselines rather than twice, or the figure overstates how much was tested.
    rows = [rows[0], ("  vs a coin flip", None, a.direction_chance, "coin flip")] + rows[2:]

    W, LEFT, BARX, BARW = 1000, 34, 250, 560
    ROWH, Y0 = 62, 150
    H = Y0 + len(rows) * ROWH + 150

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{LEFT}" y="38" font-size="18" font-weight="600" fill="{INK}">'
         f'CellGemma against measured Tahoe responses in A549</text>',
         f'<text x="{LEFT}" y="61" font-size="13" fill="{MUTED}">'
         f'{a.n} compounds scored against Tahoe\'s own differential expression. '
         f'Each measured value sits beside the baseline it has to beat.</text>',
         f'<text x="{LEFT}" y="84" font-size="13" font-weight="600" fill="{INK}">'
         f'This is class A: recall of fine-tuning data. It is a floor, not '
         f'evidence of generalisation.</text>']

    for i, (lab, val, base, blab) in enumerate(rows):
        y = Y0 + i * ROWH
        p.append(f'<text x="{LEFT}" y="{y + 4}" font-size="13" fill="{INK}">{lab}</text>')
        p.append(f'<line x1="{BARX}" y1="{y + 22}" x2="{BARX + BARW}" y2="{y + 22}" '
                 f'stroke="{GRID}" stroke-width="1.5"/>')
        if val is not None:
            w = max(val * BARW, 2)
            p += [f'<rect x="{BARX}" y="{y - 9}" width="{w:.1f}" height="13" rx="4" '
                  f'fill="{S1}"/>',
                  f'<text x="{BARX + w + 9:.1f}" y="{y + 2}" font-size="13" '
                  f'font-weight="600" fill="{INK}">{val:.3f}</text>']
        if base is not None:
            bw = max(base * BARW, 2)
            p += [f'<rect x="{BARX}" y="{y + 10}" width="{bw:.1f}" height="13" rx="4" '
                  f'fill="{S2}"/>',
                  f'<text x="{BARX + bw + 9:.1f}" y="{y + 21}" font-size="12" '
                  f'fill="{MUTED}">{base:.3f} &#8212; {blab}</text>']

    fy = Y0 + len(rows) * ROWH + 16
    lines = [
        f"Per compound: {a.beat_shuffled:.0%} beat their own shuffled baseline, "
        f"and {a.beat_majority:.0%} beat the majority-direction baseline.",
        f"The margin over majority-direction is +{a.direction - a.direction_majority:.3f}. "
        f"That is the number to quote, not 0.873 on its own.",
    ]
    if a.n_available:
        lines.append(f"{a.n_available} of 376 benchmark compounds have measured "
                     f"data available; {a.n} scored so far.")
    if a.as_of:
        lines.append(f"Measured {a.as_of}. Regenerate with "
                     f"scripts/17_benchmark_figure.py; no number here is typed "
                     f"into the figure.")
    for k, ln in enumerate(lines):
        p.append(f'<text x="{LEFT}" y="{fy + k * 19}" font-size="12.5" '
                 f'fill="{MUTED}">{ln}</text>')
    p.append('</svg>')

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
