#!/usr/bin/env python3
"""Is the Tahoe benchmark score explained by something other than accuracy?

A headline of "direction agreement 0.873" invites two obvious attacks, and both
are cheap to check against the per-compound table rather than argued away.

1. **Potency.** If accuracy tracks how many genes the compound actually moved,
   the headline is a statement about strong perturbagens and will not hold on
   the screening library, which is mostly weak ones.
2. **The majority sign.** A predictor that always guesses the commoner direction
   scores well above chance. The margin over that baseline, per compound and at
   the tails, is the honest effect size.

    python scripts/17b_benchmark_confounds.py \\
        --benchmark results/benchmark_vs_tahoe.csv \\
        --majority results/majority_baseline.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Run from the repository root, Python puts scripts/ on the path and not the
# root, so the package needs saying explicitly. Without this the script dies on
# its first import rather than on a missing input.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cellgemma_screen.selection import drug_key  # noqa: E402

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import _spearman  # noqa: E402


def _markdown_table(frame) -> str:
    """A markdown table without pandas' to_markdown, which needs `tabulate`.

    One optional dependency for one table in one report is not worth an
    ImportError in a fresh clone, so the four lines are written out here.
    """
    head = [str(frame.index.name or "")] + [str(c) for c in frame.columns]
    rows = [[str(i)] + [f"{v}" for v in frame.loc[i]] for i in frame.index]
    lines = ["| " + " | ".join(head) + " |",
             "|" + "|".join(["---"] + ["---:"] * len(frame.columns)) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", required=True)
    ap.add_argument("--majority")
    ap.add_argument("--out", default="results/benchmark_confounds.md")
    args = ap.parse_args()

    df = pd.read_csv(args.benchmark)
    if args.majority and Path(args.majority).exists():
        _maj = pd.read_csv(args.majority)[["drug", "majority"]]
        # Both tables are written by this project, but by different scripts
        # from different inputs, and how="left" turns a miss into a silent NaN
        # margin rather than an error.
        df = (df.assign(_k=[drug_key(d) for d in df["drug"]])
                .merge(_maj.assign(_k=[drug_key(d) for d in _maj["drug"]])
                           .drop(columns="drug"),
                       on="_k", how="left")
                .drop(columns="_k"))
        n_miss = int(df["majority"].isna().sum())
        if n_miss:
            print(f"note: {n_miss} of {len(df)} compounds have no majority "
                  f"baseline, so their margin is blank")
        df["margin"] = df["direction_agreement"] - df["majority"]

    out = [f"# Benchmark confound checks ({len(df)} compounds)\n\n"]
    out.append("| statistic | median | q25 | q75 |\n|---|---:|---:|---:|\n")
    for c in ("direction_agreement", "auroc", "spearman", "top100_agreement",
              "margin"):
        if c in df:
            out.append(f"| {c} | {df[c].median():.3f} | "
                       f"{df[c].quantile(.25):.3f} | {df[c].quantile(.75):.3f} |\n")

    out.append("\n## Does accuracy just track how much the drug did?\n\n")
    out.append("| statistic | Spearman vs n_sig_genes |\n|---|---:|\n")
    for c in ("direction_agreement", "spearman", "margin"):
        if c in df:
            r = _spearman(df["n_sig_genes"].to_numpy(float),
                          df[c].to_numpy(float))
            out.append(f"| {c} | {r:+.3f} |\n")

    q = pd.qcut(df["n_sig_genes"], 4,
                labels=["Q1 weakest", "Q2", "Q3", "Q4 strongest"])
    cols = [c for c in ("n_sig_genes", "direction_agreement", "spearman",
                        "margin") if c in df]
    out.append("\nBy quartile of how many genes the compound actually moved:\n\n")
    out.append(_markdown_table(
        df.groupby(q, observed=True)[cols].median().round(3)))
    out.append("\n")

    if "margin" in df:
        bad = int((df["margin"] <= 0).sum())
        out.append(
            f"\n## Margin over always-guessing-the-majority-direction\n\n"
            f"The model fails to beat that baseline on **{bad} of {len(df)}** "
            f"compounds, and the worst case is {df['margin'].min():+.3f}. "
            "A median margin is not an effect size if the tail is this long, so "
            "both are reported.\n"
        )

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("".join(out))
    print("".join(out))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
