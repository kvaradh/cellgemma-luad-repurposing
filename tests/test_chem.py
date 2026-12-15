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

    for check in (test_evidence_split_classes,
                  test_stable_selectivity_sign_consistency,
                  test_signature_default_length_is_500):
        try:
            check()
        except AssertionError as e:
            fails.append(f"{check.__name__}: {e}")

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




# --- the three-way evidence split -------------------------------------------

def _cpd(key: str, skel: str | None = None):
    from cellgemma_screen.chem import Compound
    return Compound(name="x", source_smiles="C", canonical_smiles="C",
                    inchikey=key, skeleton=skel or key.split("-")[0],
                    source="test")


def test_evidence_split_classes() -> None:
    from cellgemma_screen.chem import evidence_class
    K = "AAAAAAAAAAAAAA-BBBBBBBBBB-N"
    E = (set(), set())
    full = {"tahoe": ({"Z"}, set()), "lincs_l1000": ({"Y"}, set()),
            "sciplex3": ({"Q"}, set()), "emeraldbay": ({"R"}, set())}

    cls, _ = evidence_class(_cpd(K), {**full, "tahoe": ({K}, set())})
    assert cls == "A", cls
    cls, _ = evidence_class(_cpd(K), {**full, "lincs_l1000": ({K}, set())})
    assert cls == "B", cls
    cls, _ = evidence_class(_cpd(K), {**full, "sciplex3": ({K}, set())})
    assert cls == "B", "seen in any non-Tahoe source is still class B"
    cls, _ = evidence_class(_cpd(K), full)
    assert cls == "C", cls
    print("  A / B / C assigned correctly")

    # A skeleton match is not honest novelty.
    near = {**full, "lincs_l1000": ({"Y"}, {"AAAAAAAAAAAAAA"})}
    cls, why = evidence_class(_cpd(K), near)
    assert cls == "B" and "skeleton" in why, (cls, why)
    print("  enantiomer of a training compound is not class C")

    # An unavailable source must degrade the class, not inflate it.
    partial = {**full, "sciplex3": E, "emeraldbay": E}
    cls, why = evidence_class(_cpd(K), partial)
    assert cls == "C?" and "upper bound" in why, (cls, why)
    print("  unavailable source yields C?, not C")

    # Omitting a source entirely must fail loudly.
    try:
        evidence_class(_cpd(K), {"tahoe": E})
    except ValueError as e:
        assert "missing" in str(e)
        print("  omitting a training set raises instead of inflating class C")
    else:
        raise AssertionError("a missing training set must raise")


def test_stable_selectivity_sign_consistency() -> None:
    from cellgemma_screen.scoring import stable_selectivity
    # Selective in every resample.
    solid = [{"luad": -2.0, "other": 0.1}, {"luad": -1.8, "other": 0.0},
             {"luad": -2.1, "other": 0.2}]
    st = stable_selectivity(solid, "luad")
    assert st.sign_consistency == 1.0 and st.median > 1.5, st
    # Same median sign on average, but it flips with the cohort.
    flipper = [{"luad": -1.0, "other": -1.4}, {"luad": -1.0, "other": -0.2}]
    fl = stable_selectivity(flipper, "luad")
    assert fl.sign_consistency == 0.5, fl
    assert fl.iqr > 0, "a flipping compound must not report a zero IQR"
    print(f"  solid={st.sign_consistency:.2f} flipper={fl.sign_consistency:.2f}, "
          "so sign consistency separates them where the median does not")


def test_signature_default_length_is_500() -> None:
    from cellgemma_screen.scoring import Signature
    sig = Signature.from_lfc({f"G{i}": float(i - 600) for i in range(1200)})
    assert len(sig.up) == 500 and len(sig.down) == 500, (len(sig.up), len(sig.down))
    print("  signature default is 500 genes per direction, not 150")


if __name__ == "__main__":
    raise SystemExit(main())
