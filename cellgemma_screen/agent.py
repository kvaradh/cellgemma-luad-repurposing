"""LangGraph agent for evidence assessment of screen hits.

Why this is a graph and not a for-loop
--------------------------------------
The single-drug screen does not need an agent: every CellGemma prediction is
precomputed, so a loop over the cache saves nothing (see docs/method.md, "What is
deliberately not an LLM").
Evidence assessment is different. The query space is not enumerable -- you
cannot precompute every literature search -- so deciding *what to search next
given what the last search returned* is genuine adaptive sampling. That is the
loop this graph implements, and it is the only loop in the project.

    plan_query -> retrieve -> verify -> assess -> critique -> [retry | chair]
                      ^                                          |
                      +------------------------------------------+

Nodes that reason (LLM): plan_query, assess, critique.
Nodes that do not (deterministic): retrieve, verify, chair.

The two guards that stop this becoming a plausible-prose generator:
  * verify  -- citations are re-fetched and checked against the drug and the
               disease before the model is allowed to see them, so it can only
               cite sources that exist and are on topic.
  * critique -- a second pass checks each claim against its cited abstract and
               can send the graph back for more evidence rather than accepting
               an unsupported verdict.

Both are measured in scripts/05_evidence.py against decoys. If the graph cannot
separate real hits from matched decoys, its output is not evidence -- and that
is a reportable result.
"""

from __future__ import annotations

import re
from typing import Callable, TypedDict

from langgraph.graph import END, StateGraph

from .evidence import (
    Citation, RetrievalFailed, evidence_prompt, gather, search_literature,
    verify_citation,
)

LLM = Callable[[str], str]

MAX_ROUNDS = 3
VERDICTS = ("STRONG", "PLAUSIBLE", "WEAK", "INSUFFICIENT_EVIDENCE")


class AgentState(TypedDict, total=False):
    """Everything the graph carries between nodes.

    Kept explicit rather than hidden in closures so that a run can be replayed
    and audited: `trace` records what each node did, `queries` what was
    searched, and `n_dropped` how many retrieved citations the verifier threw
    out. The evaluation in scripts/05_evidence.py reads those fields directly,
    which is why the agent's cost and its citation drop rate are measurable at
    all rather than asserted.
    """

    drug: str
    targets: list[str]
    round: int
    queries: list[str]
    citations: list[Citation]
    n_dropped: int
    # Rounds whose Europe PMC call failed while earlier rounds already held
    # citations. Nonzero means the verdict rests on an INCOMPLETE search, so
    # a reader can tell a thin evidence base from a thin literature.
    retrieval_failures: int
    target_assoc: dict[str, float]
    verdict: str
    rationale: str
    critique: str
    needs_more: bool
    trace: list[str]


def _parse_verdict(text: str) -> str:
    """Pull the verdict label out of the model's reply.

    Returns "UNPARSEABLE" rather than guessing when the label is missing or is
    not one of VERDICTS. A silent default would be scored as a real verdict by
    the evaluation and would quietly shift the AUROC.
    """
    m = re.search(r"VERDICT:\s*([A-Z_]+)", text)
    v = m.group(1) if m else "UNPARSEABLE"
    return v if v in VERDICTS else "UNPARSEABLE"


