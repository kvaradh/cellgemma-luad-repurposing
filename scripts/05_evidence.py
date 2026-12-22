#!/usr/bin/env python3
"""Literature agent: cited rationales for hits, scored against decoys.

Two modes.

  --smoke    exercise Europe PMC and Open Targets, no LLM. Run this first.
  (default)  retrieve evidence for the top hits PLUS matched decoys, shuffled

!! THE --hits PANEL IS CIRCULAR AND MUST NOT BE USED FOR THE HEADLINE NUMBER !!
Labelling the top of 04_score.py's ranking as positives assumes that ranking is
right, and this project MEASURED that it is not: the connectivity statistic
correlates with the same statistic from a real experiment at r = +0.16 and its
top 20 recovers 2 of 20 at chance. So "top hits" are not known positives, and a
high AUROC off this panel would only show the agent reproducing a ranking
nobody can defend. Use a fixed panel with externally defined labels:
assets/evidence_panel.csv, 24 drugs with an approved NSCLC indication against
two decoy strata. The --hits path is kept for the smoke test only.
             and unlabelled, ask the model for a verdict on each, then score
             whether it separated them.

The decoy arm is the point. An LLM will write a plausible lung-cancer mechanism
for almost any molecule, so a well-written rationale is not evidence the hit is
good. Decoys are compounds matched on tier and library but scoring near zero.
If the agent cannot tell them from real hits, its prose proves nothing -- and
that is a reportable result, not a failure to hide.

Runs on CPU and needs outbound network, so run it on a LOGIN node, never inside
the Slurm array. Clinical trial status is deliberately NOT consulted here: it is
held out as the validation signal (see docs/method.md, "The agent layer").
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen import evidence  # noqa: E402
from cellgemma_screen.agent import run_agent, run_single_pass  # noqa: E402
from cellgemma_screen.evidence import (  # noqa: E402
    enable_query_cache, first_text, search_epmc,
)

VERDICT_SCORE = {
    "STRONG": 3, "PLAUSIBLE": 2, "WEAK": 1, "INSUFFICIENT_EVIDENCE": 0,
}


def smoke() -> int:
    print("Europe PMC ...")
    cites = search_epmc('"osimertinib" AND "lung adenocarcinoma"', page_size=3)
    if not cites:
        print("  FAIL: no results (network blocked, or the API shape changed)")
        return 1
    for c in cites:
        print(f"  {c.pmid or c.pmcid}  {c.title[:70]}")

    print("\nOpen Targets ...")
    from cellgemma_screen.evidence import open_targets_association
    score = open_targets_association("ENSG00000146648")  # EGFR
    print(f"  EGFR vs LUAD association: {score}")
    if score is None:
        print("  WARN: Open Targets unreachable or the query shape changed.")
    print("\nSmoke test done.")
    return 0


REFUSED = "__REFUSED__"


# Exception types that mean the run is MISCONFIGURED rather than unlucky. The
# per-candidate try/except exists for transient faults -- a timeout, a refusal,
# an unparseable reply -- and turning one of those into an ERROR row keeps the
# other 23 candidates alive. A missing API key is not that: without the key
# every candidate fails identically, so the broad except turns one mistake into
# 24 ERROR rows, an all-errors dossier, and a bill for every retrieval that ran
# before each model call. Measured in a shell with the key unsourced.
FATAL_SETUP = ("AuthenticationError", "PermissionDeniedError", "NotFoundError",
               "ModuleNotFoundError", "ImportError")


def preflight(model: str) -> None:
    """Fail before the loop on anything that would fail on every candidate.

    Checked here rather than on the first candidate because the first candidate
    has already paid for its literature search by the time the model is called.
    Cheap, offline, and deliberately not a test call: a ping would cost money
    and still not prove the model name is right for the whole run.
    """
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit(
            "ANTHROPIC_API_KEY is not set, so every candidate would fail "
            "identically and the dossier would be all errors. Source the key "
            "first:\n    source ~/.cellgemma.env\n"
            "This pass runs on a laptop; api.anthropic.com is blocked from the "
            "cluster.")
    import importlib.util
    if importlib.util.find_spec("anthropic") is None:
        raise SystemExit("the anthropic package is not installed. "
                         "pip install -r requirements.txt")
    if not model:
        raise SystemExit("--model is empty")


def literature_preflight() -> None:
    """Warn, never block, if Europe PMC is unwell. Costs nothing.

    DELIBERATELY NOT A HARD STOP. A degraded service is still worth running
    against: a failed candidate becomes an ERROR row, the journal keeps every
    row that did succeed, and a rerun pays only for the failures. Refusing to
    start on the night before a deadline would be the wrong trade. What this
    buys is knowing BEFORE forty minutes of the hour have gone.

    scripts/29_pmc_health.py is the same check, standalone, so it can be rerun
    while waiting without touching the pass.
    """
    import subprocess
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        r = subprocess.run(
            [sys.executable, os.path.join(here, "scripts", "29_pmc_health.py"),
             "--quiet"],
            capture_output=True, text=True, timeout=180)
    except Exception as e:                                   # noqa: BLE001
        print(f"literature health check could not run ({type(e).__name__}); "
              f"continuing.\n")
        return
    line = (r.stdout or r.stderr).strip().splitlines()
    line = line[-1] if line else "(no output)"
    print(f"literature service: {line}")
    if r.returncode != 0:
        print("  Running anyway. Failures become ERROR rows and a rerun pays "
              "only for those.")
        print("  Recheck with: python3 scripts/29_pmc_health.py")
    print()


# Token usage, accumulated across every call this process makes. Without it
# the only cost figure available is an estimate from the model's list price
# multiplied by a guess at the round count, which is how a run's cost gets
# reported as a number nobody measured. A refused call still bills its input.
USAGE: dict[str, dict[str, int]] = {}


def record_usage(model: str, usage) -> None:
    """Add one API response's token counts to the running total."""
    if usage is None:
        return
    row = USAGE.setdefault(model, {"calls": 0, "input": 0, "output": 0})
    row["calls"] += 1
    row["input"] += int(getattr(usage, "input_tokens", 0) or 0)
    row["output"] += int(getattr(usage, "output_tokens", 0) or 0)


