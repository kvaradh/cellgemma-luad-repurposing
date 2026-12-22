"""Stage 2: add one planned query per compound and measure what coverage buys.

The verifier is held fixed at the stage 1 rubric, so the change being measured
is retrieval and nothing else. Existing judgements are reused, keyed on compound,
identifier and rubric version, so no record is judged twice and no record is
judged under a different question than its neighbours.

New queries go to the SAME index (PubMed) at the SAME page size as the 20
December run, into a separate cache file. The frozen cache is never written to,
because stage 1's comparison depends on it staying exactly as it was.

The planner is shown the queries already run and asked for one that covers
ground they miss. It is not shown any record or any judgement: it is planning
retrieval, not reacting to results.
"""

import os
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CELLGEMMA_REPO", HERE.parent.parent))
sys.path.insert(0, str(REPO))

from cellgemma_screen import evidence as E
from cellgemma_screen.evidence import Citation, first_text
from judge import MODEL, RUBRIC_VERSION, judge_one, make_client
from replay import load_cache, load_run, records_for

OUT = HERE / "out"
CANDS = Path(os.environ.get("CANDIDATES", REPO / "results" / "full2201" / "candidates.csv"))
STAGE2_CACHE = HERE / "cache_stage2.json"
IN_RATE, OUT_RATE = 5.0 / 1e6, 25.0 / 1e6
PAGE_SIZE = 8                      # identical to the 20 December run

PLAN = """You are planning literature retrieval for a drug repurposing study.

Compound: {drug}
Mechanism of action: {moa}
Curated target: {target}
Disease: lung adenocarcinoma

These queries have already been run against PubMed:
{existing}

Write ONE more query that covers ground those miss. Aim at the compound's \
mechanism or target in this cancer, or at the compound itself from an angle the \
existing queries do not reach. Use PubMed syntax with quoted phrases and OR \
groups, as above.

Reply with the query string alone, on one line, and nothing else.
"""


def meta() -> dict[str, dict[str, str]]:
    out = {}
    for row in csv.DictReader(CANDS.open()):
        t = (row.get("target") or "").replace(";", "|").split("|")[0].strip()
        out[row["drug"].upper()] = {"moa": (row.get("moa") or "unknown").strip(),
                                    "target": t or "none curated"}
    return out


def fallback_query(drug: str, info: dict) -> str:
    """Deterministic query used when the planner cannot be parsed.

    Recorded as a fallback in the output rather than passed off as a planned
    query, because a compound retrieved by a template and one retrieved by the
    planner have not had the same thing done to them.
    """
    t = info["target"]
    head = f'"{t}"' if t and t != "none curated" else f'"{info["moa"]}"'
    return (f'({head} OR "{drug}") AND ("lung adenocarcinoma" OR NSCLC) '
            f'AND (apoptosis OR proliferation OR "cell cycle" OR xenograft)')


