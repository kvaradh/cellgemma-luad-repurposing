#!/usr/bin/env python3
"""Render docs/reproducibility.svg from the salt-pair control.

Tahoe lists several drugs in two salt forms. The salts differ in SMILES, so
they ran as separate compounds, on separate shards, with separately drawn
control cells -- while being the same molecule in solution. That is an
end-to-end reproducibility control that cost nothing and was already sitting in
the compound list: it exercises control-cell sampling, prompt construction and
scoring together, across genuinely independent runs.

The figure's job is to put the within-pair gaps on the same axis as the
between-compound spread, because a gap of 0.054 means nothing until you know
the scale it sits on.

    python scripts/make_reproducibility_figure.py \\
        --pairs larotrectinib=0.018,neratinib=0.033,belumosudil=0.050,\\
irinotecan=0.058,fluvoxamine=0.081,crizotinib=0.107 \\
        --between 0.317 --span 1.45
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
    ap.add_argument("--pairs", required=True, help="name=gap,name=gap,...")
    ap.add_argument("--between", type=float, required=True,
                    help="median gap between random compounds")
    ap.add_argument("--span", type=float, required=True,
                    help="full range of the score, for scale")
    ap.add_argument("--out", default="docs/reproducibility.svg")
    a = ap.parse_args()

    pairs = []
    for item in a.pairs.replace("\n", "").split(","):
        if item.strip():
            k, v = item.split("=")
            pairs.append((k.strip(), float(v)))
    pairs.sort(key=lambda kv: kv[1])
    med = sorted(v for _, v in pairs)
    within = (med[len(med) // 2] if len(med) % 2
              else (med[len(med) // 2 - 1] + med[len(med) // 2]) / 2)

    W = 980
    LEFT, BARX, BARW = 34, 200, 600
    ROWH, Y0 = 36, 160
    H = Y0 + (len(pairs) + 2) * ROWH + 120
    scale = BARW / a.span

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{LEFT}" y="38" font-size="18" font-weight="600" fill="{INK}">'
         'The same molecule, scored twice, independently</text>',
         f'<text x="{LEFT}" y="61" font-size="13" fill="{MUTED}">'
         'Tahoe lists these drugs in two salt forms. Different SMILES, so '
         'they ran as separate compounds, on separate shards, with</text>',
         f'<text x="{LEFT}" y="79" font-size="13" fill="{MUTED}">'
         'separately drawn control cells -- but the same molecule in solution. '
         'Bars show the gap between the two runs.</text>',
         f'<text x="{LEFT}" y="108" font-size="13" font-weight="600" fill="{INK}">'
         f'Median within-pair gap {within:.3f} against {a.between:.3f} between '
         f'random compounds: {a.between / within:.1f}x tighter.</text>']

    # The scale bar makes "0.054 on a 1.45 range" legible without an axis.
    p += [f'<line x1="{BARX}" y1="{Y0 - 26}" x2="{BARX + BARW}" y2="{Y0 - 26}" '
          f'stroke="{GRID}" stroke-width="1.5"/>',
          f'<text x="{BARX}" y="{Y0 - 34}" font-size="11.5" fill="{MUTED}">0</text>',
          f'<text x="{BARX + BARW}" y="{Y0 - 34}" font-size="11.5" '
          f'text-anchor="end" fill="{MUTED}">'
          f'{a.span:.2f} = full range of the score</text>']

    for i, (name, gap) in enumerate(pairs):
        y = Y0 + i * ROWH
        w = max(gap * scale, 2)
        p += [f'<text x="{LEFT}" y="{y + 4}" font-size="13" fill="{INK}">{name}</text>',
              f'<rect x="{BARX}" y="{y - 8}" width="{w:.1f}" height="13" rx="4" '
              f'fill="{S1}"/>',
              f'<text x="{BARX + w + 9:.1f}" y="{y + 3}" font-size="12.5" '
              f'font-weight="600" fill="{INK}">{gap:.3f}</text>']

    y = Y0 + len(pairs) * ROWH + 14
    w = a.between * scale
    p += [f'<text x="{LEFT}" y="{y + 4}" font-size="13" font-weight="600" '
          f'fill="{INK}">two random compounds</text>',
          f'<rect x="{BARX}" y="{y - 8}" width="{w:.1f}" height="13" rx="4" '
          f'fill="{S2}"/>',
          f'<text x="{BARX + w + 9:.1f}" y="{y + 3}" font-size="12.5" '
          f'font-weight="600" fill="{INK}">{a.between:.3f}</text>']

    fy = y + 54
    for k, ln in enumerate([
        "This exercises control-cell sampling, prompt construction and scoring "
        "together, across runs that shared nothing.",
        "It does not test whether the predictions are right -- only that the "
        "pipeline returns the same answer when asked the same question.",
    ]):
        p.append(f'<text x="{LEFT}" y="{fy + k * 19}" font-size="12.5" '
                 f'fill="{MUTED}">{ln}</text>')
    p.append('</svg>')

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
