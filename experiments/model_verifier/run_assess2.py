"""Assess the enlarged record sets, and probe how much of each abstract is read.

Two knobs, each varied on its own:

  --stage2          include the records the extra planned query returned.
  --abstract-chars  how much of each abstract the assessing step sees.

`evidence_prompt` in the committed library truncates every abstract to 600
characters. That is a parameter, not a model limit, and it is worth probing
because the relevance judge reads whole abstracts while the assessing step reads
the first 600 characters of them, so the two steps are reading different amounts
of the same paper. `build_prompt` below reproduces the committed template
exactly, which `assert_template_matches` checks by string equality at 600 before
any call is made, so the only thing that changes at a higher limit is how much
abstract is in the prompt.
"""

import os
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CELLGEMMA_REPO", HERE.parent.parent))
sys.path.insert(0, str(REPO))

from cellgemma_screen.evidence import Citation, Evidence, evidence_prompt, first_text
from judge import MODEL, RUBRIC_VERSION, make_client
from replay import load_cache, load_run, records_for, keyword_arm, assert_identical
from run_assess import curated, parse_verdict, split_by_judgement

OUT = HERE / "out"
IN_RATE, OUT_RATE = 5.0 / 1e6, 25.0 / 1e6
SCORE = {"STRONG": 3, "PLAUSIBLE": 2, "WEAK": 1,
         "INSUFFICIENT_EVIDENCE": 0, "UNPARSEABLE": 0}


def build_prompt(ev: Evidence, abstract_chars: int) -> str:
    """The committed prompt with the abstract limit made a parameter."""
    if not ev.verified_citations:
        cites = "(no citations passed verification)"
    else:
        cites = "\n".join(
            f"[{i}] {c.title} ({c.journal}, {c.year}) {c.url}"
            + (f"\n    NOTE: this paper does NOT mention {ev.drug}. It was kept "
               f"because it is about the target {c.basis.split(':', 1)[1]} in "
               f"lung biology. It is evidence about the TARGET, not about the "
               f"drug -- do not write a claim about {ev.drug} from it alone."
               if c.basis.startswith("target:") else "")
            + f"\n    {c.abstract[:abstract_chars]}"
            for i, c in enumerate(ev.verified_citations, 1)
        )
    assoc = (
        "\n".join(f"  {t}: Open Targets LUAD association = {s:.3f}"
                  for t, s in ev.target_assoc.items())
        or "  (none retrieved)"
    )
    return f"""You are assessing whether a drug has a plausible mechanistic link to lung adenocarcinoma biology.

Drug: {ev.drug}

Target-disease association scores:
{assoc}

Retrieved literature (these are the ONLY sources you may cite; refer to them by
their bracket number):
{cites}

Answer in this exact form:

VERDICT: one of STRONG / PLAUSIBLE / WEAK / INSUFFICIENT_EVIDENCE
MECHANISM: two sentences at most, each claim followed by its [n] citation.
CAVEAT: the strongest reason this could be wrong.

Rules:
- Cite only the bracket numbers above. Do not cite anything from memory.
- If the retrieved sources do not support a mechanism, answer
  INSUFFICIENT_EVIDENCE. This is a correct and expected answer; a confident
  paragraph about a drug with no real link is a failure, not a success.
- A source marked as not mentioning the drug is evidence about the target only.
  It can support a claim about the target's role in lung adenocarcinoma; it
  cannot by itself support a claim about what this drug does.
"""


def assert_template_matches(samples: list[Evidence]) -> None:
    """At 600 characters this must be the committed prompt, character for character."""
    for ev in samples:
        mine, theirs = build_prompt(ev, 600), evidence_prompt(ev)
        if mine != theirs:
            raise AssertionError(
                f"{ev.drug}: local template differs from the committed one, so "
                f"an abstract-length comparison would also be a template change")