def report_usage() -> None:
    """Print what the run actually spent, so the cost is measured, not guessed."""
    if not USAGE:
        return
    for model, row in sorted(USAGE.items()):
        print(f"token usage, {model}: {row['calls']} calls, "
              f"{row['input']:,} input + {row['output']:,} output tokens")


def usage_summary() -> dict:
    """The totals, as a plain dict for the summary json."""
    return {m: dict(v) for m, v in USAGE.items()}


def ask_llm(prompt: str, model: str, max_tokens: int = 2000,
            retries: int = 3) -> str:
    """One non-iterative call. Deliberately not a loop -- see the baselines.

    max_tokens is 2000, not 700. Thinking tokens are drawn from the SAME budget,
    and a probe on the real evidence prompt hit the 700 ceiling and was cut off
    mid-answer. That loses the "VERDICT:" line, which parse_verdict then reports
    as UNPARSEABLE -- so a truncated answer and a model with nothing to say
    arrive downstream looking identical.

    RETURNS THE ``REFUSED`` SENTINEL RATHER THAN RAISING. A refusal comes back
    with stop_reason="refusal" and no content blocks at all, so first_text has
    nothing to return. The surrounding try/except would already turn that into
    an ERROR row and keep the run alive; the sentinel exists to say WHICH kind
    of failure it was, because an API that declines to answer and a bug in the
    agent need different responses from whoever reads the log.
    """
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    for attempt in range(retries):
        r = client.messages.create(
            model=model, max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        record_usage(model, getattr(r, "usage", None))
        text = first_text(r)
        if text:
            return text
        if attempt == retries - 1 or getattr(r, "stop_reason", None) == "refusal":
            return REFUSED
    return REFUSED


def hallucinated_brackets(rationale: str, n_supplied: int) -> list[int]:
    """Bracket numbers the model cited that were never supplied to it.

    n_dropped only counts sources the VERIFIER rejected, which are sources that
    existed. It cannot catch a reference to "[7]" when seven were never handed
    over -- the one failure that would put a paper nobody can open into a
    dossier. Zero across all 108 assessments so far; this keeps it checked
    rather than assumed.
    """
    cited = {int(m) for m in re.findall(r"\[(\d{1,2})\]", rationale or "")}
    return sorted(n for n in cited if n < 1 or n > n_supplied)


def parse_verdict(text: str) -> tuple[str, str]:
    m = re.search(r"VERDICT:\s*([A-Z_]+)", text)
    verdict = m.group(1) if m else "UNPARSEABLE"
    return verdict, text


def row_targets(r) -> list[str]:
    """The curated target symbols for one panel row, or an empty list.

    `candidates.csv` carries a `target` column from the Repurposing Hub,
    pipe- or semicolon-separated; the fixed evaluation panel has no such
    column, which is why this returns nothing there rather than failing.
    """
    raw = str(getattr(r, "target", "") or "")
    return [t.strip() for t in raw.replace(";", "|").split("|") if t.strip()]


def run_arms(arms: dict, panel, llm, key: str,
             journal: Path | None = None,
             use_targets: bool = False) -> list[dict]:
    """Run each arm over the panel. Shared by the evaluation and the shortlist
    pass so the two cannot drift into asking the model different things.

    Two properties that exist because this pass costs 40 minutes and is run
    once, at a deadline, over compounds chosen for being under-studied:

    * **One candidate cannot take down the run.** Each call is isolated. A
      refusal, a Europe PMC outage or a parse failure is recorded as a row with
      verdict ERROR and the run continues. Before this, an exception left the
      loop and the results were written after it, so a single bad candidate
      discarded every dossier computed before it.
    * **Rows are journalled as they are produced.** `journal` appends one JSON
      object per line as each candidate finishes, so an interrupted run leaves
      the work it did on disk rather than nothing.

    An ERROR row is deliberately NOT a verdict. It carries verdict_num 0 and is
    excluded from any metric by the caller -- scoring a failed retrieval as
    "no evidence found" is the error this project has been most careful about
    elsewhere, and it would be the same error here.
    """
    records = []
    if journal:
        journal.parent.mkdir(parents=True, exist_ok=True)
    for arm_name, fn in arms.items():
        print(f"\n--- arm: {arm_name} ---")
        for r in panel.itertuples():
            # OFF BY DEFAULT. Every committed result -- the AUROCs, the arm
            # comparison -- was produced with no targets, and passing them
            # widens what the verifier accepts, so turning this on by default
            # would mean the committed results no longer match the code that
            # produced them. The shortlist pass opts in with --use-targets.
            tgts = row_targets(r) if use_targets else []
            try:
                res = fn(llm, r.drug, tgts) if tgts else fn(llm, r.drug)
            except Exception as exc:                      # noqa: BLE001
                # A misconfiguration is not a transient fault. Swallowing an
                # auth failure or a wrong model name would produce 24 identical
                # ERROR rows and spend the retrieval budget doing it, so these
                # abort the run instead of becoming a row.
                if type(exc).__name__ in FATAL_SETUP:
                    raise SystemExit(
                        f"{type(exc).__name__}: {exc}\n"
                        f"This is a setup failure, not a bad candidate: every "
                        f"candidate would fail the same way, so the run is "
                        f"stopping at {r.drug} rather than writing a dossier "
                        f"of errors. Rows already journalled are kept and a "
                        f"rerun will resume from them.") from None
                res = {"verdict": "ERROR", "rationale": f"{type(exc).__name__}: {exc}",
                       "citations": [], "trace": [f"failed: {type(exc).__name__}"]}
                print(f"  {r.drug:<24} ERROR  {type(exc).__name__}: {exc}")
            cites = [c for c in res.get("citations", []) if c.verified]
            verdict = res.get("verdict", "UNPARSEABLE")
            # Told apart from ERROR on purpose: ERROR is something that broke,
            # REFUSED is the API declining a prompt it was given. Both are
            # excluded from every metric, but only one is worth rerunning.
            if REFUSED in (res.get("rationale") or ""):
                verdict = "REFUSED"
                print(f"  {r.drug:<24} REFUSED by the API (no content returned)")
            fabricated = hallucinated_brackets(res.get("rationale", ""), len(cites))
            if fabricated:
                print(f"  {r.drug:<24} WARNING: cited source {fabricated} of "
                      f"{len(cites)} supplied")
            records.append({
                "fabricated_brackets": fabricated,
                "arm": arm_name,
                "drug": r.drug,
                "label": int(getattr(r, "label", -1)),  # kept OUT of every prompt
                "score": float(getattr(r, key, float("nan"))),
                "moa": str(getattr(r, "moa", "")),
                # The decoy stratum, for the evaluation panel. The headline
                # AUROC pools two very different negative sets and the one that
                # means something is positives vs approved-oncology decoys, so
                # it has to survive into the rows.
                "stratum": str(getattr(r, "stratum", "")),
                "verdict": verdict,
                "verdict_num": VERDICT_SCORE.get(verdict, 0),
                "n_citations": len(cites),
                "n_dropped": res.get("n_dropped", 0),
                "rounds": res.get("round", 1),
                # The full query text of every round. The trace truncates each
                # query to 70 characters for readability, which makes a logged
                # run impossible to replay -- and replaying the queries against
                # Europe PMC is free, so that truncation was the only thing
                # standing between us and a no-cost retrieval experiment.
                "queries": res.get("queries", []),
                # Nonzero means a retrieval round failed while earlier rounds
                # had already found citations, so the verdict rests on an
                # INCOMPLETE search. Carried into the row and the dossier
                # because the whole point of raising RetrievalFailed is that a
                # reader can tell a thin search from a thin literature.
                "retrieval_failures": res.get("retrieval_failures", 0),
                # Which test each kept citation passed: "drug" if the paper
                # names the compound, "target:SYMBOL" if it names only the
                # target. A reader counting citations would otherwise be
                # counting two different kinds of evidence.
                # getattr, not c.basis: a stub or an older cached Citation may
                # predate the field, and a dossier is not worth crashing over a
                # provenance label.
                "citation_basis": [getattr(c, "basis", "") or "drug"
                                   for c in cites],
                "targets_supplied": tgts,
                "rationale": res.get("rationale", ""),
                "citations": [c.url for c in cites],
                # Which index served each record. NOT recoverable from the URL:
                # Europe PMC returns pubmed.ncbi.nlm.nih.gov links for anything
                # with a PMID, so a PubMed-served arm cannot be told from a
                # Europe PMC one after the fact. Written per citation so a claim
                # about provenance rests on a recorded field and not on the
                # other index having been down at the time.
                "citation_source": [getattr(c, "source", "") or "unknown"
                                    for c in cites],
                "trace": res.get("trace", []),
            })
            if journal:
                with journal.open("a") as fh:
                    fh.write(json.dumps(records[-1]) + "\n")
            if verdict not in ("ERROR", "REFUSED"):
                print(f"  {r.drug:<24} {verdict:<22} cites={len(cites)} "
                      f"dropped={res.get('n_dropped', 0)} rounds={res.get('round', 1)}")
    failed = [r["drug"] for r in records
              if r["verdict"] in ("ERROR", "REFUSED")]
    if failed:
        print(f"\n{len(failed)} of {len(records)} calls did not produce an "
              f"assessment and are recorded as ERROR or REFUSED, NOT as absence "
              f"of evidence: {', '.join(failed)}. Rerun the pass to pick them "
              f"up -- the journal means only these are paid for again.")
    return records


def write_dossier(records: list[dict], path: Path) -> None:
    """Write the evidence itself, with the verdict as an annotation rather than
    the headline.

    The evaluation found the loop's weakness is *confidence*, not searching:
    it finds the right papers and then over-commits on the label. So the
    shortlist deliverable is the dossier -- what was found, with links -- and
    the verdict is printed beside it for orientation, not in place of it. A
    reader judging the degree from the citations is the intended use.
    """
    lines = ["# Evidence dossier for the selected candidates", "",
             "Produced by the graph loop, not the single pass. On the 54-drug "
             "panel the loop scored worse as a classifier and kept fewer "
             "verified citations (152 against 237); it was used here because a "
             "shortlist asks what else is out there rather than asking for a "
             "label. See the README.", "",
             "**STRONG means strong published literature about this drug in "
             "lung cancer. It does not mean a good bet in this cell line.** A "
             "known lung drug the selector happened to pick will draw STRONG "
             "on its own clinical literature and still say nothing about A549, "
             "and support that rests on a resistance mechanism or a rare "
             "mutation is recorded in the caveat field rather than in the "
             "verdict. Read both.", "",
             "**The verdict label is an annotation, not the finding.** The "
             "evaluation showed the loop's weakness is confidence rather than "
             "search: it surfaces the right papers and then over-commits on the "
             "label. Read the citations and judge the degree yourself.", "",
             "Where a pass was run with `--use-targets`, sources are split into "
             "those that name the compound and those that name only its "
             "curated target. The second group is weaker: it says the target "
             "matters in lung adenocarcinoma, not that this drug does "
             "anything.", ""]
    for rec in sorted(records, key=lambda r: -r["n_citations"]):
        lines += [f"## {rec['drug']}", ""]
        if rec.get("moa"):
            lines.append(f"Mechanism class: {rec['moa']}")
        lines += [f"Verdict (annotation only): **{rec['verdict']}** -- "
                  f"{rec['n_citations']} verified citations, "
                  f"{rec['n_dropped']} rejected by the verifier, "
                  f"{rec['rounds']} retrieval round(s)", ""]
        if rec.get("retrieval_failures"):
            lines += [f"**{rec['retrieval_failures']} retrieval round(s) failed "
                      f"outright**, so this assessment rests on an incomplete "
                      f"search and should be rerun.", ""]
        if rec["rationale"]:
            lines += [rec["rationale"], ""]
        if rec["citations"]:
            # Two kinds of source, told apart on the page. A paper that names
            # only the drug's target is on topic for the mechanism without
            # being evidence about the compound, and a reader counting
            # citations would otherwise be counting two different things.
            basis = rec.get("citation_basis") or ["drug"] * len(rec["citations"])
            drug_level = [u for u, b in zip(rec["citations"], basis)
                          if not str(b).startswith("target:")]
            tgt_level = [(u, str(b).split(":", 1)[1])
                         for u, b in zip(rec["citations"], basis)
                         if str(b).startswith("target:")]
            if drug_level:
                lines.append("Verified sources that mention the compound:")
                lines += [f"- {u}" for u in drug_level]
                lines.append("")
            if tgt_level:
                lines += [
                    "Verified sources about the compound's target, which do "
                    "**not** mention the compound. These are evidence about "
                    "the target's role in lung adenocarcinoma, not about what "
                    "this drug does:", ""]
                lines += [f"- {u} (kept for `{sym}`)" for u, sym in tgt_level]
                lines.append("")
            srcs = {str(x) for x in (rec.get("citation_source") or [])
                    if x and x != "unknown"}
            if len(srcs) > 1:
                lines += [f"**Sources for this candidate came from more than "
                          f"one literature index ({', '.join(sorted(srcs))}), "
                          f"so its evidence is not comparable with a "
                          f"single-index run.**", ""]
            elif srcs and srcs != {"europepmc"}:
                lines += [f"Retrieved from {sorted(srcs)[0]}, which is a "
                          f"different corpus from the Europe PMC run the rest "
                          f"of this project reports.", ""]
            if not drug_level and tgt_level:
                lines += ["**Every source here is target-level.** Nothing "
                          "retrieved mentions this compound by name, so the "
                          "mechanism is an inference from the target rather "
                          "than an observation about the drug.", ""]
        elif rec["verdict"] in ("ERROR", "REFUSED"):
            # Distinct wording on purpose. "Nothing survived verification"
            # says the papers were read and rejected; here the search never
            # completed at all, so there was nothing to verify. Rendering the
            # two identically is the mistake the RetrievalFailed split exists
            # to prevent, and it would reach the reader in exactly this line.
            lines.append(
                "**This candidate was not assessed.** The retrieval or the "
                "model call failed, so nothing here is a finding about the "
                "compound -- it carries no verdict either way, and the pass "
                "should be rerun for it. The error is quoted above.")
        else:
            lines.append("No citation survived verification. That is a "
                         "statement about what this search found, not about "
                         "the compound.")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))


