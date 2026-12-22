# The method in detail

The long form of the README's third section: what each component does, what was
measured about it, and what those measurements rule out. Headings and anchors are
unchanged from when this lived in the README, so links still resolve.

### Two parts, in this order

Part 1, benchmark. Tahoe-100M contains measured post-perturbation expression in
A549, so CellGemma's predictions are checkable against ground truth in the same
cell line, compound by compound, split into chemistry it saw during fine-tuning
and chemistry it did not. Nobody has published this number.

Part 2, screen. Apply it to the 2,201 approved compounds of the discovery
library, most of which it never saw, score them against the LUAD signature, and
select a diversified candidate set from what can be ranked.

### The agent layer
![Evidence agent architecture](agent_architecture.svg)

A ranked list of a few hundred scorable compounds is not usable by a human. The
agent turns the top of it into cited, checkable assessments, and its own
usefulness is measured.

This part is a graph and the screen is not: every CellGemma prediction is
precomputed, so `04_score.py` is deliberately a plain function, while the query
space cannot be precomputed, so choosing the next search from what the last one
returned is real adaptive sampling.

An LLM will write a convincing lung-cancer mechanism for almost any molecule, so
a rationale is not evidence. Two guards: `verify` re-fetches every citation and
checks the record exists and mentions the drug (or its target) and lung biology
before the model sees it, and unverifiable citations are stripped and counted;
`critique` checks each claim against its cited abstract and can send the graph
back for more evidence.

#### How the agent is evaluated

The panel is fixed and external, after an earlier `05_evidence.py` scored the top
of `04_score.py`'s ranking against its middle, which is circular and rests on a
ranking since measured to carry no information. `assets/evidence_panel.csv` holds
24 drugs with an approved NSCLC indication, each with its basis recorded, against
two decoy strata of 15, since one pool of random approved drugs would only test
whether the agent recognises an oncology drug: other-cancer (imatinib,
palbociclib, abiraterone, venetoclax, olaparib, vemurafenib and so on, approved
oncology with no NSCLC indication) and non-oncology (metformin, atorvastatin,
loratadine and so on). Positives against other-cancer is the comparison that
means something.

##### Which arm runs on the real candidates, and why it is the one that scores worse

The final evidence pass over the shortlist uses the graph loop. Both arms ran all
54 drugs on identical cached retrieval, prompt and judge, so the only difference
between the columns is the loop:

| | single pass | graph loop | delta |
|---|---:|---:|---:|
| AUROC, decoys pooled | 0.933 | 0.903 | -0.031 |
| vs other-cancer *(the real test)* | 0.908 | 0.897 | -0.011 |
| vs non-oncology | 0.958 | 0.908 | -0.050 |
| retrieval rounds | 1.00 | 2.44 | 2.4x cost |
| hallucinated citations | 0 / 54 | 0 / 54 | - |

It costs 2.4x more and is the worse classifier, giving up 0.050 on the easy
non-oncology decoys while sitting within 0.011 on the other-cancer stratum, one
or two compounds at this sample size. The baseline's headline is 0.900, not
0.933, because the free-wins deduction below applies to the single pass, and no
model-only figure exists for the graph arm.

The evaluation measures classification, where extra searching hurts because thin
evidence is usually the correct answer; the shortlist pass measures recall, where
thin evidence is not absent evidence and the avenues have to be tried before a
compound is set aside. That choice rests on
reasoning, not measurement. An earlier claim that the loop gathers better
evidence, with loratadine as proof, is false against
`results/evidence_panel_both.json`: the single pass cites five loratadine papers
to the loop's four, a superset, and its rationale describes the same xenograft
study and T-cell mechanism, only the label differing. Across the panel the loop
kept 152 verified citations against 237, had fewer on 31 of the 54 drugs and more
on 2, and its set is a subset of the single pass's on 45 of 54. Why extra rounds
end with fewer kept citations is not established; they gained 2.48, then 0.30,
then 0.15 verified citations per round.

A methods warning worth more than the result: with three drugs lost to Europe PMC
the graph arm looked better on the hard stratum, 0.929 against 0.908, and
retrying them reversed it to 0.897. Both arms are therefore reported over all 54
and no partial arm is quoted.

The loop's weakness is confidence, not searching; sertraline showed it finding
the right literature and over-committing on the label. The deliverable is the
evidence dossier, what was found with links per candidate, the verdict beside it
as an annotation, which `write_dossier` in `05_evidence.py` says in the file it
writes. `--candidates results/candidates.csv` runs this pass, forces the graph
arm and reports no AUROC, because a shortlist has no labels.

##### Baseline arm: results over all 54 drugs

The single-pass baseline ran 54 of 54 drugs, 0 refusals, 0 retrieval errors.

| | Pooled | vs other-cancer | vs non-oncology |
|---|---:|---:|---:|
| AUROC, all 54 drugs | 0.933 | 0.908 | 0.958 |
| AUROC, the 44 the model actually judged | 0.900 | 0.863 | 0.938 |

0.908 against other-cancer is close to 0.958 against non-oncology, so the agent
is not winning by recognising oncology drugs. The free wins are ten of thirty
decoys, five per stratum, that never reach the LLM, since with zero verified
citations the single pass returns `INSUFFICIENT_EVIDENCE` directly and no
positive gets one; over the remaining 44, 24 positives and 20 decoys, AUROC is
0.900 pooled and 0.863 against other-cancer, so quoting 0.933 alone would credit
the model with the verifier's work, and 0.863 is still far above chance on the
hard stratum. An earlier figure of 0.917 over 39 drugs came from a run that lost
three drugs to Europe PMC, does not recompute from the committed panel output,
and is superseded.

| Stratum | STRONG | PLAUSIBLE | WEAK | INSUFFICIENT |
|---|---:|---:|---:|---:|
| luad_approved | 20 | 2 | 2 | 0 |
| other_cancer | 1 | 6 | 1 | 2 |
| non_oncology | 0 | 4 | 3 | 3 |

It hedges instead of disengaging. Counts are the single-pass arm over those 44
drugs, recomputed from `results/evidence_panel_both.json`; one decoy drew STRONG,
palbociclib, and no positive was called INSUFFICIENT. Mean verdict score is 2.75
for positives against 0.90 for decoys over all 54 rows, but the ten excluded
zero-citation decoys drag that mean down, so on the same 44 the decoy mean is
1.35 against 2.75, the pair this section quotes.

Zero hallucinated citations out of 54. The citation drop rate, 77.3% for the
single pass and 81.1% for the loop, counts on-topic hits the verifier rejected
and is reported separately, since printing it as a hallucination rate would be
the most misleading thing here. A decoy is also not an evidence-free compound,
because the strata label approved indications and not literature, which caps any
AUROC against this panel: loratadine (antihistamine-and-survival work) and
palbociclib (NSCLC literature on CDK4/6 inhibitors) both came back STRONG without
looking like errors.

Refusals are counted, not scored. `claude-opus-5-5` returns
`stop_reason="refusal"` with no content on thin-literature prompts, biased toward
the decoys (loratadine 2/2, metformin 2/2, osimertinib 0/7), and scoring those as
"no evidence found" would manufacture the separation being measured, so they are
tallied per stratum, excluded from the AUROC, and both arms pinned to
`claude-opus-5`. An earlier result found 6 of 6 usable and no refusals from the
same model; both stand, measured on different prompt shapes.

The verdict label moves between runs: a 16 December rehearsal returned loratadine
PLAUSIBLE where it had been STRONG on the identical three verified citations.
That confounds retrieval, reading and stopping, so the judge's share was isolated
over all 54 drugs, evidence gathered once with the deterministic round-1 query
and the identical prompt string sent three times, retrieval fixed byte for byte ([`docs/judge_variance.md`](judge_variance.md),
`scripts/28_judge_variance.py`,
[`results/judge_variance_full.jsonl`](../results/judge_variance_full.jsonl)):

| | |
|---|---|
| reached the model | 36 of 54 |
| no verified citation, so no model call at all | 12 |
| lost to Europe PMC outages | 6 |
| same verdict on all three runs | 31 of 36, 86% |
| moved by one notch | 5 |
| moved by more than one notch | 0 |

By stratum, `luad_approved` 21 of 21, `other_cancer` 5 of 7, `non_oncology` 5 of
8. By modal verdict, STRONG moved 0 of 18, PLAUSIBLE 4 of 11, WEAK 0 of 3,
INSUFFICIENT_EVIDENCE 1 of 4. All five movers are decoys (bortezomib,
ruxolitinib, loratadine, sertraline, montelukast) and carry a median of 2
verified citations against 3 for stable drugs, so instability sits where thin
evidence meets a mid-scale label on a compound with no lung indication. An
earlier claim that the label "is not reproducible", and a ten-drug pilot's 7 of
8, are both superseded, the pilot having been carried by approved lung drugs.
Four limits travel with the 86%: three repeats detect only fairly common
variation, so a label moving one run in ten would read as stable; six drugs are
missing to Europe PMC outages, five of them in the most stable strata; the twelve
that never reached the model are excluded, not counted as stable, since folding
in the verifier's own reproducibility would inflate the figure to 90%; and it is
a rate over drugs that reached the model, not over the panel. Loratadine is one
of the movers, so it is unstable at both levels, and
[`docs/loratadine_trace.md`](loratadine_trace.md) carries that caveat. Two
label-0 decoys were never rejected, ruxolitinib PLAUSIBLE on all three runs and
sertraline on two of three, which is what an AUROC near 0.9 looks like from the
inside.

##### When the loop stops, and what it actually did

