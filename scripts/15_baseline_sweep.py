#!/usr/bin/env python3
"""Choose the baseline's configuration honestly. CPU only, no GPU, no network.

The classical arm has knobs: how many genes make the signature, which quality
gates the measured profiles must pass, and how a compound's several profiles are
consolidated. Picking them by looking at where the known lung-cancer drugs land
would be fitting to the test — the comparison's own outcome measure — and would
quietly guarantee whichever conclusion was wanted.

So two selection criteria are fixed in advance here, and **neither can be gamed
by the known drugs climbing**:

* **Stability.** Agreement between the hit lists produced from the paired and
  the unpaired TCGA signature. A configuration whose top compounds change when
  58 patients are swapped for a larger unmatched cohort is not measuring the
  disease, it is measuring the cohort.
* **Mechanism coherence.** Whether the top of the list contains compounds that
  share a curated mechanism more often than a random draw of the same size
  would, scored as a z against a permutation null. This asks whether the
  readout carries pharmacology at all, without asking about *which*
  pharmacology, so it cannot reward a lung-specific result.

The configuration is chosen on those. The known-drug ranks are then reported at
that setting, untouched, whatever they say.

    python scripts/15_baseline_sweep.py \\
        --l1000 data/l1000_a549 \\
        --signature data/signatures/luad_all_paired.csv \\
        --signature-alt data/signatures/luad_all.csv \\
        --library data/library_hub_all.parquet
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import rank_agreement, topk_overlap  # noqa: E402
from cellgemma_screen.l1000 import L1000Cache  # noqa: E402
from cellgemma_screen.scoring import Signature, connectivity  # noqa: E402

# Drugs used in lung adenocarcinoma, for REPORTING only. This list is never
# read while a configuration is being chosen. It is defined here, far from the
# selection code, so that it stays that way.
KNOWN_LUAD = [
    "erlotinib", "gefitinib", "afatinib", "osimertinib", "crizotinib",
    "docetaxel", "pemetrexed", "paclitaxel", "gemcitabine", "vinorelbine",
    "carboplatin", "cisplatin", "etoposide", "topotecan", "bevacizumab",
]


def enrichment_idx(order: np.ndarray, member: np.ndarray, weights: np.ndarray) -> float:
    """Weighted-KS running sum, on index arrays rather than gene names.

    Identical statistic to ``scoring._enrichment``; the loop over ``g in
    gene_set`` is what made the plain version too slow to sweep. Equivalence is
    asserted against the original in ``check_equivalence`` before any sweep
    runs, so this cannot silently drift into a different measure.
    """
    hits = member[order]
    n = hits.size
    n_hit = int(hits.sum())
    if n_hit == 0 or n_hit == n:
        return 0.0
    hit_w = weights * hits
    running = np.cumsum(hit_w / hit_w.sum() - (~hits) / (n - n_hit))
    return float(running[np.argmax(np.abs(running))])


def connectivity_idx(order, up_member, down_member, weights) -> float:
    return (enrichment_idx(order, up_member, weights)
            - enrichment_idx(order, down_member, weights))


def members(sig: Signature, genes: list[str]) -> tuple[np.ndarray, np.ndarray]:
    up = np.fromiter((g in sig.up for g in genes), dtype=bool, count=len(genes))
    dn = np.fromiter((g in sig.down for g in genes), dtype=bool, count=len(genes))
    return up, dn


def check_equivalence(cache: L1000Cache, sig: Signature, weights) -> None:
    """The fast path must compute exactly what the repo's scorer computes."""
    up, dn = members(sig, cache.genes)
    for i in (0, 1, 2):
        slow = connectivity(cache.ranking(i), sig)
        order = np.argsort(-cache.matrix[i].astype(np.float32), kind="stable")
        fast = connectivity_idx(order, up, dn, weights)
        if abs(slow - fast) > 1e-6:
            sys.exit(f"fast scorer disagrees with scoring.connectivity: "
                     f"{slow} vs {fast} on signature {i}")
    print("fast scorer matches scoring.connectivity")