def resolve_journal(journalled: list[dict],
                    retry_incomplete: bool = False) -> dict:
    """Decide, from an append-only journal, what the resume still owes.

    Kept out of main() so the resume can be tested without a model call: this
    logic has regressed twice and neither regression crashed.

    Three states, not two:
      done       -- a verdict from a complete search. Skipped, costs nothing.
      retrying   -- ERROR or REFUSED. NOT finished: counting these as done
                    makes a failure permanent, and the only recovery was
                    deleting the journal and paying for every candidate again.
      incomplete -- a real verdict, but at least one retrieval round failed
                    outright, so the dossier itself says the search was
                    incomplete and should be rerun. Skipped by DEFAULT and
                    named loudly, because redoing one costs a model call;
                    `retry_incomplete` folds them into `retrying`.

    Only the LAST row per drug is read. The journal is append-only, so a
    candidate that errored and was later retried successfully holds both rows;
    reading them all made the pass announce "retrying <drug>" for a drug it had
    already finished and was about to skip.
    """
    last: dict[str, dict] = {}
    for r in journalled:
        last[r["drug"]] = r

    failed = {d for d, r in last.items()
              if r["verdict"] in ("ERROR", "REFUSED")}
    incomplete = sorted(d for d, r in last.items()
                        if d not in failed
                        and int(r.get("retrieval_failures") or 0) > 0)
    retrying = sorted(failed)
    if retry_incomplete:
        retrying = sorted(failed | set(incomplete))
    done = {d for d in last if d not in retrying}
    return {"last": last, "done": done, "retrying": retrying,
            "incomplete": incomplete}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--hits", help="results/hits.csv from 04_score.py")
    ap.add_argument("--n-hits", type=int, default=20)
    ap.add_argument("--n-decoys", type=int, default=20)
    # PINNED to claude-opus-5, NOT -5-5. Reproduced on this exact prompt shape:
    # claude-opus-5-5 returns stop_reason="refusal" with ZERO content blocks when
    # the retrieved literature is thin -- loratadine 2 of 2 attempts, metformin
    # 2 of 2, osimertinib 0 of 7. Thin literature is what a genuine repurposing
    # candidate looks like, so the refusals are biased toward exactly the
    # compounds this pass exists to examine, and scoring them as no-evidence
    # would manufacture separation in the evaluation. Change this only with a
    # refusal check (scripts/09_model_check.py) behind it.
    ap.add_argument("--model", default="claude-opus-5")
    ap.add_argument("--out", default="results/evidence.json")
    ap.add_argument("--index", default="auto",
                    choices=["auto", "europepmc", "pubmed"],
                    help="which literature index to retrieve from. auto tries "
                         "PubMed and falls through to Europe PMC, "
                         "which means a run started during an outage is served "
                         "by PubMed and becomes MIXED the moment Europe PMC "
                         "recovers. Pin one when the corpus has to be the same "
                         "for every candidate, which it does for any comparison "
                         "against the delivered Europe PMC dossier.")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-tokens", type=int, default=2000)
    ap.add_argument("--use-targets", action="store_true",
                    help="let a paper pass verification when it names the "
                         "drug's curated TARGET rather than the drug itself. "
                         "Off by default, and the delivered dossier was "
                         "produced without it; the targets-on arm reported in "
                         "docs/results.md is the run that turns it on. "
                         "Needs a `target` column, which candidates.csv has "
                         "and the evaluation panel does not. Target-level "
                         "citations are labelled as such in the dossier and in "
                         "the prompt the model sees.")
    ap.add_argument("--query-cache", default="data/epmc_query_cache.json",
                    help="shared retrieval cache, keyed on the QUERY. Both "
                         "arms read the same one so neither is handed a "
                         "cheaper search than the other.")
    ap.add_argument("--arm", choices=["graph", "baseline", "both"], default="both",
                    help="both runs the graph AND the single-pass baseline it must beat")
    # The shortlist pass is a different job from the evaluation and uses the
    # graph loop on purpose. See the README: the loop is the worse CLASSIFIER
    # and the better EVIDENCE GATHERER, and gathering is what a shortlist
    # needs. Thin evidence is the right answer often enough to win a
    # classification benchmark, and is exactly the wrong place to stop when
    # the question is "what is there to find about this compound".
    ap.add_argument("--panel",
                    help="assets/evidence_panel.csv: the fixed evaluation "
                         "panel with EXTERNAL labels (approved NSCLC "
                         "indication), which is the only non-circular way to "
                         "score this agent. --hits scores against this "
                         "project's own ranking and is a smoke test.")
    ap.add_argument("--candidates",
                    help="results/candidates.csv from 22_select_candidates.py: "
                         "run the final evidence pass over the selected set. "
                         "Forces the graph arm and writes a dossier.")
    ap.add_argument("--retry-incomplete", action="store_true",
                    help="on resume, also redo candidates whose verdict rests "
                         "on an incomplete search (a retrieval round failed "
                         "outright). Off by default because each one costs a "
                         "model call; without it they are named and skipped.")
    ap.add_argument("--dossier", default="results/dossier.md",
                    help="markdown evidence dossier, written in --candidates "
                         "mode: the citations themselves rather than a label")
    args = ap.parse_args()

    allowed = (evidence.BACKENDS if args.index == "auto" else (args.index,))
    evidence.set_backends(allowed)
    print(f"literature index: {' then '.join(allowed)}"
          + ("" if args.index != "auto"
             else "  (a run that falls through mid-pass is mixed in "
                  "provenance; every citation records its own source)"))

    if args.smoke:
        raise SystemExit(smoke())
    # BEFORE the retrieval cache is opened and before any search runs, because
    # the point is to fail without spending anything.
    preflight(args.model)
    literature_preflight()
    if args.query_cache:
        n_cached = enable_query_cache(args.query_cache)
        print(f"retrieval cache: {args.query_cache} ({n_cached} queries held)")

    given = [n for n, v in (("--panel", args.panel), ("--hits", args.hits),
                            ("--candidates", args.candidates)) if v]
    if len(given) > 1:
        raise SystemExit(
            f"pass one of --panel, --hits or --candidates, not {' and '.join(given)}: "
            f"--panel and --hits are two evaluations and --candidates is the "
            f"shortlist pass")
    if not given:
        raise SystemExit("--panel, --hits or --candidates is required "
                         "(or use --smoke)")

    if args.candidates:
        panel = pd.read_csv(args.candidates).assign(label=-1)
        key = "connectivity"
        print(f"shortlist pass over {len(panel)} selected candidates, graph arm "
              f"only. Labels are -1: there is no ground truth here, this is "
              f"evidence gathering, not classification.\n")
        llm = lambda prompt: ask_llm(  # noqa: E731
            prompt, args.model, max_tokens=args.max_tokens)
        out = Path(args.out)
        journal = out.with_suffix(".jsonl")
        if journal.exists():
            # Resume rather than pay for the same candidates twice. This pass
            # costs money and 40 minutes; a rerun after an interruption should
            # cost only what is left.
            # What counts as done is resolve_journal()'s decision; its
            # docstring says why a failed row is not a finished one.
            journalled = [json.loads(l) for l in journal.read_text().splitlines()
                          if l.strip()]
            resumed = resolve_journal(journalled,
                                      retry_incomplete=args.retry_incomplete)
            done = resumed["done"]
            retrying = resumed["retrying"]
            incomplete = resumed["incomplete"]

            if retrying:
                print(f"retrying {len(retrying)} candidate(s): "
                      f"{', '.join(retrying)}")
            if incomplete and not args.retry_incomplete:
                # Named, not silently skipped. Acting on these costs money, so
                # it is reported here rather than decided here. Measured on the
                # targets-on arm: 28 failed rounds across 17 of 36 candidates,
                # every one journalled with a real verdict -- so a rerun
                # started for exactly those rows used to report "17 already
                # done, 0 to go" and spend nothing.
                print(f"\n{len(incomplete)} journalled candidate(s) have a "
                      f"verdict but at least one retrieval round failed, so "
                      f"their searches are incomplete:\n"
                      f"  {', '.join(incomplete)}\n"
                      f"  They count as DONE and will be skipped. Pass "
                      f"--retry-incomplete to redo them, which costs a model "
                      f"call each.\n")
            if done:
                before = len(panel)
                panel = panel[~panel["drug"].isin(done)].reset_index(drop=True)
                print(f"resuming from {journal}: {len(done)} of {before} already "
                      f"done, {len(panel)} to go")
        if args.use_targets and "target" not in panel.columns:
            raise SystemExit(
                "--use-targets needs a `target` column; "
                f"{args.candidates} has none. 22_select_candidates.py writes "
                "one from the Repurposing Hub library.")
        records = run_arms({"graph": run_agent}, panel, llm, key,
                           journal=journal, use_targets=args.use_targets)
        if journal.exists():
            # Keep the LAST row per drug. The journal is append-only, so a
            # retried candidate has both its old failure and its new result in
            # the file; without this the dossier would list it twice, once as
            # an error and once as an assessment.
            latest: dict[str, dict] = {}
            for line in journal.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    latest[rec["drug"]] = rec
            records = list(latest.values())
        write_dossier(records, Path(args.dossier))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(records, indent=1))
        print(f"\nwrote {out} and {args.dossier}")
        report_usage()
        sources: dict[str, int] = {}
        for rec in records:
            for c in rec.get("citations", []):
                sources[c.get("source") or "unknown"] = sources.get(
                    c.get("source") or "unknown", 0) + 1
        if sources:
            print("citations by index: "
                  + ", ".join(f"{k} {v}" for k, v in sorted(sources.items())))
            if len(sources) > 1:
                print("  THIS DOSSIER IS MIXED IN PROVENANCE. Say so beside "
                      "any comparison against a single-index run.")
        print("No AUROC is reported for this pass, because a shortlist has no "
              "labels to score against. Read the dossier.")
        return

    if args.panel:
        # The external panel. Labels are an approved NSCLC indication, decided
        # before anything ran and written down in the file, so a separation
        # here is not this project grading its own ranking.
        panel = pd.read_csv(args.panel)
        if "name" in panel.columns and "drug" not in panel.columns:
            panel = panel.rename(columns={"name": "drug"})
        for col in ("drug", "label"):
            if col not in panel.columns:
                raise SystemExit(
                    f"{args.panel} has no `{col}` column. The evaluation panel "
                    f"is name,label,stratum,basis -- see "
                    f"assets/evidence_panel.csv.")
        key = "score"
    else:
        df = pd.read_csv(args.hits)
        key = "selectivity" if "selectivity" in df and df["selectivity"].notna().any() else "connectivity"
        df = df.sort_values(key, ascending=(key == "connectivity"))

        hits = df.head(args.n_hits).assign(label=1)

        # Decoys: middle of the distribution, where the method claims nothing.
        mid = len(df) // 2
        half = args.n_decoys // 2
        decoys = df.iloc[max(0, mid - half): mid + (args.n_decoys - half)].assign(label=0)

        panel = pd.concat([hits, decoys]).reset_index(drop=True)

    rng = random.Random(args.seed)
    order = list(range(len(panel)))
    rng.shuffle(order)
    panel = panel.iloc[order].reset_index(drop=True)
    print(f"blinded panel: {int(panel.label.sum())} hits + "
          f"{int((1 - panel.label).sum())} decoys, shuffled\n")

    llm = lambda prompt: ask_llm(  # noqa: E731
        prompt, args.model, max_tokens=args.max_tokens)

    arms = {"graph": run_agent} if args.arm == "graph" else (
        {"single_pass": run_single_pass} if args.arm == "baseline"
        else {"graph": run_agent, "single_pass": run_single_pass})

    # The evaluation never passes targets, whatever the flag says: its panel has
    # no target column, and the committed AUROCs were measured without them.
    records = run_arms(arms, panel, llm, key)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=1))

    res = pd.DataFrame(records)
    summary = {}

    print("\n=== agent evaluation ===")
    n_error = int(res.verdict.isin(["ERROR", "REFUSED"]).sum())
    if n_error:
        # A failed call is not a verdict. Letting an ERROR row through would
        # score it as verdict_num 0, i.e. identically to INSUFFICIENT_EVIDENCE
        # -- turning "the search failed" into "no evidence exists", which is
        # the single mistake this evaluation is built to avoid.
        print(f"\nEXCLUDED from every metric below: {n_error} calls that failed "
              f"(verdict ERROR). They are kept in the JSON output and are not "
              f"scored as absence of evidence.")
        res = res[~res.verdict.isin(["ERROR", "REFUSED"])]
    for arm in res.arm.unique():
        a = res[res.arm == arm]
        total = int(a.n_citations.sum() + a.n_dropped.sum())
        drop_rate = a.n_dropped.sum() / total if total else 0.0
        pos, neg = a[a.label == 1]["verdict_num"], a[a.label == 0]["verdict_num"]
        if len(pos) and len(neg):
            ranks = a["verdict_num"].rank()
            auroc = float(
                (ranks[a.label == 1].sum() - len(pos) * (len(pos) + 1) / 2)
                / (len(pos) * len(neg)))
        else:
            auroc = float("nan")
        summary[arm] = {
            # NOT "hallucination_rate". This counts citations the verifier
            # rejected -- on-topic search hits that failed re-fetch -- which is
            # a different and much larger number than fabricated references.
            # Measured: drop rate 77.3% single pass, 81.1% graph, fabricated citations 0 of 54.
            "auroc": auroc, "citation_drop_rate": float(drop_rate),
            "n_excluded_errors": n_error,
            "mean_verdict_hits": float(pos.mean()), "mean_verdict_decoys": float(neg.mean()),
            "mean_rounds": float(a.rounds.mean()), "llm_calls_proxy": int(a.rounds.sum()),
        }
        print(f"\n  [{arm}]")
        print(f"    AUROC hits vs decoys        : {auroc:.3f}")
        print(f"    citations dropped (unverif.): {drop_rate:.1%} "
              f"({int(a.n_dropped.sum())}/{total})")
        print(f"    mean verdict  hits / decoys : {pos.mean():.2f} / {neg.mean():.2f}")
        print(f"    mean retrieval rounds       : {a.rounds.mean():.2f}")

        # ALWAYS REPORT THE DECOMPOSITION. Two things inflate the pooled
        # number and both are the panel's doing rather than the model's: one
        # decoy stratum is far easier than the other, and a drug with no
        # verified citation never reaches the model at all -- the verifier
        # returns INSUFFICIENT_EVIDENCE deterministically, and those are
        # mostly decoys, so pooling credits the model with the filter's work.
        def _auroc(frame):
            pos_, neg_ = frame[frame.label == 1], frame[frame.label == 0]
            if not len(pos_) or not len(neg_):
                return float("nan")
            rk = frame["verdict_num"].rank()
            return float((rk[frame.label == 1].sum()
                          - len(pos_) * (len(pos_) + 1) / 2)
                         / (len(pos_) * len(neg_)))

        if "stratum" in a and a["stratum"].str.len().any():
            for st in sorted(x for x in a[a.label == 0]["stratum"].unique() if x):
                sub = a[(a.label == 1) | (a["stratum"] == st)]
                print(f"    AUROC vs {st:<18}: {_auroc(sub):.3f} "
                      f"({int((sub.label == 0).sum())} decoys)")
        judged = a[a.n_citations > 0]
        if len(judged) and len(judged) < len(a):
            print(f"    AUROC over the {len(judged)} drugs the model judged "
                  f"(the rest had no verified citation and were decided by the "
                  f"verifier): {_auroc(judged):.3f}")
        summary[arm]["auroc_model_judged"] = _auroc(judged)
        summary[arm]["auroc_by_stratum"] = {
            st: _auroc(a[(a.label == 1) | (a["stratum"] == st)])
            for st in sorted(x for x in a[a.label == 0].get(
                "stratum", pd.Series(dtype=str)).unique() if x)
        } if "stratum" in a else {}

    summary["token_usage"] = usage_summary()
    summary["literature_index"] = list(evidence.active_backends())
    Path(str(out).replace('.json', '_summary.json')).write_text(
        json.dumps(summary, indent=1))
    report_usage()

    if {"graph", "single_pass"} <= set(summary):
        g, b = summary["graph"]["auroc"], summary["single_pass"]["auroc"]
        gc, bc = summary["graph"]["llm_calls_proxy"], summary["single_pass"]["llm_calls_proxy"]
        print(f"\n  graph {g:.3f} vs single-pass baseline {b:.3f} "
              f"(delta {g - b:+.3f}), at {gc} vs {bc} retrieval rounds")
        if g - b < 0.05:
            print("\n  The loop does not beat a single pass. Say so in the README and\n"
                  "  ship the baseline: a clean negative result about agent\n"
                  "  architectures, with a fair baseline, is worth more than a\n"
                  "  positive one nobody can reproduce.")
        else:
            print("\n  The loop beats the single-pass baseline. That delta, not the\n"
                  "  architecture diagram, is what justifies the agent.")

    if not summary:
        # Every call failed, so there is nothing to score. This used to end in
        # a ValueError from max() over an empty summary, which reads as a bug
        # in the evaluation rather than as what it is: a total outage, with
        # every row journalled and a rerun paying only for the failures.
        print("\nNo arm produced a single assessment, so no metric is "
              "reported. That is an outage, not a result. The rows are in "
              f"{out} and a rerun resumes from the journal.")
        return
    best = max(summary.values(), key=lambda v: v["auroc"])["auroc"]
    if best < 0.6:
        print("\n  NOTE: no arm separates hits from decoys. The rationales are not\n"
              "  evidence, however well written. Report the AUROC, not the prose.")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