def build_graph(llm: LLM, max_rounds: int = MAX_ROUNDS):
    """Compile the evidence graph. `llm` takes a prompt and returns text."""

    def plan_query(state: AgentState) -> AgentState:
        """Decide what to search next. The first round is fixed, later ones ask
        the model.

        Round 1 is a deterministic drug-plus-disease query so that every drug
        enters on identical terms and the single-pass baseline is a fair
        comparison. Only when that round came back thin does the model get to
        propose a query, and it is told to try the target or pathway rather
        than the drug name -- which is the adaptive step that makes this a
        graph rather than a loop.
        """
        rnd = state.get("round", 0)
        drug = state["drug"]
        if rnd == 0:
            q = f'"{drug}" AND ("lung adenocarcinoma" OR NSCLC OR "lung cancer")'
        else:
            prompt = (
                f"Literature searches for the drug {drug} so far returned too "
                f"little usable evidence about its mechanism in lung "
                f"adenocarcinoma.\n\n"
                f"Queries already tried:\n"
                + "\n".join(f"  {q}" for q in state.get("queries", []))
                + f"\n\nPrevious assessment: {state.get('verdict', 'n/a')}\n"
                f"Critique: {state.get('critique', 'n/a')}\n\n"
                "Write ONE new Europe PMC query that is likely to find different "
                "papers. Search the drug's molecular target or pathway rather than "
                "the drug name if the drug name alone is not productive.\n"
                "Reply with the query only, no explanation."
            )
            q = llm(prompt).strip().strip('"').splitlines()[0][:300]
        return {
            "round": rnd + 1,
            "queries": state.get("queries", []) + [q],
            "trace": state.get("trace", []) + [f"plan_query[{rnd + 1}]: {q[:70]}"],
        }

    def retrieve(state: AgentState) -> AgentState:
        """Run the query against Europe PMC and keep only records not seen before.

        Deduplicated on PMID/PMCID across rounds, so a second round that
        returns the same papers adds nothing and shows up as "0 new records" in
        the trace instead of inflating the evidence count.
        """
        # A LATER ROUND'S OUTAGE MUST NOT DISCARD EARLIER ROUNDS. Retrieval
        # raises RetrievalFailed on a transport failure, which is right -- an
        # outage is not an absence of literature. But the first round is a
        # fixed query and later rounds are model-written, so by round 3 the
        # state usually already holds verified citations. Letting the exception
        # out of the graph there throws all of them away and forces the whole
        # candidate to be rerun. Observed in this project: Europe PMC timed out
        # on disulfiram's round-3 query after two rounds had succeeded.
        #
        # So: fail the CANDIDATE only when nothing was ever retrieved. Otherwise
        # record the failed query in the trace and assess on what is in hand,
        # where the missing search is visible to a reader rather than silent.
        try:
            found = search_literature(state["queries"][-1], page_size=8)
        except RetrievalFailed as exc:
            if not state.get("citations"):
                raise
            return {
                "trace": state.get("trace", []) + [
                    f"retrieve: FAILED ({type(exc).__name__}), keeping "
                    f"{len(state['citations'])} citation(s) from earlier rounds"
                ],
                "retrieval_failures": state.get("retrieval_failures", 0) + 1,
            }
        seen = {c.pmid or c.pmcid for c in state.get("citations", [])}
        new = [c for c in found if (c.pmid or c.pmcid) not in seen]
        return {
            "citations": state.get("citations", []) + new,
            "trace": state.get("trace", []) + [f"retrieve: {len(new)} new records"],
        }

    def verify(state: AgentState) -> AgentState:
        """Re-fetch every citation and check it exists and is on topic.

        This runs BEFORE the model sees anything, which is the point: the model
        can only cite sources that were returned by a search that actually ran
        and that mention the drug or its target. Dropped citations are counted,
        not discarded silently -- the drop rate is reported separately from the
        hallucination rate because they mean different things.
        """
        drug = state["drug"]
        targets = state.get("targets") or []
        checked = [
            c if c.verified else verify_citation(c, drug, targets)
            for c in state.get("citations", [])
        ]
        dropped = sum(1 for c in checked if not c.verified)
        return {
            "citations": checked,
            "n_dropped": dropped,
            "trace": state.get("trace", [])
            + [f"verify: {len(checked) - dropped} kept, {dropped} dropped"],
        }

    def assess(state: AgentState) -> AgentState:
        """Ask the model for a verdict on the verified citations.

        With no verified citation the verdict is INSUFFICIENT_EVIDENCE without
        a model call at all. That branch is deterministic and it decides a
        third of the decoys in the evaluation, which is why the headline AUROC
        has to be reported beside the AUROC over the drugs the model actually
        judged -- otherwise the model is credited with the verifier's work.
        """
        from .evidence import Evidence
        ev = Evidence(
            drug=state["drug"],
            citations=state.get("citations", []),
            target_assoc=state.get("target_assoc", {}),
            n_dropped=state.get("n_dropped", 0),
        )
        if not ev.verified_citations:
            return {
                "verdict": "INSUFFICIENT_EVIDENCE",
                "rationale": "(no citations passed verification)",
                "trace": state.get("trace", []) + ["assess: no verified citations"],
            }
        text = llm(evidence_prompt(ev))
        v = _parse_verdict(text)
        return {
            "verdict": v,
            "rationale": text,
            "trace": state.get("trace", []) + [f"assess: {v}"],
        }

    def critique(state: AgentState) -> AgentState:
        """Check each claim against its cited abstract. Deterministic fallback
        when there is nothing to check."""
        verified = [c for c in state.get("citations", []) if c.verified]
        if not verified or state.get("verdict") == "INSUFFICIENT_EVIDENCE":
            return {
                "critique": "no verified evidence to support any claim",
                "needs_more": state.get("round", 0) < max_rounds,
                "trace": state.get("trace", []) + ["critique: insufficient"],
            }
        sources = "\n".join(
            f"[{i}] {c.title}\n    {c.abstract[:500]}"
            for i, c in enumerate(verified, 1)
        )
        prompt = (
            "Check the assessment below against its sources.\n\n"
            f"ASSESSMENT:\n{state.get('rationale', '')}\n\n"
            f"SOURCES:\n{sources}\n\n"
            "For each factual claim, say whether the cited source actually "
            "supports it. Then reply on a final line with exactly one of:\n"
            "  SUPPORTED      -- every claim is backed by its citation\n"
            "  NEEDS_EVIDENCE -- a claim is unsupported, or the evidence is thin\n"
        )
        text = llm(prompt)
        needs = "NEEDS_EVIDENCE" in text.upper()
        return {
            "critique": text,
            "needs_more": needs and state.get("round", 0) < max_rounds,
            "trace": state.get("trace", [])
            + [f"critique: {'NEEDS_EVIDENCE' if needs else 'SUPPORTED'}"],
        }

    def chair(state: AgentState) -> AgentState:
        """Terminal node. Records the final verdict in the trace and changes
        nothing, so that "the graph finished" is distinguishable from "the
        graph is still deciding" when a run is read back."""
        return {"trace": state.get("trace", []) + [f"chair: {state.get('verdict')}"]}

    def route(state: AgentState) -> str:
        """The only conditional edge: search again, or stop.

        `needs_more` is set by critique and is already bounded by max_rounds,
        so this cannot loop forever even if the critic never says SUPPORTED.
        """
        return "retry" if state.get("needs_more") else "done"

    g = StateGraph(AgentState)
    for name, fn in [("plan_query", plan_query), ("retrieve", retrieve),
                     ("verify", verify), ("assess", assess),
                     ("critique", critique), ("chair", chair)]:
        g.add_node(name, fn)

    g.set_entry_point("plan_query")
    g.add_edge("plan_query", "retrieve")
    g.add_edge("retrieve", "verify")
    g.add_edge("verify", "assess")
    g.add_edge("assess", "critique")
    g.add_conditional_edges("critique", route, {"retry": "plan_query", "done": "chair"})
    g.add_edge("chair", END)
    return g.compile()


