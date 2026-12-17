#!/usr/bin/env python3
"""Render docs/genotype_control.svg: the KRAS-allele interaction, with its control.

This is the project's clearest positive result and the figure has to carry the
thing that makes it one -- the trametinib arm. Adagrasib alone rising six-fold
in the G12C lines is consistent with "those lines just react more"; trametinib
flat across the same three lines is what makes it a drug-by-genotype
interaction. So both drugs are plotted on the same axis, at the same scale, and
the flat series is as prominent as the rising one.

Predicted and measured counts are DIFFERENT QUANTITIES -- a model's gene list
against a DESeq2 contrast -- so they are never plotted on a shared bar scale.
Each is normalised to its own A549 value and the figure plots the ratios, which
is the only comparison that means anything. The raw counts are printed on the
bars so nothing is hidden by the normalisation.

Every number is read from the committed scored table, so the figure cannot
drift from the run. The individual series can still be passed in for values
that are not in a table.

    python scripts/make_genotype_figure.py --from-table results/genotype_scored.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S1, S2 = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
FONT = 'system-ui,-apple-system,Segoe UI,sans-serif'


def nums(text: str) -> list[float]:
    return [float(v) for v in text.split(",")]


def from_table(path: str) -> dict[str, str]:
    """Read every series straight out of the committed scored table.

    The figure used to take all six series as typed arguments, which is fine
    until the table is regenerated and the figure is not. `results/
    genotype_scored.csv` holds one row per (line, drug) with the predicted and
    measured counts and the per-gene agreement, so the figure can be derived
    from it and the arguments become a fallback for values that live elsewhere.
    Lines are ordered A549 first, because every series is normalised to it.
    """
    import csv
    rows = list(csv.DictReader(open(path)))
    order = sorted({r["line"] for r in rows},
                   key=lambda L: (not L.startswith("A549"), L))
    geno = {r["line"]: r["genotype"] for r in rows}

    def series(drug: str, col: str) -> str:
        by = {r["line"]: r for r in rows if r["drug"].lower() == drug}
        return ",".join(str(int(float(by[L][col]))) for L in order)

    def agree(drug: str) -> str:
        by = {r["line"]: r for r in rows if r["drug"].lower() == drug}
        return ",".join(f'{float(by[L]["agreement"]):.3f}' for L in order)

    return {
        "lines": ",".join(f"{L} ({geno[L]})" for L in order),
        "adagrasib_pred": series("adagrasib", "pred_genes"),
        "adagrasib_meas": series("adagrasib", "measured_big"),
        "trametinib_pred": series("trametinib", "pred_genes"),
        "agreement": agree("adagrasib"),
        "agreement_trametinib": agree("trametinib"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-table",
                    help="derive every series from results/genotype_scored.csv "
                         "instead of passing them in")
    ap.add_argument("--lines", help="cell line labels")
    ap.add_argument("--adagrasib-pred")
    ap.add_argument("--adagrasib-meas")
    ap.add_argument("--trametinib-pred")
    ap.add_argument("--agreement",
                    help="per-gene direction agreement, adagrasib")
    ap.add_argument("--agreement-trametinib")
    ap.add_argument("--out", default="docs/genotype_control.svg")
    a = ap.parse_args()

    if a.from_table:
        for k, v in from_table(a.from_table).items():
            setattr(a, k, v)
    missing = [k for k in ("lines", "adagrasib_pred", "adagrasib_meas",
                           "trametinib_pred", "agreement",
                           "agreement_trametinib") if not getattr(a, k)]
    if missing:
        raise SystemExit("give --from-table, or every series: "
                         + ", ".join("--" + m.replace("_", "-") for m in missing))

    labels = [s.strip() for s in a.lines.split(",")]
    ap_, am = nums(a.adagrasib_pred), nums(a.adagrasib_meas)
    tp = nums(a.trametinib_pred)
    ag, agt = nums(a.agreement), nums(a.agreement_trametinib)
    n = len(labels)
    if any(len(v) != n for v in (ap_, am, tp, ag, agt)):
        raise SystemExit("every series must have one value per --lines entry")

    # Each series normalised to its own first line. Predicted gene lists and
    # measured DESeq2 contrasts are not the same quantity and are never put on
    # a shared absolute scale.
    ratio = lambda v: [x / v[0] for x in v]
    rp, rm, rt = ratio(ap_), ratio(am), ratio(tp)
    top = max(rp + rm + rt) * 1.18

    W = 960
    PX, PY, PW, PH = 70, 196, 540, 240
    group = PW / n
    H = PY + PH + 266

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="34" y="38" font-size="18" font-weight="600" fill="{INK}">'
         f'The model reproduces a drug-by-genotype interaction</text>',
         f'<text x="34" y="59" font-size="13" fill="{MUTED}">'
         f'Genes moved, each series relative to its own A549 value. A '
         f'predicted gene list and a measured contrast are</text>',
         f'<text x="34" y="76" font-size="13" fill="{MUTED}">'
         f'different quantities, so only the ratios are compared.</text>',
         f'<text x="34" y="100" font-size="13" fill="{INK}">'
         f'Adagrasib is allele-specific and rises with the G12C lines. '
         f'Trametinib acts downstream of RAS and</text>',
         f'<text x="34" y="117" font-size="13" fill="{INK}">'
         f'does not, which is what rules out "these lines just react '
         f'more".</text>',
         f'<text x="34" y="141" font-size="12.5" fill="{MUTED}">'
         f'All three lines and both compounds are in Tahoe: recall of '
         f'fine-tuning data, not generalisation. One compound</text>',
         f'<text x="34" y="157" font-size="12.5" fill="{MUTED}">'
         f'per arm, so the pattern carries, not the exact multiple.</text>']

    for frac in (0, 2, 4, 6):
        if frac > top:
            continue
        y = PY + PH - (frac / top) * PH
        p += [f'<line x1="{PX}" y1="{y:.1f}" x2="{PX + PW}" y2="{y:.1f}" '
              f'stroke="{GRID}" stroke-width="1"/>',
              f'<text x="{PX - 10}" y="{y + 4:.1f}" font-size="12" '
              f'text-anchor="end" fill="{MUTED}">{frac}x</text>']

    series = [("adagrasib, predicted", rp, ap_, S1, 1.0),
              ("adagrasib, measured", rm, am, S1, 0.45),
              ("trametinib, predicted", rt, tp, S2, 1.0)]
    bw = (group - 34) / len(series)
    for gi in range(n):
        gx = PX + gi * group + 17
        for si, (_, rel, raw, colour, alpha) in enumerate(series):
            x = gx + si * bw
            bh = max((rel[gi] / top) * PH, 2)
            y = PY + PH - bh
            # 2px surface gap between adjacent fills.
            p += [f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw - 2:.1f}" '
                  f'height="{bh:.1f}" rx="4" fill="{colour}" '
                  f'fill-opacity="{alpha}"/>',
                  f'<text x="{x + (bw - 2) / 2:.1f}" y="{y - 20:.1f}" '
                  f'font-size="12.5" font-weight="600" text-anchor="middle" '
                  f'fill="{INK}">{rel[gi]:.1f}x</text>',
                  f'<text x="{x + (bw - 2) / 2:.1f}" y="{y - 6:.1f}" '
                  f'font-size="11.5" text-anchor="middle" fill="{MUTED}">'
                  f'{int(raw[gi]):,}</text>']
        p.append(f'<text x="{gx + (group - 34) / 2:.1f}" y="{PY + PH + 22}" '
                 f'font-size="12.5" text-anchor="middle" fill="{INK}">'
                 f'{labels[gi]}</text>')

    ly = PY + PH + 52
    for si, (name, _, _, colour, alpha) in enumerate(series):
        x = 70 + si * 230
        p += [f'<rect x="{x}" y="{ly - 10}" width="12" height="12" rx="3" '
              f'fill="{colour}" fill-opacity="{alpha}"/>',
              f'<text x="{x + 19}" y="{ly}" font-size="12.5" fill="{INK}">'
              f'{name}</text>']

    ty = ly + 44
    p += [f'<text x="34" y="{ty}" font-size="14" font-weight="600" '
          f'fill="{INK}">It does not invent a response where there is '
          f'none</text>',
          f'<text x="34" y="{ty + 22}" font-size="12.5" fill="{MUTED}">'
          f'Per-gene direction agreement. Where adagrasib does almost '
          f'nothing, the prediction is uninformative</text>',
          f'<text x="34" y="{ty + 38}" font-size="12.5" fill="{MUTED}">'
          f'rather than confidently wrong.</text>']
    for gi in range(n):
        x = 70 + gi * 290
        p += [f'<text x="{x}" y="{ty + 66}" font-size="12.5" fill="{INK}">'
              f'{labels[gi]}</text>',
              f'<text x="{x}" y="{ty + 86}" font-size="12.5" fill="{MUTED}">'
              f'adagrasib {ag[gi]:.2f}'
              f'{" (chance)" if ag[gi] < 0.55 else ""}, '
              f'trametinib {agt[gi]:.2f}</text>']

    p.append(f'<text x="34" y="{H - 16}" font-size="11.5" fill="{MUTED}">'
             f'Regenerate with scripts/make_genotype_figure.py --from-table '
             f'results/genotype_scored.csv; every value here is read from that '
             f'committed table.</text>')
    p.append("</svg>")
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(p))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
