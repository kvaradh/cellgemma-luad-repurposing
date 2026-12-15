#!/usr/bin/env python3
"""Benchmark CellGemma against Tahoe's OWN pseudobulk differential expression.

This is the cleanest comparator available: same cell line, same concentration,
same atlas, DESeq2 run by Tahoe. No L1000 bridge, no cross-platform gene
mapping, and it covers 0.5 uM, which is what the screen runs at.

Two things about it decide how the result must be read.

**It can only ever measure seen chemistry.** The benchmark library is built
from Tahoe's own SMILES, and Tahoe-100M is in CellGemma's fine-tuning mix. So
every compound with a row in this table is a compound the model may have been
trained on. That makes this a CEILING -- how well the model reproduces data it
has seen -- and not a generalisation number. The generalisation claim has to
come from compounds absent from Tahoe, which by construction have no row here;
that is what the L1000 arm is for. Both are needed and they answer different
questions. See the README.

**The null is not zero.** Every drug that does anything in A549 moves the same
stress and proliferation programmes, so a prediction correlates with a measured
profile partly by moving the generic response. The number that means something
is the MATCHED agreement minus the distribution of MISMATCHED agreement --
each compound's prediction scored against other compounds' measured DE. That
null is computed here and reported beside every headline figure. A matched
Spearman of 0.25 against a mismatched median of 0.24 is not a result.

Network is not used. Fetch the table where huggingface.co is reachable:

    from datasets import load_dataset
    ds = load_dataset("tahoebio/Tahoe-100M", "pseudobulk_differential_expression",
                      split="train")
    ds.to_parquet("data/tahoe_de.parquet")

then

    python scripts/16_benchmark_tahoe.py --run-dir runs/benchmark \\
        --de-table data/tahoe_de.parquet --cell-line A549 \\
        --concentration 0.5 --out results/benchmark_tahoe.csv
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
from cellgemma_screen.compare import profile_agreement  # noqa: E402
from cellgemma_screen.scoring import signed_ranking  # noqa: E402

# A contrast resting on a handful of cells is noise, however good its padj.
MIN_CELLS = 50
# DESeq2 reports every gene; the ones with almost no counts behind them carry
# an uninformative log2FoldChange. Drop them before ranking, not after.
MIN_BASE_MEAN = 10.0


def load_predictions(run_dir: Path) -> dict[str, list[list[str]]]:
    """Per compound, one signed ranking per draw (most-up to most-down)."""
    out: dict[str, list[list[str]]] = defaultdict(list)
    files = sorted(run_dir.rglob("*.jsonl"))
    if not files:
        sys.exit(f"no cached predictions under {run_dir}")
    for f in files:
        for line in f.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                out[rec["drug"]["name"]].append(
                    signed_ranking([(g, s) for g, s in rec["ranked"]])
                )
    return dict(out)


def consensus(draws: list[list[str]], min_frac: float = 0.5) -> list[str]:
    """Rank-aggregate the draws into one ranking.

    Generation is stochastic, so the draws do not emit the same gene set. A
    gene is kept only if it appears in at least ``min_frac`` of the draws --
    otherwise a gene named once, at an extreme position, outranks a gene named
    every time in the middle. Kept genes are ordered by mean rank, each draw's
    ranks normalised to [0, 1] so draws of different length weigh equally.
    """
    pos: dict[str, list[float]] = defaultdict(list)
    for d in draws:
        n = len(d)
        if n < 2:
            continue
        for i, g in enumerate(d):
            pos[g].append(i / (n - 1))
    need = max(1, int(round(min_frac * len(draws))))
    kept = {g: float(np.mean(v)) for g, v in pos.items() if len(v) >= need}
    return sorted(kept, key=lambda g: kept[g])


def measured_rankings(
    de: pd.DataFrame, cell_line: str, conc: float
) -> tuple[dict[str, list[str]], dict[str, int], list[str]]:
    """Measured signed ranking per drug, plus the cell count behind each."""
    notes: list[str] = []
    cols = {"gene_name", "log2FoldChange", "baseMean", "drug", "concentration",
            "n_cells_trt", "n_cells_ctrl"}
    missing = cols - set(de.columns)
    if missing:
        sys.exit(f"--de-table is missing columns: {sorted(missing)}")

    name_col = next((c for c in ("Cell_Name_Vevo", "Cell_ID_DepMap",
                                 "Cell_ID_Cellosaur") if c in de.columns), None)
    if name_col is None:
        sys.exit("--de-table has no cell-line column")
    key = cell_line.replace("-", "").upper()
    sel = de[de[name_col].astype(str).str.replace("-", "").str.upper() == key]
    if sel.empty:
        sys.exit(f"no rows for {cell_line} in {name_col}; "
                 f"values look like {de[name_col].dropna().unique()[:5]}")

    sel = sel[np.isclose(sel["concentration"].astype(float), conc)]
    if sel.empty:
        sys.exit(f"no rows for {cell_line} at {conc}")

    out: dict[str, list[str]] = {}
    ncells: dict[str, int] = {}
    skipped = 0
    for drug, g in sel.groupby("drug"):
        t, c = int(g["n_cells_trt"].max()), int(g["n_cells_ctrl"].max())
        if min(t, c) < MIN_CELLS:
            skipped += 1
            continue
        g = g[g["baseMean"].astype(float) >= MIN_BASE_MEAN]
        g = g.dropna(subset=["log2FoldChange"])
        if len(g) < 200:
            skipped += 1
            continue
        g = g.sort_values("log2FoldChange", ascending=False)
        out[str(drug)] = g["gene_name"].astype(str).tolist()
        ncells[str(drug)] = t
    if skipped:
        notes.append(f"{skipped} contrast(s) skipped: under {MIN_CELLS} cells on a "
                     f"side, or under 200 genes above baseMean {MIN_BASE_MEAN:g}")
    return out, ncells, notes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--de-table", required=True,
                    help="Tahoe pseudobulk_differential_expression, parquet or csv")
    ap.add_argument("--cell-line", default="A549")
    ap.add_argument("--concentration", type=float, default=0.5)
    ap.add_argument("--null-draws", type=int, default=20,
                    help="mismatched pairings per compound for the null")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/benchmark_tahoe.csv")
    args = ap.parse_args()

    path = Path(args.de_table)
    de = (pd.read_parquet(path) if path.suffix == ".parquet"
          else pd.read_csv(path))
    meas, ncells, notes = measured_rankings(de, args.cell_line, args.concentration)
    pred = load_predictions(Path(args.run_dir))

    shared = sorted(set(pred) & set(meas))
    if not shared:
        sys.exit(f"no compound names in common.\n  predicted: "
                 f"{sorted(pred)[:5]}\n  measured: {sorted(meas)[:5]}\n"
                 "Names must match the Tahoe 'drug' column exactly; the "
                 "benchmark library is built from Tahoe so they should.")

    rng = random.Random(args.seed)
    rows = []
    for c in shared:
        cons = consensus(pred[c])
        matched = profile_agreement(cons, meas[c])
        others = [o for o in shared if o != c]
        null = [profile_agreement(cons, meas[o])
                for o in rng.sample(others, min(args.null_draws, len(others)))]
        null = [x for x in null if np.isfinite(x)]
        rows.append({
            "compound": c,
            "n_draws": len(pred[c]),
            "n_genes_consensus": len(cons),
            "n_genes_measured": len(meas[c]),
            "n_cells_treated": ncells[c],
            "spearman_matched": matched,
            "spearman_null_median": float(np.median(null)) if null else float("nan"),
            "delta": (matched - float(np.median(null))) if null else float("nan"),
        })

    df = pd.DataFrame(rows).sort_values("delta", ascending=False)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)

    d = df["delta"].dropna()
    m = df["spearman_matched"].dropna()
    n = df["spearman_null_median"].dropna()
    print(f"\n{args.cell_line} at {args.concentration} uM, {len(df)} compounds "
          f"with both a prediction and a measured contrast")
    for note in notes:
        print(f"  note: {note}")
    print(f"  matched Spearman     median {m.median():+.3f}  "
          f"IQR {m.quantile(.25):+.3f}..{m.quantile(.75):+.3f}")
    print(f"  mismatched (null)    median {n.median():+.3f}")
    print(f"  delta (the result)   median {d.median():+.3f}  "
          f"positive for {int((d > 0).sum())}/{len(d)} compounds")
    print(f"\n  The null is what a prediction scores against the WRONG drug's\n"
          f"  measured profile. Read delta, not matched: a high matched value\n"
          f"  with a high null means the model reproduced the generic A549\n"
          f"  stress response, which is true of every drug and predicts nothing.")
    print(f"\n  Every compound here is in Tahoe, so this is a ceiling on SEEN\n"
          f"  chemistry, not a generalisation result. {out} written.")


if __name__ == "__main__":
    main()
