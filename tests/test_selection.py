#!/usr/bin/env python3
"""Checks on the diversified candidate selector. No network, no GPU, no model.

The point of these is that the selector cannot quietly turn back into the one
selection rule this project measured to be at chance.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cellgemma_screen.selection import (  # noqa: E402
    CONNECTIVITY_WEIGHT_CAP, Candidate, coherence, drug_key, gene_key,
    generic_fraction, priority, chosen_within_class, funnel, screened_note,
    select, selectivity_note, thin_classes,
)


def cand(name, moa, skeleton, conn=-1.0, coh=0.5, generic=0.0,
         scorable=True, sign=1.0, iqr=0.1, geno=None):
    return Candidate(name=name, skeleton=skeleton, moa=moa,
                     connectivity=conn, coherence=coh,
                     generic_fraction=generic, scorable=scorable,
                     sign_consistency=sign, iqr=iqr, genotype_delta=geno)


def test_coherence():
    ranked = ["-EGFR", "-ERBB2", "+CDKN1A", "-MYC"]
    assert coherence(ranked, {"EGFR", "ERBB2"}) == 1.0
    # wrong direction does not count
    assert coherence(ranked, {"CDKN1A"}) == 0.0
    assert coherence(ranked, {"CDKN1A"}, {"CDKN1A"}) == 1.0
    # a pathway the response never mentions
    assert coherence(ranked, {"SFTPC", "FABP4"}) == 0.0
    # no annotation is 0.0, never a crash
    assert coherence(ranked, set()) == 0.0
    print("  coherence: direction-aware, absent pathway = 0.0")


def test_generic_fraction():
    all_generic = ["-TOP2A", "-MKI67", "+CDKN1A", "-RRM2"]
    assert generic_fraction(all_generic) == 1.0
    specific = ["-EGFR", "-ERBB2", "-MET", "-ALK"]
    assert generic_fraction(specific) == 0.0
    print("  generic programme detected by name, not by score")


def test_connectivity_cannot_be_the_key():
    cands = [cand("a", "m1", "S1")]
    try:
        priority(cands, {"coherence": 0.0, "connectivity": 1.0})
    except ValueError as e:
        assert "at chance" in str(e)
        print(f"  connectivity weight > {CONNECTIVITY_WEIGHT_CAP} refused, "
              "with the reason")
    else:
        raise AssertionError("a top-N weighting was accepted")


def test_selection_is_not_top_n():
    """Build a library where the best reversal scores are all one mechanism and
    one scaffold -- exactly the case that produces a useless shortlist -- and
    check the selector spreads instead."""
    cands = []
    # Five near-identical HDAC inhibitors with the strongest scores.
    for i in range(5):
        cands.append(cand(f"hdac{i}", "HDAC inhibitor", "HDACSCAF",
                          conn=-2.0 + i * 0.01, coh=0.9))
    # Four distinct mechanisms with weaker scores.
    for i, moa in enumerate(["EGFR inhibitor", "MEK inhibitor",
                             "mTOR inhibitor", "proteasome inhibitor"]):
        cands.append(cand(f"drug{i}", moa, f"SCAF{i}", conn=-0.2, coh=0.8))

    top_n = [c.name for c in sorted(cands, key=lambda c: c.connectivity)[:4]]
    assert top_n == ["hdac0", "hdac1", "hdac2", "hdac3"], top_n

    sel = select(cands, n=4, per_moa=2, per_scaffold=1)
    picked = [c.name for c in sel.picked]
    assert len(picked) == 4, picked
    assert sel.moa_classes == 4, picked
    assert sel.scaffolds == 4, picked
    assert sum(1 for p in picked if p.startswith("hdac")) == 1, picked
    print(f"  top-N would pick {top_n}")
    print(f"  the selector picks {picked} -- "
          f"{sel.moa_classes} mechanisms, {sel.scaffolds} scaffolds")


def test_scaffold_cap_blocks_salt_pairs():
    cands = [cand(f"salt{i}", "kinase inhibitor", "SAMESCAF", conn=-1.0 - i)
             for i in range(4)]
    cands.append(cand("other", "kinase inhibitor", "OTHER", conn=-0.1))
    sel = select(cands, n=3, per_moa=3, per_scaffold=1)
    picked = [c.name for c in sel.picked]
    assert len(picked) == 2, picked          # only two scaffolds exist
    assert sum(1 for p in picked if p.startswith("salt")) == 1, picked
    assert any("scaffold" in r for r in sel.rejected.values())
    print(f"  one scaffold contributes once: {picked}")


def test_unscorable_and_generic_are_rejected_with_reasons():
    cands = [
        cand("quiet", "m1", "S1", scorable=False),
        cand("cytotoxic", "m2", "S2", generic=0.9),
        cand("good", "m3", "S3", coh=0.7),
    ]
    sel = select(cands, n=3)
    assert [c.name for c in sel.picked] == ["good"]
    assert "not scorable" in sel.rejected["quiet"]
    assert "generic" in sel.rejected["cytotoxic"]
    print("  unscorable and generic-response compounds rejected with a reason, "
          "not ranked low")


def test_absent_genotype_arm_does_not_decide():
    """Before the genotype arm runs, every genotype_delta is None. That column
    must then decide nothing rather than silently favouring whoever sorts
    first."""
    cands = [cand("a", "m1", "S1", coh=0.9), cand("b", "m2", "S2", coh=0.1)]
    prio = priority(cands)
    assert prio["a"] > prio["b"], prio
    print("  an unrun arm contributes 0.5 to everyone and decides nothing")


def test_coverage_report():
    cands = [cand(f"d{i}", f"m{i}", f"S{i}") for i in range(6)]
    sel = select(cands, n=6)
    cov = sel.coverage()
    assert cov["n"] == 6 and cov["moa_classes"] == 6
    assert abs(cov["moa_entropy"] - 1.0) < 1e-9, cov
    print(f"  coverage: {cov}")


def test_determinism():
    cands = [cand(f"d{i}", f"m{i % 3}", f"S{i}") for i in range(9)]
    a = [c.name for c in select(cands, n=5).picked]
    b = [c.name for c in select(list(reversed(cands)), n=5).picked]
    assert a == b, (a, b)
    print("  selection does not depend on input order")


def test_partial_library_is_declared():
    """A shortlist drawn from a prefix of the library must say so, and must not
    claim to be a sample of nothing."""
    partial = screened_note(700, 2201)
    assert "700 of 2201" in partial and "32%" in partial
    assert "random sample" in partial
    assert "absent from the sample, not from the library" in partial
    complete = screened_note(2201, 2201)
    assert "complete, not a sample" in complete and "%" not in complete
    assert "unknown" in screened_note(700, 0)
    print("  a partial screen is declared, a complete one is not called a sample")


def test_thin_classes_are_named():
    """On a partial library some classes have exactly one candidate. That pick
    was not chosen over anything, and the set should say which ones."""
    cands = [cand("only", "rare mechanism", "S1"),
             cand("a", "common mechanism", "S2"),
             cand("b", "common mechanism", "S3")]
    sel = select(cands, n=3, per_moa=1)
    assert sel.pool_sizes["rare mechanism"] == 1
    assert sel.pool_sizes["common mechanism"] == 2
    assert thin_classes(sel) == ["rare mechanism"], thin_classes(sel)
    print("  classes with a single candidate are named, not presented as picks")


def test_small_sample_still_spreads_but_says_what_it_is():
    """The cluster is saturated, so the screen may deliver a few hundred
    compounds rather than two thousand. The round-robin does not degrade at
    that size -- it still fills every slot with a distinct mechanism -- so the
    thing that has to be reported is the share of the pool taken, which does."""
    small = [cand(f"d{i}", f"moa{i // 2}", f"S{i}") for i in range(60)]
    sel = select(small, n=24, per_moa=2, per_scaffold=1)
    assert len(sel.picked) == 24
    assert sel.moa_classes == 24, sel.moa_classes
    pool = sum(sel.pool_sizes.values())
    note = selectivity_note(len(sel.picked), pool)
    assert "40% of the pool" in note, note
    assert "everything" in note, note
    # And at full library scale the same call is quiet.
    big = [cand(f"d{i}", f"moa{i // 2}", f"S{i}") for i in range(2000)]
    big_sel = select(big, n=24, per_moa=2, per_scaffold=1)
    big_note = selectivity_note(24, sum(big_sel.pool_sizes.values()))
    assert "everything" not in big_note, big_note
    assert selectivity_note(0, 0) == "nothing was selectable"
    print("  a small sample still spreads; the share of the pool is what is "
          "flagged")


def test_unscorable_shrinks_the_pool_and_is_never_a_zero():
    """Measured on the first 320 discovery compounds: 186 (58%) move too few
    signature genes to rank. The pool is therefore ~40% of what was screened,
    and the share-of-pool figure must be computed against that, not against
    everything screened -- otherwise a shortlist looks four times more
    selective than it is."""
    cands = []
    for i in range(320):
        cands.append(cand(f"d{i}", f"moa{i // 2}", f"S{i}",
                          scorable=(i < 134), generic=0.0))
    sel = select(cands, n=24, per_moa=2, per_scaffold=1)
    pool = sum(sel.pool_sizes.values())
    assert pool == 134, pool
    assert all("not scorable" in sel.rejected[f"d{i}"] for i in range(134, 320))
    # No unscorable compound reaches the picked set, at any connectivity.
    assert all(c.scorable for c in sel.picked)
    # 24 of 134 is 18%, not 24 of 320 which would read as 7.5%.
    assert "18% of the pool" in selectivity_note(24, pool)
    text = funnel(sel, 320)
    assert "320 screened" in text and "134 scorable" in text
    assert "186 move too few signature genes to rank" in text
    print("  unscorable compounds shrink the pool and never enter the set")


def test_entropy_is_degenerate_and_chosen_within_class_is_not():
    """Mechanism entropy is 1.00 whenever every pick is a distinct class, which
    is almost always, so it must not be read as evidence of diversity. The
    statistic that does move is how many picks the priority actually chose."""
    # Every class has exactly one candidate: nothing was chosen over anything.
    singles = [cand(f"d{i}", f"moa{i}", f"S{i}") for i in range(40)]
    sel = select(singles, n=24, per_moa=2, per_scaffold=1)
    assert abs(sel.coverage()["moa_entropy"] - 1.0) < 1e-9
    assert chosen_within_class(sel) == (0, 24), chosen_within_class(sel)

    # Every class has three: the priority chose every pick.
    triples = [cand(f"d{i}", f"moa{i // 3}", f"S{i}") for i in range(90)]
    sel2 = select(triples, n=24, per_moa=2, per_scaffold=1)
    assert abs(sel2.coverage()["moa_entropy"] - 1.0) < 1e-9  # unchanged!
    chose, total = chosen_within_class(sel2)
    assert chose == total == 24, (chose, total)
    print("  entropy is 1.00 either way; chosen_within_class separates 0 from 24")



def test_drug_names_join_across_casing_conventions():
    """The real bug: three casing conventions and a case-sensitive lookup.

    The screen writes 'PEMIGATINIB', the Repurposing Hub library writes
    'abacavir', and the scored benchmark tables write 'Adagrasib'. A plain dict
    lookup between any two matched NOTHING: measured on the real inputs, exact
    overlap was 0 against 207 case-insensitive matches, so all 379 scorable
    compounds fell into the single 'unannotated' class, the per-mechanism cap
    bound at 2, and the selector returned 2 candidates when asked for 36 --
    while reporting that its caps had bound as intended.
    """
    assert drug_key("PEMIGATINIB") == drug_key("pemigatinib") == "pemigatinib"
    assert drug_key("Adagrasib") == drug_key(" adagrasib ") == "adagrasib"
    # Different drugs must stay different: this is normalisation, not fuzzy
    # matching. Nothing here may collapse two compounds into one.
    assert drug_key("Trametinib") != drug_key("Dabrafenib")
    assert drug_key("Palbociclib") != drug_key("Ribociclib")

    # Gene symbols take the OPPOSITE convention, and must: lowercasing a short
    # symbol makes it an English word.
    assert gene_key(" met ") == gene_key("MET") == "MET"
    assert gene_key("egfr") == "EGFR"

    # And the simulated end-to-end shape of the failure: an annotation dict
    # built one way, looked up the other.
    lib = {drug_key(n): "kinase inhibitor"
           for n in ["pemigatinib", "erdafitinib", "osimertinib"]}
    screened = ["PEMIGATINIB", "ERDAFITINIB", "OSIMERTINIB"]
    naive = {"pemigatinib": "kinase inhibitor"}       # the old, exact-case dict
    assert sum(1 for d in screened if d in naive) == 0, (
        "the exact-case lookup is supposed to match nothing -- if this passes, "
        "the fixture no longer reproduces the bug")
    assert all(lib.get(drug_key(d)) for d in screened)

    # The consequence, through the real selector: when every compound lands in
    # one mechanism class, the per-moa cap caps the whole shortlist.
    collapsed = [cand(f"d{i}", "unannotated", f"s{i}") for i in range(36)]
    sel = select(collapsed, n=36, per_moa=2, per_scaffold=1)
    assert len(sel.picked) == 2, (
        f"expected the cap to bind at 2 with one class, got {len(sel.picked)}")
    assert sel.coverage()["moa_classes"] == 1
    # With mechanisms attached, the same 36 fill the shortlist.
    spread = [cand(f"d{i}", f"moa{i}", f"s{i}") for i in range(36)]
    sel2 = select(spread, n=36, per_moa=2, per_scaffold=1)
    assert len(sel2.picked) == 36, (
        f"annotated pool should fill 36 slots, got {len(sel2.picked)}")
    print("  ok: names join across casing, symbols stay uppercase, and a "
          "collapsed mechanism class is what caps the shortlist at 2")



def test_the_funnel_reports_compounds_excluded_before_ranking():
    """The exclusion is a finding, so the funnel may never report it as zero.

    04_score.py drops unscorable compounds before writing its table, so the
    selector sees only survivors. Passing that count as "screened" produced
    "418 screened -> 418 scorable (0 move too few signature genes to rank)" for
    a run that had excluded 582 of 1,000 -- the project's own measured result
    that most approved drugs cannot be ranked at all, printed as nothing, in
    the deliverable.
    """
    picks = [cand(f"d{i}", f"moa{i}", f"s{i}") for i in range(10)]
    sel = select(picks, n=4, per_moa=2, per_scaffold=1)

    # 1,000 screened, 418 reached the selector: the shape of the real run.
    f = funnel(sel, 1000, n_scored=418)
    assert "1000 screened" in f, f
    assert "418 scorable" in f, f
    assert "582 move too few signature genes to rank" in f, f
    assert "(0 move too few" not in f, f

    note = screened_note(1000, 2201, n_scored=418)
    assert "1000 screened" in note and "418" in note, note
    assert "2201" in note, note
    # The old sentence called the rankable count "screened"; it must not.
    assert "selected from 418 of 2201" not in note, note

    # When nothing was excluded the two counts agree and the wording is simple.
    same = funnel(sel, 10, n_scored=10)
    assert "10 screened" in same and "582" not in same, same
    simple = screened_note(300, 2201, n_scored=300)
    assert "selected from 300 of 2201" in simple, simple

    # And with no count supplied at all it must still produce a sentence rather
    # than raise -- older tables have no n_screened_total column.
    assert screened_note(300, 2201)
    assert funnel(sel, 10)
    print("  ok: screened and rankable are reported as two numbers, and the "
          "pre-ranking exclusion is never printed as zero")


def test_coherence_reads_the_direction_the_pipeline_actually_writes():
    """The whole-pipeline version of test_coherence, and the reason for it.

    `signed_ranking` carries direction by position and returns bare gene
    names. `coherence` reads direction from a `-` prefix. Composed, every gene
    read as up-regulated while the caller passed the pathway in as
    expected-down, so the score was 0.0 for every compound in the delivered
    run and nothing crashed. Passing the gene sets in would not have fixed it.
    """
    from cellgemma_screen.scoring import signed_ranking, signed_tokens

    emitted = [("AAA", +1), ("TARGETDOWN", -1), ("BBB", +1), ("CCC", -1)]

    # The layout the connectivity statistic needs: bare names, direction by
    # position. coherence must refuse it rather than score it as zero.
    bare = signed_ranking(emitted)
    assert "TARGETDOWN" in bare and "-TARGETDOWN" not in bare
    try:
        coherence(bare, {"TARGETDOWN"})
    except ValueError as exc:
        assert "signed_ranking" in str(exc)
    else:
        raise AssertionError(
            "coherence accepted bare names and silently scored them: this is "
            "the defect that made the 0.40 coherence weight decide nothing"
        )

    # The layout coherence needs, from the same emitted draw.
    signed = signed_tokens(emitted)
    assert coherence(signed, {"TARGETDOWN"}) == 1.0
    assert coherence(signed, {"AAA"}) == 0.0          # up, expected down
    assert coherence(signed, set(), {"AAA"}) == 1.0   # up, expected up
    # (gene, sign) pairs are accepted too, for callers holding the raw draw.
    assert coherence(emitted, {"TARGETDOWN"}) == 1.0
    print("  ok: coherence refuses a position-coded ranking instead of "
          "scoring every compound at zero")


if __name__ == "__main__":
    test_coherence()
    test_generic_fraction()
    test_connectivity_cannot_be_the_key()
    test_selection_is_not_top_n()
    test_scaffold_cap_blocks_salt_pairs()
    test_unscorable_and_generic_are_rejected_with_reasons()
    test_absent_genotype_arm_does_not_decide()
    test_coverage_report()
    test_determinism()
    test_partial_library_is_declared()
    test_thin_classes_are_named()
    test_small_sample_still_spreads_but_says_what_it_is()
    test_unscorable_shrinks_the_pool_and_is_never_a_zero()
    test_entropy_is_degenerate_and_chosen_within_class_is_not()
    test_drug_names_join_across_casing_conventions()
    test_the_funnel_reports_compounds_excluded_before_ranking()
    test_coherence_reads_the_direction_the_pipeline_actually_writes()
    print("All selection assertions passed.")