def assess(drug: str, kept: list[Citation], client, chars: int) -> dict:
    if not kept:
        return {"verdict": "INSUFFICIENT_EVIDENCE", "in": 0, "out": 0,
                "rationale": "(no citations passed verification)"}
    prompt = build_prompt(Evidence(drug=drug, citations=kept), chars)
    r = client.messages.create(model=MODEL, max_tokens=2000,
                              messages=[{"role": "user", "content": prompt}])
    u = getattr(r, "usage", None)
    return {"verdict": parse_verdict(first_text(r)), "rationale": first_text(r),
            "in": getattr(u, "input_tokens", 0) or 0,
            "out": getattr(u, "output_tokens", 0) or 0}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--draw", type=int, default=1)
    ap.add_argument("--stage2", action="store_true")
    ap.add_argument("--abstract-chars", type=int, default=600)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()

    cache, run = load_cache(), load_run()
    judged = {(r["drug"], r["pmid"] or r["pmcid"]): r
              for r in json.loads((OUT / f"full_{RUBRIC_VERSION}.json").read_text())}
    extra_by_drug: dict[str, list[Citation]] = {}
    if a.stage2:
        for r in json.loads((OUT / "stage2_new_records.json").read_text()):
            judged[(r["drug"], r["pmid"] or r["pmcid"])] = r
        # Rebuild the Citation objects for the new records from the stage 2 cache.
        s2 = json.loads((HERE / "cache_stage2.json").read_text())
        qs = json.loads((OUT / "stage2_queries.json").read_text())
        for d, info in qs.items():
            got = s2.get(f"8:{info['query']}", [])
            old = {c.pmid or c.pmcid for c in records_for(d, cache, run)}
            extra_by_drug[d] = [Citation(**x) for x in got
                                if (x["pmid"] or x["pmcid"]) not in old]

    targets = curated()
    client = make_client()
    drugs = sorted(run)

    jobs = []
    for drug in drugs:
        base = records_for(drug, cache, run)
        checked = keyword_arm(drug, base, run)
        assert_identical(drug, checked, run)
        kw = [c for c in checked if c.verified]
        allrec = base + extra_by_drug.get(drug, [])
        if a.stage2:                       # keyword rule applied to new records too
            kw = kw + [c for c in keyword_arm(drug, extra_by_drug.get(drug, []), run)
                       if c.verified]
        parts = split_by_judgement(drug, allrec, judged,
                                   targets.get(drug, "its target"))
        jobs.append((drug, kw, parts))

    assert_template_matches([Evidence(drug=d, citations=p["compound"] + p["class"])
                             for d, _, p in jobs[:6]])
    print(f"template check passed: identical to the committed prompt at 600 chars",
          flush=True)

    rows: list[dict] = [None] * len(jobs)      # type: ignore[list-item]

    def one(i):
        drug, kw, parts = jobs[i]
        A = assess(drug, kw, client, a.abstract_chars)
        B = assess(drug, parts["compound"], client, a.abstract_chars)
        C = assess(drug, parts["compound"] + parts["class"], client, a.abstract_chars)
        rows[i] = {
            "drug": drug,
            "A_keyword_n": len(kw), "A_keyword_verdict": A["verdict"],
            "B_compound_n": len(parts["compound"]), "B_verdict": B["verdict"],
            "C_plus_class_n": len(parts["compound"]) + len(parts["class"]),
            "C_verdict": C["verdict"],
            "opposing_n": len(parts["opposing"]),
            "A_rationale": A["rationale"], "B_rationale": B["rationale"],
            "C_rationale": C["rationale"],
            "in_tokens": A["in"] + B["in"] + C["in"],
            "out_tokens": A["out"] + B["out"] + C["out"],
        }
        print(f"  {drug:<22} A {A['verdict']:<21} B {B['verdict']:<21} "
              f"C {C['verdict']:<21} (n {len(kw)}/{len(parts['compound'])}/"
              f"{rows[i]['C_plus_class_n']})", flush=True)

    print(f"draw {a.draw}, stage2={a.stage2}, abstract_chars={a.abstract_chars}",
          flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        list(pool.map(one, range(len(jobs))))

    tag = a.tag or f"s2{int(a.stage2)}_ab{a.abstract_chars}_draw{a.draw}"
    (OUT / f"assess_{tag}.json").write_text(json.dumps(rows, indent=2))
    tin = sum(r["in_tokens"] for r in rows)
    tout = sum(r["out_tokens"] for r in rows)
    cost = tin * IN_RATE + tout * OUT_RATE
    for k, lab in [("A_keyword_verdict", "A keyword      "),
                   ("B_verdict", "B compound only"),
                   ("C_verdict", "C plus class   ")]:
        c = Counter(r[k] for r in rows)
        print(f"{lab}: strong {c['STRONG']:>2}, plausible {c['PLAUSIBLE']:>2}, "
              f"weak {c['WEAK']:>2}, insufficient {c['INSUFFICIENT_EVIDENCE']:>2}")
    print(f"cost: ${cost:.2f}  -> out/assess_{tag}.json")
    (OUT / f"usage_{tag}.json").write_text(json.dumps(
        {"input_tokens": tin, "output_tokens": tout, "cost_usd": round(cost, 2)},
        indent=2))


if __name__ == "__main__":
    main()
