"""Does a record answer the question the screen asks, regardless of its stance.

The screen asks whether a compound perturbs an ESTABLISHED lung adenocarcinoma
toward a healthier state. A record can be genuinely about the compound and
genuinely about lung cancer and still measure something else entirely.

This classifier is deliberately STANCE-BLIND and is applied to supporting and
opposing records alike. The first version of this analysis dropped only
population risk studies, which were found by looking at what carried the single
veto, and dropping evidence from one side only can manufacture a veto just as
easily as it can remove one. Every category below names something a study can
measure that is not tumour response to the compound.

The regexes are a first pass to find candidates for reading, not the finding.
Every record they flag is read by hand before it is counted. Note the earlier
scan in this project used patterns ending in \\b after a word stem, so `prognos`
never matched `prognosis` and `epidemiolog` never matched `epidemiology`; the
stems here are left unanchored on the right for that reason.
"""

from __future__ import annotations
import re

CATEGORIES = {
    # measures who develops cancer, not what a drug does to one that exists
    "population_risk": r"(?<![a-z])(risk of|incidence|mendelian random|prospective cohort|case-control|epidemiolog|consumption and)",
    # measures whether a marker tracks outcome; tests no drug
    "prognostic_marker": r"(?<![a-z])(prognos|predictor of recurrence|biomarker of poor|expression and its association|clinicopathologic)",
    # measures drug exposure, not drug effect
    "pharmacokinetics": r"(?<![a-z])(pharmacokinetic|plasma concentration|bioavailab|effect of food|population pk)",
    # measures an assay, not a treatment
    "diagnostic_assay": r"(?<![a-z])(companion diagnostic|detection of|liquid biopsy|clinical validation of tissue)",
    # measures harm, not antitumour activity
    "safety_only": r"(?<![a-z])(adverse event|neurotoxicit|pharmacovigilance|faers|safety signal|organizing pneumonia|hepatotox)",
    # measures a supportive-care endpoint, not the tumour
    "supportive_care": r"(?<![a-z])(fatigue|muscle loss|anxiety and depress|quality of life|antiemetic|cachexia)",
}
_RX = {k: re.compile(v, re.I) for k, v in CATEGORIES.items()}


def candidate_categories(title: str, quote: str = "") -> list[str]:
    """Categories whose pattern appears in a record's title or quoted span."""
    text = f"{title} {quote}"
    return [k for k, rx in _RX.items() if rx.search(text)]
