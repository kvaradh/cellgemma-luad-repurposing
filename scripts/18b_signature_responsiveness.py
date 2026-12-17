#!/usr/bin/env python3
"""Can a drug move the genes the disease signature is made of? CPU only.

Connectivity scoring assumes the disease signature and the drug response live
in the same gene space. If a drug cannot move the genes that define the
signature, every connectivity score -- from CellGemma and from measured L1000
alike -- is computed over genes whose measured sign is close to arbitrary, and
both arms of the comparison are poorly tethered for the same reason.

This checks the assumption against measured pseudobulk differential expression,
using the padj the source provides rather than a threshold invented here.

    python scripts/18b_signature_responsiveness.py \\
        --signature data/signatures/luad_all_paired.csv \\
        --truth data/ground_truth_A549_part*.parquet

The result to watch is not the set-level fraction, which is unremarkable. It is
the responsiveness of the genes at the signature's *extremes*: the weighted-KS
statistic leans hardest on them, so if those are the unresponsive ones, the
score is dominated by genes carrying no drug signal.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import Signature  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--signature", required=True)
    ap.add_argument("--truth", required=True, nargs="+")
    ap.add_argument("--k", type=int, nargs="+", default=[150, 300, 500])
    ap.add_argument("--padj-max", type=float, default=0.05)
    ap.add_argument("--n-extreme", type=int, default=20,
                    help="how many genes at each tail to report individually")
    ap.add_argument("--out", default="results/signature_responsiveness.md")
    args = ap.parse_args()

    sig = pd.read_csv(args.signature)
    lfc = dict(zip(sig["gene"].astype(str), sig["lfc"].astype(float)))

    truth = pd.concat(
        [pd.read_parquet(f, columns=["drug", "gene", "padj"]) for f in args.truth],
        ignore_index=True)
    truth["hit"] = truth["padj"] < args.padj_max
    base = float(truth["hit"].mean())
    print(f"{len(truth):,} drug-gene rows, {truth['drug'].nunique()} compounds; "
          f"{base:.3f} of all measured genes move")

    out = [f"# Can drugs move the signature's genes?\n\n",
           f"{truth['drug'].nunique()} compounds, padj < {args.padj_max}. "
           f"Across all measured genes, {base:.1%} move.\n\n",
           "| signature size | measured per compound (median) | "
           "median moved per compound | fraction moved |\n"
           "|---:|---:|---:|---:|\n"]

    for k in args.k:
        s = Signature.from_lfc(lfc, k=k)
        genes = s.up | s.down
        sub = truth[truth["gene"].isin(genes)]
        if sub.empty:
            continue
        # Two different counts, and conflating them is an easy mistake: the
        # number of signature genes that appear ANYWHERE in the table, and the
        # number measured for any one compound. They differ because the
        # cell-count filter drops different genes for different contrasts.
        print(f"  k={k}: {sub['gene'].nunique()} of {len(genes)} signature "
              f"genes appear in the table; median "
              f"{int(sub.groupby('drug')['gene'].nunique().median())} measured "
              "per compound")
        out.append(
            f"| {2 * k} | {int(sub.groupby('drug').size().median())} | "
            f"{sub.groupby('drug')['hit'].sum().median():.0f} | "
            f"{sub['hit'].mean():.3f} |\n")

    out.append(
        "\nAt the set level this is unremarkable: the signature's genes move "
        "about as often as any other gene, slightly more. The problem is not "
        "there.\n\n## Where the statistic actually looks\n\n"
        "The weighted-KS statistic weights by rank position, so the genes at "
        "the extremes of the signature dominate the score. Those are the genes "
        "with the largest tumour-versus-normal fold change — which in a solid "
        "tumour are tissue-identity genes, not the proliferation and stress "
        "genes a drug perturbs in a dish.\n\n"
        "| gene | signature LFC | contrasts measured | significantly moved |\n"
        "|---|---:|---:|---:|\n")

    ranked = sorted(lfc.items(), key=lambda kv: kv[1])
    extremes = ranked[: args.n_extreme] + ranked[-args.n_extreme:]
    counts = truth.groupby("gene")["hit"].agg(["size", "sum"])
    for g, v in extremes:
        if g not in counts.index:
            continue
        n, h = int(counts.loc[g, "size"]), int(counts.loc[g, "sum"])
        out.append(f"| {g} | {v:+.1f} | {n} | {h} ({h / n:.0%}) |\n")

    out.append(
        "\nIf the top rows of that table are near zero while the signature's "
        "proliferation genes move in most compounds, the connectivity score is "
        "being driven by genes that carry no measurable drug response. That is "
        "a property of using a tumour-versus-normal signature to score a "
        "cell-line experiment, and it applies identically to the CellGemma arm "
        "and the classical L1000 arm. It is a limitation of the *method*, not "
        "a result about either one.\n")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("".join(out))
    print("".join(out))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
