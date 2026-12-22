"""Recompute the veto with relevance applied to BOTH sides of the ledger.

The first pass at this dropped population risk studies only. Those were found by
looking at what carried the single surviving veto, so dropping them could only
ever remove a veto, never create one. That is not a test. Applied stance-blind,
the same question removes more supporting records than opposing ones (22 against
10 in stage 1), so the honest version can move the answer either way.

Reported two ways on purpose: 'mechanical' drops every record the classifier
flags, with no human judgement anywhere in the loop; 'curated' additionally
restores the five the hand review found were flagged in error. If the two agree,
the adjudication did not decide the result.
"""
from __future__ import annotations
import json
from pathlib import Path
import answers_question as aq
from equal_depth import equal_depth_judgements
from veto import STRENGTH_WEIGHT, Signal, vetoed, CLASS_DISCOUNT

OUT = Path(__file__).resolve().parent / "out"
KEEP = json.loads((OUT / "adjudication.json").read_text())["keep_despite_flag"]


def _restored(r: dict) -> bool:
    for k in KEEP:
        drug, frag = k.split("|", 1)
        if r["drug"].upper() == drug.upper() and frag.lower() in r["title"].lower():
            return True
    return False


def signals(rows: list[dict]) -> dict[str, Signal]:
    """Raw per-basis weights; Signal applies CLASS_DISCOUNT in its properties."""
    acc: dict[str, dict[str, float]] = {}
    for r in rows:
        if r["stance"] not in ("supports", "opposes"):
            continue
        a = acc.setdefault(r["drug"], dict.fromkeys(
            ("support_compound", "oppose_compound", "support_class", "oppose_class"), 0.0))
        side = "support" if r["stance"] == "supports" else "oppose"
        scope = "compound" if r["basis"] == "compound" else "class"
        a[f"{side}_{scope}"] += STRENGTH_WEIGHT[r["strength"]]
    return {d: Signal(d, **a) for d, a in acc.items()}


def main() -> None:
    rows, nq = equal_depth_judgements()
    scored = [r for r in rows if r["stance"] in ("supports", "opposes")]
    print(f"equal-depth corpus: {len(rows)} records, {len(scored)} scored\n")

    arms = {
        "all records (the retracted result)": lambda r: True,
        "mechanical: drop every flagged record": lambda r: not aq.candidate_categories(r["title"], r.get("quote") or ""),
        "curated: drop flagged except 5 restored": lambda r: _restored(r) or not aq.candidate_categories(r["title"], r.get("quote") or ""),
    }
    results = {}
    for name, keep in arms.items():
        kept = [r for r in rows if keep(r)]
        sig = signals(kept)
        v = sorted(d for d, s in sig.items() if vetoed(s))
        results[name] = v
        ns = len([r for r in kept if r["stance"] in ("supports", "opposes")])
        print(f"{name}")
        print(f"   scored records kept: {ns}")
        print(f"   VETOED: {v or '(none)'}")
        # anything with meaningful opposition, vetoed or not
        near = [(d, s) for d, s in sig.items() if s.opposition >= 4.0]
        for d, s in sorted(near, key=lambda x: -x[1].opposition):
            mark = "VETOED" if vetoed(s) else "kept"
            print(f"     {d:14} oppose {s.opposition:5.1f} / support {s.support:5.1f}  {mark}")
        print()
    (OUT / "symmetric_veto.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
