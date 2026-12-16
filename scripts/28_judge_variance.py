"""Measure the ASSESSMENT step's run-to-run variance on FIXED evidence.

The loratadine trace showed a label moving, but the loop writes its own queries
each run, so that observation mixes three sources: which papers were retrieved,
how the judge read them, and when the critic chose to stop. This isolates the
middle one. Evidence is gathered ONCE per drug and reused byte-for-byte across
repeats, so the only thing varying is the model's reading of an identical prompt.

Round 1's query is the graph's own deterministic template, so the evidence is
what the pipeline really sees rather than something constructed for this test.

Written and run on a laptop (api.anthropic.com is blocked from the cluster) and
committed as the exact version that produced results/judge_variance.json. It is
numbered 28 rather than 26 only to avoid colliding with 26_rounds_summary.py;
the numbers are stage labels, not a run order. Write-up: docs/judge_variance.md.
"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from cellgemma_screen.evidence import (
    Evidence, RetrievalFailed, enable_query_cache, evidence_prompt,
    search_epmc, verify_citation)

sys.path.insert(0, "scripts")
import importlib.util
spec = importlib.util.spec_from_file_location("ev05", "scripts/05_evidence.py")
ev05 = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev05)

NOTCH = {"INSUFFICIENT_EVIDENCE": 0, "WEAK": 1, "PLAUSIBLE": 2, "STRONG": 3}
REPEATS, MODEL = 3, "claude-opus-5"

drugs = json.loads(Path("judge_drugs.json").read_text())
enable_query_cache("data/epmc_query_cache.json")
out, t0 = [], time.time()

for d in drugs:
    name, stratum = d["name"], d["stratum"]
    # ---- evidence, gathered ONCE -------------------------------------------
    try:
        found = search_epmc(f'"{name}" AND ("lung adenocarcinoma" OR NSCLC OR "lung cancer")',
                            page_size=8)
    except RetrievalFailed as e:
        print(f"  {name:<22} RETRIEVAL FAILED, excluded: {str(e)[:50]}")
        out.append({"drug": name, "stratum": stratum, "status": "retrieval_failed"})
        continue
    cites = [verify_citation(c, name) for c in found]
    ev = Evidence(drug=name, citations=cites, target_assoc={},
                  n_dropped=sum(1 for c in cites if not c.verified))
    n_ver = len(ev.verified_citations)
    if not n_ver:
        # Deterministic branch: no model call at all. Zero variance by
        # construction, which is a fact about the verifier, not the judge.
        print(f"  {name:<22} 0 verified citations -> INSUFFICIENT_EVIDENCE, no model call")
        out.append({"drug": name, "stratum": stratum, "status": "no_model_call",
                    "verdicts": ["INSUFFICIENT_EVIDENCE"] * REPEATS, "n_verified": 0})
        continue

    prompt = evidence_prompt(ev)          # identical string for every repeat
    verdicts = []
    for i in range(REPEATS):
        text = ev05.ask_llm(prompt, MODEL, max_tokens=2000)
        verdicts.append("REFUSED" if text == ev05.REFUSED else ev05.parse_verdict(text)[0])
    spread = (max(NOTCH.get(v, -1) for v in verdicts)
              - min(NOTCH.get(v, -1) for v in verdicts)) if all(
              v in NOTCH for v in verdicts) else None
    print(f"  {name:<22} {stratum:<14} cites={n_ver}  {verdicts}  spread={spread}")
    out.append({"drug": name, "stratum": stratum, "status": "judged",
                "n_verified": n_ver, "verdicts": verdicts, "spread": spread,
                "prompt_chars": len(prompt)})

Path("results/judge_variance.json").write_text(json.dumps(out, indent=1))
print(f"\n  elapsed {time.time()-t0:.0f}s; wrote results/judge_variance.json")
