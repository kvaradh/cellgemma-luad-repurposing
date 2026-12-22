#!/usr/bin/env python3
"""Recompute the two-index comparison from the committed evidence files.

Standard library only, no network, no model calls: this is a Tier 0 check.
Every number the README and docs/results.md quote about the PubMed robustness
arm is printed here from `results/submitted_1000/FINAL_evidence.json` (the delivered Europe
PMC pass) and `results/submitted_1000/FINAL_evidence_pubmed.json` (the same 36 candidates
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


def basis_split(rows: list[dict]) -> dict:
    """Citations by what verified them: the drug's name, or its target's.

    Only a run with --use-targets has target-level citations. A paper about the
    target is not evidence about the compound, which is why the two are counted
    apart here and labelled apart in the dossier.
    """
    out = {"drug": 0, "target": 0}
    for r in rows:
        for b in r.get("citation_basis") or []:
            out[b.split(":")[0]] = out.get(b.split(":")[0], 0) + 1
    return out


def compare(a_rows: list[dict], b_rows: list[dict], a_name: str, b_name: str
            ) -> None:
    """Verdict movement between two arms over the same candidates."""
    by = {r["drug"].lower(): r for r in a_rows}
    missing = [r["drug"] for r in b_rows if r["drug"].lower() not in by]
    if missing:
        raise SystemExit(f"not a paired comparison, only in {b_name}: "
                         + ", ".join(sorted(missing)))

    up = down = same = 0
    flat = []
    for r in b_rows:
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
            flat.append(r["drug"])

    print(f"\n{a_name} against {b_name}: "
          f"{up} moved up, {down} moved down, {same} unchanged")
    if flat:
        print("  moved with no rise in its own citation count, so this is the "
              "judge and not the evidence: " + ", ".join(sorted(flat)))
    else:
        print("  every move tracked a rise in that candidate's citation count")


def main() -> int:
    paths = {
        "Europe PMC, delivered": "FINAL_evidence.json",
        "PubMed, robustness": "FINAL_evidence_pubmed.json",
        "PubMed with --use-targets": "FINAL_evidence_pubmed_targets.json",
    }
    rows = {}
    for name, leaf in paths.items():
        p = os.path.join(HERE, "results", "submitted_1000", leaf)
        if not os.path.exists(p):
            raise SystemExit(f"missing {p}: run this from a clone of the repo")
        rows[name] = load(p)
        summarise(rows[name], name)
        split = basis_split(rows[name])
        if split["target"]:
            print(f"{'':>26}  citations by basis: {split['drug']} name the "
                  f"compound, {split['target']} name only its curated target")

    compare(rows["Europe PMC, delivered"], rows["PubMed, robustness"],
            "Europe PMC", "PubMed")
    compare(rows["PubMed, robustness"], rows["PubMed with --use-targets"],
            "PubMed drug-only", "PubMed with targets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
