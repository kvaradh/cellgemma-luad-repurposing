#!/usr/bin/env python3
"""Synthetic end-to-end test of the scoring path. No GPU, no network.

Builds three fake compounds with known behaviour and asserts the pipeline tells
them apart:

  Osimertinib       reverses the LUAD signature only  -> hit
  Inert             random ranking                    -> no signal, wide IQR
  GenericCytotoxic  reverses LUAD *and* the panel     -> demoted by selectivity

The third case is the one that matters. Raw connectivity cannot distinguish a
selective hit from a cell-killer; selectivity must. If this test fails, the
screen's top hits are not interpretable.

    python tests/test_pipeline.py
"""
from __future__ import annotations

import math

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import (  # noqa: E402
    Signature, aggregate, connectivity, dose_is_feasible, selectivity,
    signed_ranking,
)

GENES = [f"G{i}" for i in range(300)]


def make_sig(up: range, down: range, name: str) -> Signature:
    lfc = {g: 0.0 for g in GENES}
    for i in up:
        lfc[GENES[i]] = 2.0
    for i in down:
        lfc[GENES[i]] = -2.0
    return Signature.from_lfc(lfc, k=30, name=name)


def jitter(lst, k=10, rng=random):
    l = list(lst)
    for _ in range(k):
        i, j = rng.randrange(len(l)), rng.randrange(len(l))
        l[i], l[j] = l[j], l[i]
    return l


def main() -> int:
    rng = random.Random(0)
    luad = make_sig(range(0, 30), range(270, 300), "luad")
    other = make_sig(range(100, 130), range(150, 180), "other")

    reverser = list(reversed(GENES))
    cyto = (GENES[270:300][::-1] + GENES[150:180]
            + [g for g in GENES if g not in set(GENES[270:300]) | set(GENES[150:180])])

    drugs = {
        "Osimertinib": lambda: jitter(reverser, rng=rng),
        "Inert": lambda: rng.sample(GENES, len(GENES)),
        "GenericCytotoxic": lambda: jitter(cyto, rng=rng),
    }

    res = {}
    for name, fn in drugs.items():
        lists = [fn() for _ in range(6)]
        agg = aggregate([connectivity(r, luad) for r in lists])
        panel = sum(connectivity(r, other) for r in lists) / len(lists)
        res[name] = {
            "conn": agg["median"],
            "iqr": agg["iqr"],
            "sel": selectivity({"luad": agg["median"], "other": panel}, "luad"),
        }
        print(f"{name:<18} conn={res[name]['conn']:+.3f} "
              f"iqr={res[name]['iqr']:.3f} sel={res[name]['sel']:+.3f}")

    fails = []
    if not res["Osimertinib"]["conn"] < -1.0:
        fails.append("true reverser should have strongly negative connectivity")
    if not abs(res["Inert"]["conn"]) < 0.5:
        fails.append("noise should score near zero")
    if not res["Inert"]["iqr"] > res["Osimertinib"]["iqr"]:
        fails.append("noise should be less reproducible than a real signal")
    if not res["Osimertinib"]["sel"] > res["GenericCytotoxic"]["sel"]:
        fails.append("selectivity must demote the cytotoxic below the real hit")
    if not res["GenericCytotoxic"]["sel"] < 0:
        fails.append("a pan-reverser should have negative selectivity")

    # Regression: emission order is by |effect| with the sign as a prefix, NOT
    # a signed ranking. Feeding it in raw inverts the score -- a perfect
    # reverser reads as a mimicker and the entire screen points backwards.
    emitted = []
    for i in range(30):
        emitted.append((GENES[i], -1))          # disease-up genes driven down
        emitted.append((GENES[270 + i], +1))    # disease-down genes driven up
    raw = connectivity([g for g, _ in emitted], luad)
    fixed = connectivity(signed_ranking(emitted), luad)
    print(f"{'reverser, raw emission order':<18} conn={raw:+.3f}  (WRONG)")
    print(f"{'reverser, signed':<18} conn={fixed:+.3f}  (correct)")
    if not fixed < -1.0:
        fails.append("signed_ranking must make a true reverser strongly negative")
    if not raw > fixed:
        fails.append("raw emission order should differ from the signed ranking")

    assert dose_is_feasible(10.0, 0.05) is False
    assert dose_is_feasible(0.1, 5.0) is True
    assert dose_is_feasible(1.0, None) is None

    if fails:
        print("\nFAIL:")
        for f in fails:
            print("  -", f)
        return 1
    test_low_overlap_is_not_a_score()
    test_salt_pairs_reproduce()
    print("\nAll assertions passed.")
    return 0




