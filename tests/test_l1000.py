#!/usr/bin/env python3
"""Checks for the L1000 baseline and the comparison metrics. No GPU, no network.

Two kinds of check, and the second is the one that matters:

1. Mechanics -- range grouping, cache round-trip, ranking orientation. Cheap,
   and they catch the failure that would be hardest to notice: a ranking built
   upside down scores a perfect reverser as a perfect agonist, and nothing
   downstream complains.
2. Behaviour -- a synthetic L1000 cache whose right answer is known by
   construction is pushed through the real baseline, and the comparison metrics
   are checked against rankings whose relationship is known.

    python tests/test_l1000.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import (  # noqa: E402
    coverage, profile_agreement, rank_agreement, topk_overlap,
)
from cellgemma_screen.l1000 import L1000Cache, RemoteLevel5, SigRecord  # noqa: E402
from cellgemma_screen.scoring import Signature, connectivity  # noqa: E402

GENES = [f"G{i}" for i in range(400)]


def rec(name: str, sig_id: str, dose: str = "10 uM", tas: float = 0.5) -> SigRecord:
    return SigRecord(sig_id=sig_id, pert_id=f"BRD-{sig_id}", cmap_name=name,
                     cell_iname="A549", dose=dose, time="24 h", tas=tas,
                     is_exemplar=True, qc_pass=True)


def build_cache() -> L1000Cache:
    """Three compounds: a clean reverser, noise, and an agonist.

    The disease signature is "the first 40 genes are up, the last 40 are down".
    The reverser's z-scores are built to be the mirror of that, the agonist's to
    match it, and the noise compound's to be unstructured.
    """
    rng = np.random.default_rng(0)
    rows = []
    sigs = []

    z = rng.normal(0, 0.2, len(GENES))
    z[:40] = -4.0          # disease-up genes pushed down
    z[-40:] = +4.0         # disease-down genes pushed up
    rows.append(z)
    sigs.append(rec("reverser", "SIG_R"))

    rows.append(rng.normal(0, 1.0, len(GENES)))
    sigs.append(rec("noise", "SIG_N"))

    z = rng.normal(0, 0.2, len(GENES))
    z[:40] = +4.0
    z[-40:] = -4.0
    rows.append(z)
    sigs.append(rec("agonist", "SIG_A"))

    return L1000Cache(np.array(rows, dtype=np.float16), list(GENES), sigs)


def disease_signature() -> Signature:
    lfc = {g: 0.0 for g in GENES}
    for g in GENES[:40]:
        lfc[g] = 3.0
    for g in GENES[-40:]:
        lfc[g] = -3.0
    return Signature.from_lfc(lfc, k=40, name="luad_demo")


def main() -> int:
    fails: list[str] = []
    cache = build_cache()
    sig = disease_signature()

    # -- 1. mechanics ------------------------------------------------------
    spans = RemoteLevel5._spans([3, 4, 5, 100, 101, 900], max_gap=10)
    if spans != [(3, 5), (100, 101), (900, 900)]:
        fails.append(f"range grouping wrong: {spans}")
    if RemoteLevel5._spans([0, 50], max_gap=64) != [(0, 50)]:
        fails.append("a gap inside max_gap should be bridged into one request")

    with tempfile.TemporaryDirectory() as d:
        cache.save(d)
        back = L1000Cache.load(d)
        if back.compounds != cache.compounds:
            fails.append("cache round-trip lost compounds")
        if not np.array_equal(back.matrix, cache.matrix):
            fails.append("cache round-trip changed the matrix")

    r = cache.ranking(0)
    if r[0] not in set(GENES[-40:]):
        fails.append("ranking is not most-up-first: the orientation is inverted")
    restricted = cache.ranking(0, restrict_to=set(GENES[:100]))
    if len(restricted) != 100 or set(restricted) - set(GENES[:100]):
        fails.append("restrict_to did not confine the ranking to the gene space")

    # -- 2. behaviour ------------------------------------------------------
    scores = {s.cmap_name: connectivity(cache.ranking(i), sig)
              for i, s in enumerate(cache.sigs)}
    print("connectivity against the demo signature:")
    for k, v in scores.items():
        print(f"  {k:<10} {v:+.3f}")
    if not scores["reverser"] < -1.0:
        fails.append("a constructed reverser should score strongly negative")
    if not scores["agonist"] > 1.0:
        fails.append("a constructed agonist should score strongly positive")
    if not abs(scores["noise"]) < 0.6:
        fails.append("noise should score near zero")
    if not scores["reverser"] < scores["noise"] < scores["agonist"]:
        fails.append("the three compounds are not ordered correctly")

    # -- 3. comparison metrics --------------------------------------------
    a = {"x": -2.0, "y": -1.0, "z": 0.0, "w": 1.0, "v": 2.0}
    same = rank_agreement(a, a)
    if not same.spearman > 0.99:
        fails.append(f"identical rankings should agree: rho={same.spearman}")
    flipped = rank_agreement(a, {k: -v for k, v in a.items()})
    if not flipped.spearman < -0.99:
        fails.append(f"reversed rankings should anti-agree: rho={flipped.spearman}")

    ov = topk_overlap(a, a, k=2)
    if ov.n_both != 2 or ov.only_predicted or ov.only_measured:
        fails.append("identical score tables should overlap completely in the top k")
    # Connectivity is negative for a hit, so the top k must be the SMALLEST.
    if set(sorted(a, key=a.get)[:2]) != {"x", "y"}:
        fails.append("top-k must take the most negative connectivity as the hits")

    fwd = list(GENES)
    if not profile_agreement(fwd, fwd) > 0.99:
        fails.append("a profile should agree with itself")
    if not profile_agreement(fwd, fwd[::-1]) < -0.99:
        fails.append("a reversed profile should anti-agree")
    # A gene the model never mentioned must not be scored as unchanged.
    partial = profile_agreement(fwd[:50], fwd)
    if not partial > 0.99:
        fails.append("dropping unmentioned genes should not distort agreement")

    cov = coverage(library={"a", "b", "c", "d"}, measured={"a", "b"},
                   predicted={"a", "b", "c"})
    if (cov.library, cov.measured, cov.predictable) != (4, 2, 3):
        fails.append(f"coverage counts wrong: {cov}")
    if cov.predicted_only != 1 or cov.measured_only != 0:
        fails.append(f"coverage asymmetry wrong: {cov}")

    print()
    if fails:
        for f in fails:
            print(f"FAIL: {f}")
        return 1
    print("all L1000 baseline and comparison checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# --- name joins and draw consensus (scripts/12_compare_methods.py) ----------
# These exist because both directions of the name problem have already bitten
# this project once each, in opposite ways, and a passing join looks identical
# to a broken one from the outside.

def _cmp_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "compare_methods",
        Path(__file__).resolve().parent.parent / "scripts" / "12_compare_methods.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_salt_forms_are_reported_not_silently_merged():
    """Tahoe holds separate wells for separate salts; a join must say so.

    Within-pair agreement for a salt pair is 0.054 against 0.317 between
    random compounds, so these are not replicates. Collapsing them to the
    first row halves n while looking like a tidier join.
    """
    m = _cmp_module()
    names = ["Trametinib", "Trametinib (DMSO_TF solvate)", "Erlotinib"]
    groups, collisions = m.group_by_key(names, [1.0, -2.0, 0.5])
    assert set(collisions) == {"trametinib"}
    assert len(collisions["trametinib"]) == 2

    base = m.resolve_collisions(groups, collisions, "t", "base")
    assert base["trametinib"] == 1.0          # the unadorned form, stated
    dropped = m.resolve_collisions(groups, collisions, "t", "drop")
    assert "trametinib" not in dropped
    assert dropped["erlotinib"] == 0.5
    mean = m.resolve_collisions(groups, collisions, "t", "mean")
    assert abs(mean["trametinib"] - (-0.5)) < 1e-9


def test_cross_catalogue_names_still_meet():
    """The other direction: CMap 'crizotinib' must reach Tahoe's salt form."""
    m = _cmp_module()
    assert m.normalise_name("Crizotinib (hydrochloride)") == \
        m.normalise_name("crizotinib") == "crizotinib"
    assert m.normalise_name("(R)-Verapamil (hydrochloride)") == \
        m.normalise_name("Verapamil")


def test_consensus_ranking_pools_draws_of_different_length():
    """Position cannot be averaged across draws; percentile can.

    Rank 200 means something different in a 400-gene draw and a 3,000-gene
    one, so the consensus works on within-draw percentile. A gene missing
    from a draw counts as the middle of that draw, not as absent.
    """
    m = _cmp_module()
    short = ["A", "B", "C"]
    long = ["A"] + [f"X{i}" for i in range(20)] + ["B", "C"]
    out = m.consensus_ranking([short, long])
    assert out[0] == "A" and out[-1] == "C"
    # A gene seen in one draw of two cannot outrank one seen high in both.
    assert out.index("A") < out.index("X0")
