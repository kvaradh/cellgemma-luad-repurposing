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

4. Tahoe ships an `obs_metadata` config (cell_name, drug, gene_count, phase,
   pass_filter, no expression vectors). Pass --obs-metadata to choose the
   cells from it FIRST and then fetch only those: it is a fraction of the
   bandwidth, it gives cell_name directly so no Cellosaurus mapping is needed,
   and it exposes pass_filter and cell-cycle phase, so cells can be chosen on
   quality instead of first-come order. It also fixes the depth bias: rather
   than take the deepest cells, the selection spans the gene_count
   distribution above the 1000-gene floor and balances across phase.

   The join is by ROW INDEX, which is an assumption about the two configs
   being row-aligned. It is checked on every fetched cell, not trusted: if
   cell_name or drug disagrees with the metadata row, the run aborts. Do not
   replace that check with a warning.

Run on a login node: network and CPU, no GPU.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

# Accessions for the lines actually present in Tahoe. NCI-H358 and Calu-1 are
# NOT in the atlas at all (0 cells in 12M scanned), so they are deliberately
# absent here rather than forgotten. NCI-H2030 and NCI-H1792 are easy to swap --
# they were swapped in an earlier copy of this map -- so they are commented.
CELLOSAURUS = {
    "A549": "CVCL_0023",       # KRAS G12S, TP53 WT
    "NCIH2030": "CVCL_1517",   # KRAS G12C homozygous -- the genotype arm's line
    "NCIH1792": "CVCL_1495",   # KRAS G12C, retains a WT allele
    # NCI-H23 is in the atlas with 4,403 usable vehicle cells but its accession
    # is not recorded here because it has not been verified against Tahoe; pass
    # --cell-id, or use --obs-metadata, which keys on cell_name and needs none.
    "NCIH2122": "CVCL_1531",   # G12C, but only 12 usable vehicle cells in 12M
}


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


def select_from_obs(
    rows: "pd.DataFrame", cell_line: str, vehicle: str, n: int,
    min_genes: int = 1000, seed: int = 0,
) -> tuple[list[int], list[str]]:
    """Choose control-cell row indices from obs_metadata.

    Returns (row indices, notes). Three deliberate choices:

    * ``pass_filter`` and ``gene_count >= min_genes`` are hard gates. The
      prompt needs 1000 detected genes, so a cell below that is not a
      borderline case, it is unusable.
    * Within the eligible set the cells are taken ACROSS the gene_count
      distribution, not from its top. Taking the deepest cells is what biases
      baseline states toward high-depth cells -- the limitation this repo
      already has to declare. Spanning the distribution narrows it.
    * The selection is balanced across cell-cycle ``phase``. Phase dominates
      transcriptional variance, so a pool that is accidentally all cycling
      cells makes every prediction a prediction about cycling cells.
    """
    import pandas as pd  # local: this path is optional

    notes: list[str] = []
    need = {"cell_name", "drug", "gene_count", "pass_filter"}
    missing = need - set(rows.columns)
    if missing:
        sys.exit(f"--obs-metadata is missing columns: {sorted(missing)}")

    key = cell_line.replace("-", "").upper()
    sel = rows[rows["cell_name"].astype(str).str.replace("-", "").str.upper() == key]
    if sel.empty:
        sys.exit(f"no rows for {cell_line}; cell_name values look like "
                 f"{rows['cell_name'].dropna().unique()[:5]}")
    # EXACT match, for the same reason as the streaming path.
    sel = sel[sel["drug"].astype(str).str.strip() == vehicle]
    if sel.empty:
        sys.exit(f"no {vehicle!r} rows for {cell_line}")
    total = len(sel)

    failed = int((~sel["pass_filter"].astype(bool)).sum())
    sel = sel[sel["pass_filter"].astype(bool)]
    shallow = int((sel["gene_count"].astype(int) < min_genes).sum())
    sel = sel[sel["gene_count"].astype(int) >= min_genes]
    notes.append(f"{total} vehicle cells: {failed} fail pass_filter, "
                 f"{shallow} under {min_genes} genes, {len(sel)} eligible")
    if sel.empty:
        sys.exit(f"no eligible control cells for {cell_line}")

    if "phase" in sel.columns:
        groups = [g for _, g in sel.groupby(sel["phase"].astype(str))]
        notes.append("phase mix available: " + ", ".join(
            f"{k}={v}" for k, v in
            sel["phase"].astype(str).value_counts().items()))
    else:
        groups = [sel]
        notes.append("no phase column; selection not phase-balanced")

    # Round-robin over phases, each phase contributing cells spread evenly
    # through its own depth distribution.
    spans: list[list[int]] = []
    for g in groups:
        g = g.sort_values("gene_count")
        take = min(len(g), n)
        picks = np.linspace(0, len(g) - 1, num=take).round().astype(int)
        spans.append([int(g.index[i]) for i in dict.fromkeys(picks.tolist())])
    chosen: list[int] = []
    for i in range(max(len(sp) for sp in spans)):
        for sp in spans:
            if i < len(sp) and len(chosen) < n:
                chosen.append(sp[i])
    if len(chosen) < n:
        notes.append(f"only {len(chosen)} eligible cells, wanted {n}")
    depths = rows.loc[chosen, "gene_count"].astype(int)
    notes.append(f"selected depth: min {depths.min():,}, median "
                 f"{int(depths.median()):,}, max {depths.max():,}")
    return sorted(chosen), notes


