#!/usr/bin/env python3
"""Literature agent: cited rationales for hits, scored against decoys.

Two modes.

  --smoke    exercise Europe PMC and Open Targets, no LLM. Run this first.
  (default)  retrieve evidence for the top hits PLUS matched decoys, shuffled

!! THE --hits PANEL IS CIRCULAR AND MUST NOT BE USED FOR THE HEADLINE NUMBER !!
Labelling the top of 04_score.py's ranking as positives assumes that ranking is
right, and this project MEASURED that it is not: the connectivity statistic
correlates with the same statistic from a real experiment at r = +0.16 and its
top 20 recovers 2 of 20 at chance. So "top hits" are not known positives, and a
high AUROC off this panel would only show the agent reproducing a ranking
nobody can defend. Use a fixed panel with externally defined labels:
assets/evidence_panel.csv, 24 drugs with an approved NSCLC indication against
two decoy strata. The --hits path is kept for the smoke test only.
             and unlabelled, ask the model for a verdict on each, then score
             whether it separated them.

The decoy arm is the point. An LLM will write a plausible lung-cancer mechanism
for almost any molecule, so a well-written rationale is not evidence the hit is
good. Decoys are compounds matched on tier and library but scoring near zero.
If the agent cannot tell them from real hits, its prose proves nothing -- and
that is a reportable result, not a failure to hide.

Runs on CPU and needs outbound network, so run it on a LOGIN node, never inside
the Slurm array. Clinical trial status is deliberately NOT consulted here: it is
held out as the validation signal (see architecture-review.md section 4).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.agent import run_agent, run_single_pass  # noqa: E402
from cellgemma_screen.evidence import first_text, search_epmc  # noqa: E402

VERDICT_SCORE = {
    "STRONG": 3, "PLAUSIBLE": 2, "WEAK": 1, "INSUFFICIENT_EVIDENCE": 0,
}


def smoke() -> int:
    print("Europe PMC ...")
    cites = search_epmc('"osimertinib" AND "lung adenocarcinoma"', page_size=3)
    if not cites:
        print("  FAIL: no results (network blocked, or the API shape changed)")
        return 1
    for c in cites:
        print(f"  {c.pmid or c.pmcid}  {c.title[:70]}")

    print("\nOpen Targets ...")
    from cellgemma_screen.evidence import open_targets_association
    score = open_targets_association("ENSG00000146648")  # EGFR
    print(f"  EGFR vs LUAD association: {score}")
    if score is None:
        print("  WARN: Open Targets unreachable or the query shape changed.")
    print("\nSmoke test done.")
    return 0


def ask_llm(prompt: str, model: str) -> str:
    """One non-iterative call. Deliberately not a loop -- see the baselines."""
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    r = client.messages.create(
        model=model, max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return first_text(r)


def parse_verdict(text: str) -> tuple[str, str]:
    m = re.search(r"VERDICT:\s*([A-Z_]+)", text)
    verdict = m.group(1) if m else "UNPARSEABLE"
    return verdict, text


def run_arms(arms: dict, panel, llm, key: str) -> list[dict]:
    """Run each arm over the panel. Shared by the evaluation and the shortlist
    pass so the two cannot drift into asking the model different things."""
    records = []
    for arm_name, fn in arms.items():
        print(f"\n--- arm: {arm_name} ---")
        for r in panel.itertuples():
            res = fn(llm, r.drug)
            cites = [c for c in res.get("citations", []) if c.verified]
            verdict = res.get("verdict", "UNPARSEABLE")
            records.append({
                "arm": arm_name,
                "drug": r.drug,
                "label": int(getattr(r, "label", -1)),  # kept OUT of every prompt
                "score": float(getattr(r, key, float("nan"))),
                "moa": str(getattr(r, "moa", "")),
                "verdict": verdict,
                "verdict_num": VERDICT_SCORE.get(verdict, 0),
                "n_citations": len(cites),
                "n_dropped": res.get("n_dropped", 0),
                "rounds": res.get("round", 1),
                "rationale": res.get("rationale", ""),
                "citations": [c.url for c in cites],
                "trace": res.get("trace", []),
            })
            print(f"  {r.drug:<24} {verdict:<22} cites={len(cites)} "
                  f"dropped={res.get('n_dropped', 0)} rounds={res.get('round', 1)}")
    return records


def write_dossier(records: list[dict], path: Path) -> None:
    """Write the evidence itself, with the verdict as an annotation rather than
    the headline.

    The evaluation found the loop's weakness is *confidence*, not searching:
    it finds the right papers and then over-commits on the label. So the
    shortlist deliverable is the dossier -- what was found, with links -- and
    the verdict is printed beside it for orientation, not in place of it. A
    reader judging the degree from the citations is the intended use.
    """
    lines = ["# Evidence dossier for the selected candidates", "",
             "Produced by the graph loop, not the single pass. The loop is the "
             "worse classifier and the better evidence gatherer; a shortlist "
             "needs the second. See the README.", "",
             "**The verdict label is an annotation, not the finding.** The "
             "evaluation showed the loop's weakness is confidence rather than "
             "search: it surfaces the right papers and then over-commits on the "
             "label. Read the citations and judge the degree yourself.", ""]
    for rec in sorted(records, key=lambda r: -r["n_citations"]):
        lines += [f"## {rec['drug']}", ""]
        if rec.get("moa"):
            lines.append(f"Mechanism class: {rec['moa']}")
        lines += [f"Verdict (annotation only): **{rec['verdict']}** -- "
                  f"{rec['n_citations']} verified citations, "
                  f"{rec['n_dropped']} rejected by the verifier, "
                  f"{rec['rounds']} retrieval round(s)", ""]
        if rec["rationale"]:
            lines += [rec["rationale"], ""]
        if rec["citations"]:
            lines.append("Verified sources:")
            lines += [f"- {u}" for u in rec["citations"]]
        else:
            lines.append("No citation survived verification. That is a "
                         "statement about what this search found, not about "
                         "the compound.")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--hits", help="results/hits.csv from 04_score.py")
    ap.add_argument("--n-hits", type=int, default=20)
    ap.add_argument("--n-decoys", type=int, default=20)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--out", default="results/evidence.json")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--arm", choices=["graph", "baseline", "both"], default="both",
                    help="both runs the graph AND the single-pass baseline it must beat")
    # The shortlist pass is a different job from the evaluation and uses the
    # graph loop on purpose. See the README: the loop is the worse CLASSIFIER
    # and the better EVIDENCE GATHERER, and gathering is what a shortlist
    # needs. Thin evidence is the right answer often enough to win a
    # classification benchmark, and is exactly the wrong place to stop when
    # the question is "what is there to find about this compound".
    ap.add_argument("--candidates",
                    help="results/candidates.csv from 22_select_candidates.py: "
                         "run the final evidence pass over the selected set. "
                         "Forces the graph arm and writes a dossier.")
    ap.add_argument("--dossier", default="results/dossier.md",
                    help="markdown evidence dossier, written in --candidates "
                         "mode: the citations themselves rather than a label")
    args = ap.parse_args()

    if args.smoke:
        raise SystemExit(smoke())
    if args.candidates and args.hits:
        raise SystemExit("pass --candidates or --hits, not both: one is the "
                         "shortlist pass and the other is the evaluation")
    if not args.hits and not args.candidates:
        raise SystemExit("--hits or --candidates is required (or use --smoke)")

    if args.candidates:
        panel = pd.read_csv(args.candidates).assign(label=-1)
        key = "connectivity"
        print(f"shortlist pass over {len(panel)} selected candidates, graph arm "
              f"only. Labels are -1: there is no ground truth here, this is "
              f"evidence gathering, not classification.\n")
        llm = lambda prompt: ask_llm(prompt, args.model)  # noqa: E731
        records = run_arms({"graph": run_agent}, panel, llm, key)
        write_dossier(records, Path(args.dossier))
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(records, indent=1))
        print(f"\nwrote {out} and {args.dossier}")
        print("No AUROC is reported for this pass, because a shortlist has no "
              "labels to score against. Read the dossier.")
        return

    df = pd.read_csv(args.hits)
    key = "selectivity" if "selectivity" in df and df["selectivity"].notna().any() else "connectivity"
    df = df.sort_values(key, ascending=(key == "connectivity"))

    hits = df.head(args.n_hits).assign(label=1)

    # Decoys: middle of the distribution, where the method claims nothing.
    mid = len(df) // 2
    half = args.n_decoys // 2
    decoys = df.iloc[max(0, mid - half): mid + (args.n_decoys - half)].assign(label=0)

    panel = pd.concat([hits, decoys]).reset_index(drop=True)
    rng = random.Random(args.seed)
    order = list(range(len(panel)))
    rng.shuffle(order)
    panel = panel.iloc[order].reset_index(drop=True)
    print(f"blinded panel: {int(panel.label.sum())} hits + "
          f"{int((1 - panel.label).sum())} decoys, shuffled\n")

    llm = lambda prompt: ask_llm(prompt, args.model)  # noqa: E731

    arms = {"graph": run_agent} if args.arm == "graph" else (
        {"single_pass": run_single_pass} if args.arm == "baseline"
        else {"graph": run_agent, "single_pass": run_single_pass})

    records = run_arms(arms, panel, llm, key)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=1))

    res = pd.DataFrame(records)
    summary = {}

    print("\n=== agent evaluation ===")
    for arm in res.arm.unique():
        a = res[res.arm == arm]
        total = int(a.n_citations.sum() + a.n_dropped.sum())
        drop_rate = a.n_dropped.sum() / total if total else 0.0
        pos, neg = a[a.label == 1]["verdict_num"], a[a.label == 0]["verdict_num"]
        if len(pos) and len(neg):
            ranks = a["verdict_num"].rank()
            auroc = float(
                (ranks[a.label == 1].sum() - len(pos) * (len(pos) + 1) / 2)
                / (len(pos) * len(neg)))
        else:
            auroc = float("nan")
        summary[arm] = {
            "auroc": auroc, "hallucination_rate": float(drop_rate),
            "mean_verdict_hits": float(pos.mean()), "mean_verdict_decoys": float(neg.mean()),
            "mean_rounds": float(a.rounds.mean()), "llm_calls_proxy": int(a.rounds.sum()),
        }
        print(f"\n  [{arm}]")
        print(f"    AUROC hits vs decoys        : {auroc:.3f}")
        print(f"    citations dropped (unverif.): {drop_rate:.1%} "
              f"({int(a.n_dropped.sum())}/{total})")
        print(f"    mean verdict  hits / decoys : {pos.mean():.2f} / {neg.mean():.2f}")
        print(f"    mean retrieval rounds       : {a.rounds.mean():.2f}")

    Path(str(out).replace('.json', '_summary.json')).write_text(
        json.dumps(summary, indent=1))

    if {"graph", "single_pass"} <= set(summary):
        g, b = summary["graph"]["auroc"], summary["single_pass"]["auroc"]
        gc, bc = summary["graph"]["llm_calls_proxy"], summary["single_pass"]["llm_calls_proxy"]
        print(f"\n  graph {g:.3f} vs single-pass baseline {b:.3f} "
              f"(delta {g - b:+.3f}), at {gc} vs {bc} retrieval rounds")
        if g - b < 0.05:
            print("\n  The loop does not beat a single pass. Say so in the README and\n"
                  "  ship the baseline: a clean negative result about agent\n"
                  "  architectures, with a fair baseline, is worth more than a\n"
                  "  positive one nobody can reproduce.")
        else:
            print("\n  The loop beats the single-pass baseline. That delta, not the\n"
                  "  architecture diagram, is what justifies the agent.")

    best = max(summary.values(), key=lambda v: v["auroc"])["auroc"]
    if best < 0.6:
        print("\n  NOTE: no arm separates hits from decoys. The rationales are not\n"
              "  evidence, however well written. Report the AUROC, not the prose.")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
