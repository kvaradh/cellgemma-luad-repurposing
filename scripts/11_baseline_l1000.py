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


def self_test_signature(cache: L1000Cache, compound: str) -> Signature:
    """A disease signature built by inverting one compound's measured profile.

    This is the positive control the baseline needs on *real* data. A synthetic
    test proves the arithmetic; it cannot prove that the pulled matrix is
    oriented correctly, that the gene symbols line up, or that the cache was
    assembled in the order its index claims. Invert a real measured profile and
    the compound that best reverses the result must be the compound itself. If
    it is not near the top, something between the GCTX and the score is wrong,
    and no hit list from this cache should be believed.
    """
    idxs = cache.indices_for(compound)
    if not idxs:
        raise SystemExit(f"{compound!r} has no measured profile in the cache")
    best = max(idxs, key=lambda i: (cache.sigs[i].tas
                                    if not np.isnan(cache.sigs[i].tas) else -1))
    s = cache.sigs[best]
    print(f"self-test: inverting {compound} ({s.sig_id}, {s.dose}, TAS={s.tas:.2f})")
    row = cache.matrix[best].astype(np.float32)
    return Signature.from_lfc({g: -float(v) for g, v in zip(cache.genes, row)},
                              k=150, name=f"inverted_{compound}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--l1000", default="data/l1000_a549")
    ap.add_argument("--signature", action="append", default=[],
                    help="first = target, rest = selectivity panel")
    ap.add_argument("--self-test", metavar="COMPOUND",
                    help="ignore --signature and use the inverted measured "
                         "profile of this compound as the target, as an "
                         "end-to-end check on real data")
    ap.add_argument("--library", help="library table with a moa column; with "
                                      "--self-test, checks mechanism recovery")
    ap.add_argument("--gene-space", help="one HGNC symbol per line; see --write-gene-space")
    ap.add_argument("--k", type=int, default=150)
    ap.add_argument("--min-tas", type=float, default=0.0,
                    help="drop signatures below this transcriptional activity "
                         "score; CMap treats low-TAS profiles as inactive rather "
                         "than as evidence of no effect")
    ap.add_argument("--qc-pass-only", action="store_true", default=True)
    ap.add_argument("--no-qc", dest="qc_pass_only", action="store_false",
                    help="keep signatures CMap's own QC rejects. Costs "
                         "precision per profile and buys coverage; "
                         "15_baseline_sweep.py measures which wins")
    ap.add_argument("--consolidation", choices=["median", "consensus"],
                    default="median",
                    help="median: score each of a compound's profiles and take "
                         "the median. consensus: average the profiles weighted "
                         "by transcriptional activity, then score once, which "
                         "is closer to how CMap itself consolidates")
    ap.add_argument("--out", default="results/baseline_l1000.csv")
    args = ap.parse_args()

    cache = L1000Cache.load(args.l1000)
    if args.self_test:
        sigs = [self_test_signature(cache, args.self_test)]
    elif args.signature:
        sigs = [load_signature(s, args.k) for s in args.signature]
    else:
        sys.exit("give --signature at least once, or --self-test COMPOUND")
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
        if args.consolidation == "consensus":
            w = np.nan_to_num([cache.sigs[i].tas for i in idxs], nan=0.0) + 1e-3
            prof = np.average(cache.matrix[idxs].astype(np.float32), axis=0,
                              weights=w)
            order = np.argsort(-prof, kind="stable")
            keep_set = (None if gene_space is None else gene_space)
            ranked = [cache.genes[j] for j in order
                      if keep_set is None or cache.genes[j] in keep_set]
            rankings = [ranked] if ranked else []
        else:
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
    if args.self_test:
        order = df.sort_values("connectivity")["drug"].tolist()
        try:
            rank = order.index(args.self_test) + 1
        except ValueError:
            sys.exit(f"{args.self_test} vanished from the scored table")
        pct = 100.0 * rank / len(order)
        print(f"\nSELF-TEST: {args.self_test} ranks {rank}/{len(order)} "
              f"({pct:.2f}%) against its own inverted profile")
        print("  nearest neighbours in the hit list: "
              + ", ".join(order[:8]))
        if pct > 1.0:
            sys.exit("SELF-TEST FAILED: a compound must reverse its own inverted "
                     "profile and land in the top 1%. Something between the "
                     "GCTX and the score is wrong -- do not use this cache.")
        if args.library:
            # Self-recovery alone only proves the cache is wired up. Recovering
            # the seed's *mechanism class* from independent molecules shows the
            # measured profiles carry real pharmacology, which is what the
            # baseline is being trusted for.
            lp = Path(args.library)
            lib = (pd.read_parquet(lp) if lp.suffix == ".parquet"
                   else pd.read_csv(lp))
            moa = dict(zip(lib["name"].astype(str).str.lower(),
                           lib["moa"].astype(str)))
            seed_moa = moa.get(args.self_test.lower(), "")
            if seed_moa:
                top = [d for d in order[1:21] if d.lower() in moa]
                # The Hub pipe-separates multiple mechanisms for one
                # compound, so exact string equality would miss a genuine
                # class match. Share any one mechanism and it counts, for the
                # hits and for the base rate alike.
                seed_set = {t.strip().lower() for t in seed_moa.split("|") if t.strip()}

                def shares(m: str) -> bool:
                    return bool(seed_set & {t.strip().lower()
                                            for t in m.split("|") if t.strip()})

                hits = [d for d in top if shares(moa[d.lower()])]
                base = sum(1 for m in moa.values() if shares(m)) / len(moa)
                print(f"  seed mechanism: {seed_moa}")
                print(f"  of the next 20 hits, {len(top)} are annotated and "
                      f"{len(hits)} share that mechanism "
                      f"(library base rate {base:.1%}): "
                      + ", ".join(hits[:8]))
            else:
                print(f"  {args.self_test} has no curated mechanism in "
                      f"{args.library}; mechanism recovery not checked")
        print("  self-test passed.")
    print(f"sorted by {sort_key}; top 10:")
    print(df.head(10)[["drug", "connectivity", "selectivity", "doses"]].to_string(index=False))
    print("\nNOTE: A549 L1000 is almost entirely 10 uM / 24 h. The CellGemma arm "
          "runs at\n0.5 uM because that is a dose Tahoe profiled. The two arms "
          "are therefore\nmatched on cell line and signature but NOT on dose. "
          "Say so wherever these\nnumbers are reported.")


if __name__ == "__main__":
    main()
