"""Scoring: CMap-style connectivity, selectivity, and the feasibility gate.

All of this is deterministic arithmetic over cached rankings. None of it needs a
GPU and none of it needs an LLM. See architecture-review.md section 3: the two
Validator checks that carry the most weight are computed here, not judged.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Signature:
    """A disease signature as two gene sets."""

    up: frozenset[str]
    down: frozenset[str]
    name: str = "disease"

    @classmethod
    def from_lfc(cls, lfc: dict[str, float], k: int = 500, name: str = "disease"):
        """Top and bottom k genes of a signed LFC table.

        k defaults to 500, not the conventional 150. Measured on the L1000
        baseline sweep over resampled TCGA signatures: short signatures are
        unstable -- the hit list moves substantially with which patients built
        the signature -- and 500 was where it settled. The conventional 150
        comes from L1000's 978 landmark genes, which is not the space either
        arm of this project works in.
        """
        ranked = sorted(lfc.items(), key=lambda kv: kv[1])
        return cls(
            up=frozenset(g for g, _ in ranked[-k:]),
            down=frozenset(g for g, _ in ranked[:k]),
            name=name,
        )


def _enrichment(ranked_genes: list[str], gene_set: frozenset[str]) -> float:
    """Weighted Kolmogorov-Smirnov running-sum statistic (GSEA/CMap style).

    ``ranked_genes`` runs from most up-regulated to most down-regulated.
    Returns the signed maximum deviation of the running sum.
    """
    n = len(ranked_genes)
    hits = np.fromiter((g in gene_set for g in ranked_genes), dtype=bool, count=n)
    n_hit = int(hits.sum())
    if n_hit == 0 or n_hit == n:
        return 0.0

    # Weight by rank position so that changes at the extremes count for more.
    weights = np.abs(np.linspace(1.0, -1.0, n))
    hit_w = weights * hits
    running = np.cumsum(hit_w / hit_w.sum() - (~hits) / (n - n_hit))
    i = int(np.argmax(np.abs(running)))
    return float(running[i])


def signed_ranking(ranked: list[tuple[str, int]]) -> list[str]:
    """Convert CellGemma's output into a signed ranking, most-up to most-down.

    CellGemma emits genes in order of |effect| with the direction as a token
    prefix: the first token is the most-changed gene, up or down. The
    connectivity statistic needs the opposite layout -- most UP-regulated at the
    top, most DOWN-regulated at the bottom, with unchanged genes in the middle.

    Feeding emission order straight in is wrong: it puts the strongest
    down-regulated genes at the TOP of the list, right where the weights are
    largest, and the sign of the score becomes meaningless.

        emitted:  +A -B +C -D        (|A| > |B| > |C| > |D|)
        signed:   A  C  ...  D  B
    """
    ups = [g for g, s in ranked if s > 0]
    downs = [g for g, s in ranked if s < 0]
    return ups + list(reversed(downs))


def connectivity(ranked_genes: list[str], sig: Signature) -> float:
    """Negative means the drug opposes the disease signature: a candidate.

    ``ranked_genes`` must be a SIGNED ranking -- use signed_ranking() on raw
    model output.
    """
    return _enrichment(ranked_genes, sig.up) - _enrichment(ranked_genes, sig.down)


def null_distribution(
    ranked_genes: list[str], sig: Signature, n_perm: int = 1000, seed: int = 0
) -> np.ndarray:
    """Permute gene labels on the ranking to build an empirical null."""
    rng = np.random.default_rng(seed)
    genes = np.array(ranked_genes)
    out = np.empty(n_perm)
    for i in range(n_perm):
        out[i] = connectivity(list(rng.permutation(genes)), sig)
    return out


def selectivity(
    scores_by_signature: dict[str, float], target: str
) -> float:
    """How much more a drug reverses the target signature than the others.

    This is Validator check 6 ("is the match just generic cytotoxicity?") as a
    number. A compound that reverses everything scores near zero here however
    strong its raw connectivity. In a cancer indication this filter is the
    method, not a refinement: unfiltered, the top of the list is chemotherapy,
    HDAC inhibitors and proteasome inhibitors every time.
    """
    others = [v for k, v in scores_by_signature.items() if k != target]
    if not others:
        raise ValueError("selectivity needs at least one off-target signature")
    return float(np.mean(others) - scores_by_signature[target])


@dataclass(frozen=True)
class Stability:
    median: float
    iqr: float
    sign_consistency: float   # fraction of resamples with selectivity > 0
    n: int


def stable_selectivity(
    scores_by_resample: list[dict[str, float]], target: str
) -> Stability:
    """Selectivity across resampled disease signatures, not from one pair.

    Selectivity is a DIFFERENCE of two noisy connectivity scores, so it is
    less stable than either of them, and it inherits the sampling noise of the
    patient cohort that built the signature. A single value hides that. Pass
    one score dict per bootstrap resample of the cohort (06_build_signature.py
    --resamples writes them) and read the distribution instead.

    ``sign_consistency`` is the number that decides a hit. A compound whose
    selectivity flips sign depending on which patients were drawn is not
    selective for this disease, however good its median; require a high value
    before a compound is reported, and report the value next to the compound.
    """
    vals = [selectivity(s, target) for s in scores_by_resample]
    vals = [v for v in vals if np.isfinite(v)]
    if not vals:
        return Stability(float("nan"), float("nan"), float("nan"), 0)
    a = np.asarray(vals, dtype=float)
    return Stability(
        median=float(np.median(a)),
        iqr=float(np.percentile(a, 75) - np.percentile(a, 25)),
        sign_consistency=float((a > 0).mean()),
        n=len(vals),
    )


def dose_is_feasible(
    screen_conc_um: float, human_cmax_um: float | None, margin: float = 1.0
) -> bool | None:
    """Validator check 3 as arithmetic. None means Cmax is unknown.

    A hit scored at 10 uM for a drug whose clinical Cmax is 50 nM is not a hit.
    Unknown Cmax is returned as None rather than True so that missing data never
    silently passes the gate.
    """
    if human_cmax_um is None:
        return None
    return screen_conc_um <= human_cmax_um * margin


def aggregate(scores: list[float]) -> dict[str, float]:
    """Summarise the per-sample score distribution for one compound.

    Generation runs at temperature 0.7, so a single draw is not the compound's
    signature. The spread is a first-class output: a strong median with a wide
    IQR has not been predicted, it has been guessed.
    """
    a = np.asarray(scores, dtype=float)
    q1, q3 = np.percentile(a, [25, 75])
    return {
        "median": float(np.median(a)),
        "iqr": float(q3 - q1),
        "n": int(a.size),
    }
