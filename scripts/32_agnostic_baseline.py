"""A drug-agnostic baseline for the gene-direction benchmark.

The benchmark asks how often CellGemma predicts the right direction of change
for each gene that actually moved. This script asks what a predictor that never
looks at the compound gets on the same question: for each gene, take the
consensus direction across OTHER compounds and use it for every compound.

The repository's shared-head result is the reason to expect this to work.
Across the 36 candidates, the top-50 upward gene lists of unrelated drugs
overlap by a mean of 21.2 of 50 against 0.22 for a uniform control, so a large
part of any predicted profile is the same whichever drug it is given.

Five-fold, so every compound is held out exactly once and the consensus it is
scored against is never fitted on its own measurement. Seed is the project's
shuffle seed. Needs no GPU and no data beyond the committed Tahoe ground truth.

    python scripts/32_agnostic_baseline.py --ground-truth data/ground_truth_A549.parquet

Writes results/baselines/agnostic_baseline.csv (per compound) and prints the comparison
against results/benchmark_vs_tahoe.csv.
"""
import argparse
import glob

import numpy as np
import pandas as pd

SEED = 20261215


def load_ground_truth(pattern: str) -> pd.DataFrame:
    files = sorted(glob.glob(pattern))
    if not files:
        raise SystemExit(f"no ground-truth parquet matched {pattern!r}")
    d = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    d["k"] = d["drug"].str.upper().str.strip()
    d["gene"] = d["gene"].str.upper()
    d["sgn"] = np.sign(d["lfc"]).astype(np.int8)
    d["sig"] = d["padj"] < 0.05
    return d


def fit_consensus(train: pd.DataFrame) -> pd.Series:
    """One direction per gene, from the training compounds only.

    Majority sign vote among significant calls, falling back to the sign of the
    mean log fold change for genes that no training compound moved.
    """
    sig = train[train["sig"]]
    vote = sig.groupby("gene")["sgn"].sum()
    mean = train.groupby("gene")["lfc"].mean()
    out = np.sign(vote).replace(0, np.nan).reindex(mean.index)
    return out.fillna(np.sign(mean)).astype(np.int8)


def score(consensus: pd.Series, test: pd.DataFrame, min_genes: int = 20):
    rows = []
    for k, g in test[test["sig"]].groupby("k"):
        pred = consensus.reindex(g["gene"]).to_numpy().astype(float)
        meas = g["sgn"].to_numpy()
        ok = ~np.isnan(pred)
        if ok.sum() < min_genes:
            continue
        rows.append({"drug": k, "agnostic": float((pred[ok] == meas[ok]).mean()),
                     "n_genes": int(ok.sum())})
    return pd.DataFrame(rows)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ground-truth", default="data/ground_truth_A549*.parquet")
    p.add_argument("--benchmark", default="results/benchmark_vs_tahoe.csv")
    p.add_argument("--out", default="results/baselines/agnostic_baseline.csv")
    p.add_argument("--paired-out", default="results/baselines/agnostic_baseline_paired.csv")
    p.add_argument("--folds", type=int, default=5)
    a = p.parse_args()

    d = load_ground_truth(a.ground_truth)
    drugs = np.array(sorted(d["k"].unique()))
    rng = np.random.default_rng(SEED)
    folds = np.array_split(rng.permutation(drugs), a.folds)

    parts = []
    for i, test_k in enumerate(folds):
        train = d[~d["k"].isin(test_k)]
        r = score(fit_consensus(train), d[d["k"].isin(test_k)])
        print(f"fold {i+1}: n={len(r):<4} median={r.agnostic.median():.3f} "
              f"mean={r.agnostic.mean():.3f}")
        parts.append(r.assign(fold=i + 1))

    ag = pd.concat(parts, ignore_index=True)
    ag.to_csv(a.out, index=False)
    print(f"\npooled: n={len(ag)} median={ag.agnostic.median():.3f} "
          f"mean={ag.agnostic.mean():.3f}\nwrote {a.out}")

    try:
        b = pd.read_csv(a.benchmark)
    except FileNotFoundError:
        return
    b["k"] = b["drug"].str.upper().str.strip()
    j = b.merge(ag.assign(k=ag["drug"]), on="k", suffixes=("", "_ag"))
    j["delta"] = j["direction_agreement"] - j["agnostic"]
    boot = np.array([np.median(rng.choice(j["delta"], len(j), replace=True))
                     for _ in range(5000)])
    print(f"\npaired against the benchmark, n={len(j)}")
    print(f"  CellGemma      median {j.direction_agreement.median():.3f}  "
          f"mean {j.direction_agreement.mean():.3f}")
    print(f"  drug-agnostic  median {j.agnostic.median():.3f}  "
          f"mean {j.agnostic.mean():.3f}")
    print(f"  margin         median {j.delta.median():+.3f} "
          f"(95% CI {np.percentile(boot, 2.5):+.3f} to "
          f"{np.percentile(boot, 97.5):+.3f})")
    print(f"  CellGemma is the better predictor on "
          f"{100 * (j.delta > 0).mean():.0f}% of compounds")
    j.to_csv(a.paired_out, index=False)
    print(f"  wrote {a.paired_out}")
    print("\nThe two sides are not scored on identical gene sets: the benchmark "
          "scores\nCellGemma on the genes each draw emitted, this baseline on "
          "every significantly\nmoved gene. 32b_matched_gene_sets.py is the "
          "check on that difference, and\nresults/baselines/README.md states "
          "what it does and does not settle.")


if __name__ == "__main__":
    main()
