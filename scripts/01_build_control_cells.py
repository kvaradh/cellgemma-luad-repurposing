#!/usr/bin/env python3
"""Build the control-cell file: the `Source:` and `Mean Global prediction:` blocks.

For each vehicle-treated cell of the chosen line this emits:

  source_genes       top 1000 expressed genes, rank ordered, highest first
  mean_global_genes  top 1000 of max(0, control_expr + mean_delta_global)

`mean_delta_global` is the dataset-wide average perturbation shift and ships
with the model at decoders/<dataset>/mean_delta_global.json (key "tahoe").
It is NOT supplied by the model at inference -- the prompt must carry it.

Three things about Tahoe's schema that are easy to get wrong, and silent when
you do:

1. The cell line is a **Cellosaurus ID**, not a name. A549 is CVCL_0023.
2. Gene lists are **integer token IDs**, not symbols. They must be mapped
   before the mean-shift lookup and before they reach the prompt, or every
   lookup returns zero and `Mean Global prediction:` becomes a byte-identical
   copy of `Source:`. There is an assertion below for exactly that.
3. The vehicle label must be matched **exactly**. Tahoe's drug list contains
   "Trametinib (DMSO_TF solvate)", so a substring test for DMSO_TF pulls
   MEK-inhibited cells into the control pool and nothing complains.

Run on a login node: network and CPU, no GPU.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

CELLOSAURUS = {"A549": "CVCL_0023", "NCIH2122": "CVCL_1531", "NCIH358": "CVCL_1559"}


def top_genes(expr: np.ndarray, symbols: list[str], k: int = 1000) -> list[str]:
    """Top-k by expression, rank ordered, highest first.

    Matches the model card's top_genes: only genes with expression STRICTLY
    above zero are kept, so a sparse cell legitimately yields fewer than k.
    Ties break on symbol so the output is deterministic across runs.
    """
    idx = [i for i in range(len(expr)) if float(expr[i]) > 0.0]
    idx.sort(key=lambda i: (-float(expr[i]), symbols[i]))
    return [symbols[i] for i in idx[:k]]


def load_token_map(path: Path) -> dict[int, str]:
    """token id -> HGNC symbol. Accepts {"id": "SYM"} or {"SYM": id}."""
    raw = json.loads(path.read_text())
    items = list(raw.items())
    if not items:
        sys.exit(f"{path} is empty")
    k, v = items[0]
    if isinstance(v, (int, float)) or str(v).lstrip("-").isdigit():
        return {int(v): str(k) for k, v in raw.items()}        # symbol -> id
    return {int(k): str(v) for k, v in raw.items()}            # id -> symbol


def pick_field(rec: dict, candidates: list[str], what: str) -> str:
    for c in candidates:
        if c in rec:
            return c
    sys.exit(f"could not find the {what} field. Record keys: {sorted(rec)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell-line", required=True, help="A549, NCIH2122, ...")
    ap.add_argument("--cell-id", help="Cellosaurus ID; inferred for known lines")
    ap.add_argument("--n-cells", type=int, default=20)
    ap.add_argument("--mean-delta", required=True,
                    help="decoders/tahoe/mean_delta_global.json")
    ap.add_argument("--token-map", required=True,
                    help="json mapping gene token ids to HGNC symbols")
    ap.add_argument("--dataset", default="tahoebio/Tahoe-100M")
    ap.add_argument("--vehicle", default="DMSO_TF",
                    help="matched EXACTLY, never as a substring")
    ap.add_argument("--out")
    args = ap.parse_args()

    cell_id = args.cell_id or CELLOSAURUS.get(args.cell_line.upper().replace("-", ""))
    if not cell_id:
        sys.exit(f"no Cellosaurus ID known for {args.cell_line}; pass --cell-id")
    out_path = Path(args.out or f"data/control_cells_{args.cell_line}.json")

    from datasets import load_dataset

    tokmap = load_token_map(Path(args.token_map))
    mean_delta: dict[str, float] = json.loads(Path(args.mean_delta).read_text())
    print(f"token map: {len(tokmap):,} genes | mean_delta_global: {len(mean_delta):,} genes")
    if not set(mean_delta) & set(tokmap.values()):
        sys.exit("mean_delta_global and the token map share no gene symbols -- "
                 "one of them is in the wrong key space")

    print(f"streaming {args.dataset} for {args.vehicle} cells in "
          f"{args.cell_line} ({cell_id}) ...")
    ds = load_dataset(args.dataset, split="train", streaming=True)

    cells, seen, rejected, matched = [], 0, 0, 0
    f_cell = f_drug = None
    for rec in ds:
        if f_cell is None:
            f_cell = pick_field(rec, ["cell_line_id", "cell_id", "cellosaurus_id",
                                      "cell_line", "cell_name"], "cell line")
            f_drug = pick_field(rec, ["drug", "drugname_drugconc", "treatment"], "drug")
            print(f"  schema: cell field {f_cell!r}, drug field {f_drug!r}")

        seen += 1
        if str(rec[f_cell]) != cell_id:
            continue
        # EXACT match. A substring test for DMSO_TF also matches
        # "Trametinib (DMSO_TF solvate)" and silently puts MEK-inhibited cells
        # into the control pool.
        if str(rec[f_drug]).strip() != args.vehicle:
            continue
        matched += 1

        symbols = [tokmap.get(int(g), f"__UNK_{g}") for g in rec["genes"]]
        expr = np.asarray(rec["expressions"], dtype=float)
        delta = np.array([mean_delta.get(s, 0.0) for s in symbols])
        shifted = np.maximum(0.0, expr + delta)

        source_genes = top_genes(expr, symbols)
        mean_global_genes = top_genes(shifted, symbols)

        if len(source_genes) < 1000 or len(mean_global_genes) < 1000:
            rejected += 1
            continue

        cells.append({
            "cell_id": f"{args.cell_line}_{len(cells):04d}",
            "cell_line": args.cell_line,
            "cellosaurus_id": cell_id,
            "n_nonzero": int((expr > 0).sum()),
            "source_genes": source_genes,
            "mean_global_genes": mean_global_genes,
        })
        if len(cells) >= args.n_cells:
            break
        if seen % 500_000 == 0:
            print(f"  scanned {seen:,}, matched {matched}, kept {len(cells)}, "
                  f"rejected {rejected}", flush=True)

    if not cells:
        sys.exit(f"No control cells for {cell_id} / {args.vehicle!r} "
                 f"(scanned {seen:,}, matched {matched}).")

    # If the two blocks are identical the mean-shift lookup silently returned
    # zero for every gene, which is what happens when gene IDs were not mapped
    # to symbols. The run would complete and the predictions would be wrong.
    identical = sum(1 for c in cells if c["source_genes"] == c["mean_global_genes"])
    if identical:
        sys.exit(f"{identical}/{len(cells)} cells have Source identical to Mean "
                 f"Global prediction. The mean-shift lookup is returning zero -- "
                 f"check that --token-map and --mean-delta use the same symbols.")

    unk = sum(1 for c in cells for g in c["source_genes"] if g.startswith("__UNK_"))
    if unk:
        print(f"WARNING: {unk} unmapped gene tokens leaked into prompts")

    frac = len(cells) / max(matched, 1)
    print(f"\nmatched {matched} vehicle cells, kept {len(cells)}, "
          f"rejected {rejected} with <1000 detected genes ({frac:.0%} kept)")
    if frac < 0.5:
        print("  LIMITATION, state it in the writeup: the exactly-1000-gene prompt\n"
              "  requirement means the control cells are the deepest-sequenced\n"
              "  fraction of the pool, not a random sample of it. Baseline states\n"
              "  are therefore biased toward high-depth cells.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(cells, indent=1))
    print(f"wrote {len(cells)} control cells -> {out_path}")


if __name__ == "__main__":
    main()
