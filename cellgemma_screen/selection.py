"""Pick a diversified candidate set, deliberately NOT a top-N by reversal score.

Why this module exists
----------------------
The measured result in this repository is that ranking compounds by signature
reversal is at chance: the model's hit statistic correlates with the same
statistic computed from a real experiment at r = +0.16, and a real L1000
experiment put through the same scoring fails the same way. Sorting the library
by `connectivity` and taking the top 20 is therefore not a weak selection rule,
it is a *measured* non-selection rule.

The response is not to abandon the screen. It is to stop using one unreliable
scalar as the sort key and to build the shortlist the way a screening group
actually would: spread across mechanism-of-action classes and chemical
scaffolds, so that the set is a hypothesis-diverse panel rather than twenty
versions of whichever compound the statistic liked. A diverse panel is also
robust to the ranking being uninformative -- that is the point.

What goes into a candidate's priority *within* its class:

  coherence         does the predicted response look like the drug's own target
                    pathway, rather than the generic stress programme that every
                    cytotoxic produces?  This is the input that the ranking
                    statistic throws away, because connectivity weights the
                    signature's extremes, which are tissue-identity genes.
  genotype          does the predicted response track KRAS allele the way the
                    measured adagrasib contrast does?  Measured per compound in
                    the genotype arm; None when that arm has not run.
  stability         does the prediction survive resampling the draws (sign
                    consistency, IQR)?  An unstable prediction is not evidence
                    whatever its value.
  connectivity      the reversal score. Deliberately capped at a small weight,
                    because of the result above. It is an input, not the key.

The cap is enforced, not documented: `CONNECTIVITY_WEIGHT_CAP`. A future
caller cannot quietly turn this back into a top-N list by passing
`{"connectivity": 1.0}` -- `select()` raises.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

# The reversal score may contribute at most this much of the within-class
# priority. Raising it re-introduces the one selection rule this project
# measured to be at chance; see README, "the ranking step does not work".
CONNECTIVITY_WEIGHT_CAP = 0.25

DEFAULT_WEIGHTS = {
    "coherence": 0.40,
    "genotype": 0.25,
    "stability": 0.20,
    "connectivity": 0.15,
}

# Genes that move in almost every compound in this cell line, measured: TOP2A in
# 247-251 of 375 compounds, CYP24A1 in 212-226. A predicted response made mostly
# of these says "something cytotoxic happened", not "this target was hit", and a
# panel built on them is the cytotoxic-dominated hit list oncology screens
# always produce.
def drug_key(name: object) -> str:
    """The key to join two tables on a drug name. Lowercased, whitespace-trimmed.

    EVERY JOIN ON A DRUG NAME MUST GO THROUGH THIS. Three conventions are live
    in this project at once -- the screen writes `PEMIGATINIB`, the Repurposing
    Hub library writes `abacavir`, and the scored benchmark tables write
    `Adagrasib` -- and a plain dict lookup between any two of them silently
    matches nothing. Measured on the real inputs: exact-case overlap between the
    screen output and the Hub library was ZERO against 207 case-insensitive
    matches, so every compound arrived unannotated and the selector returned 2
    candidates instead of 36 while reporting that its caps had bound normally.

    Lowercase rather than uppercase because the Hub is the authority on what a
    drug is called and the Hub is lowercase; the direction does not matter as
    long as there is exactly one function.
    """
    return str(name).strip().lower()


def gene_key(symbol: object) -> str:
    """The key to compare two gene symbols. Uppercased, whitespace-trimmed.

    The opposite convention to `drug_key` on purpose: a gene symbol is written
    in capitals and comparing it in lowercase would collide with English words.
    Note this is a KEY for set membership, not the substring rule --
    `evidence.target_in_text` searches free text and must stay word-boundary and
    case-sensitive, which is a different problem with a different answer.
    """
    return str(symbol).strip().upper()


GENERIC_PROGRAMME = frozenset({
    "TOP2A", "MKI67", "CCNB1", "CDK1", "PLK1", "AURKA", "AURKB", "BIRC5",
    "RRM2", "TYMS", "PCNA", "MCM2", "MCM3", "MCM7", "CENPF", "UBE2C",
    "HIST1H1C", "HSPA5", "DDIT3", "ATF3", "HSPA1A", "JUN", "FOS", "EGR1",
    "CDKN1A", "GDF15", "CYP24A1",
})


@dataclass(frozen=True)
class Candidate:
    """One compound, with everything selection is allowed to look at."""

    name: str
    skeleton: str                    # InChIKey block 1, the scaffold key
    moa: str                         # curated mechanism of action, Hub
    target: str = ""                 # curated protein target, Hub
    connectivity: float = float("nan")
    sign_consistency: float = 0.0    # fraction of draws agreeing in sign
    iqr: float = float("nan")
    scorable: bool = False
    coherence: float = 0.0           # 0..1, see coherence()
    generic_fraction: float = 0.0    # 0..1, share of the generic programme
    genotype_delta: float | None = None   # None when the arm has not run
    evidence_class: str = "C?"


@dataclass
class Selection:
    picked: list[Candidate] = field(default_factory=list)
    reasons: dict[str, str] = field(default_factory=dict)
    rejected: dict[str, str] = field(default_factory=dict)
    # How many selectable compounds each mechanism class had to offer. On a
    # partial library this is what says whether a pick was chosen or merely
    # the only option in its class.
    pool_sizes: dict[str, int] = field(default_factory=dict)

    @property
    def moa_classes(self) -> int:
        return len({c.moa for c in self.picked})

    @property
    def scaffolds(self) -> int:
        return len({c.skeleton for c in self.picked})

    def coverage(self) -> dict[str, float]:
        """How spread the set is. Entropy is over MoA classes, normalised so
        1.0 means every pick is a different class."""
        n = len(self.picked)
        if not n:
            return {"n": 0, "moa_classes": 0, "scaffolds": 0, "moa_entropy": 0.0}
        counts = defaultdict(int)
        for c in self.picked:
            counts[c.moa] += 1
        h = -sum((k / n) * math.log(k / n) for k in counts.values())
        return {
            "n": n,
            "moa_classes": len(counts),
            "scaffolds": self.scaffolds,
            # DEGENERATE, and kept only so nobody recomputes it hopefully:
            # this is 1.00 whenever every pick is a distinct mechanism class,
            # which is almost always, because the library has hundreds of
            # classes and the per-moa cap never binds. It was 1.00 at every
            # screen size from 350 to 2,201 compounds in simulation. It is NOT
            # evidence that the set is diverse -- it cannot be anything else.
            # Report chosen_within_class() instead; that one moves.
            "moa_entropy": h / math.log(n) if n > 1 else 0.0,
        }


def screened_note(n_screened: int, n_library: int,
                  n_scored: int | None = None) -> str:
    """The sentence that has to travel with every candidate set.

    The discovery screen will not finish the whole library before the deadline,
    so a shortlist is in general drawn from a *prefix* of it. The library order
    is shuffled with a recorded seed and read in strides, so any prefix is an
    unbiased random sample -- but "unbiased sample of a third of the library"
    and "the library" are different claims, and only the first one is true.
    This function exists so that the difference cannot be dropped by accident:
    it is written into the output table, the console output and the figure
    caption from one place.
    """
    if n_library <= 0:
        return "screened fraction unknown: no library size recorded"
    frac = n_screened / n_library
    if n_screened >= n_library:
        if n_scored is not None and n_scored < n_screened:
            # Complete is not the same as fully rankable: most approved drugs
            # name too few signature genes to be scored at all, and saying only
            # "complete" invites reading the pool as the library.
            return (f"screened all {n_library} compounds in the library "
                    f"(complete, not a sample), of which {n_scored} were "
                    f"rankable ({n_scored / n_library:.0%}); the rest name too "
                    f"few signature genes to be scored")
        return (f"screened all {n_library} compounds in the library "
                "(complete, not a sample)")
    tail = ("an unbiased random sample: the library order is shuffled with a "
            "recorded seed, so any prefix is a random subset. Mechanism classes "
            "absent from this sample are absent from the sample, not from the "
            "library.")
    if n_scored is not None and n_scored != n_screened:
        # Say both numbers. A shortlist drawn from the scorable subset of a
        # prefix is two steps from the library, and collapsing them reads as
        # though the screen itself were smaller than it was.
        return (f"selected from the {n_scored} rankable compounds among "
                f"{n_screened} screened of {n_library} in the library "
                f"({n_screened / n_library:.0%} screened, "
                f"{n_scored / n_library:.0%} rankable), {tail}")
    return (f"selected from {n_screened} of {n_library} compounds "
            f"({frac:.0%} of the library), {tail}")


def chosen_within_class(sel: "Selection") -> tuple[int, int]:
    """(picks the priority actually chose, total picks).

    The one diversity statistic that is not degenerate. A pick from a class with
    a single candidate was not chosen over anything -- the diversity constraint
    put it there and the coherence/genotype/stability weighting had no say. On a
    partial screen that is most of the shortlist: in simulation at 350 compounds
    screened, 12 of 24 picks came from single-candidate classes, against 17 of
    24 chosen at the full library.

    Quote this, not the entropy. It is the honest answer to "did your scoring do
    anything" at a given sample size.
    """
    chose = sum(1 for p in sel.picked if sel.pool_sizes.get(p.moa, 0) > 1)
    return chose, len(sel.picked)


def funnel(sel: "Selection", n_screened: int,
           n_scored: int | None = None) -> str:
    """Screened -> scorable -> not generic -> picked, with the reasons.

    The pool is much smaller than the screen, and for a reason that is itself a
    result: most approved drugs barely move the signature genes, so they cannot
    be ranked at all. Printing the funnel stops the shortlist from looking like
    a selection from everything screened.
    """
    unscorable = sum(1 for v in sel.rejected.values() if "not scorable" in v)
    generic = sum(1 for v in sel.rejected.values() if "generic" in v)
    pool = sum(sel.pool_sizes.values())
    # `n_screened` is the number of compounds the SCREEN ran, which is not the
    # number of rows this function can see: 04_score.py excludes unscorable
    # compounds before writing its table, so passing len(cands) here produced
    # "418 screened -> 418 scorable (0 move too few signature genes to rank)"
    # for a run that had excluded 582 of 1,000. `n_scored` is what the table
    # holds; the difference between the two is the exclusion, and it is one of
    # this project's results rather than a rounding detail.
    scored = n_scored if n_scored is not None else len(sel.rejected) + pool
    if n_screened > scored:
        head = (f"{n_screened} screened -> {scored} scorable "
                f"({n_screened - scored} move too few signature genes to rank, "
                f"excluded before ranking)")
        if unscorable:
            head += f" -> {scored - unscorable} after {unscorable} more"
    else:
        head = (f"{n_screened} screened -> {n_screened - unscorable} scorable "
                f"({unscorable} move too few signature genes to rank)")
    return (f"{head} -> {pool} after dropping {generic} whose response is "
            f"mostly the generic programme -> {len(sel.picked)} selected")


def selectivity_note(n_picked: int, pool_total: int) -> str:
    """What share of the selectable pool the shortlist actually is.

    This is the caveat that bites on a partial screen, and it is not the same
    one as the screened fraction. The selector fills its 24 slots with 24
    distinct mechanism classes whether it is drawing from 2,200 compounds or
    120 -- the round-robin does not degrade. What degrades is the *meaning*:
    at the full library a 24-compound shortlist is about 2% of what could have
    been picked, and at a few hundred compounds it is a third of it. A set that
    is a third of everything selectable is barely a selection, and saying so is
    cheaper than having a reader work it out.
    """
    if pool_total <= 0:
        return "nothing was selectable"
    share = n_picked / pool_total
    base = (f"{n_picked} selected from {pool_total} selectable compounds "
            f"({share:.0%} of the pool)")
    if share >= 0.20:
        return (base + " -- at this share the shortlist is close to *everything*"
                " that could have been picked, so treat it as a sample of the"
                " selectable pool rather than as a selection from it")
    return base


def thin_classes(sel: "Selection", min_members: int = 2) -> list[str]:
    """Mechanism classes whose pick was the only candidate the class had.

    On a partial library these are the picks most likely to change as more
    compounds finish -- the compound was not chosen over its peers, it had
    none -- so the shortlist says which they are rather than presenting every
    row as an equally considered choice.
    """
    return sorted({c.moa for c in sel.picked
                   if sel.pool_sizes.get(c.moa, 0) < min_members})


def coherence(ranked_genes: list[str], expected_down: set[str],
              expected_up: set[str] = frozenset()) -> float:
    """Does the predicted response look like this drug's own target pathway?

    `ranked_genes` must carry a direction per entry: either `+GENE` / `-GENE`
    tokens from `scoring.signed_tokens`, or `(gene, sign)` pairs. **Do not pass
    `scoring.signed_ranking`**, whose entries are bare names with the direction
    carried by position: every entry then reads as up-regulated and the score is
    silently 0.0 for every compound, which is how this input spent the whole
    project contributing nothing. Returns the fraction of the
    drug's expected genes that appear with the expected direction, which is 0.0
    when the pathway is not mentioned at all and 1.0 when all of it moves the
    right way. Compounds with no curated target get 0.0 and are selected on the
    other inputs, not penalised into oblivion -- see `select`.
    """
    expected = {g: -1 for g in expected_down}
    expected.update({g: +1 for g in expected_up})
    if not expected:
        return 0.0
    hit = 0
    for entry in ranked_genes:
        if isinstance(entry, tuple):
            gene, raw = entry
            sign = -1 if raw < 0 else +1
            gene = str(gene)
        else:
            entry = str(entry)
            if entry[:1] not in "+-":
                raise ValueError(
                    "coherence needs a direction per entry: got the bare gene "
                    f"name {entry!r}. Pass scoring.signed_tokens(ranked) or the "
                    "(gene, sign) pairs, not scoring.signed_ranking, whose "
                    "direction is carried by position."
                )
            sign = -1 if entry.startswith("-") else +1
            gene = entry[1:]
        if expected.get(gene) == sign:
            hit += 1
    return hit / len(expected)


def generic_fraction(ranked_genes: list[str], top: int = 100) -> float:
    """Share of the strongest part of the predicted response that is the
    generic stress/proliferation programme. High means the prediction says
    'something cytotoxic happened' rather than 'this target was hit'."""
    head = [g.lstrip("+-") for g in ranked_genes[:top]]
    if not head:
        return 0.0
    return sum(1 for g in head if g in GENERIC_PROGRAMME) / len(head)


def _stability(c: Candidate) -> float:
    """0..1. Sign consistency, penalised by a wide IQR."""
    s = max(0.0, min(1.0, c.sign_consistency))
    if c.iqr == c.iqr and c.iqr > 0:          # not NaN
        s *= 1.0 / (1.0 + c.iqr)
    return s


def _normalise(values: list[float]) -> list[float]:
    """Min-max to 0..1. A flat column becomes all 0.5, so it cannot decide
    anything -- which is the correct behaviour for an input that carries no
    information in this batch."""
    finite = [v for v in values if v == v]
    if not finite:
        return [0.5] * len(values)
    lo, hi = min(finite), max(finite)
    if hi - lo < 1e-12:
        return [0.5] * len(values)
    return [0.5 if v != v else (v - lo) / (hi - lo) for v in values]


def priority(cands: list[Candidate], weights: dict[str, float] | None = None
             ) -> dict[str, float]:
    """Within-class priority per compound. Not a ranking of the library: this
    orders compounds *inside* a mechanism class, after diversification has
    already decided how many each class may contribute."""
    w = dict(DEFAULT_WEIGHTS if weights is None else weights)
    if w.get("connectivity", 0.0) > CONNECTIVITY_WEIGHT_CAP:
        raise ValueError(
            f"connectivity weight {w['connectivity']} exceeds "
            f"{CONNECTIVITY_WEIGHT_CAP}. Ranking compounds by reversal score is "
            "the selection rule this project measured to be at chance "
            "(r = +0.16 against the same statistic from a real experiment). "
            "If you mean to reproduce that negative result, call the baseline "
            "in 04_score.py, which is kept for exactly that purpose."
        )
    total = sum(w.values()) or 1.0

    # Connectivity enters as reversal *strength*: a candidate reverses the
    # disease signature when the score is negative, so more negative is better.
    conn = _normalise([-c.connectivity for c in cands])
    coh = _normalise([c.coherence for c in cands])
    geno = _normalise([c.genotype_delta if c.genotype_delta is not None
                       else float("nan") for c in cands])
    stab = _normalise([_stability(c) for c in cands])

    out = {}
    for i, c in enumerate(cands):
        score = (w.get("coherence", 0.0) * coh[i]
                 + w.get("genotype", 0.0) * geno[i]
                 + w.get("stability", 0.0) * stab[i]
                 + w.get("connectivity", 0.0) * conn[i])
        # A prediction that is mostly the generic programme is discounted
        # rather than dropped: it may still be a real cytotoxic, but it should
        # not take a slot from a mechanistically specific candidate.
        out[c.name] = (score / total) * (1.0 - 0.5 * c.generic_fraction)
    return out


def select(cands: list[Candidate], n: int = 24, per_moa: int = 2,
           per_scaffold: int = 1, weights: dict[str, float] | None = None,
           max_generic: float = 0.60) -> Selection:
    """Pick `n` compounds spread across mechanism classes and scaffolds.

    Round-robin, not top-N: pass one takes the best candidate from every
    mechanism class, pass two the second-best, and so on, so a class cannot
    occupy the shortlist however good its members look. `per_moa` caps a class
    and `per_scaffold` caps a chemical series, which is what stops four salts
    or four analogues of one drug filling the panel.

    Compounds that cannot be scored, or whose predicted response is mostly the
    generic stress programme, are rejected with a reason rather than ranked
    low, so the shortlist never contains something the pipeline itself could
    not evaluate.
    """
    sel = Selection()
    pool: list[Candidate] = []
    for c in cands:
        if not c.scorable:
            sel.rejected[c.name] = "not scorable: too few signature genes named"
        elif c.generic_fraction > max_generic:
            sel.rejected[c.name] = (
                f"predicted response is {c.generic_fraction:.0%} generic "
                "stress/proliferation programme")
        else:
            pool.append(c)

    if not pool:
        return sel

    prio = priority(pool, weights)
    by_class: dict[str, list[Candidate]] = defaultdict(list)
    for c in pool:
        by_class[c.moa or "unannotated"].append(c)
    for members in by_class.values():
        members.sort(key=lambda c: (-prio[c.name], c.name))

    # Classes are visited in a fixed order -- best member first, then by name --
    # so the result is deterministic and does not depend on dict order.
    sel.pool_sizes = {k: len(v) for k, v in by_class.items()}
    order = sorted(by_class, key=lambda k: (-prio[by_class[k][0].name], k))
    taken_scaffold: dict[str, int] = defaultdict(int)
    taken_class: dict[str, int] = defaultdict(int)

    for depth in range(per_moa):
        for cls in order:
            if len(sel.picked) >= n:
                break
            members = by_class[cls]
            if depth >= len(members) or taken_class[cls] >= per_moa:
                continue
            for c in members[depth:]:
                if taken_scaffold[c.skeleton] >= per_scaffold:
                    sel.rejected.setdefault(
                        c.name, f"scaffold {c.skeleton} already represented")
                    continue
                sel.picked.append(c)
                taken_class[cls] += 1
                taken_scaffold[c.skeleton] += 1
                sel.reasons[c.name] = (
                    f"{cls}, pick {taken_class[cls]} of at most {per_moa}; "
                    f"coherence {c.coherence:.2f}, "
                    f"generic {c.generic_fraction:.0%}, "
                    f"priority {prio[c.name]:.3f}")
                break
        if len(sel.picked) >= n:
            break
    return sel
