"""Model-judged relevance: does this paper actually bear on the hypothesis?

The committed verifier keeps a record when the text names the compound and names
a lung term. That is a test of topicality, not of support, and the two come
apart: a paper can name both and still be about the compound used as a
laboratory reagent, about a different disease entirely, or arguing that the
compound should NOT be used. This asks a model the question the keyword rule
cannot ask, one record at a time.

Three rules keep the judgement honest.

1. **Blind.** The prompt carries the compound, the cancer and one record. It does
   NOT carry the keyword rule's decision, the verdict tonight's run reached, or
   the other records for the same compound. A judge shown "the keyword rule kept
   this" is being asked a different and much easier question.

2. **Quoted span.** The model must return a verbatim span from the text it was
   shown, and the span is checked as a real substring here. A judge drawing on
   what it remembers of a paper, rather than reading the abstract in front of
   it, is the failure this is built to catch, and an unquotable reason is the
   signature of it.

3. **Stance separate from basis.** Whether a paper supports the hypothesis and
   whether it is about the compound at all are different questions. Collapsing
   them is what lets target-level and class-level papers be counted as evidence
   about a compound.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CELLGEMMA_REPO", HERE.parent.parent))
sys.path.insert(0, str(REPO))
from cellgemma_screen.evidence import Citation, first_text  # noqa: E402

MODEL = "claude-opus-5"
DISEASE = "lung adenocarcinoma"

STANCES = {"supports", "opposes", "irrelevant"}
BASES = {"compound", "class_or_target", "neither"}
# Ordered weakest to strongest. A docking hit and a cell experiment both read as
# "supports" without this, which is the one error the pilot's hand-audit
# comparison turned up: PMID 28477056 is a virtual screen naming the compound as
# an ALK hit, and the stance field alone cannot say so.
STRENGTHS = ["none", "computational", "in_vitro", "in_vivo", "clinical"]

# Bumped whenever the rubric text changes. Judgements are keyed on it so a later
# stage can reuse them only where the question asked was the same question.
RUBRIC_VERSION = "v2-strength"

# The rubric is written generically on purpose. The compounds whose failure
# modes motivated it are not named here and no worked example is given, because
# a judge handed the answer for the compound it is about to be asked about is
# not being tested on anything.
PROMPT = """You are screening literature for a drug repurposing study.

HYPOTHESIS UNDER TEST: {drug} is worth testing as a treatment for {disease}.

One retrieved record follows. Decide what it does to that hypothesis, reading \
only what is printed here. Do not use anything you recall about this paper \
beyond this text.

--- RECORD ---
TITLE: {title}
{abstract_block}
--- END RECORD ---

Answer with a JSON object and nothing else:

{{"stance": "...", "basis": "...", "strength": "...", "reason": "...", "quote": "..."}}

stance, what the record does to the hypothesis:
  "supports"    it gives some reason to expect {drug} would act against \
{disease}, whether direct evidence in that cancer or a mechanism that would \
plausibly carry over.
  "opposes"     it gives some reason to expect {drug} would NOT help, or would \
do harm: no activity found, resistance, tumour-promoting or carcinogenic \
effects, or an argument against its use. A paper arguing against the compound \
is NOT support for it.
  "irrelevant"  it does not bear on the hypothesis either way. This includes a \
record about the compound in an unrelated disease with nothing said that \
carries over to cancer, a record where the compound appears only as a \
laboratory reagent, selection marker or culture additive rather than as \
something whose effect is being studied, and a record that merely shares a \
word with the query.

basis, what the record is actually about:
  "compound"         it studies {drug} itself.
  "class_or_target"  it studies only the target, pathway or drug class, not \
this compound. Say this even when the biology is directly about {disease}.
  "neither"          it studies neither.

strength, what KIND of evidence the record offers for the stance you gave. This is about the weight of the work, not about whether you agree with it:
  "clinical"       human data: a trial, a treated patient series, or a cohort.
  "in_vivo"        animal experiments, xenografts or other whole-organism work.
  "in_vitro"       cell or biochemical experiments actually performed.
  "computational"  prediction only: docking, virtual screening, a pharmacophore or signature model, with no wet experiment supporting the claim.
  "none"           no experimental claim bearing on the hypothesis, as in a review, a commentary, or a record you called irrelevant.
Judge the evidence the record offers for THIS hypothesis. If a paper runs cell experiments on something else and only predicts something about this compound, the strength for this compound is "computational".

