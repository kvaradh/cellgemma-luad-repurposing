#!/usr/bin/env python3
"""Literature agent: cited rationales for hits, scored against decoys.

Two modes.

  --smoke    exercise Europe PMC and Open Targets, no LLM. Run this first.
  (default)  retrieve evidence for the top hits PLUS matched decoys, shuffled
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
from cellgemma_screen.evidence import evidence_prompt, gather, search_epmc  # noqa: E402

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
    return r.content[0].text


def parse_verdict(text: str) -> tuple[str, str]:
    m = re.search(r"VERDICT:\s*([A-Z_]+)", text)
    verdict = m.group(1) if m else "UNPARSEABLE"
    return verdict, text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--hits", help="results/hits.csv from 04_score.py")
    ap.add_argument("--n-hits", type=int, default=20)
    ap.add_argument("--n-decoys", type=int, default=20)
    ap.add_argument("--model", default="claude-opus-4-5")
    ap.add_argument("--out", default="results/evidence.json")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    if args.smoke:
        raise SystemExit(smoke())
    if not args.hits:
        raise SystemExit("--hits is required (or use --smoke)")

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

    records = []
    for r in panel.itertuples():
        ev = gather(r.drug)
        n_ok = len(ev.verified_citations)
        if n_ok == 0:
            verdict, text = "INSUFFICIENT_EVIDENCE", "(no verified citations)"
        else:
            verdict, text = parse_verdict(ask_llm(evidence_prompt(ev), args.model))
        records.append({
            "drug": r.drug,
            "label": int(r.label),           # kept OUT of the prompt
            "score": float(getattr(r, key)),
            "verdict": verdict,
            "verdict_num": VERDICT_SCORE.get(verdict, 0),
            "n_citations": n_ok,
            "n_dropped": ev.n_dropped,
            "rationale": text,
            "citations": [c.url for c in ev.verified_citations],
        })
        print(f"  {r.drug:<24} {verdict:<22} cites={n_ok} dropped={ev.n_dropped}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=1))

    res = pd.DataFrame(records)
    total_cites = int(res.n_citations.sum() + res.n_dropped.sum())
    drop_rate = res.n_dropped.sum() / total_cites if total_cites else 0.0

    # AUROC of verdict vs. true label, by the rank-sum identity.
    pos = res[res.label == 1]["verdict_num"]
    neg = res[res.label == 0]["verdict_num"]
    if len(pos) and len(neg):
        ranks = res["verdict_num"].rank()
        auroc = (ranks[res.label == 1].sum() - len(pos) * (len(pos) + 1) / 2) / (
            len(pos) * len(neg))
    else:
        auroc = float("nan")

    print(f"\n=== agent evaluation ===")
    print(f"  citations dropped as unverifiable: {drop_rate:.1%} "
          f"({int(res.n_dropped.sum())}/{total_cites})")
    print(f"  mean verdict, hits   : {pos.mean():.2f}")
    print(f"  mean verdict, decoys : {neg.mean():.2f}")
    print(f"  AUROC hits vs decoys : {auroc:.3f}")
    print()
    if auroc < 0.6:
        print("  The agent does NOT separate hits from decoys. Its rationales are\n"
              "  not evidence. Report this number in the README rather than the\n"
              "  rationales -- a clean negative result about agent architectures is\n"
              "  worth more than prose nobody can check.")
    else:
        print("  The agent separates hits from decoys. The rationales carry signal,\n"
              "  and this AUROC is what licenses quoting them.")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
