"""Rebuild, from the frozen cache alone, the exact record set tonight's verifier saw.

Nothing here may reach the network. The cache is a frozen copy; a miss raises
rather than falling back to a search, because a single re-retrieved query would
make the two arms differ by more than the verifier, which is the one thing this
comparison exists to hold fixed.
"""

import os
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CELLGEMMA_REPO", HERE.parent.parent))
CACHE = HERE / "cache_frozen.json"
RUN_JSONL = Path(os.environ.get("RUN_JSONL", REPO / "results" / "full2201" / "evidence.jsonl"))

sys.path.insert(0, str(REPO))
from cellgemma_screen.evidence import Citation, verify_citation  # noqa: E402


class CacheMiss(RuntimeError):
    """A query tonight's run served from the cache is not in the frozen copy."""


def load_cache() -> dict[str, list[dict]]:
    return json.loads(CACHE.read_text())


def load_run() -> dict[str, dict]:
    return {json.loads(l)["drug"]: json.loads(l) for l in RUN_JSONL.open()}


def records_for(drug: str, cache: dict, run: dict) -> list[Citation]:
    """The retrieved records for one drug, in the order the agent accumulated them.

    Dedup key is `pmid or pmcid`, which is the agent's own key in the retrieve
    step. Using title as a fallback key here would NOT match the agent and
    would silently change the record count.
    """
    rec = run[drug]
    out: list[Citation] = []
    seen: set[str | None] = set()
    for q in rec["queries"]:
        key = f"8:{q}"
        if key not in cache:
            raise CacheMiss(f"{drug}: {q!r}")
        for raw in cache[key]:
            c = Citation(**raw)
            ident = c.pmid or c.pmcid
            if ident in seen:
                continue
            seen.add(ident)
            out.append(c)
    return out


def keyword_arm(drug: str, records: list[Citation], run: dict) -> list[Citation]:
    """Re-run the committed keyword verifier over those records.

    `targets` is [] for every candidate in this run, so verify_citation is
    called the way the run called it: drug name plus a lung term, with no
    target-level rescue.
    """
    targets = run[drug].get("targets_supplied") or []
    checked = [verify_citation(Citation(**{**c.__dict__, "verified": False,
                                           "reason": "", "basis": ""}),
                               drug, targets)
               for c in records]
    return checked


def assert_identical(drug: str, checked: list[Citation], run: dict) -> None:
    """The replayed kept set must BE tonight's kept set, not merely match in size."""
    rec = run[drug]
    kept = [c for c in checked if c.verified]
    got = sorted(c.url for c in kept)
    want = sorted(rec["citations"])
    if got != want:
        raise AssertionError(
            f"{drug}: replayed kept set differs from the run.\n"
            f"  only in replay: {sorted(set(got) - set(want))}\n"
            f"  only in run:    {sorted(set(want) - set(got))}")
    n_drop = sum(1 for c in checked if not c.verified)
    if n_drop != rec["n_dropped"]:
        raise AssertionError(
            f"{drug}: dropped {n_drop}, run says {rec['n_dropped']}")


if __name__ == "__main__":
    cache, run = load_cache(), load_run()
    drugs = sys.argv[1:] or sorted(run)
    total = 0
    for d in drugs:
        recs = records_for(d, cache, run)
        checked = keyword_arm(d, recs, run)
        assert_identical(d, checked, run)
        kept = sum(1 for c in checked if c.verified)
        no_abs = sum(1 for c in recs if not c.abstract.strip())
        total += len(recs)
        print(f"{d:<22} records={len(recs):>3} kept={kept:>2} "
              f"dropped={len(recs) - kept:>2} no_abstract={no_abs}  IDENTICAL")
    print(f"\n{len(drugs)} compounds, {total} retrieved records, "
          f"every kept set identical to the run.")
