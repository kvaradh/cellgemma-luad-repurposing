# CellGemma LUAD repurposing screen

**Author:** Kavin Varadharajulu (sole author)

Scoring every approved drug against lung adenocarcinoma with CellGemma, and
measuring whether the oracle actually carries the information the method needs.

**The headline answer is no -- and the reason is the method, not the model.**

> **A generative cell model predicts drug responses about as well as a repeat of
> the experiment, and the standard screening method fails for both.**

CellGemma gets individual genes right: **0.887** direction agreement over the
complete 372-compound benchmark, beating two null baselines. The statistic that
turns those predictions into a ranked candidate list does not work -- it
correlates with the same statistic computed from real experiments at
**r = +0.161**, and its top 20 recovers 2 of the 20 a perfect predictor would
pick. What makes that readable is the control: **a real experiment, put through
the same scoring, fails the same way.**

Asked *which measurement belongs to which drug*, CellGemma scores **0.595**
mean / 0.643 median over 371 compounds, where 0.5 is nothing drug-specific. So
does a real experiment: **a technical replicate of Tahoe itself -- the same drug,
same line, same dose, run on a second plate -- scores 0.611 / 0.658**, and the
difference is a paired p of 4.3e-06 on a scale where 0.5 is the floor. An L1000
measurement retrieving its own Tahoe measurement scores 0.610. The model lands
on the ceiling on both statistics, by two independent routes, one
cross-platform and one within-platform. Gene by gene the comparison is starker still:
**two real replicates of the same experiment correlate at +0.032, while
CellGemma's predictions correlate with the measurement at +0.145.** The model
matches the measurement more closely than two repeats of the experiment match
each other.

The consequence is that a single transcriptional contrast is too noisy to rank
compounds by signature reversal, whether it comes from a model or from a
pipette. That is a statement about connectivity scoring, and it is measured from
this project's own data rather than argued.

### The whole result in six steps

1. CellGemma gets gene directions right **0.887** of the time on the genes the
   experiment actually moved over the complete 372-compound arm, beating a
   shuffled baseline on 94% of compounds and always-guess-the-majority on 87%.
2. It retrieves drug identity at the level of a **repeat of the experiment**,
   confirmed two independent ways (0.595 vs 0.611 and 0.610).
3. Its predictions track the measurement **more closely than two replicates
   track each other** (+0.145 vs +0.032).
4. Compound-level connectivity ranking is nonetheless **at chance** — and it is
   at chance for a real L1000 experiment put through the same scoring too.
5. The cause is none of the obvious ones: not the model, not the gene set, not
   the statistic, not the sampling. Each is ruled out by its own measurement.
6. **A single transcriptional contrast does not support ranking compounds by
   signature reversal.** That is the finding, and it indicts the method rather
   than either platform.

Almost nobody runs this check, because it needs predictions *and* measurements
for the same compounds in the same cells.

