#!/usr/bin/env python3
"""Checks for the computed pseudobulk contrast, on data with a known answer.

The important property is not the fold changes -- those are arithmetic -- but
that the output is interchangeable with Tahoe's own table, so a computed
contrast and a found one feed the benchmark identically.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pb = _load("pb", ROOT / "scripts" / "18_pseudobulk_contrast.py")
bench = _load("bench", ROOT / "scripts" / "16_benchmark_tahoe.py")

N_GENES, N_CELLS = 600, 300
SYMBOLS = [f"G{i}" for i in range(N_GENES)]


def _group(rng, lfc: np.ndarray, depth: float = 400.0) -> dict:
    base = np.full(N_GENES, depth)
    mean = base * (2.0 ** lfc)
    mat = rng.poisson(mean, size=(N_CELLS, N_GENES)).astype(np.float32)
    return {"symbols": SYMBOLS, "matrix": mat}


def test_recovers_a_known_fold_change() -> None:
    rng = np.random.default_rng(0)
    truth = np.zeros(N_GENES)
    truth[:50] = 2.0        # strongly up
    truth[50:100] = -2.0    # strongly down
    trt = _group(rng, truth)
    ctl = _group(rng, np.zeros(N_GENES))

    df = pb.contrast(trt, ctl, n_boot=60, seed=1).set_index("gene_name")
    up = df.loc[[f"G{i}" for i in range(50)], "log2FoldChange"].median()
    down = df.loc[[f"G{i}" for i in range(50, 100)], "log2FoldChange"].median()
    flat = df.loc[[f"G{i}" for i in range(200, 400)], "log2FoldChange"].abs().median()
    print(f"  up {up:+.2f} (truth +2.00), down {down:+.2f} (truth -2.00), "
          f"flat |{flat:.2f}|")
    assert up > 1.6 and down < -1.6, (up, down)
    assert flat < 0.25, f"unchanged genes should sit near zero, got {flat}"

    # The bootstrap must separate real effects from noise.
    sig_real = (df.loc[[f"G{i}" for i in range(100)], "padj"] < 0.05).mean()
    sig_flat = (df.loc[[f"G{i}" for i in range(200, 400)], "padj"] < 0.05).mean()
    print(f"  padj<0.05 on moved genes {sig_real:.0%}, on unchanged {sig_flat:.0%}")
    assert sig_real > 0.9 and sig_flat < 0.2, (sig_real, sig_flat)


def test_output_is_interchangeable_with_tahoes_table() -> None:
    """The whole point: 16_benchmark_tahoe.py must accept it unchanged."""
    rng = np.random.default_rng(2)
    truth = np.linspace(2.0, -2.0, N_GENES)
    df = pb.contrast(_group(rng, truth), _group(rng, np.zeros(N_GENES)),
                     n_boot=40, seed=3)
    for col, val in [("plate", "computed"), ("n_cells_trt", N_CELLS),
                     ("n_cells_ctrl", N_CELLS), ("Cell_Name_Vevo", "NCIH2030"),
                     ("drug", "Adagrasib"), ("concentration", 0.5),
                     ("concentration_unit", "uM")]:
        df[col] = val

    meas, ncells, notes = bench.measured_rankings(df, "NCIH2030", 0.5)
    assert "Adagrasib" in meas, meas.keys()
    assert ncells["Adagrasib"] == N_CELLS
    ranking = meas["Adagrasib"]
    # measured_rankings sorts by log2FoldChange descending, so the gene built
    # most-up must come first.
    assert ranking[0] == "G0", ranking[:3]
    assert ranking[-1] == f"G{N_GENES - 1}", ranking[-3:]
    print(f"  benchmark accepted the computed table: {len(ranking)} genes ranked, "
          f"{len(notes)} notes")


def test_thin_input_is_refused_not_reported() -> None:
    rng = np.random.default_rng(4)
    tiny = {"symbols": SYMBOLS[:20], "matrix": rng.poisson(100, (5, 20)).astype("f4")}
    try:
        pb.contrast(tiny, tiny, n_boot=10, seed=0)
    except SystemExit as e:
        assert "refusing" in str(e), e
        print("  too few shared genes is refused, not reported")
    else:
        raise AssertionError("a 20-gene contrast must be refused")


if __name__ == "__main__":
    test_recovers_a_known_fold_change()
    test_output_is_interchangeable_with_tahoes_table()
    test_thin_input_is_refused_not_reported()
    print("\nAll pseudobulk-contrast assertions passed.")
