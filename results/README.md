# `results/`: the evidence tables, and what is deliberately missing

Most of what this directory holds at run time is regenerable output and is
gitignored: `hits.csv`, `candidates.csv`, `rejected.csv`, and whatever
`scripts/freeze.sh` last wrote. What is **committed** is the small set of tables
every headline number in the README is read from, so that a reader with a clone
and no cluster can check the claims rather than take them on trust.

| File | Rows | What it is | Written by |
|---|---:|---|---|
| `benchmark_vs_tahoe.csv` | 372 | per-compound agreement with Tahoe's measured A549 response: direction agreement and its IQR, chance agreement, AUROC, Spearman, top-100 agreement | `scripts/16_benchmark_tahoe.py` |
| `majority_baseline.csv` | 372 | the same compounds against always-guess-the-dominant-direction. The benchmark is meaningless without this column | `scripts/16_benchmark_tahoe.py` |
| `drug_identity.csv` | 371 | the retrieval test: for each prediction, how its own measurement ranks among all measurements | `scripts/20_drug_identity.py` |
| `draw_sensitivity.csv` | 186 | agreement at 1, 2, 4, 8, 15 and 30 draws, by subsampling draws each compound already has | `scripts/13_draw_sensitivity.py` |
| `genotype_scored.csv` | 6 | the allele-specificity arm: predicted and measured genes moved for adagrasib and trametinib in three KRAS backgrounds | `scripts/16_benchmark_tahoe.py` |
| `failure_mode.csv` | 227 | per-compound accuracy on all genes vs on signature genes, before and after restricting to genes the drug actually moved | `scripts/17_connectivity_vs_measured.py` |
| `comparison_discovery.md` | n/a | the CellGemma-vs-classical-L1000 comparison, written as a report with its own caveats | `scripts/12_compare_methods.py` |
| `comparison_profile_agreement.csv` | n/a | per-compound agreement between a CellGemma prediction and an L1000 profile | `scripts/12_compare_methods.py` |
| `target_verification.json` | 81 queries | every logged query replayed and re-verified with and without the drug's curated target, per round | `scripts/27_target_verification.py --offline` |
| `judge_variance_full.jsonl` | 54 | the assessment step run three times per drug on byte-identical evidence, whole panel: verdicts, spread and modal notch. **This is the one to read** | `scripts/28_judge_variance.py` |
| `judge_variance.json` | 10 | the ten-drug pilot of the same measurement, kept because its 7-of-8 figure is quoted in the commit history and a reader should be able to see it was superseded, not wrong | `scripts/28_judge_variance.py` |
| `FINAL_candidates.csv` | 36 | **the deliverable**: the 36 shortlisted candidates, one row each, with the score terms that chose them and the funnel and provenance strings that say what they were chosen from | `scripts/22_select_candidates.py` |
| `FINAL_dossier.md` | 36 | **the other half of the deliverable**: the evidence dossier, one section per candidate, with its citations, verdict and caveat | `scripts/05_evidence.py --candidates` |
| `FINAL_evidence.json` | 36 | the same assessments as machine-readable rows: verdict, verified and dropped citation counts, rounds, retrieval failures | `scripts/05_evidence.py --candidates` |
| `FINAL_evidence_pubmed.json` | 36 | the same 36 candidates rerun with `--index pubmed`, the robustness arm: same fields, so the two files can be compared row by row with `scripts/31_pubmed_arm.py` | `scripts/05_evidence.py --candidates --index pubmed` |
| `FINAL_dossier_pubmed.md` | 36 | that arm's dossier, beside the delivered one | `scripts/05_evidence.py --candidates --index pubmed` |
| `FINAL_evidence_pubmed_targets.json` | 36 | the same 36 again on PubMed with `--use-targets`, so the targets comparison has both sides on one index, one shared retrieval cache and no failed rounds, unlike the earlier Europe PMC attempt | `scripts/05_evidence.py --candidates --index pubmed --use-targets` |
| `FINAL_dossier_pubmed_targets.md` | 36 | that arm's dossier, with target-level sources under their own heading and the symbol that kept each one | `scripts/05_evidence.py --candidates --index pubmed --use-targets` |
| `pubmed_arm_table.md` | 36 | the two arms side by side per candidate: verdict and citation count on each index, and which verdicts moved | hand-built from the two JSON files |
| `index_comparison.json` | 33 queries | the two literature indexes on identical queries: shared identifiers, order, abstract presence, and how many records survive verification on each side | `scripts/30_index_comparison.py` |
| `evidence_panel_both.json` | 108 | the agent evaluation: every drug in both arms with its verdict, citations, rounds and full node trace. The stopping-rule numbers and the AUROCs are read from here | `scripts/05_evidence.py` |