def load_sig(path: str, k: int) -> Signature:
    df = pd.read_csv(path)
    return Signature.from_lfc(dict(zip(df["gene"], df["lfc"])), k=k,
                              name=Path(path).stem)


def moa_coherence(top: list[str], moa: dict[str, str], rng, n_perm: int = 200,
                  pool: list[str] | None = None) -> float:
    """z-score for how often the top list shares mechanisms with itself."""
    def score(names: list[str]) -> float:
        classes: dict[str, int] = defaultdict(int)
        n = 0
        for x in names:
            m = moa.get(x.lower(), "")
            if not m:
                continue
            n += 1
            for t in m.split("|"):
                t = t.strip().lower()
                if t:
                    classes[t] += 1
        if n == 0:
            return 0.0
        return sum(c for c in classes.values() if c > 1) / n

    obs = score(top)
    if pool is None or len(pool) <= len(top):
        return float("nan")
    null = np.array([score(list(rng.choice(pool, len(top), replace=False)))
                     for _ in range(n_perm)])
    sd = null.std()
    return float((obs - null.mean()) / sd) if sd > 1e-9 else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--l1000", default="data/l1000_a549")
    ap.add_argument("--signature", required=True, help="primary (paired)")
    ap.add_argument("--signature-alt", required=True, help="sensitivity (unpaired)")
    ap.add_argument("--panel", action="append", default=[],
                    help="off-target signature for the selectivity filter; "
                         "repeat per cohort. With a panel the ranking key is "
                         "selectivity, as it is in 04_score.py, so the "
                         "configuration is chosen for the pipeline that is "
                         "actually reported rather than an unfiltered one.")
    ap.add_argument("--library", required=True, help="needs a moa column")
    ap.add_argument("--topk", type=int, default=100)
    ap.add_argument("--out", default="results/baseline_sweep.csv")
    ap.add_argument("--best-out", default="results/baseline_best_config.json")
    args = ap.parse_args()

    cache = L1000Cache.load(args.l1000)
    genes = cache.genes
    weights = np.abs(np.linspace(1.0, -1.0, len(genes)))
    check_equivalence(cache, load_sig(args.signature, 150), weights)

    lib = (pd.read_parquet(args.library) if args.library.endswith(".parquet")
           else pd.read_csv(args.library))
    moa = dict(zip(lib["name"].astype(str).str.lower(), lib["moa"].astype(str)))

    mat = cache.matrix.astype(np.float32)
    print("pre-sorting every signature once ...", flush=True)
    orders = np.argsort(-mat, axis=1, kind="stable").astype(np.int32)

    by_compound: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(cache.sigs):
        by_compound[s.cmap_name].append(i)
    tas = np.array([s.tas for s in cache.sigs], dtype=np.float32)
    qc = np.array([s.qc_pass for s in cache.sigs], dtype=bool)

    grid = list(itertools.product(
        [50, 100, 150, 300, 500],        # signature genes per half
        [True, False],                   # require qc_pass
        [0.0, 0.2],                      # minimum TAS
        ["median", "consensus"],         # how several profiles are consolidated
    ))
    print(f"{len(grid)} configurations\n")

    rng = np.random.default_rng(0)
    rows = []
    sig_cache: dict[tuple[str, int], Signature] = {}

    for n, (k, need_qc, min_tas, consol) in enumerate(grid, 1):
        keep = np.ones(len(cache.sigs), dtype=bool)
        if need_qc:
            keep &= qc
        if min_tas > 0:
            keep &= np.nan_to_num(tas, nan=-1.0) >= min_tas

        scored: dict[str, dict[str, float]] = {}
        for which, path in (("primary", args.signature), ("alt", args.signature_alt)):
            key = (path, k)
            if key not in sig_cache:
                sig_cache[key] = load_sig(path, k)
            # The target signature and every panel member are scored with the
            # same statistic on the same consolidated profiles. Selectivity is
            # then panel mean minus target, exactly as scoring.selectivity
            # defines it, and it becomes the ranking key when a panel exists.
            sig_paths = [path] + args.panel
            per_sig: list[dict[str, float]] = []
            for sp in sig_paths:
                kk = (sp, k)
                if kk not in sig_cache:
                    sig_cache[kk] = load_sig(sp, k)
                up, dn = members(sig_cache[kk], genes)
                out: dict[str, float] = {}
                for name, idxs in by_compound.items():
                    sel = [i for i in idxs if keep[i]]
                    if not sel:
                        continue
                    if consol == "median":
                        out[name] = float(np.median(
                            [connectivity_idx(orders[i], up, dn, weights)
                             for i in sel]))
                    else:
                        # One consensus profile per compound, weighted by how
                        # much each measurement moved the transcriptome, then
                        # ranked once. Closer to how CMap consolidates.
                        w = np.nan_to_num(tas[sel], nan=0.0) + 1e-3
                        prof = np.average(mat[sel], axis=0, weights=w)
                        out[name] = connectivity_idx(
                            np.argsort(-prof, kind="stable"), up, dn, weights)
                per_sig.append(out)
            target_scores = per_sig[0]
            if len(per_sig) > 1:
                # A hit is SELECTIVE: negative against the target and not
                # against everything else. Lower is better, so that the sort
                # direction is the same as for raw connectivity.
                scored[which] = {
                    c: target_scores[c] - float(np.mean(
                        [p[c] for p in per_sig[1:] if c in p]))
                    for c in target_scores
                    if all(c in p for p in per_sig[1:])
                }
            else:
                scored[which] = target_scores

        a, b = scored["primary"], scored["alt"]
        ag = rank_agreement(a, b)
        ov = topk_overlap(a, b, k=args.topk)
        pool = [c for c in a if c.lower() in moa]
        top = sorted(a, key=a.get)[:args.topk]
        z = moa_coherence(top, moa, rng, pool=pool)

        rows.append({
            "k": k, "qc_pass_only": need_qc, "min_tas": min_tas,
            "consolidation": consol, "n_compounds": len(a),
            "stability_spearman": ag.spearman,
            "stability_top_jaccard": ov.jaccard,
            "moa_coherence_z": z,
        })
        print(f"  [{n}/{len(grid)}] k={k} qc={int(need_qc)} tas={min_tas} "
              f"{consol:<9} n={len(a):<5} rho={ag.spearman:+.3f} "
              f"J={ov.jaccard:.2f} moa_z={z:+.2f}", flush=True)

    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)

    # Rank on both criteria and take the best average rank. Neither criterion
    # has seen a lung-cancer drug.
    df["r_stab"] = df["stability_top_jaccard"].rank(ascending=False)
    df["r_moa"] = df["moa_coherence_z"].rank(ascending=False)
    df["combined"] = (df["r_stab"] + df["r_moa"]) / 2
    best = df.sort_values("combined").iloc[0]
    print("\nchosen configuration (on stability + mechanism coherence only):")
    print(best[["k", "qc_pass_only", "min_tas", "consolidation",
                "stability_top_jaccard", "moa_coherence_z"]].to_string())

    Path(args.best_out).write_text(json.dumps(
        {kk: (bool(best[kk]) if kk == "qc_pass_only" else
              (float(best[kk]) if kk in ("min_tas", "stability_top_jaccard",
                                         "moa_coherence_z",
                                         "stability_spearman") else
               (int(best[kk]) if kk == "k" else str(best[kk]))))
         for kk in ("k", "qc_pass_only", "min_tas", "consolidation",
                    "stability_spearman", "stability_top_jaccard",
                    "moa_coherence_z")}, indent=2))
    print(f"\nwrote {args.out} and {args.best_out}")
    print("\nNow run 11_baseline_l1000.py at that configuration and report the "
          "known-drug\nranks it gives, whatever they are. Do not come back and "
          "change the grid.")


if __name__ == "__main__":
    main()
