#!/usr/bin/env python3
"""Compare the two literature indexes on the SAME queries, with no model calls.

Why this exists. The PubMed arm of the evidence pass kept four times as many of
the records it retrieved as the Europe PMC arm did (25.1% against 6.3%) while
retrieving a similar number, and the README cannot say "PubMed finds more
literature" until we know whether that is about the literature, about which
records each index returns first, or about this project's own verification
rule. Those three have different consequences: the first is a fact about
coverage, the second is a property of a search engine, and the third is a
property of our code and the most uncomfortable of the three, because it would
mean the "26 of 36 have essentially no published evidence" headline is partly a
statement about the verifier.

What it measures, per query: how many records each index returns, how many
identifiers they share, whether the shared ones come back in the same order,
how often an abstract is present and how long it is, and how many records
survive `verify_citation` against the drug the query names. No LLM is involved
and the whole run costs nothing but requests.

Europe PMC may be unreachable, as it was for most of 16 December. With
--epmc-cache the Europe PMC side is read from the query cache written by an
earlier run instead of fetched, which makes the comparison replayable but means
those records were retrieved at an earlier time. Say so when quoting it.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cellgemma_screen.evidence import (  # noqa: E402
    Citation, RetrievalFailed, search_epmc, search_pubmed, verify_citation,
)

# Round 1 is a fixed template, so the drug the query is about can be read back
# out of the query string. Later rounds are model-written and name a target
# instead, and nothing in the logged query identifies the compound, so they are
# skipped: a pass rate needs something to verify against.
DRUG_IN_QUERY = re.compile(r'^"([^"]+)"')


def load_cache(path: Path) -> dict[str, list[Citation]]:
    raw = json.loads(path.read_text())
    out = {}
    for key, recs in raw.items():
        out[key] = [Citation(pmid=r.get("pmid"), pmcid=r.get("pmcid"),
                             title=r.get("title", ""), year=r.get("year", ""),
                             journal=r.get("journal", ""),
                             abstract=r.get("abstract", "") or "",
                             source="europepmc")
                    for r in recs]
    return out


def ids(cites: list[Citation]) -> list[str]:
    return [c.pmid or c.pmcid or "" for c in cites]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epmc-cache", type=Path,
                    help="read the Europe PMC side from this query cache "
                         "instead of fetching it")
    ap.add_argument("--queries", type=Path,
                    help="a file of queries, one per line; defaults to the "
                         "drug-named queries found in the cache")
    ap.add_argument("--page-size", type=int, default=8)
    ap.add_argument("--epmc-title-abs", action="store_true",
                    help="wrap the Europe PMC query in TITLE_ABS, so it "
                         "searches titles and abstracts only. This is the "
                         "check for the leading explanation of the gap: "
                         "Europe PMC's default search covers full text, while "
                         "verify_citation reads the title and abstract, so a "
                         "paper that names the drug once in its reference list "
                         "is retrieved and then rejected. Needs Europe PMC up."
                    )
    ap.add_argument("--limit", type=int, default=0, help="first N queries only")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "index_comparison.json")
    a = ap.parse_args()

    cache = load_cache(a.epmc_cache) if a.epmc_cache else {}
    if a.queries:
        queries = [q.strip() for q in a.queries.read_text().splitlines() if q.strip()]
    elif cache:
        queries = [k.split(":", 1)[1] for k in cache
                   if DRUG_IN_QUERY.match(k.split(":", 1)[1])]
    else:
        raise SystemExit("give --queries or --epmc-cache")
    if a.limit:
        queries = queries[:a.limit]

    rows = []
    for q in queries:
        drug = DRUG_IN_QUERY.match(q).group(1)
        key = f"{a.page_size}:{q}"
        if cache:
            e = cache.get(key, [])
            if not e:
                continue
        else:
            eq = f'TITLE_ABS:({q})' if a.epmc_title_abs else q
            try:
                e = search_epmc(eq, page_size=a.page_size)
            except RetrievalFailed as exc:
                print(f"  SKIP {drug}: Europe PMC {exc}")
                continue
        try:
            p = search_pubmed(q, page_size=a.page_size)
        except RetrievalFailed as exc:
            print(f"  SKIP {drug}: PubMed {exc}")
            continue

        ei, pi = ids(e), ids(p)
        shared = [i for i in ei if i and i in pi]
        row = {
            "drug": drug, "query": q,
            "n_epmc": len(e), "n_pubmed": len(p),
            "shared": len(shared),
            "epmc_only": len([i for i in ei if i and i not in pi]),
            "pubmed_only": len([i for i in pi if i and i not in ei]),
            # Same records, same order? Compared on the shared identifiers
            # alone: if the sets overlap and the order does not, the verdict
            # depends on which eight came back first, which is a property of
            # the search engine and not of the literature.
            "same_order": [i for i in ei if i in shared]
                          == [i for i in pi if i in shared],
            "epmc_kept": sum(verify_citation(c, drug).verified for c in e),
            "pubmed_kept": sum(verify_citation(c, drug).verified for c in p),
            "epmc_empty": sum(not c.abstract for c in e),
            "pubmed_empty": sum(not c.abstract for c in p),
            "epmc_abstract_median": int(statistics.median(
                [len(c.abstract) for c in e] or [0])),
            "pubmed_abstract_median": int(statistics.median(
                [len(c.abstract) for c in p] or [0])),
        }
        rows.append(row)
        print(f"  {drug:<22} epmc {row['n_epmc']:>2} kept {row['epmc_kept']:>2} | "
              f"pubmed {row['n_pubmed']:>2} kept {row['pubmed_kept']:>2} | "
              f"shared {row['shared']:>2}"
              + ("" if row["same_order"] else "  (order differs)"))

    if not rows:
        print("no query could be compared")
        return 2

    te, tp = sum(r["n_epmc"] for r in rows), sum(r["n_pubmed"] for r in rows)
    ke, kp = sum(r["epmc_kept"] for r in rows), sum(r["pubmed_kept"] for r in rows)
    sh = sum(r["shared"] for r in rows)
    print(f"\n{len(rows)} queries compared")
    print(f"  retrieved  Europe PMC {te}   PubMed {tp}")
    print(f"  kept       Europe PMC {ke} ({100*ke/te:.1f}%)   "
          f"PubMed {kp} ({100*kp/tp:.1f}%)")
    print(f"  identifiers shared    {sh} of {te} Europe PMC records "
          f"({100*sh/te:.1f}%)")
    print(f"  order differs on      {sum(not r['same_order'] for r in rows)} "
          f"of {len(rows)} queries")
    print(f"  empty abstracts       Europe PMC "
          f"{sum(r['epmc_empty'] for r in rows)}   "
          f"PubMed {sum(r['pubmed_empty'] for r in rows)}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(
        {"queries": rows,
         "totals": {"n_queries": len(rows), "retrieved_epmc": te,
                    "retrieved_pubmed": tp, "kept_epmc": ke, "kept_pubmed": kp,
                    "shared_ids": sh,
                    "order_differs": sum(not r["same_order"] for r in rows)}},
        indent=1))
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