reason: one sentence, plain prose, saying why.

quote: a span copied VERBATIM from the title or abstract above that a reader \
can check your reason against. Copy the characters exactly. If nothing in the \
text bears on the question, use the empty string "".
"""

NO_ABSTRACT = ("ABSTRACT: (none; this record has a title only, so judge on the "
               "title alone and say so in your reason)")


@dataclass
class Judgement:
    pmid: str | None
    pmcid: str | None
    url: str
    title: str
    year: str
    journal: str
    has_abstract: bool
    keyword_kept: bool          # what the committed rule did, recorded AFTER the call
    keyword_reason: str
    stance: str = ""
    basis: str = ""
    strength: str = ""
    rubric: str = RUBRIC_VERSION
    reason: str = ""
    quote: str = ""
    quote_status: str = ""      # verified | empty_by_rubric | NOT_IN_TEXT
    error: str = ""
    in_tokens: int = 0
    out_tokens: int = 0


def build_prompt(c: Citation, drug: str, disease: str = DISEASE) -> str:
    abstract = c.abstract.strip()
    block = f"ABSTRACT: {abstract}" if abstract else NO_ABSTRACT
    return PROMPT.format(drug=drug.upper(), disease=disease,
                         title=c.title, abstract_block=block)


def _norm(s: str) -> str:
    """Whitespace-insensitive for the substring check.

    Line wrapping is the only difference allowed. Nothing else is normalised:
    letting case or punctuation slide would defeat the point of asking for a
    verbatim span.
    """
    return re.sub(r"\s+", " ", s).strip()


def check_quote(quote: str, c: Citation) -> str:
    """Three outcomes, not two.

    An empty quote is what the rubric ASKS for when nothing in the record bears
    on the question, so scoring it as a failed check raises a false alarm
    against the model on exactly the records it handled correctly. Only a
    non-empty span that is absent from the text is a real integrity failure.
    """
    if not quote.strip():
        return "empty_by_rubric"
    if _norm(quote) in _norm(f"{c.title} {c.abstract}"):
        return "verified"
    return "NOT_IN_TEXT"


def parse(text: str) -> dict:
    """Pull the JSON object out of the reply, tolerating a fenced block."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON object in reply: {text[:200]!r}")
    obj = json.loads(m.group(0))
    for k in ("stance", "basis", "strength", "reason", "quote"):
        if k not in obj:
            raise ValueError(f"reply is missing {k!r}: {text[:200]!r}")
    if obj["stance"] not in STANCES:
        raise ValueError(f"stance {obj['stance']!r} is not one of {sorted(STANCES)}")
    if obj["basis"] not in BASES:
        raise ValueError(f"basis {obj['basis']!r} is not one of {sorted(BASES)}")
    if obj["strength"] not in STRENGTHS:
        raise ValueError(f"strength {obj['strength']!r} is not one of {STRENGTHS}")
    return obj


def judge_one(c: Citation, drug: str, client, model: str = MODEL,
              retries: int = 3) -> Judgement:
    j = Judgement(
        pmid=c.pmid, pmcid=c.pmcid, url=c.url, title=c.title, year=c.year,
        journal=c.journal, has_abstract=bool(c.abstract.strip()),
        keyword_kept=c.verified, keyword_reason=c.reason,
    )
    prompt = build_prompt(c, drug)
    last = ""
    for attempt in range(retries):
        try:
            r = client.messages.create(
                model=model, max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )
            u = getattr(r, "usage", None)
            if u:
                j.in_tokens += getattr(u, "input_tokens", 0) or 0
                j.out_tokens += getattr(u, "output_tokens", 0) or 0
            if getattr(r, "stop_reason", None) == "refusal":
                j.error = "refusal"
                return j
            obj = parse(first_text(r))
            j.stance, j.basis = obj["stance"], obj["basis"]
            j.strength = obj["strength"]
            j.reason, j.quote = obj["reason"].strip(), obj["quote"]
            j.quote_status = check_quote(j.quote, c)
            return j
        except Exception as exc:                      # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
    j.error = last
    return j


def make_client():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit(
            "ANTHROPIC_API_KEY is not set. Run:\n  source ~/.cellgemma.env\n"
            "This pass runs on the laptop; the API is blocked from the cluster.")
    from anthropic import Anthropic
    return Anthropic(api_key=key)
