"""One canonicalisation path for every SMILES, whatever its source.

The benchmark library comes from Tahoe's own SMILES; the discovery library comes
from ChEMBL. If the same drug enters the screen twice under two structure
strings it double-counts in the ranking and can look like a reproducible hit.
And the benchmark's seen-vs-unseen split is only meaningful if a screened
compound can be matched to a Tahoe-trained one.

So: compounds are keyed on **InChIKey of the desalted parent**, never on name
and never on a raw SMILES string.

One rule that is easy to get backwards
--------------------------------------
Match on the canonical key, but **prompt with the source's original SMILES**
for the benchmark arm. The benchmark compares predictions against Tahoe's
measurements, so the prompt has to carry the exact string the model was trained
on. Canonicalising the prompt would quietly change the input being compared.
`canonical_record()` keeps both.

Three match classes, because two are not enough
-----------------------------------------------
    seen       full InChIKey is in the training set
    near_seen  skeleton matches (InChIKey block 1) but stereochemistry or
               protonation differs
    unseen     skeleton is absent

`near_seen` exists because a compound whose skeleton the model trained on is
not honestly "unseen chemistry". Counting an enantiomer of a training compound
as unseen would overstate the generalisation result, which is the project's
central claim. Report it as its own row.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")

_UNCHARGER = rdMolStandardize.Uncharger()
_CHOOSER = rdMolStandardize.LargestFragmentChooser()


@dataclass(frozen=True)
class Compound:
    name: str
    source_smiles: str      # verbatim, for prompting the benchmark arm
    canonical_smiles: str   # desalted parent, for reporting
    inchikey: str           # full, the identity key
    skeleton: str           # InChIKey block 1, for near-duplicate detection
    source: str


def canonical_record(name: str, smiles: str, source: str) -> Compound | None:
    """Desalt, neutralise, canonicalise. None if RDKit cannot parse it."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    try:
        mol = _CHOOSER.choose(mol)       # drop counterions and mixtures
        mol = _UNCHARGER.uncharge(mol)   # neutralise where chemically sensible
        mol = rdMolStandardize.Normalize(mol)
    except Exception:
        return None
    key = Chem.MolToInchiKey(mol)
    if not key:
        return None
    return Compound(
        name=name,
        source_smiles=smiles,
        canonical_smiles=Chem.MolToSmiles(mol),
        inchikey=key,
        skeleton=key.split("-")[0],
        source=source,
    )


def classify(cpd: Compound, seen_keys: set[str], seen_skeletons: set[str]) -> str:
    if cpd.inchikey in seen_keys:
        return "seen"
    if cpd.skeleton in seen_skeletons:
        return "near_seen"
    return "unseen"


def reconcile(groups: dict[str, list[Compound]]) -> dict:
    """Merge compound lists from several sources, keyed on InChIKey.

    Returns the merged set plus a report of overlap and of names that disagreed
    on structure before canonicalisation -- the latter are worth eyeballing,
    since a real disagreement means one source has the wrong structure.
    """
    by_key: dict[str, dict[str, Compound]] = {}
    for src, cpds in groups.items():
        for c in cpds:
            by_key.setdefault(c.inchikey, {})[src] = c

    sources = list(groups)
    shared = [k for k, v in by_key.items() if len(v) > 1]

    # Same name, different canonical structure: a genuine data disagreement.
    name_to_keys: dict[str, set[str]] = {}
    for key, per_src in by_key.items():
        for c in per_src.values():
            name_to_keys.setdefault(c.name.strip().lower(), set()).add(key)
    conflicts = {n: sorted(k) for n, k in name_to_keys.items() if len(k) > 1}

    # Prefer the source listed first when the same compound appears twice.
    merged = {k: next(v[s] for s in sources if s in v) for k, v in by_key.items()}

    return {
        "merged": merged,
        "n_unique": len(merged),
        "n_shared": len(shared),
        "per_source": {s: len(c) for s, c in groups.items()},
        "name_conflicts": conflicts,
        "raw_smiles_differed": sum(
            1 for k in shared
            if len({c.source_smiles for c in by_key[k].values()}) > 1
        ),
    }


