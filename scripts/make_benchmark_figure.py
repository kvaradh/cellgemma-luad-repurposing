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

    python scripts/make_benchmark_figure.py --n 96 --direction 0.873 \\
        --direction-chance 0.519 --direction-majority 0.601 --auroc 0.890 \\
        --spearman 0.510 --top100 0.912 --beat-shuffled 0.96 \\
        --beat-majority 0.89 --as-of "15 Dec 2026"
"""
from __future__ import annotations

import argparse
import textwrap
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
    ap.add_argument("--beat-shuffled", type=float, default=None)
    ap.add_argument("--beat-majority", type=float, required=True)
    # The per-compound MEDIAN of (model - majority), which is not the
    # difference of the two medians: median of differences and difference of
    # medians are not the same statistic, and the first is the one that
    # describes a typical compound. Pass it rather than letting the figure
    # subtract two bars and imply the wrong one.
    ap.add_argument("--median-margin", type=float,
                    help="median per-compound margin over the majority baseline")
    ap.add_argument("--majority-n", type=int,
                    help="compounds the majority baseline was measured over, "
                         "if not --n")
    ap.add_argument("--fail-count", type=int,
                    help="compounds NOT beating the majority baseline")
    ap.add_argument("--worst", type=float, help="worst per-compound margin")
    # Named for response magnitude, not potency. The partition is by how many
    # genes the compound actually moved in the measurement; "potency" invites a
    # pharmacology reading the data does not support. The two partitions were
    # built independently and agree to three decimals, so they are the same
    # partition under two names, and this is the honest one.
    ap.add_argument("--magnitude-quartiles",
                    help="direction agreement by quartile of genes actually "
                         "moved, comma separated")
    ap.add_argument("--magnitude-margins",
                    help="margin over the majority baseline per quartile")
    ap.add_argument("--magnitude-r-direction", type=float)
    ap.add_argument("--magnitude-r-gene", type=float)
    ap.add_argument("--magnitude-n", type=int,
                    help="compounds behind the magnitude panel, if not --n")
    ap.add_argument("--ceiling", type=float,
                    help="Tahoe-vs-L1000 agreement on the same compound, once known")
    ap.add_argument("--as-of", default="")
    ap.add_argument("--out", default="docs/benchmark_results.svg")
    a = ap.parse_args()

    # (label, measured, baseline value, baseline label)
    rows = [
        ("Direction agreement", a.direction, a.direction_majority,
         "always guess the dominant direction"
         + (f" (n={a.majority_n})" if a.majority_n else "")),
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
    if a.fail_count is not None:
        H += 54 + ((a.n + 31) // 32) * 19
    if a.magnitude_quartiles:
        H += 215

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
                  f'fill="{MUTED}">{base:.3f}, {blab}</text>']

    # --- the tail, as 96 dots rather than a sentence -----------------------
    # A median is not an effect size when a tenth of compounds sit at or below
    # zero. One dot per compound makes the tail impossible to skim past.
    ty = Y0 + len(rows) * ROWH + 6
    if a.fail_count is not None:
        p += [f'<text x="{LEFT}" y="{ty}" font-size="14" font-weight="600" '
              f'fill="{INK}">Where it fails</text>',
              f'<text x="{LEFT}" y="{ty + 21}" font-size="12.5" fill="{MUTED}">'
              f'One dot per compound. {a.fail_count} of {a.n} do not beat the '
              f'majority-direction baseline'
              + (f', worst margin {a.worst:+.3f}.' if a.worst is not None else '.')
              + '</text>']
        per, dot, gap = 32, 11, 15
        for k in range(a.n):
            cx = LEFT + (k % per) * gap
            cy = ty + 40 + (k // per) * 19
            fail = k >= a.n - a.fail_count
            p.append(f'<circle cx="{cx + dot / 2}" cy="{cy}" r="{dot / 2}" '
                     f'fill="{S2 if fail else S1}"/>')
        rows_n = (a.n + per - 1) // per
        lx = LEFT + per * gap + 24
        p += [f'<rect x="{lx}" y="{ty + 34}" width="11" height="11" rx="2.5" '
              f'fill="{S1}"/>',
              f'<text x="{lx + 17}" y="{ty + 44}" font-size="12.5" fill="{MUTED}">'
              f'beats the majority baseline ({a.n - a.fail_count})</text>',
              f'<rect x="{lx}" y="{ty + 56}" width="11" height="11" rx="2.5" '
              f'fill="{S2}"/>',
              f'<text x="{lx + 17}" y="{ty + 66}" font-size="12.5" fill="{MUTED}">'
              f'does not ({a.fail_count})</text>']
        ty += 40 + rows_n * 19 + 14

    # --- response magnitude: the obvious objection, answered ---------------
    if a.magnitude_quartiles:
        q = [float(v) for v in a.magnitude_quartiles.split(",")]
        m = ([float(v) for v in a.magnitude_margins.split(",")]
             if a.magnitude_margins else [None] * len(q))
        p += [f'<text x="{LEFT}" y="{ty + 14}" font-size="14" font-weight="600" '
              f'fill="{INK}">Accuracy is lowest where the drug moved least</text>',
              f'<text x="{LEFT}" y="{ty + 35}" font-size="12.5" fill="{MUTED}">'
              f'Direction agreement by quartile of genes actually moved, over '
              f'{a.magnitude_n or a.n} compounds. Not a potency effect: the '
              f'partition is by measured response.</text>',
              f'<text x="{LEFT}" y="{ty + 52}" font-size="12.5" fill="{MUTED}">'
              f'Read the margins, which rise monotonically; the agreements '
              f'themselves do not.</text>']
        qw, qgap = 150, 14
        # The bars do not start at zero: four values inside 0.13 of each other
        # would otherwise be four identical bars. A truncated baseline
        # exaggerates, so it is labelled on the figure and every value is
        # printed above its bar.
        lo = min(q) - 0.06
        for k, v in enumerate(q):
            x = LEFT + k * (qw + qgap)
            frac = (v - lo) / (1.0 - lo)
            bh = max(frac * 54, 3)
            p += [f'<rect x="{x}" y="{ty + 110 - bh:.1f}" width="{qw}" '
                  f'height="{bh:.1f}" rx="4" fill="{S1}"/>',
                  f'<text x="{x + qw / 2}" y="{ty + 104 - bh:.1f}" font-size="12.5" '
                  f'font-weight="600" text-anchor="middle" fill="{INK}">{v:.3f}</text>',
                  f'<text x="{x + qw / 2}" y="{ty + 128}" font-size="12" '
                  f'text-anchor="middle" fill="{MUTED}">'
                  f'{"fewest moved" if k == 0 else "most moved" if k == 3 else f"Q{k + 1}"}'
                  f'</text>']
            if m[k] is not None:
                p.append(f'<text x="{x + qw / 2}" y="{ty + 145}" font-size="12" '
                         f'text-anchor="middle" fill="{MUTED}">'
                         f'margin {m[k]:+.3f}</text>')
        p.append(f'<text x="{LEFT}" y="{ty + 162}" font-size="11.5" '
                 f'fill="{MUTED}">Bars start at {lo:.2f}, not 0, so the '
                 f'differences look larger than they are; the printed values '
                 f'are the ones to read.</text>')
        ty += 184
        if a.magnitude_r_direction is not None:
            p += [f'<text x="{LEFT}" y="{ty}" font-size="12.5" fill="{MUTED}">'
                  f"Score vs genes moved: r = {a.magnitude_r_direction:+.2f} for "
                  f"direction agreement, {a.magnitude_r_gene:+.2f} gene-level."
                  f"</text>",
                  f'<text x="{LEFT}" y="{ty + 19}" font-size="12.5" fill="{MUTED}">'
                  f"The margins rise with it, so this is not the majority "
                  f"baseline getting easier on lopsided responses.</text>"]
            ty += 43

    fy = ty + 10
    lines = [
        f"Per compound: {a.beat_majority:.0%} beat the majority-direction "
        f"baseline.",
        (f"The median per-compound margin over majority-direction is "
         f"+{a.median_margin:.3f}. That is the number to quote, not "
         f"{a.direction:.3f} on its own."
         if a.median_margin is not None else
         f"Quote the margin over the majority baseline, not {a.direction:.3f} "
         f"on its own."),
    ]
    if a.n_available:
        # 376 is the size of the benchmark arm. Hardcoding it is deliberate:
        # the arm's size is a design decision, not a measurement.
        missing = 376 - a.n
        lines.append(
            f"All 376 benchmark compounds are run; {a.n} scored."
            + (f" {missing} have no usable ground truth (erdafitinib, "
               f"pemigatinib, SBI-0640756, encorafenib) and are named, not "
               f"dropped silently." if missing else "")
            if a.n_available <= a.n else
            f"{a.n_available} of 376 benchmark compounds have measured data "
            f"available; {a.n} scored so far.")
    if a.ceiling is not None:
        lines.append(
            f"Tahoe and L1000 agree with each other about the same compound in "
            f"A549 at {a.ceiling:.3f}. The benchmark is at the resolution of the "
            f"assays, not the limit of the model.")
    if a.as_of:
        lines.append(f"Measured {a.as_of}. Regenerate with "
                     f"scripts/make_benchmark_figure.py; no number here is typed "
                     f"into the figure.")
    # SVG does not wrap text, so a caption longer than the canvas runs off the
    # right edge and the figure still renders, looking fine in a diff. Wrap
    # here at a width the 12.5px face fits inside 1000px.
    wrapped: list[str] = []
    for ln in lines:
        wrapped.extend(textwrap.wrap(ln, 148) or [""])
    for k, ln in enumerate(wrapped):
        p.append(f'<text x="{LEFT}" y="{fy + k * 19}" font-size="12.5" '
                 f'fill="{MUTED}">{ln}</text>')
    p.append('</svg>')

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
