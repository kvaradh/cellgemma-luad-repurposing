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
