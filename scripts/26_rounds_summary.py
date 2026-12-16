#!/usr/bin/env python3
"""Summarise what the agent's stopping rule actually did.

The loop in `cellgemma_screen/agent.py` ends when the critique step replies
SUPPORTED, or when MAX_ROUNDS is reached, whichever comes first. That is not a
principled criterion, so the only honest thing to do is measure it. This script
produces every number the README quotes in "When the loop stops, and what it
actually did", straight from the committed evaluation record -- pure stdlib, no
network, no GPU, runs from a fresh clone in under a second.

    python3 scripts/26_rounds_summary.py

Reads results/evidence_panel_both.json (both arms, 54 drugs each; only the
graph arm has rounds to speak of). Termination reason is read off the trace:
the last `critique:` line says whether the critic agreed, was overruled by the
cap, or was never consulted because there was no verified citation to critique.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

PANEL = Path(sys.argv[1] if len(sys.argv) > 1
             else "results/evidence_panel_both.json")
MAX_ROUNDS = 3


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def main() -> None:
    rows = json.loads(PANEL.read_text())
    graph = [r for r in rows if r.get("arm") == "graph"]
    if not graph:
        sys.exit(f"{PANEL} holds no graph-arm rows")

    print(f"graph arm: {len(graph)} drugs, "
          f"{mean([r['rounds'] for r in graph]):.2f} rounds on average\n")

    print("rounds  drugs  verdict  verified  dropped")
    for rd in sorted({r["rounds"] for r in graph}):
        s = [r for r in graph if r["rounds"] == rd]
        print(f"{rd:>6}  {len(s):>5}  {mean([r['verdict_num'] for r in s]):>7.2f}"
              f"  {mean([r['n_citations'] for r in s]):>8.1f}"
              f"  {mean([r['n_dropped'] for r in s]):>7.1f}")

    at_cap = [r for r in graph if r["rounds"] >= MAX_ROUNDS]
    print(f"\nhit the cap: {len(at_cap)} of {len(graph)} "
          f"({len(at_cap) / len(graph):.0%})")

    print("\nby stratum:")
    for st in sorted({r["stratum"] for r in graph}):
        s = [r for r in graph if r["stratum"] == st]
        cap = sum(1 for r in s if r["rounds"] >= MAX_ROUNDS)
        print(f"  {st:<16} n={len(s):<3} "
              f"{mean([r['rounds'] for r in s]):.2f} rounds, "
              f"{cap} of {len(s)} at the cap")

    # How each run ended. "insufficient" is the deterministic shortcut: no
    # verified citation, so critique never asked the model anything.
    print("\nhow the loop ended:")
    reasons: Counter[tuple[int, str]] = Counter()
    for r in graph:
        crit = [t for t in r["trace"] if t.startswith("critique")]
        reasons[(r["rounds"], crit[-1] if crit else "none")] += 1
    for (rd, reason), n in sorted(reasons.items()):
        print(f"  round {rd}  {reason:<28} {n}")

    # WHAT CHANGES FROM ROUND TO ROUND. Round 1 is a fixed template, so the
    # drug name is always in it; later rounds are written by the model and are
    # told to search the target or pathway instead. Whether they do that --
    # rather than rephrasing the same search -- is the question, and whether
    # the drug name survives into the query is the cheap test for it.
    rounds_of: dict[int, list[dict]] = {}
    for r in graph:
        steps, cur = [], None
        for t in r["trace"]:
            m = re.match(r"plan_query\[(\d+)\]: (.*)", t)
            if m:
                cur = {"rd": int(m.group(1)), "q": m.group(2),
                       "drug": r["drug"], "new": 0, "kept": 0}
                steps.append(cur)
                rounds_of.setdefault(cur["rd"], []).append(cur)
            elif cur:
                m = re.match(r"retrieve: (\d+) new records", t)
                if m:
                    cur["new"] = int(m.group(1))
                m = re.match(r"verify: (\d+) kept", t)
                if m:
                    cur["kept"] = int(m.group(1))
        prev = 0
        for st in steps:                      # kept is cumulative, so difference
            st["gained"] = st["kept"] - prev
            prev = st["kept"]

    print("\nwhat the query looks like, by round:")
    print("  round  queries  names the drug  0 new records  verified gained")
    for rd in sorted(rounds_of):
        qs = rounds_of[rd]
        named = sum(1 for q in qs if q["drug"].lower()[:6] in q["q"].lower())
        zero = sum(1 for q in qs if q["new"] == 0)
        print(f"  {rd:>5}  {len(qs):>7}  {named:>14}  {zero:>13}"
              f"  {mean([q['gained'] for q in qs]):>15.2f}")

    added = [(q["drug"], q["rd"], q["gained"]) for rd in sorted(rounds_of)
             for q in rounds_of[rd] if rd > 1 and q["gained"] > 0]
    extra = sum(len(rounds_of[rd]) for rd in rounds_of if rd > 1)
    print(f"\nextra rounds that added any verified citation: "
          f"{len(added)} of {extra}")
    for drug, rd, gain in added:
        print(f"  {drug:<16} round {rd}  +{gain}")

    # COUNTERFACTUAL: what the cheap stopping rule would have done. This is a
    # SIMULATION over the logged runs, not a measured arm -- it replays what
    # each round actually retrieved and verified and asks where the rule
    # "stop once a round adds no verified citation" would have stopped. The
    # simulated verdict is that round's own assess output, which in the real
    # run was produced without knowing it was final and without the chair step
    # after it, so treat a simulated label as indicative and nothing more.
    print("\ncounterfactual -- stop when a round adds no verified citation "
          "(SIMULATED over the logged runs, not a measured arm):")
    actual = simulated = unretrieved = 0
    changes = []
    for r in graph:
        steps, cur = [], None
        for t in r["trace"]:
            m = re.match(r"plan_query\[(\d+)\]", t)
            if m:
                cur = {"kept": 0, "new": 0, "assess": None}
                steps.append(cur)
            elif cur:
                m = re.match(r"retrieve: (\d+) new records", t)
                if m:
                    cur["new"] = int(m.group(1))
                m = re.match(r"verify: (\d+) kept", t)
                if m:
                    cur["kept"] = int(m.group(1))
                m = re.match(r"assess: (.*)", t)
                if m:
                    # The deterministic no-citation branch writes prose here,
                    # not a verdict; it resolves to INSUFFICIENT_EVIDENCE.
                    cur["assess"] = ("INSUFFICIENT_EVIDENCE"
                                     if m.group(1).startswith("no verified")
                                     else m.group(1).strip())
        prev, stop = 0, len(steps)
        for i, st in enumerate(steps):
            gain = st["kept"] - prev
            prev = st["kept"]
            if gain == 0:
                stop = i + 1
                break
        actual += len(steps)
        simulated += stop
        unretrieved += sum(st["new"] for st in steps[stop:])
        sim = steps[stop - 1]["assess"]
        if sim != r["verdict"]:
            changes.append((r["drug"], r["stratum"], r["verdict"], sim))
    print(f"  rounds {actual} -> {simulated}, saved {actual - simulated} "
          f"({(actual - simulated) / actual:.0%}), about "
          f"{(actual - simulated) * 3} model calls and {unretrieved} records")
    print(f"  verdict identical for {len(graph) - len(changes)} of {len(graph)}"
          f", different for {len(changes)}:")
    for drug, st, was, now in changes:
        print(f"    {drug:<14} {st:<14} {was} -> {now}")

    # An empty round is the cheap stopping signal this loop does not use.
    total = empty = 0
    for r in graph:
        for t in r["trace"]:
            m = re.match(r"retrieve: (\d+) new records", t)
            if m:
                total += 1
                empty += m.group(1) == "0"
    print(f"\nretrieval rounds that returned no new records: {empty} of {total} "
          f"({empty / total:.0%})")


if __name__ == "__main__":
    main()
