#!/usr/bin/env python3
"""Is Europe PMC healthy enough to start the shortlist pass?

The shortlist pass takes about an hour for 24 candidates and every candidate
begins with a literature search. Europe PMC returned HTTP 503 in stretches on
15 and 16 December 2026, so the question "can we start now" is a real one and
is cheaper to answer in ten seconds than to discover forty minutes in.

    python3 scripts/29_pmc_health.py            # check and print a verdict
    python3 scripts/29_pmc_health.py --quiet    # one line, for a cron or a loop

NO MODEL CALLS. A handful of GETs against a public API: it costs nothing and
can be rerun as often as you like while you wait for the service to come back.

WHAT THIS SCRIPT IS CAREFUL ABOUT -- it is the failure this whole evening has
been about. Three different things look identical if you only count records:

  1. the service is down            -> transport error or 5xx
  2. the service answered and the   -> HTTP 200, zero records, and that is the
     literature genuinely has          correct answer
     nothing
  3. the service answers but has    -> HTTP 200, zero records, for a query that
     stopped returning records         cannot honestly be empty

So the probes are queries with large, certain literature (a floor is asserted
for each) AND one control query that MUST come back empty. If the probes are
full and the control is empty, the service is discriminating. If the probes are
empty too, case 3 is reported in its own words, because treating that as "no
literature" is exactly how a real candidate gets buried.

The retrieval cache is bypassed on purpose: a cached answer would make a dead
service look perfect. Each probe gets ONE attempt, not the four that
search_epmc uses, because the retries are what we are trying to measure the
need for.

Exit status: 0 healthy, 1 degraded (start anyway), 2 wait and recheck.
"""
from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests  # noqa: E402

from cellgemma_screen.evidence import (  # noqa: E402
    EPMC, HEADERS, NCBI_TOOL, PUBMED)

# The round-1 template from the agent, with drugs whose lung-cancer literature
# runs to thousands of papers. If one of these comes back empty, the service is
# wrong, not the drug.
_TEMPLATE = '"{}" AND ("lung adenocarcinoma" OR NSCLC OR "lung cancer")'
PROBES: list[tuple[str, str, int]] = [
    ("osimertinib", _TEMPLATE.format("osimertinib"), 5),
    ("docetaxel", _TEMPLATE.format("docetaxel"), 5),
    ("venetoclax", _TEMPLATE.format("venetoclax"), 3),
    ("EGFR target query", '("EGFR" OR "EGFR T790M") AND "lung adenocarcinoma"', 5),
]

# Must return nothing. A compound that does not exist, in the same query shape
# as the real ones, so a service that has started answering everything with an
# empty result set is caught rather than believed.
CONTROL = ("nonexistent compound",
           _TEMPLATE.format("zzqxnotadrug7781"))

PAGE_SIZE = 8


def probe(query: str, timeout: float = 30.0) -> dict:
    """One GET, no retries, no cache. Returns what happened, never raises."""
    t0 = time.monotonic()
    try:
        r = requests.get(
            f"{EPMC}/search",
            params={"query": query, "format": "json",
                    "pageSize": PAGE_SIZE, "resultType": "core"},
            headers=HEADERS,
            timeout=timeout,
        )
        dt = time.monotonic() - t0
        if r.status_code != 200:
            return {"ok": False, "status": r.status_code, "seconds": dt,
                    "error": f"HTTP {r.status_code}"}
        recs = r.json().get("resultList", {}).get("result", [])
        return {"ok": True, "status": 200, "seconds": dt, "n": len(recs)}
    except Exception as e:                                   # noqa: BLE001
        return {"ok": False, "status": None,
                "seconds": time.monotonic() - t0,
                "error": f"{type(e).__name__}: {e}"}



