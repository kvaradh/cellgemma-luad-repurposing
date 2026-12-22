"""Literature veto: the only way evidence is allowed to affect selection.

There is deliberately NO promote path here, not even one with its weight set to
zero. A dormant path is something a reader has to be told to ignore, and the
reason for leaving it out is measurable rather than stylistic. Of the 10 STRONG
verdicts in this corpus, 8 are approved oncology drugs and 4 are approved for
lung cancer specifically. Published evidence in lung cancer tracks which drugs
are already used in lung cancer, so a term that rewards it would turn a
repurposing screen into a detector of existing lung cancer drugs. `evidence.py`
already holds that trial status must never promote a hit; this is the same rule.

So a compound still earns its place entirely from the model's prediction, and
the literature can only push it down or remove it.

Strength grades how much an OPPOSING record weighs. Supporting records appear
here only to offset opposition, never to raise a score above where the
prediction put it.

Compound-level and class-level opposition are both counted, and that is a
correction to an earlier, too-broad rule of mine. Class-level evidence is
useless for ordering compounds inside a mechanism class, because class-mates
share it. For a veto it is the opposite: evidence that a mechanism is harmful in
this cancer applies to every compound acting through it, so the right effect is
to drop the class. It is discounted, not ignored, because an inference from the
class to the molecule is weaker than evidence about the molecule.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

# How much one record weighs, by the kind of evidence it offers. A prediction is
# not an experiment and a single cell assay is not a clinical finding.
STRENGTH_WEIGHT = {"none": 0.0, "computational": 1.0, "in_vitro": 2.0,
                   "in_vivo": 3.0, "clinical": 4.0}

# An inference from the drug class to this molecule is weaker than evidence
# about the molecule. Not zero: for a class-wide veto it is the whole signal.
CLASS_DISCOUNT = 0.5

# Opposition must both outweigh support AND clear this floor. Without the floor
# a single computational paper vetoes any compound with no literature at all,
# which would punish exactly the under-studied compounds a repurposing screen
# exists to surface.
DEFAULT_FLOOR = 4.0

# Opposition must also exceed support by this ratio, not merely edge past it.
# Without it, literature that is close to balanced counts as a veto: caffeine
# scores 16.0 against 13.5, a 54/46 split, which is well inside the variation
# this pipeline shows between identical runs. A veto removes a candidate
# outright, so it should require the literature to be clearly against rather
# than narrowly against.
DEFAULT_RATIO = 1.5


@dataclass(frozen=True)
class Signal:
    drug: str
    support_compound: float
    oppose_compound: float
    support_class: float
    oppose_class: float

    @property
    def opposition(self) -> float:
        return self.oppose_compound + CLASS_DISCOUNT * self.oppose_class

    @property
    def support(self) -> float:
        return self.support_compound + CLASS_DISCOUNT * self.support_class

    @property
    def has_literature(self) -> bool:
        return bool(self.opposition or self.support)


def vetoed(sig: Signal, floor: float = DEFAULT_FLOOR,
           ratio: float = DEFAULT_RATIO) -> bool:
    """True if published work argues against this compound strongly enough.

    A compound with no retrieved literature is NEVER vetoed. Absence of evidence
    is neutral here, not negative: scoring it as negative would push unstudied
    compounds out, and an unstudied compound is the kind of candidate this screen
    is for.
    """
    if not sig.has_literature:
        return False
    if sig.opposition < floor:
        return False
    if sig.support == 0.0:
        return True
    return sig.opposition / sig.support >= ratio


def apply(priorities: dict[str, float], signals: dict[str, Signal],
          floor: float = DEFAULT_FLOOR, ratio: float = DEFAULT_RATIO
          ) -> tuple[dict[str, float], list[str]]:
    """Remove vetoed compounds from the priority mapping. Nothing is raised.

    Returns the surviving priorities and the names removed. Every surviving
    priority is byte-identical to the one passed in: this function cannot
    increase any compound's score, which is the property that makes it a veto.
    """
    out, removed = {}, []
    for name, p in priorities.items():
        sig = signals.get(name)
        if sig is not None and vetoed(sig, floor, ratio):
            removed.append(name)
        else:
            out[name] = p
    return out, removed


def load_signals(path: str | Path, judgements: list[dict] | None = None
                 ) -> dict[str, Signal]:
    """Strength-weighted signals, from judged records or the summary table.

    Given the raw judgements, weights are summed per record. Given only
    `evidence_signal.csv`, counts are used, which is coarser: prefer the
    judgements where they exist.
    """
    if judgements is not None:
        acc: dict[str, dict[str, float]] = {}
        for r in judgements:
            a = acc.setdefault(r["drug"], {"sc": 0.0, "oc": 0.0,
                                           "sk": 0.0, "ok": 0.0})
            w = STRENGTH_WEIGHT.get(r.get("strength", "none"), 0.0)
            compound = r["basis"] == "compound"
            if r["stance"] == "supports":
                a["sc" if compound else "sk"] += w
            elif r["stance"] == "opposes":
                a["oc" if compound else "ok"] += w
        return {d: Signal(d, v["sc"], v["oc"], v["sk"], v["ok"])
                for d, v in acc.items()}

    out = {}
    for row in csv.DictReader(Path(path).open()):
        out[row["drug"]] = Signal(
            row["drug"],
            float(row["n_support_compound"]), float(row["n_oppose_compound"]),
            float(row["n_support_class"]), float(row["n_oppose_class"]))
    return out


def assert_coherence_is_live(rows: list[dict], column: str = "coherence") -> None:
    """Guard the input `22_select_candidates.py` zeroes silently.

    That script sets coherence and generic_fraction to 0.0 rather than failing
    when `--run-dir` points at the wrong place, and this project has already
    produced a confident result from that dead input once. Call this before
    trusting any table that carries coherence.
    """
    vals = [float(r[column]) for r in rows if r.get(column) not in (None, "")]
    if not vals:
        raise AssertionError(f"no {column} values at all: the table is unusable")
    if all(v == 0.0 for v in vals):
        raise AssertionError(
            f"every {column} is 0.0, which is what a wrong --run-dir produces "
            f"rather than a real measurement")
    if len(set(vals)) == 1:
        raise AssertionError(
            f"{column} is constant at {vals[0]}: a flat column cannot order "
            f"compounds and almost certainly means the rankings were not read")
