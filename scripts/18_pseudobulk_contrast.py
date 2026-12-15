#!/usr/bin/env python3
"""Compute a pseudobulk drug-vs-vehicle contrast from Tahoe's raw cells.

For when a line is in the atlas but not in the precomputed
`pseudobulk_differential_expression` table. Absence from that table is a
contrast nobody ran, not absence of ground truth: NCI-H2030 has 4,497 vehicle
and 1,924 adagrasib cells with >=1,000 detected genes.

Emits **exactly the columns 16_benchmark_tahoe.py consumes**, so a computed
contrast and a found one are interchangeable downstream and no benchmark code
changes.

What this does and does not do, stated plainly because the difference matters:

* It sums counts per group into two pseudobulk profiles, normalises by
  **median of ratios** (DESeq2's size-factor method, not CPM -- see `lfc_of`
  for why that distinction is load-bearing), and reports log2 fold change with
  a per-gene standard error from a bootstrap over CELLS. Bootstrapping over cells is the point -- the noise that matters is
  which cells were captured, and a test over genes would treat 4,497 cells as
  4,497 independent experiments, which is the classic pseudoreplication error
  in single-cell differential expression.
* It is **not DESeq2**. There is no dispersion model and no shrinkage, so the
  log2FoldChange of a low-count gene is noisier than DESeq2 would report. The
  `baseMean >= 10` gate downstream removes most of that, and the comparison it
  feeds is a RANK correlation, which is far less sensitive to the exact
  magnitude than a significance call would be.
* The `padj` it writes is a BH-adjusted **Wald p-value computed from the
  bootstrap standard error**, not a DESeq2 padj. It is written so the schema
  matches; do not quote it as if it were one. (It is deliberately not the
  fraction of resamples crossing zero -- that has a floor of 1/n_boot and
  saturates to 1 for every gene after BH across a transcriptome.)

If the precomputed contrast for a line does exist, prefer it: it was produced by
the same pipeline as every other row, and consistency across the benchmark is
worth more than any refinement here.

    python scripts/18_pseudobulk_contrast.py --cell-line NCIH2030 \\
        --drug Adagrasib --concentration 0.5 --out data/h2030_adagrasib_de.parquet
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MIN_GENES = 1000
HEADERS = {"User-Agent": "cellgemma-luad-screen/0.1"}


def load_token_map(path: Path) -> dict[int, str]:
    import json
    raw = json.loads(path.read_text())
    k, v = next(iter(raw.items()))
    if isinstance(v, (int, float)) or str(v).lstrip("-").isdigit():
        return {int(v): str(k) for k, v in raw.items()}
    return {int(k): str(v) for k, v in raw.items()}


def accumulate(records, tokmap: dict[int, str]) -> tuple[dict[str, np.ndarray], int]:
    """Per-cell count vectors, keyed by gene symbol, as a dict of lists."""
    per_cell: list[dict[str, float]] = []
    for rec in records:
        genes = [tokmap.get(int(g)) for g in rec["genes"]]
        expr = np.asarray(rec["expressions"], dtype=float)
        cell = {g: float(e) for g, e in zip(genes, expr) if g and e > 0}
        if len(cell) >= MIN_GENES:
            per_cell.append(cell)
    if not per_cell:
        return {}, 0
    symbols = sorted({g for c in per_cell for g in c})
    mat = np.zeros((len(per_cell), len(symbols)), dtype=np.float32)
    index = {g: i for i, g in enumerate(symbols)}
    for r, c in enumerate(per_cell):
        for g, e in c.items():
            mat[r, index[g]] = e
    return {"symbols": symbols, "matrix": mat}, len(per_cell)


def contrast(trt: dict, ctl: dict, n_boot: int, seed: int) -> pd.DataFrame:
    """log2 fold change with a bootstrap-over-cells standard error."""
    shared = sorted(set(trt["symbols"]) & set(ctl["symbols"]))
    if len(shared) < 200:
        sys.exit(f"only {len(shared)} shared genes; refusing to report a contrast")
    ti = [trt["symbols"].index(g) for g in shared]
    ci = [ctl["symbols"].index(g) for g in shared]
    T, C = trt["matrix"][:, ti], ctl["matrix"][:, ci]

    def lfc_of(mt: np.ndarray, mc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Median-of-ratios normalisation, not CPM. This matters.

        CPM divides by the total count, so if a drug pushes some genes up and
        others down the library composition shifts and EVERY unchanged gene
        picks up a systematic fold change. With a tight bootstrap SE that reads
        as significant, and a test over a synthetic panel with no real effect
        on 2/3 of its genes called 100% of them significant -- which is how this
        was caught. Median-of-ratios is DESeq2's answer: scale so the MEDIAN
        gene is unchanged, which holds as long as most genes are unchanged.
        """
        t, c = mt.sum(axis=0).astype(float), mc.sum(axis=0).astype(float)
        both = (t > 0) & (c > 0)
        sf = np.median(t[both] / c[both]) if both.sum() >= 50 else (
            t.sum() / max(c.sum(), 1.0))
        if not np.isfinite(sf) or sf <= 0:
            sf = 1.0
        t = t / sf
        return np.log2((t + 1.0) / (c + 1.0)), (t + c) / 2.0

    lfc, base = lfc_of(T, C)

    rng = np.random.default_rng(seed)
    boots = np.empty((n_boot, len(shared)), dtype=np.float32)
    for b in range(n_boot):
        bt = T[rng.integers(0, T.shape[0], T.shape[0])]
        bc = C[rng.integers(0, C.shape[0], C.shape[0])]
        boots[b] = lfc_of(bt, bc)[0]
    se = boots.std(axis=0, ddof=1)

    # A Wald p-value from the bootstrap SE, NOT the fraction of resamples that
    # cross zero. The empirical fraction cannot go below 1/n_boot, so after BH
    # adjustment across thousands of genes the smallest achievable padj is
    # (1/n_boot) * m, which at any affordable n_boot is >= 1 -- every gene comes
    # back padj = 1 and the column is silently useless. Caught by the test: with
    # the empirical p, a fixture with a 4-fold effect on 100 genes reported zero
    # significant genes. The bootstrap's job is the standard error; the tail
    # comes from the normal approximation to it.
    from math import erfc, sqrt
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(se > 0, np.abs(lfc) / se, 0.0)
    pval = np.clip(np.array([erfc(v / sqrt(2.0)) for v in z]), 1e-300, 1.0)
    order = np.argsort(pval)
    padj = np.empty_like(pval)
    m = len(pval)
    padj[order] = np.minimum.accumulate(
        (pval[order] * m / np.arange(1, m + 1))[::-1])[::-1]

    return pd.DataFrame({
        "gene_name": shared, "baseMean": base, "log2FoldChange": lfc,
        "lfcSE": se, "stat": np.divide(lfc, se, out=np.zeros_like(lfc),
                                       where=se > 0),
        "pvalue": pval, "padj": np.clip(padj, 0, 1),
    })


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell-line", required=True)
    ap.add_argument("--cell-id", help="Cellosaurus ID; inferred for known lines")
    ap.add_argument("--drug", required=True)
    ap.add_argument("--vehicle", default="DMSO_TF", help="matched EXACTLY")
    ap.add_argument("--concentration", type=float, default=0.5)
    ap.add_argument("--token-map", required=True)
    ap.add_argument("--dataset", default="tahoebio/Tahoe-100M")
    ap.add_argument("--max-cells", type=int, default=3000,
                    help="per group; the bootstrap, not the mean, needs the cells")
    ap.add_argument("--n-boot", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from importlib import import_module
    cell_mod = import_module("01_build_control_cells")
    cell_id = a.cell_id or cell_mod.CELLOSAURUS.get(
        a.cell_line.upper().replace("-", ""))
    if not cell_id:
        sys.exit(f"no Cellosaurus ID known for {a.cell_line}; pass --cell-id")

    from datasets import load_dataset
    tokmap = load_token_map(Path(a.token_map))
    ds = load_dataset(a.dataset, split="train", streaming=True)

    trt_recs, ctl_recs, scanned = [], [], 0
    f_cell = f_drug = f_conc = None
    for rec in ds:
        if f_cell is None:
            f_cell = cell_mod.pick_field(
                rec, ["cell_line_id", "cell_id", "cellosaurus_id"], "cell line")
            f_drug = cell_mod.pick_field(rec, ["drug", "treatment"], "drug")
            f_conc = next((c for c in ("concentration", "dose", "conc")
                           if c in rec), None)
        scanned += 1
        if str(rec[f_cell]) != cell_id:
            continue
        label = str(rec[f_drug]).strip()
        if label == a.vehicle and len(ctl_recs) < a.max_cells:
            ctl_recs.append(rec)
        elif label == a.drug.strip() and len(trt_recs) < a.max_cells:
            if f_conc and not np.isclose(float(rec[f_conc]), a.concentration):
                continue
            trt_recs.append(rec)
        if len(trt_recs) >= a.max_cells and len(ctl_recs) >= a.max_cells:
            break
        if scanned % 1_000_000 == 0:
            print(f"  scanned {scanned:,}: {len(trt_recs)} treated, "
                  f"{len(ctl_recs)} control", flush=True)

    trt, n_t = accumulate(trt_recs, tokmap)
    ctl, n_c = accumulate(ctl_recs, tokmap)
    print(f"\n{a.cell_line} ({cell_id}): {n_t} {a.drug} cells vs {n_c} "
          f"{a.vehicle} cells, each with >={MIN_GENES} genes")
    if min(n_t, n_c) < 50:
        sys.exit(f"refusing to report a contrast from {n_t}/{n_c} cells")

    df = contrast(trt, ctl, a.n_boot, a.seed)
    df["plate"] = "computed"
    df["n_cells_trt"] = n_t
    df["n_cells_ctrl"] = n_c
    df["Cell_ID_Cellosaur"] = cell_id
    df["Cell_Name_Vevo"] = a.cell_line
    df["drug"] = a.drug
    df["concentration"] = a.concentration
    df["concentration_unit"] = "uM"

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    (df.to_parquet(out, index=False) if out.suffix == ".parquet"
     else df.to_csv(out, index=False))
    sig = int((df["padj"] < 0.05).sum())
    print(f"{len(df):,} genes, {sig:,} with padj < 0.05 -> {out}")
    print("NOTE: this padj is a BH-adjusted Wald p-value from a bootstrap SE, "
          "NOT a DESeq2 padj.\n      Quote the rank correlation it feeds, not "
          "this number.")


if __name__ == "__main__":
    main()
