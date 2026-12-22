# `results/full2201/`: the shortlist after the whole library was screened

The submitted run stopped at 1,000 of the 2,201 compounds. The screen finished on
20 December 2026, all 2,201 compounds, and `scripts/freeze.sh` was re-run on the
complete prediction cache. These three files are that run's shortlist and its
literature assessment. The submitted files are in
[`../submitted_1000/`](../submitted_1000/README.md), unchanged, because the
submitted result should remain readable.

| File | Rows | What it is |
|---|---:|---|
| `candidates.csv` | 36 | the shortlist from the full screen, one row per candidate, with the score terms that chose it and the funnel it was drawn from |
| `evidence.json` | 36 | the literature assessment of those 36: verdict, verified and dropped citation counts, rounds, retrieval failures |
| `dossier.md` | 36 | the same assessment as a readable dossier, one section per candidate with its citations and caveat |

The evidence pass that wrote the last two ran on the graph arm, without
`--use-targets`, with `--index pubmed` pinned and the assessing model pinned to
`claude-opus-5`, which is the same configuration as the delivered run except for
the index, pinned here because the earlier run's index was decided by uptime.

## What changed, and what a reader should not conclude from it

The funnel holds: 905 of 2,201 compounds move enough signature genes to be
ranked, 41.1%, against 418 of 1,000, 41.8%, before. So the finding that most
approved drugs cannot be ranked by this method at all survives the full library.

Only 8 of the submitted 36 candidates are still in this shortlist. Two things
changed at once between the two runs, the pool of compounds and a correction to
how pathway coherence is computed, and a rerun of the current selector on the
frozen 418-compound pool separates them: holding the pool fixed, 22 of the
submitted 36 survive, and with the full pool, 8. So roughly half the turnover is
the code and half is the larger library.

Three further properties of this table are worth knowing before quoting it. The
compound with the strongest reversal score in the full pool is not in the 36, so
the shortlist is driven by the one-per-mechanism-class rule rather than by the
score. Selectivity is missing for 87% of scored compounds, as it was before, so
the ordering of the pool rests on a minority of its rows. And the selector
records no reason for the compounds it did not pick, which means no account of
why any individual compound was left out can be recovered from these files.

The 905-row scored table this shortlist was selected from is not here. It stayed
on the cluster, and moving it needs an approved transfer, so any statement about
the pool rather than about the 36 cannot be checked from a clone. That is said
again wherever such a number appears.

## Reproducing

`scripts/freeze.sh` rebuilds `candidates.csv` from a prediction cache, and it
needs that cache, which is gitignored and about a gigabyte. Run it on a compute
node rather than a login node. The evidence pass is a separate command, needs an
API key, costs about five dollars for 36 candidates and takes about 35 minutes:

```bash
python3 scripts/05_evidence.py --candidates results/full2201/candidates.csv \
    --arm graph --index pubmed \
    --out results/full2201/evidence.json --dossier results/full2201/dossier.md
```

## The licence condition on this table

`candidates.csv` carries `moa` and `target` from the Broad Drug Repurposing Hub
and `skeleton` computed from the ChEMBL structure, which makes those three
columns an adaptation of Hub metadata (CC BY 4.0) and of ChEMBL (CC BY-SA 3.0).
So **this file is redistributed under CC BY-SA 3.0** and anyone adapting it
further inherits that condition. It is the same term that applies to
`../submitted_1000/FINAL_candidates.csv`, set out in full in [`../README.md`](../README.md#the-licence-condition-on-the-frozen-snapshot).
No structures, no SMILES and no library rows are committed anywhere in this
repository.