Start with [the predictions are
drug-agnostic](#the-deepest-result-the-predictions-are-drug-agnostic), then [the
ranking step](#the-central-negative-result-the-ranking-step-does-not-work).
Do not read any hit list in this repository before both.

> **Status: the pipeline runs and is validated at the gene level; the ranking
> layer is not supported.** All steps are written, the scoring path is covered
> by tests that run without a GPU, and the end-to-end pipeline reproduces (same
> molecule, independent runs, 6x tighter than between random compounds).
>
> The **disease signature is not needed to run the screen** -- it never enters
> the prompt and is applied at scoring time, so it can be built in parallel with
> the overnight job, and re-scored as often as you like afterwards.
>
> The prompt format is verified byte-for-byte against the README.md inside the
> model snapshot. `python scripts/dump_prompt.py --hash` prints a digest; two
> checkouts showing the same digest have not diverged.

## 1. The gap in drug discovery
Signature reversal is twenty years old: find a drug whose transcriptional effect
is the mirror image of a disease's, and it may push sick cells back toward
healthy. It has always been capped by the **size of the measured perturbation
catalogue** — you can only score drug–cell combinations somebody physically ran.

![What a repurposing candidate looks like](docs/reversal_concept.svg)

CellGemma (released 1 Dec 2026) takes a **SMILES string**, so in principle it
scores any compound with a structure. That removes the cap. Whether it actually
generalises over chemistry, rather than recalling its fine-tuning sets, is an
open question — and it is the question this repo answers before it screens
anything.

## 2. The technical approach

**The whole method on one page.** Everything in section 3 is a detail of this
diagram; every other figure in this README is a *result*, not the approach.

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

Six stages, two of them on GPU. Everything downstream of the cached
predictions is deterministic arithmetic and re-runs on a laptop. The first
stage is shuffled with a recorded seed, so a screen that has not finished
yields an unbiased random sample rather than a biased prefix -- and every
candidate table states the fraction of the library it was drawn from. The band
underneath is the part that decides whether any of it means anything: two
baselines the method has to beat -- classical L1000 reversal over measured
profiles, and a single-pass retrieval control for the agent -- and two
controls that say whether the predictions are real.

`python scripts/make_concept_figures.py` regenerates this figure. The counts
on it are the ones the pipeline computed; none of them are typed in by hand
anywhere except in that script's copy, which `scripts/08_manifest.py`
cross-checks against the cache.

## 3. The method in detail
This README has four sections: the gap, the approach, the method and the run instructions. This is the third. Everything from here to *Running it* is the method -- what each component does, what was measured about it, and what those measurements rule out. It is long because the negative results are load-bearing, and they are reported with their evidence rather than summarised away.

### Two parts, in this order
**Part 1 — benchmark.** Tahoe-100M contains *measured* post-perturbation
expression in A549. So CellGemma's predictions are directly checkable against
ground truth in the same cell line, compound by compound, split into chemistry
it saw during fine-tuning and chemistry it did not. Nobody has published this
number.

**Part 2 — screen.** Then apply it to ~15,000 approved compounds it never saw,
rank by reversal of the LUAD signature, and validate retrospectively.

Part 1 is what makes Part 2 believable.

### The agent layer
![Evidence agent architecture](docs/agent_architecture.svg)

A ranked list of 15,000 compounds is not usable by a human. The agent turns the
top of it into cited, checkable assessments -- and it is built so that its own
usefulness is measured rather than asserted.

**Why this part is a graph and the screen is not.** An agent loop earns its keep
through adaptive sampling: deciding where to spend an expensive call. Every
CellGemma prediction is precomputed, so looping over the screen would save
nothing and `04_score.py` is deliberately a plain function. The *query* space is
different -- you cannot precompute every literature search -- so choosing the
next search given what the last one returned is real adaptive sampling. That is
the only loop in the project, and it sits where a loop belongs.

**Two guards against plausible prose.** An LLM will write a convincing
lung-cancer mechanism for almost any molecule, so a well-written rationale is
not evidence.

1. `verify` re-fetches every citation and checks the record exists and mentions
   the drug (or its target) *and* lung biology, before the model is allowed to
   see it. The model can only cite sources returned by a search it actually ran.
   Unverifiable citations are stripped and **counted**.
2. `critique` checks each claim against its cited abstract and can send the
   graph back for more evidence rather than accept an unsupported verdict.

#### How the agent is evaluated

**The evaluation panel is fixed and external, not taken from the hit ranking.**
An earlier version of `05_evidence.py` labelled the top of `04_score.py`'s
ranking as positives and the middle as decoys. That is circular on its own
terms, and this project went on to *measure* that the ranking carries no
information -- so a high AUROC off that panel would have shown only that the
agent can reproduce a ranking nobody can defend. The panel is now
`assets/evidence_panel.csv`: **24 drugs with an approved NSCLC indication**,
each with the basis recorded, against **two decoy strata of 15**.

Two strata rather than one, because a single pool of random approved drugs
makes the task trivial: the agent would only have to recognise *is this an
oncology drug*. So the decoys are **other-cancer** (imatinib, palbociclib,
abiraterone, venetoclax, olaparib, vemurafenib and so on -- approved oncology
with no NSCLC indication) and **non-oncology** (metformin, atorvastatin,
loratadine and so on). AUROC is reported against each separately. Positives
versus non-oncology is the easy number; **positives versus other-cancer is the
one that means something**, and if the second collapses while the first looks
strong, that is the result and it gets reported as such.

##### Which arm runs on the real candidates, and why it is the one that scores worse

**The final evidence pass over the selected shortlist uses the graph loop, not
the single pass.** The loop costs **2.4x** more and is the **worse classifier**.
It is used anyway, and the reasoning is the point rather than an excuse.

Both arms ran all 54 drugs on **identical cached retrieval, identical prompt and
identical judge**, so the only difference between the columns is the loop:

| | single pass | graph loop | delta |
|---|---:|---:|---:|
| AUROC, decoys pooled | **0.933** | 0.903 | **-0.031** |
| vs other-cancer *(the real test)* | 0.908 | 0.897 | **-0.011** |
| vs non-oncology | 0.958 | 0.908 | -0.050 |
| retrieval rounds | 1.00 | 2.44 | **2.4x cost** |
| hallucinated citations | 0 / 54 | 0 / 54 | - |

**Where the loop loses is mostly the stratum that matters least.** On the
non-oncology decoys -- the easy ones -- it gives up 0.050. On the other-cancer
decoys, which is the comparison with any content in it, the two arms are within
**0.011** of each other, which is one or two compounds at this sample size. So
"the loop is the worse classifier" is true and is not very true: it pays for
its extra searching almost entirely on the decoys that were never hard.

**The baseline's headline is 0.917, not 0.933.** The free-wins deduction below
applies to the single pass: a deterministic verifier settles 10 of 30 decoys
with no model call at all, and no positive gets that. The 0.933 / 0.903 row is
a like-for-like comparison of the two systems; it is not a claim about either
model's own discrimination. No equivalent model-only figure has been computed
for the graph arm, and this README does not quote one rather than mixing
incompatible denominators.

The evaluation below measures **classification**: given a drug, separate the
ones with an approved lung indication from the ones without. On that task extra
searching *hurts*, because thin evidence is usually the correct answer, and a
method that stops early is right more often than one that keeps looking.

The shortlist pass is a different job. It is **recall**: what is there to find
about this compound, and is the biology plausible? Validating biology is not one
pass that either works or does not -- thin evidence is not the same as absent
evidence, and the avenues have to be tried before a compound is set aside. On
that job the loop is demonstrably better, and **loratadine is the proof**: the
single pass never surfaced the xenograft work or the T-cell mechanism, and the
loop did. A candidate list built by the arm that scores better on the benchmark
would have dropped exactly that.

**A methods warning worth more than the result.** On a first pass the graph arm
lost three drugs to Europe PMC failures, and on the partial data it looked
**better** on the hard stratum: 0.929 against the baseline's 0.908. Retrying
those three reversed it to 0.897. **The incomplete comparison pointed the
opposite way from the complete one**, off three missing drugs out of 54. That is
why both arms are reported as covering all 54 and why a partial arm is not
quoted at all here -- not as a general principle, but because this project has
a worked example of it flipping a conclusion.

So, stated plainly and with both numbers: **the loop is the worse classifier,
the better evidence gatherer, and 2.4x the cost. Generating repurposing
hypotheses needs the second of those.** Running the cheaper arm on the
candidates would have been defensible on the benchmark and wrong on the task.

**And its weakness is confidence, not searching.** The sertraline case showed
the loop finding the right literature and then over-committing on the label. So
the shortlist deliverable is the **evidence dossier** -- what was found, with
links, per candidate -- and the STRONG/PLAUSIBLE verdict is printed beside it as
an annotation rather than as the finding. A reader judging the degree from the
citations is the intended use, and `write_dossier` in `05_evidence.py` says so
in the file it writes. `--candidates results/candidates.csv` runs this pass; it
forces the graph arm and reports no AUROC, because a shortlist has no labels to
score against.

##### Baseline arm: results over all 54 drugs

The **single-pass baseline** ran to completion -- 54 of 54 drugs, **0 refusals,
0 retrieval errors**. Everything in this subsection is the baseline alone; the
graph arm's numbers are in the comparison table above.

| | Pooled | vs other-cancer | vs non-oncology |
|---|---:|---:|---:|
| AUROC, all 54 drugs | **0.933** | **0.908** | 0.958 |
| AUROC, the 39 the model actually judged | **0.917** | **0.904** | 0.932 |

**The stratification worry did not materialise, and that is now a measured
statement rather than an assumption.** 0.908 against other-cancer is close to
0.958 against non-oncology, so the agent is *not* winning by recognising
whether a compound is an oncology drug at all. Splitting the decoys was still
the right call: it is the only reason this can be said instead of hoped.

**Quoting 0.933 alone would credit the model with the verifier's work, so both
rows are reported.** Ten of the thirty decoys never reach the LLM: with zero
verified citations the single pass returns `INSUFFICIENT_EVIDENCE` directly, so
a **deterministic filter** made that call, not a language model. Five come from
each decoy stratum, and **no positive gets a free win this way**. Over the 39
drugs the model genuinely judged -- 22 positives and 17 decoys -- AUROC is
**0.917**, and against other-cancer **0.904**. The pooled figure is the system's
performance; the second is the model's contribution to it, and conflating them
is the easiest way to oversell an agent.

**It hedges rather than disengages**, which is visible in the verdicts where the
model did run:

| Stratum | STRONG | PLAUSIBLE | WEAK | INSUFFICIENT |
|---|---:|---:|---:|---:|
| luad_approved | **18** | 2 | 2 | 0 |
| other_cancer | 0 | 6 | 1 | 2 |
| non_oncology | 0 | 3 | 3 | 2 |

Not one decoy drew a STRONG verdict from the model, and not one positive was
called INSUFFICIENT. Mean verdict score is **2.73** for positives against
**0.81** for decoys.

**Zero hallucinated citations out of 54.** The citation drop rate is **77.7%**,
and that number is reported *separately and with its meaning spelled out*: it
counts on-topic search hits the verifier rejected, which is the verifier working
rather than the model inventing. Reporting a 77.7% drop rate as a hallucination
rate would be the single most misleading thing this project could print, which
is why the two metrics were split.

**A decoy is not an evidence-free compound, and that sets the ceiling on any
AUROC against this panel.** `non_oncology` and `other_cancer` label a drug's
*approved indication*, not the state of the literature about it. Two worked
examples came back STRONG from the agent: **loratadine**, where there is real
antihistamine-and-survival literature, and **palbociclib**, where there is
genuine NSCLC literature on CDK4/6 inhibitors. Neither looks like an error. So
the ceiling on AUROC against this panel is set by the mismatch between approved
indication and published evidence, not by the agent -- and a perfect score
against it would be the suspicious result, not the good one.

**Refusals are counted, not scored.** `claude-opus-5-5` returns
`stop_reason="refusal"` with no content on prompts whose retrieved literature is
thin, reproducibly and **biased toward the decoys** -- loratadine 2/2, metformin
2/2, osimertinib 0/7. Scoring those as "no evidence found" would manufacture
exactly the separation the test is trying to measure, so refusals are tallied
per stratum and excluded from the AUROC, and the run is pinned to
`claude-opus-5` for both arms.

That contradicts an earlier result in this project, which found **6 of 6 usable
and no refusals** from the same model. Both stand: they were measured on
different prompt shapes. Neither is dropped, because "this model refuses
sometimes, depending on the prompt" is the honest summary and a reader who finds
only one of the two numbers would be misled.

**Two corrections to the metrics themselves.** The hallucination figure was
mislabelled and is now split in two: a **citation drop rate** for papers the
verifier rejected, and a real **hallucination rate** counting bracket numbers
cited that were never supplied. They answer different questions and the first
was being reported as if it were the second. And the retrieval cache is now
**query-level**, so both arms see identical literature -- previously the graph
and the single-pass baseline retrieved independently and were then compared on
different papers, which is not a comparison.

The agent is also barred from using trial status as evidence. "Already in trials
for lung cancer" cannot be both a filter inside the agent and the validation
signal, and it is being used here as validation.

This is the part that decides whether the agent is a contribution or decoration.

**Decoy discrimination.** The top hits are mixed with matched compounds from the
middle of the score distribution, shuffled and unlabelled. The label never
enters a prompt. If the agent cannot separate them, its rationales carry no
information -- reported as AUROC.

**Hallucination rate.** The fraction of citations stripped as unverifiable.

**A baseline it has to beat.** `--arm both` also runs `run_single_pass`: retrieve
once, assess once, no loop, no critique. The graph has to beat that, not a
strawman, and the comparison is reported with the retrieval-round count so the
extra cost is visible.

```
python scripts/05_evidence.py --smoke                    # check the APIs first
python scripts/05_evidence.py --hits results/hits.csv --arm both
```

If the loop does not beat the single pass, the README should say so. A clean
negative result about agent architectures, with a fair baseline, is worth more
than a positive one nobody can reproduce.

### What is deliberately *not* an LLM
The two filters that carry the most weight are arithmetic, not judgment:

- **Selectivity** (`scoring.selectivity`) — score each compound against a panel of
  other tumour signatures. Anything that reverses all of them is a generic
  cytotoxic. In an oncology indication this filter *is* the method: unfiltered,
  the top of the list is chemotherapy, HDAC inhibitors and proteasome inhibitors
  every time, all already known, none of them repurposing.
- **Dose feasibility** (`scoring.dose_is_feasible`) — a hit at 10 µM for a drug
  whose human Cmax is 50 nM is not a hit.

See `../plan/architecture-review.md` for why these were moved out of the agent
layer, and what baselines any agent component has to beat.

### Layout
```
cellgemma_screen/
  agent.py       LangGraph evidence agent + single-pass baseline
  chem.py        one canonicalisation path; InChIKey identity
  prompts.py     prompt construction + output parsing
  selection.py   the diversified candidate set -- NOT a top-N by hit score
  inference.py   batched generation, checkpointed per compound
  scoring.py     connectivity, selectivity, dose gate  (no GPU, no LLM)
  l1000.py       measured L1000 Level 5 access + the classical baseline's data
  compare.py     agreement, hit-overlap and coverage metrics
scripts/
  00_check_tahoe_lines.py   gate check: is a LUAD line in Tahoe?
  01_build_control_cells.py Source: + Mean Global prediction: blocks
  02a_fetch_approved.py     fetch the approved set, with fallback sources
  02_build_library.py       canonicalise, dedup, tier A/A*/B/C
  03_run_screen.py          GPU, shardable, resumable
  04_score.py               ranking + controls (CPU)
  05_evidence.py            literature agent + decoy eval (CPU, login node)
  06_build_signature.py     TCGA signatures, optionally by genotype (CPU)
  07_budget_sweep.py        measures the cost of truncation and fewer draws
  08_manifest.py            writes RESULTS.md from what has actually landed
  09_model_check.py         refusal check before the first evidence run
  make_concept_figures.py   regenerates the two explainer figures
  dump_prompt.py            print assembled prompt bytes, for diffing
  10_fetch_l1000.py         pull measured A549 signatures from CMap (no GPU)
  11_baseline_l1000.py      classical signature reversal over measured profiles
  12_compare_methods.py     the three CellGemma-vs-L1000 comparisons
  13_repurposing_hub_library.py  approved-drug library with curated mechanisms
  14_measurement_ceiling.py how well L1000 agrees with itself
  22_select_candidates.py   builds the shortlist the agent evaluates
  25_summarise.py           benchmark tables -> shell variables for freeze.sh
  freeze.sh                 regenerate every number and figure from the cache
  17_benchmark_figure.py    renders docs/benchmark_results.svg
  19_draw_sensitivity_figure.py  renders docs/draw_sensitivity.svg
  20_reproducibility_figure.py   renders docs/reproducibility.svg
  make_retrieval_figure.py  renders docs/retrieval_control.svg
  make_validation_figure.py renders docs/selectivity_validation.svg,
                            from tests/test_pipeline.py's own numbers
  23_genotype_figure.py     renders docs/genotype_control.svg
  make_comparison_figure.py regenerates docs/method_comparison.svg
tests/
  test_pipeline.py          synthetic scoring check, no GPU needed
  test_agent.py             agent graph check, no API key or network needed
  test_l1000.py             baseline + comparison metric checks, no network
  test_chem.py              compound identity across sources
  test_selection.py         the selector cannot degenerate to top-N
slurm/
  queue_arms.sh    submits the arms in priority order
  run_arm.sbatch   one parameterised arm
  stage_assets.sh  run on a LOGIN node
  calibrate.sbatch measure tok/s before sizing the array
  screen.sbatch    60-task array
```

Two result files sit at the root and they are **not** interchangeable:

- **`FINDINGS.md`** is hand-written. It is the running account of what has been
  measured, every number re-derived from the file named beside it, with the
  wrong earlier versions kept and marked rather than quietly fixed. Read it
  alongside this README.
- **`RESULTS.md`** is machine-generated by `scripts/08_manifest.py --write` from
  the cache, so that each commit states what was actually computed. Never
  hand-edit it, and never file hand-written notes under that name -- the next
  manifest run overwrites them without a word. That nearly happened once.

### Where each step runs
CoreHPC proxies all egress through an allowlist and `api.anthropic.com` fails at
CONNECT, so **nothing that calls Claude can run on the cluster**. The split:

| Step | Where | Why |
|---|---|---|
| `03_run_screen.py` | cluster compute node | needs the GPU |
| `01` / `02` / `06` | cluster login node | needs ordinary internet |
| `04_score.py`, `07`, `08` | anywhere | pure CPU, no network |
| `05_evidence.py`, `09_model_check.py` | **off-cluster** | need `api.anthropic.com` |

The agent runs against `results/hits.csv`, which is a small file, so the usual
flow is: screen on the cluster, rsync the hit table down, run the agent locally.
Nothing about the agent needs the cluster.

### Compute budget
Measured on an L40S: generation is **sequence-bound**, not compute-bound. Wall
time per batch is nearly flat from batch 4 to 16 (319 / 320 / 350 s), because
CellGemma ranks ~2,000 genes (~6,000 output tokens) every time. So throughput
scales almost linearly with batch size, and the QOS ceiling of 8 concurrent GPUs
is the hard limit.

The original plan -- 15,000 compounds x 10 cells x 3 samples -- is 450,000
generations, about **14 days**. The budget is ~48 hours. The cut is a smaller
*library*, not a shallower one: every compound in it is predicted at the same
depth the benchmark was validated at.

Throughput is measured from completing shards rather than extrapolated from a
sweep, and the cluster's cards are not uniform -- 14 at 48 GB and 20 at ~95 GB
-- so the screen picks its batch size from the card it lands on. The effective
rate is **~12.6 s per generation per GPU**, against 21.9 s from the original
single-card sweep.

| Arm | Generations | Wall-h on 8 GPUs |
|---|---:|---:|
| Discovery screen: 2,201 approved small molecules x 30 draws, A549 | 66,030 | 29.0 |
| Benchmark: 376 Tier A compounds x 30 draws (full length, never truncated) | 11,280 | 5.0 |
| Genotype control: 60 compounds x 2 lines x 30 draws | 3,600 | 1.6 |
| **Total** | **80,910** | **35.6** |

**The library is defined, not truncated.** "Approved small molecules" (3,311
after dropping biologics, salts and mixtures; 2,201 unique by InChIKey) is a
complete, nameable population and it is exactly what repurposing means. "The
first 3,300 of 15,000" is not.

**One depth everywhere, because it is cheap and simpler to explain.** Every
compound is predicted at 10 control cells x 3 samples, the same depth as the
benchmark arm, so the benchmark's error bars apply to the reported hits
directly and there is no argument to have about depth transfer. Note that this
is a *convenience*, not a necessity: the draw-sensitivity result below shows a
4-draw pass would recover 98% of the top 100 anyway. Matched depth costs 29
wall-hours, which fits, and it removes a paragraph of explanation from the
writeup. That is the whole justification, and it is weaker than the one this
README used to give.

**Replication comes from both axes.** Ten control cells at three samples each is
thirty draws carrying both the cell variance and the sampling variance.
Generation is stochastic at temperature 0.7, so a single draw is not a
prediction, and the hit criteria test a median and an IQR rather than a point
estimate.

**The draw count is measured, not assumed.** `scripts/07_budget_sweep.py`
re-scores cached full-length runs under every truncation and draw count and
reports Spearman correlation and top-K overlap against the full-precision
answer. Nothing now depends on it -- the screen runs at full depth -- but run it
on the finished benchmark anyway: how fast the ranking degrades with fewer draws
is a free robustness result, and it tells anyone reusing this pipeline on a
smaller allocation what it costs them.

```
python scripts/07_budget_sweep.py --run-dir runs/benchmark \
    --signature data/signatures/luad_all.csv
```

#### Run order: what the submission needs vs what keeps running

The writeup is built from whatever has finished by Wednesday morning, and the
screen keeps running afterwards so the repo grows into a complete project. So
arms are queued smallest-and-most-decisive first, and the big one last:

| Order | Arm | Wall-h | Safe to leave unfinished? |
|---|---|---:|---|
| 1 | benchmark | 5.0 | No -- it licenses every other claim |
| 2 | genotype control | 1.6 | No -- it is the specificity evidence |
| 3 | discovery screen | 29.0 | **Yes** |

Critical path to a writeable submission is about **7 wall-hours plus however
much of the discovery screen you let run**. The reordering does not change the
totals, only which results exist first.

**Partial results are valid results, and that took a deliberate shuffle.** The
library order is randomised with a recorded seed and shards are strided
(`items[shard::n]`), so any subset of completed shards is a uniform sample of
the library. Without the shuffle it would not have been: ChEMBL returns
compounds in roughly **drug registration order**, so a partial run would have
been a biased sample of *older* drugs -- which on a repurposing screen is
exactly the axis you would least want confounded with completeness.
A discovery screen that is 60% done is a 60% random sample of the approved
pharmacopoeia and can be reported as one. This matters more now that the
discovery arm is the long pole.

**Nothing waits on a run finishing.** Every compound is checkpointed as it
completes, and `04_score.py` scores whatever has landed. `08_manifest.py
--write` regenerates `RESULTS.md` from the cache, so each commit states exactly
which results it covers rather than what was planned.

#### The genotype control

Tahoe has **adagrasib** at all three doses (18 samples) and **trametinib**;
sotorasib is absent. A549 is KRAS **G12S**. The G12C line is **NCI-H2030**,
and which line that is was decided by counting cells rather than by reputation.

| Candidate | Vehicle control cells in 12M scanned | Verdict |
|---|---|---|
| NCI-H358, Calu-1 | **absent from Tahoe entirely** | the field-standard G12C lines are simply not in the atlas |
| NCI-H2122 | 12 | too shallow to build a control pool from |
| NCI-H1792, NCI-H2030, NCI-H23 | thousands each | usable |

Of the three usable lines, **NCI-H2030 is KRAS G12C homozygous**; H1792 and H23
retain a wild-type allele, which was expected to blunt the contrast. So H2030
it is. **The measured data does not bear out the zygosity part of that
reasoning**, and the choice is recorded with its own refutation below.

##### What the measured data already says, before any prediction

This is measured Tahoe data only -- no CellGemma involved -- and it is the bar
the prediction has to clear (`scripts/12c_allele_specificity.py`):

| line | KRAS | adagrasib genes moved | trametinib genes moved | ratio | adagrasib genes >2-fold |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 420 | 7,184 | 0.058 | 76 |
| NCI-H1792 | G12C het | 1,594 | 2,079 | 0.767 | 308 |
| NCI-H2030 | G12C hom | 1,178 | 9,273 | 0.127 | 285 |

**The allele effect is real**: both G12C lines beat the G12S line on both
statistics. But the *heterozygous* line shows the larger normalised response, so
**zygosity does not order the magnitude** -- the opposite of what the line
choice above assumed.

Which statistic to lead with matters, and the ratio is the wrong one. The
trametinib normalisation is only valid when the denominators are comparable and
they are not: trametinib moves 9,273 genes in H2030 against 2,079 in H1792, so
H2030's ratio inherits a 4.5x larger denominator and collapses. **The effect-size
count is not a ratio and does not inherit that variance**: adagrasib genes above
two-fold come to 4.1x and 3.8x A549 for the two G12C lines, which agree closely
with each other and separate cleanly from G12S. Lead with the count, carry the
ratio beside it with the caveat.

Cells with at least 1,000 detected genes, counted across 12M (vehicle /
adagrasib): NCI-H1792 4,949 / 2,311 - A549 4,871 / 2,500 - **NCI-H2030 4,497 /
1,924** - NCI-H23 4,403 / 1,893 - NCI-H2122 12 / 3. With 4,497 vehicle cells
available there is no scarcity to work around, so this arm runs at **10 cells x
3 samples, the same depth as everything else**, one Slurm task per line so a
failure cannot take out both halves of the contrast. An earlier version of this
design ran it at 4 cells x 6 samples on the assumption that control cells were
scarce; the count removed the need.
Adagrasib binds the G12C cysteine covalently and does nothing to G12S, so:

> Adagrasib should separate NCI-H2030 from A549. Trametinib, acting on MEK
> downstream of KRAS, should hit both.

##### What is measured and what is predicted

This arm has two halves and **they do not have the same evidential standing**.
Stated separately so the stronger half cannot borrow credibility from the
weaker, and so the arm degrades gracefully if the second half never arrives.

**Half one, A549: measured, confirmed.** In Tahoe's own pseudobulk contrasts for
A549, adagrasib moves **420 significant genes** and trametinib moves **7,184**.
The allele-specificity asymmetry is visible in the measurement before any
prediction is made -- the G12C-specific drug does little to a line with no G12C
protein, and the MEK inhibitor downstream of it does a great deal. So for A549
this is a prediction against an answer that is already known, and the test is
whether CellGemma reproduces that 17-fold asymmetry.

**Half two, NCI-H2030: the measured contrast was found, and the arm is
two-sided.** An earlier version of this section said no pseudobulk contrast for
NCI-H2030 could be located. That was wrong, and the reason is worth keeping:
cell lines sit in contiguous but **not lexicographic** blocks in the pseudobulk
table, so the binary search used to look for it was invalid. H2030 is there, in
files **984-1005**. The measured numbers are in the table above, and both G12C
lines separate from G12S on the effect-size count.

So, precisely:

| Claim | Standing |
|---|---|
| Adagrasib does little in a KRAS G12S line; trametinib does a lot | **measured** in Tahoe, independently of any prediction |
| CellGemma reproduces that asymmetry in A549 | **tested** against the measurement |
| The asymmetry is larger in a G12C line than in G12S | **measured** in Tahoe for both G12C lines (4.1x and 3.8x A549 on adagrasib genes above two-fold) |
| Zygosity orders the size of the effect | **refuted** -- the heterozygous line shows the larger normalised response |
| CellGemma reproduces the cross-line asymmetry | **tested, and it does** -- see below |

With the second measured contrast in hand the arm is **two-sided**: both halves
of the comparison have a measured answer for the prediction to be checked
against, instead of one measured half and one argued from covalent chemistry.

##### The genotype arms came back, and this is the project's clearest positive

![CellGemma reproduces the KRAS-allele interaction](docs/genotype_control.svg)

Genes moved in the **predicted** response to adagrasib, beside the measured
counts from the same three lines:

| Line | KRAS | Predicted genes moved | vs A549 | Measured | vs A549 |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 436 | 1.0x | 76 | 1.0x |
| NCI-H1792 | G12C het | 2,314 | **5.3x** | 308 | **4.1x** |
| NCI-H2030 | G12C hom | 2,612 | **6.0x** | 285 | **3.8x** |

Right direction, roughly the right magnitude. The absolute counts differ between
prediction and measurement -- they are different quantities, one a model's gene
list and one a DESeq2 contrast -- so the *ratios* are what is being compared, and
those line up.

**The control is what turns this from a correlation into a result.** Trametinib
acts on MEK, downstream of RAS, so it should not care which KRAS allele a line
carries. The predicted counts are **2,896 / 2,718 / 2,856** -- a **6% spread**
against adagrasib's six-fold. The model is therefore reproducing a
**drug-by-genotype interaction**, not "NCI-H2030 reacts more than A549 to
everything". Without the trametinib arm there would be no way to tell those
apart, which is why it was run.

**And it does not invent a response where there is none.** Per-gene direction
agreement for adagrasib is **0.509 in A549 -- chance** -- against **0.73 and
0.78** in the two G12C lines. In the line where the drug genuinely does almost
nothing, the model's prediction is accordingly uninformative rather than
confidently wrong, which is the more reassuring of the two failure modes.
Trametinib sits at **0.89 in all three lines**, as it should, since it works
everywhere.

Two caveats that travel with it. Both compounds and all three lines are **in
Tahoe**, so this is recall of fine-tuning data rather than generalisation -- the
same class A caveat as the main benchmark. And it is **one compound per arm
across three lines**, so the exact multiples are indicative; the pattern is what
carries, not 5.3 versus 4.1.

**And the raw cells are there as a fallback.** NCI-H2030 has **4,497 vehicle and
1,924 adagrasib cells** with at least 1,000 detected genes, counted when the line
was chosen. So even where a precomputed contrast is missing for some line, that
is not absence of ground truth; it is a contrast nobody has run.
`scripts/18_pseudobulk_contrast.py` computes one from the raw cells and emits
the same columns `16_benchmark_tahoe.py` consumes, so a found contrast and a
computed one are interchangeable downstream.

This recommendation changed twice, both times because a count contradicted the
prior. NCI-H2122 was picked first for genotype similarity, then NCI-H358 as the
field standard; neither survived being counted in the atlas. The check costs
minutes and the arm would have produced nothing without it.

Trametinib is not decoration -- it is the confounder control. **TP53 is
wild-type in A549 and mutated in every G12C lung line in the panel**, so TP53
status rides along with KRAS allele and *this design cannot separate them*. An
adagrasib-only difference is consistent with either. Trametinib narrows it: if
adagrasib separates the lines and trametinib does not, the separation tracks
something KRAS-allele-specific rather than a general difference between the
lines. It does not prove the allele. State that limitation in the writeup
rather than have it found in review -- there is no line in the atlas that would
let the project do better, so the honest move is to name the confound.

Dose: **0.5 µM** throughout. Tahoe profiled only 0.05, 0.5 and 5 µM, so any
other value is off-distribution and breaks the ground-truth comparison.

### Compound identity across sources
The benchmark library comes from Tahoe's own SMILES; the discovery library comes
from ChEMBL. Those are not guaranteed to be the same strings for the same drug,
and two failures follow if they diverge:

- a drug entering the screen twice under two structures **double-counts** in the
  ranking and can look like a reproducible hit;
- the **seen-vs-unseen split breaks**, and that split is the project's central
  claim.

So every SMILES goes through one RDKit path regardless of source -- largest
fragment (desalt), uncharge, normalise -- and compounds are keyed on the
**InChIKey of the parent**, never on name and never on a raw SMILES string.
Erlotinib hydrochloride from ChEMBL and erlotinib from Tahoe collapse to one
record.

**One rule that is easy to get backwards:** match on the canonical key, but
*prompt with the source's original SMILES* for the benchmark arm. The benchmark
compares predictions against Tahoe's measurements, so the prompt must carry the
exact string the model was trained on. Canonicalising the prompt would quietly
change the input being compared. `Compound` keeps both.

#### The discovery library

**Source: ChEMBL `max_phase=4`, `molecule_type == "Small molecule"`**, fetched
2026-12-15 via `scripts/02a_fetch_approved.py`. Proteins, oligonucleotides and
oligosaccharides are excluded -- CellGemma takes SMILES, and an antibody has no
structure to give it.

| Step | Compounds |
|---|---:|
| ChEMBL approved, with a name and SMILES | 3,417 |
| Small molecules only | 3,311 |
| Parsed by RDKit | 3,311 |
| **Unique after desalting + InChIKey dedup** | **2,201** |
| Duplicate records collapsed | 1,110 |
| ...of which the raw SMILES differed | 968 |
| Distinct skeletons | 2,118 |

**A third of the raw library was duplicates.** 1,110 records collapsed, 968 of
them written as different SMILES strings -- salt forms, stereo variants, the
same drug under two entries. Keyed on name or raw SMILES, those would have
entered the screen as separate compounds, inflated the library by 50%, and a
drug appearing three times could have looked like a reproducible hit.

The population is nameable, which is the property that makes it defensible: it
is not "the first 2,201 compounds", it is "approved small molecules in ChEMBL
as of 2026-12-15, deduplicated by parent InChIKey".

#### The real size of the discovery screen

Measured against the LINCS L1000 compound set (28,574 SMILES from the LINCS
2020 `compoundinfo` table, which supersedes the GSE92742/GSE70138 metadata):

| Class | Compounds | Share |
|---|---:|---:|
| `seen` -- exact InChIKey in LINCS | 1,171 | 53.2% |
| `near_seen` -- skeleton match only | 224 | 10.2% |
| **`unseen` -- the real discovery set** | **806** | **36.6%** |

**63% of the library would have been mislabelled as unseen chemistry.** Without
this check the generalisation claim -- the project's central result -- would
have been inflated nearly threefold, reported over 2,201 compounds when only
806 are genuinely novel to the model.

806 is still a real screen, and it is now an honest number.

Still outstanding: SciPlex 3 and EmeraldBay are also in CellGemma's fine-tuning
mix and are not yet subtracted, so 806 is an **upper bound** on the discovery
set. Both are small next to LINCS, but the README should say "unseen by LINCS
and Tahoe" until they are folded in.

#### Three match classes, not two

| Class | Tier | Meaning |
|---|---|---|
| `seen` | A | Full InChIKey is in a fine-tuning set |
| `near_seen` | A* | Skeleton matches, stereochemistry or protonation differs |
| `unseen` | B | Skeleton absent from every fine-tuning set |

`near_seen` exists because an enantiomer of a training compound is not honestly
"unseen chemistry". Counting it as unseen would overstate the generalisation
result. `02_build_library.py` reports the three counts and flags any drug name
that maps to more than one structure, which means a source has it wrong.

**The fine-tuning list comes from the weights, not the paper.** The downloaded
snapshot ships **one decoder per fine-tuning dataset**, and there are thirteen:
`dong`, `emeraldbay`, `hepg2`, `jurkat`, `k562`, `l1000`, `norman`, `parse`,
`rpe1`, `sciplex`, `tahoe`, `tisch`, `vcc`. That is the authoritative list, read
off the model rather than inferred from the technical report, and
`chem.decoder_sets()` reads it from the snapshot so it cannot drift from the
weights in hand.

It is also four more than the four this repo used to name, which matters:

| Dataset | Compound overlap checked? |
|---|---|
| `tahoe`, `l1000` | **yes** -- measured, numbers above |
| `sciplex`, `emeraldbay` | identities not yet fetched |
| the other nine | **not checked** |

So **class C is defined against all thirteen**, not against the checked subset,
and any compound that clears only the checked sets is reported as `C?` rather
than `C`. Several of the nine are genetic or cytokine perturbation sets and may
contain no small molecules at all -- but "probably no compounds" is a guess, and
it runs in the direction that inflates the headline claim, so it is declared as
unchecked rather than assumed empty.

One useful consequence: the SciPlex and EmeraldBay fetches are now needed only
for **compound identities**. That they were training sources is already settled
by the decoder being in the snapshot.

#### What each class can actually be used to claim

This is the part a reviewer attacks first, so it is stated first. **Neither
comparator is independent of the model.** Tahoe-100M and LINCS L1000 are both
in CellGemma's fine-tuning mix, so every measured accuracy number in this repo
is measured against data the model was trained on. Compounds are therefore
reported in three classes and never pooled into one headline figure.

| Class | Definition | Comparator | What a correlation there means |
|---|---|---|---|
| **A** | in Tahoe | Tahoe pseudobulk DESeq2, same line, same dose | **Recall of training data.** A floor, not a result: failing here sinks everything, passing proves only that the fine-tuning took |
| **B** | in LINCS L1000 but not Tahoe | measured L1000 A549 signatures | **Intended** as the nearest thing to measurable generalisation. In practice the comparator is unusable: Tahoe and L1000 agree with each other at chance on the same compound, so a score against L1000 cannot separate a good model from a bad one. Reported anyway, and the expectation was recorded in advance |
| **C** | in none of Tahoe, LINCS, SciPlex 3, EmeraldBay | **none exists** | nothing. No correlation can ever be reported for class C |

**How the library divides.** Measured over the 2,427 launched drugs of the
Broad Drug Repurposing Hub (the set the classical arm is scored on; the ChEMBL
discovery library is counted separately above):

| Class | Compounds | Share | Matched on |
|---|---:|---:|---|
| **A** -- in Tahoe | 227 | 9% | normalised name against Tahoe's 379-compound list |
| **B** -- seen elsewhere, not in Tahoe | 1,408 | 58% | exact SMILES or name (L1000), named TISCH2 cohorts |
| **C** -- in no fine-tuning source | **791** | **33%** | absence from all of them |
| **U** -- withheld | **1** | 0.04% | falls under a TISCH2 cohort named only as a drug class |

Class **U** is one compound, **nedaplatin**, and it exists because one cohort is
described as "neoadjuvant platinum/taxane chemo" with no agent named. It is held
out of every claim in both directions: it is not evidence of generalisation and
not evidence of memorisation, because this project cannot determine which. One
compound does not need a category, but inventing one is cheaper than quietly
choosing a side, and the category documents the reasoning for the next person.

Rank agreement is reported **stratified by class**, so the memorisation number
and the transfer number cannot be quoted as one figure -- which is the single
easiest way to accidentally overstate this project's result.

**The 33% is an upper bound, not a measurement**, because only 2 of the 13
decoders have been checked for compound overlap. The other 11 are now resolved
from the technical report rather than guessed at, and the result reorders which
ones matter:

| Dataset | What it is | Compounds |
|---|---|---|
| `tahoe`, `l1000` | small-molecule atlases | **checked** |
| `norman` | CRISPRa gene pairs | none |
| `k562`, `rpe1`, `jurkat`, `hepg2` | the four cell lines of the Nadig & Replogle CRISPRi screen | none |
| `vcc` | Virtual Cell Challenge, genetic | none |
| `dong` | PBMC cytokine treatments | none |
| `parse` | split-pool PBMC cytokine screen, ~20 cytokines | none |
| `tisch` | **class "Single-cell Clinical" -- the perturbations are real patient therapies** | **yes** |
| `sciplex`, `emeraldbay` | small-molecule screens | identities not yet fetched |

**`tisch` was nearly missed, and it was the dangerous one.** Its name reads like
an atlas, and this repo had it on the "unlikely to hold compounds" list. It is
20 patient cohorts, and report Table A.1 names the therapy for each. Sixteen are
antibodies, CAR T products or radiotherapy, which are out of scope because
CellGemma takes a SMILES. The rest are **bortezomib**, **ibrutinib** and
**temozolomide** (the last with radiotherapy rather than as a single agent), plus
two cohorts named only as classes: "neoadjuvant platinum/taxane chemo" and
"targeted anti-myeloma drug regimens".

Bortezomib is why this is a real problem rather than a technicality. It is the
top-ranked compound in the classical baseline's own positive control, and a
transcriptional reversal screen surfaces proteasome inhibitors readily. The
screen nominating bortezomib while the writeup called it unseen would have been
a wrong claim that anyone could check in one search.

`chem.tisch2_exposure()` handles it, and distinguishes the two cases. A compound
**named** in a cohort is simply seen, so bortezomib, ibrutinib and temozolomide
are class A -- they are in Tahoe as well. A compound covered only by a cohort
named as a drug *class* is withheld into class U: any platinum (detected from a
Pt atom in the structure, since a name list would never be complete), any
taxane, and the common anti-myeloma agents.

**Being careful here cost exactly one compound.** Everything else in those
classes was already in L1000, so it was in class B regardless. The exposure was
real and worth an hour of checking; it turned out to be almost nil. Both halves
of that are worth saying, because "we checked and it was fine" is a result and
not an admission.

**Remaining exposure: SciPlex 3 and EmeraldBay only.** Their realistic effect is
to move some compounds out of C and into B -- weakening the headline slightly
rather than invalidating anything -- so the bound on class C is narrow and
directional rather than open-ended. Sets confirmed to hold no compounds are
treated as a fact and not as a gap, so they no longer degrade every compound to
`C?`.

> **Caveat on all of this.** Mapping decoder *filenames* to datasets is a reading
> of the filenames. The report states only that a separate decoder is trained per
> dataset and per training partition; it does not publish the mapping. `hepg2` is
> the standing reminder -- it is not a dataset at all, but one cell line of a
> CRISPRi screen, and a naive reading would have made it one.

**Class C is the class this project most wants to make a claim about, and it is
the one with no measurement.** That is not an oversight in the experiment; it is
structural. A compound nobody has ever profiled has nothing to be compared
against, and running more GPU hours cannot change that. So the claim about class
C rests on three things that are not correlations, and it is worded that way:

1. the **genotype controls** -- adagrasib separating G12C from G12S, trametinib
   hitting both -- which test whether predictions track biology the model was
   not told about at prompt time;
2. **mechanism coherence** of the hit list, which is a consistency check, not
   an accuracy measurement;
3. **retrospective clinical validation** -- whether compounds already in lung
   cancer trials surface near the top without being filtered on that fact.

`cellgemma_screen/chem.py` computes the split (`evidence_class`,
`evidence_split`). It raises rather than guesses if a fine-tuning set is not
supplied, and returns `C?` rather than `C` when one was declared unavailable, so
an incomplete subtraction shows up in the output instead of inflating class C.
As of 15 Dec, SciPlex 3 and EmeraldBay are not yet subtracted, so the current
numbers are `C?`.

### Benchmark results, complete arm
![CellGemma against measured Tahoe responses in A549](docs/benchmark_results.svg)

The benchmark arm is **finished: 376 of 376 compounds run, 372 scored**. The
four dropped -- erdafitinib, pemigatinib, SBI-0640756 and encorafenib -- have no
usable ground truth, and they are named rather than counted out silently.

| Metric | Measured (n = 372) | At the half sample (n = 189) | Baseline |
|---|---:|---:|---|
| Direction agreement | **0.887** [0.726-0.960] | 0.890 | 0.517 a coin flip |
| AUROC, up vs down | **0.891** | 0.894 | 0.500 |
| Spearman, gene ranking | **0.533** | 0.533 | 0.000 |
| Top-100 gene agreement | **0.910** | 0.915 | - |
| Beat the shuffled baseline | **94%** | - | - |
| Beat always-guess-the-majority | **87%**, median margin **+0.251** | 88%, +0.246 | - |
| **Below** the majority baseline | **50 of 372 (13%)**, worst **-0.546** | 22 of 189 (12%) | - |

**The half-sample column is kept on purpose.** Nothing moved by more than
**0.011** between 189 compounds and 372, and that stability is itself the
evidence the result is not an artefact of which compounds happened to finish
first. It is cheap to show and it answers the obvious question before it is
asked.

**Quote the margin, not the headline.** 0.887 direction agreement is not a
meaningful number on its own, because a fold-change direction is not a coin
flip: in a cancer line under a drug, one direction dominates. The honest figure
is the **median margin of +0.251 over always guessing the dominant direction**,
which the model achieves on **87% of compounds individually** rather than only
in aggregate. The majority baseline is reported beside the headline everywhere
for that reason.

**And the tail travels with the median, every time.** The model is **below** the
majority baseline on **50 of 372 compounds (13%)**, worst case **-0.546**. One
compound in eight is at or under the baseline, so no median is an effect size on
its own, and the figure plots one dot per compound so a reader cannot skim past
it.

**And it is class A.** Every compound here is in Tahoe, which is in CellGemma's
fine-tuning mix, so this measures **recall of training data**. It is a floor --
failing it would have sunk the project -- and it is not evidence of
generalisation. The transfer question is class B and is a separate number.

#### Two confounds, checked

**Accuracy rises with how much the drug moved the transcriptome -- and that is
the right name for it.** The obvious objection is that a model only predicts
compounds that do something dramatic, which would be useless on a screening
library made mostly of quiet ones. Recomputed over all **189** compounds, by
quartile of genes actually moved, direction agreement runs **0.799, 0.891,
0.941, 0.922** from fewest moved to most.

This was called a *potency* confound until two independent partitions were
compared. One was built from genes moved and one from a potency annotation, and
they agree to three decimals -- 0.798 / 0.891 / 0.942 / 0.919 against 0.799 /
0.891 / 0.941 / 0.922. Agreement that close across a partition built from a
different variable means it is **the same partition under two names**, and
"response magnitude" is the one the data supports. "Accuracy rises with potency"
invites a pharmacology reading that was never measured; "accuracy rises with how
much the drug actually moved the transcriptome" is what was measured, and it is
the obvious thing to expect.

Two details that stop the panel being over-read:

- **The trend is not monotonic.** The third quartile (0.942) beats the
  most-moved quartile (0.919), so this is not a clean dose-response in
  magnitude.
- **The margins rise too**, from about **+0.21 to +0.33** over the
  majority-direction baseline, which rules out the easy explanation that the
  baseline is simply getting easier for lopsided responses. The baseline itself
  is flat across the quartiles (0.595 / 0.615 / 0.603 / 0.589).

At 189 the effect is clearer than on the first 96-compound slice, which gave
0.846 / 0.848 / 0.927 / 0.864 and no clean trend. The correlation between a
compound's score and how many genes it moved is **+0.228** (p = 1.6e-03) for
direction agreement and **+0.319** (p = 7.8e-06) for gene-level correlation,
against +0.16 and +0.29 on the 96-slice. Both figures were computed
independently in two threads from the same per-compound table and agree exactly.

The honest reading: the weakest quarter of the library -- compounds moving 108
to 843 genes -- is predicted materially worse than the rest. It does not
collapse there, and it still clears its own baseline on 38 of 47 compounds, but
a library made of quiet compounds would be scored at the 0.80 end of this range,
not the 0.94 end.

**The tail is longer than the median suggests, and the median is not the
result.** The model fails to beat the majority-direction baseline on **50 of 372
compounds (13%)**, worst case **-0.546** -- the same proportion as the 22 of 189
at the half sample and the 11 of 96 before that. That is more than one compound
in eight at or
below zero, and no median is an effect size under those conditions. The figure
shows one dot per compound for exactly this reason -- a summary statistic lets a
reader skim past a tail that a dot strip does not.

Both numbers are reported because both are the kind of thing that gets found in
review if it is not stated first.

#### How many draws a generative perturbation model actually needs

![Depth buys ranking stability, not accuracy](docs/draw_sensitivity.svg)

This is a result in its own right rather than a methods note, and it is the kind
of thing every user of a generative perturbation model needs and almost nobody
publishes. It also falls straight out of the benchmark design at **zero GPU
cost**: every benchmark compound already has 30 draws, so subsampling them
answers the question (`scripts/13_draw_sensitivity.py`, 20 resamples per point,
186 compounds).

On the **complete arm**, one draw and thirty draws give the same accuracy to
three decimals -- **0.815 and 0.815** -- while top-20 recall climbs from **0.85
to 1.00**. The curve measured mid-run, over 186 compounds, fills in between:

| Draws | Mean score | Spread | Bias vs 30 | Top-20 recall | Top-100 recall |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.815 | 0.045 | -0.010 | 0.80 | 0.97 |
| 2 | 0.817 | 0.032 | -0.008 | 0.85 | 0.96 |
| 4 | 0.822 | 0.023 | -0.003 | 0.90 | 0.98 |
| 8 | 0.823 | 0.014 | -0.002 | 0.90 | 0.99 |
| 15 | 0.825 | 0.009 | -0.000 | 0.95 | 0.99 |
| 30 | 0.825 | - | +0.000 | 1.00 | 1.00 |

**So depth buys ranking stability, not accuracy.** That is the one-line version,
and it is sharper on the complete arm than it was mid-run: the accuracy
difference between 1 draw and 30 has gone to zero at three decimals, while the
recall gap has not. Sampling reduces the spread as expected -- 0.045 down to
0.009 -- without moving the central estimate, because the draw-to-draw variance
is in *which genes get named*, not in whether the aggregate direction is right.

**On retrieval, more draws are fractionally worse**: -0.006 going from one draw
to thirty. That is within noise and is reported because it points the same way
as everything else here -- averaging draws sharpens *which* genes are named
without adding information about *which drug* produced them.

**This contradicts the premise of an argument made earlier in this project.**
The case for matched depth over a shallow-then-deep screen rested on a shallow
selection pass losing true hits. For accuracy that is now flatly false -- one
draw equals thirty to three decimals -- and for ranking it is only partly true:
a 4-draw pass recovers 98% of the top 100, though top-20 recall does keep
improving all the way to 30 draws. The run is deliberately **not** being
rebuilt -- 29 wall-hours fits the deadline -- but the justification in this
README has been corrected from *matched depth is necessary* to **matched depth
is cheap here and simpler to explain**, which is what it actually is.

> **Read the recall figures as coarse.** Top-20 recall over 186 compounds moves
> 5 percentage points per compound missed, so 0.80 and 0.90 are one or two
> compounds apart, not meaningfully different. A rerun at 376 is queued.

### The deepest result: the predictions are drug-agnostic
Nothing else in this project asked this question, and it explains the
chance-level ranking **without needing a signature, a threshold, or any scoring
choice at all**. That is why it goes first.

Every other metric here compares a prediction to the measurement *for the same
compound*. That cannot distinguish real drug-specific knowledge from a plausible
generic drug response. So: correlate each prediction against **every** measured
response and ask where its own lands. Over **371 compounds**:

| | |
|---|---:|
| Retrieval score (0.5 = nothing drug-specific) | **0.595** mean, 0.643 median |
| Own measurement ranked **first** | **3%** of compounds |
| Own measurement in the **top 10%** | **22%** of compounds |
| Correlation with its own compound's measurement | **+0.145** |
| Correlation with a *different* compound's measurement | **+0.125** |

**The gap is 0.02.** Statistically real at p = 0.0016, and practically almost
nothing on its own.

#### The ceiling, which has to be quoted beside it

Read alone, 0.595 looks like an indictment. It is not, and the controls that
show why were run afterwards -- two of them, by independent routes:

| retrieving its own Tahoe A549 measurement | mean | median |
|---|---:|---:|
| CellGemma prediction (n = 371) | 0.595 | 0.643 |
| **Tahoe technical replicate**, same drug on a second plate | **0.611** | **0.658** |
| real L1000 experiment, A549 (different platform) | 0.610 | 0.657 |
| real L1000 experiment, HT-29 | 0.540 | 0.529 |

CellGemma sits *inside the range set by actual experiments*, and the
within-platform replicate agrees with the cross-platform number to the third
digit. The model is below the replicate by 0.016 on the mean and 0.015 on the
median -- a gap that is statistically real (paired p = 4.3e-06) and, on a scale
whose floor is 0.5, about 15% of the distance a real experiment travels above
chance.

The replicate control matters more than the L1000 one, because it removes the
objection that L1000 was handicapped by being a foreign platform at a foreign
dose. This is Tahoe measuring the same drug twice, and it retrieves itself no
better than the model does.

And the same comparison run gene by gene rather than as a ranking is the
sharpest single number in the project: **two real replicates of the same
experiment correlate at a median of +0.032 across genes, while CellGemma's
predictions correlate with the measurement at +0.145.** The model matches the
measurement more closely than two repeats of the experiment match each other.

That changes the claim materially. An earlier version of this README said "the
information is in the data and the model does not have it". That overstated what
these measurements can show, and it is retracted. The sharper version:

> **Retrieving drug identity from a transcriptional response is near the limit
> of what the available measurements support at all, and the model sits at that
> limit.** Whether CellGemma is drug-specific is not answerable from this data,
> because the measurement-to-measurement ceiling is itself close to the floor.

Two things remain true and are not softened by the ceiling. **Two random drugs'
real responses correlate at only +0.066**, so drugs genuinely do differ -- the
difficulty is in recovering that difference across sources, not in its absence.
And the compounds the model *does* retrieve are panobinostat, belinostat,
digitoxin, harringtonine and clobetasol: HDAC inhibitors, a cardiac glycoside, a
protein synthesis inhibitor, a corticosteroid. That is the profile of a model
operating on **drug classes** more than on individual drugs, whatever the
ceiling.

This also lines up with the [measurement
ceiling](#the-measurement-ceiling-and-what-it-does-to-the-generalisation-claim)
result, and the two reinforce each other: Tahoe and L1000 agree about the same
compound at chance gene-by-gene, and they can barely retrieve each other's
identity either. The same limitation produces both.

#### What this does to the one result that was holding up

The scope table below used to call gene-level prediction "untouched and good".
That needs qualifying rather than defending: a model that predicted the average
drug response and ignored its input entirely would score much of that 0.89.
**Any claim built on the gene-level number has to say how much of it is
drug-specific** -- and the honest answer is that these measurements cannot
separate the two, because a real experiment scores the same way.

#### The rescue was tried and it failed

Rebuilding the disease signature from drug-responsive genes rather than
tumour-versus-normal extremes -- the fix the weighting diagnosis points to --
**made things worse**: tested on held-out compounds it went from **+0.19 to
-0.02**, below doing nothing at all. Reported here rather than dropped, because
a failed rescue that is not reported is how a method survives longer than it
should.

### The central negative result: the ranking step does not work
This is the most important finding in the project and it is a negative one, so
it goes above the results it qualifies rather than below them.

The benchmark arm runs on compounds whose real responses are measured, which
means **the ranking statistic can be computed twice** -- once from CellGemma's
output and once from the experimental data. They do not agree.

| | |
|---|---|
| Correlation between predicted and measured hit score | **+0.161** |
| Of the 20 compounds a perfect predictor would pick, the model's top 20 recovers | **2** |

Two of twenty is chance. **The hit score carries essentially no information
about which compounds actually reverse the signature.**

#### Scope: what this does and does not invalidate

This has to be stated carefully, because the two results sit next to each other
and are easy to conflate.

| Layer | Status |
|---|---|
| **Gene-level prediction** -- does the model get the direction of individual genes right? | **Real, but mostly not drug-specific.** 0.887 direction agreement over 372 compounds, beating two null baselines -- yet a prediction matches its own compound's measurement barely better than another compound's (+0.145 vs +0.125). See above |
| **The ranking step** -- converting gene-level predictions into a ranked candidate list | **No support.** r = +0.16, top-20 recall at chance |

The second is the step a repurposing screen rests on. The model works; the
*method built on top of it* does not, at least for this disease and this
signature. What follows from that is a change to how the shortlist is built, not
the end of the screen -- see [how candidates are picked
instead](#so-how-are-candidates-picked-instead).

#### Why: the statistic's weights land where the signature is uninformative

**The gene sets are not disjoint, and the signature is not the problem at the
set level.** The canonical counts, reconciled between two threads that measured
this independently:

| | |
|---|---:|
| Signature genes at k=150 | 300 |
| Present in Tahoe's A549 gene space | **279** (21 absent entirely) |
| Measured for any one compound | median **237**, range 207-258 |
| Significantly moved per compound | median **15** |
| Never moved by any of 375 compounds | **60** of the 279 present (81 of 300 counting the absent) |
| Signature genes moved, as a share of gene-compound pairs | **7.4%** vs **6.4%** for genes generally |

Signature genes are moved *slightly more often* than genes in general, so at the
set level nothing is wrong. An earlier version of this README said "about 3 of
300", which was a different quantity entirely; and the two threads briefly
disagreed on the denominator because a per-compound median (237) was quoted where
the gene-space count (279) belonged. Both are resolved above. The per-compound
count varies because the cell-count filter drops different genes for different
contrasts.

The real mechanism is narrower and worse. **The weighted-KS statistic leans
hardest on the signature's extremes**, and in a solid tumour the extremes are
tissue-identity genes:

| Signature gene | Significantly moved, of 375 compounds |
|---|---:|
| SFTPC -- the most tumour-depleted gene in LUAD | **0** |
| ITLN2 | 0 |
| FABP4 | 0 |
| MMP11 | 1 |
| CLDN18 | 3 |
| SLC6A4 | 3 |

What *does* move is generic proliferation: **TOP2A in 247-251 compounds**,
CYP24A1 in 212-226, then RRM2 and CENPF.

So the score rests on a handful of proliferation genes while **the genes that
define the disease contribute noise at the heaviest weights**. The weighting is
standard CMap practice and it is exactly wrong here, which is why no amount of
model quality fixes it.

#### It is the same failure in both arms

This unifies two results that looked separate, which is the strongest reason to
believe it:

- the classical L1000 baseline putting known LUAD drugs at the **38th
  percentile**, and
- CellGemma's predicted-versus-measured hit-score correlation of **+0.161**

are **the same failure**. It also predicts the thing signature reversal has
always done in oncology: cytotoxic-dominated hit lists, because proliferation
genes are the only part of the signature that anything moves.

> **Neither CellGemma nor L1000 is failing. Connectivity scoring of a bulk
> tumour signature against a cell-line response is failing.** That is the
> sentence to defend, and it is supported by both arms independently.

Measured by `scripts/18_signature_responsiveness.py`.

#### The wrong diagnosis, recorded because it was convincing

The first explanation looked clean and was wrong, which is worth keeping.

Direction accuracy on signature genes appeared clearly worse than elsewhere --
**0.61 against 0.70, and worse in 80% of compounds** -- which reads as a screen
that samples the model exactly where it is weakest. That is a tidy,
publishable-sounding story.

Restricted to genes the experiment actually moved, **the gap disappears**:
0.833 against 0.893, a per-compound difference of **+0.002**. The entire
apparent deficit came from scoring genes the drug never touched, where the
measured direction is arbitrary noise. The model was not weak on signature
genes; the comparison was scoring coin flips.

#### So how are candidates picked instead?

**The screen is not cancelled by this result; one selection rule is.** What was
measured to be at chance is specifically *sort the library by reversal score and
take the top N*. That rule is now kept in the repository as a reported baseline
and is not allowed to choose anything.

The shortlist the evidence agent evaluates is built as a **diversified candidate
set** instead (`cellgemma_screen/selection.py`,
`scripts/22_select_candidates.py`):

- **Round-robin across mechanism-of-action classes**, not top-N. Pass one takes
  the best candidate from every class, pass two the second-best, so a class
  cannot occupy the shortlist however strong its members look.
- **At most one compound per chemical scaffold** (InChIKey block 1), which is
  what stops four salts or four analogues of one drug filling the panel. The
  salt-pair control measured how tightly those cluster: 0.054 within a pair
  against 0.317 between random compounds.
- **The predicted response enters as one input among four**, weighted
  coherence 0.40, genotype consistency 0.25, stability 0.20, connectivity 0.15.
  The connectivity weight is capped at **0.25 in code**: passing a weighting
  that makes the reversal score the sort key raises an error that names this
  result. The cap is the finding expressed as a guard rather than as a comment,
  because the comment is what gets ignored.
- **Coherence** asks whether the predicted response looks like the compound's
  own curated target pathway rather than the generic stress programme. It is a
  weak proxy and is labelled as one -- a drug need not move its target's
  transcript -- so it is weighted, never used as a filter, and compounds with no
  annotation compete in an `unannotated` class instead of being dropped.
- **Compounds whose predicted response is mostly the generic programme are
  rejected with a reason**, not ranked low. TOP2A moves in 247-251 of 375
  compounds and CYP24A1 in 212-226; a panel built on those genes is the
  cytotoxic-dominated hit list oncology screens always produce.

Why a diverse panel is the right answer to an uninformative ranking rather than
a consolation prize: if the score cannot tell you which compound is best, the
rational move is to spend the slots on *different hypotheses* rather than on
twenty versions of whichever compound the statistic liked. A panel spread over
mechanisms also survives the ranking being wrong, which a top-N list does not.
It does mean testing a wider slice of the library, which costs nothing here --
every one of the 2,201 compounds is predicted anyway.

The script prints the top-N-by-reversal-score beside the selected set and
reports how many compounds they share, so a reader can see the two disagree.
That overlap is a reported number, not an input.

##### The candidate set is drawn from a partial screen, and says so

**Every number describing the screen's extent lives in generated files, not in
this prose.** `RESULTS.md` is rewritten from the cache on each freeze and states
what was actually computed; every row of `results/candidates.csv` carries
`n_screened`, `n_library`, `selectable_pool` and the funnel sentence. This
section describes a **snapshot**, and the same text stays correct when the
completed run is pushed -- only the generated files change.

At the submission snapshot the screen is a **prefix of the library in the low
hundreds of compounds**, of which about 40% are scorable, so the usable pool is
smaller again. The array stays live after the cutoff and completes all 2,201,
so a later push is a bigger snapshot described by the same sentences.

That prefix is **an unbiased random sample**, because the library order is
shuffled with a recorded seed and read in strides -- a point that is load-bearing
rather than decorative: ChEMBL returns compounds in roughly registration order,
so an unshuffled partial run would have been a biased sample of older drugs.

"An unbiased sample of a third of the library" and "the library" are still
different claims, and only the first is true of a partial run. So the fraction
is generated from one place, `selection.screened_note`, and written into **every
row of the candidate table**, into the console output and into the figure
caption, where it cannot be separated from the candidates it qualifies. The
table also carries `class_pool_size` per row, and the runner names any mechanism
class that had exactly one candidate -- on a partial library that pick was not
chosen over its peers, it had none, and it is the row most likely to change as
more compounds finish.

##### Most approved drugs cannot be ranked at all, and that is a finding

Measured on the **first 320 discovery compounds: 186 of them, 58%, move too few
signature genes to produce a score** and are flagged `scorable=False`. Only 134
can be ranked. That is far worse than the benchmark arm's 41%, and the reason is
the libraries differ -- the benchmark is Tahoe's compound set, while the
discovery library is mostly non-oncology drugs that barely touch these genes.

This is not a pipeline problem to be tidied away. **A majority of approved drugs
do not perturb a solid-tumour signature enough to be scored against it**, which
is a statement about how far signature reversal reaches across a real
repurposing library, and it sits beside the ranking result rather than under it.

Two consequences are handled in code rather than noted:

- **An unscorable compound is never a zero.** `connectivity()` returns `NaN`
  below `MIN_SIGNATURE_OVERLAP`, `aggregate()` marks the compound unscorable,
  `04_score.py` removes it from the ranking, and `select()` rejects it with a
  reason. Scoring it as 0.0 would park it mid-table looking like a measured
  neutral -- the exact bug found earlier in this project, when adagrasib and
  bortezomib both came back at `+0.000`.
- **The selectable pool is about 40% of what was screened, and the
  share-of-pool figure is computed against that.** At 320 screened, 24
  candidates is **18% of the 134 scorable**, not 7.5% of 320. The funnel is
  printed and written into the candidate table: *screened to scorable to
  not-generic to selected*, with the count rejected at each step. The caution
  threshold is therefore crossed much earlier than the screened count suggests,
  which is the correct behaviour and not a bug.

**Does the selector need a minimum n? No, and here is the check.** Simulated
over a library with the Repurposing Hub's actual long-tailed mechanism
distribution, the round-robin fills all 24 slots with **24 distinct mechanism
classes at every size from 120 compounds to 2,201**. Nothing about the
algorithm needs a floor.

What changes with n is not the spread but **what the shortlist means**, and
that is reported rather than left implicit:

Simulated over the Hub's mechanism distribution at the measured 42% scorable
rate, three seeds per row, to show how the reported figures move with the
snapshot size. **These are projections for orientation; the real values come
from the candidate table.**

| Compounds screened | Selectable pool | Share | Picks the scoring chose |
|---:|---:|---:|---:|
| 360 | 92-104 | **23-26%** | **11-16 of 24** |
| 500 | 130-143 | 17-18% | 12-15 of 24 |
| 700 | 185-194 | 12-13% | 12-15 of 24 |
| 2,201 | ~600 | 4% | 17 of 24 |

Pool is the scorable count after the generic-response filter; the last column is
explained below. Note the spread *within* a row: which compounds finish first
moves "picks the scoring chose" by five, which is why it is read off the run and
not off this table.

##### What stops being meaningful at this scale -- say it before you are asked

Two statistics degrade at a few hundred compounds, and one of them was
misleading at *every* size:

- **Mechanism entropy is degenerate and is no longer printed.** It is 1.00
  whenever every pick is a distinct mechanism class, which is almost always,
  because the library has hundreds of classes and the per-mechanism cap never
  binds. It was 1.00 at every screen size from 350 to 2,201 in simulation, and
  it is 1.00 both when every class has one candidate and when every class has
  three. Quoting it as evidence of diversity would be quoting a constant.
- **About half the shortlist is not chosen by the scoring at all.** The
  statistic that does move is how many picks came from a class with more than
  one candidate, where the coherence, genotype and stability weighting actually
  decided something. At a snapshot of a few hundred compounds that is **11 to 16
  of 24** depending on which compounds finished; at the full library **17 of
  24**. The other picks were the only candidate in their class,
  so the diversity constraint placed them and the scoring had no say. This is
  now printed beside the funnel and written into the candidate table as
  `picks_chosen_within_class`.

So the sentence to lead with, rather than wait to be asked: **the panel's
breadth is real, and at this snapshot size roughly half of its composition is
the diversity constraint rather than the model's scoring.** The exact count is
`picks_chosen_within_class` in the candidate table, so it is never a guess. The thin-class list names which rows those are. That is not
a failure of the selector -- it is what selecting 24 compounds from a pool of
ninety looks like, and it stops being true as the screen fills in.

At the full library a 24-compound shortlist is a genuine selection from what
was available. At a hundred-odd compounds it is a third of everything
selectable, which is barely a selection at all -- so `selectivity_note` prints
the share and, above 20%, says in the output that the set should be read as a
*sample of the selectable pool* rather than a *selection from* it. The share is
written into the table as well, beside the screened fraction.

This is also why the "absent from the sample, not from the library" sentence
matters far more at 350 screened than at 1,400: with a pool near ninety
compounds, the great majority of the library's mechanism classes are not
represented at all, and a reader who skips that line will read a thin panel as
a statement about the drug universe. At this scale that sentence is doing more
work than any number in the table.

#### What is being tried on the signature itself

Building the disease signature from **genes that drugs actually move in the cell
line**, rather than from tumour-versus-normal extremes. That targets the
diagnosed cause directly. A number on whether it helps is expected shortly, and
nothing about it changes the queued runs -- the predictions are cached and
rescoring is CPU-only.

If it does not help, the honest conclusion is that **signature reversal against
a bulk tumour signature does not work in a cell line for this disease, and the
reason is a near-disjoint gene-set problem that no amount of model quality
fixes**. That is a real finding, measured rather than asserted, with a diagnosed
mechanism rather than a shrug -- and it is more useful to the next person than a
hit list would have been.

#### A bug that put unmeasured compounds in ranked positions

Found by running the hit scorer early against benchmark compounds, which is the
argument for running it early.

The disease signature is 300 genes and CellGemma names a few hundred to a few
thousand of about 17,800, so **expected overlap is roughly six genes**. The
statistic returned `0.0` on zero overlap, and 0.0 ranks -- so a compound nobody
measured sat mid-table looking like a measured neutral. Adagrasib and bortezomib
both came back at exactly `+0.000`, which is what exposed it.

**The opposite direction is the dangerous one.** A tiny overlap produces a real
number off almost nothing: **vilanterol scored +1.618, the strongest signal in
the entire set, off a median of three overlapping genes.** A screen that
reported that as its top hit would have been reporting an artefact of output
length.

Output length varies roughly tenfold between compounds, so this is a property of
the **compound**, not of the signature: **83 of 206 compounds (40%) name fewer
than five signature genes per draw**. `connectivity()` now returns NaN below
that threshold, `aggregate()` refuses to summarise mostly-unscorable draws, and
`04_score.py` removes those compounds from the ranking and prints how many it
dropped. A compound the model said too little about is **not scored weakly, it
is not scored**.

> **The obvious alternative fix is wrong, and it is worth knowing why before
> anyone reaches for it.** The signature's strongest genes are lung-identity
> genes, and only **8 of the top 150** are expressed in A549 at all, so
> restricting the signature to genes the cell expresses looks clearly correct.
> It is not: **86% of a typical output's genes are not in that output's own
> prompt**, so the model does not stay inside the cell it is shown, and the
> restriction would discard most of what it can reach.

#### The pipeline reproduces, and the control was free

![The same molecule, scored twice, independently](docs/reproducibility.svg)

Tahoe lists several drugs in two salt forms. The salts differ in SMILES, so they
ran as **separate compounds, on separate shards, with separately drawn control
cells** -- while being the same molecule in solution. Six such pairs were already
sitting in the compound list.

| Pair | Gap between the two runs |
|---|---:|
| larotrectinib | 0.018 |
| neratinib | 0.033 |
| belumosudil | 0.050 |
| irinotecan | 0.058 |
| fluvoxamine | 0.081 |
| crizotinib | 0.107 |

**Median within-pair gap 0.054, against 0.317 between random compounds, on a
scale spanning 1.45.** Six-fold tighter, which says control-cell sampling, prompt
construction and scoring all reproduce across runs that shared nothing.

It does not test whether the predictions are *right* -- only that the pipeline
returns the same answer when asked the same question. That is worth separating,
and the figure says so.

#### Why mid-pack positive controls are the correct result

The scorer used to print "if these are not near the top, stop and fix the
pipeline". **That instruction was wrong**, and it has been replaced.

A549 is **EGFR wild-type and KRAS G12S**. Erlotinib and adagrasib have no target
in it, and bortezomib is pan-cytotoxic -- the selectivity panel exists
specifically to push compounds like those down. **Mid-pack is the correct
outcome for this cell line**, and a pipeline that put them at the top would be
showing that the selectivity filter was not working.

What would actually indicate a fault is different and more specific: a
genotype-*matched* control scoring near zero, or a control that cannot be scored
at all. The scorer now says that instead.

#### The measurement ceiling, and what it does to the generalisation claim

The ceiling came back and it is not what was expected, so the sentence reserved
for it has been replaced rather than filled in.

**Tahoe and L1000 do not agree with each other about the same compound in
A549.** Over 158 compounds measured on both platforms, landmark genes only:
median Spearman **+0.010**, direction agreement **0.503**. A coin flip.

The pipeline producing that number is demonstrably sound, which is why the
result has to be taken seriously rather than debugged away:

- Restricting to compounds active on both platforms moves it to +0.024, and that
  same conditioning lifted the *within*-L1000 reproducibility ceiling from 0.09
  to 0.70. The lever works where signal exists.
- The all-gene version is +0.006, so L1000's imputed genes are not the cause.
- The compounds that do agree are the overwhelming cytotoxics -- panobinostat
  0.36, idarubicin 0.28, amsacrine 0.20, mitoxantrone 0.19 -- which is a sensible
  ordering on a tiny signal rather than noise.

It is confounded, and is written up that way: Tahoe is 0.5 µM, A549 L1000 is
4-10 µM at 24 h, and the assay and the analysis differ as well. This measures
**platform plus protocol together**, and these two datasets cannot separate
them.

Three consequences, and the first two are unwelcome.

**1. CellGemma's 0.51 against Tahoe is far above cross-platform agreement, not
near it.** The hoped-for reading -- "the benchmark has hit the resolution of the
assays" -- is simply wrong. The model reproduces Tahoe *much better than another
real experiment does*. On its own fine-tuning data, that reads as recall, and
the writeup does not soften it.

**2. The class B comparison will land near zero, and that null will say almost
nothing about the model.** If two real measurements of the same compound in the
same cell line agree at 0.01, then scoring a prediction learned from one
platform against the other cannot distinguish a good model from a bad one. **This
expectation is recorded here before the run, so that it cannot look like an
excuse invented afterwards**, and the comparison will still be reported rather
than quietly dropped.

That has a cost worth stating plainly, because it is the honest headline:

> **This project has no measurement of generalisation, and cannot obtain one
> from the available data.** Class A measures recall of fine-tuning data. Class
> B's comparator disagrees with class A's comparator at chance, so it cannot
> measure anything. Class C has no ground truth by construction. That is a
> property of what has been measured in the world, not a gap in the experimental
> design, and no amount of GPU time changes it.

What the project does have is three things that are real: a recall benchmark
that the model passes convincingly and that would have sunk it had it failed; an
allele-specificity control with one measured side; and a demonstration that the
classical alternative is weak. Those are worth more stated accurately than a
generalisation number would be stated loosely.

**3. The coverage argument gets stronger, not weaker.** A catalogue that
disagrees with another catalogue this badly is a weak alternative to prediction
*regardless of how much of the library it covers*. The original argument for
predicting was that half the pharmacopoeia has never been profiled in a lung
line. The stronger argument is that even where it has been profiled, the profile
does not replicate across platforms.

### What the stability finding changes in this arm
The baseline sweep established two things about the scoring that apply to the
CellGemma arm identically, because both arms score the same way against the same
signatures. The measurements and the reasoning are in [Choosing the baseline's
configuration without cheating](#choosing-the-baselines-configuration-without-cheating);
what follows is what this arm does about them.

**Signatures are 500 genes per direction, not 150.** `Signature.from_lfc`
defaults to `k=500`. The conventional 150 comes from L1000's 978 landmark genes,
which is not the space either arm works in, and short signatures measured
unstable under cohort resampling.

**Selectivity is reported as a distribution, not a number.** The filter is the
core of the method and it is also the least stable thing in it, because it is a
difference of two noisy connectivity scores and so inherits the patient-sampling
noise of both. `scoring.stable_selectivity` takes one score dict per resampled
signature and returns a median, an IQR and a **sign consistency** -- the
fraction of resamples in which the compound is selective at all. Sign
consistency is what decides a hit. A compound whose selectivity flips sign
depending on which patients were drawn is not selective for this disease however
good its median, and the value is reported beside the compound rather than used
as an internal threshold.

**The filter will make the hit list look mechanistically worse, and that is
correct.** Selectivity demotes HDAC and proteasome inhibitors, which are the
most mechanistically coherent compounds in the catalogue precisely because they
perturb everything. Any criterion that rewards coherence therefore punishes the
filter, so a pipeline tuned to look tidy has quietly turned the filter off.
Configuration is chosen on stability alone for this reason.

### Hazards
Four ways this work fails silently. The first is an analysis trap; the other
three are pipeline bugs, now blocked in code. All are recorded because the next
person to touch this will not know.

**Tahoe pools cell lines into shared wells, so two of its cell lines are not two
experiments.** The first attempt at a replicate ceiling compared each drug's
A549 response with its own HT-29 response and got **0.992–0.996** — which would
have put the model 0.41 below a near-perfect bar and inverted the conclusion of
this README. It is inflated because a drug's A549 and HT-29 measurements can
come from the *same well*, sharing dose, batch and handling. They are technical
siblings, not independent experiments. The honest comparison is the same cell
line on **different plates**, which is what `0.611` above comes from. The
original script, `scripts/21_retrieval_ceiling.py`, is left in the tree with a
header saying it computes the wrong thing rather than deleted, so that anyone
who later wonders whether the cross-cell-line ceiling was checked finds it
answered instead of absent.

**Resubmitting a repair array with a different size repartitions everything.**
A shard's compounds are `items[task_id::n_shards]`, and `n_shards` comes from
`SLURM_ARRAY_TASK_COUNT`. Resubmit only the failed tasks of a 32-task array as
a 4-task array and every compound is reassigned against a new stride: some
redone, most never run, **no error**, and a final count that simply never
reaches the expected total. `03_run_screen.py` now stamps the shard count in
the output directory and refuses a mismatch. To rerun failures, resubmit the
**same** array size and let per-compound checkpointing skip finished work.

**Reasoning models return a thinking block first.** `response.content[0].text`
raises `AttributeError` on Opus 5.5. This cost a run: the screen completed,
reached the evidence step, and died on its first model call. Use
`evidence.first_text()`, which selects the first text-type block and names the
`stop_reason` if there is none.

**Batch 32 OOMs on a 44 GB card.** Peak memory is set by the *longest* sequence
in a batch, and output length varies enormously: median 1,196 genes, mean 1,756,
p95 3,682, max 3,972, with **49% of generations over 2,000**. A batch that draws
several long ones blows the margin. Batch 16 leaves ~17 GB spare and is the
default. (An earlier median of 266 came from an unrepresentative file; the
figures above are over 1,050 records, with zero duplicate genes at any length.)

### Limitations, stated up front
Things a reviewer would find; better to have named them first.

**The control cells are the deepest-sequenced fraction of the pool.** The prompt
requires exactly 1,000 non-zero genes, and `top_genes` keeps only genes with
expression strictly above zero. Of the A549 vehicle cells scanned, 66 were
rejected as too sparse and 20 kept -- so baseline states are biased toward
high-depth cells rather than being a random sample. This is forced by the prompt
format, not a choice, but it means the "control state" the model is shown is not
the average control state.

**TP53 confounds the genotype contrast.** TP53 is wild-type in A549 and mutated
in every G12C lung line in Tahoe's panel, so an adagrasib-only difference between
the lines could be a TP53 effect rather than a KRAS-allele effect. Trametinib is
the control that distinguishes them: acting at MEK, downstream of KRAS, it should
affect both lines regardless of allele.

**The screen is KRAS-driven LUAD, not LUAD.** Tahoe contains no EGFR-mutant lung
adenocarcinoma line, so the osimertinib-style contrast is unavailable and the
hits are specific to a KRAS-driven context.

**Signature reversal generates hypotheses, not drugs.** A transcriptional readout
says nothing about PK, toxicity, tissue distribution or achievable dose -- which
is why the Cmax gate exists, and it only rules candidates out.

**Retrospective validation is biased toward well-studied drugs**, which are also
the ones most likely to appear in the training corpora.

**Cell lines in a dish are not tumours.** Everything CellGemma learned about
small molecules came from cancer lines; applying it to a TCGA tumour signature is
extrapolation however it is dressed up.

### Pipeline validation
![Selectivity separates a real hit from a cell-killer](docs/selectivity_validation.svg)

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
and in a real oncology screen compounds like it dominate the top of the list --
chemotherapy, HDAC inhibitors, proteasome inhibitors, all already known and none
of them repurposing. Selectivity sends it negative while the true reverser stays
positive. The noise compound also shows the widest spread across draws, which is
the reproducibility check doing its job.

**What this does and does not show.** It demonstrates that the scoring and
selectivity pipeline behaves correctly on data whose right answer is known by
construction. It is **not** evidence about CellGemma's predictions, and it is not
a biological result. The model's accuracy is a separate question, measured in
Part 1 against Tahoe ground truth. The value of this check is that it runs
anywhere, in seconds, with no GPU and no data, so a failure in the scoring layer
can never be mistaken for a finding about the model.

### Part 3 — does predicting a response beat looking it up?
![What the measured catalogue can and cannot answer](docs/method_comparison.svg)

Signature reversal against measured profiles is twenty years old. If CellGemma's
rankings merely reproduce it where both exist, and are unverifiable where they
do not, this repo is a reimplementation with extra steps. So the classical
method is implemented here as a first-class arm, not described as a strawman,
and the two are compared on three questions.

The baseline uses **CMap / LINCS 2020 Level 5** profiles — 9,294 measured A549
compound signatures, pulled straight from the published GCTX — scored with the
**same** disease signature, the **same** weighted-KS connectivity statistic and
the **same** cell line as the CellGemma arm. The only thing that differs between
the arms is where the expression estimate comes from.

```
python scripts/10_fetch_l1000.py --cell A549          # ~30 s, no GPU
python scripts/13_repurposing_hub_library.py          # approved-drug library
python scripts/11_baseline_l1000.py --self-test vorinostat --library data/library_hub_all.parquet
python scripts/14_measurement_ceiling.py --library data/library_hub.parquet
python scripts/12_compare_methods.py --library data/library_hub.parquet \
    --siginfo data/lincs/siginfo_beta.txt
```

`10_fetch_l1000.py` does not download the 35.5 GB Level 5 matrix. It reads the
GCTX's byte offset, works out where each wanted signature lives, and pulls those
rows with HTTP range requests — 9,294 signatures in about twelve seconds.

#### The baseline works, and that is checked on real data

A synthetic test proves arithmetic; it cannot prove the pulled matrix is
oriented correctly or that the gene symbols line up. So the baseline's positive
control inverts one compound's **real measured profile** and asks which compound
best reverses it. The answer must be that compound.

| Seed | Its own rank | Of the next 20 hits | Library base rate |
|---|---|---|---|
| vorinostat (HDAC inhibitor) | **1 / 3,078** | 5 of 6 annotated are HDAC inhibitors | 0.7% |
| bortezomib (proteasome inhibitor) | **1 / 3,078** | — | 0.6% |

Recovering the seed itself shows the cache is wired up. Recovering its
*mechanism class* from independent molecules — ricolinostat, resminostat,
abexinostat, droxinostat — shows the measured profiles carry real pharmacology.

#### Choosing the baseline's configuration without cheating

The classical arm has knobs — how many genes make the signature, which quality
gates a measured profile must pass, how a compound's several profiles are
consolidated. Setting them by watching where the known lung-cancer drugs land
would be fitting to the comparison's own outcome measure, by a slower route.

So `scripts/15_baseline_sweep.py` sweeps 40 configurations and selects on two
criteria fixed in advance, **neither of which can be gamed by the known drugs
climbing**: agreement between the hit lists built from the paired and the
unpaired TCGA signature, and whether the top 100 shares curated mechanisms more
often than a random draw of the same size. The known-drug list lives in the
same file but is never read during selection.

**One of the two criteria misbehaved, and that is reported rather than
quietly dropped.** With the selectivity panel switched on, mechanism coherence
goes sharply *negative* — around z = −5. That is not a bug, it is the filter
working: selectivity exists to demote the compound classes that dominate an
oncology screen, and those classes — HDAC inhibitors, proteasome inhibitors,
topoisomerase poisons — are exactly the mechanistically coherent ones. A
criterion that rewards coherence therefore punishes the filter. The
configuration was chosen on stability alone, and that decision was made from
this mechanism, not from where any drug ranked.

What actually moved the ranking:

| Knob | Effect on hit-list stability |
|---|---|
| signature gene count | **large** — mean Jaccard 0.53 at k=50 vs 0.75 at k=500 (no panel) |
| the selectivity panel | **large** — stability falls from 0.49–0.80 to 0.44–0.63 |
| `qc_pass` filter | small (0.66 vs 0.68) |
| minimum TAS | small (0.65 vs 0.68) |
| median vs consensus consolidation | negligible (0.668 vs 0.666) |

Two of these are worth carrying into the writeup. A short signature is unstable,
so k=500 rather than the conventional 150. And **selectivity costs stability**:
the filter the repo argues is the method also makes the hit list more sensitive
to which patients built the signature, because it is a difference of two noisy
scores rather than one.

Chosen configuration: **k = 500, no `qc_pass` requirement, minimum TAS 0.2,
consensus consolidation**, five-cohort selectivity panel (BRCA, KIRC, LIHC,
PRAD, THCA, each paired primary-only from the same Xena source as the LUAD
signature). The CellGemma arm inherits every one of these identically. The one
choice that cannot be shared is dose, and it is stated wherever results appear.

#### The baseline's own hit list, and an honest negative

Scored against the paired TCGA-LUAD signature (58 patients, each contributing
their own adjacent normal), over the 3,078 compounds with a QC-passing A549
profile, **classical reversal does not recover the drugs that treat this
disease**:

At the configuration above — selectivity filter on, panel of five, every knob
chosen by the criteria rather than by outcome — the known drugs sit at a
**median 38th percentile of 2,564 compounds**. Chance is the 50th. Vinorelbine
at 66 is the one real hit; afatinib is at 1,702, gemcitabine 1,268, pemetrexed
963, etoposide 970, docetaxel 424. Erlotinib, gefitinib, osimertinib,
crizotinib, carboplatin and cisplatin drop out entirely at this TAS threshold.

So the fair, filtered, best-configured classical baseline is **very slightly
better than random at finding the drugs that treat this disease**. That is the
bar, and it was not lowered to make a point: the unfiltered run below, scored
before the panel existed, is reported too so the two can be compared.

Unfiltered, against the paired signature, over 3,078 QC-passing compounds:

| Compound | Rank of 3,078 |
|---|---:|
| bortezomib | 237 |
| docetaxel | 511 |
| paclitaxel | 732 |
| pemetrexed | 828 |
| vorinostat | 1,488 |
| afatinib | 1,635 |
| methotrexate | 1,695 |
| erlotinib, gefitinib, sirolimus | profiled, but fail CMap's QC |

The top of the list is instead uncharacterised BRD screening compounds, a
glucagon receptor antagonist, a serotonin partial agonist and two
corticosteroids. Two entries are mechanistically coherent — idasanutlin
(RG-7388, MDM2 inhibitor; A549 is TP53 wild-type) and NCH-51 (HDAC inhibitor) —
but they sit among noise.

Part of this is correct behaviour, not failure: afatinib ranking low in A549 is
*right*, because A549 is KRAS G12S and EGFR-wild-type, so an EGFR inhibitor
should do little. The chemotherapies landing mid-pack is the harder result.
This is also run without a selectivity panel, which the repo argues elsewhere is
the method rather than a refinement, so it is the unfiltered baseline.

**This is the number CellGemma has to beat, and it is a low bar.** Saying so
plainly is more useful than tuning the baseline until it looks respectable: the
comparison is only meaningful if the classical arm is run the way the field
actually runs it, and then reported as it came out.

#### How much does the signature choice matter?

The paired and unpaired signatures correlate at Spearman 0.967 over all 20,530
genes — but their top-20 hit lists share only 16 compounds, and their top-100
only 85.

That gap is worth internalising. A signature can look robust by every global
statistic and still move a quarter of the hits at the top of the list, which is
the only part anybody reads. Both signatures are kept and both arms are scored
against each, so the writeup can state hit stability rather than assume it.

#### 0. What has the model already seen?

Both datasets available as ground truth are datasets CellGemma was fine-tuned
on. That is not a detail to put in limitations; it decides what any accuracy
number can mean, so the comparison reports it first. Of 2,427 launched drugs:

| Category | Compounds | What a comparison there measures |
|---|---:|---|
| A — in Tahoe or TISCH2 | 227 (9%) | recall of training data: a floor, not an accuracy |
| B — in L1000, not Tahoe | 1,408 (58%) | seen on another platform, under other conditions: the nearest measurable thing to generalisation |
| C — in neither | 791 (33%) | nothing — no ground truth exists for these by construction |
| U — unresolved | 1 (<1%) | could sit inside TISCH2's two unnamed regimens; held out of every claim |

Category B is where the interesting number lives. It asks whether the model
learned transferable biology or per-dataset artefacts, which is as close to
generalisation as anything here can get. Category C is the part the screen is
actually *for*, and it is precisely the part that cannot be validated against a
measurement — only against the genotype controls, mechanism coherence and
retrospective clinical history.

**What was checked, and what was not.** CellGemma ships thirteen decoders, one
per fine-tuning dataset: `dong`, `emeraldbay`, `hepg2`, `jurkat`, `k562`,
`l1000`, `norman`, `parse`, `rpe1`, `sciplex`, `tahoe`, `tisch`, `vcc`. Taken
from the weights, not the paper — and the mapping from those filenames to
datasets is a reading of the names, since the report says only that a decoder is
trained per dataset and per training partition.

Compound lists were obtained and checked for `tahoe` and `l1000`. Eight of the
remainder contain no compounds at all: `norman` is CRISPRa in K562, `k562`,
`rpe1`, `jurkat` and `hepg2` are CRISPRi, `vcc` is single-gene knockdown, and
`dong` and `parse` are PBMC cytokine screens. Three gaps remain, and one of them
matters:

- `sciplex` and `emeraldbay` — compound datasets, not reachable from here.
- `tisch` — **single-cell clinical data whose perturbations are real
  therapies**, including bortezomib and ibrutinib as single agents, plus
  platinum and taxane chemotherapy. Those are small molecules with structures.

That last one looked like a live risk — bortezomib is used as a positive control
elsewhere in this repo, and a screen nominating it while the writeup called it
unseen would be a wrong claim a reviewer could catch in one search. Resolved by
transcribing Table A.1: of TISCH2's 20 cohorts, 16 are antibodies, CAR T
products or radiotherapy and are out of scope because CellGemma takes SMILES.
Three name a small molecule — bortezomib, ibrutinib, temozolomide — and those
are now category A. Two are small-molecule regimens the paper does not name,
"neoadjuvant platinum/taxane chemo" and "targeted anti-myeloma drug regimens".

Every drug those two could plausibly contain is held in category U rather than
guessed in either direction. **It costs exactly one compound** — nedaplatin —
because the platinums, taxanes and anti-myeloma agents were all already in
L1000, so they were never counted as unseen to begin with. The TISCH2 exposure
was real and worth checking, and it turned out to be almost nil.

So **category C means "not found in the two sources that could be checked"** and
is an upper bound on what is genuinely unseen. Saying 33% unseen without that
sentence would be overclaiming.

#### The retrieval control: a real experiment does no better

![A real experiment does no better than the model](docs/retrieval_control.svg)

The sharpest test of whether a model knows anything drug-*specific* needs no
signature and no scoring choice at all. Correlate one predicted response against
every measured response, and ask where the matching compound's own measurement
ranks. 0.5 means no drug-specific information; 1.0 is perfect retrieval.
CellGemma scores a mean of 0.595 over 371 compounds and ranks the correct
compound first 3.0% of the time.

That looks damning until the same test is run with a **real experiment** in
place of the prediction — an L1000 measurement of the same compound in the same
cell line, which has every piece of drug-specific information a measurement can
have (`scripts/19_retrieval_control.py`):

| retrieving its own Tahoe measurement | mean | median | ranked 1st | top 10% |
|---|---:|---:|---:|---:|
| CellGemma prediction, A549 (n=371) | 0.595 | 0.643 | 3.0% | 21.6% |
| **real L1000 experiment, A549** (n=157) | **0.610** | **0.657** | **3.2%** | 12.7% |
| **real L1000 experiment, HT-29** (n=188) | **0.540** | **0.529** | **1.6%** | 11.2% |
| **Tahoe technical replicate, A549** | **0.611** | **0.658** | | |

A real experiment scores 0.611. The model scores 0.595. **There is almost
nothing between them** -- 0.016 on a scale whose floor is 0.5, significant when
paired (p = 4.3e-06) and negligible in size.

This cuts in two directions and the writeup should give both:

**In the model's favour.** The retrieval test is bounded by how much
drug-specific information survives *between datasets at all*, and that bound is
low — about 0.61, not 1.0. So 0.595 is not the model failing a test a competent
method would pass. Nothing available passes it. Any claim of the form "the model
carries almost no drug-specific information" has to explain why a real
experiment carries barely more.

**Against it, and this used to be the stronger reading.** CellGemma is being
scored against **its own training distribution** — same platform, same atlas,
same dose. L1000 is a different platform at a different dose. The model should
have an enormous advantage here and it does not have one. A model that had
learned drug-specific biology, tested on the data it was trained on, ought to
retrieve far better than a foreign platform's experiment. It retrieves the same.

**That objection is now answered, and it is why the replicate control was run.**
Tahoe ran 20 of the A549 compounds on more than one plate, which gives a
same-platform, same-atlas, same-dose comparison with no cross-platform handicap
at all. A real Tahoe replicate retrieving its own repeat scores **0.611** — the
same as the foreign platform, and the same as the model. The bound is not an
artefact of comparing across platforms. A single transcriptional contrast simply
does not carry enough drug-specific information to be retrieved, from anywhere.

Both readings agree on the practical consequence: **ranking compounds by
connectivity cannot work**, for CellGemma or for L1000, because neither carries
enough drug-specific signal to rank on. That is the honest explanation for the
38th-percentile baseline, and it does not depend on anything about how the
signature was built.

#### Why the signature cannot be rescued either

The natural fix — rebuild the signature from genes drugs actually move — was
tried on the cluster and made things worse: Spearman −0.023 from +0.189, top-10
recall 0 of 10 from 2 of 10. The reason is visible in the next section. The
responsive genes that survive such a filter are the generic proliferation genes,
so restricting to them concentrates exactly the drug-agnostic component. The
section below should be read with that in mind: it diagnoses the problem, it
does not prescribe intersecting before taking the top k.

#### Why both arms are near-random: the signature and the drugs barely overlap

The classical baseline lands at the 38th percentile on known drugs. The
compound-level CellGemma score does not predict the measured response either
(Spearman +0.161, p = 0.063, top-20 recovering 2 of 20 against a chance
expectation of 3). Two methods failing the same way is usually the method's
fault, and `scripts/18_signature_responsiveness.py` shows it is.

At the set level nothing looks wrong: the signature's 300 genes move about as
often as any gene — 7.4% of signature gene-compound pairs are significant
against 6.4% overall, a median of 15 moved per compound. But the weighted-KS
statistic does not weight genes equally. It leans hardest on the *extremes* of
the signature, and in a solid tumour those are tissue-identity genes:

| gene | signature LFC | contrasts | significantly moved |
|---|---:|---:|---:|
| SFTPC | −8.1 | 74 | **0 (0%)** |
| SLC6A4 | −8.0 | 378 | 3 (1%) |
| ITLN2 | −7.0 | 79 | **0 (0%)** |
| AGER | −6.9 | 396 | 12 (3%) |
| CLDN18 | −6.7 | 395 | 3 (1%) |
| COL11A1 | +6.4 | 393 | 9 (2%) |
| FAM83A | +6.4 | 396 | 28 (7%) |
| MMP11 | +5.5 | 268 | 1 (0%) |

Surfactant protein C is the single most tumour-depleted gene in lung
adenocarcinoma, and **not one of 375 compounds moved it**. Of the 300 signature
genes, 279 appear in Tahoe's gene space at all, a median of 237 are measured for
any given compound, and **60 of the 279 were never significantly moved by
anything** — 81 of 300 counting the 21 that are absent entirely.

The genes that *do* move — TOP2A in 251 of 396 contrasts, CYP24A1 in 226, RRM2,
CENPF — are proliferation and xenobiotic-response genes that happen to sit in
the signature. So the score is driven by a handful of generic
proliferation genes while the genes that actually define the disease contribute
nothing but noise at the heaviest weights.

**This is a limitation of the method, and it applies identically to both arms.**
A tumour-versus-normal signature describes the difference between cancerous and
healthy *tissue*; a drug in a dish perturbs proliferation and stress. The two
are close to orthogonal where the statistic looks hardest. Neither CellGemma nor
L1000 is being shown to fail here — connectivity scoring of a bulk tumour
signature against a cell-line response is.

That is worth stating as a finding rather than burying: it is the most likely
reason a twenty-year-old method keeps producing hit lists dominated by
cytotoxics, and it predicts that any repurposing screen built this way will do
the same.

#### Checking the Tahoe benchmark for the two obvious attacks

The Tahoe arm reports direction agreement 0.887 against a shuffled baseline of
0.517, beating it on 94% of compounds, and a median margin of +0.251 over
always guessing the dominant direction. Two
confounds would make that number mean less than it looks, and both are checked
against the per-compound table rather than argued away
(`scripts/17_benchmark_confounds.py`, over n = 189; both are within 0.011 of
the final n = 372 values and were not recomputed, which is stated rather than
implied):

**Does accuracy just track how much the drug did?** Partly, and that is the
confound's real name — response magnitude, not potency. Correlation between the
number of genes a compound actually moved and its score is +0.228 for direction
agreement and +0.319 for the gene-level correlation over 189 compounds (+0.16 /
+0.29 on the first 96). By quartile of genes moved, direction agreement runs
0.799, 0.891, 0.941, 0.922 against a flat majority baseline, and the margin over
that baseline rises with it, from about +0.21 to +0.33. The trend is not
monotonic — the third quartile beats the most-moved one. That matters for the
screen: the library is mostly quiet compounds, and those are the ones the model
predicts least well, though even the quietest quartile clears its baseline on 38
of 47 compounds.

**How long is the tail?** The model fails to beat the majority-direction
baseline on **50 of 372 compounds** (13%), worst case **−0.546** (larotrectinib
sulfate). The median margin of **+0.251** is real, but a median is not an effect
size when an eighth of compounds are at or below zero, so both go in the
writeup. The proportion barely moved from the half sample (22 of 189, 12%) or
the first slice (11 of 96), so the tail is a stable property of the benchmark
rather than a small-sample artefact.

#### The two measured platforms do not agree with each other

This is the most consequential number in the comparison, and it is now
measured. Over the **158 compounds measured in A549 on both platforms**, on the
978 genes L1000 physically measures rather than infers:

| | n | median Spearman | direction agreement |
|---|---:|---:|---:|
| Tahoe vs L1000 in **A549** (lung) | 158 | **+0.010** | 0.503 |
| …restricted to compounds active on both | 66 | +0.024 | 0.508 |
| Tahoe vs L1000 in **HT-29** (colon) | 188 | **+0.000** | 0.499 |
| …restricted to compounds active on both | 67 | +0.035 | 0.510 |
| within L1000, two replicates, matched conditions | — | +0.70 | — |
| CellGemma vs Tahoe (its own training data) | 372 | +0.53 | 0.887 |

Direction agreement of 0.503 is a coin flip. **Two real measurements of the same
drug in the same cell line agree essentially not at all.**

**It is not a property of A549.** The obvious objection to a result like this is
that one cell line is broken, so it was repeated in HT-29 — different tissue,
different driver biology, the same 375 compounds, an independent L1000 pull —
and it reproduces exactly: median +0.000, direction agreement 0.499.

The pipeline is not broken either, and that is checkable: the compounds that do
agree are the ones with overwhelming effects. In A549, panobinostat 0.36,
idarubicin 0.28, amsacrine 0.20. In HT-29, artesunate 0.28, vinblastine 0.24,
bortezomib 0.24, trametinib 0.19. Different lines, different top compounds,
both biologically sensible — a broken pipeline does not produce the right drugs
in the right order in two tissues. The signal is simply tiny. Conditioning on
activity is what lifted the within-L1000 ceiling from 0.09 to 0.70, and here it
moves the number only from 0.010 to 0.024 and from 0.000 to 0.035, so the
disagreement is not an artefact of inactive compounds.

**What is confounded, stated plainly.** Tahoe is 0.5 µM; L1000 is 4–10 µM
at 24 h. Dose, timepoint, assay and analysis pipeline all differ at once, and
with these two datasets they cannot be separated. So this measures *platform
plus protocol*, not platform alone. It is nonetheless the comparison that is
available, and any claim that these two catalogues describe the same biology has
to survive it.

**Three things follow.**

1. CellGemma's 0.51 against Tahoe is far *above* cross-platform agreement, not
   near it. The model does not merely reach the resolution of the
   measurements — it reproduces Tahoe much better than another real experiment
   does. On its own training data, that is evidence of recall, not of biology.
2. **It sets a hard limit on comparison 1 below.** Scoring CellGemma's
   predictions against L1000 will produce a number near zero, and that number
   will say almost nothing about the model, because the platform the model
   learned from and the platform it is being scored against do not agree with
   each other. A null result there must not be read as a failed model. This is
   recorded *before* the comparison is run, so it cannot be an excuse made
   afterwards.
3. The coverage argument is unaffected and arguably strengthened. If measured
   catalogues disagree this much, "look it up in the catalogue" is a weaker
   alternative than it appears, quite apart from covering only half the library.

#### The number this replaces: how well do two *measurements* agree?

CellGemma reproduces Tahoe at a median Spearman of 0.51 — on data it was trained
on. Whether 0.51 is good cannot be answered until the same question is asked of
two real experiments. Within L1000, two replicate profiles of the same compound
agree at 0.70 under matched conditions. Across platforms it is 0.01, as above.

The question this was asked to settle — is 0.51 near the ceiling of what any
method could score, or far from it — has an answer, and it is not the one that
was expected. There is no meaningful cross-platform ceiling to hit, because the
platforms do not agree. Quoting 0.51 without that context invites the question
in review instead of answering it.

#### 1. Agreement — run on the discovery arm

**The arm matters and the first run used the wrong one.** The earlier numbers in
this section (n = 46, Spearman +0.154) came from `benchmark_hits.csv`, which is
the *benchmark* arm — the Tahoe-seen compounds run to measure recall. The
screen the repurposing claim rests on is the *discovery* arm, and it is now at
320 compounds in `discovery_hits.csv`. Everything below is that arm. The old
numbers are kept at the end of this section rather than deleted, because the
substitution is the kind of thing a reader should be able to check.

**Only 134 of the 320 can be ranked at all.** 186 (58%) move fewer than five
signature genes per draw and are flagged `scorable=False`. Scored anyway, their
connectivity is an artefact of an almost-empty intersection and it places them
mid-table, indistinguishable from a compound that was measured and found inert.
So they are dropped before ranking, by default, and the count is printed. The
benchmark arm's figure was 41% — the discovery library is worse because it is
largely non-oncology, and non-oncology compounds do not move the genes a tumour
signature is built from. That gap between arms is itself a finding about what a
signature-based screen can and cannot be pointed at.

**Result, n = 24** shared with a measured A549 profile at the baseline's chosen
configuration:

| | value |
|---|---:|
| Spearman | **+0.045** |
| 95% CI (bootstrap, 2,000 resamples) | −0.408 to +0.497 |
| Kendall tau | +0.043 |
| Pearson r | +0.198 |

**No detectable agreement**, and the interval is far too wide to say anything
else — p(rho ≤ 0) = 0.42. This is what was predicted and written down before the
comparison ran: the platform CellGemma learned from and the platform it is
scored against agree with *each other* at +0.010, so there is little room for
their derived rankings to agree.

**n = 24 is underpowered, and the target moved.** Detecting a correlation of
this size at 80% power needs **n ≈ 328 scorable compounds**, which at a 42%
scorable rate means roughly **800 compounds screened**, not 328. That is the
honest version of the earlier estimate.

**Category B has opened.** Stratified by what the model had already seen:

| category | n | Spearman |
|---|---:|---:|
| A — in Tahoe (recall) | 8 | +0.238 |
| B — L1000 only (the interesting one) | 16 | +0.050 |
| C — neither | 0 | — |

Category B is now two-thirds of the overlap, where in the benchmark arm it was
empty. B is the nearest measurable thing to generalisation: seen, but seen on
another platform under other conditions. Both strata are far too small to
separate, and the A row sitting above the B row at n = 8 is not evidence of
anything yet.

#### 1b. Gene-level agreement — run for the first time

This is the comparison that was blocked on the raw run cache, and the cache has
landed: 123 compounds of per-draw JSONL, 30 draws each. **32 of them have a
measured A549 L1000 profile for the same molecule.** Predicted gene ordering
against measured gene ordering, over the ~5,000 genes they share:

| | Spearman rho |
|---|---:|
| median | **−0.007** |
| 25th–75th pct | −0.054 to +0.052 |
| fraction > 0 | 0.47 |
| median, single draw instead of the consensus | −0.007 |

**Read it against the right thing.** Not 1.0 — against what a *real experiment*
scores on the same test. Tahoe's own measured A549 responses correlate with
L1000's at a median **+0.006** over all genes (n = 158). A prediction and a
plate somebody ran land in the same place: indistinguishable from zero. What
fails on this test is the bridge between two platforms, not the model — the same
conclusion the retrieval control reached from the opposite direction, and now
confirmed at the level of individual genes rather than compound rankings.

**Depth does not help here either.** The consensus over 30 draws and the first
draw alone agree to three decimal places. The benchmark arm found the same thing
by comparing 1 draw with 30 on a different statistic; this is an independent
route to it. Draws buy ranking stability, not accuracy.

The consensus pools draws on within-draw *percentile*, not position: rank 200
means different things in a 400-gene draw and a 3,000-gene one, and a gene a
draw never mentions counts as that draw's middle rather than as absent.

#### 2. Hit overlap — chance, where it is measurable at all

| top k | in both | expected by chance | Jaccard |
|---:|---:|---:|---:|
| 5 | 2 | 1.0 | 0.25 |
| 10 | 5 | 4.2 | 0.33 |
| 15 | 9 | 9.4 | 0.43 |
| 25 | 24 | 24.0 | 1.00 |

Overlap tracks chance at every cut-off that is not degenerate, and **the k = 25
row is degenerate**: with 24 shared compounds a top-25 list is every compound,
so a Jaccard of 1.00 is arithmetic and nothing else. It is printed rather than
hidden because a reader scanning for the biggest number would otherwise find it
and believe it. **A top-k comparison needs roughly 10k shared compounds**, so
k = 10 needs about 100 and k = 25 about 250. Neither is available yet.

#### A name join can break in both directions, and it did

Worth recording as a method note, because the two failures look identical from
the outside and point opposite ways.

Tahoe writes `Crizotinib (hydrochloride)`, CMap writes `crizotinib`. Joined on
the raw string, the first run of this comparison matched **4 compounds** and
reported a confident-looking **+0.80**. So the join normalises: salts, stereo
prefixes and punctuation are stripped.

But Tahoe *also* holds `crizotinib`, `(S)-Crizotinib` and
`Crizotinib (hydrochloride)` as three separate wells with three separate
measurements, and `Trametinib` beside `Trametinib (DMSO_TF solvate)` — 20 such
collisions among its 379 compounds. Within-pair agreement for a salt pair is
0.054, against 0.317 between random compounds, so these are not replicates of
one experiment. Normalising and keeping whichever row came first is the same
error wearing a cleaner face: it quietly halves n while looking like a tidier
join.

So the join groups by normalised name, **names every collision in the report**,
and resolves it by a stated policy (`--salt-policy base|drop|mean`, default
`base` = the unadorned form). The compound-level tables above have no collisions
at all; the exposure is on the Tahoe side.

**The already-published numbers were audited for this.** Tahoe rows were always
grouped on the raw name in `16_platform_agreement.py` and `19_retrieval_control.py`,
so no measurements were ever merged — but two wells of one molecule can share one
L1000 consensus profile, which is mild pseudo-replication in the n. Restricting
to one well per molecule:

| | as published | one well per molecule |
|---|---:|---:|
| A549 platform agreement, median Spearman | +0.010 (n=158) | +0.009 (n=150) |
| HT-29 platform agreement | +0.000 (n=188) | −0.001 (n=173) |
| retrieval control, A549 mean | 0.610 (n=157) | 0.610 (n=149) |
| retrieval control, HT-29 mean | 0.540 (n=188) | 0.531 (n=173) |

Nothing moves by more than 0.009. The numbers stand; the check is recorded
because "it did not matter" is only worth something if someone looked.

#### What each comparison needs before it is quotable

| comparison | needs | have | status |
|---|---|---|---|
| 3 — coverage | library + L1000 only | — | **done**, no screen needed |
| 1 — rank agreement | ≈328 scorable ⇒ ≈800 screened | 24 scorable of 320 | underpowered, interval spans zero |
| 1b — gene-level | the raw run cache | 123 compounds, 32 matched | **run**; at the cross-platform floor |
| 2 — hit overlap | ≈10× the top-k cut | 24 | chance where not degenerate |

Nothing here needs the *full* library to mean something. The library order was
shuffled with a recorded seed, so any prefix is an unbiased random sample, and
every number above is reported with its n.

#### Superseded: the benchmark-arm run of this comparison

Kept because the substitution should be checkable. Over 46 compounds of
`benchmark_hits.csv`: Spearman **+0.154**, bootstrap 95% CI −0.129 to +0.416,
Kendall +0.100; top-k overlap 1/5, 1/10, 6/15, 15/25 against 0.5, 2.2, 4.9, 13.6
expected. Every compound was category A. Same conclusion, wrong arm, and run
without the `scorable` filter — which on that arm would have removed 41%.

#### 3. Coverage — measured, and it is the real argument

Of **2,427 launched drugs** with a structure in the Broad Drug Repurposing Hub:

| Catalogue | Can be scored by reversal | Cannot |
|---|---:|---:|
| A549, any dose/time/QC | 1,201 (49%) | **1,226 (51%)** |
| any L1000 cell line | 1,548 (64%) | 879 (36%) |
| A549, the strict exemplar cache scored here | 917 (38%) | 1,510 (62%) |
| A549, exemplar **and** passing CMap's own QC | 457 (19%) | **1,970 (81%)** |

**Half the approved pharmacopoeia has never been profiled in a lung
adenocarcinoma line, and only one drug in five has a profile the catalogue's own
quality control passes** — 3,126 of the 9,294 A549 exemplar signatures survive
`qc_pass`, so the usable catalogue is a third of its nominal size. 88 of those compounds are in a mechanism class with a
LUAD prior. The widest row is a bound the baseline cannot actually reach — a
profile in MCF7 is not an answer about lung adenocarcinoma — and is reported so
the claim cannot be accused of resting on a narrow slice of the catalogue.

#### The ceiling, which makes every agreement number readable

An agreement number is meaningless without knowing how well the measurement
agrees with *itself*. Over 45,120 replicate pairs in A549:

| Replicate pairs | Median Spearman |
|---|---:|
| all pairs | 0.09 |
| active compounds only (TAS ≥ 0.2) | 0.36 |
| same dose and timepoint | 0.45 |
| **active, same dose and timepoint** | **0.70** |

Read the first row before the last. Pooled across doses and timepoints, two
measurements of the same compound in the same cell line correlate at **0.09** —
because most L1000 signatures are of a compound that did nothing at that dose,
and two measurements of nothing agree only by chance. Under matched conditions
on active compounds the ceiling is 0.70, not 1.0.

This cuts both ways and the writeup should say so. It means a modest
predicted-vs-measured correlation is not evidence the model failed. It also
means the "ground truth" this project benchmarks against is itself noisy, so
*any* claim resting on a single measured profile — the baseline's hits
included — is weaker than it looks.

#### What this does not yet show

Comparisons 1 and 2 are **not run**. Everything they need is written, tested and
waiting on two inputs: the CellGemma screen cache from the cluster, and a TCGA
LUAD disease signature. Until those land the honest summary is that the
coverage argument is established and the accuracy argument is not. If the
agreement numbers come back poor against the 0.70 ceiling, that belongs in the
README in the same plain terms as this paragraph.

## 4. Running it
```bash
bash scripts/freeze.sh --dry-run    # check the inputs, change nothing
bash scripts/freeze.sh              # rescore, reselect, redraw, rewrite
```

CPU only -- no GPU, no model call, no network. It reads the cache the screen
wrote, so it finishes in under a minute and can be rerun as often as you like;
run it again whenever more shards finish. Paths are overridable:
`RUN_DIR`, `BENCH_DIR`, `SIGNATURE`, `LIBRARY`, `RESULTS`, `N_CANDIDATES`.

It does, in order: score the cached rankings (`04_score.py`), build the
diversified candidate set (`22_select_candidates.py`), derive the benchmark
summary from its own result tables (`25_summarise.py`), redraw the figures that
take numbers and those that do not, and rewrite `RESULTS.md` from the cache.

Two deliberate properties:

- **It checks every input before writing anything.** A freeze that dies halfway
  leaves a half-regenerated `results/`, which at a deadline is worse than one
  that refuses to start. The preflight names each missing path and what writes
  it. It also checks `tests/test_pipeline.py`, because the selectivity figure is
  generated from the test's own numbers and a late failure there would come
  after the result tables had already been rewritten.
- **Nobody types a number.** The figure scripts take their values as arguments
  so a figure cannot drift from the run; `25_summarise.py` computes those values
  from the result tables and emits them as shell variables for `freeze.sh` to
  source. The numbers still come from the run -- there is just no step where a
  wrong one can be pasted in.

The one step `freeze.sh` does **not** run is the shortlist evidence pass, which
needs an API key and costs money. It prints the command at the end:

```bash
python3 scripts/05_evidence.py --candidates results/candidates.csv --arm graph \
    --out results/evidence.json --dossier results/dossier.md
```

That runs on a machine with the key (`api.anthropic.com` is blocked from the
cluster), takes roughly 40 minutes for 24 candidates, and writes the evidence
dossier that is the shortlist's actual deliverable.

### Before you run anything
**1. Verify the preamble.** `assets/preamble.txt` now holds the preamble text,
but it is marked **UNVERIFIED** -- it came from a cached copy of the model card
rather than the card itself. Check it word for word against the
[model card](https://huggingface.co/google/cellgemma-e4b), then delete the
comment block at the top of the file.

Until you do, `--limit` calibration runs work but a full-library run is refused.
That gate is deliberate: a wrong preamble does not error at run time, it
silently degrades every generation in the screen, and you would not find out
until the controls came back flat after a night of GPU time.

**2. Run the gate check.** `python scripts/00_check_tahoe_lines.py`. If no NSCLC
line is in Tahoe's panel, the design needs revisiting before any GPU time.

**3. Stage assets from a login node.** `SCRATCH=/path bash slurm/stage_assets.sh`.
Compute nodes usually have no outbound internet.

**4. Calibrate, then size the array.** `sbatch slurm/calibrate.sbatch` measures
real throughput on 10 compounds. The plan's estimate (~0.5 s/generation, ~62
GPU-hours for 15,000 compounds) could be off 3× in either direction.

**5. Queue it.** `sbatch slurm/screen.sbatch`. Resumable — re-running picks up
where it stopped.

The GPU is needed **once**. Scoring and controls run on the cached rankings.

### Working in this tree
Several sessions write to this checkout at once. Two consequences:

- **Stage explicit paths, not `git add -A`.** A blanket add sweeps another
  session's in-flight files into your commit, so the message no longer
  describes the change. Some of the early commits here did that; the files are
  correct, the attribution is not.
- **Regenerated SVGs always look modified.** Files written here get a C2PA
  provenance manifest appended, and it differs on every write. So
  `make_concept_figures.py` produces byte-different output from identical
  source. Compare the markup, not the file hash, and do not commit a figure
  whose only change is that trailing `<metadata>` blob.
- **Re-read a file before editing it.** It may have changed since you last
  looked.

`python -m pip install -r requirements.txt` before running the tests: parts of
the suite need `scipy` and `rdkit`, and a missing one looks like a test failure
rather than a setup gap.

## Next steps
Ordered by what would most change the conclusion, not by effort.

1. **Run comparisons 1 and 2.** They are one command each once the screen cache
   exists. Nothing else on this list matters if CellGemma cannot predict a
   measured profile at all.
2. **Fix the TCGA signature source.** `06_build_signature.py` points at a Xena
   S3 bucket that refuses anonymous reads, so the LUAD signature has to be built
   from a host that serves it — the screen is scored, not run, against the
   signature, so this blocks the comparison but not the GPU job.
3. **Match dose, or admit it cannot be matched.** A549 L1000 is 4–10 µM; the
   CellGemma arm runs at 0.5 µM because that is a dose Tahoe profiled. The
   comparison is matched on cell line and signature but not on dose. A fuller
   version would score CellGemma at 5 µM as well and report whether the
   agreement moves, which separates a dose artefact from a model failure.
4. **Find a selection criterion that survives the selectivity filter.**
   Mechanism coherence inverts once the panel is on, for a good reason, which
   leaves hit-list stability as the only usable criterion here. A second
   independent one would make the configuration choice less fragile.
5. **Compare against a stronger baseline than one profile.** The honest
   classical method consolidates replicates and weights by transcriptional
   activity rather than trusting a single exemplar — the 0.09 figure above is
   why. Beating a noisy lookup is a weaker claim than beating a careful one.
6. **Extend coverage past name matching.** Library and catalogue are matched on
   compound name, which undercounts: the same molecule under two names reads as
   uncovered. Matching on InChIKey of the parent would tighten the 51% figure in
   whichever direction is true.
7. **Close the two remaining training-set gaps.** SciPlex 3 and EmeraldBay.
   TISCH2 is resolved except for two unnamed regimens, which need the GEO
   records rather than the paper and currently cost one compound.
8. **Second cell line.** Everything here is A549, which is KRAS G12S. Repeating
   the comparison in a G12C line would show whether agreement is a property of
   the model or of one well-profiled line.


## Citations and licences

Checked against each model card, dataset page and licence page on 16 Dec 2026,
not written from memory. Where a source states the citation it wants, that is
the one given here.

### The model

**CellGemma** is released under the **Apache 2.0 licence** -- the model card and
the technical report both say so, and neither carries the Gemma Terms of Use.
There is no official BibTeX, so cite the technical report:

> Wang, E., Mahmoudieh, P., Zhou, W., Zhu, D., Alber, S., Galkin, M., Fesser, L.,
> Cameron, G., George, J. M., Humayun, A., Steiner, D., Chen, J., Sahni, A.,
> Kim, S. I., Kelley, K., Mirrokni, V., Ghahramani, Z., Perozzi, B., June, C. H.,
> Arany, Z., Kohli, P., Hassabis, D., Hadsell, R., Barral, J., Baker, D. J., and
> Azizi, S. *Predicting Transcriptional Responses to Diverse Perturbations with
> CellGemma.* Google DeepMind technical report, 2026.
> <https://storage.googleapis.com/deepmind-media/gemma/cellgemma-report.pdf>
> Weights: <https://huggingface.co/google/cellgemma-e4b>

The one condition that bears on this repository is not a licence term but a
stated limitation on the model card: **CellGemma is for research only and must
not be used for clinical diagnosis.** Nothing here is a clinical claim, and the
shortlist is explicitly a set of hypotheses to test in cells.

`assets/preamble.txt` is the prompt preamble reproduced from the model card, so
it carries the model's Apache 2.0 licence rather than being this project's text.

### The data

| Source | Used for | Licence | Cite |
|---|---|---|---|
| Tahoe-100M | ground truth for the benchmark, the genotype arms and the control cells | **CC0 1.0** (public domain dedication) | Zhang, J., Ubas, A. A., de Borja, R., Svensson, V., Thomas, N., Thakar, N., Lai, I., Winters, A., Khan, U., Jones, M. G., et al. *Tahoe-100M: A Giga-Scale Single-Cell Perturbation Atlas for Context-Dependent Gene Function and Cellular Modeling.* bioRxiv, 2025. doi:10.1101/2025.02.20.639398 |
| LINCS L1000 / Connectivity Map | the classical reversal baseline and the cross-platform agreement check | open for research use | Subramanian, A., Narayan, R., Corsello, S. M., et al. *A Next Generation Connectivity Map: L1000 Platform and the First 1,000,000 Profiles.* Cell 171(6):1437-1452.e17 (2017). doi:10.1016/j.cell.2017.10.049 |
| Broad Drug Repurposing Hub | curated mechanism-of-action and target annotations, which the selector round-robins over | **CC BY 4.0** for the compound metadata; research use only, no commercial repackaging | Corsello, S. M., Bittker, J. A., Liu, Z., Gould, J., McCarren, P., Hirschman, J. E., Johnston, S. E., Vrcic, A., Wong, B., Khan, M., Asiedu, J., Narayan, R., Mader, C. C., Subramanian, A., and Golub, T. R. *The Drug Repurposing Hub: a next-generation drug library and information resource.* Nature Medicine 23:405-408 (2017). doi:10.1038/nm.4306 |
| TCGA-LUAD | the disease signature (tumour vs normal), via UCSC Xena | open access tier, no use restriction stated | Acknowledgement rather than a citation -- see below |
| ChEMBL | the 2,201-compound approved-drug library | **CC BY-SA 3.0** | Zdrazil, B., Felix, E., Hunter, F., et al. *The ChEMBL Database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods.* Nucleic Acids Research 52(D1):D1180-D1192 (2024). doi:10.1093/nar/gkad1004 |
| Europe PMC | the literature the evidence agent retrieves and verifies | open REST API, no key, **10 requests/second** | Europe PMC Consortium. *Europe PMC: a full-text literature database for the life sciences and platform for innovation.* Nucleic Acids Research 43(D1):D1042-D1048 (2015). doi:10.1093/nar/gku1061 |

TCGA asks for an acknowledgement rather than a citation, in these words:

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.

### Conditions beyond citation that a public repository has to respect

Three, and this repository already satisfies all three. They are written down
because the first one is easy to break later.

1. **ChEMBL is share-alike (CC BY-SA 3.0).** A redistributed adaptation of
   ChEMBL data has to carry the same licence. This repository does not
   redistribute any of it -- `.gitignore` excludes `data/`, and
   `02a_fetch_approved.py` fetches the library at run time. **If the derived
   library CSV is ever committed, that file comes under CC BY-SA 3.0** and must
   be labelled, which is a condition on the data file, not on this code.
2. **The Repurposing Hub annotations may not be repackaged for commercial
   purposes.** Same situation: `13_repurposing_hub_library.py` fetches them, and
   nothing from the Hub is committed here.
3. **Europe PMC allows 10 requests per second.** `cellgemma_screen/evidence.py`
   is far below that -- it is one query at a time behind an LLM call -- but a
   parallel version of the agent would need a limiter.

Everything actually committed is either this project's own code, the Apache 2.0
preamble above, or `assets/evidence_panel.csv`, which is a hand-built list of
drug names and approved indications written for this project.
