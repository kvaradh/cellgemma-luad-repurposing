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

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import (  # noqa: E402
    MIN_SIGNATURE_OVERLAP,
    Signature,
    aggregate,
    connectivity,
    dose_is_feasible,
    null_distribution,
    signature_overlap,
    signed_ranking,
)
from cellgemma_screen.selection import drug_key  # noqa: E402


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
            "n_scored": agg["n"],
            "n_draws": agg["n_draws"],
            "scorable": agg["scorable"],
            "median_overlap": int(np.median([
                signature_overlap(r, target) for r in rankings[drug]])),
            "selectivity": sel,
            **{f"panel_{k}": v for k, v in panel.items()},
        })

    df = pd.DataFrame(rows)

    if args.library:
        lib = read_table(args.library)
        need = ["name", "tier", "control_role"]
        missing = [c for c in need if c not in lib.columns]
        if missing:
            # A raw pandas KeyError here reads as a bug in the scorer when it is
            # actually the wrong library file -- 02_build_library.py writes these
            # columns, a bare name/moa/target table does not.
            sys.exit(
                f"--library {args.library} is missing {missing}.\n"
                f"It has: {list(lib.columns)}\n"
                "Pass the table 02_build_library.py writes, which carries the "
                "evidence tier and the control role, not a plain annotation table."
            )
        lib = lib[need]
        # Joined on drug_key, not on the raw name. The screen writes
        # PEMIGATINIB and the library writes abacavir, so a raw merge matches
        # NOTHING -- and the only symptom is "no positive controls found",
        # which on a shuffled prefix of the library reads like a property of
        # the data rather than a broken join. The sanity check does not fail,
        # it silently goes missing, which is worse.
        df["_k"] = [drug_key(d) for d in df["drug"]]
        lib = lib.assign(_k=[drug_key(n) for n in lib["name"]])
        df = (df.merge(lib.drop(columns="name"), on="_k", how="left")
                .drop(columns="_k"))
        # Empty roles arrive as NaN from csv and as "" from parquet; normalise,
        # otherwise str(NaN) == "nan" and every compound looks like a control.
        df["control_role"] = df["control_role"].fillna("").astype(str).str.strip()
        df.loc[df["control_role"].str.lower() == "nan", "control_role"] = ""

    if args.cmax:
        _cm = pd.read_csv(args.cmax)
        # Case-insensitive on purpose: the Cmax table is hand-kept and the
        # screen writes names in its own case. A silent miss here is invisible
        # -- an unknown Cmax returns None, so a wholly failed join looks like
        # "no clinical data for anything" rather than like a bug.
        cm = {drug_key(n): v for n, v in zip(_cm["name"], _cm["cmax_um"])}
        df["dose_feasible"] = [
            dose_is_feasible(args.concentration, cm.get(drug_key(d)))
            for d in df["drug"]
        ]
    else:
        df["dose_feasible"] = None
        print("note: no --cmax table, so the dose feasibility gate is inactive")

    # Compounds the model said too little about to score are REMOVED from the
    # ranking rather than left in it. A connectivity score built from a handful
    # of overlapping genes is not a weak measurement, it is not a measurement,
    # and leaving it in puts an unmeasured compound in a ranked position --
    # mid-table if it scored 0.0, or at the very top if it got a big number off
    # three genes. Both happened before this gate existed.
    unscorable = df[~df["scorable"].astype(bool)]
    n_screened_total = len(df)
    if len(unscorable):
        frac = len(unscorable) / len(df)
        print(f"\nEXCLUDED {len(unscorable)}/{len(df)} compounds ({frac:.0%}) as "
              f"unscorable: fewer than {MIN_SIGNATURE_OVERLAP} signature genes "
              f"named in at least half their draws.")
        print("  Output length varies ~tenfold between compounds, so this is a "
              "property of the compound, not of the signature.")
        worst = unscorable.nsmallest(min(5, len(unscorable)), "median_overlap")
        for r in worst.itertuples():
            print(f"    {r.drug:<22} median overlap {r.median_overlap}")
        df = df[df["scorable"].astype(bool)].copy()
    # Carry the pre-exclusion count forward on EVERY row, excluded any or not.
    # The unscorable compounds are dropped above, so every downstream reader
    # sees only the survivors with no way to know how many there were -- and
    # the candidate table's funnel then reported "418 screened -> 418 scorable
    # (0 move too few signature genes to rank)" for a run that had excluded 582
    # of 1,000. That exclusion is one of this project's findings, not a detail,
    # and erasing it makes the shortlist look like a selection from everything
    # screened. Written unconditionally so that an absent column means "an old
    # table" and never "nothing was excluded", and as a column rather than a
    # flag because a flag at the call site can be forgotten while a column
    # travels with the file.
    df["n_screened_total"] = n_screened_total
    if df.empty:
        sys.exit("no scorable compounds; nothing to rank")

    # Empirical null from one representative ranking, for an FDR estimate.
    rep = next(iter(rankings.values()))[0]
    null = null_distribution(rep, target, n_perm=args.n_perm)
    df["p_emp"] = [(null <= c).mean() for c in df["connectivity"]]

    sort_key = "selectivity" if len(sigs) > 1 else "connectivity"
    # Say how much of the sort key actually exists. Measured 16 Dec on a
    # 369-compound prefix: 325 of 369 had NaN selectivity, so the table was
    # ordered by a column missing for 88% of its rows and nothing said so.
    #
    # The cause is an inconsistency between the two arms, not a threshold. The
    # target arm summarises its draws with aggregate(), which DROPS non-finite
    # draws; the panel arm takes a raw mean over draws, which PROPAGATES one.
    # connectivity() returns NaN below MIN_SIGNATURE_OVERLAP, so a single thin
    # draw against any single panel signature is enough -- with 30 draws and 5
    # panel signatures that is 150 chances per compound to lose the number.
    # Deliberately NOT changed here: making the panel arm drop non-finite draws
    # would reorder every hits table this project has produced, and the
    # candidate selection does not read this column (see 22_select_candidates).
    n_missing = int(df[sort_key].isna().sum())
    if n_missing:
        print(f"\nWARNING: {n_missing} of {len(df)} compounds have no "
              f"{sort_key}, and {sort_key} is the sort key for this table.\n"
              f"         The ordering below covers {len(df) - n_missing} "
              f"compounds; the rest are present but unplaced.\n"
              f"         Compounds WITH a value are not a random subset -- "
              f"they are the ones whose\n"
              f"         predictions name enough signature genes in every "
              f"draw, which is the\n"
              f"         response-magnitude confound this project measures "
              f"elsewhere. Do not read\n"
              f"         a statistic over them as a property of the screen.")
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
        unscorable = []
        for r in ctrl.itertuples():
            rk, val = ranks[r.Index], getattr(r, sort_key)
            # A control can reach the scored table with no score at all: the
            # panel spread is NaN when a compound has no panel draws, and
            # int(NaN) raises. Report it and keep going -- a crash here kills
            # the freeze at step 1 of 6, and the remaining controls are exactly
            # the information needed to tell one bad compound from a bad run.
            # The note below already says an unscorable control is a pipeline
            # fault, so this is that fault being named rather than thrown.
            if pd.isna(rk) or pd.isna(val):
                print(f"  {r.drug:<16} {r.control_role:<12} {sort_key}=NaN"
                      f"  NOT SCORED -- pipeline fault, not a biological result")
                unscorable.append(f"{r.drug} ({r.control_role})")
                continue
            pct = 100.0 * rk / len(df)
            print(f"  {r.drug:<16} {r.control_role:<12} {sort_key}={val:+.3f}"
                  f"  rank={int(rk)}/{len(df)} ({pct:.2f}%)")
        if unscorable:
            print(f"\n  {len(unscorable)} of {len(ctrl)} controls could not be "
                  f"scored on {sort_key}: {', '.join(unscorable)}.\n"
                  f"  This is the failure the note below describes. A control "
                  f"with no {sort_key} has no panel draws behind it; check that "
                  f"the selectivity panel ran for these compounds before reading "
                  f"the rest of this table.")
        print("\nDO NOT read 'near the top' as the pass condition. A549 is EGFR\n"
              "wild-type and KRAS G12S, so erlotinib and adagrasib have no target\n"
              "in it and bortezomib is pan-cytotoxic -- the selectivity panel\n"
              "exists to push exactly those down. Mid-pack is the CORRECT result\n"
              "for this cell line. What would be wrong is a genotype-matched\n"
              "control scoring near zero, or a control that cannot be scored at\n"
              "all, which is a pipeline fault rather than a biological one.")
    else:
        print("\nWARNING: no positive controls found, so THE RUN WAS NOT SANITY\n"
              "CHECKED. This is not a result about the compounds. Either\n"
              "--library was not passed, or it carries no control_role column,\n"
              "or its names do not match the screen's. Names are joined through\n"
              "selection.drug_key, so a total miss means different compounds,\n"
              "not the same ones differently cased.")


if __name__ == "__main__":
    main()
