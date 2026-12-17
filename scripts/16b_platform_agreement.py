#!/usr/bin/env python3
"""How well do two MEASURED platforms agree about the same drug? CPU only.

This is the number that decides what the Tahoe benchmark means. CellGemma
reproduces Tahoe's own fold changes in A549 at a median Spearman of about 0.51.
Whether that is good is unanswerable until something else is measured: how well
Tahoe and L1000 agree with *each other* about the same compound in the same cell
line. Both are real measurements of the same biology, so their disagreement is a
floor on how well any predictor can be scored against either one.

Three numbers, and they have to be read together:

* **Within L1000**, two replicate profiles of the same compound: median Spearman
  0.70 under matched dose and time, 0.09 pooled (`14b_measurement_ceiling.py`).
* **Across platforms**, Tahoe against L1000: computed here.
* **Model against Tahoe**, CellGemma: about 0.51, and on training data.

If cross-platform agreement comes in near or below 0.51, then the model
reproduces Tahoe about as well as another real experiment does, and the
benchmark has hit its ceiling rather than the model's. If it comes in well
above, there is headroom and the gap is the model's.

    python scripts/16b_platform_agreement.py \\
        --tahoe data/ground_truth_A549.parquet \\
        --l1000 data/l1000_a549 \\
        --out results/platform_agreement.csv

The Tahoe table is sorted by cell line with one contrast per row group, so read
row-group statistics and fetch only the groups that match. A streaming scan of
4.09 billion rows will report absences that are not real.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import _spearman  # noqa: E402
from cellgemma_screen.l1000 import L1000Cache  # noqa: E402


def normalise(x: str) -> str:
    x = str(x).lower().strip()
    x = re.sub(r"\s*\([^)]*\)\s*", " ", x)
    x = re.sub(r"^\(?[rs]\)-", "", x)
    return re.sub(r"[^a-z0-9]", "", x)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tahoe", required=True, nargs="+",
                    help="parquet(s) with drug, gene, log2FoldChange, padj. "
                         "Several parts are concatenated")
    ap.add_argument("--geneinfo", help="geneinfo_beta.txt, for --gene-set")
    ap.add_argument("--gene-set", default="landmark",
                    choices=["landmark", "all"],
                    help="landmark: the 978 genes L1000 physically measures. "
                         "This is the defensible comparison -- the other 11,350 "
                         "are imputed from those 978, so agreement computed "
                         "over them is partly a measure of L1000's own "
                         "inference model rather than of two experiments")
    ap.add_argument("--l1000", default="data/l1000_a549")
    ap.add_argument("--drug-col", default="drug")
    ap.add_argument("--gene-col", default="gene")
    ap.add_argument("--lfc-col", default="lfc")
    ap.add_argument("--padj-col", default="padj")
    ap.add_argument("--padj-max", type=float, default=None,
                    help="restrict to Tahoe's significant genes. Off by "
                         "default: selecting on significance in one platform "
                         "and correlating against the other inflates agreement, "
                         "because the selected genes are the ones that moved")
    ap.add_argument("--min-genes", type=int, default=150)
    ap.add_argument("--out", default="results/platform_agreement.csv")
    args = ap.parse_args()

    cache = L1000Cache.load(args.l1000)
    l_genes = {g: i for i, g in enumerate(cache.genes)}
    by_name: dict[str, list[int]] = {}
    for i, s in enumerate(cache.sigs):
        by_name.setdefault(normalise(s.cmap_name), []).append(i)
    print(f"L1000: {len(cache.sigs)} signatures, {len(by_name)} compounds")

    if args.gene_set == "landmark":
        if not args.geneinfo:
            sys.exit("--gene-set landmark needs --geneinfo")
        import csv as _csv
        with open(args.geneinfo, newline="") as fh:
            landmark = {d["gene_symbol"] for d in _csv.DictReader(fh, delimiter="\t")
                        if d["feature_space"] == "landmark"}
        before = len(l_genes)
        l_genes = {g: i for g, i in l_genes.items() if g in landmark}
        print(f"  restricted to {len(l_genes)} landmark genes (of {before})")

    cols = [args.drug_col, args.gene_col, args.lfc_col, args.padj_col]
    tah = pd.concat([pd.read_parquet(f, columns=cols) for f in args.tahoe],
                    ignore_index=True)
    print(f"Tahoe: {len(tah):,} drug-gene rows, "
          f"{tah[args.drug_col].nunique()} compounds")
    if args.padj_max is not None:
        tah = tah[tah[args.padj_col] <= args.padj_max]
        print(f"  {len(tah):,} rows at padj <= {args.padj_max}")

    sig_counts: dict[str, int] = {}
    if args.padj_col in tah.columns:
        sig_counts = (tah[tah[args.padj_col] < 0.05]
                      .groupby(args.drug_col).size().to_dict())

    rows = []
    for drug, grp in tah.groupby(args.drug_col, sort=False):
        key = normalise(drug)
        idxs = by_name.get(key)
        if not idxs:
            continue
        # Consensus L1000 profile for the compound, weighted by how much each
        # measurement moved the transcriptome -- the same consolidation the
        # baseline uses, so the two are comparable.
        w = np.nan_to_num([cache.sigs[i].tas for i in idxs], nan=0.0) + 1e-3
        prof = np.average(cache.matrix[idxs].astype(np.float32), axis=0,
                          weights=w)

        g = grp[args.gene_col].astype(str).to_numpy()
        lfc = grp[args.lfc_col].to_numpy(dtype=float)
        keep = np.fromiter((x in l_genes for x in g), dtype=bool, count=g.size)
        if int(keep.sum()) < args.min_genes:
            continue
        a = lfc[keep]
        b = prof[[l_genes[x] for x in g[keep]]]
        ok = np.isfinite(a) & np.isfinite(b)
        if int(ok.sum()) < args.min_genes:
            continue
        rho = _spearman(a[ok], b[ok])
        same_dir = float(np.mean(np.sign(a[ok]) == np.sign(b[ok])))
        rows.append({
            "drug": drug, "n_genes": int(ok.sum()),
            "spearman": rho, "direction_agreement": same_dir,
            "l1000_signatures": len(idxs),
            # Activity on each platform, so the result can be conditioned on
            # the compound having done something. Two measurements of nothing
            # agree only by chance, and pooling those with active compounds
            # reports the catalogue as noise -- the same trap that makes the
            # within-L1000 ceiling read 0.09 instead of 0.70.
            "l1000_tas": float(np.nanmax(
                [cache.sigs[i].tas for i in idxs])),
            "tahoe_n_sig": int(sig_counts.get(drug, 0)),
        })

    if not rows:
        sys.exit("no compound matched both platforms -- check the drug naming")
    df = pd.DataFrame(rows).sort_values("spearman", ascending=False)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)

    print(f"\n{len(df)} compounds measured on BOTH platforms in A549\n")
    print(f"| statistic | median | q25 | q75 |")
    print(f"|---|---:|---:|---:|")
    for c in ("spearman", "direction_agreement"):
        print(f"| {c} | {df[c].median():+.3f} | {df[c].quantile(.25):+.3f} | "
              f"{df[c].quantile(.75):+.3f} |")
    print(f"\nfraction with positive correlation: {(df['spearman'] > 0).mean():.2f}")
    act = df[(df["tahoe_n_sig"] >= 1000) & (df["l1000_tas"] >= 0.2)]
    if len(act):
        print(f"\nactive on BOTH platforms (Tahoe >= 1000 significant genes, "
              f"L1000 TAS >= 0.2): n = {len(act)}")
        print(f"  median Spearman {act['spearman'].median():+.3f}, "
              f"direction {act['direction_agreement'].median():.3f}")
        print("  Conditioning on activity is what lifted the within-L1000 "
              "ceiling from\n  0.09 to 0.70. If it does not lift this number, "
              "the disagreement is not\n  about inactive compounds.")
    print(f"wrote {args.out}")
    print("\nRead this beside the model's ~0.51 against Tahoe and the 0.70 "
          "within-L1000\nceiling. A model that matches cross-platform agreement "
          "has reached the\nresolution of the measurements, not the limit of "
          "what it could learn.")


if __name__ == "__main__":
    main()
