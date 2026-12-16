#!/usr/bin/env python3
"""Does the model predict THIS drug's response, or just A drug's response?

This is the question the whole screen depends on and nothing so far has asked
it directly. Every metric used up to now scores a prediction against the
measurement for the SAME compound, which cannot distinguish a model that knows
what each drug does from one that emits a plausible generic drug response. If
the prediction for drug A matches drug B's measurement just as well as it
matches drug A's, then per-gene accuracy of 0.89 is real and compound-level
ranking is impossible, which is exactly the pattern observed.

It is worth stating why the obvious explanation for that pattern is WRONG. If
drugs all moved the same genes, high accuracy with no discrimination would
follow trivially. They do not: two random drugs' measured responses correlate
at only +0.066, and never above +0.5. The drug-specific signal is present in
the data. The question is whether the model has it.

The test is retrieval. For each compound, correlate its prediction against
every compound's measurement and ask where its own measurement ranks. A model
with no drug-specific knowledge scores 0.5 -- its own measurement lands in the
middle of the pack. A perfect one scores 1.0. This is the standard check for a
perturbation model and it needs no signature, no threshold and no scoring
choice, so none of the earlier caveats apply to it.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/benchmark_A549")
    ap.add_argument("--ground-truth", default="data/ground_truth_A549.parquet")
    ap.add_argument("--min-genes", type=int, default=2000)
    ap.add_argument("--out", default="results/drug_identity.csv")
    args = ap.parse_args()

    gt = pd.read_parquet(args.ground_truth, columns=["drug", "gene", "lfc"])
    gt["gene"] = gt["gene"].str.upper()
    wide = gt.pivot_table(index="gene", columns="drug", values="lfc")
    # Drop any gene still missing for ANY drug. A partial row leaves NaNs in
    # the matrix, and a single NaN propagates through the standardisation and
    # the matmul to make every correlation NaN -- which the retrieval summary
    # then reports as a clean 0.000 with "own measurement ranked FIRST 100%",
    # a result that looks like an answer rather than an empty matrix.
    wide = wide.dropna(axis=0, how="any")
    print(f"measured matrix: {wide.shape[0]} genes x {wide.shape[1]} drugs "
          f"(complete rows only)")
    if wide.empty:
        sys.exit("no gene is measured for every drug; relax the filter")

    preds = {}
    for f in sorted(glob.glob(f"{args.run}/shard_*/*.jsonl")):
        recs = [json.loads(l) for l in open(f)]
        if not recs:
            continue
        d0 = recs[0]["drug"]
        name = d0["name"] if isinstance(d0, dict) else d0
        if name not in wide.columns:
            continue
        # Mean signed score across draws, so one noisy draw cannot dominate.
        acc: dict[str, list[float]] = {}
        for r in recs:
            n = len(r["ranked"])
            for i, (g, v) in enumerate(r["ranked"]):
                acc.setdefault(str(g).upper(), []).append(
                    (1 if v > 0 else -1) * (n - i) / n)
        s = pd.Series({g: float(np.mean(v)) for g, v in acc.items()})
        s = s.reindex(wide.index).fillna(0.0)
        if (s != 0).sum() >= args.min_genes:
            preds[name] = s

    print(f"predictions usable: {len(preds)}\n")
    if len(preds) < 30:
        sys.exit("too few compounds finished for a retrieval test")

    names = list(preds)
    P = pd.DataFrame(preds)[names]
    M = wide[names]

    # Spearman across genes = Pearson on ranks; rank once, then one matmul.
    def z(df):
        r = df.rank(axis=0)
        return (r - r.mean()) / r.std(ddof=0)

    C = (z(P).T.values @ z(M).values) / len(P)

    own = np.diag(C)
    ranks, better = [], []
    for i in range(len(names)):
        others = np.delete(C[i], i)
        ranks.append(float(np.mean(own[i] > others)))
        better.append(int(np.sum(others > own[i])))

    d = pd.DataFrame({"drug": names, "own_correlation": own,
                      "retrieval_score": ranks, "n_better": better})
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    d.sort_values("retrieval_score", ascending=False).to_csv(args.out, index=False)

    print(f"{'retrieval score (0.5 = no drug-specific knowledge)':<52}"
          f"{np.mean(ranks):>8.3f}")
    print(f"{'  median':<52}{np.median(ranks):>8.3f}")
    print(f"{'own measurement ranked FIRST':<52}"
          f"{np.mean(np.array(better) == 0):>8.1%}")
    print(f"{'own measurement in the top 10%':<52}"
          f"{np.mean(np.array(ranks) > 0.9):>8.1%}")
    print(f"\ncorrelation with its OWN measurement:      "
          f"median {np.median(own):+.3f}")
    off = C[~np.eye(len(names), dtype=bool)]
    print(f"correlation with ANOTHER drug's measurement: "
          f"median {np.median(off):+.3f}")

    from scipy.stats import wilcoxon
    stat, p = wilcoxon(own, [np.median(np.delete(C[i], i))
                             for i in range(len(names))])
    print(f"\nown vs other, paired test: p = {p:.2e}")
    print("\nbest-identified compounds:")
    print(d.nlargest(8, "retrieval_score")[
        ["drug", "own_correlation", "retrieval_score"]].to_string(index=False))
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
