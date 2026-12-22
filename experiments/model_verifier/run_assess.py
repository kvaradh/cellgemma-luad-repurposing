"""Re-run the assessment step on each arm's kept set, to get comparable verdicts.

Three arms, because the first attempt at this changed two things at once and the
result could not be attributed:

  A  keyword     the committed rule: the text names the drug and a lung term.
  B  model       model-judged supports that are about the COMPOUND itself.
  C  model+class B plus supports that are only about the compound's class,
                 target or pathway, each labelled as such in the prompt.

A and B differ only in the relevance test, and their prompts carry no notes, so
the template is byte-identical between them. C differs from B by admitting
class-level records, which is the other half of what the earlier single "model
arm" conflated. Separating them is also how "a class-level paper never carries a
verdict alone" is enforced in code rather than asserted: a compound with no
compound-level support is INSUFFICIENT_EVIDENCE in B by construction.

Opposing records are kept OUT of every prompt and reported separately. Passing
them in was considered and rejected: the committed prompt asks for a "plausible
mechanistic link", and a paper showing a drug class protects tumour cells
satisfies that, which would repeat the failure where a paper arguing against a
drug's use was counted toward it. They are reported per compound, split by
basis, and flagged where they equal or outnumber the supporting records. That
flag is a flag, not a downgrade, because for a drug that genuinely works the
opposing records are often resistance papers.

The stored verdicts from the 20 December run are carried as a reference column
only. They came from a loop whose later rounds planned their queries from what
the keyword verifier kept, so they are not arm A's result.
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

OUT = HERE / "out"
CANDS = Path(os.environ.get("CANDIDATES", REPO / "results" / "full2201" / "candidates.csv"))
IN_RATE, OUT_RATE = 5.0 / 1e6, 25.0 / 1e6
SCORE = {"STRONG": 3, "PLAUSIBLE": 2, "WEAK": 1,
         "INSUFFICIENT_EVIDENCE": 0, "UNPARSEABLE": 0}


def curated() -> dict[str, str]:
    """Target symbol per compound, falling back to its mechanism of action.

    This goes into the prompt's class-level note. The judge's own `strength`
    value must NOT: it would leak a field that exists in one arm only, and
    `evidence_prompt` splits the basis string on ':' so a sentence there
    renders as garbled English.
    """
    out = {}
    for row in csv.DictReader(CANDS.open()):
        t = (row.get("target") or "").replace(";", "|").split("|")[0].strip()
        out[row["drug"].upper()] = t or (row.get("moa") or "its target").strip()
    return out


def parse_verdict(text: str) -> str:
    m = re.search(r"VERDICT:\s*([A-Z_]+)", text)
    return m.group(1) if m else "UNPARSEABLE"


def split_by_judgement(drug: str, records: list[Citation], judged: dict,
                       label: str) -> dict:
    """Partition one compound's records using the stored model judgements."""
    compound, klass, opposing = [], [], []
    for c in records:
        j = judged.get((drug, c.pmid or c.pmcid))
        if j is None or j["stance"] == "irrelevant":
            continue
        if j["stance"] == "opposes":
            opposing.append(j)
            continue
        k = Citation(**{**c.__dict__})
        k.verified = True
        if j["basis"] == "compound":
            k.basis = "drug"
            compound.append(k)
        else:
            k.basis = f"target:{label}"
            klass.append(k)
    return {"compound": compound, "class": klass, "opposing": opposing}


def assess(drug: str, kept: list[Citation], client) -> dict:
    if not kept:
        return {"verdict": "INSUFFICIENT_EVIDENCE", "in": 0, "out": 0,
                "rationale": "(no citations passed verification)"}
    prompt = evidence_prompt(Evidence(drug=drug, citations=kept))
    r = client.messages.create(model=MODEL, max_tokens=2000,
                              messages=[{"role": "user", "content": prompt}])
    u = getattr(r, "usage", None)
    text = first_text(r)
    return {"verdict": parse_verdict(text), "rationale": text,
            "in": getattr(u, "input_tokens", 0) or 0,
            "out": getattr(u, "output_tokens", 0) or 0}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--draw", type=int, default=1,
                    help="draw number; 2 gives the noise floor")
    a = ap.parse_args()

    cache, run = load_cache(), load_run()
    judged = {(r["drug"], r["pmid"] or r["pmcid"]): r
              for r in json.loads((OUT / f"full_{RUBRIC_VERSION}.json").read_text())}
    targets = curated()
    client = make_client()
    drugs = sorted(run)

    jobs = []
    for drug in drugs:
        records = records_for(drug, cache, run)
        checked = keyword_arm(drug, records, run)
        assert_identical(drug, checked, run)
        parts = split_by_judgement(drug, records, judged,
                                   targets.get(drug, "its target"))
        jobs.append((drug, [c for c in checked if c.verified], parts))

    rows: list[dict] = [None] * len(jobs)      # type: ignore[list-item]

    def one(i):
        drug, kw_kept, parts = jobs[i]
        A = assess(drug, kw_kept, client)
        B = assess(drug, parts["compound"], client)
        C = assess(drug, parts["compound"] + parts["class"], client)
        opp = parts["opposing"]
        rows[i] = {
            "drug": drug,
            "stored_verdict": run[drug]["verdict"],
            "A_keyword_n": len(kw_kept), "A_keyword_verdict": A["verdict"],
            "B_compound_n": len(parts["compound"]), "B_verdict": B["verdict"],
            "C_plus_class_n": len(parts["compound"]) + len(parts["class"]),
            "C_verdict": C["verdict"],
            "opposing_n": len(opp),
            "opposing_compound": sum(1 for j in opp if j["basis"] == "compound"),
            "opposing_outweighs": len(opp) >= max(1, len(parts["compound"])
                                                  + len(parts["class"])),
            "A_rationale": A["rationale"], "B_rationale": B["rationale"],
            "C_rationale": C["rationale"],
            "in_tokens": A["in"] + B["in"] + C["in"],
            "out_tokens": A["out"] + B["out"] + C["out"],
        }
        print(f"  {drug:<22} A {A['verdict']:<21} B {B['verdict']:<21} "
              f"C {C['verdict']:<21} (n {len(kw_kept)}/"
              f"{len(parts['compound'])}/{rows[i]['C_plus_class_n']}, "
              f"{len(opp)} opposing)", flush=True)

    print(f"draw {a.draw}: {len(jobs)} compounds x 3 arms, same prompt and model",
          flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        list(pool.map(one, range(len(jobs))))

    suffix = "" if a.draw == 1 else f"_draw{a.draw}"
    (OUT / f"assess_arms{suffix}.json").write_text(json.dumps(rows, indent=2))
    tin = sum(r["in_tokens"] for r in rows)
    tout = sum(r["out_tokens"] for r in rows)
    cost = tin * IN_RATE + tout * OUT_RATE
    for k, lab in [("A_keyword_verdict", "A keyword      "),
                   ("B_verdict", "B compound only"),
                   ("C_verdict", "C plus class   "),
                   ("stored_verdict", "stored (ref)   ")]:
        c = Counter(r[k] for r in rows)
        print(f"{lab}: " + "  ".join(
            f"{v[0]}{v[1:].lower()}={c[v]}" for v in
            ["STRONG", "PLAUSIBLE", "WEAK", "INSUFFICIENT_EVIDENCE"]))
    print(f"cost: ${cost:.2f}")
    (OUT / f"assess_usage{suffix}.json").write_text(json.dumps(
        {"input_tokens": tin, "output_tokens": tout, "cost_usd": round(cost, 2)},
        indent=2))


if __name__ == "__main__":
    main()