def plan_query(drug: str, info: dict, existing: list[str], client) -> dict:
    """Ask for one more query. max_tokens is 2000, not 800.

    Thinking tokens are drawn from the SAME budget as the answer, so a smaller
    ceiling returns a response whose only block is thinking and whose
    stop_reason is max_tokens. That is documented in this project's own
    `ask_llm`, and it still cost a run here: at 800 the planner came back with
    no text block at all and took the whole pass down with it.
    """
    prompt = PLAN.format(drug=drug, moa=info["moa"], target=info["target"],
                         existing="\n".join(f"  - {q}" for q in existing))
    tin = tout = 0
    for attempt in range(3):
        try:
            r = client.messages.create(
                model=MODEL, max_tokens=2000,
                messages=[{"role": "user", "content": prompt}])
            u = getattr(r, "usage", None)
            if u:
                tin += getattr(u, "input_tokens", 0) or 0
                tout += getattr(u, "output_tokens", 0) or 0
            q = first_text(r).strip().splitlines()[0].strip().strip("`").strip()
            if q:
                return {"query": q, "in": tin, "out": tout, "planned": True}
        except Exception as exc:                      # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
    return {"query": fallback_query(drug, info), "in": tin, "out": tout,
            "planned": False}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    E.set_backends(["pubmed"])
    E.enable_query_cache(STAGE2_CACHE)

    cache, run = load_cache(), load_run()
    info = meta()
    judged = {(r["drug"], r["pmid"] or r["pmcid"]): r
              for r in json.loads((OUT / f"full_{RUBRIC_VERSION}.json").read_text())}
    client = make_client()
    drugs = sorted(run)[:a.limit] if a.limit else sorted(run)

    # 1. Plan one extra query per compound.
    plans: dict[str, dict] = {}

    def do_plan(d):
        plans[d] = plan_query(d, info.get(d, {"moa": "unknown",
                                              "target": "none curated"}),
                              run[d]["queries"], client)

    print(f"planning one extra query for {len(drugs)} compounds", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        list(pool.map(do_plan, drugs))

    # 2. Retrieve, and keep only records the original queries did not return.
    #    Retrieval is serial: PubMed is a shared public service and the
    #    committed client is not rate limited.
    added: dict[str, list[Citation]] = {}
    failures: dict[str, str] = {}
    for d in drugs:
        old = {c.pmid or c.pmcid for c in records_for(d, cache, run)}
        try:
            got = E.search_literature(plans[d]["query"], page_size=PAGE_SIZE)
        except E.RetrievalFailed as exc:
            failures[d] = str(exc)
            added[d] = []
            print(f"  {d:<22} RETRIEVAL FAILED", flush=True)
            continue
        new = [c for c in got if (c.pmid or c.pmcid) not in old]
        added[d] = new
        print(f"  {d:<22} {len(got)} returned, {len(new)} new", flush=True)

    n_new = sum(len(v) for v in added.values())
    print(f"\n{n_new} new records across {len(drugs)} compounds", flush=True)

    # 3. Judge only the new records, same rubric.
    tasks = [(d, c) for d in drugs for c in added[d]]
    rows: list[dict] = [None] * len(tasks)      # type: ignore[list-item]

    def do_judge(i):
        d, c = tasks[i]
        c.verified = False
        c.reason = ""
        c.basis = ""
        kw = E.verify_citation(Citation(**{**c.__dict__}), d,
                               run[d].get("targets_supplied") or [])
        j = judge_one(c, d, client)
        r = asdict(j)
        r["drug"] = d
        r["keyword_kept"] = kw.verified
        r["keyword_reason"] = kw.reason
        r["from_extra_query"] = True
        rows[i] = r

    print(f"judging {len(tasks)} new records", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        list(pool.map(do_judge, range(len(tasks))))

    (OUT / "stage2_new_records.json").write_text(json.dumps(rows, indent=2))
    (OUT / "stage2_queries.json").write_text(json.dumps(
        {d: {"query": plans[d]["query"], "planned": plans[d]["planned"],
             "n_new": len(added[d]), "failure": failures.get(d, "")}
         for d in drugs}, indent=2))

    tin = sum(p["in"] for p in plans.values()) + sum(r["in_tokens"] for r in rows)
    tout = sum(p["out"] for p in plans.values()) + sum(r["out_tokens"] for r in rows)
    cost = tin * IN_RATE + tout * OUT_RATE
    n_fallback = sum(1 for d in drugs if not plans[d]["planned"])
    if n_fallback:
        print(f"planner unparseable on {n_fallback} compounds; "
              f"a template query was used and flagged for those")
    print(f"\nnew-record stance: {dict(Counter(r['stance'] for r in rows))}")
    print(f"keyword rule would keep {sum(1 for r in rows if r['keyword_kept'])} "
          f"of the {len(rows)} new records")
    print(f"errors: {sum(1 for r in rows if r['error'])}, "
          f"retrieval failures: {len(failures)}")
    print(f"cost: ${cost:.2f}")
    (OUT / "stage2_usage.json").write_text(json.dumps(
        {"input_tokens": tin, "output_tokens": tout, "cost_usd": round(cost, 2),
         "new_records": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
