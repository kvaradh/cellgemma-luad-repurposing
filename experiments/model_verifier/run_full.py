"""Judge every retrieved record for every candidate, from the frozen cache.

Concurrency is over records, which is safe because each record is one
independent call: the judge is deliberately blind to the other records for the
same compound, so nothing here depends on the order they are judged in. Output
is written back in the original record order regardless of completion order.

`--repeat` re-judges a stratified sample a second time to measure stability. It
is stratified because most records are easy irrelevants, and a raw agreement
rate over all 507 would mostly measure how easy those are rather than how stable
the judgement is on the records that decide a verdict.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from judge import MODEL, RUBRIC_VERSION, judge_one, make_client
from replay import load_cache, load_run, records_for, keyword_arm, assert_identical

OUT = Path(__file__).resolve().parent / "out"
IN_RATE, OUT_RATE = 5.0 / 1e6, 25.0 / 1e6


def judge_all(tasks, client, workers: int):
    """tasks: list of (drug, Citation). Returns rows in the order given."""
    done = [None] * len(tasks)

    def one(i):
        drug, c = tasks[i]
        j = judge_one(c, drug, client)
        d = asdict(j)
        d["drug"] = drug
        done[i] = d
        n = sum(x is not None for x in done)
        if n % 25 == 0:
            print(f"  {n}/{len(tasks)} records judged", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, range(len(tasks))))
    return done


def stratified_sample(rows, n, seed=20261221):
    """Sample across stance and basis, so the easy irrelevants cannot dominate."""
    buckets = defaultdict(list)
    for r in rows:
        buckets[(r["stance"], r["basis"])].append(r)
    rng = random.Random(seed)
    out, keys = [], sorted(buckets)
    while len(out) < n and any(buckets[k] for k in keys):
        for k in keys:
            if buckets[k] and len(out) < n:
                out.append(buckets[k].pop(rng.randrange(len(buckets[k]))))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--repeat", type=int, default=0,
                    help="re-judge this many records a second time")
    ap.add_argument("--limit", type=int, default=0, help="first N compounds only")
    a = ap.parse_args()

    cache, run = load_cache(), load_run()
    client = make_client()
    drugs = sorted(run)[:a.limit] if a.limit else sorted(run)

    tasks = []
    for drug in drugs:
        records = records_for(drug, cache, run)
        checked = keyword_arm(drug, records, run)
        assert_identical(drug, checked, run)   # one shared record set, proven
        tasks += [(drug, c) for c in checked]
    print(f"{len(drugs)} compounds, {len(tasks)} records, rubric {RUBRIC_VERSION}",
          flush=True)

    rows = judge_all(tasks, client, a.workers)
    (OUT / f"full_{RUBRIC_VERSION}.json").write_text(json.dumps(rows, indent=2))

    rep = []
    if a.repeat:
        sample = stratified_sample([r for r in rows if not r["error"]], a.repeat)
        print(f"\nrepeating {len(sample)} records for a stability figure",
              flush=True)
        by = {(d, c.pmid or c.pmcid): (d, c)
              for d in drugs for c in records_for(d, cache, run)}
        rep = judge_all([by[(r["drug"], r["pmid"] or r["pmcid"])] for r in sample],
                        client, a.workers)
        (OUT / f"repeat_{RUBRIC_VERSION}.json").write_text(json.dumps(rep, indent=2))

    all_rows = rows + rep
    tin = sum(r["in_tokens"] for r in all_rows)
    tout = sum(r["out_tokens"] for r in all_rows)
    cost = tin * IN_RATE + tout * OUT_RATE
    usage = {"model": MODEL, "rubric": RUBRIC_VERSION, "records": len(rows),
             "repeated": len(rep), "input_tokens": tin, "output_tokens": tout,
             "cost_usd": round(cost, 2),
             "errors": sum(1 for r in all_rows if r["error"]),
             "quote_not_in_text": sum(1 for r in all_rows
                                      if r["quote_status"] == "NOT_IN_TEXT")}
    (OUT / f"usage_full_{RUBRIC_VERSION}.json").write_text(json.dumps(usage, indent=2))
    print(f"\nstance: {dict(Counter(r['stance'] for r in rows))}")
    print(f"errors: {usage['errors']}, quote not in text: "
          f"{usage['quote_not_in_text']}")
    print(f"cost: ${cost:.2f}")


if __name__ == "__main__":
    main()