`comparison_disagreements.csv` is the hit-overlap file from the
CellGemma-versus-L1000 comparison, written by `scripts/12_compare_methods.py`:
the compounds one method calls a hit and the other does not. **In this
generation it is empty apart from its header**, and the reason is structural
rather than a result: a top-25 cut applied to 24 candidates admits all of them,
so the overlap is 24 of 24 by construction and the file cannot be read as the two
hit lists agreeing. It is committed so that a reader can see that rather than
wonder. The three drugs the two *agent* arms
scored differently are loratadine, sertraline and docetaxel; they are derivable
from `evidence_panel_both.json` and discussed in `docs/results.md`, since those
disagreements, and not the AUROC gap, are what the evaluation actually found.

Everything above is one generation: the **complete benchmark arm of 16 Dec
2026**, 376 compounds run and 372 scored. Earlier partial arms (96 and 189
compounds) are *not* committed, because quoting two generations side by side is
how a number ends up in a figure that another number contradicts. The 189-column
comparison that the README quotes is reported in `FINDINGS.md` instead.

## What is not here, and why

* **The screen's full output tables.** `hits.csv` and `rejected.csv` cover every
  compound scored so far and keep changing as the screen runs past the submission
  snapshot, so they are regenerated by `scripts/freeze.sh`, not committed.
  The 36 rows that were submitted are frozen here instead, because a reader who
  cannot check the deliverable cannot check anything that matters.
* **The cached rankings themselves** (`runs/`). Tens of thousands of generated
  gene lists. They live on the cluster.
* **Any input data.** Tahoe, LINCS, ChEMBL and the Repurposing Hub are fetched
  by the scripts, not redistributed here.

## The licence condition on the frozen snapshot

`FINAL_candidates.csv` is a derived table, not a library dump: 36 rows of scores
computed here, keyed by compound name, with `moa` and `target` carried over from
the Broad Repurposing Hub and `skeleton` computed from the ChEMBL structure as
the first block of its InChIKey. That makes those three columns an adaptation of
Hub metadata (CC BY 4.0, cited in the README) and of ChEMBL (CC BY-SA 3.0), so
**this file is redistributed under CC BY-SA 3.0** and anyone adapting it further
inherits that condition. No structures, no SMILES and no library rows are
committed; the rest of `data/` stays fetched at run time, which is why the
share-alike term reaches two small tables and nothing else.

The second of those two is `full2201/candidates.csv`, the completed screen's
shortlist, which carries the same three columns by the same derivation and so is
**redistributed under CC BY-SA 3.0** on exactly the same terms. `FINAL_hits.csv`
is not: its only Hub-derived columns are `tier` and `control_role`, which is
attribution under CC BY 4.0 with nothing adapted from ChEMBL, so the share-alike
condition does not reach it.

A snapshot is frozen, not live: these rows were written at 16 Dec 2026 21:32Z
from the 1,000-compound screen, and rerunning `freeze.sh` against a longer screen
will produce a different and larger candidate set. The screen's own completion is
not bounded by anything in this repository.
