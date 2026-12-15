"""Metrics for CellGemma-predicted vs L1000-measured rankings.

Kept separate from the scripts so each one is testable on data whose answer is
known by construction. Every function here is deterministic and CPU-only.

The three questions, and why each needs its own metric:

* **Agreement.** Two rankings of the same compounds can correlate well at the
  level of a connectivity score while disagreeing completely about which genes
  moved. Both are measured: ``rank_agreement`` over compound scores, and
  ``profile_agreement`` over the gene ranking of a single compound. A method
  that gets the score right by getting the genes wrong has not predicted
  anything, and only the second metric can tell.
* **Hit overlap.** Correlation over thousands of compounds is dominated by the
  inert middle. Repurposing only ever reads the top, so overlap is measured
  where it is used -- ``topk_overlap`` -- and the two tails are reported
  separately because a method that finds a *different* real hit is not the same
  as one that finds noise.
* **Coverage.** ``coverage`` is the only one of the three that can favour the
  predictive model by construction, so it is reported as a count of compounds
  with no measured profile rather than as a score, and the count is of the
  *screening library*, not of chemical space.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Spearman rho without a scipy dependency at import time."""
    if a.size < 3:
        return float("nan")
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean()
    rb -= rb.mean()
    denom = np.sqrt((ra**2).sum() * (rb**2).sum())
    return float((ra * rb).sum() / denom) if denom else float("nan")


@dataclass
class Agreement:
    n: int
    spearman: float
    kendall: float
    pearson: float


def rank_agreement(
    predicted: dict[str, float], measured: dict[str, float]
) -> Agreement:
    """Do the two methods order the shared compounds the same way?

    Keys are compound names; values are connectivity scores from the *same*
    statistic against the *same* disease signature, so the only thing that
    differs is where the expression estimate came from.
    """
    shared = sorted(set(predicted) & set(measured))
    a = np.array([predicted[k] for k in shared], dtype=float)
    b = np.array([measured[k] for k in shared], dtype=float)
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    if a.size < 3:
        return Agreement(int(a.size), float("nan"), float("nan"), float("nan"))

    from scipy.stats import kendalltau

    tau = kendalltau(a, b).statistic
    pear = float(np.corrcoef(a, b)[0, 1])
    return Agreement(int(a.size), _spearman(a, b), float(tau), pear)


def profile_agreement(
    predicted_ranking: list[str], measured_ranking: list[str]
) -> float:
    """Spearman between two gene rankings of the same compound.

    Both lists run most-up to most-down. Genes absent from either list are
    dropped: CellGemma emits ~2,000 symbols and L1000 reports 12,328, and
    scoring a gene the model never mentioned as "unchanged" would quietly
    reward silence.
    """
    pos_m = {g: i for i, g in enumerate(measured_ranking)}
    shared = [g for g in predicted_ranking if g in pos_m]
    if len(shared) < 10:
        return float("nan")
    a = np.arange(len(shared), dtype=float)
    b = np.array([pos_m[g] for g in shared], dtype=float)
    return _spearman(a, b)


@dataclass
class Overlap:
    k: int
    n_shared: int
    n_both: int
    jaccard: float
    only_predicted: list[str] = field(default_factory=list)
    only_measured: list[str] = field(default_factory=list)


def topk_overlap(
    predicted: dict[str, float], measured: dict[str, float], k: int = 50
) -> Overlap:
    """Overlap of the two top-k hit lists, restricted to shared compounds.

    Restricting matters: a compound L1000 never profiled cannot appear in its
    top k, so an unrestricted comparison would report a coverage difference as a
    disagreement. Coverage is a separate result, measured separately.
    """
    shared = set(predicted) & set(measured)
    # Connectivity is negative for a reverser, so the hits are the smallest.
    pk = sorted(shared, key=lambda c: predicted[c])[:k]
    mk = sorted(shared, key=lambda c: measured[c])[:k]
    both = set(pk) & set(mk)
    union = set(pk) | set(mk)
    return Overlap(
        k=k,
        n_shared=len(shared),
        n_both=len(both),
        jaccard=len(both) / len(union) if union else float("nan"),
        only_predicted=[c for c in pk if c not in both],
        only_measured=[c for c in mk if c not in both],
    )


@dataclass
class Coverage:
    library: int
    measured: int
    predictable: int
    measured_only: int
    predicted_only: int

    @property
    def fraction_measured(self) -> float:
        return self.measured / self.library if self.library else float("nan")


def coverage(
    library: set[str], measured: set[str], predicted: set[str]
) -> Coverage:
    """How much of the screening library each method can score at all.

    ``predicted`` is what CellGemma actually produced, not what it could in
    principle produce: a compound the screen has not run yet is not coverage,
    it is a plan.
    """
    lib_m = library & measured
    lib_p = library & predicted
    return Coverage(
        library=len(library),
        measured=len(lib_m),
        predictable=len(lib_p),
        measured_only=len(lib_m - lib_p),
        predicted_only=len(lib_p - lib_m),
    )


def reproducibility(scores_by_replicate: list[dict[str, float]]) -> float:
    """Ceiling on any agreement number: how well the measurement agrees with itself.

    A Spearman of 0.4 between predicted and measured means something very
    different if measured-vs-measured is 0.9 than if it is 0.45. Without this
    number the agreement results are uninterpretable, so the comparison refuses
    to report one without the other.
    """
    rhos = []
    for i in range(len(scores_by_replicate)):
        for j in range(i + 1, len(scores_by_replicate)):
            a = rank_agreement(scores_by_replicate[i], scores_by_replicate[j])
            if np.isfinite(a.spearman):
                rhos.append(a.spearman)
    return float(np.median(rhos)) if rhos else float("nan")
