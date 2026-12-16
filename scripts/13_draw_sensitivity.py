#!/usr/bin/env python3
"""How many draws does a compound actually need?

Every compound in the benchmark arm has 30 draws (10 control cells x 3 samples).
Subsampling those draws to n and re-scoring answers, at zero GPU cost, the
question every depth decision in this project turned on: what does a shallower
run lose?

Two different losses, and they are not the same thing:

  stability   how close the n-draw score is to the 30-draw score for the same
              compound. A shallow run can be unbiased and still be noisy.
  recall      what fraction of the 30-draw top-K is still in the n-draw top-K.
              This is the one that matters for a screen, because a compound
              dropped at the selection step is never looked at again. A false
              negative here is invisible in any downstream number.

Subsampling is repeated with different draws each time and averaged, so the
answer is not an artefact of which draws happened to come first.
"""
from __future__ import annotations

import argparse
import glob
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def agreement(recs, measured, idx):
    """Median direction agreement over the chosen draws."""
    out = []
    for i in idx:
        pred = {str(x[0]).upper(): x[1] for x in recs[i]["ranked"]}
        shared = [g for g in pred if g in measured]
        if len(shared) < 20:
            continue
        p = np.array([pred[g] for g in shared])
        m = np.array([measured[g] for g in shared])
        out.append(float(np.mean(np.sign(p) == np.sign(m))))
    return float(np.median(out)) if out else np.nan


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/benchmark_A549")
    ap.add_argument("--ground-truth", default="data/ground_truth_A549.parquet")
    ap.add_argument("--draws", type=int, nargs="+", default=[1, 2, 4, 8, 15, 30])
    ap.add_argument("--repeats", type=int, default=20)
    ap.add_argument("--top-k", type=int, nargs="+", default=[20, 50, 100])
    ap.add_argument("--out", default="results/draw_sensitivity.csv")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    gt = pd.read_parquet(args.ground_truth, columns=["drug", "gene", "lfc", "padj"])
    gt = gt[gt["padj"] < 0.05]
    gt["k"] = gt["drug"].str.upper().str.strip()
    lut = {k: dict(zip(g["gene"].str.upper(), g["lfc"]))
           for k, g in gt.groupby("k")}

    rng = np.random.default_rng(args.seed)
    rows = []
    for f in sorted(glob.glob(f"{args.run}/shard_*/*.jsonl")):
        recs = [json.loads(l) for l in open(f)]
        if not recs:
            continue
        d0 = recs[0]["drug"]
        name = d0["name"] if isinstance(d0, dict) else d0
        measured = lut.get(name.upper().strip())
        if not measured or len(measured) < 50:
            continue
        full = agreement(recs, measured, range(len(recs)))
        if full != full:
            continue
        r = {"drug": name, "n_records": len(recs), "full": full}
        for n in args.draws:
            if n > len(recs):
                continue
            vals = [agreement(recs, measured,
                              rng.choice(len(recs), n, replace=False))
                    for _ in range(args.repeats)]
            vals = [v for v in vals if v == v]
            r[f"d{n}"] = float(np.mean(vals)) if vals else np.nan
            r[f"d{n}_sd"] = float(np.std(vals)) if vals else np.nan
        rows.append(r)

    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)
    print(f"compounds: {len(df)}\n")

    print("STABILITY -- mean score at n draws, and its spread across resamples")
    print(f"{'draws':>6}{'mean score':>12}{'spread':>9}{'bias vs 30':>12}")
    print("-" * 39)
    ref = df["full"].mean()
    for n in args.draws:
        c = f"d{n}"
        if c not in df:
            continue
        print(f"{n:>6}{df[c].mean():>12.3f}{df[c + '_sd'].mean():>9.3f}"
              f"{df[c].mean() - ref:>+12.3f}")

    print("\nRECALL -- fraction of the 30-draw top-K still in the n-draw top-K")
    print(f"{'draws':>6}" + "".join(f"{'top' + str(k):>10}" for k in args.top_k))
    print("-" * (6 + 10 * len(args.top_k)))
    for n in args.draws:
        c = f"d{n}"
        if c not in df:
            continue
        line = f"{n:>6}"
        for k in args.top_k:
            a = set(df.nlargest(min(k, len(df)), "full")["drug"])
            b = set(df.nlargest(min(k, len(df)), c)["drug"])
            line += f"{len(a & b) / max(len(a), 1):>10.2f}"
        print(line)

    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
