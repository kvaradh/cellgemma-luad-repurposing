#!/usr/bin/env python3
"""Build the diversified candidate set. CPU only -- no GPU, no LLM, no network.

This is the step that decides which compounds the evidence agent evaluates, and
it deliberately does **not** sort the library by reversal score. That rule was
measured in this repository and it is at chance (see README, "the ranking step
does not work"), so the shortlist is built as a mechanism- and scaffold-diverse
panel instead, with the predicted response as one input among several.

    python scripts/22_select_candidates.py \
        --scored results/hits.csv \
        --run-dir runs/discovery \
        --library data/library_hub.parquet \
        --n 24 --out results/candidates.csv

Inputs
  --scored    the table 04_score.py writes (connectivity, iqr, scorable, ...)
  --run-dir   the cached rankings, needed to compute coherence and the generic
              fraction from the predicted response itself
  --library   the Repurposing Hub table, for curated moa and target
  --genotype  optional: per-compound KRAS-allele delta from the genotype arm

Coherence is computed against the compound's own curated target symbols, and
optionally against pathway gene sets passed with --pathways (GMT format: name,
description, then gene symbols, tab separated). **This is a proxy and it is a
weak one**: a transcriptional response does not have to move the target's own
transcript, so a coherent drug can score 0.0. It is used as one weighted input
and never as a filter, and compounds with no annotation are selected on the
other inputs rather than discarded. Pass --pathways to make it meaningful.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.scoring import signed_ranking  # noqa: E402
from cellgemma_screen.selection import (  # noqa: E402
    Candidate, coherence, generic_fraction, select,
)


def read_table(path: str) -> pd.DataFrame:
    return (pd.read_csv(path) if str(path).endswith(".csv")
            else pd.read_parquet(path))


def load_rankings(run_dir: Path) -> dict[str, list[list[str]]]:
    out: dict[str, list[list[str]]] = defaultdict(list)
    files = sorted(run_dir.rglob("*.jsonl"))
    if not files:
        sys.exit(f"no cached rankings under {run_dir} -- run 03_run_screen.py first")
    for f in files:
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            ranked = signed_ranking([(g, s) for g, s in rec["ranked"]])
            if ranked:
                out[rec["drug"]["name"]].append(ranked)
    return out


def load_pathways(path: str | None) -> dict[str, set[str]]:
    """GMT: set name, description, then gene symbols, tab separated."""
    if not path:
        return {}
    sets = {}
    for line in Path(path).read_text().splitlines():
        parts = line.rstrip("\n").split("\t")
        if len(parts) > 2:
            sets[parts[0]] = {g.strip().upper() for g in parts[2:] if g.strip()}
    print(f"loaded {len(sets)} pathway gene sets")
    return sets


def expected_genes(target_field: str, pathways: dict[str, set[str]]) -> set[str]:
    """The genes a coherent response for this drug would touch.

    Starts from the curated target symbols, then adds any pathway gene set whose
    name mentions one of them. Both halves are explicit so a reader can see what
    the coherence number is actually measuring.
    """
    targets = {t.strip().upper() for t in target_field.replace(";", "|")
               .replace(",", "|").split("|") if t.strip()}
    genes = set(targets)
    for name, members in pathways.items():
        upper = name.upper()
        if any(t and t in upper for t in targets) or targets & members:
            genes |= members
    return genes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scored", required=True, help="table from 04_score.py")
    ap.add_argument("--run-dir", required=True, help="cached rankings")
    ap.add_argument("--library", help="Hub table with moa and target")
    ap.add_argument("--genotype", help="csv: drug,genotype_delta")
    ap.add_argument("--pathways", help="GMT gene sets for coherence")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--per-moa", type=int, default=2)
    ap.add_argument("--per-scaffold", type=int, default=1)
    ap.add_argument("--generic-top", type=int, default=100,
                    help="how much of the response counts as its strong part")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rejected-out", help="write the rejection reasons too")
    a = ap.parse_args()

    scored = read_table(a.scored)
    rankings = load_rankings(Path(a.run_dir))
    pathways = load_pathways(a.pathways)

    ann = {}
    if a.library:
        lib = read_table(a.library)
        for _, r in lib.iterrows():
            ann[str(r["name"])] = (
                str(r.get("moa") or ""), str(r.get("target") or ""),
                str(r.get("skeleton") or r.get("inchikey") or "")[:14],
            )
    geno = {}
    if a.genotype:
        g = read_table(a.genotype)
        geno = dict(zip(g["drug"].astype(str), g["genotype_delta"].astype(float)))

    cands, no_ann = [], 0
    for _, row in scored.iterrows():
        drug = str(row["drug"])
        moa, target, skeleton = ann.get(drug, ("", "", ""))
        if not moa:
            no_ann += 1
        draws = rankings.get(drug, [])
        if draws:
            expected = expected_genes(target, pathways)
            coh = (sum(coherence(d, expected) for d in draws) / len(draws)
                   if expected else 0.0)
            gen = sum(generic_fraction(d, a.generic_top) for d in draws) / len(draws)
        else:
            coh, gen = 0.0, 0.0
        cands.append(Candidate(
            name=drug,
            skeleton=skeleton or drug,     # never collapse two drugs into one
            moa=moa or "unannotated",
            target=target,
            connectivity=float(row.get("connectivity", float("nan"))),
            iqr=float(row.get("iqr", float("nan"))),
            scorable=bool(row.get("scorable", False)),
            sign_consistency=float(row.get("sign_consistency", 1.0)),
            coherence=coh,
            generic_fraction=gen,
            genotype_delta=geno.get(drug),
            evidence_class=str(row.get("tier", "C?")),
        ))

    if no_ann:
        print(f"{no_ann} of {len(cands)} compounds have no curated mechanism; "
              "they compete in the 'unannotated' class rather than being dropped")

    sel = select(cands, n=a.n, per_moa=a.per_moa, per_scaffold=a.per_scaffold)
    cov = sel.coverage()
    print(f"\nselected {cov['n']} compounds across {cov['moa_classes']} "
          f"mechanism classes and {cov['scaffolds']} scaffolds "
          f"(mechanism entropy {cov['moa_entropy']:.2f} of 1.0)")
    if not sel.picked:
        sys.exit("nothing was selectable -- check that --scored has scorable rows")

    out = pd.DataFrame([{
        "drug": c.name, "moa": c.moa, "target": c.target,
        "skeleton": c.skeleton, "coherence": round(c.coherence, 4),
        "generic_fraction": round(c.generic_fraction, 4),
        "connectivity": c.connectivity, "iqr": c.iqr,
        "genotype_delta": c.genotype_delta, "tier": c.evidence_class,
        "why": sel.reasons[c.name],
    } for c in sel.picked])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.out, index=False)
    print(f"wrote {a.out}")

    # The reversal ranking is reported beside the set, never as the selector.
    # Printing both is how a reader sees that the two disagree, which is the
    # measured result rather than an accident.
    ranked_by_score = (scored[scored.get("scorable", False) == True]
                       .sort_values("connectivity").head(a.n)["drug"].tolist())
    overlap = len(set(ranked_by_score) & set(out["drug"]))
    print(f"overlap with a top-{a.n} by reversal score: {overlap} compounds "
          f"({overlap / max(1, a.n):.0%}). The ranking is reported, not used.")

    if a.rejected_out:
        pd.DataFrame([{"drug": k, "reason": v}
                      for k, v in sorted(sel.rejected.items())]
                     ).to_csv(a.rejected_out, index=False)
        print(f"wrote {a.rejected_out}")


if __name__ == "__main__":
    main()