def pick_field(rec: dict, candidates: list[str], what: str) -> str:
    for c in candidates:
        if c in rec:
            return c
    sys.exit(f"could not find the {what} field. Record keys: {sorted(rec)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell-line", required=True, help="A549, NCIH2030, ...")
    ap.add_argument("--cell-id", help="Cellosaurus ID; inferred for known lines")
    ap.add_argument("--n-cells", type=int, default=20)
    ap.add_argument("--mean-delta", required=True,
                    help="decoders/tahoe/mean_delta_global.json")
    ap.add_argument("--token-map", required=True,
                    help="json mapping gene token ids to HGNC symbols")
    ap.add_argument("--dataset", default="tahoebio/Tahoe-100M")
    ap.add_argument("--vehicle", default="DMSO_TF",
                    help="matched EXACTLY, never as a substring")
    ap.add_argument("--obs-metadata",
                    help="Tahoe obs_metadata table (parquet/csv). Selects the\ncells before fetching any expression, on quality rather than arrival order.")
    ap.add_argument("--seed", type=int, default=0)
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

    wanted: set[int] | None = None
    obs = None
    if args.obs_metadata:
        import pandas as pd
        op = Path(args.obs_metadata)
        obs = (pd.read_parquet(op) if op.suffix == ".parquet" else pd.read_csv(op))
        idx, notes = select_from_obs(obs, args.cell_line, args.vehicle,
                                     args.n_cells, seed=args.seed)
        for n in notes:
            print(f"  obs_metadata: {n}")
        wanted = set(idx)
        print(f"  selected {len(wanted)} cells by row index from obs_metadata; "
              f"last wanted row {max(wanted):,}")

    print(f"streaming {args.dataset} for {args.vehicle} cells in "
          f"{args.cell_line} ({cell_id}) ...")
    ds = load_dataset(args.dataset, split="train", streaming=True)

    cells, seen, rejected, matched = [], 0, 0, 0
    f_cell = f_drug = None
    for row, rec in enumerate(ds):
        if f_cell is None:
            f_cell = pick_field(rec, ["cell_line_id", "cell_id", "cellosaurus_id",
                                      "cell_line", "cell_name"], "cell line")
            f_drug = pick_field(rec, ["drug", "drugname_drugconc", "treatment"], "drug")
            print(f"  schema: cell field {f_cell!r}, drug field {f_drug!r}")

        seen += 1
        if wanted is not None:
            if row not in wanted:
                if row > max(wanted):
                    break
                continue
            # The join to obs_metadata is by row index, which assumes the two
            # configs are row-aligned. Check it on every cell rather than
            # trusting it: a silent misalignment would build the control pool
            # out of the wrong cells, and nothing downstream could tell.
            meta = obs.loc[row]
            got_name = str(meta.get("cell_name", "")).replace("-", "").upper()
            want_name = args.cell_line.replace("-", "").upper()
            if got_name != want_name or str(meta.get("drug", "")).strip() != args.vehicle:
                sys.exit(
                    f"obs_metadata row {row} says cell_name={meta.get('cell_name')!r} "
                    f"drug={meta.get('drug')!r}, but the dataset row says "
                    f"{rec[f_cell]!r} / {rec[f_drug]!r}. The two configs are NOT "
                    f"row-aligned, so the index join is invalid. Re-run without "
                    f"--obs-metadata, or join on a shared id instead.")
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
            "phase": (str(obs.loc[row].get("phase", "")) if obs is not None else ""),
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