The stopping rule is the model saying it has enough, with a hard cap behind it:
no information-gain threshold, no convergence test, no budget argument. In
`cellgemma_screen/agent.py`, `critique` sees the verdict and the verified
citations and replies `SUPPORTED` or `NEEDS_EVIDENCE`; `needs_more =
"NEEDS_EVIDENCE" in text and round < MAX_ROUNDS`, and `route` sends the graph
back to `plan_query` when it is true. A deterministic shortcut retries with no
model call when there are no verified citations or the verdict is already
`INSUFFICIENT_EVIDENCE`, and drives most long runs. `MAX_ROUNDS = 3` is a hard
cap; `chair` runs once after the loop and only writes the final verdict. Every
number below comes from `python3 scripts/26_rounds_summary.py` over the committed
`results/evidence_panel_both.json`; stdlib only, so it can be checked from a
clone.

| rounds | drugs | mean verdict score | verified citations | citations dropped by `verify` |
|---|---|---|---|---|
| 1 | 10 | 2.80 | 4.5 | 3.5 |
| 2 | 10 | 2.40 | 4.6 | 10.5 |
| 3 (cap) | 34 | 1.24 | 1.8 | 15.0 |

34 of 54 drugs (63%) hit the cap instead of stopping on their own; mean 2.44
rounds. By stratum: approved NSCLC drugs 2.00 rounds with 9 of 24 at the cap,
other-cancer decoys 2.87 with 13 of 15, non-oncology decoys 2.73 with 12 of 15,
so the loop stops quickly where the literature is thick and runs to the cap where
it is thin, from a rule not designed for that. Extra rounds did not buy evidence:
4.5 verified citations on average for a drug that stopped on its own against 1.8
at the cap, four times as many hits rejected by `verify` (15.0 against 3.5), and
24 of the 132 retrieval rounds (18%) returning no new records. A rule stopping
once a round added no verified citation would have cut most of the cost, and is
not implemented here. Of the 34 at the cap, 16 had no verified citation and were
retried by the shortcut without the critic, 14 ended with the critic still saying
`NEEDS_EVIDENCE` and the cap overruling it, and 4 had the critic say `SUPPORTED`
on the third round, where agreement and cap coincide and the trace cannot say
which ended the loop.

Loratadine shows the mechanism: run twice on the same cache with the same model,
both runs assessed PLAUSIBLE then STRONG, after which one critic said `SUPPORTED`
and stopped while the other said `NEEDS_EVIDENCE` on the same verdict and the
same three citations, and its extra round retrieved six records that all failed
verification, leaving the assessor to return PLAUSIBLE on an unchanged citation
set. The verdict was decided by when the critic stopped.

##### What the agent actually does differently in round 2 and round 3

Round 1 is a fixed template, `"<drug>" AND ("lung adenocarcinoma" OR NSCLC OR
"lung cancer")`, so every drug enters on identical terms and the single-pass
baseline is fair. Rounds 2 and 3 are written by the model, which sees the queries
already tried, the current verdict and the critique, and is told to search the
drug's molecular target or pathway. From `26_rounds_summary.py`:

| round | queries | names the drug | returned 0 new records | verified citations gained |
|---|---:|---:|---:|---:|
| 1 | 54 | 54 | 0 | 2.48 |
| 2 | 44 | 2 | 5 | 0.30 |
| 3 | 34 | 4 | 19 | 0.15 |

Round 2 drops the drug name in 42 of 44 cases. Real examples, not paraphrases:

| drug | round 1 | round 2 | round 3 |
|---|---|---|---|
| venetoclax | `"venetoclax" AND (lung…)` | `("BCL-2" OR BCL2 OR "BH3 mimetic" OR "MCL-1")` | `("ABT-199" OR "ABT-737" OR navitoclax OR BCL2L1 …)` |
| atorvastatin | `"atorvastatin" AND (lung…)` | `("HMG-CoA reductase" OR HMGCR OR "mevalonate pathway")` | `("protein prenylation" OR geranylgeranylation …)` |
| azacitidine | `"azacitidine" AND (lung…)` | `("DNMT1" OR "DNMT3A" OR "DNA hypermethylation")` | `("viral mimicry" OR "endogenous retrovirus" OR "dsRNA sensing")` |
| docetaxel | `"docetaxel" AND (lung…)` | `("class III beta-tubulin" OR TUBB3 …)` | `("STMN1" OR stathmin OR MAPT OR ABCB1 OR "P-glycoprotein")` |

The progression runs from drug name to target or pathway to downstream mechanism
or resistance biology, round 3 sometimes falling back to synonyms
(`desloratadine`, `SU11248`, `ABT-199`), and it almost never pays: of the 78
extra rounds, 12 added even one verified citation, eight of them for approved
NSCLC drugs (osimertinib, capmatinib, sotorasib, crizotinib, pemetrexed,
paclitaxel, ceritinib, vinorelbine), the compounds needing the extra search
least. `scripts/26_rounds_summary.py` prints the list.

The reason is structural, and it is the most useful thing measured here.
`verify_citation` requires the title or abstract to mention the drug or its
target, and the evaluation never passes a target, since `run_arms` calls `fn(llm,
r.drug)` with no target list and the panel CSV has no target column. The planner
is told to drop the drug name and the verifier insists on it, which explains both
the 0.30/0.15 yield and the climb to 15 rejected citations per drug at the cap
while verified counts fall to 1.8, and it means the cap is not the binding
constraint. [`docs/cap-sweep-design.md`](cap-sweep-design.md) records that
diagnosis and the replay that confirmed it.

##### How much the drug-name rule discards, measured

Europe PMC is open, so the retrieval half replays for nothing.
`scripts/27_target_verification.py` re-runs each logged query and verifies every
returned record twice, once as the code does today and once with the Repurposing
Hub's curated target symbols supplied; the Hub has targets for 48 of the 54 panel
drugs.

| round | queries | records | verified, drug name only | verified, with the target | gain |
|---|---:|---:|---:|---:|---:|
| 1 | 33 | 264 | 81 | 103 | +22 |
| 2 | 27 | 216 | 8 | 52 | +44 |
| 3 | 21 | 168 | 8 | 16 | +8 |

97 verified citations become 171, and round 2 goes from 8 to 52, with brigatinib
gaining 7 at round 2 on `ALK`, osimertinib 6 on `EGFR`, crizotinib 6 on
`ALK`/`MET`. Four things keep that honest.

* It is a lower bound on rounds 2 and 3, because the trace truncated each query to
  70 characters, so only round 1 replays exactly and later queries are the logged
  prefix with quotes and brackets closed, a narrower search than the model wrote;
  rows now carry the full `queries` list. Europe PMC also answered 503 for part of
  the run, so the table covers 81 of the 132 logged queries, and `--offline` scores
  exactly the queries that landed instead of counting a missing one as empty.
* Matching gene symbols is easy to get wrong, and getting it wrong inflates the
  result: a plain substring test rescues "MET" from *metastasis* and "ACE" from
  *surface*, which overstated the gain by about a tenth. Symbols are matched on
  word boundaries, and symbols of four characters or fewer case-sensitively.
* Most of the gain is on drugs this screen is not looking for: of the 74 rescued
  papers, 56 are for approved lung drugs and 7 for non-oncology compounds, and 11
  of the 18 drugs that gained anything are `luad_approved`, because `EGFR`, `ALK`
  and `MET` saturate the lung literature. A repurposing shortlist is non-oncology
  by construction, so it should expect the small end of this table. A
  three-candidate rehearsal on 16 December returned six verified citations, none
  target-level, consistent with that; it ran during a service outage, and one of
  the three, itraconazole, has no curated Hub target at all, so its target branch
  could not fire whatever the matching rule.
* The 97-to-171 figure is a replay, but the live target path now works, since
  `scripts/27_target_verification.py` imports `evidence.target_in_text` instead of
  reimplementing it and re-running reproduces 97 and 171 exactly. The live path was
  unexercised for a while, and the cause was not the matching rule: the rehearsal
  ran during a Europe PMC outage returning records with empty abstracts, so only
  titles were searched, and a title rarely carries both a gene symbol and a lung
  term. Retested after recovery, 4 of 5 `STAT3`-in-lung papers verify with `basis =
  "target:STAT3"` and the fifth is correctly rejected for not naming the symbol; a
  probe shows the labelling rendering as designed, with a separate heading, a
  per-source "(kept for PIK3CA)" attribution, and the all-target-level warning
  firing where it should. Alpelisib went from 2 verified citations to 4,
  sulfinpyrazone from 0 to 2. An empty abstract is therefore a retrieval failure
  that does not look like one, since `verify_citation` then judges a title alone.

A paper about the target is not a paper about the drug, which is what made the
strict rule defensible: `EGFR` biology in lung adenocarcinoma is on topic for
erlotinib's mechanism without being evidence about erlotinib, so a dossier
supplying targets would have to label which citations are about the compound and
which about its target. The change is not made here.

##### What a cheaper stopping rule would have done (a simulation, not an arm)

Every round's retrieval and verification is in the logged traces, so the
alternative rule, stop once a round adds no verified citation, replays for
nothing. Over all 54 drugs `26_rounds_summary.py` reports 132 rounds becoming 88,
a third fewer, about 132 model calls and 141 retrieved records not paid for, and
48 of 54 verdicts identical, with six differing: venetoclax PLAUSIBLE to WEAK,
montelukast PLAUSIBLE to WEAK, ruxolitinib PLAUSIBLE to WEAK, cetirizine WEAK to
INSUFFICIENT_EVIDENCE, loratadine STRONG to PLAUSIBLE, docetaxel
INSUFFICIENT_EVIDENCE to WEAK. Loratadine is the clean case: round 3 never
happens, and the label it stops on is PLAUSIBLE. Two caveats, the second being
why this is not adopted on the simulation alone. The simulated verdict is that
round's own `assess` output, produced without knowing it was final and without
the chair step after it. And all six changes move in the direction the panel's
labels reward, five decoys down a notch and one positive up, exactly the pattern
to distrust in a counterfactual scored after the fact.

The drugs that ran longest are the unstable ones: all three disagreements between
the arms sit at two rounds or more, loratadine PLAUSIBLE to STRONG (3 rounds),
docetaxel WEAK to INSUFFICIENT_EVIDENCE (3), sertraline WEAK to PLAUSIBLE (2),
the loop more honest on docetaxel and more credulous on sertraline. You cannot
tell when to stop from inside this loop as written, which is why the citations are
the result and the label an annotation.