def fallback_probe(timeout: int = 20) -> tuple[bool, str]:
    """Is the second index answering? One probe and one control, as above.

    Called only when Europe PMC has failed outright, because that is the only
    moment the answer changes what anyone should do. The same two-part logic
    applies: a probe with certain literature has to return records AND a
    nonsense query has to return none, since an index answering everything
    with nothing is the state that writes a real candidate up as unstudied.
    """
    import json as _json
    base = f"{PUBMED}/esearch.fcgi"

    def hits(term: str) -> int | None:
        try:
            r = requests.get(base, params={"db": "pubmed", "term": term,
                                           "retmax": 5, "retmode": "json",
                                           "tool": NCBI_TOOL},
                             headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return len(_json.loads(r.text)["esearchresult"]["idlist"])
        except Exception:                            # noqa: BLE001
            return None

    probe = hits(_TEMPLATE.format("osimertinib"))
    if probe is None:
        return False, "PubMed did not answer either"
    if probe == 0:
        return False, ("PubMed answered but returned nothing for a query with "
                       "thousands of papers behind it, which is the state that "
                       "looks like absent literature")
    ctrl = hits(CONTROL[1])
    if ctrl is None:
        return True, (f"PubMed answered the probe with {probe} records; its "
                      f"control query did not answer, so the empty-record "
                      f"check could not be made")
    if ctrl:
        return True, (f"PubMed answered the probe with {probe} records, but its "
                      f"control query returned {ctrl}, which should be zero")
    return True, f"PubMed answered: {probe} records, control correctly empty"


def check() -> tuple[int, list[str]]:
    """Run every probe. Returns (exit status, lines to print)."""
    out: list[str] = []
    results = []
    for name, query, floor in PROBES:
        res = probe(query)
        results.append((name, floor, res))
        if res["ok"]:
            mark = "ok " if res["n"] >= floor else "EMPTY"
            out.append(f"  {mark} {name:<20} {res['n']}/{PAGE_SIZE} records "
                       f"(>={floor} expected)  {res['seconds']:.1f}s")
        else:
            out.append(f"  FAIL {name:<20} {res['error']}  "
                       f"{res['seconds']:.1f}s")

    # The control gets a shorter timeout than the probes. A term with no index
    # hits sends Europe PMC to what looks like a full scan -- measured at over
    # 30s on 16 December while every real query answered in seconds -- so a slow
    # control says nothing about whether the pass can run.
    ctrl_name, ctrl_query = CONTROL
    ctrl = probe(ctrl_query, timeout=15.0)
    if ctrl["ok"]:
        out.append(f"  {'ok ' if ctrl['n'] == 0 else 'ODD'} {ctrl_name:<20} "
                   f"{ctrl['n']} records (0 expected)  {ctrl['seconds']:.1f}s")
    else:
        out.append(f"  ---  {ctrl_name:<20} not answered ({ctrl['error']}); "
                   f"the empty-record check could not be made")

    reached = [r for _, _, r in results if r["ok"]]
    failed = [r for _, _, r in results if not r["ok"]]
    http5xx = [r for r in failed if (r["status"] or 0) >= 500]
    full = [r for name, floor, r in results if r["ok"] and r["n"] >= floor]
    empty = [r for name, floor, r in results if r["ok"] and r["n"] < floor]

    out.append("")
    out.append(f"  reached {len(reached)}/{len(PROBES)}, "
               f"{len(http5xx)} returned 5xx, "
               f"{len(failed) - len(http5xx)} failed another way")
    if reached:
        lat = [r["seconds"] for r in reached]
        out.append(f"  latency median {statistics.median(lat):.1f}s, "
                   f"max {max(lat):.1f}s")

    # The verdict, in words, because a status line nobody can act on is not
    # worth printing.
    out.append("")
    if not reached:
        # Europe PMC being down is no longer the end of the question: there is
        # a second index, and whether IT answers decides what to do next.
        fb_ok, fb_line = fallback_probe()
        out.append(f"  fallback: {fb_line}")
        out.append("")
        if fb_ok:
            out.append("VERDICT: START, DEGRADED. Europe PMC was not reachable "
                       "at all, but PubMed answered.")
            out.append("  The run will fall through to PubMed, which is a "
                       "DIFFERENT CORPUS: its results are not a repeat of a "
                       "Europe PMC run and every citation records which index "
                       "it came from.")
            return 1, out
        out.append("VERDICT: DO NOT START. Neither Europe PMC nor PubMed was "
                   "reachable.")
        out.append("  Every candidate would become a retrieval failure. Wait ten "
                   "minutes and run this again.")
        return 2, out
    if full and empty:
        out.append("VERDICT: START, DEGRADED. Some queries answered and some "
                   "did not.")
        out.append("  Failures become ERROR rows and a rerun pays only for "
                   "those, so running now is cheaper than waiting.")
        out.append("  Expect to run the pass twice.")
        return 1, out
    if not full:
        out.append("VERDICT: DO NOT START. The service answered but returned no "
                   "records for queries that cannot be empty.")
        out.append("  This is the dangerous state: searches 'succeed' with "
                   "nothing in them, so a real candidate gets written up as "
                   "having no literature. Nothing in the pipeline can tell this "
                   "apart from a genuinely unstudied compound.")
        return 2, out
    if ctrl["ok"] and ctrl["n"] > 0:
        out.append("VERDICT: START, DEGRADED. The probes are full, but the "
                   "control query that should be empty returned records.")
        out.append("  The query syntax may not be being honoured. Read the first "
                   "few dossier citations before trusting the pass.")
        return 1, out
    if len(failed) > len(PROBES) / 2:
        # Measured 16 December: three of four probes timed out while one
        # answered in 15s, minutes after all four answered in under 10s. A
        # candidate that fails every round is an ERROR row, and a pass that is
        # mostly ERROR rows has to be run again from almost nothing.
        out.append("VERDICT: WAIT. More queries failed than succeeded "
                   f"({len(failed)} of {len(PROBES)}).")
        out.append("  The pass would run, but most candidates would come back "
                   "as ERROR rows and the rerun would cost nearly the full "
                   "hour again. Wait ten minutes and check once more.")
        out.append("  If it stays like this, start it anyway rather than miss "
                   "the deadline -- the journal means no work is lost.")
        return 2, out
    if failed:
        out.append("VERDICT: START, DEGRADED. Everything that answered answered "
                   "properly, but not everything answered.")
        out.append("  Expect to run the pass twice; the journal resumes, so the "
                   "rerun pays only for the failures.")
        return 1, out
    lat = [r["seconds"] for r in reached]
    if statistics.median(lat) > 8.0:
        out.append("VERDICT: START, DEGRADED. Every query answered correctly but "
                   "the service is slow.")
        out.append(f"  At {statistics.median(lat):.0f}s a search and up to 3 "
                   "rounds a candidate, 24 candidates will take well over an "
                   "hour. Start it and leave it.")
        return 1, out
    if ctrl["ok"]:
        out.append("VERDICT: START. Europe PMC is answering, the records are "
                   "there, and the control query is correctly empty.")
        return 0, out
    # Every real query answered correctly, so the pass can run. But the one
    # check that would catch a service answering everything with an empty
    # result set did not complete, and saying otherwise would be a lie about
    # the only thing this script exists to establish.
    out.append("VERDICT: START. Every known-good query answered with full "
               "records.")
    out.append("  The control query did not answer, so the empty-record check "
               "was not made. The probes being full is the stronger signal "
               "anyway: a service returning nothing would have shown up there.")
    return 0, out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quiet", action="store_true",
                    help="print the verdict line only")
    args = ap.parse_args()

    if not args.quiet:
        print(f"Europe PMC health check -- {len(PROBES)} known-good queries "
              f"plus 1 control that must be empty.")
        print("No model calls, no cache. Rerun as often as you like.\n")
    status, lines = check()
    if args.quiet:
        print([ln for ln in lines if ln.startswith("VERDICT")][0])
    else:
        print("\n".join(lines))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
