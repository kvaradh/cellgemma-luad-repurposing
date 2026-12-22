# `results/submitted_1000/`: the shortlist from the first 1,000 compounds

**This is not the current shortlist.** That is in
[`../full2201/`](../full2201/README.md), chosen after all 2,201 compounds had
been screened. The files here are the version submitted on 16 December 2026,
when 1,000 compounds were done, and their contents have not changed since.

They are kept for two reasons. Only 8 of these 36 candidates survive the full
run, and that turnover can only be checked with both lists in hand. And the
comparisons between literature indexes, and with and without the drug's target,
were run on these 36 and never repeated on the later list.
`scripts/31_pubmed_arm.py` recomputes them from the three evidence files.

| File | Rows | What it is | Written by |
|---|---:|---|---|
| `FINAL_hits.csv` | 418 | every compound that could be ranked out of the first 1,000, the pool the 36 were chosen from | `scripts/04_score.py` |
| `FINAL_candidates.csv` | 36 | the submitted shortlist: the 36 shortlisted candidates, one row each, with the score terms that chose them and the funnel and provenance strings that say what they were chosen from | `scripts/22_select_candidates.py` |
| `FINAL_dossier.md` | 36 | the evidence dossier, one section per candidate, with its citations, verdict and caveat | `scripts/05_evidence.py --candidates` |
| `FINAL_evidence.json` | 36 | the same assessments as machine-readable rows: verdict, verified and dropped citation counts, rounds, retrieval failures | `scripts/05_evidence.py --candidates` |
| `FINAL_evidence_pubmed.json` | 36 | the same 36 candidates rerun with `--index pubmed`, the robustness arm: same fields, so the two files can be compared row by row with `scripts/31_pubmed_arm.py` | `scripts/05_evidence.py --candidates --index pubmed` |
| `FINAL_dossier_pubmed.md` | 36 | that arm's dossier, beside the delivered one | `scripts/05_evidence.py --candidates --index pubmed` |
| `FINAL_evidence_pubmed_targets.json` | 36 | the same 36 again on PubMed with `--use-targets`, so the targets comparison has both sides on one index, one shared retrieval cache and no failed rounds, unlike the earlier Europe PMC attempt | `scripts/05_evidence.py --candidates --index pubmed --use-targets` |
| `FINAL_dossier_pubmed_targets.md` | 36 | that arm's dossier, with target-level sources under their own heading and the symbol that kept each one | `scripts/05_evidence.py --candidates --index pubmed --use-targets` |
| `pubmed_arm_table.md` | 36 | the two arms side by side per candidate: verdict and citation count on each index, and which verdicts moved | hand-built from the two JSON files |

`FINAL_candidates.csv` is redistributed under CC BY-SA 3.0, for the reason set out in
[`../README.md`](../README.md#the-licence-condition-on-the-frozen-snapshot).