A failed search and an absence of literature are now told apart. Europe PMC timed
out on disulfiram across four attempts, and the earlier code returned an empty
list, indistinguishable from the service having nothing to return, which would
have presented a verdict built on rounds 1 and 2 as a complete one. A candidate
now fails outright only when nothing was ever retrieved; when earlier rounds
found citations the failed query is recorded in the trace, `retrieval_failures`
is incremented, and the dossier says in bold that the search was incomplete and
the candidate should be rerun. An intermediate fix raised the exception out of
the retrieve node in every case, discarding already-verified citations, which is
why this path is split. The rerun recovered disulfiram as PLAUSIBLE with two
verified citations.

Open Targets is optional and currently unreachable, so the numeric
target-disease association it supplies is absent from any dossier produced today
and nothing else changes. Two corrections to the metrics: the hallucination
figure was mislabelled and is now split into a citation drop rate for papers the
verifier rejected and a real hallucination rate counting bracket numbers cited
that were never supplied, and the retrieval cache is now query-level, where the
two arms previously retrieved independently and were compared on different
papers. Both checks ran in the 16 December rehearsal: zero fabricated citations
and zero refusals on `claude-opus-5`. The agent is barred from using trial status
as evidence, since it cannot be both a filter inside the agent and the validation
signal, and it is used here as validation.

Three things decide whether the agent is a contribution or decoration. Decoy
discrimination, reported as AUROC: top hits are mixed with matched compounds from
the middle of the score distribution, shuffled and unlabelled, the label never
entering a prompt. Hallucination rate: the fraction of citations stripped as
unverifiable. And a baseline it has to beat, since `--arm both` also runs
`run_single_pass`, which retrieves once and assesses once with no loop and no
critique, reported with the retrieval-round count.

```
python scripts/05_evidence.py --smoke                    # check the APIs first
python scripts/05_evidence.py --hits results/hits.csv --arm both
```

If the loop does not beat the single pass, the README should say so.

### What is deliberately *not* an LLM
The two filters carrying the most weight are arithmetic, not judgment, and were
kept out of the agent layer deliberately, since a filter computable from the
screen's own output needs no model.

