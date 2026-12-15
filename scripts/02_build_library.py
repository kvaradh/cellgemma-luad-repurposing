#!/usr/bin/env python3
"""Build the compound library from ChEMBL: name, SMILES, phase, tier.

Tiers (plan section 7):
  A  seen during CellGemma fine-tuning (Tahoe / LINCS) -- calibration, not discovery
  B  unseen chemistry -- the actual screen
  C  controls: known LUAD positives, and inert compounds

The A/B split is the whole generalisation claim, so it has to be explicit in the
library rather than reconstructed afterwards.

Run on a login node: needs network, no GPU.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

CHEMBL = "https://www.ebi.ac.uk/chembl/api/data/molecule"
HEADERS = {"User-Agent": "cellgemma-luad-screen/0.1"}

# Genotype-matched positives: the control that cytotoxicity cannot fake.
POSITIVES = {
    "Osimertinib": "EGFR", "Erlotinib": "EGFR", "Gefitinib": "EGFR",
    "Afatinib": "EGFR", "Crizotinib": "ALK", "Alectinib": "ALK",
    "Sotorasib": "KRAS_G12C", "Adagrasib": "KRAS_G12C",
    "Docetaxel": "chemo", "Pemetrexed": "chemo",
}


def fetch_chembl(min_phase: int, limit: int | None) -> list[dict]:
    rows, offset, page = [], 0, 1000
    while True:
        params = {
            "max_phase__gte": min_phase,
            "limit": page,
            "offset": offset,
            "format": "json",
        }
        for attempt in range(3):
            try:
                r = requests.get(CHEMBL, params=params, headers=HEADERS, timeout=60)
                r.raise_for_status()
                data = r.json()
                break
            except Exception as e:
                if attempt == 2:
                    sys.exit(f"ChEMBL request failed: {e}")
                time.sleep(2 ** attempt)

        for m in data.get("molecules", []):
            structs = m.get("molecule_structures") or {}
            smiles = structs.get("canonical_smiles")
            name = m.get("pref_name")
            if not smiles or not name:
                continue
            rows.append({
                "name": name,
                "smiles": smiles,
                "chembl_id": m.get("molecule_chembl_id"),
                "max_phase": m.get("max_phase"),
            })

        offset += page
        print(f"  {len(rows)} compounds ...", flush=True)
        if not data.get("page_meta", {}).get("next"):
            break
        if limit and len(rows) >= limit:
            break
    return rows[:limit] if limit else rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-phase", type=int, default=4,
                    help="4 = approved only; 2 widens toward ~15k")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--seen-compounds", help="newline-separated Tahoe/LINCS drug names")
    ap.add_argument("--out", default="data/library.parquet")
    ap.add_argument("--shuffle-seed", type=int, default=0,
                    help="library order is randomised so that any partial run, "
                         "or any subset of completed shards, is an unbiased "
                         "sample of the library rather than an alphabetical slice")
    args = ap.parse_args()

    print(f"fetching ChEMBL molecules with max_phase >= {args.min_phase} ...")
    df = pd.DataFrame(fetch_chembl(args.min_phase, args.limit))
    df = df.drop_duplicates(subset="smiles").reset_index(drop=True)

    seen: set[str] = set()
    if args.seen_compounds:
        seen = {
            ln.strip().lower()
            for ln in Path(args.seen_compounds).read_text().splitlines()
            if ln.strip()
        }
    else:
        print("WARNING: no --seen-compounds given. Every compound is marked tier B,\n"
              "         which makes the seen/unseen generalisation result meaningless.\n"
              "         Export the Tahoe drug list and rerun before interpreting hits.")

    df["tier"] = ["A" if n.lower() in seen else "B" for n in df["name"]]
    df.loc[df["name"].isin(POSITIVES), "tier"] = "C"
    df["control_role"] = df["name"].map(POSITIVES).fillna("")

    missing = sorted(set(POSITIVES) - set(df["name"]))
    if missing:
        print(f"WARNING: positives absent from the library: {', '.join(missing)}\n"
              "         Without them you cannot calibrate the hit threshold.\n"
              "         Add them by hand with their ChEMBL SMILES.")

    # Shuffle before writing: 03 shards with items[shard::n], so a strided
    # sample is already spread, but a randomised base order makes any prefix
    # unbiased too. Fixed seed keeps it reproducible.
    df = df.sample(frac=1.0, random_state=args.shuffle_seed).reset_index(drop=True)
    df["order"] = range(len(df))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"\nwrote {len(df)} compounds -> {out}")
    print(df["tier"].value_counts().to_string())


if __name__ == "__main__":
    main()
