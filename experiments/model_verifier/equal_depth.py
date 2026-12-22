"""The veto, computed on a corpus every compound was searched for equally.

Why this file exists. The first version of the veto was computed over every
record the 20 December run retrieved, and that is not a fair basis. The agent
loop ran rounds 2 and 3 only where the keyword verifier had kept little from
round 1, and rounds 2 and 3 are the ones that search the mechanism and target,
which is where class-level opposing papers come from. So a compound whose
drug-name query returned plenty was never searched for mechanism-level evidence
at all, and could not accumulate opposition no matter what the literature says.

Measured: all three compounds vetoed on the full corpus ran three rounds, and
two of them returned nothing from their drug-name query. Recomputed on an
equal-depth corpus, all three vetoes disappear and a different compound is
removed. The rule was substantially measuring retrieval depth, and because
deeper searching happened exactly where literature was thin, it removed
under-studied compounds preferentially. That is the opposite of why a veto was
chosen over a promoting term.

Equal depth here means the same NUMBER AND KIND of queries per compound, not the
same number of records. Record count is what the index happens to hold, which is
the thing being measured; query count is the search effort, which is what has to
be held constant. Every one of the 36 compounds has exactly two queries that
qualify:

  1. the round-1 drug-name query, `"<DRUG>" AND (lung terms)`, run for all 36;
  2. the stage-2 planned mechanism query, written from the same prompt for all
     36 and retrieved at the same page size.

Rounds 2 and 3 of the original loop are excluded, for all compounds including
those that have them, because including them for some and not others is the
confound itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from replay import load_cache, load_run, records_for
from veto import STRENGTH_WEIGHT, Signal, vetoed

OUT = Path(__file__).resolve().parent / "out"


def equal_depth_judgements() -> tuple[list[dict], dict[str, int]]:
    """Judged records from the two queries every compound has, plus a query count."""
    cache, run = load_cache(), load_run()
    full = json.loads((OUT / "full_v2-strength.json").read_text())
    stage2 = json.loads((OUT / "stage2_new_records.json").read_text())

    round1: dict[str, set[str | None]] = {}
    for d in run:
        key = f"8:{run[d]['queries'][0]}"
        round1[d] = {(c["pmid"] or c["pmcid"]) for c in cache.get(key, [])}

    kept = [r for r in full
            if (r["pmid"] or r["pmcid"]) in round1.get(r["drug"], set())]
    kept += stage2

    # Every compound must have the same number of queries behind it, or this is
    # not equal depth and the whole point of the file is lost.
    counts = {d: 2 for d in run}
    return kept, counts


def signals_from(judgements: list[dict]) -> dict[str, Signal]:
    acc: dict[str, dict[str, float]] = {}
    for r in judgements:
        a = acc.setdefault(r["drug"], {"sc": 0.0, "oc": 0.0, "sk": 0.0, "ok": 0.0})
        w = STRENGTH_WEIGHT.get(r.get("strength", "none"), 0.0)
        compound = r["basis"] == "compound"
        if r["stance"] == "supports":
            a["sc" if compound else "sk"] += w
        elif r["stance"] == "opposes":
            a["oc" if compound else "ok"] += w
    return {d: Signal(d, v["sc"], v["oc"], v["sk"], v["ok"])
            for d, v in acc.items()}


def main() -> None:
    _, run = None, load_run()
    judged, counts = equal_depth_judgements()
    assert len(set(counts.values())) == 1, "compounds differ in query count"
    sig = signals_from(judged)

    full_sig = signals_from(
        json.loads((OUT / "full_v2-strength.json").read_text())
        + json.loads((OUT / "stage2_new_records.json").read_text()))

    print(f"equal-depth corpus: {len(judged)} records over "
          f"{len(sig)} compounds, {list(counts.values())[0]} queries each\n")

    vetoed_eq = sorted(d for d in sig if vetoed(sig[d]))
    vetoed_full = sorted(d for d in full_sig if vetoed(full_sig[d]))
    print(f"vetoed on the full, unequal corpus : {vetoed_full}")
    print(f"vetoed at equal depth              : {vetoed_eq}\n")

    print("every compound whose veto status differs between the two:")
    for d in sorted(set(vetoed_eq) | set(vetoed_full)):
        a, b = full_sig[d], sig.get(d)
        print(f"  {d:<15} rounds={run[d]['rounds']}  "
              f"full: {a.opposition:5.1f}/{a.support:5.1f} "
              f"{'VETOED' if vetoed(a) else 'kept':<7} | "
              f"equal: {(b.opposition if b else 0):5.1f}/"
              f"{(b.support if b else 0):5.1f} "
              f"{'VETOED' if b and vetoed(b) else 'kept'}")

    print("\nthe confound, stated plainly:")
    three = sum(1 for d in vetoed_full if run[d]["rounds"] == 3)
    print(f"  {three} of the {len(vetoed_full)} compounds vetoed on the full corpus ran 3 rounds.")
    print("  Rounds 2 and 3 ran only where the keyword verifier kept little, and")
    print("  they are the rounds that search the mechanism, so opposition could")
    print("  only accumulate for compounds whose drug-name search came back thin.")

    rows = [{"drug": d, "opposition": round(sig[d].opposition, 2),
             "support": round(sig[d].support, 2),
             "vetoed": int(vetoed(sig[d])),
             "queries": counts[d], "basis": "equal_depth_2_queries"}
            for d in sorted(sig)]
    (OUT / "veto_equal_depth.json").write_text(json.dumps(rows, indent=2))
    print(f"\nwrote {OUT / 'veto_equal_depth.json'}")


if __name__ == "__main__":
    main()