# --- the three-way evidence split -------------------------------------------
#
# Benchmarking against Tahoe measures how well CellGemma reproduces data it was
# FINE-TUNED ON. That is worth reporting -- failing it would sink everything --
# but it is recall of training data, not accuracy on new chemistry, and it
# cannot support a generalisation claim. LINCS L1000 is also in the fine-tuning
# mix, so neither comparator is independent.
#
# So compounds are reported in three classes, never pooled into one headline
# number:
#
#   A  in Tahoe. Same platform, same cell line, same dose, no bridge.
#      Measures memorisation fidelity. A floor, not a result.
#   B  in LINCS but NOT in Tahoe. Still seen, but on a different platform
#      under different conditions, so reproducing it requires transferring
#      across assay and protocol. This is the most informative category that
#      has any ground truth at all, and the nearest thing to a measurable
#      generalisation result this project can obtain.
#   C  in none of Tahoe, LINCS L1000, SciPlex 3 or EmeraldBay. Genuinely
#      unseen -- and BY CONSTRUCTION no measured ground truth exists, because
#      a compound nobody profiled has nothing to compare against. No
#      correlation can ever be reported for class C. Claims about it rest only
#      on the genotype controls, mechanism coherence and retrospective
#      clinical validation, and must be worded that way.
#
# Class C is the class the project most wants to make a claim about, and it is
# the one with no measurement. Saying so first is a stronger position than
# being asked.

# The authoritative list of what CellGemma was fine-tuned on is not the paper:
# the downloaded weights ship ONE DECODER PER FINE-TUNING DATASET. All thirteen,
# read off the snapshot rather than inferred:
TRAINING_SETS = (
    "dong", "emeraldbay", "hepg2", "jurkat", "k562", "l1000", "norman",
    "parse", "rpe1", "sciplex", "tahoe", "tisch", "vcc",
)

# Of those, only these have been checked for compound overlap so far. Nine have
# not, and a compound profiled in e.g. parse or tisch would be mislabelled
# unseen if class C were defined against the checked subset alone. So class C is
# defined against the WHOLE list, and anything unchecked yields 'C?'.
CHECKED_SETS = ("tahoe", "l1000")

# Some of the thirteen are genetic or cytokine perturbation sets (norman, rpe1,
# vcc, k562 CRISPR, dong and parse cytokine) and may contain no small molecules
# at all. That does not make them safe to omit: "probably no compounds" is a
# guess, and the guess runs in the direction that inflates the headline claim.
# Declare them with an empty pair so the output says 'C?' and the reader knows.


def decoder_sets(decoder_root: "Path | str") -> tuple[str, ...]:
    """Fine-tuning dataset names, read from the decoders in the model snapshot.

    Prefer this to the hardcoded TRAINING_SETS: it is what the weights you are
    actually running were trained with, and it cannot drift from them.
    """
    from pathlib import Path as _P
    root = _P(decoder_root)
    if not root.is_dir():
        raise FileNotFoundError(f"{root} is not a directory of decoders")
    names = tuple(sorted(d.name for d in root.iterdir() if d.is_dir()))
    if not names:
        raise FileNotFoundError(f"no decoder directories under {root}")
    return names


def evidence_class(
    cpd: Compound,
    membership: dict[str, tuple[set[str], set[str]]],
    required: tuple[str, ...] = TRAINING_SETS,
) -> tuple[str, str]:
    """Return (class, why) for one compound.

    ``membership`` maps a fine-tuning dataset name to its (inchikeys,
    skeletons). Every name in ``required`` must be present -- a missing set
    would silently promote compounds into class C, which is the one error that
    inflates the headline claim. Pass an explicitly empty pair to declare one
    unavailable, and the class becomes 'C?' so the gap shows up in the output.

    Pass ``required=decoder_sets(snapshot/"decoders")`` to bind the check to the
    weights in hand rather than to this module's copy of the list.
    """
    missing = [n for n in required if n not in membership]
    if missing:
        raise ValueError(
            f"membership is missing {missing}; pass an empty (set(), set()) to "
            "declare a training set unavailable rather than omitting it")

    if cpd.inchikey in membership["tahoe"][0]:
        return "A", "in Tahoe: same platform, cell line and dose"
    if cpd.inchikey in membership.get("l1000", (set(), set()))[0]:
        return "B", "in L1000 but not Tahoe: seen, different platform"

    hits = [n for n in required if cpd.inchikey in membership[n][0]]
    if hits:
        return "B", f"in {', '.join(hits)} but not Tahoe: seen, different platform"

    near = [n for n in required if cpd.skeleton in membership[n][1]]
    undeclared = [n for n in required if not membership[n][0]]
    if near:
        return "B", f"skeleton seen in {', '.join(near)}; not honestly unseen"
    if undeclared:
        return "C?", (f"absent from the sets that were checked, but "
                      f"{', '.join(undeclared)} was not available, so 'unseen' "
                      f"is an upper bound")
    return "C", "absent from every fine-tuning source: no ground truth exists"


def evidence_split(
    compounds: list[Compound],
    membership: dict[str, tuple[set[str], set[str]]],
    required: tuple[str, ...] = TRAINING_SETS,
) -> dict[str, list[Compound]]:
    """Group a library into A / B / C (and C? where a set was unavailable)."""
    out: dict[str, list[Compound]] = {}
    for c in compounds:
        cls, _ = evidence_class(c, membership, required)
        out.setdefault(cls, []).append(c)
    return out
