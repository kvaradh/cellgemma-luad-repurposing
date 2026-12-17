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


def coverage_counts(library: Path, siginfo: Path, cell: str) -> dict[str, int]:
    import pandas as pd

    lib = (pd.read_parquet(library) if library.suffix == ".parquet"
           else pd.read_csv(library))
    names = {n.lower() for n in lib["name"].astype(str)}
    cell_any: set[str] = set()
    any_cell: set[str] = set()
    with open(siginfo, newline="") as fh:
        for d in csv.DictReader(fh, delimiter="\t"):
            if d["pert_type"] != "trt_cp":
                continue
            n = d["cmap_name"].lower()
            any_cell.add(n)
            if d["cell_iname"] == cell:
                cell_any.add(n)
    return {
        "total": len(names),
        "cell": len(names & cell_any),
        "any": len(names & any_cell),
    }


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ceiling", default="results/measurement_ceiling.json")
    ap.add_argument("--library", default="data/library_hub.parquet")
    ap.add_argument("--siginfo", default="data/lincs/siginfo_beta.txt")
    ap.add_argument("--cell", default="A549")
    ap.add_argument("--out", default="docs/method_comparison.svg")
    args = ap.parse_args()

    for p in (args.ceiling, args.library, args.siginfo):
        if not Path(p).exists():
            sys.exit(f"missing {p} -- run the analysis before the figure")

    data = json.loads(Path(args.ceiling).read_text())
    ceil = data["profile_spearman"]
    cov = coverage_counts(Path(args.library), Path(args.siginfo), args.cell)

    H = 492
    p: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" '
        'font-family="system-ui,-apple-system,Segoe UI,sans-serif">',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="34" font-size="17" font-weight="600" fill="{INK}">'
        'What the measured catalogue can and cannot answer</text>',
        f'<text x="24" y="56" font-size="13" fill="{MUTED}">'
        'Both panels are measured. Neither depends on a CellGemma run.</text>',
    ]

    # ---- panel A: coverage ------------------------------------------------
    total = cov["total"]
    bar_l, bar_w = 232, 520
    p.append(f'<text x="24" y="98" font-size="13.5" font-weight="600" '
             f'fill="{INK}">Coverage of the 2,427-compound Repurposing Hub library</text>')
    for i, (label, have) in enumerate((
        (f"{args.cell} only", cov["cell"]),
        ("any L1000 cell line", cov["any"]),
    )):
        y = 116 + i * 46
        wm = bar_w * have / total
        p += [
            f'<text x="24" y="{y + 20}" font-size="12.5" fill="{MUTED}">'
            f'{esc(label)}</text>',
            f'<rect x="{bar_l}" y="{y}" width="{wm:.1f}" height="26" rx="4" '
            f'fill="{S1}"/>',
            f'<rect x="{bar_l + wm:.1f}" y="{y}" width="{bar_w - wm:.1f}" '
            f'height="26" rx="4" fill="{S2}"/>',
            f'<text x="{bar_l + wm / 2:.1f}" y="{y + 18}" font-size="12" '
            f'font-weight="600" fill="#ffffff" text-anchor="middle">'
            f'{have} ({have / total:.0%})</text>',
            f'<text x="{bar_l + wm + (bar_w - wm) / 2:.1f}" y="{y + 18}" '
            f'font-size="12" font-weight="600" fill="#ffffff" '
            f'text-anchor="middle">{total - have} ({1 - have / total:.0%})</text>',
        ]
    p += [
        f'<rect x="232" y="212" width="11" height="11" rx="2.5" fill="{S1}"/>',
        f'<text x="249" y="222" font-size="12" fill="{MUTED}">'
        'has a measured profile</text>',
        f'<rect x="438" y="212" width="11" height="11" rx="2.5" fill="{S2}"/>',
        f'<text x="455" y="222" font-size="12" fill="{MUTED}">'
        'no measured profile: only a model can score it</text>',
        f'<text x="24" y="90" font-size="11.5" fill="{MUTED}"></text>',
    ]

    # ---- panel B: the ceiling --------------------------------------------
    keys = [("all_pairs", "all replicate pairs"),
            ("active_only", "active compounds only"),
            ("same_dose_and_time", "same dose and time"),
            ("active_and_same_dose_and_time", "active, same dose and time")]
    p.append(f'<text x="24" y="276" font-size="13.5" font-weight="600" '
             f'fill="{INK}">How well the measurement agrees with itself</text>')
    p.append(f'<text x="24" y="294" font-size="11.5" fill="{MUTED}">'
             'Spearman between two L1000 profiles of the same compound in '
             f'{esc(args.cell)}. This is the ceiling any prediction is '
             'scored against.</text>')
    scale = bar_w  # rho in [0, 1] maps onto the same bar width
    for i, (k, label) in enumerate(keys):
        d = ceil[k]
        y = 308 + i * 32
        med, q25, q75 = d["median"], d["q25"], d["q75"]
        col = S1 if k == "active_and_same_dose_and_time" else "#9fb9d9"
        p += [
            f'<text x="24" y="{y + 17}" font-size="12.5" fill="{MUTED}">'
            f'{esc(label)}</text>',
            f'<rect x="{bar_l}" y="{y + 4}" width="{max(med, 0) * scale:.1f}" '
            f'height="18" rx="3" fill="{col}"/>',
            f'<line x1="{bar_l + max(q25, 0) * scale:.1f}" y1="{y + 13}" '
            f'x2="{bar_l + q75 * scale:.1f}" y2="{y + 13}" stroke="{INK}" '
            'stroke-width="1.2"/>',
            f'<text x="{bar_l + q75 * scale + 8:.1f}" y="{y + 17}" '
            f'font-size="12" font-weight="600" fill="{INK}">{med:.2f}</text>',
        ]
    # rho axis
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        x = bar_l + t * scale
        p.append(f'<line x1="{x:.1f}" y1="308" x2="{x:.1f}" y2="436" '
                 f'stroke="{GRID}" stroke-width="1"/>')
        p.append(f'<text x="{x:.1f}" y="452" font-size="11" fill="{MUTED}" '
                 f'text-anchor="middle">{t:g}</text>')

    p.append(f'<text x="24" y="{H - 12}" font-size="11" fill="{MUTED}">'
             f'n = {data["n_compounds"]} compounds with replicate signatures; '
             'bars are medians, lines the interquartile range.</text>')
    p.append("</svg>")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
