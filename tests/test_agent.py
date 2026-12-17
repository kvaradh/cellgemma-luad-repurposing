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

import os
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
    # Stub the BACKEND, not the dispatcher, so the real dispatch logic
    # stays under test everywhere it is exercised.
    E.search_epmc = stub_search
    A.search_literature = stub_search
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
    ok6 = check_one_failure_cannot_end_the_run()
    ok7 = check_late_outage_keeps_earlier_citations()
    ok8 = check_resume_retries_failures()
    ok9 = check_targets_are_opt_in()
    ok10 = check_dossier_labels_target_level_sources()
    ok11 = check_setup_failures_are_not_candidates()
    ok12 = check_health_check_verdicts()
    ok13 = check_retrieval_fallback()

    oks = [ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8, ok9, ok10, ok11, ok12,
           ok13]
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


def check_one_failure_cannot_end_the_run() -> bool:
    """A refused or failed candidate must not discard the whole run.

    This is a regression test for a crash, not a style preference. The
    shortlist pass costs roughly 40 minutes and real money, it is run once at a
    deadline, and it is run over compounds selected for being under-studied.
    claude-opus-5-5 returns a refusal with zero content blocks when the
    retrieved literature is thin, which is what an under-studied compound looks
    like -- so the failure is correlated with exactly the candidates the pass
    exists to examine. With the per-candidate call unguarded and results written
    only after the loop, one refusal threw away every dossier computed before
    it.

    Two things are asserted: the run continues and every candidate gets a row,
    and the failed one is recorded as ERROR rather than as a verdict -- scoring
    a failed search as "no evidence found" is the mistake this project is most
    careful about elsewhere.
    """
    import importlib.util
    import json
    import tempfile

    spec = importlib.util.spec_from_file_location(
        "ev", str(Path(__file__).resolve().parent.parent
                  / "scripts" / "05_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    class Row:
        def __init__(self, drug):
            self.drug, self.label, self.connectivity, self.moa = drug, -1, 0.0, ""

    class Panel:
        def __init__(self, names): self.names = names
        def itertuples(self): return [Row(n) for n in self.names]

    def flaky(llm, drug):
        if drug == "REFUSED":
            raise RuntimeError("refusal: response had zero content blocks")
        return {"verdict": "PLAUSIBLE", "citations": [], "rationale": "x",
                "round": 2, "n_dropped": 1}

    print("\n--- case: one failed candidate cannot end the run ---")
    with tempfile.TemporaryDirectory() as d:
        journal = Path(d) / "evidence.jsonl"
        recs = ev.run_arms({"graph": flaky},
                           Panel(["first", "REFUSED", "third", "fourth"]),
                           lambda _p: "", "connectivity", journal=journal)
        rows = [json.loads(l) for l in journal.read_text().splitlines() if l.strip()]

    ok = True
    if len(recs) != 4:
        print(f"  FAIL: run stopped early, {len(recs)} of 4 candidates"); ok = False
    if [r["verdict"] for r in recs].count("ERROR") != 1:
        print("  FAIL: the failed candidate must be recorded as ERROR"); ok = False
    if recs[1]["verdict"] != "ERROR":
        print("  FAIL: the ERROR must be the candidate that failed"); ok = False
    if ev.VERDICT_SCORE.get("ERROR") is not None:
        print("  FAIL: ERROR must not be a scorable verdict"); ok = False
    if len(rows) != 4:
        print(f"  FAIL: journal holds {len(rows)} rows, not 4 -- an interrupted "
              f"run would lose work"); ok = False
    if ok:
        print("  a refusal costs one candidate, not the run; every row journalled")
    return ok




def check_late_outage_keeps_earlier_citations() -> bool:
    """A retrieval failure in a LATER round must not discard earlier rounds.

    Raising RetrievalFailed out of the retrieve node is right in one case and
    wrong in the other, and the first version of the fix did not distinguish
    them. Round 1 runs a fixed query; rounds 2 and 3 run queries the model
    wrote. So by the time an outage is likely, the state usually already holds
    verified citations -- and letting the exception out of the graph throws all
    of them away and forces the whole candidate to be rerun. That is what
    happened to disulfiram, whose round-3 query timed out after two successful
    rounds.

    Asserted here: a failure after a successful round keeps the citations, runs
    to a verdict, and records `retrieval_failures` so the incomplete search is
    visible rather than silent; a failure with nothing retrieved at all still
    propagates, because there the outage really is the whole result.
    """
    print("\n--- case: a late outage keeps what earlier rounds found ---")
    ok = True
    calls = {"n": 0}

    def fail_after_first(query: str, page_size: int = 10, retries: int = 3):
        calls["n"] += 1
        if calls["n"] == 1:
            return stub_search("aspirin", page_size)
        raise E.RetrievalFailed("read timeout")

    CORPUS.clear()
    CORPUS.update({"aspirin": [
        ("40000001", "Aspirin inhibits growth in lung adenocarcinoma cells"),
    ]})
    orig = A.search_literature
    A.search_literature = fail_after_first
    try:
        # The critic is told to ask for more, so the graph reaches a second
        # round and hits the outage with citations already in hand.
        out = A.run_agent(StubLLM(critique="NEEDS_EVIDENCE"), "aspirin", max_rounds=3)
    except E.RetrievalFailed:
        print("  FAIL: a late outage discarded the earlier rounds"); ok = False
        out = {}
    finally:
        A.search_literature = orig

    if out:
        if not out.get("citations"):
            print("  FAIL: citations from the successful round were lost"); ok = False
        if not out.get("retrieval_failures"):
            print("  FAIL: the failed round was not recorded"); ok = False
        if out.get("verdict") in (None, ""):
            print("  FAIL: no verdict was reached on the evidence in hand"); ok = False

    calls["n"] = 1  # so the very first call fails

    def fail_always(query: str, page_size: int = 10, retries: int = 3):
        raise E.RetrievalFailed("read timeout")

    A.search_literature = fail_always
    try:
        A.run_agent(StubLLM(), "aspirin", max_rounds=3)
        print("  FAIL: an outage with nothing retrieved must fail the candidate")
        ok = False
    except E.RetrievalFailed:
        pass
    finally:
        A.search_literature = orig

    if ok:
        print("  ok: late outage keeps evidence and is recorded; "
              "total outage still fails the candidate")
    return ok


def check_resume_retries_failures() -> bool:
    """What the resume owes, asserted against the script's own code.

    Three regressions have lived in this one block and none of them crashed:
      1. ERROR and REFUSED counted as done, so a failure became permanent --
         a journal holding one ERROR row reported "3 of 3 already done, 0 to
         go" and the only recovery was deleting it and paying again.
      2. Every journalled row was read, so a candidate that errored and was
         then retried successfully was announced as "retrying" while being
         skipped.
      3. A verdict resting on an incomplete search (a retrieval round failed
         outright, which the dossier itself flags in bold) counted as done, so
         a rerun started for exactly those rows spent nothing.

    This calls resolve_journal() rather than restating the rule, so a change to
    the script fails here.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "ev2", str(Path(__file__).resolve().parent.parent
                   / "scripts" / "05_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    print("\n--- case: what the resume owes ---")
    ok = True
    rows = [
        {"drug": "first", "verdict": "PLAUSIBLE", "retrieval_failures": 0},
        {"drug": "second", "verdict": "ERROR"},
        {"drug": "third", "verdict": "REFUSED"},
        {"drug": "fourth", "verdict": "STRONG", "retrieval_failures": 2},
        {"drug": "fifth", "verdict": "WEAK"},
    ]

    r = ev.resolve_journal(rows)
    if r["retrying"] != ["second", "third"]:
        print(f"  FAIL: retrying is {r['retrying']}, not the two failures")
        ok = False
    if r["incomplete"] != ["fourth"]:
        print(f"  FAIL: incomplete is {r['incomplete']}, not ['fourth'] -- a "
              f"verdict resting on a failed retrieval round was not named")
        ok = False
    if r["done"] != {"first", "fourth", "fifth"}:
        print(f"  FAIL: done is {sorted(r['done'])}")
        ok = False
    if "fifth" in r["incomplete"]:
        print("  FAIL: a row with no retrieval_failures key read as incomplete")
        ok = False

    # Opt in: the incomplete searches join the retry set and stop being done.
    r2 = ev.resolve_journal(rows, retry_incomplete=True)
    if r2["retrying"] != ["fourth", "second", "third"]:
        print(f"  FAIL: --retry-incomplete gives {r2['retrying']}")
        ok = False
    if "fourth" in r2["done"]:
        print("  FAIL: --retry-incomplete left the incomplete row counted done")
        ok = False

    # A retried candidate appends a second row. The last one wins, so it is
    # neither announced as retrying nor listed twice in the dossier.
    retried = rows + [{"drug": "second", "verdict": "STRONG",
                       "retrieval_failures": 0}]
    r3 = ev.resolve_journal(retried)
    if r3["retrying"] != ["third"]:
        print(f"  FAIL: a retried candidate is still in {r3['retrying']}")
        ok = False
    if len(r3["last"]) != 5 or r3["last"]["second"]["verdict"] != "STRONG":
        print("  FAIL: the retried row did not replace its failure")
        ok = False

    if ok:
        print("  ok: failures retried, incomplete searches named not hidden, "
              "last row per drug wins")
    return ok


def check_retrieval_fallback() -> bool:
    """A second index, with the distinction that makes it safe.

    Three properties, each of which is a way this could go wrong:
      * an UNREACHABLE first backend falls through to the second;
      * a first backend that ANSWERS wins even with nothing to report, because
        an empty result from a healthy index is a finding about the literature
        and retrying it elsewhere silently concatenates two different corpora
        into one apparent search;
      * every citation records which index produced it, because the delivered
        results came from Europe PMC and a PubMed-served run is a different
        corpus rather than a repeat of the same one.
    """
    from cellgemma_screen import evidence as EV

    print("\n--- case: the retrieval fallback ---")
    ok = True
    orig_e, orig_p = EV.search_epmc, EV.search_pubmed
    try:
        def down(q, page_size=10, retries=4):
            raise EV.RetrievalFailed("503")

        def answers_empty(q, page_size=10, retries=4):
            return []

        def answers(q, page_size=10, retries=3):
            return [EV.Citation(pmid="1", pmcid=None, title="t", year="2024",
                                journal="J", abstract="a", source="pubmed")]

        # Order is pinned here, not inherited: the default order is a
        # measured choice that can change, and these assertions are about the
        # fallthrough rule, not about which index happens to be first.
        EV.set_backends(["europepmc", "pubmed"])
        EV.search_epmc, EV.search_pubmed = down, answers
        got = EV.search_literature("q")
        if len(got) != 1 or got[0].source != "pubmed":
            print("  FAIL: an unreachable first backend did not fall through")
            ok = False

        EV.search_epmc = answers_empty
        if EV.search_literature("q") != []:
            print("  FAIL: an empty answer from a healthy index was retried "
                  "against the second, which concatenates two corpora")
            ok = False

        EV.search_epmc, EV.search_pubmed = down, down
        try:
            EV.search_literature("q")
            print("  FAIL: both backends down did not raise RetrievalFailed")
            ok = False
        except EV.RetrievalFailed as exc:
            if "europepmc" not in str(exc) or "pubmed" not in str(exc):
                print("  FAIL: the failure does not name both backends")
                ok = False

        # Pinning one index has to STOP the fallthrough. Without it, which
        # corpus a run searched is decided by EBI's uptime minute by minute,
        # and a pass started during an outage silently becomes mixed when the
        # service returns. The pin is read at call time, not bound as a
        # default argument, which is the way this regresses.
        EV.search_epmc, EV.search_pubmed = down, answers
        EV.set_backends(["europepmc"])
        try:
            EV.search_literature("q")
            print("  FAIL: a pinned index fell through to the other one")
            ok = False
        except EV.RetrievalFailed:
            pass
        EV.set_backends(["pubmed"])
        got = EV.search_literature("q")
        if len(got) != 1 or got[0].source != "pubmed":
            print("  FAIL: pinning the second index did not use it")
            ok = False
        try:
            EV.set_backends(["scholar"])
            print("  FAIL: an unknown index was accepted")
            ok = False
        except ValueError:
            pass
    finally:
        EV.search_epmc, EV.search_pubmed = orig_e, orig_p
        EV.set_backends(EV.BACKENDS)

    # The parser is the other half: a real efetch payload, shaped as NCBI
    # returns it, must come back as a citation with its source stamped.
    xml = """<PubmedArticleSet><PubmedArticle><MedlineCitation>
      <PMID>12345</PMID><Article><ArticleTitle>Selinexor in lung cancer</ArticleTitle>
      <Abstract><AbstractText Label="BACKGROUND">XPO1 inhibition</AbstractText>
      <AbstractText Label="RESULTS">tumour growth fell</AbstractText></Abstract>
      <Journal><Title>J Thorac Oncol</Title><JournalIssue><PubDate><Year>2024</Year>
      </PubDate></JournalIssue></Journal></Article></MedlineCitation></PubmedArticle>
      </PubmedArticleSet>"""
    c = EV._pubmed_parse(xml)
    if (len(c) != 1 or c[0].pmid != "12345" or c[0].source != "pubmed"
            or "XPO1" not in c[0].abstract or "tumour growth" not in c[0].abstract
            or c[0].year != "2024"):
        print(f"  FAIL: the PubMed parser produced {c}")
        ok = False
    else:
        # The same verification rule, applied to a record from the other index.
        v = EV.verify_citation(c[0], "selinexor")
        if not v.verified or v.basis != "drug":
            print("  FAIL: a PubMed record is not verified by the same rule")
            ok = False

    if ok:
        print("  ok: falls through on an outage, never on an empty answer, "
              "honours a pinned index, and every record names its index")
    return ok


def check_targets_are_opt_in() -> bool:
    """Targets off must reproduce today's behaviour; on must widen it, safely.

    Every committed result in this repository -- the AUROCs, the arm comparison
    -- was produced with no targets supplied, so the default has to stay
    exactly as it was. And the widening has to be done with word-boundary,
    case-aware symbol matching: a plain substring test on "MET" matches
    *metastasis* and on "ACE" matches *surface*, which inflated the measured
    gain by about a tenth before it was fixed. That bug is the one thing that
    would discredit the change, so it is pinned here.
    """
    print("\n--- case: targets are opt-in, and symbols match on boundaries ---")
    ok = True

    def cite(title, abstract=""):
        return E.Citation(pmid="1", pmcid=None, title=title, year="2024",
                          journal="J", abstract=abstract)

    # A paper about the target, in lung biology, that never names the drug.
    target_paper = "EGFR signalling drives lung adenocarcinoma proliferation"

    off = E.verify_citation(cite(target_paper), "erlotinib")
    if off.verified:
        print("  FAIL: with no targets a target-only paper must be dropped")
        ok = False
    if off.reason != "does not mention the drug":
        print(f"  FAIL: unexpected reason {off.reason!r}")
        ok = False

    on = E.verify_citation(cite(target_paper), "erlotinib", ["EGFR", "NR1I2"])
    if not on.verified:
        print("  FAIL: with targets supplied the paper should be kept")
        ok = False
    if on.basis != "target:EGFR":
        print(f"  FAIL: basis should name the target, got {on.basis!r}")
        ok = False

    # A paper that names the drug keeps basis "drug" even with targets on, so
    # the dossier can tell the two apart.
    named = E.verify_citation(
        cite("Erlotinib in lung adenocarcinoma"), "erlotinib", ["EGFR"])
    if not (named.verified and named.basis == "drug"):
        print(f"  FAIL: a drug-level paper must stay drug-level, got "
              f"{named.basis!r}")
        ok = False

    # THE SUBSTRING BUG. None of these name the gene; all contain its letters.
    for text, sym in [
        ("Metastasis in lung adenocarcinoma was measured", "MET"),
        ("Cell surface markers in lung adenocarcinoma", "ACE"),
        ("The method used in lung adenocarcinoma samples", "MET"),
    ]:
        got = E.verify_citation(cite(text), "somedrug", [sym])
        if got.verified:
            print(f"  FAIL: {sym!r} matched inside {text!r}")
            ok = False

    # The real symbol, as it is actually written, must still match.
    real = E.verify_citation(
        cite("MET exon 14 skipping in lung adenocarcinoma"), "somedrug", ["MET"])
    if not real.verified:
        print("  FAIL: a genuine MET paper was not matched")
        ok = False

    # A target paper outside lung biology is still dropped: supplying targets
    # relaxes one of the two conditions, not both.
    offtopic = E.verify_citation(
        cite("EGFR signalling in colorectal cancer"), "erlotinib", ["EGFR"])
    if offtopic.verified:
        print("  FAIL: the lung requirement must still apply")
        ok = False

    if ok:
        print("  ok: off reproduces today, on widens it, short symbols need a "
              "word boundary")
    return ok


def check_dossier_labels_target_level_sources() -> bool:
    """A reader must be able to see which citations are about the drug.

    This is the interpretive cost of supplying targets, and it only counts as
    paid if it reaches the page. A dossier that lists a target-level paper
    beside a drug-level one under one heading would have a reader counting two
    different kinds of evidence as the same thing.
    """
    import importlib.util
    import tempfile

    spec = importlib.util.spec_from_file_location(
        "ev3", str(Path(__file__).resolve().parent.parent
                   / "scripts" / "05_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    print("\n--- case: the dossier labels target-level sources ---")
    ok = True
    rec = {
        "drug": "erlotinib", "verdict": "PLAUSIBLE", "n_citations": 2,
        "n_dropped": 1, "rounds": 2, "rationale": "Something [1].", "moa": "",
        "citations": ["https://pubmed.ncbi.nlm.nih.gov/1/",
                      "https://pubmed.ncbi.nlm.nih.gov/2/"],
        "citation_basis": ["drug", "target:EGFR"],
    }
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dossier.md"
        ev.write_dossier([rec], path)
        text = path.read_text()
    if "mention the compound:" not in text:
        print("  FAIL: drug-level sources are not headed as such")
        ok = False
    if "do **not** mention the compound" not in text:
        print("  FAIL: target-level sources are not marked")
        ok = False
    if "(kept for `EGFR`)" not in text:
        print("  FAIL: the target that kept the paper is not named")
        ok = False

    # The all-target-level case gets its own warning, because then the whole
    # mechanism is an inference from the target.
    rec2 = dict(rec, n_citations=1,
                citations=["https://pubmed.ncbi.nlm.nih.gov/2/"],
                citation_basis=["target:EGFR"])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dossier.md"
        ev.write_dossier([rec2], path)
        text2 = path.read_text()
    if "Every source here is target-level" not in text2:
        print("  FAIL: a dossier with only target-level sources must say so")
        ok = False

    # A record from a run without targets has no basis field at all and must
    # still render, as drug-level.
    rec3 = {k: v for k, v in rec.items() if k != "citation_basis"}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dossier.md"
        ev.write_dossier([rec3], path)
        text3 = path.read_text()
    if "do **not** mention the compound" in text3:
        print("  FAIL: a targets-off record must not be labelled target-level")
        ok = False

    if ok:
        print("  ok: both kinds of source are headed separately and named")
    return ok

def check_setup_failures_are_not_candidates() -> bool:
    """A misconfiguration must stop the run, not become 24 ERROR rows.

    The per-candidate try/except is right for transient faults. It is wrong for
    a missing API key: without the key every candidate fails identically, so
    the broad except turns one mistake into an all-errors dossier and a bill
    for every literature search that ran before each model call. Measured in a
    shell with the key unsourced, which is exactly how the morning pass would
    be run by accident.
    """
    import importlib.util
    import os

    spec = importlib.util.spec_from_file_location(
        "ev4", str(Path(__file__).resolve().parent.parent
                   / "scripts" / "05_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    print("\n--- case: a setup failure stops the run ---")
    ok = True

    saved = os.environ.pop("ANTHROPIC_API_KEY", None)
    try:
        try:
            ev.preflight("claude-opus-5")
            print("  FAIL: preflight passed with no API key")
            ok = False
        except SystemExit as exc:
            if "ANTHROPIC_API_KEY" not in str(exc):
                print(f"  FAIL: unhelpful message: {exc}")
                ok = False
    finally:
        if saved is not None:
            os.environ["ANTHROPIC_API_KEY"] = saved

    class Row:
        def __init__(self, drug):
            self.drug, self.label, self.connectivity, self.moa = drug, -1, 0.0, ""

    class Panel:
        def __init__(self, names): self.names = names
        def itertuples(self): return [Row(n) for n in self.names]

    class AuthenticationError(Exception):
        pass

    def always_auth_error(llm, drug, *a):
        raise AuthenticationError("invalid x-api-key")

    try:
        ev.run_arms({"graph": always_auth_error},
                    Panel(["first", "second", "third"]),
                    lambda _p: "", "connectivity")
        print("  FAIL: an auth failure became an ERROR row instead of stopping")
        ok = False
    except SystemExit as exc:
        if "setup failure" not in str(exc):
            print(f"  FAIL: stopped, but unclear why: {exc}")
            ok = False

    if ok:
        print("  ok: no key fails before the loop; an auth error stops the run")
    return ok


def check_health_check_verdicts() -> bool:
    """The health check must not confuse an outage with an empty result set.

    This regresses a real bug. The first version reported "the control query is
    correctly empty" when the control query had in fact TIMED OUT -- asserting
    the one thing the script exists to establish, from a probe that never
    answered. Distinguishing a dead service from a genuinely silent literature
    is the whole job, so a wrong word there is worse than no check at all.
    """
    print("\ncheck: health check verdicts tell an outage from an empty answer")
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location(
        "pmc_health", os.path.join(here, "scripts", "29_pmc_health.py"))
    hc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hc)
    ok = True

    def fake(probe_results, control, fallback=(False, "PubMed did not answer "
                                                "either")):
        """Replace probe() with a canned sequence: probes then the control.

        The second index is stubbed too. Left live it would reach the network,
        and then a test of the verdict logic would pass or fail on whether
        PubMed happened to be up.
        """
        seq = list(probe_results) + [control]
        it = iter(seq)
        hc.probe = lambda *a, **k: next(it)
        hc.fallback_probe = lambda *a, **k: fallback

    full = {"ok": True, "status": 200, "seconds": 1.0, "n": 8}
    empty = {"ok": True, "status": 200, "seconds": 1.0, "n": 0}
    dead = {"ok": False, "status": 503, "seconds": 1.0, "error": "HTTP 503"}
    n = len(hc.PROBES)

    answered = (True, "PubMed answered the probe with 5 records")
    cases = [
        ("all probes full, control empty", [full] * n, empty, 0, "VERDICT: START"),
        ("all probes dead", [dead] * n, dead, 2, "DO NOT START"),
        ("all probes dead, second index up", [dead] * n, dead, 1,
         "START, DEGRADED", answered),
        ("probes full but control unanswered", [full] * n, dead, 0,
         "control query did not answer"),
        ("service answers everything with nothing", [empty] * n, empty, 2,
         "cannot be empty"),
        ("majority of probes failed", [dead] * (n - 1) + [full], dead, 2,
         "VERDICT: WAIT"),
    ]
    for case in cases:
        name, probes, control, want_status, want_text = case[:5]
        fallback = case[5] if len(case) > 5 else (False, "PubMed did not "
                                                  "answer either")
        fake(probes, control, fallback)
        status, lines = hc.check()
        text = "\n".join(lines)
        if status != want_status:
            print(f"  FAIL: {name}: exit {status}, expected {want_status}")
            ok = False
        if want_text not in text:
            print(f"  FAIL: {name}: verdict does not say {want_text!r}")
            ok = False
        # The specific bug: never claim the control was empty unless it was.
        if not control["ok"] and "correctly empty" in text:
            print(f"  FAIL: {name}: claims the control was empty, but it "
                  f"never answered")
            ok = False

    if ok:
        print("  ok: outage, empty-but-answering and genuine silence are "
              "reported as three different things")
    return ok


if __name__ == "__main__":
    raise SystemExit(main())
