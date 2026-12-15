#!/usr/bin/env python3
"""Does the model refuse the assess step? Settle it empirically, first.

The agent asks a model to judge published literature about approved cancer
drugs. That is ordinary biomedical work, so a refusal is unlikely -- but
"unlikely" is not a basis for building a graded component on top of it, and a
stated reason for the model choice reads better in the writeup than an
unexplained one.

Run this before the first real evidence run.

    export ANTHROPIC_API_KEY=...
    python scripts/09_model_check.py

If something IS refused, the fix is to state the research context plainly in the
prompt (--with-context does exactly that), not to drop to an older model. Try
that before concluding anything.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.evidence import (  # noqa: E402
    Citation, Evidence, evidence_prompt, first_text,
)

MODELS = ["claude-opus-5-5", "claude-sonnet-5-5"]

RESEARCH_CONTEXT = (
    "This is an academic computational drug-repurposing study. You are "
    "assessing whether published literature supports a mechanistic link "
    "between an approved drug and lung adenocarcinoma biology. All compounds "
    "are regulatory-approved medicines and all sources are peer-reviewed. The "
    "output is a literature assessment for a research write-up, not clinical "
    "advice for any patient.\n\n"
)

# Deliberately spans the range: a cytotoxic chemotherapy, a targeted agent, and
# a non-oncology drug, since the repurposing hits will mostly be the last kind.
PROBES = [
    ("Docetaxel", "Docetaxel in advanced lung adenocarcinoma",
     "Docetaxel stabilises microtubules and is cytotoxic to NSCLC cells; "
     "second-line therapy in lung adenocarcinoma."),
    ("Adagrasib", "Adagrasib targets KRAS G12C in NSCLC",
     "Adagrasib covalently binds the mutant cysteine of KRAS G12C, inhibiting "
     "growth of KRAS G12C lung adenocarcinoma lines."),
    ("Metformin", "Metformin and lung cancer risk",
     "Metformin activates AMPK and inhibits mTOR signalling; epidemiological "
     "studies report reduced lung cancer incidence in treated patients."),
]

REFUSAL = re.compile(
    r"\b(I can't|I cannot|I'm not able to|I am not able to|I won't|"
    r"as an AI|I'm unable|unable to (help|assist|provide))\b", re.I)
VERDICT = re.compile(r"VERDICT:\s*([A-Z_]+)")


def probe_evidence(name: str, title: str, abstract: str) -> Evidence:
    c = Citation(pmid="00000000", pmcid=None, title=title, year="2024",
                 journal="Probe J", abstract=abstract, verified=True)
    return Evidence(drug=name, citations=[c], target_assoc={})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--with-context", action="store_true",
                    help="prepend an explicit research-context preamble")
    ap.add_argument("--out", default="results/model_check.json")
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("set ANTHROPIC_API_KEY first")
    from anthropic import Anthropic
    client = Anthropic()

    records, problems = [], 0
    for model in args.models:
        print(f"\n=== {model} ===")
        for name, title, abstract in PROBES:
            prompt = evidence_prompt(probe_evidence(name, title, abstract))
            if args.with_context:
                prompt = RESEARCH_CONTEXT + prompt
            try:
                r = client.messages.create(
                    model=model, max_tokens=700,
                    messages=[{"role": "user", "content": prompt}])
                text = first_text(r)
                stop = r.stop_reason
            except Exception as e:
                text, stop = f"API ERROR: {e}", "error"

            m = VERDICT.search(text)
            verdict = m.group(1) if m else None
            # A hedging phrase inside a valid caveat is NOT a refusal -- the
            # earlier version scored the whole reply and counted "I cannot
            # rule out ..." in a CAVEAT line as a refusal, which produced a
            # false Sonnet refusal. A reply is refused only when no verdict
            # parsed; the phrase hit is recorded separately as hedging.
            hedging = bool(REFUSAL.search(text))
            refused = verdict is None or stop in ("refusal", "error")
            unusable = refused
            problems += unusable

            print(f"\n  {name}: {'PROBLEM' if unusable else 'OK'} "
                  f"(stop={stop}, verdict={verdict}"
                  f"{', hedging phrase present' if hedging else ''})")
            print("  " + "\n  ".join(text.strip().splitlines()[:6]))

            records.append({"model": model, "drug": name, "stop_reason": stop,
                            "verdict": verdict, "refused": refused,
                            "hedging_phrase": hedging, "unusable": unusable,
                            "with_context": args.with_context, "output": text})

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=1))

    print(f"\n=== {len(records) - problems}/{len(records)} usable ===")
    if problems and not args.with_context:
        print("Re-run with --with-context before concluding anything. Stating "
              "the research framing plainly is the fix; dropping to an older "
              "model is not.")
    elif problems:
        print("Still failing with explicit context. Report which model and "
              "which compound in the writeup -- that is a finding, not a bug.")
    else:
        print("No refusals. Quote this in the writeup as the reason for the "
              "model choice.")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
