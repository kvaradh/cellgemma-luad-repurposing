#!/usr/bin/env python3
"""Compound identity must survive crossing sources. No network needed.

A drug that enters the screen twice under two structure strings double-counts
in the ranking and can look like a reproducible hit. And the seen-vs-unseen
split -- the project's central claim -- is only meaningful if a screened
compound can be matched to a trained one.

    python tests/test_chem.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.chem import canonical_record, classify, reconcile  # noqa: E402

ERLOTINIB = "COCCOC1=C(C=C2C(=C1)N=CN=C2NC3=CC=CC(=C3)C#C)OCCOC"
ERLOTINIB_HCL = ERLOTINIB + ".Cl"
TRAMETINIB = ("CC1=C2C(=C(N(C1=O)C)NC3=C(C=C(C=C3)I)F)C(=O)N(C(=O)N2C4=CC=CC(=C4)"
              "NC(=O)C)C5CC5")
# Same skeleton, opposite stereocentre.
LEVO = "C[C@H](N)C(=O)O"
DEXTRO = "C[C@@H](N)C(=O)O"


def main() -> int:
    fails = []

    free = canonical_record("Erlotinib", ERLOTINIB, "tahoe")
    salt = canonical_record("Erlotinib hydrochloride", ERLOTINIB_HCL, "chembl")
    if free.inchikey != salt.inchikey:
        fails.append("salt and free base must collapse to one InChIKey")
    print(f"  salt/free base      -> same key: {free.inchikey == salt.inchikey}")

    if canonical_record("Junk", "not-a-smiles", "chembl") is not None:
        fails.append("unparseable SMILES must return None, not a bad record")
    print("  unparseable SMILES  -> dropped")

    l = canonical_record("L-alanine", LEVO, "chembl")
    d = canonical_record("D-alanine", DEXTRO, "chembl")
    seen_keys, seen_skel = {l.inchikey}, {l.skeleton}
    if classify(l, seen_keys, seen_skel) != "seen":
        fails.append("exact match must classify as seen")
    if classify(d, seen_keys, seen_skel) != "near_seen":
        fails.append("an enantiomer of a training compound is near_seen, not unseen")
    tram = canonical_record("Trametinib", TRAMETINIB, "chembl")
    if classify(tram, seen_keys, seen_skel) != "unseen":
        fails.append("an unrelated compound must classify as unseen")
    print(f"  enantiomer of seen  -> {classify(d, seen_keys, seen_skel)} "
          f"(must not be 'unseen')")
    print(f"  unrelated compound  -> {classify(tram, seen_keys, seen_skel)}")

    rep = reconcile({"tahoe": [free], "chembl": [salt, tram]})
    if rep["n_unique"] != 2:
        fails.append(f"erlotinib must merge to one record, got {rep['n_unique']}")
    if rep["n_shared"] != 1 or rep["raw_smiles_differed"] != 1:
        fails.append("cross-source overlap must be detected and reported")
    print(f"  reconcile           -> {rep['n_unique']} unique, "
          f"{rep['n_shared']} shared, {rep['raw_smiles_differed']} raw-SMILES "
          f"disagreements")

    if fails:
        print("\nFAIL:")
        for f in fails:
            print("  -", f)
        return 1
    print("\nAll chemistry assertions passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
