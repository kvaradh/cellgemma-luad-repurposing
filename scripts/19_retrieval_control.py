#!/usr/bin/env python3
"""Can a real experiment retrieve its own compound? The control for the retrieval test.

The retrieval test asks: correlate one predicted drug response against every
measured response, and see where the matching compound's own measurement ranks.
It is the cleanest test of drug-specific knowledge available, because it needs
no signature, no threshold and no scoring choice. CellGemma scores 0.585 mean
against 0.5 for no drug-specific information at all.

The question that number cannot answer on its own is what a *good* score would
be. So this runs the identical test with one substitution: in place of a
prediction, a real L1000 measurement of the same compound in the same cell line.
L1000 is a genuine experiment, with every piece of drug-specific information a
measurement can have.

If L1000 also scores near 0.5, the ceiling is cross-platform disagreement and
the retrieval test is bounded by the data rather than by the model -- and
CellGemma's 0.585 is then not a failure, it is near the achievable maximum.
If L1000 scores well above 0.585, the gap is real and the model is missing
drug-specific information a measurement does carry.

    python scripts/19_retrieval_control.py \\
        --tahoe data/ground_truth_A549_part*.parquet \\
        --l1000 data/l1000_a549 \\
        --geneinfo data/lincs/geneinfo_beta.txt
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.l1000 import L1000Cache  # noqa: E402


def normalise(x: str) -> str:
    x = str(x).lower().strip()
    x = re.sub(r"\s*\([^)]*\)\s*", " ", x)
    x = re.sub(r"^\(?[rs]\)-", "", x)
    return re.sub(r"[^a-z0-9]", "", x)


def rank_corr_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Spearman between every row of a and every row of b, via rank + Pearson."""
    def ranked(m):
        r = np.argsort(np.argsort(m, axis=1), axis=1).astype(np.float32)
        r -= r.mean(axis=1, keepdims=True)
        r /= np.linalg.norm(r, axis=1, keepdims=True) + 1e-12
        return r
    return ranked(a) @ ranked(b).T


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tahoe", required=True, nargs="+")
    ap.add_argument("--l1000", required=True)
    ap.add_argument("--geneinfo", required=True)
    ap.add_argument("--gene-set", default="landmark", choices=["landmark", "all"])
    ap.add_argument("--out", default="results/retrieval_control.csv")
    args = ap.parse_args()

    cache = L1000Cache.load(args.l1000)
    genes = list(cache.genes)
    if args.gene_set == "landmark":
        import csv as _csv
        with open(args.geneinfo, newline="") as fh:
            lm = {d["gene_symbol"] for d in _csv.DictReader(fh, delimiter="\t")
                  if d["feature_space"] == "landmark"}
        genes = [g for g in genes if g in lm]
    gidx = {g: i for i, g in enumerate(cache.genes)}
    keep = np.array([gidx[g] for g in genes])
    print(f"{len(genes)} genes in the shared space")

    tah = pd.concat([pd.read_parquet(f, columns=["drug", "gene", "lfc"])
                     for f in args.tahoe], ignore_index=True)
    tah = tah[tah["gene"].isin(set(genes))]
    wide = tah.pivot_table(index="drug", columns="gene", values="lfc",
                           aggfunc="mean")
    wide = wide.reindex(columns=genes).dropna(axis=0, thresh=int(0.9 * len(genes)))
    wide = wide.fillna(0.0)
    print(f"Tahoe: {wide.shape[0]} compounds x {wide.shape[1]} genes")

    by_name: dict[str, list[int]] = {}
    for i, s in enumerate(cache.sigs):
        by_name.setdefault(normalise(s.cmap_name), []).append(i)

    rows_l, names = [], []
    for drug in wide.index:
        idxs = by_name.get(normalise(drug))
        if not idxs:
            continue
        w = np.nan_to_num([cache.sigs[i].tas for i in idxs], nan=0.0) + 1e-3
        prof = np.average(cache.matrix[idxs].astype(np.float32), axis=0,
                          weights=w)[keep]
        rows_l.append(prof)
        names.append(drug)
    if len(names) < 20:
        sys.exit(f"only {len(names)} compounds on both platforms -- too few")
    print(f"{len(names)} compounds measured on both platforms")

    query = np.asarray(rows_l, dtype=np.float32)
    target = wide.to_numpy(dtype=np.float32)
    C = rank_corr_matrix(query, target)

    target_pos = {d: i for i, d in enumerate(wide.index)}
    out = []
    for k, drug in enumerate(names):
        j = target_pos[drug]
        own = float(C[k, j])
        others = np.delete(C[k], j)
        # Fraction of other compounds the correct one beats: 0.5 is no
        # drug-specific information, 1.0 is perfect retrieval.
        score = float((own > others).mean())
        rank = int((others > own).sum()) + 1
        out.append({"drug": drug, "retrieval_score": score, "rank": rank,
                    "n_candidates": len(others) + 1, "own_corr": own,
                    "mean_other_corr": float(others.mean())})

    df = pd.DataFrame(out).sort_values("retrieval_score", ascending=False)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)

    n = len(df)
    print(f"\n=== L1000 measurement retrieving its own Tahoe measurement ===")
    print(f"  compounds                {n}")
    print(f"  retrieval score   mean   {df['retrieval_score'].mean():.3f}")
    print(f"                    median {df['retrieval_score'].median():.3f}")
    print(f"  ranked first             {(df['rank'] == 1).mean():.1%}")
    print(f"  in the top 10%           {(df['rank'] <= max(1, n // 10)).mean():.1%}"
          f"  (10% expected)")
    print(f"  corr with own            {df['own_corr'].mean():+.3f}")
    print(f"  corr with another drug   {df['mean_other_corr'].mean():+.3f}")
    print(f"\nbest retrieved: "
          + ", ".join(f"{r.drug.split(' (')[0]} {r.retrieval_score:.2f}"
                      for r in df.head(5).itertuples()))
    print(f"\nwrote {args.out}")
    print("\nCompare against the model's retrieval score on the same test. A "
          "real\nmeasurement is the upper bound on how much drug-specific "
          "information can\nbe carried across these two datasets at all.")


if __name__ == "__main__":
    main()
