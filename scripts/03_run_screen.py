#!/usr/bin/env python3
"""Run the CellGemma screen over a compound library. GPU, checkpointed, shardable.

This is the only step that needs a GPU. Everything downstream (scoring,
selectivity, the feasibility gate) reads the cached rankings this writes, which
is why the disease signature has to be right before you queue it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cellgemma_screen.inference import (  # noqa: E402
    MODEL_ID, check_shard_config, env_shard, load_model, run_compound, shard,
)
from cellgemma_screen.prompts import (  # noqa: E402
    SmallMolecule, require_verified_preamble,
)


def git_rev() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True
        ).strip()
    except Exception:
        return "unknown"


def read_table(path):
    """Read a library table as parquet or csv, by extension."""
    import pandas as pd
    return pd.read_csv(path) if str(path).endswith(".csv") else pd.read_parquet(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", required=True, help="parquet: name, smiles[, tier]")
    ap.add_argument("--control-cells", required=True, help="json from 01_build_signature")
    ap.add_argument("--signature", help="recorded in metadata only; scoring is step 04")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-control-cells", type=int, default=10)
    ap.add_argument("--n-samples", type=int, default=3)
    ap.add_argument("--concentration", type=float, default=0.5,
                    choices=[0.05, 0.5, 5.0],
                    help="Tahoe doses only; other values are off-distribution")
    ap.add_argument("--unit", default="uM")
    ap.add_argument("--batch-size", type=int, default=16,
                    help="16 leaves ~17GB spare on a 44GB card. 32 OOMs: peak "
                         "memory is set by the LONGEST sequence in a batch and "
                         "~49%% of generations exceed 2,000 genes.")
    ap.add_argument("--n-shards", type=int,
                    help="pin the shard count instead of taking it from "
                         "SLURM_ARRAY_TASK_COUNT")
    ap.add_argument("--max-new-tokens", type=int, default=8192,
                    help="generation is sequence-bound, so this is the main "
                         "speed lever. Validate any cap with "
                         "scripts/07_truncation_sweep.py before using it, and "
                         "never cap the benchmark arm.")
    ap.add_argument("--limit", type=int, help="calibration runs only")
    ap.add_argument("--only", help="file of compound names, one per line: run "
                                   "just these (genotype arm, stage-2 re-runs)")
    ap.add_argument("--revision", help="pin the model revision")
    args = ap.parse_args()

    import pandas as pd

    lib = read_table(args.library)
    drugs = [
        SmallMolecule(r.name_, r.smiles, args.concentration, args.unit)
        for r in lib.rename(columns={"name": "name_"}).itertuples()
    ]
    if args.only:
        wanted = {ln.strip().lower() for ln in Path(args.only).read_text().splitlines()
                  if ln.strip()}
        drugs = [d for d in drugs if d.name.lower() in wanted]
        missing = wanted - {d.name.lower() for d in drugs}
        if missing:
            print(f"WARNING: {len(missing)} requested compounds are not in the "
                  f"library: {sorted(missing)[:8]}")
        if not drugs:
            sys.exit("--only matched no compounds in the library")

    if args.limit:
        drugs = drugs[: args.limit]
    else:
        require_verified_preamble()

    cells = json.loads(Path(args.control_cells).read_text())[: args.n_control_cells]
    if not cells:
        sys.exit("no control cells -- run 01_build_signature.py first")

    task_id, n_tasks = env_shard()
    if args.n_shards:
        n_tasks = args.n_shards
    check_shard_config(Path(args.out), n_tasks)
    mine = shard(drugs, task_id, n_tasks)

    out_dir = Path(args.out) / f"shard_{task_id:03d}"
    out_dir.mkdir(parents=True, exist_ok=True)

    done = len(list(out_dir.glob("*.jsonl")))
    print(
        f"shard {task_id + 1}/{n_tasks}: {len(mine)} compounds "
        f"({done} already cached), {len(cells)} cells x {args.n_samples} samples",
        flush=True,
    )

    tok, model = load_model(MODEL_ID, args.revision)

    meta = {
        "model": MODEL_ID,
        "revision": args.revision or "default",
        "git": git_rev(),
        "concentration": f"{args.concentration} {args.unit}",
        "n_samples": args.n_samples,
        "signature": args.signature,
    }

    for i, drug in enumerate(mine, 1):
        run_compound(
            tok, model, drug, cells, args.n_samples, out_dir,
            batch_size=args.batch_size, run_meta=meta,
            max_new_tokens=args.max_new_tokens,
        )
        if i % 25 == 0:
            print(f"  {i}/{len(mine)} compounds", flush=True)

    print(f"shard {task_id} complete -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
