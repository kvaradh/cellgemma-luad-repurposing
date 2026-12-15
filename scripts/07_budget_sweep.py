#!/usr/bin/env python3
"""Measure the cost of the two budget cuts, from runs you already have.

Compute is 24x short of the original plan, so two levers are on the table:
cap max_new_tokens, and cut draws per compound. Both are defensible in
principle. This turns "is it safe?" into a number, using cached full-length
output -- no extra GPU time.

  TRUNCATION   Re-score each compound keeping only the first N emitted genes.
               CellGemma emits in order of |effect|, and the connectivity
               weights are largest at the ends of the signed ranking and ~0 in
               the middle -- which is exactly where truncation bites. So the
               cost should be small. Measure it, don't assume it.

  REPLICATION  Subsample the available draws to n and ask how many of the
               full-draw top-K survive. For a two-stage screen this is the
               number that matters: a compound that falls out of stage 1 is
               never seen again, so stage-1 RECALL is the quantity to protect,
               not the stability of its scores.

    python scripts/07_budget_sweep.py --run-dir runs/pilot \\
        --signature data/signatures/luad_all.csv
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import Signature, connectivity, signed_ranking  # noqa: E402


def load_raw(run_dir: Path) -> dict[str, list[list[tuple[str, int]]]]:
    out: dict[str, list[list[tuple[str, int]]]] = defaultdict(list)
    files = sorted(run_dir.rglob("*.jsonl"))
    if not files:
        sys.exit(f"no cached runs under {run_dir}")
    for f in files:
        for line in f.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                out[rec["drug"]["name"]].append([(g, s) for g, s in rec["ranked"]])
    return out


def spearman(a: list[float], b: list[float]) -> float:
    ra, rb = pd.Series(a).rank(), pd.Series(b).rank()
    return float(np.corrcoef(ra, rb)[0, 1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--signature", required=True)
    ap.add_argument("--k", type=int, default=150)
    ap.add_argument("--top-k", type=int, default=200, help="stage-1 promotion cut")
    ap.add_argument("--keeps", type=int, nargs="+", default=[250, 500, 1000, 1500])
    ap.add_argument("--draws", type=int, nargs="+", default=[1, 2, 4, 6])
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    df = pd.read_csv(args.signature)
    sig = Signature.from_lfc(dict(zip(df["gene"], df["lfc"])), k=args.k)
    raw = load_raw(Path(args.run_dir))
    print(f"{len(raw)} compounds, "
          f"{min(len(v) for v in raw.values())}-{max(len(v) for v in raw.values())} draws each")

    lengths = [len(r) for v in raw.values() for r in v]
    print(f"emitted genes per generation: median {int(np.median(lengths))}, "
          f"p10 {int(np.percentile(lengths, 10))}, p90 {int(np.percentile(lengths, 90))}\n")

    full = {d: float(np.median([connectivity(signed_ranking(r), sig) for r in v]))
            for d, v in raw.items()}
    names = list(full)
    base = [full[n] for n in names]
    top_full = set(pd.Series(full).nsmallest(min(args.top_k, len(names))).index)

    print("=== TRUNCATION: keep only the first N emitted genes ===")
    print(f"{'N genes':>9} {'spearman vs full':>18} {'top-' + str(args.top_k) + ' recall':>18}")
    for keep in args.keeps:
        tr = {d: float(np.median([connectivity(signed_ranking(r[:keep]), sig) for r in v]))
              for d, v in raw.items()}
        top = set(pd.Series(tr).nsmallest(len(top_full)).index)
        print(f"{keep:>9} {spearman(base, [tr[n] for n in names]):>18.3f} "
              f"{len(top & top_full) / max(len(top_full), 1):>17.1%}")
    print("\n  Rule: adopt the smallest N holding spearman >= 0.95 AND recall >= 0.95.\n"
          "  Never truncate the benchmark arm -- that one is compared against\n"
          "  measured Tahoe expression and must be the full prediction.\n")

    print("=== REPLICATION: subsample draws per compound ===")
    rng = random.Random(args.seed)
    print(f"{'draws':>6} {'spearman vs full':>18} {'top-' + str(args.top_k) + ' recall':>18}")
    for n in args.draws:
        recalls, spears = [], []
        for _ in range(5):
            sub = {d: float(np.median([connectivity(signed_ranking(r), sig)
                                       for r in rng.sample(v, min(n, len(v)))]))
                   for d, v in raw.items()}
            top = set(pd.Series(sub).nsmallest(len(top_full)).index)
            recalls.append(len(top & top_full) / max(len(top_full), 1))
            spears.append(spearman(base, [sub[x] for x in names]))
        print(f"{n:>6} {np.mean(spears):>18.3f} {np.mean(recalls):>17.1%}")
    print("\n  Stage-1 recall is the quantity to protect: a compound dropped here\n"
          "  is never re-examined, so under-sampling costs a missed hit, not a\n"
          "  noisy number. Replication can come from control cells OR samples --\n"
          "  what matters is the total number of independent draws.\n"
          "  Stage 2 re-runs survivors at full replication, where the reported\n"
          "  median and IQR are measured.")


if __name__ == "__main__":
    main()
