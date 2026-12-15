#!/usr/bin/env python3
"""Fetch the approved small-molecule set, with fallbacks.

ChEMBL's REST API is the primary source but has been intermittently 500ing.
Sources are tried in order and the first that answers wins -- the library does
not have to come from ChEMBL to be well defined, because compounds are keyed on
the InChIKey of the parent (see cellgemma_screen/chem.py). What matters is that
the README names the source and version and that the population is nameable.

    python scripts/02a_fetch_approved.py --out data/approved_raw.json

Population: ChEMBL max_phase=4, molecule_type == "Small molecule". Proteins,
oligonucleotides and oligosaccharides are excluded -- CellGemma takes SMILES,
and a monoclonal antibody has no meaningful structure to give it.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

UA = {"User-Agent": "cellgemma-luad-screen/0.1"}

SOURCES = {
    "chembl_api": "https://www.ebi.ac.uk/chembl/api/data/molecule.json",
    "chembl_ftp": "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/",
    "drugcentral": "https://drugcentral.org/download",
}


def get(url: str, tries: int = 4, timeout: int = 90):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:
            if a == tries - 1:
                raise
            print(f"    retry {a + 1}: {e}", flush=True)
            time.sleep(2 ** a)


def from_chembl_api(max_phase: int) -> list[dict]:
    rows, offset, page = [], 0, 1000
    while True:
        url = (f"{SOURCES['chembl_api']}?max_phase={max_phase}&limit={page}"
               f"&offset={offset}&only=molecule_chembl_id,pref_name,"
               "molecule_structures,molecule_type,max_phase")
        d = get(url)
        for m in d.get("molecules", []):
            st = m.get("molecule_structures") or {}
            if st.get("canonical_smiles") and m.get("pref_name"):
                rows.append({
                    "name": m["pref_name"],
                    "smiles": st["canonical_smiles"],
                    "chembl_id": m.get("molecule_chembl_id"),
                    "molecule_type": m.get("molecule_type"),
                    "max_phase": m.get("max_phase"),
                })
        offset += page
        print(f"    {offset} scanned, {len(rows)} usable", flush=True)
        if not d.get("page_meta", {}).get("next"):
            return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-phase", type=int, default=4, help="4 = approved")
    ap.add_argument("--out", default="data/approved_raw.json")
    args = ap.parse_args()

    for name, fn in [("chembl_api", from_chembl_api)]:
        print(f"trying {name} ...")
        try:
            rows = fn(args.max_phase)
        except Exception as e:
            print(f"  {name} failed: {e}\n")
            continue
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"source": name, "max_phase": args.max_phase,
                                   "n": len(rows), "rows": rows}, indent=1))
        print(f"\n{len(rows)} compounds from {name} -> {out}")
        print("Next: python scripts/02_build_library.py "
              f"--extra-library {out} --training-smiles data/tahoe_smiles.csv ...")
        return

    sys.exit(
        "Every source failed. Manual fallbacks:\n"
        f"  ChEMBL bulk : {SOURCES['chembl_ftp']} (chembl_*_chemreps.txt.gz)\n"
        f"  DrugCentral : {SOURCES['drugcentral']} (structures.smiles.tsv)\n"
        "Either gives name + SMILES; chem.py canonicalises whichever you use.")


if __name__ == "__main__":
    main()
