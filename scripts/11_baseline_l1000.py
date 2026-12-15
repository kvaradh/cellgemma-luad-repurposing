#!/usr/bin/env python3
"""The classical baseline: rank compounds by reversal of MEASURED L1000 profiles.

This is what the field has done since 2006. It uses the same disease signature,
the same connectivity statistic and the same output format as `04_score.py`, so
the two hit lists are directly comparable and any difference between them is
attributable to the source of the expression estimate alone.

    python scripts/11_baseline_l1000.py \
        --l1000 data/l1000_a549 \
        --signature data/signatures/luad_all.csv \
        --signature data/signatures/luad_kras_mut.csv \
        --out results/baseline_l1000.csv

No GPU, no LLM, no network. Reads the cache written by 10_fetch_l1000.py.

A compound with several signatures in the cache (different doses, or replicates
when --all-signatures was used) is summarised by the median, with the spread
kept: that spread is the measurement's own noise and it is the ceiling on how
well anything can agree with it.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.l1000 import L1000Cache  # noqa: E402
from cellgemma_screen.scoring import Signature, aggregate, connectivity  # noqa: E402


def load_signature(path: str, k: int) -> Signature:
    df = pd.read_csv(path)
    return Signature.from_lfc(dict(zip(df["gene"], df["lfc"])), k=k,
                              name=Path(path).stem)


def load_gene_space(path: str | None) -> set[str] | None:
    """Restrict scoring to genes CellGemma can also talk about.

    Without this the baseline is scored on 12,328 genes and the model on ~2,000,
    and the comparison silently becomes a comparison of gene-set sizes. The file
    is one symbol per line; `scripts/12_compare_methods.py --write-gene-space`
    writes it from a CellGemma run.
    """
    if not path:
        return None
    genes = {ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip()}
    print(f"gene space restricted to {len(genes)} symbols from {path}")
    return genes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--l1000", default="data/l1000_a549")
    ap.add_argument("--signature", action="append", required=True,
                    help="first = target, rest = selectivity panel")
    ap.add_argument("--gene-space", help="one HGNC symbol per line; see --write-gene-space")
    ap.add_argument("--k", type=int, default=150)
    ap.add_argument("--min-tas", type=float, default=0.0,
                    help="drop signatures below this transcriptional activity "
                         "score; CMap treats low-TAS profiles as inactive rather "
                         "than as evidence of no effect")
    ap.add_argument("--qc-pass-only", action="store_true", default=True)
    ap.add_argument("--out", default="results/baseline_l1000.csv")
    args = ap.parse_args()

    cache = L1000Cache.load(args.l1000)
    sigs = [load_signature(s, args.k) for s in args.signature]
    target = sigs[0]
    print(f"target: {target.name}; panel: {[s.name for s in sigs[1:]] or 'NONE'}")

    gene_space = load_gene_space(args.gene_space)
    if gene_space is not None:
        shared = gene_space & set(cache.genes)
        print(f"  {len(shared)} of {len(cache.genes)} L1000 genes are in it")
        if len(shared) < 200:
            sys.exit("fewer than 200 shared genes -- the statistic is not usable; "
                     "check that both sides use HGNC symbols")
        gene_space = shared

    # Which rows survive the quality gates.
    keep = [
        i for i, s in enumerate(cache.sigs)
        if (not args.qc_pass_only or s.qc_pass)
        and (np.isnan(s.tas) or s.tas >= args.min_tas)
    ]
    print(f"{len(keep)} of {len(cache.sigs)} signatures pass "
          f"qc_pass={args.qc_pass_only} min_tas={args.min_tas}")

    by_compound: dict[str, list[int]] = defaultdict(list)
    for i in keep:
        by_compound[cache.sigs[i].cmap_name].append(i)

    rows = []
    for n, (name, idxs) in enumerate(sorted(by_compound.items()), 1):
        if n % 1000 == 0:
            print(f"  scored {n}/{len(by_compound)}", flush=True)
        rankings = [cache.ranking(i, restrict_to=gene_space) for i in idxs]
        rankings = [r for r in rankings if r]
        if not rankings:
            continue
        agg = aggregate([connectivity(r, target) for r in rankings])
        panel = {
            s.name: float(np.median([connectivity(r, s) for r in rankings]))
            for s in sigs[1:]
        }
        rows.append({
            "drug": name,
            "connectivity": agg["median"],
            "iqr": agg["iqr"],
            "n_draws": agg["n"],
            "selectivity": (float(np.mean(list(panel.values()))) - agg["median"]
                            if panel else float("nan")),
            "doses": ";".join(sorted({cache.sigs[i].dose for i in idxs})),
            "max_tas": float(np.nanmax([cache.sigs[i].tas for i in idxs])),
            **{f"panel_{k}": v for k, v in panel.items()},
        })

    df = pd.DataFrame(rows)
    sort_key = "selectivity" if len(sigs) > 1 else "connectivity"
    df = df.sort_values(sort_key, ascending=(sort_key == "connectivity"))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"\nwrote {len(df)} measured compounds -> {out}")
    print(f"sorted by {sort_key}; top 10:")
    print(df.head(10)[["drug", "connectivity", "selectivity", "doses"]].to_string(index=False))
    print("\nNOTE: A549 L1000 is almost entirely 10 uM / 24 h. The CellGemma arm "
          "runs at\n0.5 uM because that is a dose Tahoe profiled. The two arms "
          "are therefore\nmatched on cell line and signature but NOT on dose. "
          "Say so wherever these\nnumbers are reported.")


if __name__ == "__main__":
    main()
