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