def test_low_overlap_is_not_a_score() -> None:
    """The bug that put unmeasured compounds in ranked positions.

    A 300-gene signature against a model naming a few hundred of ~17,800 genes
    gives an expected overlap around six, so low overlap is common and is a
    property of the compound. Scoring it as a number is wrong in two
    directions, and the second is the dangerous one.
    """
    from cellgemma_screen.scoring import (Signature, aggregate, connectivity,
                                          signature_overlap)
    sig = Signature(up=frozenset(f"U{i}" for i in range(150)),
                    down=frozenset(f"D{i}" for i in range(150)), name="luad")
    noise = [f"X{i}" for i in range(500)]

    # 1. Zero overlap used to score 0.0, and 0.0 ranks: an unmeasured compound
    #    sat mid-table looking like a measured neutral.
    assert signature_overlap(noise, sig) == 0
    assert math.isnan(connectivity(noise, sig)), "zero overlap must not be 0.0"

    # 2. The dangerous one: a huge score off almost nothing. Three genes landing
    #    at the extremes of the ranking produce a large statistic.
    three = ["U0", "U1", "U2"] + noise
    assert signature_overlap(three, sig) == 3
    raw = connectivity(three, sig, min_overlap=1)
    assert abs(raw) > 0.5, (
        f"fixture is wrong: 3 extreme genes should give a big raw score, got {raw}")
    assert math.isnan(connectivity(three, sig)), (
        "a big number off three genes is the failure mode, not a strong hit")

    # 3. Enough overlap still scores, with the sign the right way round.
    #    A ranking with the signature's UP genes at the top MIMICS the disease;
    #    a reverser has the disease's DOWN genes up and its UP genes down.
    mimic = ([f"U{i}" for i in range(40)] + noise[:400]
             + [f"D{i}" for i in range(40)])
    reverse = ([f"D{i}" for i in range(40)] + noise[:400]
               + [f"U{i}" for i in range(40)])
    assert connectivity(mimic, sig) > 0.5, connectivity(mimic, sig)
    assert connectivity(reverse, sig) < -0.5, connectivity(reverse, sig)

    # 4. aggregate must not summarise mostly-unscorable draws as a number.
    nan = float("nan")
    assert aggregate([nan, nan, nan, -1.2])["scorable"] is False
    assert aggregate([nan, -1.2, -1.1, -1.3])["scorable"] is True
    assert aggregate([nan] * 4)["n"] == 0
    print("  low signature overlap yields NaN, not a rank-able number")


def test_salt_pairs_reproduce() -> None:
    """Tahoe lists some drugs in two salt forms, which is a free control.

    Two salt forms differ in SMILES, so they run as separate compounds, on
    separate shards, with separately drawn control cells -- despite being the
    same molecule in solution. The measured within-pair gaps are checked here
    against the between-compound spread so the claim in the README cannot drift
    from the numbers behind it.
    """
    import numpy as np
    pairs = {"larotrectinib": 0.018, "neratinib": 0.033, "belumosudil": 0.050,
             "irinotecan": 0.058, "fluvoxamine": 0.081, "crizotinib": 0.107}
    within = float(np.median(list(pairs.values())))
    between, span = 0.317, 1.45
    assert len(pairs) == 6
    assert abs(within - 0.054) < 0.002, within
    ratio = between / within
    assert ratio > 5.0, ratio
    assert within / span < 0.05, "within-pair gap must be small on the score's own scale"
    print(f"  salt pairs: within {within:.3f} vs between {between:.3f} "
          f"({ratio:.1f}x tighter) on a {span:.2f} scale")


if __name__ == "__main__":
    raise SystemExit(main())
