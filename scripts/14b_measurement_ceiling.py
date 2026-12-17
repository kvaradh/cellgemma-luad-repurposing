#!/usr/bin/env python3
"""How well does the measured catalogue agree with itself? CPU + network.

Every agreement number in `12_compare_methods.py` is meaningless without this
one. A predicted-vs-measured Spearman of 0.35 is a poor result if two L1000
profiles of the *same* compound in the *same* cell line agree at 0.9, and close
to the best achievable if they agree at 0.4. The ceiling is a property of the
assay, not of the model, so it is measured once, from real replicate signatures,
and quoted beside every comparison.

    python scripts/14b_measurement_ceiling.py --meta-dir data/lincs \\
        --library data/library_hub.parquet --max-compounds 400

Two ceilings are reported, because the two comparisons need different ones:

* **profile** -- Spearman between two measured gene rankings of the same
  compound. This bounds the gene-level agreement in comparison 1.
* **score** -- after a disease signature is supplied, Spearman between
  connectivity scores computed from disjoint replicate halves. This bounds the
  compound-ranking agreement. Needs `--signature`; skipped without it.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import _spearman, rank_agreement  # noqa: E402
from cellgemma_screen.l1000 import (  # noqa: E402
    L1000Cache, RemoteLevel5, read_geneinfo, read_siginfo,
)
from cellgemma_screen.scoring import Signature, connectivity  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta-dir", default="data/lincs")
    ap.add_argument("--cell", default="A549")
    ap.add_argument("--library", help="restrict to the screening library")
    ap.add_argument("--signature", help="enables the score-level ceiling")
    ap.add_argument("--k", type=int, default=150)
    ap.add_argument("--min-replicates", type=int, default=2)
    ap.add_argument("--max-compounds", type=int, default=400,
                    help="cap the pull; the estimate is stable well before the "
                         "whole catalogue")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--active-tas", type=float, default=0.2,
                    help="transcriptional activity score above which a "
                         "signature is treated as a real response rather than "
                         "a measurement of nothing happening")
    ap.add_argument("--cache-out", default="data/l1000_replicates")
    ap.add_argument("--out", default="results/measurement_ceiling.json")
    args = ap.parse_args()

    meta = Path(args.meta_dir)
    # Every A549 compound signature, replicates included and no timepoint
    # filter: replicate structure is exactly what the exemplar filter removes.
    sigs = read_siginfo(meta / "siginfo_beta.txt", cell=args.cell,
                        time=None, exemplar_only=False)
    print(f"{len(sigs)} {args.cell} compound signatures in the catalogue")

    if args.library:
        import pandas as pd
        p = Path(args.library)
        lib = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
        want = {n.lower() for n in lib["name"].astype(str)}
        sigs = [s for s in sigs if s.cmap_name.lower() in want]
        print(f"  {len(sigs)} after restricting to the library")

    groups: dict[str, list] = defaultdict(list)
    for s in sigs:
        if s.qc_pass:
            groups[s.cmap_name].append(s)
    groups = {k: v for k, v in groups.items() if len(v) >= args.min_replicates}
    print(f"  {len(groups)} compounds with >= {args.min_replicates} "
          "QC-passing replicates")
    if not groups:
        sys.exit("no replicate groups -- nothing to measure")

    rng = np.random.default_rng(args.seed)
    names = sorted(groups)
    if len(names) > args.max_compounds:
        names = [names[i] for i in
                 sorted(rng.choice(len(names), args.max_compounds, replace=False))]
        print(f"  sampled {len(names)} compounds (seed {args.seed})")

    chosen = [s for n in names for s in groups[n]]
    print(f"\npulling {len(chosen)} replicate signatures ...")
    remote = RemoteLevel5()
    chosen = [s for s in chosen if s.sig_id in remote.sig_index]
    gene_lut = read_geneinfo(meta / "geneinfo_beta.txt")
    genes = [gene_lut.get(r, r) for r in remote.row_ids]
    matrix = remote.read([s.sig_id for s in chosen])
    cache = L1000Cache(matrix, genes, chosen)
    cache.save(args.cache_out)
    print(f"cached -> {args.cache_out}")

    # -- profile-level ceiling ---------------------------------------------
    by_name: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(chosen):
        by_name[s.cmap_name].append(i)

    # Stratification is not a refinement here, it is the difference between a
    # number that means something and one that does not. Most L1000 compound
    # signatures are of a compound that did nothing at that dose, and two
    # measurements of nothing agree only by chance. Pooling those with genuinely
    # active profiles reports the catalogue as noise; dropping them silently
    # would report it as far cleaner than it is. Both are given.
    pairs: list[tuple[float, bool, float]] = []  # rho, matched condition, min TAS
    for name, idxs in by_name.items():
        for a in range(len(idxs)):
            for b in range(a + 1, len(idxs)):
                i, j = idxs[a], idxs[b]
                r = _spearman(cache.matrix[i].astype(np.float32),
                              cache.matrix[j].astype(np.float32))
                if not np.isfinite(r):
                    continue
                si, sj = chosen[i], chosen[j]
                matched = (si.dose == sj.dose and si.time == sj.time)
                tas = float(np.nanmin([si.tas, sj.tas]))
                pairs.append((r, matched, tas))

    rho_all = np.array([p[0] for p in pairs])
    matched_mask = np.array([p[1] for p in pairs])
    tas_min = np.array([p[2] for p in pairs])

    def describe(mask: np.ndarray) -> dict:
        v = rho_all[mask]
        if v.size == 0:
            return {"n_pairs": 0}
        return {
            "n_pairs": int(v.size),
            "median": float(np.median(v)),
            "q25": float(np.percentile(v, 25)),
            "q75": float(np.percentile(v, 75)),
            "frac_above_0.5": float((v > 0.5).mean()),
        }

    active = np.nan_to_num(tas_min, nan=0.0) >= args.active_tas
    result = {
        "cell": args.cell,
        "n_compounds": len(by_name),
        "active_tas_threshold": args.active_tas,
        "profile_spearman": {
            "all_pairs": describe(np.ones_like(matched_mask)),
            "same_dose_and_time": describe(matched_mask),
            "active_only": describe(active),
            "active_and_same_dose_and_time": describe(active & matched_mask),
        },
        "fraction_of_pairs_active": float(active.mean()),
    }

    # -- score-level ceiling -----------------------------------------------
    if args.signature:
        import pandas as pd
        df = pd.read_csv(args.signature)
        sig = Signature.from_lfc(dict(zip(df["gene"], df["lfc"])), k=args.k,
                                 name=Path(args.signature).stem)
        shared = set(cache.genes)
        half_a: dict[str, float] = {}
        half_b: dict[str, float] = {}
        for name, idxs in by_name.items():
            if len(idxs) < 2:
                continue
            mid = len(idxs) // 2
            for half, part in ((half_a, idxs[:mid] or idxs[:1]),
                               (half_b, idxs[mid:])):
                scores = [connectivity(cache.ranking(i, restrict_to=shared), sig)
                          for i in part]
                half[name] = float(np.median(scores))
        agree = rank_agreement(half_a, half_b)
        result.update({
            "signature": sig.name,
            "score_n_compounds": agree.n,
            "score_spearman": agree.spearman,
            "score_kendall": agree.kendall,
        })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print("\n" + json.dumps(result, indent=2))
    print(f"\nwrote {out}")
    print("\nQuote the profile figure beside the gene-level agreement and the "
          "score\nfigure beside the compound-ranking agreement. An agreement "
          "number without\nits ceiling cannot be read as good or bad.")


if __name__ == "__main__":
    main()
