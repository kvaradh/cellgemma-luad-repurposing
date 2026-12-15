#!/usr/bin/env python3
"""Exercise the LangGraph evidence agent with stubbed network and LLM.

No API key and no outbound network. Checks the three behaviours that justify
the graph existing at all:

  1. A drug with good evidence terminates in one round.
  2. A drug whose first query returns nothing LOOPS and reformulates the query,
     which is the adaptive-retrieval claim.
  3. The loop is bounded -- it cannot spin forever on a drug with no evidence.

    python tests/test_agent.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cellgemma_screen import agent as A  # noqa: E402
from cellgemma_screen import evidence as E  # noqa: E402

CORPUS: dict[str, list[tuple[str, str]]] = {}


def stub_search(query: str, page_size: int = 10, retries: int = 3):
    for key, recs in CORPUS.items():
        if key.lower() in query.lower():
            return [
                E.Citation(pmid=f"{abs(hash(t)) % 10**8}", pmcid=None, title=t,
                           year="2024", journal="Test J", abstract=ab)
                for t, ab in recs
            ]
    return []


class StubLLM:
    def __init__(self, verdict="PLAUSIBLE", critique="SUPPORTED", requery="EGFR pathway"):
        self.verdict, self.critique, self.requery = verdict, critique, requery
        self.calls: list[str] = []

    def __call__(self, prompt: str) -> str:
        self.calls.append(prompt)
        if "Write ONE new Europe PMC query" in prompt:
            return self.requery
        if "Check the assessment below" in prompt:
            return f"Reviewed.\n{self.critique}"
        return f"VERDICT: {self.verdict}\nMECHANISM: Something [1].\nCAVEAT: Thin."


def run_case(name, corpus, llm, expect_rounds=None, expect_verdict=None, max_rounds=3):
    CORPUS.clear(); CORPUS.update(corpus)
    E.search_epmc = stub_search
    A.search_epmc = stub_search
    A.gather = lambda d, t=None: E.Evidence(drug=d)
    out = A.run_agent(llm, "TestDrug", targets=["EGFR"], max_rounds=max_rounds)
    ok = True
    if expect_rounds is not None and out.get("round") != expect_rounds:
        print(f"  FAIL {name}: rounds={out.get('round')} expected {expect_rounds}"); ok = False
    if expect_verdict is not None and out.get("verdict") != expect_verdict:
        print(f"  FAIL {name}: verdict={out.get('verdict')} expected {expect_verdict}"); ok = False
    print(f"  {name}: rounds={out.get('round')} verdict={out.get('verdict')} "
          f"kept={sum(1 for c in out.get('citations', []) if c.verified)} "
          f"dropped={out.get('n_dropped')}")
    for step in out.get("trace", []):
        print(f"      {step}")
    return ok, out


def main() -> int:
    good = {"TestDrug": [
        ("TestDrug inhibits growth in lung adenocarcinoma", 
         "TestDrug suppressed proliferation in NSCLC cells via EGFR signalling."),
    ]}
    ok1, _ = run_case("good evidence, one round", good, StubLLM(),
                      expect_rounds=1, expect_verdict="PLAUSIBLE")

    # First query finds nothing; the reformulated query hits the corpus.
    sparse = {"EGFR pathway": [
        ("EGFR pathway activity in lung adenocarcinoma",
         "EGFR signalling drives TestDrug sensitivity in lung adenocarcinoma."),
    ]}
    ok2, out2 = run_case("empty first query -> loops and reformulates", sparse,
                         StubLLM(), expect_rounds=2)
    if len(out2.get("queries", [])) < 2:
        print("  FAIL: agent did not reformulate the query"); ok2 = False

    ok3, out3 = run_case("no evidence anywhere, bounded", {}, StubLLM(),
                         expect_verdict="INSUFFICIENT_EVIDENCE", max_rounds=3)
    if out3.get("round", 0) > 3:
        print("  FAIL: loop not bounded"); ok3 = False

    # Off-topic papers must be dropped by verification, not passed to the model.
    offtopic = {"TestDrug": [("TestDrug in rheumatoid arthritis",
                              "TestDrug reduced joint inflammation.")]}
    _, out4 = run_case("off-topic papers dropped", offtopic, StubLLM(), max_rounds=1)
    ok4 = out4.get("n_dropped", 0) >= 1 and out4.get("verdict") == "INSUFFICIENT_EVIDENCE"
    if not ok4:
        print("  FAIL: off-topic citation was not dropped")

    ok5 = check_dossier()

    oks = [ok1, ok2, ok3, ok4, ok5]
    print("\nAll agent assertions passed." if all(oks) else "\nFAILURES above.")
    return 0 if all(oks) else 1


def check_dossier() -> bool:
    """The shortlist deliverable is the evidence, with the verdict as an
    annotation. Check the dossier says so and carries the citations, because
    the whole point of the --candidates mode is that a reader judges the degree
    from the sources rather than from a STRONG/PLAUSIBLE label."""
    import importlib.util
    import tempfile

    import pandas as pd

    spec = importlib.util.spec_from_file_location(
        "ev", str(Path(__file__).resolve().parent.parent
                  / "scripts" / "05_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    class Cite:
        def __init__(self, url, verified=True):
            self.url, self.verified = url, verified

    panel = pd.DataFrame([{"drug": "loratadine", "moa": "H1 antagonist",
                           "connectivity": -0.4}]).assign(label=-1)

    def stub(_llm, drug):
        return {"verdict": "PLAUSIBLE", "n_dropped": 4, "round": 3,
                "rationale": f"xenograft work for {drug}",
                "citations": [Cite("https://europepmc.org/article/MED/1"),
                              Cite("https://dropped/2", verified=False)],
                "trace": []}

    print("\n--- case: shortlist dossier ---")
    recs = ev.run_arms({"graph": stub}, panel, lambda _p: "", "connectivity")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "dossier.md"
        ev.write_dossier(recs, out)
        text = out.read_text()

    ok = True
    if recs[0]["label"] != -1:
        print("  FAIL: shortlist rows must carry no ground-truth label"); ok = False
    if recs[0]["n_citations"] != 1:
        print("  FAIL: unverified citations must not be counted"); ok = False
    if "annotation, not the finding" not in text:
        print("  FAIL: dossier must say the verdict is not the finding"); ok = False
    if "https://europepmc.org/article/MED/1" not in text:
        print("  FAIL: dossier must carry the verified sources"); ok = False
    if "https://dropped/2" in text:
        print("  FAIL: dossier must not list unverified sources"); ok = False
    if ok:
        print("  dossier leads with the evidence; verdict is an annotation")
    return ok


if __name__ == "__main__":
    raise SystemExit(main())
