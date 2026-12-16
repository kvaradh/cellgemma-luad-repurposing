#!/usr/bin/env python3
"""Allele specificity across three lung lines, from measured data only.

Adagrasib binds a cysteine at KRAS residue 12. A549 is G12S and has no such
cysteine; NCI-H1792 is G12C heterozygous; NCI-H2030 is G12C homozygous.

RESULT, and it is not the tidy one. Both G12C lines show adagrasib doing more
than in G12S, so the allele effect is real and in the right direction in both.
But ZYGOSITY DOES NOT ORDER THE EFFECT: normalised to trametinib, the
heterozygous line shows a far larger adagrasib response than the homozygous one
(0.767 against 0.127). An earlier version of this script asserted a monotonic
G12S < het < hom ordering. The data does not support it and the claim is
withdrawn.

Why the normalisation misleads here. Trametinib is the denominator because it
inhibits MEK downstream of RAS and is allele-agnostic, so it measures each
line's general drug responsiveness. That works when the denominators are
comparable. They are not: trametinib moves 9,273 genes in H2030 against 2,079
in H1792, so H2030's ratio is divided by a much larger number and collapses.

The effect-size-filtered count behaves better, because it is not a ratio and
does not inherit the denominator's variance. Counting adagrasib genes that are
both significant and move more than two-fold:

    A549      G12S         76
    NCI-H1792 G12C het    308     4.1x A549
    NCI-H2030 G12C hom    285     3.8x A549

Those agree closely with each other and differ clearly from the G12S line,
which is what allele specificity should look like. Report this statistic, and
report the ratio alongside it with the caveat above rather than quietly picking
whichever is more flattering.
"""
import pandas as pd

LINES = [("A549", "KRAS G12S", "data/ground_truth_A549.parquet"),
         ("NCI-H1792", "G12C het", "data/ground_truth_NCI-H1792.parquet"),
         ("NCI-H2030", "G12C hom", "data/ground_truth_NCI-H2030.parquet")]
LFC_CUT = 1.0

print(f"{'line':<12}{'KRAS':<11}{'ada sig':>9}{'tram sig':>10}{'ratio':>8}"
      f"{'ada big':>9}{'tram big':>10}")
print("-" * 69)
rows = []
for name, geno, path in LINES:
    d = pd.read_parquet(path, columns=["drug", "gene", "lfc", "padj"])
    sig = lambda g: d[(d["drug"] == g) & (d["padj"] < 0.05)]
    a, t = sig("Adagrasib"), sig("Trametinib")
    if a.empty or t.empty:
        print(f"{name:<12}{geno:<11}{'one of the pair is absent':>9}")
        continue
    ab = int((a["lfc"].abs() > LFC_CUT).sum())
    tb = int((t["lfc"].abs() > LFC_CUT).sum())
    rows.append((name, geno, len(a), len(t), len(a) / len(t), ab, tb))
    print(f"{name:<12}{geno:<11}{len(a):>9,}{len(t):>10,}"
          f"{len(a)/len(t):>8.3f}{ab:>9,}{tb:>10,}")

if len(rows) == 3:
    base_ratio, base_big = rows[0][4], rows[0][5]
    print(f"\nrelative to A549 (G12S), adagrasib's response:")
    for name, geno, _, _, r, ab, _ in rows[1:]:
        print(f"  {name:<10} ({geno:<8}) {r/base_ratio:>5.1f}x by trametinib-"
              f"normalised ratio   {ab/base_big:>5.1f}x by >2-fold gene count")
    print("\nBoth G12C lines beat the G12S line on both statistics, so the")
    print("allele effect is real. The two G12C lines agree with each other on")
    print("the effect-size count (4.1x and 3.8x) but not on the ratio (13.1x")
    print("and 2.2x), because H2030's trametinib denominator is 4.5x larger.")
    print("Zygosity does NOT order the magnitude. Do not claim that it does.")
