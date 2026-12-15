#!/usr/bin/env python3
"""Build the control-cell file: the `Source:` and `Mean Global prediction:` blocks.

This is the piece that makes the prompts. For each control (vehicle-treated) cell
of the chosen line it emits:

  source_genes       top 1000 expressed genes, rank ordered, highest first
  mean_global_genes  top 1000 of max(0, control_expr + mean_delta_global)

`mean_delta_global` is the dataset-wide average perturbation shift and ships with
the model at decoders/<dataset>/mean_delta_global.json (dataset key "tahoe" for
small-molecule screens). It is NOT something the model supplies at inference --
the prompt has to carry it.

Run on a login node: it needs network and CPU, not a GPU.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def top_genes(expr: np.ndarray, genes: np.ndarray, k: int = 1000) -> list[str]:
    """Top-k by expression, rank ordered, highest first.

    Matches the model card's top_genes: only genes with expression STRICTLY
    above zero are kept, so a sparse cell legitimately yields fewer than k.
    The caller must handle that -- build_prompt requires exactly 1000.

    Ties break on gene name so the output is deterministic across runs;
    otherwise argsort order varies and the cache key silently changes.
    """
    idx = [i for i in range(len(expr)) if float(expr[i]) > 0.0]
    idx.sort(key=lambda i: (-float(expr[i]), str(genes[i])))
    return [str(genes[i]) for i in idx[:k]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell-line", required=True, help="e.g. A549 (from step 00)")
    ap.add_argument("--n-cells", type=int, default=20,
                    help="pool size; 03 takes --n-control-cells from the front")
    ap.add_argument("--mean-delta", required=True,
                    help="path to decoders/tahoe/mean_delta_global.json")
    ap.add_argument("--dataset", default="tahoebio/Tahoe-100M")
    ap.add_argument("--control-label", default="DMSO_TF",
                    help="vehicle-control drug label in the Tahoe metadata")
    ap.add_argument("--out", default="data/control_cells.json")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    from datasets import load_dataset

    mean_delta: dict[str, float] = json.loads(Path(args.mean_delta).read_text())
    print(f"mean_delta_global: {len(mean_delta)} genes")

    print(f"streaming {args.dataset} for {args.control_label} cells in {args.cell_line} ...")
    ds = load_dataset(args.dataset, split="train", streaming=True)

    cells, seen, rejected = [], 0, 0
    for rec in ds:
        seen += 1
        if rec.get("cell_name") != args.cell_line:
            continue
        if args.control_label not in str(rec.get("drug", "")):
            continue

        genes = np.asarray(rec["genes"])
        expr = np.asarray(rec["expressions"], dtype=float)

        delta = np.array([mean_delta.get(str(g), 0.0) for g in genes])
        shifted = np.maximum(0.0, expr + delta)

        source_genes = top_genes(expr, genes)
        mean_global_genes = top_genes(shifted, genes)

        # Reject sparse cells here rather than relaxing the assertion in
        # build_prompt. A cell with fewer than 1000 detected genes carries less
        # information than the rest of the pool, so letting it through would
        # quietly mix two populations; and crashing a four-hour array task on
        # cell 300 of 15,000 is worse than skipping it now.
        if len(source_genes) < 1000 or len(mean_global_genes) < 1000:
            rejected += 1
            continue

        cells.append({
            "cell_id": f"{args.cell_line}_{len(cells):04d}",
            "cell_line": args.cell_line,
            "n_nonzero": int((expr > 0).sum()),
            "source_genes": source_genes,
            "mean_global_genes": mean_global_genes,
        })
        if len(cells) >= args.n_cells:
            break
        if seen % 500_000 == 0:
            print(f"  scanned {seen:,}, kept {len(cells)}, "
                  f"rejected {rejected} as too sparse", flush=True)

    if not cells:
        sys.exit(
            f"No control cells found for {args.cell_line}/{args.control_label}.\n"
            "Check the cell_name and drug labels in the Tahoe metadata -- the "
            "vehicle label in particular varies between releases."
        )

    print(f"rejected {rejected} cells with <1000 non-zero genes")
    if rejected > len(cells):
        print("WARNING: more cells rejected than kept. The pool is dominated by\n"
              "         shallow cells -- check whether this line was sequenced at\n"
              "         lower depth, because the kept cells are then a biased\n"
              "         sample of the deepest ones.")
    assert all(len(c["source_genes"]) == 1000 for c in cells)
    assert all(len(c["mean_global_genes"]) == 1000 for c in cells)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cells, indent=1))
    print(f"wrote {len(cells)} control cells -> {out}")


if __name__ == "__main__":
    main()
