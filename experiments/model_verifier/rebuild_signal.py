"""Rebuild evidence_signal.csv so its veto column states the FINAL decision.

The superseded file marked halcinonide, methacholine and travoprost as vetoed.
All three were retracted: they were artifacts of unequal retrieval depth. The
one veto that replaced them, caffeine, was then retracted too, because it rested
on population incidence studies. The final answer is that nothing is vetoed, and
a file sitting in out/ saying otherwise is the kind of thing that gets acted on
later by someone who reads the CSV and not the prose.

Columns are explicit about which corpus each number comes from, since the counts
and the decision are computed over different cuts and conflating them is how the
first wrong answer got out.
"""
from __future__ import annotations
import csv, json
from pathlib import Path
import answers_question as aq
from equal_depth import equal_depth_judgements
from symmetric_veto import signals, _restored
from veto import vetoed

OUT = Path(__file__).resolve().parent / "out"


def main() -> None:
    full = json.loads((OUT / "full_v2-strength.json").read_text())
    eq, _ = equal_depth_judgements()

    def keep(r: dict) -> bool:
        return _restored(r) or not aq.candidate_categories(r["title"], r.get("quote") or "")

    sig_eq = signals(eq)
    sig_rel = signals([r for r in eq if keep(r)])
    drugs = sorted({r["drug"] for r in full})

    rows = []
    for d in drugs:
        e, rl = sig_eq.get(d), sig_rel.get(d)
        rows.append({
            "drug": d,
            "n_records_all_rounds": sum(1 for r in full if r["drug"] == d),
            "n_scored_equal_depth": sum(1 for r in eq if r["drug"] == d and r["stance"] in ("supports", "opposes")),
            "n_flagged_off_question": sum(1 for r in eq if r["drug"] == d and not keep(r) and r["stance"] in ("supports", "opposes")),
            "opposition_equal_depth": round(e.opposition, 2) if e else 0.0,
            "support_equal_depth": round(e.support, 2) if e else 0.0,
            "opposition_relevance_filtered": round(rl.opposition, 2) if rl else 0.0,
            "support_relevance_filtered": round(rl.support, 2) if rl else 0.0,
            "vetoed_final": int(bool(rl and vetoed(rl))),
            "rubric": "v2-strength",
        })

    path = OUT / "evidence_signal.csv"
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n = sum(r["vetoed_final"] for r in rows)
    assert n == 0, f"expected no vetoes in the final answer, got {n}"
    print(f"wrote {path} with {len(rows)} compounds; vetoed_final sums to {n}")


if __name__ == "__main__":
    main()
