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
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.chem import canonical_record, classify, reconcile  # noqa: E402
from cellgemma_screen.selection import drug_key  # noqa: E402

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
    ap.add_argument("--training-smiles", action="append", default=[],
                    help="csv (name,smiles) of compounds in CellGemma's "
                         "fine-tuning sets. Repeat per source: Tahoe, LINCS, "
                         "SciPlex, EmeraldBay. Compounds are matched on "
                         "InChIKey, never on name.")
    ap.add_argument("--extra-library", action="append", default=[],
                    help="csv (name,smiles) merged in, e.g. Tahoe's own SMILES "
                         "when ChEMBL is unavailable")
    ap.add_argument("--out", default="data/library.parquet")
    ap.add_argument("--shuffle-seed", type=int, default=0,
                    help="library order is randomised so that any partial run, "
                         "or any subset of completed shards, is an unbiased "
                         "sample of the library rather than an alphabetical slice")
    args = ap.parse_args()

    print(f"fetching ChEMBL molecules with max_phase >= {args.min_phase} ...")
    df = pd.DataFrame(fetch_chembl(args.min_phase, args.limit))
    df = df.drop_duplicates(subset="smiles").reset_index(drop=True)

    # --- canonicalise every source through one path -------------------------
    groups = {"chembl": [c for c in (canonical_record(r.name, r.smiles, "chembl")
                                     for r in df.itertuples()) if c]}
    for extra in args.extra_library:
        e = pd.read_csv(extra)
        tag = Path(extra).stem
        groups[tag] = [c for c in (canonical_record(r.name, r.smiles, tag)
                                   for r in e.itertuples()) if c]

    rep = reconcile(groups)
    print(f"\ncanonicalised: {rep['n_unique']} unique compounds from "
          f"{rep['per_source']}")
    print(f"  in more than one source : {rep['n_shared']}")
    print(f"  raw SMILES disagreed    : {rep['raw_smiles_differed']} "
          f"(collapsed by InChIKey)")
    if rep["name_conflicts"]:
        print(f"  WARNING: {len(rep['name_conflicts'])} names map to more than one "
              f"structure -- one source may be wrong:")
        for n, keys in list(rep["name_conflicts"].items())[:5]:
            print(f"    {n}: {keys}")

    # --- seen / near_seen / unseen against the fine-tuning sets --------------
    seen_keys: set[str] = set()
    seen_skel: set[str] = set()
    for src in args.training_smiles:
        t = pd.read_csv(src)
        for r in t.itertuples():
            c = canonical_record(r.name, r.smiles, "train")
            if c:
                seen_keys.add(c.inchikey)
                seen_skel.add(c.skeleton)
    if not seen_keys:
        print("\nWARNING: no --training-smiles given. Every compound will be marked\n"
              "         'unseen', which makes the generalisation result meaningless.\n"
              "         CellGemma was fine-tuned on Tahoe, LINCS L1000, SciPlex and\n"
              "         EmeraldBay -- all four are needed for an honest split.")

    rows = []
    for c in rep["merged"].values():
        cls = classify(c, seen_keys, seen_skel)
        rows.append({
            "name": c.name, "smiles": c.source_smiles,
            "canonical_smiles": c.canonical_smiles, "inchikey": c.inchikey,
            "skeleton": c.skeleton, "source": c.source, "match_class": cls,
            "tier": {"seen": "A", "near_seen": "A*", "unseen": "B"}[cls],
        })
    df = pd.DataFrame(rows)
    # Matched on drug_key, not on the raw name. ChEMBL's pref_name is
    # UPPERCASE ("OSIMERTINIB") and POSITIVES is written in title case, so a
    # raw isin()/map() matched NOTHING: the tier override never fired and
    # control_role was empty for every compound in the library. The only
    # symptom is 04_score.py reporting "no positive controls found", three
    # scripts downstream, which reads as a property of the data. This is the
    # upstream half of that bug -- fixing the join in 04_score.py is necessary
    # and not sufficient if the library came from here.
    _pos = {drug_key(k): v for k, v in POSITIVES.items()}
    _key = df["name"].map(drug_key)
    df.loc[_key.isin(_pos), "tier"] = "C"
    df["control_role"] = _key.map(_pos).fillna("")
    n_ctrl = int((df["control_role"] != "").sum())
    if n_ctrl != len(POSITIVES):
        print(f"\nnote: {n_ctrl} of {len(POSITIVES)} positive controls are in "
              f"the library; the absent ones are named in the warning below. "
              f"A library with ZERO control roles cannot be sanity checked by "
              f"04_score.py.")

    print("\nmatch classes:")
    print(df["match_class"].value_counts().to_string())
    n_near = int((df.match_class == "near_seen").sum())
    if n_near:
        print(f"\n  {n_near} compounds share a skeleton with a training compound but\n"
              f"  differ in stereochemistry or protonation. They are tier A* and must\n"
              f"  NOT be counted as unseen chemistry -- doing so overstates the\n"
              f"  generalisation claim, which is the project's central result.")

    # Case-insensitive: POSITIVES is hand-written in title case and the library
    # takes its names from ChEMBL. A case mismatch here does not break the
    # library, it just prints a warning about drugs that are present -- or,
    # worse, stays quiet about one that is genuinely absent.
    _have = {str(n).strip().lower() for n in df["name"]}
    missing = sorted(p for p in POSITIVES if p.strip().lower() not in _have)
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
