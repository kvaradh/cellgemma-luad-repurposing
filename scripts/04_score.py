#!/usr/bin/env python3
"""Score the cached rankings. CPU only -- no GPU, no LLM, no network.

Reads the JSONL written by 03_run_screen.py and produces a ranked hit table.
Everything here is re-runnable as often as you like against the same cache,
which is why the disease signature does not need to be settled before the
overnight job.

Signature CSV format: gene,lfc  (one row per gene)
Pass --signature once per context. The FIRST one is the target; the rest form
the selectivity panel, and the panel is not optional in an oncology indication:
unfiltered, the top of this list is chemotherapy every time.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import (  # noqa: E402
    Signature, aggregate, connectivity, dose_is_feasible, null_distribution,
    signed_ranking,
)


def load_signature(path: str, k: int) -> Signature:
    df = pd.read_csv(path)
    name = Path(path).stem
    return Signature.from_lfc(dict(zip(df["gene"], df["lfc"])), k=k, name=name)


def load_rankings(run_dir: Path) -> dict[str, list[list[str]]]:
    """drug -> list of ranked gene lists (one per sample per control cell)."""
    out: dict[str, list[list[str]]] = defaultdict(list)
    files = sorted(run_dir.rglob("*.jsonl"))
    if not files:
        sys.exit(f"no cached rankings under {run_dir} -- run 03_run_screen.py first")
    for f in files:
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            # Raw output is ordered by |effect| with the sign as a prefix;
            # connectivity needs a signed ranking. See scoring.signed_ranking.
            ranked = signed_ranking([(g, s) for g, s in rec["ranked"]])
            if ranked:
                out[rec["drug"]["name"]].append(ranked)
    print(f"loaded {len(out)} compounds from {len(files)} files")
    return out


def read_table(path):
    """Read a library table as parquet or csv, by extension."""
    import pandas as pd
    return pd.read_csv(path) if str(path).endswith(".csv") else pd.read_parquet(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--signature", action="append", required=True,
                    help="first = target, rest = selectivity panel")
    ap.add_argument("--library", help="parquet from 02, for tier and control role")
    ap.add_argument("--cmax", help="csv: name,cmax_um -- enables the dose gate")
    ap.add_argument("--concentration", type=float, default=0.5)
    ap.add_argument("--k", type=int, default=150, help="genes per signature half")
    ap.add_argument("--n-perm", type=int, default=200)
    ap.add_argument("--out", default="results/hits.csv")
    args = ap.parse_args()

    sigs = [load_signature(s, args.k) for s in args.signature]
    target = sigs[0]
    print(f"target: {target.name}; panel: {[s.name for s in sigs[1:]] or 'NONE'}")
    if len(sigs) == 1:
        print("WARNING: no selectivity panel. The ranking below will be led by\n"
              "         generic cytotoxics and is not interpretable as repurposing.")

    rankings = load_rankings(Path(args.run_dir))

    rows = []
    for drug, lists in rankings.items():
        per_sample = [connectivity(r, target) for r in lists]
        agg = aggregate(per_sample)

        # Mean connectivity against each panel signature, for selectivity.
        panel = {
            s.name: float(
                sum(connectivity(r, s) for r in lists) / len(lists)
            )
            for s in sigs[1:]
        }
        sel = (
            float(sum(panel.values()) / len(panel)) - agg["median"]
            if panel else float("nan")
        )

        rows.append({
            "drug": drug,
            "connectivity": agg["median"],
            "iqr": agg["iqr"],
            "n_draws": agg["n"],
            "selectivity": sel,
            **{f"panel_{k}": v for k, v in panel.items()},
        })

    df = pd.DataFrame(rows)

    if args.library:
        lib = read_table(args.library)[["name", "tier", "control_role"]]
        df = df.merge(lib, left_on="drug", right_on="name", how="left").drop(columns="name")
        # Empty roles arrive as NaN from csv and as "" from parquet; normalise,
        # otherwise str(NaN) == "nan" and every compound looks like a control.
        df["control_role"] = df["control_role"].fillna("").astype(str).str.strip()
        df.loc[df["control_role"].str.lower() == "nan", "control_role"] = ""

    if args.cmax:
        cm = pd.read_csv(args.cmax).set_index("name")["cmax_um"].to_dict()
        df["dose_feasible"] = [
            dose_is_feasible(args.concentration, cm.get(d)) for d in df["drug"]
        ]
    else:
        df["dose_feasible"] = None
        print("note: no --cmax table, so the dose feasibility gate is inactive")

    # Empirical null from one representative ranking, for an FDR estimate.
    rep = next(iter(rankings.values()))[0]
    null = null_distribution(rep, target, n_perm=args.n_perm)
    df["p_emp"] = [(null <= c).mean() for c in df["connectivity"]]

    sort_key = "selectivity" if len(sigs) > 1 else "connectivity"
    df = df.sort_values(sort_key, ascending=(sort_key == "connectivity"))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"\nwrote {len(df)} scored compounds -> {out}")

    # The controls are the result that matters first.
    ctrl = df[df["control_role"] != ""] if "control_role" in df else df.iloc[:0]
    if len(ctrl):
        print("\n=== positive controls (percentile by "
              f"{sort_key}; low = better) ===")
        ranks = df[sort_key].rank(ascending=(sort_key == "connectivity"))
        for r in ctrl.itertuples():
            pct = 100.0 * ranks[r.Index] / len(df)
            print(f"  {r.drug:<16} {r.control_role:<12} {sort_key}={getattr(r, sort_key):+.3f}"
                  f"  rank={int(ranks[r.Index])}/{len(df)} ({pct:.2f}%)")
        print("\nIf these are not near the top, stop and fix the pipeline before\n"
              "reading anything into the hit list.")
    else:
        print("\nWARNING: no positive controls found. The run cannot be sanity checked.")


if __name__ == "__main__":
    main()