def run_agent(llm: LLM, drug: str, targets: list[str] | None = None,
              max_rounds: int = MAX_ROUNDS) -> AgentState:
    """Run the full graph for one drug and return its final state.

    `llm` is any callable from prompt to text, which is what lets the tests run
    the whole graph with the model and the network stubbed out, and what lets
    the evaluation hold the prompt and the retrieved literature identical
    across both arms.
    """
    graph = build_graph(llm, max_rounds)
    return graph.invoke(
        {"drug": drug, "targets": targets or [], "round": 0,
         "queries": [], "citations": [], "trace": []},
        {"recursion_limit": max_rounds * 8 + 10},
    )


def run_single_pass(llm: LLM, drug: str, targets: list[str] | None = None) -> AgentState:
    """BASELINE B2: retrieve once, assess once, no loop and no critique.

    The graph has to beat this. If it does not, the loop is decoration and the
    README should say so.
    """
    ev = gather(drug, targets)
    if not ev.verified_citations:
        return {"drug": drug, "verdict": "INSUFFICIENT_EVIDENCE",
                "rationale": "(no citations passed verification)",
                "citations": ev.citations, "n_dropped": ev.n_dropped, "round": 1}
    text = llm(evidence_prompt(ev))
    return {"drug": drug, "verdict": _parse_verdict(text), "rationale": text,
            "citations": ev.citations, "n_dropped": ev.n_dropped, "round": 1}
