#!/usr/bin/env python3
"""Recompute the two-index comparison from the committed evidence files.

Standard library only, no network, no model calls: this is a Tier 0 check.
Every number the README and docs/results.md quote about the PubMed robustness
arm is printed here from `results/FINAL_evidence.json` (the delivered Europe
PMC pass) and `results/FINAL_evidence_pubmed.json` (the same 36 candidates
rerun on PubMed), so none of them has to be taken on trust.

    python3 scripts/31_pubmed_arm.py

Both files hold one row per candidate with `n_citations` (records the verifier
kept), `n_dropped` (records it rejected) and `retrieval_failures` (rounds that
returned nothing at all). Retrieved is kept plus dropped: the verifier sees
every record that comes back.
"""
from __future__ import annotations

import json
import os
import sys

SCALE = ["INSUFFICIENT_EVIDENCE", "WEAK", "PLAUSIBLE", "STRONG"]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    if not isinstance(rows, list):
        raise SystemExit(f"{path}: expected a list of candidate rows")
    return rows


def summarise(rows: list[dict], name: str) -> dict:
    kept = sum(int(r["n_citations"]) for r in rows)
    dropped = sum(int(r["n_dropped"]) for r in rows)
    retrieved = kept + dropped
    fails = sum(int(r.get("retrieval_failures") or 0) for r in rows)
    counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in SCALE}
    print(f"{name:>22}: {len(rows)} candidates, {retrieved} records retrieved, "
          f"{kept} kept, {100.0 * kept / retrieved:.1f}% pass rate, "
          f"{fails} failed retrieval round(s)")
    print(f"{'':>22}  "
          + " / ".join(f"{counts[v]} {v.split('_')[0]}" for v in reversed(SCALE)))
    return counts


def main() -> int:
    epmc_path = os.path.join(HERE, "results", "FINAL_evidence.json")
    pm_path = os.path.join(HERE, "results", "FINAL_evidence_pubmed.json")
    for p in (epmc_path, pm_path):
        if not os.path.exists(p):
            raise SystemExit(f"missing {p}: run this from a clone of the repo")

    epmc, pm = load(epmc_path), load(pm_path)
    summarise(epmc, "Europe PMC, delivered")
    summarise(pm, "PubMed, robustness")

    by = {r["drug"].lower(): r for r in epmc}
    missing = [r["drug"] for r in pm if r["drug"].lower() not in by]
    if missing:
        raise SystemExit("not a paired comparison, only in the PubMed arm: "
                         + ", ".join(sorted(missing)))

    up = down = same = 0
    moved_without_more_citations = []
    for r in pm:
        other = by[r["drug"].lower()]
        a, b = SCALE.index(other["verdict"]), SCALE.index(r["verdict"])
        if b > a:
            up += 1
        elif b < a:
            down += 1
        else:
            same += 1
            continue
        if int(r["n_citations"]) <= int(other["n_citations"]):
            moved_without_more_citations.append(r["drug"])

    print(f"\nverdicts: {up} moved up, {down} moved down, {same} unchanged")
    if moved_without_more_citations:
        print("moved without a rise in its own citation count: "
              + ", ".join(sorted(moved_without_more_citations)))
    else:
        print("every move tracked a rise in that candidate's citation count")
    return 0


if __name__ == "__main__":
    sys.exit(main())
