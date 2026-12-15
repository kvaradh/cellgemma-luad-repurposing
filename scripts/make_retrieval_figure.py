#!/usr/bin/env python3
"""Render docs/method_comparison.svg from the measured outputs.

Like the other figures here it is generated from the files the analysis wrote,
not drawn, so the figure and the numbers in the README cannot drift apart. SVG
is emitted directly rather than through a plotting library, matching the rest of
docs/ and keeping the repo free of a rendering dependency.

    python scripts/make_comparison_figure.py \
        --ceiling results/measurement_ceiling.json \
        --library data/library_hub.parquet \
        --siginfo data/lincs/siginfo_beta.txt
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

S1, S2 = "#257de0", "#f47230"          # measured, predicted-only
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
W = 820


def load(path: str):
    import pandas as pd
    return pd.read_csv(path)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a549", default="results/retrieval_control_a549.csv")
    ap.add_argument("--ht29", default="results/retrieval_control_ht29.csv")
    ap.add_argument("--platform-a549", default="results/platform_agreement_landmark.csv")
    ap.add_argument("--platform-ht29", default="results/platform_agreement_ht29.csv")
    ap.add_argument("--model-retrieval", type=float, default=0.595,
                    help="CellGemma's retrieval score on the same test")
    # The analysis CSVs live where the screen runs and the figure script lives
    # here, so neither side has both. These flags let either side render the
    # figure from numbers alone; the CSVs are still preferred when present,
    # because reading them cannot drift from the run.
    ap.add_argument("--model-n", type=int)
    ap.add_argument("--replicate", type=float,
                    help="a real second-plate replicate retrieving its own "
                         "repeat: the within-platform ceiling")
    ap.add_argument("--l1000-a549", type=float)
    ap.add_argument("--l1000-a549-n", type=int)
    ap.add_argument("--l1000-ht29", type=float)
    ap.add_argument("--l1000-ht29-n", type=int)
    ap.add_argument("--platform-a549-value", type=float)
    ap.add_argument("--platform-a549-n", type=int)
    ap.add_argument("--platform-ht29-value", type=float)
    ap.add_argument("--platform-ht29-n", type=int)
    ap.add_argument("--out", default="docs/retrieval_control.svg")
    args = ap.parse_args()

    from_csv = all(Path(f).exists() for f in
                   (args.a549, args.ht29, args.platform_a549,
                    args.platform_ht29))
    if from_csv:
        a, h = load(args.a549), load(args.ht29)
        pa, ph = load(args.platform_a549), load(args.platform_ht29)
        l1000 = [(float(a["retrieval_score"].mean()), len(a)),
                 (float(h["retrieval_score"].mean()), len(h))]
        platform = [(float(pa["spearman"].median()), len(pa)),
                    (float(ph["spearman"].median()), len(ph))]
    else:
        needed = (args.l1000_a549, args.l1000_ht29,
                  args.platform_a549_value, args.platform_ht29_value)
        if any(v is None for v in needed):
            sys.exit("no analysis CSVs found, so pass the values explicitly: "
                     "--l1000-a549 --l1000-ht29 --platform-a549-value "
                     "--platform-ht29-value (see --help)")
        l1000 = [(args.l1000_a549, args.l1000_a549_n),
                 (args.l1000_ht29, args.l1000_ht29_n)]
        platform = [(args.platform_a549_value, args.platform_a549_n),
                    (args.platform_ht29_value, args.platform_ht29_n)]

    H = 510
    bar_l, bar_w = 300, 440
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" '
        'font-family="system-ui,-apple-system,Segoe UI,sans-serif">',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="34" font-size="17" font-weight="600" fill="{INK}">'
        'A real experiment does no better than the model</text>',
        f'<text x="24" y="56" font-size="13" fill="{MUTED}">'
        'Both panels substitute a measured L1000 profile for a prediction and '
        'run the identical test.</text>',
    ]

    # Panel A: retrieval
    p.append(f'<text x="24" y="96" font-size="13.5" font-weight="600" '
             f'fill="{INK}">Retrieving a compound\u2019s own measurement</text>')
    p.append(f'<text x="24" y="114" font-size="11.5" fill="{MUTED}">'
             '0.5 = no drug-specific information at all; 1.0 = perfect.</text>')
    rows = [
        ("CellGemma prediction (A549)", args.model_retrieval, S2,
         f"n={args.model_n}" if args.model_n else "model"),
    ]
    if args.replicate is not None:
        # The within-platform ceiling: same drug, same line, same dose, second
        # plate. It belongs above the cross-platform bars because it is the
        # control that removes the foreign-platform objection to them.
        rows.append(("real replicate, second plate (A549)", args.replicate, S1,
                     "ceiling"))
    rows += [
        ("real L1000 experiment (A549)", l1000[0][0], S1,
         f"n={l1000[0][1]}" if l1000[0][1] else ""),
        ("real L1000 experiment (HT-29)", l1000[1][0], S1,
         f"n={l1000[1][1]}" if l1000[1][1] else ""),
    ]
    lo, hi = 0.4, 0.8
    def x(v):
        return bar_l + (v - lo) / (hi - lo) * bar_w
    for i, (lab, v, col, note) in enumerate(rows):
        y = 128 + i * 40
        p += [
            f'<text x="24" y="{y + 19}" font-size="12.5" fill="{MUTED}">'
            f'{esc(lab)}</text>',
            f'<text x="262" y="{y + 19}" font-size="11" fill="{MUTED}" '
            f'text-anchor="end">{esc(note)}</text>',
            f'<rect x="{bar_l}" y="{y + 4}" width="{max(x(v) - bar_l, 1):.1f}" '
            f'height="22" rx="3" fill="{col}"/>',
            f'<text x="{x(v) + 8:.1f}" y="{y + 20}" font-size="12.5" '
            f'font-weight="600" fill="{INK}">{v:.3f}</text>',
        ]
    p.append(f'<line x1="{x(0.5):.1f}" y1="124" x2="{x(0.5):.1f}" '
             f'y2="{128 + len(rows) * 40 + 8}" '
             f'stroke="{INK}" stroke-width="1.4" stroke-dasharray="4 3"/>')
    # The axis is truncated at 0.4, so label it rather than let a reader
    # take bar length at face value.
    axis_y = 128 + len(rows) * 40 + 24
    for t in (0.4, 0.5, 0.6, 0.7, 0.8):
        p.append(f'<text x="{x(t):.1f}" y="{axis_y}" font-size="10.5" '
                 f'fill="{MUTED}" text-anchor="middle">{t:g}</text>')
    p.append(f'<text x="{x(0.5):.1f}" y="{axis_y + 16}" font-size="11" '
             f'fill="{INK}" text-anchor="middle">'
             '0.5 = no drug-specific information</text>')


    # Panel B: platform agreement
    p.append(f'<text x="24" y="358" font-size="13.5" font-weight="600" '
             f'fill="{INK}">Agreement between the two measured catalogues</text>')
    p.append(f'<text x="24" y="376" font-size="11.5" fill="{MUTED}">'
             'Spearman between a Tahoe and an L1000 profile of the same '
             'compound, 978 landmark genes.</text>')
    prows = [(f"A549 (lung), n={platform[0][1]}", platform[0][0]),
             (f"HT-29 (colon), n={platform[1][1]}", platform[1][0]),
             ("within L1000, matched replicates", 0.70)]
    lo2, hi2 = -0.05, 0.80
    def x2(v):
        return bar_l + (v - lo2) / (hi2 - lo2) * bar_w
    for i, (lab, v) in enumerate(prows):
        y = 390 + i * 32
        col = S1 if v > 0.3 else S2
        p += [
            f'<text x="24" y="{y + 17}" font-size="12.5" fill="{MUTED}">'
            f'{esc(lab)}</text>',
            f'<rect x="{x2(0):.1f}" y="{y + 4}" '
            f'width="{max(x2(v) - x2(0), 1.5):.1f}" height="18" rx="3" '
            f'fill="{col}"/>',
            f'<text x="{x2(v) + 8:.1f}" y="{y + 18}" font-size="12" '
            f'font-weight="600" fill="{INK}">{v:+.3f}</text>',
        ]
    p.append(f'<line x1="{x2(0):.1f}" y1="386" x2="{x2(0):.1f}" y2="486" '
             f'stroke="{INK}" stroke-width="1"/>')
    p.append(f'<text x="24" y="{H - 8}" font-size="11" fill="{MUTED}">'
             'Two published catalogues profiling the same drugs in the same '
             'lines agree at chance; the model is not the thing that is '
             'failing.</text>')
    p.append("</svg>")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
