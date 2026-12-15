#!/usr/bin/env python3
"""Checks for the Tahoe pseudobulk benchmark, on data whose answer is known.

The point of the matched-minus-null design is that it survives a shared
background response. So the fixture builds exactly that trap: every compound
moves the same 200 "stress" genes the same way, and only the remaining genes
carry compound-specific signal. A metric that reads `matched` alone looks
great on all four compounds; only `delta` separates them.
"""
from __future__ import annotations

import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cellgemma_screen.compare import profile_agreement  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
_mod = __import__("importlib").import_module("importlib.util")
spec = _mod.spec_from_file_location("bench", ROOT / "scripts" / "16_benchmark_tahoe.py")
bench = _mod.module_from_spec(spec)
spec.loader.exec_module(bench)

N_STRESS, N_SPECIFIC = 200, 400
STRESS = [f"STRESS{i}" for i in range(N_STRESS)]
SPECIFIC = [f"GENE{i}" for i in range(N_SPECIFIC)]
ALL = STRESS + SPECIFIC


def test_consensus_drops_one_off_genes() -> None:
    draws = [["A", "B", "C", "D"], ["A", "B", "C", "D"], ["A", "B", "ONCE", "C", "D"]]
    cons = bench.consensus(draws, min_frac=0.5)
    assert "ONCE" not in cons, "a gene named in 1 of 3 draws must not survive"
    assert cons[0] == "A" and cons[-1] == "D", f"order not preserved: {cons}"
    print("  consensus: one-off genes dropped, order preserved")


def test_consensus_is_length_invariant() -> None:
    """A short draw and a long draw must weigh equally, not by position index."""
    long_draw = ["A"] + [f"F{i}" for i in range(100)] + ["Z"]
    short_draw = ["A", "Z"]
    cons = bench.consensus([long_draw, short_draw, long_draw, short_draw],
                           min_frac=0.5)
    assert cons[0] == "A" and cons[-1] == "Z", cons
    print("  consensus: normalised ranks, so draw length does not dominate")


def _de_rows(drug: str, lfc: dict[str, float], n_trt: int = 1000) -> list[dict]:
    return [{"gene_name": g, "log2FoldChange": v, "baseMean": 500.0,
             "lfcSE": 0.1, "stat": 1.0, "pvalue": 0.001, "padj": 0.01,
             "drug": drug, "concentration": 0.5, "concentration_unit": "uM",
             "n_cells_trt": n_trt, "n_cells_ctrl": 4000,
             "Cell_Name_Vevo": "A549"} for g, v in lfc.items()]


def test_matched_beats_null_despite_shared_background() -> None:
    rng = random.Random(7)
    shared_bg = {g: 3.0 - 6.0 * (i / N_STRESS) for i, g in enumerate(STRESS)}

    truth, rows = {}, []
    for d in ["alpha", "beta", "gamma", "delta"]:
        own = SPECIFIC[:]
        rng.shuffle(own)
        lfc = dict(shared_bg)
        for i, g in enumerate(own):
            lfc[g] = 1.0 - 2.0 * (i / N_SPECIFIC)
        truth[d] = lfc
        rows += _de_rows(d, lfc)
    de = pd.DataFrame(rows)

    # "Predictions": the true ranking, with noise, emitted over several draws.
    with tempfile.TemporaryDirectory() as td:
        run = Path(td) / "runs"
        run.mkdir()
        import json
        for d, lfc in truth.items():
            order = sorted(lfc, key=lambda g: -lfc[g])
            lines = []
            for s in range(6):
                jittered = sorted(order, key=lambda g: order.index(g)
                                  + rng.gauss(0, 12))
                ranked = [[g, 1 if lfc[g] > 0 else -1] for g in jittered]
                # Emission order is by |effect|, so hand it over unsigned-sorted
                # the way the model really emits it.
                ranked.sort(key=lambda p: -abs(lfc[p[0]]))
                lines.append(json.dumps({"drug": {"name": d}, "ranked": ranked}))
            (run / f"{d}.jsonl").write_text("\n".join(lines) + "\n")

        meas, ncells, notes = bench.measured_rankings(de, "A549", 0.5)
        assert set(meas) == set(truth), meas.keys()
        assert not notes, notes

        pred = bench.load_predictions(run)
        assert set(pred) == set(truth)

        deltas, matched_vals, nulls = [], [], []
        for c in truth:
            cons = bench.consensus(pred[c])
            m = profile_agreement(cons, meas[c])
            n = [profile_agreement(cons, meas[o]) for o in truth if o != c]
            matched_vals.append(m)
            nulls.append(float(np.median(n)))
            deltas.append(m - float(np.median(n)))

        print(f"  matched   median {np.median(matched_vals):+.3f}")
        print(f"  null      median {np.median(nulls):+.3f}")
        print(f"  delta     median {np.median(deltas):+.3f}")
        assert np.median(nulls) > 0.2, (
            "fixture is wrong: the shared background should make the NULL "
            f"high, got {np.median(nulls):+.3f}")
        assert all(d > 0.15 for d in deltas), f"matched did not beat null: {deltas}"
        print("  matched beats a high null, which is the whole point")


def test_thin_contrasts_are_skipped_not_silently_used() -> None:
    rows = _de_rows("thin", {g: 1.0 for g in ALL}, n_trt=3)
    rows += _de_rows("solid", {g: 1.0 for g in ALL}, n_trt=900)
    meas, _, notes = bench.measured_rankings(pd.DataFrame(rows), "A549", 0.5)
    assert "thin" not in meas and "solid" in meas, meas.keys()
    assert notes and "skipped" in notes[0], notes
    print(f"  thin contrast skipped and reported: {notes[0]}")


def test_cell_line_match_ignores_punctuation() -> None:
    rows = _de_rows("x", {g: 1.0 for g in ALL})
    for r in rows:
        r["Cell_Name_Vevo"] = "NCI-H358"
    meas, _, _ = bench.measured_rankings(pd.DataFrame(rows), "NCIH358", 0.5)
    assert meas, "NCIH358 should match NCI-H358"
    print("  cell-line match tolerates the hyphen")


if __name__ == "__main__":
    test_consensus_drops_one_off_genes()
    test_consensus_is_length_invariant()
    test_matched_beats_null_despite_shared_background()
    test_thin_contrasts_are_skipped_not_silently_used()
    test_cell_line_match_ignores_punctuation()
    print("\nAll Tahoe-benchmark assertions passed.")