- Selectivity (`scoring.selectivity`), scoring each compound against a panel of
  other tumour signatures. Anything reversing all of them is a generic cytotoxic,
  and unfiltered the top of the list is chemotherapy, HDAC inhibitors and
  proteasome inhibitors every time, all already known. On this screen it is
  computable for a minority of compounds and is not doing that job, see
  [Selectivity is missing for most of the screen](#selectivity-is-missing-for-most-of-the-screen).
- Dose feasibility (`scoring.dose_is_feasible`): a hit at 10 µM for a drug whose
  human Cmax is 50 nM is not a hit.

### Layout

Every committed file. `README.md` is the landing page; `docs/method.md` is this
file; `docs/background.md` the clinical and economic background; `docs/results.md`
the evidence for every README result; `docs/loratadine_trace.md` one candidate's
two runs node by node; `docs/cap-sweep-design.md` why more rounds
would not have helped and what was fixed instead; `docs/judge_variance.md` the 54 drugs judged three
times on fixed evidence; `docs/shared_head.md` why unrelated drugs share 42% of
their predicted top fifty; `docs/candidate_case.md` the case for bazedoxifene and
saquinavir and why the rest was set aside; `docs/*.svg` every figure, each
script-generated. `FINDINGS.md` is the lab notebook, with wrong earlier versions
kept and marked. `RESULTS.md` is GENERATED by `08_manifest.py` from the run cache
and is NOT committed: the cache lives on the cluster, and in a checkout without
one the manifest correctly reports zero generations, so never hand-edit it and
never file notes under that name, because the next manifest run overwrites them
without a word. That nearly happened once. `LICENSE` is MIT, `CITATION.cff` is
citation metadata, `.gitignore` holds the un-ignore list that keeps `results/` in
(pattern blocks must come before it), `requirements.txt` groups dependencies by
tier, `assets/preamble.txt` is the model card's prompt preamble verified word for
word, `assets/evidence_panel.csv` is the 54-drug panel with each label's basis,
and `results/` holds the committed evidence tables (see `results/README.md`).

`cellgemma_screen/`, with what each module needs:

| Module | What it does | Needs |
|---|---|---|
| `prompts.py` | prompt construction and output parsing | - |
| `inference.py` | batched generation, checkpointed per compound | GPU |
| `scoring.py` | connectivity, selectivity, dose gate | - |
| `selection.py` | the candidate set, NOT a top-N | - |
| `chem.py` | canonicalisation; InChIKey identity | rdkit |
| `agent.py` | evidence agent plus single-pass baseline | key |
| `evidence.py` | retrieval and citation verification | network |
| `l1000.py` | L1000 Level 5 access, classical baseline | network |
| `compare.py` | agreement, hit-overlap, coverage metrics | - |
| `__init__.py` | package marker | - |

`scripts/` builds the inputs with `00_check_tahoe_lines.py` (is a usable LUAD line
in Tahoe?), `01_build_control_cells.py` (the Source: and Mean Global prediction:
blocks), `02a_fetch_approved.py`, `02_build_library.py` (canonicalise, dedup,
assign evidence class), `06_build_signature.py` (TCGA-LUAD signatures, optionally
by genotype), `02b_repurposing_hub_library.py` and `10_fetch_l1000.py` (measured
A549 signatures from CMap). It runs and scores with `03_run_screen.py` (GPU,
shardable, resumable), `04_score.py` (ranking and controls from the cached
rankings), `22_select_candidates.py` (the shortlist), `05_evidence.py` (the
evidence agent: evaluation and shortlist pass), `freeze.sh` (regenerate every
number and figure from the cache) and `08_manifest.py` (writes `RESULTS.md`).

It measures whether any of it means anything with `16_benchmark_tahoe.py`
(CellGemma against Tahoe's differential expression), `17b_benchmark_confounds.py`,
`18_pseudobulk_contrast.py` (recompute a contrast Tahoe did not publish),
`18b_signature_responsiveness.py` (do drugs move the signature's genes at all?),
`11_baseline_l1000.py` (classical reversal over measured profiles),
`15_baseline_sweep.py` (the baseline's configuration, chosen without cheating),
`12_compare_methods.py`, `14b_measurement_ceiling.py` (how well the measured
catalogue agrees with itself), `16b_platform_agreement.py`,
`19_retrieval_control.py` (the L1000 route to the ceiling: can a real experiment
retrieve its own compound?), `07_budget_sweep.py` (the cost of truncation and of
fewer draws), `09_model_check.py` (does the model refuse the assess step?),
`17_connectivity_vs_measured.py` (does the hit score predict anything real?),
`20_drug_identity.py` (does the model predict THIS drug's response, or merely A
drug's?), `13_draw_sensitivity.py`, `12c_allele_specificity.py` (three lung lines,
measured data only), `14_salt_replicates.py` (the replicates nobody designed),
`11b_index_pseudobulk.py` (which pseudobulk files hold which cell lines, a layout
that resists guessing and cost three searches), `25_summarise.py` (result tables
to shell variables, so no number is typed), `26_rounds_summary.py`,
`27_target_verification.py`, `28_judge_variance.py`, `29_pmc_health.py` (four
known-good queries plus one that must be empty), `dump_prompt.py`,
`30_index_comparison.py` (the two literature indexes on identical queries) and
`31_pubmed_arm.py` (recomputes the two-index arm comparison; stdlib only).

Three of those carry warnings. `21_retrieval_ceiling.py` COMPUTES THE WRONG
CEILING ON PURPOSE and is kept with the warning first in the file, because its
cross-cell-line retrieval comes out at 0.992 to 0.996 and would read as the model
failing badly; it is inflated, since Tahoe pools cell lines into shared wells and
the two measurements are technical siblings, so it must never be quoted as a
ceiling. `22b_replicate_ceiling.py` is the honest ceiling, 0.611, the same drug
and line on a different plate. `12b_majority_baseline.py` gives the
always-guess-the-dominant-direction baseline, 0.594, which the shuffled baseline
does not catch, because shuffling preserves the model's own sign mix.

Figures, all generated: `make_concept_figures.py` (reversal_concept,
agent_architecture, pipeline_overview), `make_benchmark_figure.py`,
`make_draw_sensitivity_figure.py`, `make_reproducibility_figure.py`,
`make_genotype_figure.py`, `make_retrieval_figure.py`,
`make_comparison_figure.py`, `make_validation_figure.py` (selectivity_validation,
from the test's own numbers).

`tests/`, all CPU, no network, no API key, about a second each:
`test_pipeline.py` (scoring on synthetic data), `test_agent.py` (the graph, with
network and model stubbed), `test_selection.py` (the selector cannot degenerate
into top-N), `test_chem.py`, `test_l1000.py`, `test_benchmark_tahoe.py`,
`test_pseudobulk.py` (the recomputed contrast, including its two old bugs) and
`test_score.py` (step 0 of `freeze.sh`). `slurm/` holds `stage_assets.sh` (run on
a LOGIN node: compute nodes have no internet), `calibrate.sbatch` (measure
throughput before sizing the array), `screen.sbatch` and `run_arm.sbatch`.

The numbers in script names are rough stage labels, not a run order, and some
repeat (`16_`, `17_`, `18_`, `19_`) because two analyses were written for one
stage; run order is the tiers in section 4. Seven analysis scripts are committed
as the exact versions that produced the committed tables, so they are not tidied,
and one carries an unused import left alone to keep that correspondence. The
cluster directory and this one were diffed in both directions, which is how the
three that existed only on the cluster were found.

### Where to start, by claim

Every headline number traces to one file. The first row is the cheapest and the
one everything else depends on.

| To check | Open or run |
|---|---|
| **the benchmark numbers, from a clone** | `python3 scripts/25_summarise.py --benchmark results/benchmark_vs_tahoe.csv --majority results/majority_baseline.csv` |
| the per-compound tail, not just the median | the `direction_agreement` and `majority` columns of those two tables, 50 of 372 below baseline |
| that the model is at the replicate ceiling | [`results/drug_identity.csv`](../results/drug_identity.csv), and [the ceiling](results.md#the-ceiling-which-has-to-be-quoted-beside-it) |
| that depth is not the lever | [`results/draw_sensitivity.csv`](../results/draw_sensitivity.csv): 1 draw scores 0.815 against 0.825 at 30, while top-20 recall runs 0.80 to 1.00 |
| the allele-specificity control | [`results/genotype_scored.csv`](../results/genotype_scored.csv), adagrasib against trametinib in three KRAS backgrounds |
| why the ranking step fails | [`results/failure_mode.csv`](../results/failure_mode.csv) and [the central negative result](results.md#the-central-negative-result-the-ranking-step-does-not-work) |
| that the selector cannot become a top-N | `python3 tests/test_selection.py` |
| the agent's evaluation panel and its labels | [`assets/evidence_panel.csv`](../assets/evidence_panel.csv) |
| how much the drug-name rule discards | `python3 scripts/27_target_verification.py --offline`, and [`results/target_verification.json`](../results/target_verification.json) |
| where the label is stable on fixed evidence, and where it is not | [`results/judge_variance_full.jsonl`](../results/judge_variance_full.jsonl) and [the write-up](judge_variance.md) |
| when the agent loop stops, and what that cost | `python3 scripts/26_rounds_summary.py`, and [one trace node by node](loratadine_trace.md) |
| what the loop searches differently in round 2 and 3 | the query table in [the stopping-rule section](#what-the-agent-actually-does-differently-in-round-2-and-round-3), same script |
| that the scorer finds its controls and survives one with no score | `python3 tests/test_score.py`, run as step 0 of `freeze.sh` |
| what the shortlist actually found | [the verdicts and their caveats](#what-the-shortlist-actually-found), and `results/dossier.md` for the citations |
| whether the literature service is healthy enough to start | `python3 scripts/29_pmc_health.py`, prints a verdict in words, costs nothing |
| CellGemma against the classical method | [`results/comparison_discovery.md`](../results/comparison_discovery.md) |

### Where each step runs
CoreHPC proxies all egress through an allowlist and `api.anthropic.com` fails at
CONNECT, so nothing that calls Claude can run on the cluster.

| Step | Where | Why |
|---|---|---|
| `03_run_screen.py` | cluster compute node | needs the GPU |
| `01` / `02` / `06` | cluster login node | needs ordinary internet |
| `04_score.py`, `07`, `08` | anywhere | pure CPU, no network |
| `05_evidence.py`, `09_model_check.py` | **off-cluster** | need `api.anthropic.com` |

`results/hits.csv` is small, so the usual flow is to screen on the cluster, rsync
the hit table down, and run the agent locally.

### Compute budget
Measured on an L40S: generation is sequence-bound, not compute-bound. Wall time
per batch is nearly flat from batch 4 to 16 (319 / 320 / 350 s), because
CellGemma ranks ~2,000 genes (~6,000 output tokens) every time, so throughput
scales almost linearly with batch size and the QOS ceiling of 8 concurrent GPUs
is the hard limit. The original plan, 15,000 compounds x 10 cells x 3 samples, is
450,000 generations, about 14 days, against a budget of ~48 hours, so the cut is
a smaller *library*, not a shallower one. Throughput is measured from completing
shards, not extrapolated, and the cluster's cards are not uniform (14 at 48 GB, 20
at ~95 GB), so the screen picks its batch size from the card it lands on; the
effective rate is ~12.6 s per generation per GPU, against 21.9 s from the
original single-card sweep.

| Arm | Generations | Wall-h on 8 GPUs |
|---|---:|---:|
| Discovery screen: 2,201 approved small molecules x 30 draws, A549 | 66,030 | 29.0 |
| Benchmark: 376 Tier A compounds x 30 draws (full length, never truncated) | 11,280 | 5.0 |
| Genotype control: 60 compounds x 2 lines x 30 draws | 3,600 | 1.6 |
| **Total** | **80,910** | **35.6** |

The library is defined, not truncated: "approved small molecules" (3,311 after
dropping biologics, salts and mixtures; 2,201 unique by InChIKey) is a complete,
nameable population, which "the first 3,300 of 15,000" is not. Every compound is
predicted at 10 control cells x 3 samples, the benchmark arm's depth, so the
benchmark's error bars apply to the reported hits directly. That is a
convenience: the draw-sensitivity result shows a 4-draw pass would recover 98% of
the top 100 anyway, and matched depth costs 29 wall-hours, which fits. Thirty
draws carry both the cell variance and the sampling variance, generation is
stochastic at temperature 0.7, and the hit criteria test a median and an IQR.

The draw count is measured, not assumed: `scripts/07_budget_sweep.py` re-scores
cached full-length runs under every truncation and draw count and reports
Spearman correlation and top-K overlap against the full-precision answer. Nothing
depends on it now, but it tells anyone reusing this pipeline on a smaller
allocation what fewer draws cost them.

```
python scripts/07_budget_sweep.py --run-dir runs/benchmark \
    --signature data/signatures/luad_all.csv
```

#### Run order: what the submission needs vs what keeps running

The writeup is built from whatever has finished by Wednesday morning, and the
screen keeps running afterwards, so arms are queued smallest-and-most-decisive
first:

| Order | Arm | Wall-h | Safe to leave unfinished? |
|---|---|---:|---|
| 1 | benchmark | 5.0 | No, it licenses every other claim |
| 2 | genotype control | 1.6 | No, it is the specificity evidence |
| 3 | discovery screen | 29.0 | **Yes** |

Critical path to a writeable submission is about 7 wall-hours plus however much
of the discovery screen you let run. Partial results are valid results, and that
took a deliberate shuffle: the library order is randomised with a recorded seed
and shards are strided (`items[shard::n]`), so any subset of completed shards is a
uniform sample, where ChEMBL's roughly registration-ordered output would have made
a partial run a biased sample of older drugs. A screen that is 60% done is a 60%
random sample of the approved pharmacopoeia. Nothing waits on a run finishing:
every compound is checkpointed as it completes, `04_score.py` scores whatever has
landed, and `08_manifest.py --write` regenerates `RESULTS.md` from the cache, so
each commit states which results it covers.

#### The genotype control

Tahoe has adagrasib at all three doses (18 samples) and trametinib; sotorasib is
absent. A549 is KRAS G12S. The G12C line is NCI-H2030, chosen by counting cells.

| Candidate | Vehicle control cells in 12M scanned | Verdict |
|---|---|---|
| NCI-H358, Calu-1 | **absent from Tahoe entirely** | the field-standard G12C lines are not in the atlas |
| NCI-H2122 | 12 | too shallow to build a control pool from |
| NCI-H1792, NCI-H2030, NCI-H23 | thousands each | usable |

NCI-H2030 is KRAS G12C homozygous; H1792 and H23 retain a wild-type allele, which
was expected to blunt the contrast. The measured data refutes that zygosity
reasoning, below.

##### What the measured data already says, before any prediction

Measured Tahoe data only, no CellGemma involved, and the bar the prediction has
to clear (`scripts/12c_allele_specificity.py`):

| line | KRAS | adagrasib genes moved | trametinib genes moved | ratio | adagrasib genes >2-fold |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 420 | 7,184 | 0.058 | 76 |
| NCI-H1792 | G12C het | 1,594 | 2,079 | 0.767 | 308 |
| NCI-H2030 | G12C hom | 1,178 | 9,273 | 0.127 | 285 |

Both G12C lines beat G12S on both statistics, so the allele effect is real, but
the heterozygous line shows the larger normalised response, so zygosity does not
order the magnitude. The ratio is the wrong statistic to lead with, because
trametinib normalisation needs comparable denominators: trametinib moves 9,273
genes in H2030 against 2,079 in H1792, so H2030's ratio inherits a 4.5x larger
denominator and collapses. The effect-size count does not, with adagrasib genes
above two-fold at 4.1x and 3.8x A549 for the two G12C lines, agreeing with each
other and separating cleanly from G12S. Lead with the count, carry the ratio
beside it with the caveat.

Cells with at least 1,000 detected genes, counted across 12M (vehicle /
adagrasib): NCI-H1792 4,949 / 2,311, A549 4,871 / 2,500, NCI-H2030 4,497 / 1,924,
NCI-H23 4,403 / 1,893, NCI-H2122 12 / 3. With 4,497 vehicle cells there is no
scarcity to work around, so this arm runs at 10 cells x 3 samples, one Slurm task
per line so a failure cannot take out both halves of the contrast; an earlier
design ran 4 cells x 6 samples assuming scarcity. Adagrasib binds the G12C
cysteine covalently and does nothing to G12S, so:

> Adagrasib should separate NCI-H2030 from A549. Trametinib, acting on MEK
> downstream of KRAS, should hit both.

##### What is measured and what is predicted

The arm's two halves do not have the same evidential standing. For A549 the
answer is already measured: adagrasib moves 420 significant genes against
trametinib's 7,184 in Tahoe's own pseudobulk contrasts, so the test is whether
CellGemma reproduces that 17-fold asymmetry. For NCI-H2030 an earlier version
said no pseudobulk contrast could be located, which was wrong, and the reason is
worth keeping: cell lines sit in contiguous but not lexicographic blocks in the
pseudobulk table, so the binary search used was invalid. H2030 is there, in files
984-1005.

| Claim | Standing |
|---|---|
| Adagrasib does little in a KRAS G12S line; trametinib does a lot | **measured** in Tahoe, independently of any prediction |
| CellGemma reproduces that asymmetry in A549 | **tested** against the measurement |
| The asymmetry is larger in a G12C line than in G12S | **measured** in Tahoe for both G12C lines (4.1x and 3.8x A549 on adagrasib genes above two-fold) |
| Zygosity orders the size of the effect | **refuted**, the heterozygous line shows the larger normalised response |
| CellGemma reproduces the cross-line asymmetry | **tested, and it does**, see below |

##### The genotype arms came back, and this is the project's clearest positive

![CellGemma reproduces the KRAS-allele interaction](genotype_control.svg)

Genes moved in the predicted response to adagrasib, beside the measured counts
from the same three lines:

| Line | KRAS | Predicted genes moved | vs A549 | Measured | vs A549 |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 436 | 1.0x | 76 | 1.0x |
| NCI-H1792 | G12C het | 2,314 | **5.3x** | 308 | **4.1x** |
| NCI-H2030 | G12C hom | 2,612 | **6.0x** | 285 | **3.8x** |

Right direction, roughly the right magnitude. Absolute counts differ because a
model's gene list and a DESeq2 contrast are different quantities, so the ratios
are what is compared. The control is what turns this from a correlation into a
result: trametinib acts on MEK, downstream of RAS, and its predicted counts are
2,896 / 2,718 / 2,856, a 6% spread against adagrasib's six-fold, so the model is
reproducing a drug-by-genotype interaction and not a line that reacts more to
everything. It also does not invent a response where there is none, since
per-gene direction agreement for adagrasib is 0.509 in A549, chance, against 0.73
and 0.78 in the two G12C lines, while trametinib sits at 0.89, 0.89 and 0.86
across the three lines.

Two caveats travel with it. Both compounds and all three lines are in Tahoe, so
this is recall of fine-tuning data and not generalisation, the same class A
caveat as the main benchmark. And it is one compound per arm across three lines,
so the exact multiples are indicative; the pattern carries, not 5.3 versus 4.1.

The raw cells are a fallback: NCI-H2030 has 4,497 vehicle and 1,924 adagrasib
cells with at least 1,000 detected genes, so a missing precomputed contrast is a
contrast nobody has run and not absent ground truth, and
`scripts/18_pseudobulk_contrast.py` computes one from the raw cells, emitting the
same columns `16_benchmark_tahoe.py` consumes. The line recommendation changed
twice, NCI-H2122 picked first for genotype similarity and NCI-H358 next as the
field standard, and neither survived being counted in the atlas.

Trametinib is also the confounder control. TP53 is wild-type in A549 and mutated
in every G12C lung line in the panel, so TP53 status rides along with KRAS allele
and this design cannot separate them; if adagrasib separates the lines and
trametinib does not, the separation tracks something KRAS-allele-specific without
proving the allele. No line in the atlas would let the project do better, so the
confound is named in the writeup. Dose is 0.5 µM throughout, because Tahoe
profiled only 0.05, 0.5 and 5 µM and any other value is off-distribution.

### Compound identity across sources
The benchmark library comes from Tahoe's own SMILES and the discovery library
from ChEMBL, which are not guaranteed to be the same strings for the same drug.
If they diverge, a drug entering twice under two structures double-counts in the
ranking and can look like a reproducible hit, and the seen-vs-unseen split
breaks. So every SMILES goes through one RDKit path regardless of source (largest
fragment, uncharge, normalise) and compounds are keyed on the InChIKey of the
parent, never on name and never on a raw SMILES string, so erlotinib
hydrochloride from ChEMBL and erlotinib from Tahoe collapse to one record. One
rule is easy to get backwards: match on the canonical key, but prompt with the
source's original SMILES for the benchmark arm, since the benchmark compares
predictions against Tahoe's measurements and canonicalising would change the
input being compared. `Compound` keeps both.

#### The discovery library

Source: ChEMBL `max_phase=4`, `molecule_type == "Small molecule"`, fetched
2026-12-15 via `scripts/02a_fetch_approved.py`. Proteins, oligonucleotides and
oligosaccharides are excluded, since CellGemma takes SMILES.

| Step | Compounds |
|---|---:|
| ChEMBL approved, with a name and SMILES | 3,417 |
| Small molecules only | 3,311 |
| Parsed by RDKit | 3,311 |
| **Unique after desalting + InChIKey dedup** | **2,201** |
| Duplicate records collapsed | 1,110 |
| ...of which the raw SMILES differed | 968 |
| Distinct skeletons | 2,118 |

A third of the raw library was duplicates: 1,110 records collapsed, 968 of them
written as different SMILES strings. Keyed on name or raw SMILES they would have
entered as separate compounds, inflating the library by 50%, and a drug appearing
three times could have looked like a reproducible hit. The population is
nameable: approved small molecules in ChEMBL as of 2026-12-15, deduplicated by
parent InChIKey.

#### The real size of the discovery screen

Measured against the LINCS L1000 compound set (28,574 SMILES from the LINCS 2020
`compoundinfo` table, which supersedes the GSE92742/GSE70138 metadata):

| Class | Compounds | Share |
|---|---:|---:|
| `seen`, exact InChIKey in LINCS | 1,171 | 53.2% |
| `near_seen`, skeleton match only | 224 | 10.2% |
| **`unseen`, the real discovery set** | **806** | **36.6%** |

63% of the library would have been mislabelled as unseen chemistry, inflating the
generalisation claim nearly threefold, reported over 2,201 compounds when only
806 are novel to the model. SciPlex 3 and EmeraldBay are also in the fine-tuning
mix and not yet subtracted, so 806 is an upper bound and the README should say
"unseen by LINCS and Tahoe" until they are folded in.

#### Three match classes, not two

| Class | Tier | Meaning |
|---|---|---|
| `seen` | A | Full InChIKey is in a fine-tuning set |
| `near_seen` | A* | Skeleton matches, stereochemistry or protonation differs |
| `unseen` | B | Skeleton absent from every fine-tuning set |

`near_seen` exists because an enantiomer of a training compound is not honestly
unseen chemistry. `02_build_library.py` reports the three counts and flags any
drug name mapping to more than one structure, which means a source has it wrong.

The fine-tuning list comes from the weights, not the paper: the snapshot ships
one decoder per fine-tuning dataset, and there are thirteen, `dong`,
`emeraldbay`, `hepg2`, `jurkat`, `k562`, `l1000`, `norman`, `parse`, `rpe1`,
`sciplex`, `tahoe`, `tisch`, `vcc`, which `chem.decoder_sets()` reads from the
snapshot so it cannot drift from the weights in hand. That is four more than this
repo used to name: `tahoe` and `l1000` are checked and measured above, `sciplex`
and `emeraldbay` have identities not yet fetched, and the other nine are not
checked. Class C is defined against all thirteen, so a compound clearing only the
checked sets is reported as `C?` rather than `C`. Several of the nine are genetic
or cytokine perturbation sets and may hold no small molecules, but "probably no
compounds" is a guess running in the direction that inflates the headline. The
SciPlex and EmeraldBay fetches are needed only for compound identities, since the
decoder being in the snapshot settles that they were training sources.

#### What each class can actually be used to claim

Neither comparator is independent of the model, since Tahoe-100M and LINCS L1000
are both in the fine-tuning mix, so every measured accuracy number here is
measured against data the model was trained on. Compounds are reported in three
classes and never pooled into one headline figure.

| Class | Definition | Comparator | What a correlation there means |
|---|---|---|---|
| **A** | in Tahoe | Tahoe pseudobulk DESeq2, same line, same dose | **Recall of training data.** A floor, not a result: failing here sinks everything, passing proves only that the fine-tuning took |
| **B** | in LINCS L1000 but not Tahoe | measured L1000 A549 signatures | **Intended** as the nearest thing to measurable generalisation. In practice unusable: Tahoe and L1000 agree with each other at chance on the same compound, so a score against L1000 cannot separate a good model from a bad one. Reported anyway, and the expectation was recorded in advance |
| **C** | in none of Tahoe, LINCS, SciPlex 3, EmeraldBay | **none exists** | nothing. No correlation can ever be reported for class C |

How the library divides, over the 2,427 launched drugs of the Broad Drug
Repurposing Hub (the set the classical arm is scored on; the ChEMBL discovery
library is counted separately above):

| Class | Compounds | Share | Matched on |
|---|---:|---:|---|
| **A**, in Tahoe | 227 | 9% | normalised name against Tahoe's 379-compound list |
| **B**, seen elsewhere, not in Tahoe | 1,408 | 58% | exact SMILES or name (L1000), named TISCH2 cohorts |
| **C**, in no fine-tuning source | **791** | **33%** | absence from all of them |
| **U**, withheld | **1** | 0.04% | falls under a TISCH2 cohort named only as a drug class |

Class U is one compound, nedaplatin, because one cohort is described as
"neoadjuvant platinum/taxane chemo" with no agent named; it is held out of every
claim in both directions, since this project cannot determine which it would
support. Rank agreement is reported stratified by class, so the memorisation
number and the transfer number cannot be quoted as one figure.

The 33% is an upper bound, not a measurement, because only 2 of the 13 decoders
have been checked for compound overlap. The other 11 are now resolved from the
technical report:

| Dataset | What it is | Compounds |
|---|---|---|
| `tahoe`, `l1000` | small-molecule atlases | **checked** |
| `norman` | CRISPRa gene pairs | none |
| `k562`, `rpe1`, `jurkat`, `hepg2` | the four cell lines of the Nadig & Replogle CRISPRi screen | none |
| `vcc` | Virtual Cell Challenge, genetic | none |
| `dong` | PBMC cytokine treatments | none |
| `parse` | split-pool PBMC cytokine screen, ~20 cytokines | none |
| `tisch` | **class "Single-cell Clinical", the perturbations are real patient therapies** | **yes** |
| `sciplex`, `emeraldbay` | small-molecule screens | identities not yet fetched |

`tisch` was nearly missed and was the dangerous one, since its name reads like an
atlas and this repo had it on the "unlikely to hold compounds" list. It is 20
patient cohorts, and report Table A.1 names each therapy: sixteen are antibodies,
CAR T products or radiotherapy, out of scope because CellGemma takes a SMILES,
and the rest are bortezomib, ibrutinib and temozolomide (the last with
radiotherapy, not as a single agent), plus two cohorts named only as classes,
"neoadjuvant platinum/taxane chemo" and "targeted anti-myeloma drug regimens".
Bortezomib is why this is a real problem: it is the top-ranked compound in the
classical baseline's own positive control, and a transcriptional reversal screen
surfaces proteasome inhibitors readily, so nominating it while the writeup called
it unseen would have been a wrong claim checkable in one search.

`chem.tisch2_exposure()` handles it. A compound named in a cohort is simply seen,
so bortezomib, ibrutinib and temozolomide are class A and in Tahoe as well, while
a compound covered only by a cohort named as a drug class is withheld into class
U: any platinum (detected from a Pt atom in the structure, since a name list
would never be complete), any taxane, and the common anti-myeloma agents. Being
careful cost exactly one compound, since everything else in those classes was
already in L1000 and so in class B. Remaining exposure is SciPlex 3 and
EmeraldBay only, whose realistic effect is to move some compounds out of C and
into B, weakening the headline slightly instead of invalidating anything. Sets
confirmed to hold no compounds are treated as fact, so they no longer degrade
every compound to `C?`.

> **Caveat on all of this.** Mapping decoder *filenames* to datasets is a reading
> of the filenames. The report states only that a separate decoder is trained per
> dataset and per training partition; it does not publish the mapping. `hepg2` is
> the standing reminder: it is not a dataset at all, but one cell line of a
> CRISPRi screen.

Class C is the class this project most wants to make a claim about and the one
with no measurement, structurally, since a compound nobody has profiled has
nothing to be compared against. So the claim about class C rests on three things
that are not correlations, and it is worded that way:

1. the genotype controls, adagrasib separating G12C from G12S and trametinib
   hitting both, which test whether predictions track biology the model was not
   told about at prompt time;
2. mechanism coherence of the hit list, a consistency check and not an accuracy
   measurement;
3. retrospective clinical validation, whether compounds already in lung cancer
   trials surface near the top without being filtered on that fact.

`cellgemma_screen/chem.py` computes the split (`evidence_class`,
`evidence_split`), raising instead of guessing if a fine-tuning set is not
supplied and returning `C?` rather than `C` when one was declared unavailable, so
an incomplete subtraction shows up in the output instead of inflating class C. As
of 15 Dec, SciPlex 3 and EmeraldBay are not yet subtracted, so the current
numbers are `C?`.

#### So how are candidates picked instead?

The ranking statistic this screen was designed around was measured against real
experiments and found to be [at
chance](results.md#the-central-negative-result-the-ranking-step-does-not-work).
That cancels one selection rule, sorting the library by reversal score and taking
the top N, which is now kept as a reported baseline and is not allowed to choose
anything. The shortlist the evidence agent evaluates is a diversified candidate
set (`cellgemma_screen/selection.py`, `scripts/22_select_candidates.py`):

- Round-robin across mechanism-of-action classes: pass one takes the best
  candidate from every class, pass two the second-best, so no class can occupy the
  shortlist.
- At most one compound per chemical scaffold (InChIKey block 1), which stops four
  salts or analogues filling the panel; the salt-pair control puts within-pair
  distance at 0.054 against 0.317 between random compounds.
- The predicted response is one input among four, weighted coherence 0.40,
  genotype consistency 0.25, stability 0.20, connectivity 0.15, with connectivity
  capped at 0.25 in code, where a weighting that makes the reversal score the sort
  key raises an error naming this result.
- Reactome release 98, loaded after the fact, gave every drug between 2,197 and
  9,419 expected genes across 2,874 sets and all 36 still scored exactly 0.0000,
  because `signed_ranking` returns bare gene names with direction carried by
  position while `coherence` read direction from a `-` prefix that was never there,
  so every gene read as up-regulated against a pathway passed in as expected-down.
  Supplying the missing file would not have fixed it, and a quietly zero score is
  harder to notice than a crash; `scoring.signed_tokens` now keeps direction in
  each token, `coherence` raises on a position-coded list, and
  `tests/test_selection.py` pins both.
- Read correctly, the measure behaves sensibly, which checks the measure and does
  not validate the candidates: erlotinib, the accidental positive control, ranks
  first at 0.1841, then selinexor 0.1580 and binimetinib 0.1048, the three real
  oncology drugs in the set, with 28 of 36 nonzero and median nonzero 0.0493. The 8
  with no curated Hub target score zero by construction, so an input carrying 40%
  of the priority silently penalises every unannotated compound.
- The scores are not comparable between drugs, because `expected_genes()` unions
  every set whose name mentions the target or whose members contain it, so set size
  dominates: propiverine is first on broad and tenth on tight, and even the tight
  variant is uneven, since CHRM1 and HRH1 sit in large GPCR sets, leaving
  propiverine and fexofenadine with 543 expected genes against eliglustat's 2,197.
- Bazedoxifene's 0.0582, twelfth of the 28, is not a verdict on it: the Hub
  annotates ESR1 and ESR2 only, so the measure looks at oestrogen receptor pathways
  while the gp130 mechanism its case rests on is absent, and the hand check that
  found IL6ST down in 24 of 30 draws is the one looking at the relevant mechanism.
- The 36 were not reselected when this was measured. Rerun over the completed
  screen, 8 of the 36 survive; the comparison isolating code from data is in
  [results.md](results.md#how-much-of-this-shortlist-is-the-selector-and-how-much-the-data).
- In the submitted run two of the four weights decided nothing. `genotype_delta`
  is empty in all 36 rows of both shortlists because `scripts/freeze.sh` passes no
  `--genotype`, and `_normalise` maps that flat column to 0.5, so 65% of the weight
  entered as one constant. Coherence was silently 0.0 for every compound because
  `coherence()` was handed `scoring.signed_ranking`, not because of the missing
  `--pathways` flag, the explanation this file used to give: `freeze.sh` still
  passes no `--pathways` and the completed screen has live coherence spanning 0.0
  to 1.0 across 26 distinct values, `expected_genes` falling back to curated target
  symbols. The ordering came from stability at 0.20, connectivity at 0.15 and the
  generic-response discount, with `sign_consistency` a constant 1.0 as recorded
  below, so stability was its IQR half alone: honestly a two-input score inside
  hard diversity constraints.
- The connectivity cap was bypassed, not breached. The declared weight stayed at
  0.15 and `select()` raises above `CONNECTIVITY_WEIGHT_CAP = 0.25`, but of the
  0.35 of weight that varied between compounds, connectivity was 0.15, or 43%, so
  the cap bounds the declared weight and not the influence. There is also no GMT
  file anywhere in the tree, so coherence has never been computed in this project
  at all.
- The head of the predicted response is not compound-specific, which is the
  mechanism behind the near-random ranking: over all 630 pairs of the 36
  candidates, consensus top-50 upward gene lists overlap by a mean of 21.2 genes of
  50 against a uniform control's 0.22, so unrelated compounds share 42% of their
  top fifty, two thirds of it ribosomal and translation machinery, and connectivity
  is computed over those heads. `generic_fraction` cannot see it, since
  `GENERIC_PROGRAMME` is 27 hand-listed proliferation and stress genes with no
  ribosomal protein among them and only RPL12 and RPL26 appear in 90% or more of
  the compounds. Method, quartiles and the limit of the control are in
  [shared_head.md](shared_head.md).
- The picks mostly do not reverse the signature. Connectivity enters as
  `-connectivity`, so a reverser scores negative, and only 8 of the 36 are
  negative: bazedoxifene +0.189, saquinavir +0.126, selinexor +0.231, selected on
  class diversity and stability despite the reversal term. Nobody should read the
  shortlist as a set of predicted signature reversers.
- Coherence asks whether the predicted response looks like the compound's own
  curated target pathway and not the generic stress programme. It is a weak proxy,
  since a drug need not move its target's transcript, so it is weighted, never a
  filter, and unannotated compounds compete in an `unannotated` class.
- Compounds whose predicted response is mostly the generic programme are rejected
  with a reason, not ranked low: TOP2A moves in 247-251 of 375 compounds and
  CYP24A1 in 212-226, and a panel built on those genes is the cytotoxic-dominated
  hit list oncology screens always produce.

If the score cannot say which compound is best, the rational move is to spend the
slots on different hypotheses, and a panel spread over mechanisms survives the
ranking being wrong where a top-N list does not. Testing a wider slice costs
nothing, since all 2,201 compounds are predicted anyway. The script prints the
top-N-by-reversal-score beside the selected set and reports how many compounds
they share, so a reader can see the two disagree.

##### The candidate set is drawn from a partial screen, and says so

Every number describing the screen's extent lives in generated files:
`RESULTS.md` is rewritten from the cache on each freeze, and every row of
`results/candidates.csv` carries `n_screened`, `n_library`, `selectable_pool` and
the funnel sentence, so this section describes a snapshot and stays correct when
a larger one is pushed. At the submission snapshot the screen is a prefix of the
library in the low hundreds of compounds, of which about 40% are scorable. At
07:16 UTC on 16 December it stood at 524 compounds, with two tasks running against
eight earlier, both at their four-hour wall, no free GPUs and 18 jobs queued
ahead; twelve shards are partial and owe 105 compounds between them, each killed
mid-shard at the wall, and while a compound already written is skipped on
resubmission and the watchdog resubmits once the array drains, they sit behind 53
shards that have not started. The snapshot is unaffected, since a compound counts
wherever in the library it sits.

That prefix is an unbiased random sample, because the library order is shuffled
with a recorded seed and read in strides, where ChEMBL's roughly
registration-ordered output would otherwise have sampled older drugs. Since "an
unbiased sample of a third of the library" and "the library" are different
claims, the fraction is generated from one place, `selection.screened_note`, and
written into every row of the candidate table, the console output and the figure
caption. The table also carries `class_pool_size` per row, and the runner names
any mechanism class with exactly one candidate, since that pick was not chosen
over its peers and is the row most likely to change.

##### Most approved drugs cannot be ranked at all, and that is a finding

Measured on the first 320 discovery compounds: 186 of them, 58%, move too few
signature genes to produce a score and are flagged `scorable=False`, leaving 134
rankable, far worse than the benchmark arm's 41% because the discovery library is
mostly non-oncology drugs that barely touch these genes. A majority of approved
drugs do not perturb a solid-tumour signature enough to be scored against it,
which says how far signature reversal reaches across a real repurposing library.
Two consequences are handled in code. An unscorable compound is never a zero:
`connectivity()` returns `NaN` below `MIN_SIGNATURE_OVERLAP`, `aggregate()` marks
the compound unscorable, `04_score.py` removes it from the ranking, and
`select()` rejects it with a reason, where scoring it as 0.0 would park it
mid-table looking like a measured neutral, the exact bug that showed up when
adagrasib and bortezomib both came back at `+0.000`. And the share-of-pool figure
is computed against the selectable pool, about 40% of what was screened, so at
320 screened, 24 candidates is 18% of the 134 scorable and not 7.5% of 320; the
funnel is printed and written into the candidate table (screened, scorable,
not-generic, selected) with the count rejected at each step.

The selector needs no minimum n: simulated over the Repurposing Hub's actual
long-tailed mechanism distribution, the round-robin fills all 24 slots with 24
distinct mechanism classes at every size from 120 compounds to 2,201. What
changes with n is what the shortlist means. Simulated over the Hub's distribution
at the measured 42% scorable rate, three seeds per row; these are projections for
orientation, and the real values come from the candidate table.

| Compounds screened | Selectable pool | Share | Picks the scoring chose |
|---:|---:|---:|---:|
| 360 | 92-104 | **23-26%** | **11-16 of 24** |
| 500 | 130-143 | 17-18% | 12-15 of 24 |
| 700 | 185-194 | 12-13% | 12-15 of 24 |
| 2,201 | ~600 | 4% | 17 of 24 |

Pool is the scorable count after the generic-response filter. Which compounds
finish first moves "picks the scoring chose" by five within a row, which is why
it is read off the run.

##### What stops being meaningful at this scale -- say it before you are asked

Mechanism entropy is degenerate and no longer printed: it is 1.00 whenever every
pick is a distinct mechanism class, which is almost always, because the library
has hundreds of classes and the per-mechanism cap never binds. It was 1.00 at
every screen size from 350 to 2,201 in simulation, and 1.00 both when every class
has one candidate and when every class has three.

The statistic that does move is how many picks came from a class with more than
one candidate, where the weighting decided something: 11 to 16 of 24 at a
snapshot of a few hundred compounds and 17 of 24 at the full library, the rest
being the only candidate in their class, placed by the diversity constraint. It
is printed beside the funnel and written into the candidate table as
`picks_chosen_within_class`, with the thin-class list naming which rows those
are. So the panel's breadth is real, and at this snapshot size roughly half of
its composition is the diversity constraint and not the model's scoring, which is
what selecting 24 compounds from a pool of ninety looks like and stops being true
as the screen fills in. At a hundred-odd compounds the shortlist is a third of
everything selectable, so `selectivity_note` prints the share and, above 20%,
says the set should be read as a sample of the selectable pool and not a
selection from it. At that pool size most of the library's mechanism classes are
not represented at all, so the "absent from the sample, not from the library"
sentence matters far more at 350 screened than at 1,400.

#### A bug that put unmeasured compounds in ranked positions

Found by running the hit scorer early against benchmark compounds, which is the
argument for running it early. The disease signature is 300 genes and CellGemma
names a few hundred to a few thousand of about 17,800, so expected overlap is
roughly six genes; the statistic returned `0.0` on zero overlap, and 0.0 ranks,
so adagrasib and bortezomib sat mid-table at exactly `+0.000` looking like
measured neutrals. The opposite direction is the dangerous one, since a tiny
overlap produces a real number off almost nothing: vilanterol scored +1.618, the
strongest signal in the entire set, off a median of three overlapping genes.

Output length varies roughly tenfold between compounds, so this is a property of
the compound and not of the signature: 83 of 206 compounds (40%) name fewer than
five signature genes per draw. `connectivity()` now returns NaN below that
threshold, `aggregate()` refuses to summarise mostly-unscorable draws, and
`04_score.py` removes those compounds from the ranking and prints how many it
dropped. A compound the model said too little about is not scored weakly; it is
not scored.

> **The obvious alternative fix is wrong, and it is worth knowing why before
> anyone reaches for it.** The signature's strongest genes are lung-identity
> genes, and only **8 of the top 150** are expressed in A549 at all, so
> restricting the signature to genes the cell expresses looks clearly correct.
> It is not: **86% of a typical output's genes are not in that output's own
> prompt**, so the model does not stay inside the cell it is shown, and the
> restriction would discard most of what it can reach.

#### The pipeline reproduces, and the control was free

![The same molecule, scored twice, independently](reproducibility.svg)

Tahoe lists several drugs in two salt forms, which differ in SMILES, so they ran
as separate compounds on separate shards with separately drawn control cells
while being the same molecule in solution. Six such pairs were already in the
compound list.

| Pair | Gap between the two runs |
|---|---:|
| larotrectinib | 0.018 |
| neratinib | 0.033 |
| belumosudil | 0.050 |
| irinotecan | 0.058 |
| fluvoxamine | 0.081 |
| crizotinib | 0.107 |

Median within-pair gap 0.054, against 0.317 between random compounds, on a scale
spanning 1.45. Six-fold tighter, so control-cell sampling, prompt construction
and scoring all reproduce across runs that shared nothing. It does not test
whether the predictions are right, and the figure says so.

#### Why mid-pack positive controls are the correct result

The scorer used to print "if these are not near the top, stop and fix the
pipeline", which was wrong and has been replaced. A549 is EGFR wild-type and KRAS
G12S, erlotinib and adagrasib have no target in it, and bortezomib is
pan-cytotoxic, which is what the selectivity panel exists to push down, so
mid-pack is correct here and a pipeline putting them at the top would be showing
the selectivity filter failing. A fault would look more specific: a
genotype-*matched* control scoring near zero, or a control that cannot be scored
at all, which is what the scorer now says.

### What the shortlist actually found

The screen has run to completion over all 2,201 compounds in the discovery
library, of which 905 were rankable, and the evidence agent ran over the whole
shortlist: all 36 candidates assessed, zero `ERROR` rows, 175 verified citations,
none fabricated.

| Verdict | n | Compounds |
|---|---:|---|
| STRONG | 6 | encorafenib (9 citations), ceritinib (11), erlotinib (8), olmutinib (7), palbociclib (8), brigatinib (8) |
| PLAUSIBLE | 13 | alpelisib, amlexanox, belinostat, caffeine, chloramphenicol, cobimetinib, diltiazem, dipyridamole, etoricoxib, fexofenadine, olaparib, quinidine, sulfinpyrazone |
| WEAK | 6 | amantadine, benzbromarone, dapsone, gemfibrozil, methacholine, olanzapine |
| INSUFFICIENT_EVIDENCE | 11 | armodafinil, buflomedil, capecitabine, flunisolide, halcinonide, ospemifene, pretomanid, probucol, pyrazinamide, quinestrol, travoprost |

So of 36 mechanistically distinct candidates drawn from a complete screen of
2,201 approved drugs, 6 have strong published support, 19 have some, and 11 have
essentially none. For those 11 there is no published evidence either way, an
absence of evidence and not evidence against, which is why the next step is
dosing cells. A shortlist that came back mostly well-supported would mean the
selector had rediscovered the textbook.

The earlier shortlist, drawn from the first 1,000 compounds and reported as 3 / 7
/ 26, is in `results/submitted_1000/` for the turnover comparison. Only 8 of
those 36 survive the full run, and holding the 418-compound pool fixed while
changing only the selection code keeps 22 of 36, so the code change and the extra
screening contributed about equally; the full decomposition and the robustness
arms run against that shortlist are in
[results.md](results.md#the-superseded-shortlist-and-the-arms-that-were-run-on-it).

#### What STRONG means here, and what it does not

The whole strong tier is drugs already in oncology. All six are cancer drugs,
five hold a United States approval (olmutinib does not), four of those five are
approved for lung cancer, and none matches A549's genotype: every citation naming
a genotype names BRAF V600E, EGFR-mutant or ALK-rearranged disease, while A549 is
KRAS G12S. Encorafenib now holds an approval in metastatic BRAF V600E NSCLC with
a limitation of use against wild-type BRAF, so it is not repurposing at all, and
palbociclib is the only one of the six with no lung indication and the weakest
under the subject-heading audit, at 1 passing citation of 8. That is the concrete
reason the selector may not reward published evidence: a term that did so would
turn a repurposing screen into a detector of drugs already in use.

STRONG means there is strong published literature about this drug in lung cancer,
not a good bet in this cell line. The dossier records a caveat per compound, and
for two of the submitted run's three strong verdicts the caveat is the more
informative field.

- Erlotinib is not a discovery: a known EGFR inhibitor the selector happened to
  pick, and A549 is EGFR wild-type. The model's own caveat says the direct clinical
  support is *"a single case report plus a review"* and *"efficacy is confined to
  the EGFR-mutant subset of lung adenocarcinoma, so the mechanistic link does not
  generalize to EGFR-wild-type disease."* Its value is as a sanity check on the
  literature step: a candidate with real published evidence comes back STRONG, which
  licenses reading the 26 zeros as absent literature instead of broken retrieval.
- Binimetinib's STRONG rests on the wrong 2 to 3% of patients, since the citations
  are BRAF V600E literature, encorafenib plus binimetinib in BRAF-mutant NSCLC, and
  not the KRAS biology this screen targets. The caveat is explicit: *"driven by BRAF
  V600E (2--3% of cases), not lung adenocarcinoma biology as a whole; in the more
  common KRAS-mutant setting, binimetinib's single-agent benefit is unproven and the
  cited work addresses resistance rather than efficacy."* A reader who sees only the
  verdict will take this for a KRAS result, as the first summary of this run did.
- Selinexor is the interesting one: an exportin (XPO1) inhibitor approved in
  multiple myeloma that nobody screening for lung adenocarcinoma would reach for by
  hand. The retrieved work is specific, XPO1 being overexpressed in NSCLC and
  mislocalising p53, FOXO and RB, and selinexor having been tested directly in KRAS
  G12C-mutant NSCLC cells and xenografts with sotorasib, the same genotype this
  project is built around, arrived at independently. Its caveat is the honest
  limit: *"the supporting data are preclinical (cell lines and mouse xenografts)
  ... with no retrieved clinical evidence that selinexor produces benefit in lung
  adenocarcinoma patients."*

#### Reading the verdict scale honestly

The verdict tracks verified citation count, and the number of records the
verifier rejected varies enormously between compounds: binimetinib kept 5 and
dropped 3, erlotinib kept 2 and dropped 14, saquinavir kept 1 and dropped 20, so
a low verdict is partly a statement about retrieval. The label is also measured
to move by one notch between runs on identical evidence (86% stable over the
evaluation panel), so no one-notch difference between two compounds here is a
finding.

This pass ran the graph arm without `--use-targets`, so every citation is about
the compound itself. The same 36 were run again with `--use-targets`, both arms on
PubMed with the index pinned, sharing one retrieval cache, and neither lost a
retrieval round, which an earlier Europe PMC attempt could not claim. Verified
citations go 102 to 140 while citations naming the compound stay at exactly 102,
so the whole gain is 38 target-level sources. Six verdicts moved upward, and the
tally is the wrong thing to quote: vorinostat moved on the same eight citations
before and after, which is judge movement on identical evidence, while
buflomedil, eliglustat and thiothixene moved with no drug-naming citation at all,
on ADRA1A, UGCG and DRD2, whose adrenergic and dopaminergic receptors have no
established role in lung adenocarcinoma. Paricalcitol is the one gain that holds,
zero citations to seven with two naming the drug and a target, VDR, that has real
lung cancer literature. So one convincing gain and four resting on target
inference. Neither candidate the project puts forward moved, and bazedoxifene
gained no target-level source at all, because the Hub annotates it as ESR1/ESR2
while its case rests on gp130, the same blind spot that made its coherence score
meaningless. Full comparison in
[docs/results.md](results.md#the-same-36-candidates-run-again-with---use-targets).

### Hazards
Four ways this work fails silently. The first is an analysis trap; the other
three are pipeline bugs, now blocked in code.

Tahoe pools cell lines into shared wells, so two of its cell lines are not two
experiments. The first attempt at a replicate ceiling compared each drug's A549
response with its own HT-29 response and got 0.992 to 0.996, which would have put
the model 0.41 below a near-perfect bar and inverted this README's conclusion. It
is inflated because a drug's A549 and HT-29 measurements can come from the same
well, sharing dose, batch and handling. The honest comparison is the same cell
line on different plates, which is what `0.611` above comes from, and
`scripts/21_retrieval_ceiling.py` is left in the tree with a header saying it
computes the wrong thing, so anyone wondering whether the cross-cell-line ceiling
was checked finds it answered instead of absent.

Resubmitting a repair array with a different size repartitions everything. A
shard's compounds are `items[task_id::n_shards]`, and `n_shards` comes from
`SLURM_ARRAY_TASK_COUNT`, so resubmitting only the failed tasks of a 32-task
array as a 4-task array reassigns every compound against a new stride: some
redone, most never run, no error, and a final count that never reaches the
expected total. `03_run_screen.py` now stamps the shard count in the output
directory and refuses a mismatch; to rerun failures, resubmit the same array size
and let per-compound checkpointing skip finished work.

Reasoning models return a thinking block first, so `response.content[0].text`
raises `AttributeError` on Opus 5.5. This cost a run: the screen completed,
reached the evidence step, and died on its first model call. Use
`evidence.first_text()`, which selects the first text-type block and names the
`stop_reason` if there is none.

Batch 32 OOMs on a 44 GB card. Peak memory is set by the longest sequence in a
batch, and output length varies enormously: median 1,196 genes, mean 1,756, p95
3,682, max 3,972, with 49% of generations over 2,000, so a batch drawing several
long ones blows the margin. Batch 16 leaves ~17 GB spare and is the default. (An
earlier median of 266 came from an unrepresentative file; the figures above are
over 1,050 records, with zero duplicate genes at any length.)

### Limitations, stated up front
Things a reviewer would find; better to have named them first.

The control cells are the deepest-sequenced fraction of the pool. The prompt
requires exactly 1,000 non-zero genes, and `top_genes` keeps only genes with
expression strictly above zero, so of the A549 vehicle cells scanned, 66 were
rejected as too sparse and 20 kept. This is forced by the prompt format, but it
means the control state the model is shown is not the average control state.

TP53 confounds the genotype contrast, being wild-type in A549 and mutated in
every G12C lung line in Tahoe's panel, so an adagrasib-only difference between
the lines could be a TP53 effect; trametinib, acting at MEK downstream of KRAS,
is the control that distinguishes them.

The screen is KRAS-driven LUAD, not LUAD: Tahoe contains no EGFR-mutant lung
adenocarcinoma line, so the osimertinib-style contrast is unavailable and the
hits are specific to a KRAS-driven context.

Signature reversal generates hypotheses, not drugs. A transcriptional readout
says nothing about PK, toxicity, tissue distribution or achievable dose, which is
why the Cmax gate exists, and it only rules candidates out.

Retrospective validation is biased toward well-studied drugs, which are also the
ones most likely to appear in the training corpora.

Cell lines in a dish are not tumours. Everything CellGemma learned about small
molecules came from cancer lines; applying it to a TCGA tumour signature is
extrapolation however it is dressed up.

### Selectivity is missing for most of the screen

Measured on the submitted run, whose rankable pool is the one committed in full:
only 52 of the 418 rankable compounds (12%) have a selectivity value at all, and
every panel column (`brca`, `kirc`, `lihc`, `prad`, `thca`) is blank for the
other 366. Both positive controls, erlotinib and alectinib, are among the blanks,
so the sanity check is available and its answer is that it cannot be performed,
and only 4 of the 36 selected candidates have a value (prednicarbate,
propiverine, binimetinib, selinexor), none of which the selector used.

The cause is an inconsistency between the scorer's two arms, not a threshold: the
target arm summarises draws with `aggregate()`, which drops non-finite draws,
while the panel arm takes a raw mean, which propagates one. `connectivity()`
returns `NaN` below `MIN_SIGNATURE_OVERLAP`, so one thin draw against one panel
signature loses the number, and with 30 draws against 5 panel signatures that is
150 chances per compound. Every one of the 52 survivors has `n_scored = 30`,
against 15 to 30 for the compounds with no value, and a fixture confirms it: 29
good draws plus one thin one leaves connectivity scored at n=29/30 and
selectivity `NaN`.

So the 52 are not a random subset of the screen. They are the ones whose
predictions name enough signature genes in every draw, the same
response-magnitude confound measured in [the benchmark
confounds](results.md#two-confounds-checked), so a selectivity statistic over
them is biased toward verbose, strongly-responding compounds by construction. No
selectivity number from this screen is reported as a property of the screen, and
no figure is drawn from these 52; the synthetic check under [Pipeline
validation](#pipeline-validation) shows the selectivity *code* behaves correctly
on data whose answer is known, and claims nothing about coverage.

Two things follow. `selectivity` is the sort key for `hits.csv` whenever a panel
is passed, so that table is ordered by a column missing for 88% of its rows, and
`04_score.py` now says so in a warning. And the candidate selection does not read
this column, since `selection.priority` reads connectivity, coherence, genotype
delta, stability and generic fraction, with the stability term's spread coming
from the target arm's own IQR, so the 36 selected candidates are unaffected;
that was checked rather than assumed. The fix is to make the panel arm drop
non-finite draws as the target arm does, deliberately not applied here, because
it would reorder every hits table this project has produced, on the day of the
deadline, to improve a column nothing downstream reads.

A smaller finding in the same place: `04_score.py` never writes a
`sign_consistency` column, `scoring.stable_selectivity` is its only producer and
the scorer does not call it, and `22_select_candidates.py` reads
`row.get("sign_consistency", 1.0)`, so it is `1.0` for every compound and the
stability term reduces to its IQR half alone. That reorders nothing, a constant
multiplier being no ranking signal, but the stability weight measures
draw-to-draw spread only, not sign agreement.

### Pipeline validation
![Selectivity separates a real hit from a cell-killer](selectivity_validation.svg)

```
python tests/test_pipeline.py          # scoring assertions
python tests/test_agent.py             # agent graph assertions
python tests/test_chem.py              # compound identity assertions
python scripts/make_validation_figure.py   # regenerates the figure above
```

Three synthetic compounds are constructed with known ground truth and pushed
through the real scoring code:

| Compound | Built to | Connectivity | Selectivity |
|---|---|---|---|
| True reverser | oppose the LUAD signature only | **-1.95** | **+1.16** |
| Noise | random ranking | -0.09 | +0.04 |
| Generic cytotoxic | oppose LUAD *and* the panel | -0.23 | **-1.15** |

The third row is the point. By raw connectivity the cytotoxic looks like a hit,
and in a real oncology screen compounds like it dominate the top of the list:
chemotherapy, HDAC inhibitors, proteasome inhibitors, all already known.
Selectivity sends it negative while the true reverser stays positive. The noise
compound also shows the widest spread across draws, which is the reproducibility
check doing its job.

This demonstrates that the scoring and selectivity pipeline behaves correctly on
data whose right answer is known by construction. It is not evidence about
CellGemma's predictions and not a biological result; the model's accuracy is
measured in Part 1 against Tahoe ground truth. The value of this check is that it
runs anywhere, in seconds, with no GPU and no data, so a failure in the scoring
layer can never be mistaken for a finding about the model.
