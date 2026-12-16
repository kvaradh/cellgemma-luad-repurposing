#!/usr/bin/env python3
"""Does the hit score predict anything real?

Everything else in this project validates the model's GENE-LEVEL output: does
it get the direction of each gene right. That is not the quantity the screen
selects on. The screen selects on CONNECTIVITY -- one number per compound,
summarising how well its response reverses the disease signature -- and a model
can be good at gene directions and still produce a connectivity ranking that
means nothing, because connectivity depends on the extremes of the ranking
rather than its bulk.

This is the test that closes that gap, and it is only possible because the
benchmark arm ran on compounds whose real responses are measured. Compute the
SAME connectivity statistic twice: once from CellGemma's ranking, once from the
measured fold changes for that compound in that cell line. If the two agree,
the hit ranking is tethered to the biology. If they do not, no amount of
gene-level accuracy rescues it, and the hit list is an artefact of the scoring
rather than a finding about the drugs.

The measured side is the ceiling, not a baseline: it is what a perfect
predictor of this cell line's response would score. Nothing here can beat it.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import (  # noqa: E402
    Signature, connectivity, signed_ranking,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/benchmark_A549")
    ap.add_argument("--ground-truth", default="data/ground_truth_A549.parquet")
    ap.add_argument("--signature", default="data/signatures/luad_all_paired.csv")
    ap.add_argument("--k", type=int, default=150)
    ap.add_argument("--min-coverage", type=float, default=5.0)
    ap.add_argument("--all-measured-genes", action="store_true",
                    help="build the measured reference from EVERY gene with a "
                         "fold change, not only the significant ones. The "
                         "significant-only reference leaves a median of 15 of "
                         "300 signature genes, so it may be too thin to serve "
                         "as ground truth at all; this distinguishes a bad "
                         "model score from a bad reference.")
    ap.add_argument("--out", default="results/connectivity_vs_measured.csv")
    args = ap.parse_args()

    sdf = pd.read_csv(args.signature)
    sig = Signature.from_lfc(dict(zip(sdf["gene"], sdf["lfc"])), k=args.k,
                             name=Path(args.signature).stem)
    sig_genes = {g.upper() for g in sig.up} | {g.upper() for g in sig.down}

    gt = pd.read_parquet(args.ground_truth,
                         columns=["drug", "gene", "lfc", "padj"])
    if not args.all_measured_genes:
        gt = gt[gt["padj"] < 0.05]
    print("measured reference: "
          + ("every gene with a fold change" if args.all_measured_genes
             else "significant genes only (padj<0.05)"))

    rows = []
    for f in sorted(glob.glob(f"{args.run}/shard_*/*.jsonl")):
        recs = [json.loads(l) for l in open(f)]
        if not recs:
            continue
        d0 = recs[0]["drug"]
        name = d0["name"] if isinstance(d0, dict) else d0

        sub = gt[gt["drug"] == name]
        if len(sub) < 200:
            continue

        # MEASURED connectivity: rank the real fold changes most-up to
        # most-down and run the identical statistic over them. This is the same
        # function, not a reimplementation, so any difference is in the data.
        measured_rank = list(sub.sort_values("lfc", ascending=False)["gene"]
                             .str.upper())
        measured_conn = connectivity(measured_rank, sig)

        model_conns = [connectivity(signed_ranking(r["ranked"]), sig)
                       for r in recs]
        cov = float(np.median([len({str(g[0]).upper() for g in r["ranked"]}
                                   & sig_genes) for r in recs]))

        rows.append({
            "drug": name,
            "model_connectivity": float(np.median(model_conns)),
            "measured_connectivity": float(measured_conn),
            "coverage": cov,
            "measured_sig_genes": int(len(sub)),
            "measured_sig_in_signature": int(
                sub["gene"].str.upper().isin(sig_genes).sum()),
        })

    d = pd.DataFrame(rows)
    if d.empty:
        sys.exit("no compound had both a run and enough measured genes")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(args.out, index=False)
    print(f"compounds with both sides: {len(d)}\n")

    for label, sub in (("all compounds", d),
                       (f"coverage >= {args.min_coverage:g}",
                        d[d["coverage"] >= args.min_coverage]),
                       (f"coverage < {args.min_coverage:g}",
                        d[d["coverage"] < args.min_coverage])):
        if len(sub) < 10:
            print(f"{label:<28} only {len(sub)} compounds, skipped")
            continue
        r, p = spearmanr(sub["model_connectivity"], sub["measured_connectivity"])
        agree = float(np.mean(np.sign(sub["model_connectivity"])
                              == np.sign(sub["measured_connectivity"])))
        print(f"{label:<28} n={len(sub):>4}  Spearman {r:+.3f} "
              f"(p={p:.1e})  sign agreement {agree:.2f}")

    print("\nTop 20 by MEASURED connectivity -- what a perfect predictor would "
          "select:")
    top = d.nsmallest(20, "measured_connectivity")
    model_top = set(d.nsmallest(20, "model_connectivity")["drug"])
    hit = len(set(top["drug"]) & model_top)
    print(f"  the model's own top 20 recovers {hit}/20 of them")
    ok = d[d["coverage"] >= args.min_coverage]
    if len(ok) >= 40:
        t2 = set(ok.nsmallest(20, "measured_connectivity")["drug"])
        m2 = set(ok.nsmallest(20, "model_connectivity")["drug"])
        print(f"  restricted to scorable compounds: {len(t2 & m2)}/20")

    print(f"\nhow much of the signature is even measurable per compound: "
          f"median {d['measured_sig_in_signature'].median():.0f} of "
          f"{len(sig_genes)} genes")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
