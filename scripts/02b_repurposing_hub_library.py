#!/usr/bin/env python3
"""Build the screening library from the Broad Drug Repurposing Hub. CPU + network.

An alternative to `02_build_library.py`, not a replacement. ChEMBL gives a
`max_phase` and a structure; the Hub additionally gives a curated mechanism of
action, protein target and clinical indication for every compound, and those
annotations are what the comparison in `12_compare_methods.py` uses to ask which
method's unique hits are better supported -- without asking a language model to
judge, and without the circularity of scoring a hit by the prose an LLM can
write about it.

It is also independent of EBI, which matters when ChEMBL is unreachable.

    python scripts/02b_repurposing_hub_library.py --out data/library_hub.parquet

Tiering follows the same A/B/C convention as 02_build_library.py:
  A  seen during CellGemma fine-tuning   B  unseen chemistry   C  controls
Pass --training-smiles once per training source to populate tier A; without it
every compound is tier B and the generalisation result is meaningless.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

HUB = "https://s3.amazonaws.com/data.clue.io/repurposing/downloads"
DRUGS = "repurposing_drugs_20200324.txt"
SAMPLES = "repurposing_samples_20200324.txt"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Same genotype-matched positives as 02_build_library.py, so the two library
# sources produce comparable control sets.
POSITIVES = {
    "osimertinib": "EGFR", "erlotinib": "EGFR", "gefitinib": "EGFR",
    "afatinib": "EGFR", "crizotinib": "ALK", "alectinib": "ALK",
    "sotorasib": "KRAS_G12C", "adagrasib": "KRAS_G12C",
    "docetaxel": "chemo", "pemetrexed": "chemo",
}

LAUNCHED = {"Launched"}


def fetch(name: str, cache: Path) -> Path:
    import requests

    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / name
    if dest.exists() and dest.stat().st_size:
        return dest
    print(f"  downloading {name} ...")
    r = requests.get(f"{HUB}/{name}", timeout=300)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def read_hub(path: Path) -> list[dict]:
    """The Hub files carry `!key<TAB>value` provenance lines before the header."""
    lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace")
             .splitlines() if not ln.startswith("!")]
    return list(csv.DictReader(lines, delimiter="\t"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/repurposing")
    ap.add_argument("--out", default="data/library_hub.parquet")
    ap.add_argument("--phase", default="launched",
                    choices=["launched", "clinical", "all"],
                    help="launched = approved only (what repurposing means); "
                         "clinical = anything that reached a trial")
    ap.add_argument("--training-smiles", action="append", default=[],
                    help="file of SMILES seen during fine-tuning; repeat per source")
    args = ap.parse_args()

    cache = Path(args.cache)
    drugs = read_hub(fetch(DRUGS, cache))
    samples = read_hub(fetch(SAMPLES, cache))
    print(f"{len(drugs)} drugs, {len(samples)} samples from the Hub")

    smiles: dict[str, str] = {}
    for s in samples:
        name = s["pert_iname"].strip()
        if name and s.get("smiles") and name not in smiles:
            smiles[name] = s["smiles"].strip()

    rows = []
    for d in drugs:
        name = d["pert_iname"].strip()
        phase = (d.get("clinical_phase") or "").strip()
        if args.phase == "launched" and phase not in LAUNCHED:
            continue
        if args.phase == "clinical" and not phase:
            continue
        sm = smiles.get(name)
        if not sm:
            continue
        rows.append({
            "name": name,
            "smiles": sm,
            "clinical_phase": phase,
            "moa": (d.get("moa") or "").strip(),
            "target": (d.get("target") or "").strip(),
            "disease_area": (d.get("disease_area") or "").strip(),
            "indication": (d.get("indication") or "").strip(),
        })

    df = pd.DataFrame(rows).drop_duplicates(subset="name").reset_index(drop=True)
    print(f"{len(df)} compounds with a structure at phase filter {args.phase!r}")
    print(f"  {df['moa'].ne('').sum()} have a curated MOA, "
          f"{df['target'].ne('').sum()} a protein target")

    seen: set[str] = set()
    for p in args.training_smiles:
        got = {ln.split("\t")[0].strip()
               for ln in Path(p).read_text().splitlines() if ln.strip()}
        seen |= got
        print(f"  {len(got)} training SMILES from {p}")
    if not seen:
        print("WARNING: no --training-smiles given. Every compound is tier B,\n"
              "         which makes the seen/unseen generalisation result\n"
              "         meaningless. CellGemma saw Tahoe-100M, LINCS L1000,\n"
              "         SciPlex 3 and EmeraldBay -- all four are needed.")

    # Exact SMILES matching only. Canonicalisation belongs in one place, and
    # 02_build_library.py already does it by InChIKey of the parent; this script
    # deliberately does not duplicate that logic with a second, divergent copy.
    df["tier"] = ["A" if s in seen else "B" for s in df["smiles"]]
    df.loc[df["name"].str.lower().isin(POSITIVES), "tier"] = "C"
    df["control_role"] = df["name"].str.lower().map(POSITIVES).fillna("")
    if seen:
        print("  NOTE: tier A here is by exact SMILES string. Run the library "
              "through\n        02_build_library.py's InChIKey matching before "
              "reporting the\n        seen/unseen split as a number.")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False) if out.suffix == ".parquet" else df.to_csv(out, index=False)
    print(f"\nwrote {len(df)} compounds -> {out}")
    print(df["tier"].value_counts().to_string())
    missing = sorted(set(POSITIVES) - set(df["name"].str.lower()))
    if missing:
        print(f"positives absent: {', '.join(missing)}")


if __name__ == "__main__":
    main()
