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
from cellgemma_screen.scoring import signed_ranking, signed_tokens  # noqa: E402
from cellgemma_screen.selection import (  # noqa: E402
    Candidate, chosen_within_class, coherence, drug_key, funnel,
    generic_fraction, screened_note, select, selectivity_note, thin_classes,
)


def read_table(path: str) -> pd.DataFrame:
    return (pd.read_csv(path) if str(path).endswith(".csv")
            else pd.read_parquet(path))


def load_rankings(run_dir: Path
                  ) -> tuple[dict[str, list[list[str]]],
                             dict[str, list[list[str]]]]:
    """Cached per-draw rankings, in both layouts the callers need.

    The first dict holds `signed_ranking` output, bare names with the direction
    carried by position, which is what `generic_fraction` and the connectivity
    statistic read. The second holds `signed_tokens`, the same order with the
    direction in each token, which is what `coherence` needs: handed the first
    layout it reads every gene as up-regulated and returns 0.0 for every
    compound without complaining.
    """
    out: dict[str, list[list[str]]] = defaultdict(list)
    signed: dict[str, list[list[str]]] = defaultdict(list)
    files = sorted(run_dir.rglob("*.jsonl"))
    if not files:
        sys.exit(f"no cached rankings under {run_dir} -- run 03_run_screen.py first")
    for f in files:
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            pairs = [(g, s) for g, s in rec["ranked"]]
            ranked = signed_ranking(pairs)
            if ranked:
                key = drug_key(rec["drug"]["name"])
                out[key].append(ranked)
                signed[key].append(signed_tokens(pairs))
    return out, signed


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
    ap.add_argument("--n", type=int, default=36,
                    help="shortlist size; the submitted run used 36")
    ap.add_argument("--per-moa", type=int, default=2)
    ap.add_argument("--per-scaffold", type=int, default=1)
    ap.add_argument("--generic-top", type=int, default=100,
                    help="how much of the response counts as its strong part")
    ap.add_argument("--library-size", type=int,
                    help="compounds in the FULL library, when --scored covers "
                         "only the part of the screen that has finished. "
                         "Defaults to the row count of --library.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rejected-out", help="write the rejection reasons too")
    a = ap.parse_args()

    scored = read_table(a.scored)
    rankings, signed_rankings = load_rankings(Path(a.run_dir))
    pathways = load_pathways(a.pathways)

    ann = {}
    if a.library:
        lib = read_table(a.library)
        for _, r in lib.iterrows():
            ann[drug_key(r["name"])] = (
                str(r.get("moa") or ""), str(r.get("target") or ""),
                str(r.get("skeleton") or r.get("inchikey") or "")[:14],
            )
    geno = {}
    if a.genotype:
        g = read_table(a.genotype)
        geno = {drug_key(d): float(v) for d, v in
                zip(g["drug"], g["genotype_delta"])}

    cands, no_ann, no_draws = [], 0, 0
    for _, row in scored.iterrows():
        drug = str(row["drug"])
        key = drug_key(drug)
        moa, target, skeleton = ann.get(key, ("", "", ""))
        if not moa:
            no_ann += 1
        draws = rankings.get(key, [])
        if not draws:
            no_draws += 1
        if draws:
            expected = expected_genes(target, pathways)
            signed_draws = signed_rankings.get(key, [])
            coh = (sum(coherence(d, expected) for d in signed_draws)
                   / len(signed_draws)
                   if expected and signed_draws else 0.0)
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
            genotype_delta=geno.get(key),
            evidence_class=str(row.get("tier", "C?")),
        ))

    if no_ann:
        print(f"{no_ann} of {len(cands)} compounds have no curated mechanism; "
              "they compete in the 'unannotated' class rather than being dropped")

    # A JOIN THAT MATCHED NOTHING IS A BUG, NOT A THIN LIBRARY. This check
    # exists because the failure it catches already happened: the annotation
    # lookup was case-sensitive, the screen writes PEMIGATINIB and the Hub
    # writes abacavir, so all 379 compounds landed in the single 'unannotated'
    # class, the per-mechanism cap bound at 2, and the selector returned 2 of
    # the 36 asked for while printing that its caps had bound as intended. The
    # run looked orderly and the number was wrong, which is the worst case.
    # Partial annotation is normal and silent; total failure against a library
    # that was actually supplied is not.
    if a.library and cands and no_ann == len(cands):
        sys.exit(
            f"every one of the {len(cands)} compounds failed to match "
            f"{a.library} -- not one annotation was found. A library was "
            f"supplied, so this is a join failure, not an unannotated "
            f"library.\n"
            f"  screen names look like: "
            f"{[str(r) for r in scored['drug'].head(3)]}\n"
            f"  library names look like: "
            f"{[str(r) for r in lib['name'].head(3)]}\n"
            f"Names are joined case-insensitively via selection.drug_key, so a "
            f"total miss means the two tables name different compounds, not "
            f"the same ones differently cased. Check that --library is the "
            f"library the screen was run over.")
    if cands and no_draws == len(cands):
        sys.exit(
            f"none of the {len(cands)} scored compounds has a cached ranking "
            f"under {a.run_dir}. Coherence and genericity would be 0.0 for "
            f"every compound, so the selector would be ranking on connectivity "
            f"and stability alone without saying so. Check --run-dir points at "
            f"the run that produced --scored.")

    sel = select(cands, n=a.n, per_moa=a.per_moa, per_scaffold=a.per_scaffold)
    cov = sel.coverage()

    # The discovery screen will not finish the whole library before the
    # deadline, so in general this runs on a prefix of it. The fraction is
    # computed here and written into every row, so a candidate table cannot be
    # read as covering the library when it does not.
    n_library = a.library_size or (len(lib) if a.library else 0)
    # How many compounds the SCREEN ran, which is not how many rows arrived
    # here: 04_score.py excludes unscorable compounds before writing its table
    # and records the pre-exclusion count on every row it keeps. Without it the
    # provenance sentence calls the scorable count "screened" and the funnel
    # reports zero exclusions, which erases the measured finding that most
    # approved drugs cannot be ranked at all.
    n_screened = len(cands)
    if "n_screened_total" in scored.columns and len(scored):
        try:
            n_screened = int(scored["n_screened_total"].iloc[0])
        except (TypeError, ValueError):
            n_screened = len(cands)
    if n_screened < len(cands):
        n_screened = len(cands)
    if n_screened == len(cands) and "n_screened_total" not in scored.columns:
        print("note: --scored carries no n_screened_total column, so the "
              "numbers below cannot separate 'screened' from 'rankable'. "
              "Rescore with the current 04_score.py to get both.")
    note = screened_note(n_screened, n_library, n_scored=len(cands))
    print(f"\n{note}")
    print(f"selected {cov['n']} compounds across {cov['moa_classes']} "
          f"mechanism classes and {cov['scaffolds']} scaffolds")
    chose, total = chosen_within_class(sel)
    print(f"the priority weighting actually chose {chose} of {total} picks; the "
          f"other {total - chose} were the only candidate in their mechanism "
          f"class, so the diversity constraint placed them")
    # Mechanism entropy is deliberately NOT printed: it is 1.00 whenever every
    # pick is a distinct class, which is almost always. See coverage().
    pool_total = sum(sel.pool_sizes.values())
    print(funnel(sel, n_screened, n_scored=len(cands)))
    print(selectivity_note(len(sel.picked), pool_total))
    if len(sel.picked) < a.n:
        print(f"asked for {a.n} and found {len(sel.picked)}: the caps "
              f"(per-moa {a.per_moa}, per-scaffold {a.per_scaffold}) bind "
              f"before the pool runs out, which is the intended behaviour -- "
              f"a short diverse set beats a long redundant one")
        # Say WHY the caps bound. "The caps bind, which is intended" read as
        # reassuring when the real cause was that every compound had collapsed
        # into one mechanism class, and that is exactly the shape a broken
        # annotation join produces.
        if cov["moa_classes"] <= 1:
            print(f"  BUT every pick came from ONE mechanism class "
                  f"({cov['moa_classes']}), so the per-moa cap is what bound, "
                  f"not the diversity of the pool. With a real mechanism "
                  f"spread this would have returned more. Check the annotation "
                  f"join before using this set.")
        elif len(sel.picked) < a.n / 2:
            print(f"  Less than half of what was asked for. {cov['moa_classes']} "
                  f"mechanism classes were available across "
                  f"{len(cands) - no_ann} annotated compounds; if that looks "
                  f"low for the screen size, suspect the annotation join "
                  f"rather than the caps.")
    thin = thin_classes(sel)
    if thin:
        print(f"{len(thin)} class(es) had exactly one candidate, so that pick "
              f"was not chosen over peers: {', '.join(thin[:6])}"
              + (" ..." if len(thin) > 6 else ""))
    if not sel.picked:
        sys.exit("nothing was selectable -- check that --scored has scorable rows")

    out = pd.DataFrame([{
        "drug": c.name, "moa": c.moa, "target": c.target,
        "skeleton": c.skeleton, "coherence": round(c.coherence, 4),
        "generic_fraction": round(c.generic_fraction, 4),
        "connectivity": c.connectivity, "iqr": c.iqr,
        "genotype_delta": c.genotype_delta, "tier": c.evidence_class,
        "why": sel.reasons[c.name],
        "class_pool_size": sel.pool_sizes.get(c.moa, 0),
        # n_screened is the screen's own count and n_rankable is what reached
        # the selector. They are different numbers and the table carries both,
        # because a row saying only "n_screened: 418" for a 1,000-compound
        # screen understates the screen and overstates the pool at once.
        "n_screened": n_screened,
        "n_rankable": len(cands),
        "n_library": n_library,
        "screened_note": note,
        "selectable_pool": pool_total,
        "funnel": funnel(sel, n_screened, n_scored=len(cands)),
        "picks_chosen_within_class": chosen_within_class(sel)[0],
        "selectivity_note": selectivity_note(len(sel.picked), pool_total),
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
