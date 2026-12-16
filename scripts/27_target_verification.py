#!/usr/bin/env python3
"""Experiment A: how much evidence does the drug-name rule throw away?

`verify_citation` keeps a retrieved paper only if its title or abstract
mentions the drug **or its target**, and the evaluation never supplied a
target, so the second branch was dead. Meanwhile rounds 2 and 3 of the agent
loop are explicitly told to search the target or pathway rather than the drug
name, which they do in 42 of 44 cases. The planner and the verifier are
therefore working against each other, and this script measures by how much.

It is free: Europe PMC is open, needs no key and allows 10 requests a second,
so the retrieval half of the loop can be replayed as many times as we like. No
model is called and nothing is written to results/.

    python3 scripts/27_target_verification.py            # all 54 panel drugs
    python3 scripts/27_target_verification.py --limit 10

For every logged query it re-runs the search and verifies each returned record
twice: once as the code does today (drug name only) and once with the
Repurposing Hub's curated target supplied. The difference is the upside a
one-line change would buy, and it is measured rather than argued.

CAVEAT ON THE QUERIES, which matters for reading the round 2 and 3 numbers.
The trace truncated each query to 70 characters, so only round 1 -- a fixed
template -- is reproduced exactly. Later queries are the logged prefix with
quotes and parentheses closed so Europe PMC will accept them, which is a
narrower query than the model actually wrote: a truncated OR-list has lost its
last terms. So these numbers are a LOWER BOUND on what later rounds retrieve.
Rows now carry the full `queries` list, so a future run needs no repair.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cellgemma_screen.evidence import (  # noqa: E402
    LUNG_TERMS, RetrievalFailed, enable_query_cache, search_epmc,
)

HUB = ("https://s3.amazonaws.com/data.clue.io/repurposing/downloads/"
       "repurposing_drugs_20200324.txt")


def hub_targets(cache: Path) -> dict[str, list[str]]:
    """Curated protein targets per drug, from the Repurposing Hub.

    The Hub's target field is a pipe-separated list of gene symbols. Its
    metadata is CC BY 4.0 and research-use only, so the file is cached under
    gitignored data/ and never committed -- see the README's licence section.
    """
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(HUB, timeout=300) as r:   # noqa: S310
            cache.write_bytes(r.read())
    text = cache.read_text(encoding="utf-8", errors="replace").splitlines()
    body = [ln for ln in text if not ln.startswith("!")]
    out: dict[str, list[str]] = {}
    for row in csv.DictReader(body, delimiter="\t"):
        name = (row.get("pert_iname") or "").strip().lower()
        tgt = (row.get("target") or "").strip()
        if name and tgt:
            out[name] = [t.strip() for t in tgt.split("|") if t.strip()]
    return out


def repair(query: str) -> str:
    """Close quotes and parentheses a 70-character truncation left open.

    Europe PMC rejects an unbalanced query outright, so without this every
    later round would score zero and look like a retrieval failure rather than
    a logging artefact. Trailing operators are dropped first: a query ending
    in `AND (` or `OR` is not repairable by adding brackets.
    """
    q = query.strip()
    q = re.sub(r'\s+(AND|OR|NOT)\s*\(?\s*"?[A-Za-z0-9\-]*$', "", q)
    if q.count('"') % 2:
        q = q.rsplit('"', 1)[0].rstrip()
    q = re.sub(r"\s+(AND|OR|NOT)$", "", q.strip())
    missing = q.count("(") - q.count(")")
    return q + ")" * max(0, missing)


def mentions_target(text: str, symbols: list[str]) -> bool:
    """Does the text name one of these gene symbols?

    Word-boundary and case-aware on purpose. A plain substring test on a short
    symbol is badly wrong: "MET" matches *met*, *method* and *metastasis*, and
    "ACE" matches *surface* and *placebo*. Writing it that way first inflated
    the rescued count by about a tenth, which is exactly the size of error that
    would have made this experiment say something it should not. Symbols of
    four characters or fewer are matched case-sensitively, because a gene
    symbol is written in capitals and the English word is not.
    """
    for sym in symbols:
        if len(sym) <= 2:
            continue                       # too short to disambiguate at all
        flags = 0 if len(sym) <= 4 else re.I
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])",
                     text, flags):
            return True
    return False


def cached_only(query: str, page_size: int = 8):
    """Return the cached records for a query, or None if it was never fetched.

    The cache is keyed the same way `evidence.py` keys it. Reading it directly
    keeps this mode honest about coverage: a query that never landed is skipped
    rather than silently counted as returning nothing.
    """
    from cellgemma_screen import evidence as ev
    rec = ev._QCACHE.get(f"{page_size}:{query}")      # noqa: SLF001
    if rec is None:
        return None
    return [ev.Citation(**c) if isinstance(c, dict) else c for c in rec]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default="results/evidence_panel_both.json")
    ap.add_argument("--hub-cache", default="data/repurposing_drugs.txt")
    ap.add_argument("--query-cache", default="data/epmc_query_cache.json")
    ap.add_argument("--limit", type=int, default=0, help="first N drugs only")
    ap.add_argument("--offline", action="store_true",
                    help="score only queries already in the cache, no network. "
                         "Europe PMC answered 503 through the first run, so the "
                         "committed numbers come from this mode over the "
                         "queries that did land.")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    enable_query_cache(Path(args.query_cache))
    targets = hub_targets(Path(args.hub_cache))
    rows = json.loads(Path(args.panel).read_text())
    graph = [r for r in rows if r.get("arm") == "graph"]
    if args.limit:
        graph = graph[: args.limit]
    print(f"{len(graph)} drugs, Hub targets for "
          f"{sum(1 for r in graph if r['drug'].lower() in targets)}\n")

    per_round: dict[int, dict[str, int]] = {}
    detail = []
    for r in graph:
        drug = r["drug"]
        tgts = targets.get(drug.lower(), [])
        for t in r["trace"]:
            m = re.match(r"plan_query\[(\d+)\]: (.*)", t)
            if not m:
                continue
            rnd, raw = int(m.group(1)), m.group(2)
            q = raw if rnd == 1 else repair(raw)
            if not q:
                continue
            if args.offline:
                found = cached_only(q)
                if found is None:
                    continue
            else:
                try:
                    found = search_epmc(q, page_size=8)
                except RetrievalFailed as exc:
                    print(f"  {drug:<16} round {rnd}: retrieval failed ({exc})")
                    continue
            d = per_round.setdefault(
                rnd, {"queries": 0, "records": 0, "drug_only": 0,
                      "with_target": 0, "no_target_known": 0})
            d["queries"] += 1
            d["records"] += len(found)
            if not tgts:
                d["no_target_known"] += 1
            gained = 0
            for c in found:
                text = f"{c.title} {c.abstract}"
                if not LUNG_TERMS.search(text):
                    continue                 # lung term is required either way
                if re.search(re.escape(drug), text, re.I):
                    d["drug_only"] += 1
                    d["with_target"] += 1
                elif tgts and mentions_target(text, tgts):
                    d["with_target"] += 1    # rescued by the target branch
                    gained += 1
            if gained:
                detail.append((drug, rnd, gained, tgts[:3], q[:60]))

    print("round  queries  records  verified(drug only)  verified(+target)  gain")
    for rnd in sorted(per_round):
        d = per_round[rnd]
        gain = d["with_target"] - d["drug_only"]
        print(f"{rnd:>5}  {d['queries']:>7}  {d['records']:>7}"
              f"  {d['drug_only']:>19}  {d['with_target']:>17}"
              f"  {gain:>+5}")
    tot_d = sum(d["drug_only"] for d in per_round.values())
    tot_t = sum(d["with_target"] for d in per_round.values())
    print(f"\ntotal verified: {tot_d} drug-name-only vs {tot_t} with the target "
          f"({tot_t - tot_d:+d}, "
          f"{(tot_t / tot_d - 1) * 100 if tot_d else 0:+.0f}%)")
    no_t = sum(d["no_target_known"] for d in per_round.values())
    print(f"queries for a drug with no curated Hub target: {no_t}")

    print("\nwhere the target branch rescued a paper:")
    for drug, rnd, gain, tgts, q in detail[:40]:
        print(f"  {drug:<16} round {rnd}  +{gain:<3} targets {','.join(tgts)}")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"per_round": per_round,
             "detail": [{"drug": d, "round": r, "gained": g, "targets": t,
                         "query": q} for d, r, g, t, q in detail]}, indent=1))
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
