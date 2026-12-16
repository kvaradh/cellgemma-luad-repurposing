#!/usr/bin/env python3
"""Render docs/selectivity_validation.svg from the test's own numbers.

The figure is generated from tests/test_pipeline.py rather than drawn by hand,
so it cannot drift from what the test actually asserts.

    python scripts/make_validation_figure.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cellgemma_screen.scoring import aggregate, connectivity, selectivity  # noqa: E402
import test_pipeline as T  # noqa: E402

S1, S2 = "#257de0", "#f47230"          # categorical slots 1-2, validated
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

W, ROW, PAD_T, PAD_B = 820, 68, 92, 104
LABEL_W, PLOT_L = 190, 230
PLOT_W = W - PLOT_L - 150


def compute() -> list[tuple[str, float, float, str]]:
    rng = random.Random(0)
    luad = T.make_sig(range(0, 30), range(270, 300), "luad")
    other = T.make_sig(range(100, 130), range(150, 180), "other")
    rev = list(reversed(T.GENES))
    cyto = (T.GENES[270:300][::-1] + T.GENES[150:180]
            + [g for g in T.GENES if g not in set(T.GENES[270:300]) | set(T.GENES[150:180])])
    spec = [
        ("True reverser", lambda: T.jitter(rev, rng=rng), "reverses LUAD only"),
        ("Noise", lambda: rng.sample(T.GENES, len(T.GENES)), "random ranking"),
        ("Generic cytotoxic", lambda: T.jitter(cyto, rng=rng), "reverses LUAD and the panel"),
    ]
    out = []
    for name, fn, note in spec:
        lists = [fn() for _ in range(6)]
        conn = aggregate([connectivity(r, luad) for r in lists])["median"]
        panel = sum(connectivity(r, other) for r in lists) / len(lists)
        out.append((name, conn, selectivity({"luad": conn, "other": panel}, "luad"), note))
    return out


def main() -> None:
    rows = compute()
    vals = [v for _, a, b, _ in rows for v in (a, b)]
    lo, hi = min(vals + [0]) - 0.25, max(vals + [0]) + 0.25
    x = lambda v: PLOT_L + (v - lo) / (hi - lo) * PLOT_W  # noqa: E731
    zero, H = x(0), PAD_T + len(rows) * ROW + PAD_B

    p: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" font-family="system-ui,-apple-system,Segoe UI,sans-serif">',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="34" font-size="17" font-weight="600" fill="{INK}">'
        'Selectivity separates a real hit from a cell-killer</text>',
        f'<text x="24" y="56" font-size="13" fill="{MUTED}">'
        'Synthetic compounds with known ground truth. Negative connectivity = reverses the '
        'target signature.</text>',
    ]

    # Legend
    for i, (lab, col) in enumerate([("Connectivity", S1), ("Selectivity", S2)]):
        lx = 24 + i * 165
        p += [f'<rect x="{lx}" y="68" width="11" height="11" rx="2.5" fill="{col}"/>',
              f'<text x="{lx + 17}" y="78" font-size="12.5" fill="{MUTED}">{lab}</text>']

    p.append(f'<line x1="{zero}" y1="{PAD_T - 8}" x2="{zero}" y2="{PAD_T + len(rows) * ROW}" '
             f'stroke="{GRID}" stroke-width="1.5"/>')

    for i, (name, conn, sel, note) in enumerate(rows):
        top = PAD_T + i * ROW
        p += [f'<text x="24" y="{top + 20}" font-size="13.5" font-weight="600" fill="{INK}">{name}</text>',
              f'<text x="24" y="{top + 38}" font-size="11.5" fill="{MUTED}">{note}</text>']
        for j, (v, col) in enumerate([(conn, S1), (sel, S2)]):
            by, bh = top + 2 + j * 22, 16
            x0, x1 = min(zero, x(v)), max(zero, x(v))
            # 4px rounded data-end, square against the zero baseline.
            p.append(f'<rect x="{x0:.1f}" y="{by}" width="{max(x1 - x0, 1.5):.1f}" '
                     f'height="{bh}" rx="4" fill="{col}"/>')
            if abs(x1 - x0) > 8:  # square off the baseline end
                sq = x0 if v > 0 else x1 - 5
                p.append(f'<rect x="{sq:.1f}" y="{by}" width="5" height="{bh}" fill="{col}"/>')
            lx, anc = (x1 + 8, "start") if v > 0 else (x0 - 8, "end")
            p.append(f'<text x="{lx:.1f}" y="{by + 12}" font-size="12" text-anchor="{anc}" '
                     f'fill="{INK}">{v:+.2f}</text>')

    yb = PAD_T + len(rows) * ROW
    p += [f'<text x="{zero}" y="{yb + 20}" font-size="11.5" text-anchor="middle" fill="{MUTED}">0</text>',
          f'<text x="24" y="{yb + 44}" font-size="12.5" fill="{MUTED}">'
          'Connectivity alone ranks the cytotoxic above noise. Selectivity sends'
          '</text>',
          f'<text x="24" y="{yb + 61}" font-size="12.5" fill="{MUTED}">'
          'it negative while the true reverser stays positive.</text>',
          f'<text x="24" y="{yb + 86}" font-size="11.5" fill="{MUTED}">'
          'Validates the scoring pipeline on known ground truth. Says nothing about '
          'CellGemma’s predictions.</text>', '</svg>']

    out = ROOT / "docs" / "selectivity_validation.svg"
    out.write_text("\n".join(p))
    print(f"wrote {out}")
    for name, conn, sel, _ in rows:
        print(f"  {name:<20} conn={conn:+.3f}  sel={sel:+.3f}")


if __name__ == "__main__":
    main()
