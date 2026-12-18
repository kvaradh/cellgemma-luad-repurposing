# Drug repurposing for KRAS-mutant lung cancer with a single-cell foundation model and an AI literature agent

**Kavin Varadharajulu** · UCSF AI and Computational Drug Discovery and Development (AICD3) · December 2026

Most approved drugs have never been profiled in the cell line that matters for a given cancer, so the standard way to find a repurposing candidate (signature reversal) cannot score them. **CellGemma**, a single-cell foundation model released in December 2026, predicts how cells respond to a drug from its structure alone. This project asks whether those predictions are good enough to choose drugs for lab testing, uses them to screen 1,000 approved drugs for KRAS-mutant lung adenocarcinoma, and checks the shortlist against the published literature with an AI agent.

### What I built

- **A benchmark of the model** against real measured drug responses (Tahoe-100M) in A549 lung cancer cells, across 372 compounds, with shuffled and majority-guess baselines.
- **A screening pipeline** that runs CellGemma over 1,000 approved drugs on a GPU cluster and picks 36 candidates spread across mechanisms and chemical scaffolds, rather than trusting a single ranking.
- **A LangGraph literature agent** (ReAct loop on the Claude API, searching PubMed and Europe PMC) that plans its own searches, checks that every paper actually names the drug or its target before it counts, and asks two separate questions: does the drug hit its target, and does that target matter in this cancer.
- **An evaluation of the agent** on a 54-drug panel whose answers were fixed in advance, including decoy drugs, plus repeat runs to measure how consistent it is.

### What I found

- CellGemma predicts the **direction of gene changes correctly 88.7% of the time** (51.7% when shuffled).
- It reproduces a **real genotype effect**: the predicted response to adagrasib changes about six-fold with the cell line's KRAS mutation, while trametinib, which acts further downstream, stays flat.
- **Ranking drugs by signature reversal is close to random**, and it fails just as badly on real lab measurements, so the weak link is the ranking method, not the model.
- The agent produced **zero fabricated citations** and gave the same verdict on repeat runs for **86% of drugs**.
- The lead candidate is **bazedoxifene**, an approved osteoporosis drug that also blocks STAT3 signalling. The case for and against it is in [docs/candidate_case.md](docs/candidate_case.md).

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

**Built with:** Python, PyTorch, Hugging Face Transformers, LangGraph, Anthropic Claude API, PubMed and Europe PMC, RDKit, Scanpy, SLURM GPU cluster.

**Go deeper:** the full write-up starts at [Abstract](#abstract). To check the numbers yourself, [Tier 0](#tier-0-check-the-results-from-a-clone-in-a-minute) recomputes the benchmark from a clone in about a minute with plain Python. Detailed results are in [docs/results.md](docs/results.md) and the lab notebook is [FINDINGS.md](FINDINGS.md).

---

## Abstract

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served. About one in eight non-squamous lung cancers carries the G12C mutation,
the two approved drugs against it work in fewer than half of patients and buy
about six weeks before the disease progresses, and no targeted treatment exists
for any other KRAS mutation. An approved drug that turned out to work here would
beat a new molecule, having already cleared safety in humans. The standard way
to look for one is signature reversal: find a drug whose effect on the genes a
disease disturbs runs the opposite way. Doing that for real means treating cells
with each drug and sequencing them, and over a third of this project's library
has never been profiled that way. **CellGemma**, a model trained on large
single-cell perturbation experiments, predicts that response instead of
measuring it. Whether it is accurate enough to choose what to put in a dish is
the question this project asks.

Ground truth came from **Tahoe-100M**, real drug experiments in the same cell
line, never used to test this model before. Predictions agree with measured
responses gene by gene at **0.887**, against 0.517 for chance, and they
reproduce an allele-tracking difference in response, six-fold predicted against
four-fold measured, that follows the exact KRAS mutation a cell carries.
Ranking compounds by how well they reverse the disease signature, though, comes
out **close to random**. That is not a verdict on the model: the same ranking
computed from real laboratory measurements is no better, putting known lung
drugs at a median 38th percentile of the 2,564 compounds it can score at all,
where chance is the 50th, with individual ranks of 237, 511, 828 and 1,635 out
of 3,078 before that filter. On the predicted side the
agreement with the measured response is a Spearman of +0.161 and the top twenty
recovers 2 of the 20 known drugs where chance would recover 3. The reversal
trick is
broken for predictions and measurements alike, while the predictions themselves
carry real biology, so the model is used for what reversal cannot give: coverage
where nothing has been measured, a genotype contrast, and pathway coherence.

Choosing candidates also means reading the literature, which is awkward when a
genuine repurposing candidate is by definition one nobody has written about:
asking "is there published evidence this drug works in this disease" simply
rewards drugs already in trials. The agent built for this is a **LangGraph**
loop with explicit state, in the ReAct shape: it plans a search, retrieves
papers from Europe PMC, checks that each paper actually names the compound or
its target before the paper is allowed to count, judges what survived,
criticises its own judgement, and decides whether to search again, up to three
rounds. It keeps two questions apart, whether the drug engages its target and
whether that target matters in lung adenocarcinoma, and it may not count trial
status as evidence, since that is the signal being validated. It was measured
against a single-pass baseline, against a panel of 54 drugs whose answers were
fixed before anything ran, and for whether it says the same thing twice. The loop came out the **worse classifier**, and it
does not gather more verified citations either, both of which are reported rather
than hidden. It was still used for the shortlist, for a reason given in full
later: classification is not the job, recall is.

Thirty-six candidates went forward. Thirty-six is a budget, set by what the
literature pass costs to run, and not a threshold in the data, so which
thirty-six matters more than how many. Taking the top of the ranking would have
meant trusting a ranking this project had already measured as near-random, so
the set is spread instead: one compound per mechanism class, one per chemical
scaffold, with the predicted response as one input among four, of which two
turned out to contribute nothing to the delivered run and are written up as a
defect rather than smoothed over. **Only five of the thirty-six would have
survived a top-of-the-ranking cut**, which is how far the two approaches
disagree. Of those thirty-six, **3 have strong published
support, 7 have some, and 26 have essentially none**, with zero fabricated
citations. That last number carries a caveat measured after the run: the
delivered pass was served by Europe PMC, and rerunning all 36 candidates on
PubMed pulled back the same volume of records, 495 against 508, but kept four
times as many of them past the same verification rule, which turns 26 into 19.
So "essentially none" is partly a statement about the retrieval path and not
only about the drugs. Erlotinib is one of the three and is the sanity check, not a
discovery, since A549 is EGFR wild type, and binimetinib's support is BRAF V600E
work covering 2 to 3% of cases. Selinexor, an XPO1 inhibitor approved in
myeloma, has the best mechanistic story in the set but has already been tested
with sotorasib in KRAS G12C lung cancer cells and xenografts, so it is not a
proposal, it is a reminder that somebody got there first.

The candidate this project actually puts forward is **bazedoxifene**, and the
case for it is set out in full, with the case against it, in
[docs/candidate_case.md](docs/candidate_case.md). It is an approved
osteoporosis drug that, besides its intended effect on estrogen signalling,
blocks gp130 and so shuts down STAT3, a transcription factor active in many lung
tumours. Four independent pieces of published work support it in lung cancer,
including an unbiased screen of a thousand approved compounds in a fly model of
EGFR-driven lung tumours in which bazedoxifene was the single compound that
rescued the animals alongside a low dose of an EGFR inhibitor, and
ClinicalTrials.gov lists fifty-four bazedoxifene studies with none of them in
lung cancer, so this is not a drug somebody is already developing for this
disease. In the screen's own predicted response, gp130 is pushed down in
twenty-four of thirty draws, which is the right receptor, while nothing
downstream of it moves, so the model found the target and not the pathway.
Saquinavir, an HIV protease inhibitor shown to degrade claudin-2 and to
sensitise lung adenocarcinoma spheroids and patient-derived organoids to
chemotherapy, is a weaker second. Neither is a result. The concentration that
halved viability in A549 cells is more than five hundred times the plasma level
a patient on the approved bazedoxifene dose reaches, the strongest mechanistic
evidence concerns EGFR-mutant rather than KRAS-driven disease, and the screen's
own reversal score for bazedoxifene points the wrong way on a ranking this
project measured as close to random.

None of this is validation. Validation means treating cells and measuring what
happens, and that is what these 36 are for.

<sub>Clinical figures from [*Targeting RAS in Lung Cancer: Where KRAS G12C Stands
in 2026*](https://ascopost.com/articles/2026/12-december/targeting-ras-in-lung-cancer-where-kras-g12c-stands-in-2026/)
(CodeBreaK 100/200 and KRYSTAL-1/12). The benchmark and validation figures are
read out of committed tables by a script, and so is the genotype figure, with
`--from-table results/genotype_scored.csv`; the explainer diagrams carry the
pipeline's budget as literals and say so; one figure, the reproducibility panel,
takes typed values, because the table behind it lives on the cluster.</sub>

### Results at a glance

Row 1 is computed by `scripts/25_summarise.py` from
`results/benchmark_vs_tahoe.csv` and `results/majority_baseline.csv`. Rows 2 and
3 read out of `results/drug_identity.csv` and `results/genotype_scored.csv`, and
row 4 out of the comparison tables behind
[`docs/results.md`](docs/results.md). The screen coverage, shortlist and
literature rows read out of the frozen snapshot of the submitted run,
`results/FINAL_candidates.csv` and `results/FINAL_evidence.json`, which are
committed for exactly this reason: the shortlist is the deliverable, so a reader
should be able to open it. The one row that cannot be recomputed from a clone is
the shared-head row, because it is computed over the per-draw rankings in the
cluster run cache, which `.gitignore` excludes;
[docs/shared_head.md](docs/shared_head.md) states the method and the seed in
full and says so itself. Each row
carries its own caveat, because none of them should be quoted without one.

| What was measured | Result | What it does not say |
|---|---|---|
| Gene-direction agreement against measured Tahoe responses, 372 compounds | **0.887**, against 0.517 shuffled and 0.594 for always guessing the majority direction | 50 of the 372 fall below the majority baseline, worst at 0.546 below, so the tail travels with the median |
| Drug identity: does a prediction retrieve its own measurement? | **0.595** mean, 0.643 median over 371 compounds, where 0.5 is nothing drug-specific | a second plate of the same real experiment scores 0.611, so this is the ceiling, not a shortfall |
| The KRAS-allele effect, adagrasib across three lines | predicted 436.5 / 2,314.5 / 2,612.5 genes moved, each a mean over 30 draws,, a six-fold spread tracking the allele; trametinib, which acts downstream, varies by 6.5% across the same three lines | all three lines are in the training data, so this is recall of a real effect rather than generalisation |
| Ranking compounds by signature reversal | near random, and it correlates with the same statistic from real experiments at **r = +0.161** | a real L1000 experiment put through the same scoring fails the same way, so this indicts the method rather than the model |
| Screen coverage | **1,000 of 2,201** compounds, of which **418** moved enough signature genes to be rankable | the 582 excluded are mostly non-oncology drugs that barely move these genes; unrankable is not a score of zero |
| The shortlist | **36 candidates across 36 mechanism classes and 36 scaffolds**, of which only 5 would have been picked by ranking on reversal score | roughly half the panel's composition comes from the diversity constraint, not from the model's scoring. Two of the four declared score inputs were constant in the delivered run and decided nothing, which is written up as a defect |
| Why reversal ranking fails | across all 630 pairs of the 36 candidates, consensus top-50 upward gene lists overlap by a **mean of 21.2 of 50** against a uniform control's **0.22**: unrelated drugs share **42%** of their top fifty, two thirds of it ribosomal and translation machinery | the reversal score is computed over exactly those heads, so it reads largely the same genes whichever compound it is given. The uniform control bounds the effect from below, see [docs/shared_head.md](docs/shared_head.md) |
| Literature assessment of those 36 | **3 strong** (erlotinib, binimetinib, **selinexor**), **7 partial, 26 essentially nothing**; **zero fabricated citations**, recorded per row in `results/FINAL_evidence.json` for these 36 and reported from the run log for the 108 panel assessments, whose committed table predates the column | strong means strong published literature about the drug in lung cancer, not a good bet in this cell line: erlotinib is the sanity check (A549 is EGFR wild type) and binimetinib's support is BRAF V600E resistance work. Selinexor is the one genuine lead, and it is preclinical. **The 26 depends on the retrieval path**: a PubMed-served rerun of the same 36 keeps four times as many records past the same verifier and gives 19, on equal retrieval volume. See [the two indexes do not return the same records](#the-two-indexes-do-not-return-the-same-records) |

The full argument for each row, with its controls, is in
**[`docs/results.md`](docs/results.md)**. The lab notebook, in the order things
were measured and with the corrections left in place, is
**[`FINDINGS.md`](FINDINGS.md)**. If you read only two things, read [the
predictions are
drug-agnostic](docs/results.md#the-deepest-result-the-predictions-are-drug-agnostic)
and [the ranking step does not
work](docs/results.md#the-central-negative-result-the-ranking-step-does-not-work),
and read them before any hit list in this repository.

## 1. The gap in drug discovery

Signature reversal is twenty years old and the idea has not changed: find a drug
whose transcriptional effect is the mirror image of the disease's, and it may
push sick cells back toward healthy. What has always capped it is not the idea
but the catalogue. A drug can only be scored against a cell line somebody
physically profiled, and most drugs have not been profiled in the cell line that
matters here.

That gap is measured in this repository, not quoted. Of 2,427 launched
drugs in the Broad Repurposing Hub, 49% have any A549 profile in the
Connectivity Map's L1000 collection, and only 19% have one that passes the
Connectivity Map's own quality control. Counted the other way, from this
project's own library of 2,201 approved small molecules, 806 appear in neither
L1000 nor the single-cell dataset used here as ground truth, and that is an
upper bound because two further perturbation datasets have not yet been
subtracted. Four fifths of the pharmacopoeia is invisible to the standard
method, for a reason that has nothing to do with biology.

So the hard problem is not scoring drugs. It is choosing which drugs to measure,
before anything about them is known, and a wrong choice costs weeks of bench
time and not a wasted query. CellGemma, released on 1 December 2026, changes
what is possible there because it takes a SMILES string and so can score any
compound with a structure, measured or not. That removes the cap only if the
predictions carry information specific to the drug and are not recalling the
datasets the model was fine-tuned on or reproducing a generic drug response.
Nobody has published an answer to that.

![What a repurposing candidate looks like](docs/reversal_concept.svg)

This repository therefore does two things that need each other. It screens, and
it measures whether the screen means anything. A hit list from an unvalidated
oracle is not a result, and validating the oracle needs predictions and
measurements for the same compounds in the same cells, which this design has.
The longer form of the clinical picture and the case for repurposing is in
[docs/background.md](docs/background.md); the coverage figures above come from
[the coverage argument](docs/results.md#3-coverage-measured-and-it-is-the-real-argument).

## 2. The technical approach

Section 3 walks through this diagram stage by
stage, and [docs/method.md](docs/method.md) is the same thing in full detail.
The two other figures in this README explain an idea, not report a
result; the result figures are in [docs/results.md](docs/results.md).

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

Six stages, two of them on GPU. Everything downstream of the cached
predictions is deterministic arithmetic and re-runs on a laptop. The first
stage is shuffled with a recorded seed, so a screen that has not finished
yields an unbiased random sample and not a biased prefix -- and every
candidate table states the fraction of the library it was drawn from. The band
underneath is the part that decides whether any of it means anything: two
baselines the method has to beat -- classical L1000 reversal over measured
profiles, and a single-pass retrieval control for the agent -- and two
controls that say whether the predictions are real.

`python scripts/make_concept_figures.py` regenerates this figure. Its stage
counts are the pipeline's budget, written as literals in that script and listed
beside the budget table in [`docs/method.md`](docs/method.md); unlike the result
figures, they are not read back out of a committed table.

## 3. The method in detail

The work has two halves and the order matters. The first benchmarks CellGemma
against measured experiments, because a hit list from an oracle nobody has
checked is not a result. The second screens the drug library and selects
candidates. The full depth of both, including every negative result with its
evidence, is in [docs/method.md](docs/method.md); what follows is the account
you need to read the results.

### The library

The screen runs over 2,201 approved small molecules, taken from ChEMBL at
maximum clinical phase, desalted and deduplicated by chemical structure from an
initial 3,311, because roughly a third of the list turned out to be salts or
duplicate forms of the same molecule. Mechanism of action, protein target and
positive-control status come from the Broad Repurposing Hub, which is a separate
file and is read only for annotation; the compounds themselves come from the
ChEMBL list. Of the 2,201, 806 appear in neither of the perturbation datasets
used as ground truth, so they are genuinely new to the model.

The library is shuffled once with a recorded seed and read in strides, which
matters more than it sounds. The screen has not finished, and a partial run of a
shuffled library is an unbiased random sample of it, while a partial run of an
alphabetical one is a sample of the letter A. Every result below is a snapshot
of 1,000 of the 2,201 and says so.

### From a compound to a prediction

CellGemma is prompted with a set of real untreated A549 cells, a drug as a
SMILES string, and a dose, and it returns the expression changes it expects in
those cells. The dose is 0.5 micromolar throughout, which is one of the three
concentrations the ground-truth dataset uses, so predictions and measurements
are comparable. Each compound is predicted 30 times, from ten different control
cells sampled three times each, and the 30 draws are aggregated and not
trusted individually.

Which control cells are used is not a free choice. The model requires a context
of exactly 1,000 expressed genes, and most sequenced cells do not reach that
depth, so 66 of 86 candidate cells were rejected and the screen runs on the
deepest-sequenced quarter of the pool. That is a real limitation and it is
stated with the results instead of buried: these are the most transcriptionally
rich cells available, not a random sample of the culture.

### From a prediction to a score

The disease signature is built from TCGA-LUAD, using 58 patients who have both
tumour and matched normal tissue, so the comparison is within-patient rather
than across cohorts. It never enters the prompt; it is applied afterwards, at
scoring time, which means it can be rebuilt and re-scored without rerunning a
single prediction.

A compound is then scored on how far its predicted response runs opposite to
that signature, on whether its response resembles the pathway its known target
sits in, on how stable it is across the 30 draws, and on whether its predicted
dose is reachable in a patient at all. Compounds whose response is mostly the
generic stress and proliferation programme that nearly every cytotoxic agent
produces are rejected with that reason recorded, and they are not ranked low
and quietly surviving.

Not every compound gets a score. If a compound moves too few of the signature's
genes, the statistic has nothing to work with and the compound is unrankable
rather than scored at zero. That happened to 582 of the 1,000 screened, which is
58%, and it is a finding about how far the method reaches, not a
pipeline fault: much of the library is non-oncology medicine that barely moves
these genes at all. An unrankable compound is never treated as a compound that
failed.

### If it cannot rank compounds, what is CellGemma for?

That is the obvious question at this point, and it has three parts.

**The ranking failure is not the model's.** The same scoring run on real
laboratory measurements instead of predictions fails the same way: against the
same disease signature, over the 3,078 compounds with a QC-passing A549 profile
in L1000, known lung cancer drugs land at ranks 237 (bortezomib), 511
(docetaxel), 828 (pemetrexed) and 1,635 (afatinib), while the top of that list
is uncharacterised screening compounds and two corticosteroids. A genuine
experiment put through this test does no better than a prediction, which places
the fault in the test. Signature reversal asks whether two whole-transcriptome
vectors point in opposite directions, and that question turns out to be too
coarse to separate drugs in this setting.

**The predictions themselves carry biology.** Gene by gene they agree with
Tahoe's measured responses at 0.887 against 0.517 for chance, and 87% of
compounds beat the stricter always-guess-the-dominant-direction baseline
individually. The genotype arm is the sharper evidence: adagrasib, which binds
the G12C cysteine covalently, is predicted to move 436 genes in A549 (G12S)
against 2,612 in a G12C homozygote, while trametinib, which acts downstream at
MEK and should not care which KRAS allele is present, is flat across the same
three lines to within 7%. The model also declines to invent a response where
the drug does nothing: per-gene direction agreement for adagrasib in A549 is
0.509, which is chance, against 0.73 and 0.78 in the two G12C lines.

**So the model is used for what reversal cannot give.** Three things, and they
are the inputs the selector actually reads: a response for a compound nobody
has profiled in this cell line, which is where the catalogue runs out and the
whole point of predicting; a genotype contrast, the difference between what a
compound does in a G12C line and what it does in a G12S line, which no single
measured profile contains; and pathway coherence, whether the predicted
response resembles the pathway the drug's curated target sits in, which is a
weak proxy and is weighted as one. What the model supplies is a response where
no measurement exists, and useful structure inside it. What is broken is the
specific trick of collapsing that response into a single reversal score and
sorting on it, and that trick is broken for real measurements too.

### From scores to a shortlist

Ranking the survivors and taking the top of the list is the obvious thing to do
and the benchmark shows it does not work, so the shortlist is built differently.
Candidates are taken round-robin across mechanism classes, with at most one
compound per chemical scaffold, and the predicted response is one input among
four, not the sort order. The weighting is deliberately capped so the
reversal score cannot grow back into the dominant term and turn the selection
into the ranking it replaced.

**Two of those four inputs contributed nothing to the delivered run, and that is
a defect rather than a detail.** Pathway coherence carries the largest weight at
40% and needs a file of gene sets passed with `--pathways`, which `freeze.sh`
does not pass, so `coherence` is 0.0 in all 36 rows of
`results/FINAL_candidates.csv`. The genotype delta, weighted 25%, needs
`--genotype` and is likewise empty in every row. A flat column is normalised to
0.5 for every compound, so each of those weights added the same constant to
every candidate and decided nothing. What actually ordered the delivered
shortlist was the stability term at 20%, the reversal score at 15% and the
discount for responses that are mostly the generic stress programme. The
diversity constraints did the rest, which is consistent with the measurement
that roughly half the panel's composition comes from the constraints rather than
the scoring. The coherence gene sets are not merely unpassed: there is no GMT
file anywhere in this repository, so that 40% has never been computed in this
project.

**The missing file was hiding a second defect, and that is the part worth
keeping.** Reactome release 98 was loaded afterwards, 2,874 gene sets, every
drug given thousands of expected genes, and all 36 still scored exactly 0.0000.
`signed_ranking` returns bare gene names with the direction carried by position,
while `coherence` read direction from a `-` prefix that was never there, so
every gene read as up-regulated against a pathway passed in as expected-down and
a match was impossible. Supplying the file would not have fixed it: the
selection would have been rerun, every score would still have been zero, and the
defect would have survived into the portfolio version of this repository. **A
quietly zero score is harder to notice than a crash**, and the lesson generalises
past this project: a weight that contributes nothing looks exactly like a weight
whose inputs happen to be uninformative. The fix is in
`scoring.signed_tokens` and in `coherence` now refusing a position-coded list
rather than scoring it, with a regression test that reproduces the composition.

Read correctly, the measure does behave sensibly: erlotinib, the accidental
positive control, ranks first, then selinexor and binimetinib, which are the
three real oncology drugs in the set. That is a check on the measure and not
validation of the candidates, and the scores are not strictly comparable between
drugs, for reasons set out in
[docs/method.md](docs/method.md#so-how-are-candidates-picked-instead). The 36 were not
reselected, and whether these scores would have changed the shortlist cannot be
known without rerunning selection.

**And the guard against the reversal score taking over was bypassed rather than
breached.** `CONNECTIVITY_WEIGHT_CAP = 0.25` still holds in the sense that
matters for the code: the declared weight stayed at 0.15, and `select()` raises
if a caller passes more. But of the weight that actually varied between
compounds, connectivity held 0.15 of 0.35, which is **43%**. The cap bounds the
declared weight and not the influence, and once two inputs collapse to a constant
the two stop being the same thing. The near-random reversal score ended up
driving a large share of the selection, which is exactly what the cap was written
to prevent, reached by a route the cap does not see.

**Nor did these candidates come out of the screen because they reverse the
disease signature.** The selector rewards negative connectivity, since a
compound reverses the signature when its score is negative, and only **8 of the
36 have a negative score at all**. Bazedoxifene is at +0.189, saquinavir at
+0.126, and selinexor, the one genuine lead, at +0.231. They were selected
despite the reversal term rather than because of it, on class diversity and on
the stability of their predicted response. Given this project's own measurement
that ranking by reversal is near random, that is consistent rather than
embarrassing, but no part of this repository should be read as predicting that
bazedoxifene or selinexor reverses the LUAD signature, because the prediction
says the opposite.

**Why that ranking is near random was then measured, and it is the clearest
thing to come out of the final evening.** Take each candidate's consensus top-50
upward genes across its 30 draws and compare those lists across all 630 pairs of
candidates. Unrelated compounds overlap by a **mean of 21.2 genes out of 50**,
median 22, against a control mean of **0.22** drawn uniformly from each
compound's own observed genes. Two drugs with nothing in common share, on
average, **42% of their top fifty upward genes**, and ribosomal and translation
genes account for **67% of each pair's overlap**. Connectivity is computed over
exactly those heads, so a reversal score built on them is reading largely the
same genes whichever compound it is handed. This does not add a finding; it gives
the mechanism for the near-chance ranking already measured.

Two details keep it honest. It is **a family rather than a fixed list**: only
RPL12 and RPL26 appear in the top 50 of 90% or more of the compounds, so
different compounds draw different subsets of the same large family. And the
control samples uniformly, which ignores that highly expressed genes reach any
head more easily, so it establishes that the heads are not random and **bounds
the effect from below** rather than sizing it exactly. The full method, the
quartiles and the reason a frequency-preserving control would be the wrong one
here are in [docs/shared_head.md](docs/shared_head.md).

That also explains the guard meant to catch this. `generic_fraction` discounts a
candidate whose strongest response is the generic programme, and across all 36 it
reports a maximum of 0.0097 while the real shared fraction is 42%.
`GENERIC_PROGRAMME` in `cellgemma_screen/selection.py` is a hand-written set of
27 proliferation and stress-response genes with no ribosomal protein among them,
and since no single gene here is always on, a guard built around a fixed list of
always-on genes cannot see this at all. That is a design problem rather than a
threshold that needs tuning.

That produced 36 candidates across 36 distinct mechanism classes and 36
scaffolds. Five of those 36 would also have been chosen by ranking on reversal
score alone, which is the clearest statement of how much the two approaches
disagree, and it is reported instead of left implicit.

### From a shortlist to an assessment

![Evidence agent architecture](docs/agent_architecture.svg)

Each candidate then goes to the evidence agent, which asks whether there is
published support for the mechanism being plausible in lung adenocarcinoma. It
is a loop with explicit state: plan a query, retrieve from Europe PMC, verify
that each retrieved paper genuinely mentions the compound or its target before
it is allowed to count, assess the verified evidence, criticise that assessment,
and either stop or search again, up to three rounds. A paper the verifier
rejects never reaches the model, and the model may cite only what it was given.

Retrieval goes to PubMed first and falls through to Europe PMC, an order chosen
after the two were measured against each other rather than assumed, and either
can be pinned with `--index`. A fallback exists at all because a 503 at one index
used to turn every candidate into a retrieval failure. An index that answers wins even when it
answers with nothing, since an empty result set from a healthy index is a real
statement about the literature and is never retried elsewhere. The verification
rule is the same for both, and a run records which index served each citation,
because a PubMed-served run searched a different corpus and is not a repeat of
the Europe PMC run that produced the delivered dossier. `--index europepmc` or
`--index pubmed` pins one for a whole pass, which matters because leaving it on
`auto` leaves the corpus to whichever index happens to answer: PubMed is tried
first, so a pass left on `auto` is PubMed-served until PubMed itself stumbles,
and the queries it stumbles on come back from Europe PMC instead. One pass,
two corpora, decided by uptime. The shortlist pass prints its citation counts by
index at the end and says so in capitals when more than one served it.

One caveat on what is committed rather than on what runs. The `Citation` object
carries that field, but both delivered artifacts predate it, so in
`results/FINAL_evidence.json` each citation is a bare URL and
`results/FINAL_dossier.md` never names an index. The delivered pass being Europe
PMC served is recorded here and in the run log, not in the files. **Do not read
the URLs as the answer**: 25 of the 26 delivered citations are
`pubmed.ncbi.nlm.nih.gov` links because `evidence.py` builds a PubMed URL from
any PMID whichever index returned the record.

The output is a dossier of citations per candidate, and the STRONG to
INSUFFICIENT_EVIDENCE verdict beside it is an annotation on that evidence rather
than the finding. That is a measured decision, not modesty: the agent's weakness
is confidence, not search, and the same evidence put to it repeatedly
returns the same label about 86% of the time, moving by one notch on exactly the
borderline cases where a careful reader would hesitate too. The citations are
the deliverable; the label is a summary of them.

### The two indexes do not return the same records

This was measured on the evening of the deadline, after Europe PMC spent hours
returning 503 and a second backend was added so the pass could run at all, and
it is the most uncomfortable result in this repository.

Run the *identical* query against both indexes and they return almost disjoint
sets. Over the 33 drug-named round-one queries from the delivered run, 264
Europe PMC records against 253 PubMed records, and only **15.5% of the Europe
PMC identifiers appear in PubMed's list at all**. Of what comes back, **29.9%
of Europe PMC records survive this project's verification rule against 88.5% of
PubMed's**, with empty abstracts ruled out as the cause (21 against 12, with
similar median lengths). `scripts/30_index_comparison.py` reruns the whole
comparison and writes `results/index_comparison.json`; it makes no model calls.

The leading explanation is not that one index holds more papers. Europe PMC's
default search covers **full text**, while `verify_citation` reads the title
and the abstract, so a paper that mentions the drug once in its reference list
or methods is retrieved and then correctly rejected. PubMed's `esearch` maps
terms onto MeSH headings instead, so what it returns in the top eight is more
often a paper *about* the drug. Same literature, different eight records, and a
verification rule that agrees with one search scope and not the other. Running
the comparison with `--epmc-title-abs` restricts Europe PMC to titles and
abstracts and is the direct test; it needs Europe PMC to be up, which it was
not before the deadline.

Those are round-one rates, where every query names the drug. A whole-pass rate
is much lower on either index, and the reason is in the delivered run's own
record: 60 of its 67 later-round queries drop the drug name and search the
mechanism instead, and because the delivered pass ran without `--use-targets`
the verifier could only ever ask whether the compound was named, so almost every
record those queries returned failed by construction.
[docs/cap-sweep-design.md](docs/cap-sweep-design.md) measures the same effect on
the panel. That is why the paragraph below quotes 5.1% and 20.6% where the one
above quotes 29.9% and 88.5%: round one against the whole pass, not two readings
of the same quantity.

The whole shortlist pass was then rerun on PubMed, all 36 candidates, and paired
against the delivered run. The
delivered Europe PMC pass retrieved 508 records, kept 26 of them, a verifier pass
rate of **5.1%**, and lost two retrieval rounds outright. The PubMed arm
retrieved 495 records, kept 102, a pass rate of **20.6%**, and lost none. The
verdicts move with the citations: Europe PMC gave 3 strong, 4 plausible, 3 weak
and 26 insufficient, and PubMed gave 4, 11, 2 and 19.

So the headline figure, **26 of 36 candidates with essentially no published
evidence, becomes 19 of 36** on the other retrieval path. The two arms pulled
back the same volume of records, 495 against 508, within 3%, so the difference is
not coverage of the literature. It is the fraction of retrieved records that
clears the same verification rule, and that fraction differs fourfold with
identical verification code on both sides. The delivered 3 / 7 / 26 stays as the
frozen result, because it is the arm with a full dossier, a recorded journal and
a named index behind every citation, and the 19 sits beside it as a robustness
arm. What the pair measures is this project's own instrument, not a better hit
rate.

Eleven of the 36 verdicts moved and every one of them moved upward, each tracking
a rise in its own citation count. That pattern is worth separating from judge
variance, measured the night before on the full 54-drug panel, where labels move
in both directions and concentrate at plausible, the middle of the scale.
Citation counts come out of deterministic retrieval followed by deterministic
verification and are not subject to the judge at all. Monotone movement across
eleven candidates, each with more verified sources behind it, is what added
evidence looks like and not what noise looks like.

The group pattern holds, but not every individual move survives inspection, and
the reason is worth more than the arm itself. **A drug that doubles as a
laboratory reagent is systematically overcounted by keyword verification.**
Dipyridamole, one of the eleven, is a standard nucleoside-transport inhibitor
used as a tool compound, so any paper that uses it as a reagent in a lung cell
line names the drug and a lung term in the same abstract and passes a rule that
only asks whether both appear. Resolving its citation titles turned up one about
chlorogenic acid in A549 cells, which almost certainly mentions dipyridamole only
in passing, so that upward move is probably an artifact. Bazedoxifene, the other
mover whose titles were checked, holds up: the drug is in the title of two of its
five citations, in the right disease. A cheap mitigation exists and is stated
here rather than implemented on the last evening, which is to prefer citations
that name the drug in the **title**; that filter would have caught dipyridamole.
Whether reagent mentions also contribute to the pass-rate gap, on the reasoning
that fuller abstracts give them more chances to land, is a **hypothesis and not a
measured cause**.

One thing is left open rather than guessed at. Why the pass rate differs
fourfold on equal retrieval volume, with the same verification function running
on both sides, is **not established**. The leading suspect is result order rather
than index membership: `search_pubmed` calls `esearch` with no `sort` parameter,
so PubMed returns its own default ordering, while Europe PMC returns results
ranked by relevance. If that is the cause then the two arms differ in which eight
records reach the verifier as well as in which corpus they were drawn from, and
they were never a clean comparison of two corpora.

The other consequence is stated rather than smoothed over. A verdict that depends
on which eight records an engine returns first is weaker evidence than it looks,
which is the same conclusion the judge-variance measurement reached from the
other end: the citations are the deliverable and the label is an annotation on
them.

Both arms are committed: `results/FINAL_evidence_pubmed.json` and
`results/FINAL_dossier_pubmed.md` beside the delivered pair, with a per-candidate
table in `results/pubmed_arm_table.md`. Every number in this section comes back
out of them with `python3 scripts/31_pubmed_arm.py`, which needs no network, no
key and no third-party package.

Having both arms on one index finally made a clean test of `--use-targets`
possible, and it is written up in full in
[docs/results.md](docs/results.md#the-same-36-candidates-run-again-with---use-targets).
Both sides ran on PubMed, pinned, sharing one retrieval cache, and neither lost a
retrieval round. Verified citations go 102 to 140 while **citations naming the
compound stay at exactly 102**, so the entire gain is 38 target-level sources.
Six verdicts moved upward and the tally is the wrong thing to quote: vorinostat
moved on the same eight citations before and after, which is the judge reading
identical evidence differently; three more moved with no drug-naming citation at
all, on receptors with no established role in lung adenocarcinoma. One upgrade
holds, paricalcitol, zero citations to seven with two naming the drug and a
target that has real lung cancer literature. **One convincing gain and four
resting on target inference**, rather than six. Neither candidate this project
puts forward moved, and bazedoxifene gained no target-level source at all,
because the Hub annotates it as the oestrogen receptors while its case rests on
gp130. A target-driven method can only look where the annotation points, and a
repurposing hypothesis is interesting exactly when it rests on an activity the
annotation does not record.

The index is selectable with `--index`, and **every committed evaluation number in this repository was
produced on Europe PMC**, so `--index europepmc` is what reproduces them. The
full per-arm table is in
[docs/results.md](docs/results.md#the-same-36-candidates-run-again-on-pubmed).

### How the agent was tested, and why the loop was kept

This is the part of the project that answers the class, so it is worth being
exact about what was measured and what it showed.

The loop is a ReAct cycle with explicit state. The model reasons about what to
search for, a tool acts, the result comes back as an observation, and the model
decides whether that is enough or whether to search again. What makes it
testable and not decorative is that the state is explicit and every citation
passes a deterministic check before it can be used. The agent layer is
orchestration and not deep learning; the model-level contribution of this
project is the benchmark against measured Tahoe responses, and the agent is
judged on its own terms.

The evaluation uses a fixed panel of 54 drugs with labels decided before
anything ran: 24 with an approved NSCLC indication as positives, and two decoy
strata of 15 each. Splitting the decoys is the design point. One stratum is
approved oncology drugs with no lung indication, the other is non-oncology
medicine, and reporting them separately is what distinguishes an agent that
reads evidence from one that has merely learned to spot the word cancer. Against
that panel the loop was compared with a single pass over the same literature,
both reading an identical retrieval cache so neither is handed a cheaper search.

**The loop does not beat the single pass, and the repository says so.** Pooled
AUROC is 0.933 for the single pass against 0.903 for the loop, and the loop is
behind on both strata separately, 0.908 against 0.897 on approved oncology and
0.958 against 0.908 on non-oncology, at 2.44 retrieval rounds per drug against
1.00. The pooled figure flatters both arms and should not be quoted alone: 10 of
the 30 decoys have no verified citation at all, so the deterministic verifier
decides them with no model involvement, and no positive gets that free win. Over
the 44 drugs the model actually judged, the single pass scores 0.900. The arms
disagree on only 3 of 54 drugs and every disagreement runs the same way, the
loop rating two decoys higher and one positive lower, which is a mechanism
and not noise: more searching surfaces marginal literature, and marginal
literature lifts decoys.

So the loop was still chosen for the shortlist, deliberately, and the reason is
that the evaluation and the shortlist are different jobs. The evaluation
measures classification, where extra searching hurts because for most drugs thin
evidence is the right answer. The shortlist needs recall: for a candidate nobody
has studied, the cost of missing the one real paper is much higher than the cost
of reading three more. The loop's measured weakness is confidence, not
searching, it finds the right papers and then overstates the label, which is
exactly why the dossier of citations is the deliverable and the verdict is an
annotation on it.

The most useful thing the evaluation produced is a limitation of the panel
itself: an AUROC against approval status cannot score a repurposing
hypothesis. The
positives are approved NSCLC drugs, so their abstracts are the clinical
literature, which makes this a positive control on published knowledge rather
than a test of discovery. And the labels are wrong in the interesting direction:
loratadine counts as a decoy because it is sold as an antihistamine, while the
literature holds two independent mechanisms for it in lung cancer with in vivo
and xenograft data. The agent called it strongly supported, which scores as an
error and reads as a correct answer. A perfect score against this panel would
therefore be the suspicious result, not the good one, and that is the honest
ceiling on what any benchmark of this shape can tell you.

Two further measurements, because an agent that cannot be checked is not a
method. Across more than a hundred assessments in both arms, not one citation
was fabricated; what looks at first like a hallucination rate is a citation drop
rate, on-topic search results that failed verification, and the two are reported
separately for that reason. And asked the same question three times on
byte-identical evidence, the verdict is identical for 86% of the 36 drugs that
reached the model. Four of the five movers rest on thin evidence at a mid-scale
verdict and the fifth, bortezomib, at the bottom of the scale; none of them is
an approved lung drug. Reproducible where the evidence is good, shaky exactly where
a careful reader would also hesitate.

### What is in the repository

The code is a Python package, `cellgemma_screen/`, holding the parts that are
worth testing on their own: prompt construction, scoring, the candidate
selection, chemical identity, and the evidence agent with its literature
retrieval. Around it, `scripts/` are the runnable steps, numbered roughly in the
order they execute, from building the library and the disease signature through
the screen itself to the measurement scripts that ask whether any of it means
anything. `tests/` holds eight suites that run with no GPU and no API key.
Committed results live in `results/`, with `results/README.md` recording which
run produced each table, and every figure in `docs/` is generated by a script
and not drawn. The case for the two candidates the project puts forward, written
with the argument against each of them at full strength, is
[docs/candidate_case.md](docs/candidate_case.md). The full file-by-file listing,
with what each one needs in order to run, is in
[docs/method.md](docs/method.md#layout).

### What this does not establish

Seven limits are worth having in mind before reading any of it. The screen is
KRAS-driven lung adenocarcinoma specifically, not lung adenocarcinoma, because the
ground-truth dataset contains no EGFR-mutant lung line. The genotype result is
confounded by TP53, which is wild type in A549 and mutated in every G12C lung
line available, which is exactly why the trametinib control is there. The
control cells the model is shown are the deepest-sequenced fraction of the
culture and not a random sample of it, forced by the prompt format. A
transcriptional prediction says nothing about pharmacokinetics, toxicity or
achievable dose, so the clinical dose gate can only rule candidates out and
never in. Checking candidates against published literature is biased toward
well-studied drugs, which are also the ones most likely to sit in the model's
training corpora. And cells in a dish are not tumours, so applying any of this
to a signature built from patient tissue is extrapolation however carefully it
is dressed. Last, every target-driven step here can only look where the curated
annotation points, which is a problem because a repurposing hypothesis is
interesting exactly when it rests on an activity the annotation does not record:
the Repurposing Hub lists bazedoxifene's targets as the oestrogen receptors, so
the pathway coherence score read oestrogen pathways and the target-level search
returned nothing, while the case for the drug rests on gp130. Each of these is stated at greater length in
[docs/method.md](docs/method.md#limitations-stated-up-front).

## 4. Running it

Four tiers, cheapest first. **Tier 0 works from a clone in under a minute with
no GPU, no data download, no API key and no third-party package** -- it is pure
standard-library Python -- and it recomputes the benchmark headline from the
committed per-compound table and redraws its figure from exactly those values.
The other committed tables can be read the same way, by hand or with pandas. Each tier after that buys something the one before it cannot do.

### Tier 0: check the results from a clone, in a minute

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing

# 1. Recompute every benchmark number from the committed per-compound table.
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> N=372  DIRECTION=0.887  AUROC=0.891  SPEARMAN=0.533  TOP100=0.910
#      MEDIAN_MARGIN=0.251  FAIL_COUNT=50  WORST=-0.546
#   The script prints one KEY=VALUE per line, seventeen of them, so that the
#   next command can eval them; the eight above are the ones quoted at the top
#   of this file. Nothing is typed in: they are computed from the 372 rows
#   beside them.

# 2. Redraw the benchmark figure from exactly those values.
eval "$(python3 scripts/25_summarise.py \
          --benchmark results/benchmark_vs_tahoe.csv \
          --majority  results/majority_baseline.csv)"
python3 scripts/make_benchmark_figure.py \
    --n "$N" --n-available "$N" --direction "$DIRECTION" \
    --direction-chance "$CHANCE" --direction-majority "$MAJORITY" \
    --majority-n "$N" --median-margin "$MEDIAN_MARGIN" --auroc "$AUROC" \
    --spearman "$SPEARMAN" --top100 "$TOP100" --beat-majority "$BEAT_MAJORITY" \
    --fail-count "$FAIL_COUNT" --worst "$WORST" \
    --magnitude-quartiles "$MAG_QUARTILES" --magnitude-margins "$MAG_MARGINS" \
    --magnitude-r-direction "$MAG_R_DIRECTION" --magnitude-r-gene "$MAG_R_GENE" \
    --magnitude-n "$N" --as-of '16 Dec 2026'   # the date of the measurement,
#                                              not of the rerun
#   -> wrote docs/benchmark_results.svg
#   --n-available is how many compounds have USABLE ground truth, which is 372,
#   not the 376 the arm ran. The four without it are erdafitinib, pemigatinib,
#   SBI-0640756 and encorafenib, named here and in docs/results.md so that the
#   gap between 376 and 372 is accounted for and not silently rounded away.
#   Passing 376 here produces a caption saying the arm is still filling.

# 3. Redraw the explainer figures, which take no numbers at all.
python3 scripts/make_concept_figures.py
```

`results/README.md` says what each committed table is and which run produced
it. Everything in `results/` is one generation -- the complete benchmark arm --
because quoting two generations side by side is how a figure ends up
contradicting a number.

### Tier 1: run the tests and the pipeline validation

```bash
python3 -m pip install numpy pandas scipy rdkit langgraph   # all Tier 1 needs
# requirements.txt lists these and the later tiers' packages, grouped by tier,
# with what each one is for. Tier 2 below needs more than this line installs.
for t in tests/test_*.py; do python3 "$t"; done
```

Eight suites, all CPU, no network and no API key: the scoring path, the agent
graph with the network and the model stubbed out, compound identity across
sources, the L1000 baseline metrics, the Tahoe benchmark metrics, the
recomputed pseudobulk contrast, the selector's guarantee that it cannot
degenerate into top-N, and the scorer run end to end over a fixture whose
answers are known. `scripts/make_validation_figure.py` draws its figure
from `tests/test_pipeline.py`'s own numbers, so that figure cannot drift from
what the test asserts.

### Tier 2: rebuild the inputs, or run the evidence agent

Install the rest of the dependencies first, because Tier 1's five packages are
not enough from here on: `pip install -r requirements.txt` takes every tier at
once, and `requirements.txt` says which group each package belongs to if you
would rather install only what a given command needs.

Rebuilding the library and the signature needs the network but no GPU:

```bash
python3 scripts/02a_fetch_approved.py          # ChEMBL approved small molecules
python3 scripts/02_build_library.py            # desalt, InChIKey-dedup, tier A/B/C
python3 scripts/06_build_signature.py          # TCGA-LUAD tumour vs normal
python3 scripts/02b_repurposing_hub_library.py  # curated MoA and target
```

The evidence agent needs an Anthropic API key in the environment. It is the one
step that costs money. **Measured in a rehearsal on 16 December: 130-160
seconds per candidate, so budget about ninety minutes for 36**, not the ten minutes a
per-call estimate suggests. A warm retrieval cache barely helps, because the
loop writes a new query each round and a new query is a cache miss by
construction -- the cache makes the two evaluation arms comparable, it is not a
speed-up.

```bash
python3 scripts/29_pmc_health.py                                   # check first, costs nothing
python3 scripts/05_evidence.py --panel assets/evidence_panel.csv   # the evaluation
# results/candidates.csv is written by 22_select_candidates.py (Tier 3) and is
# not committed. From a clone, point this at the frozen snapshot instead:
#   --candidates results/FINAL_candidates.csv
python3 scripts/05_evidence.py --candidates results/candidates.csv \
    --arm graph --use-targets --index europepmc \
    --out results/evidence.json --dossier results/dossier.md
```

Check the literature service before starting, because the hour is wasted if it
is down. `scripts/29_pmc_health.py` sends four queries whose literature
runs to thousands of papers, plus one control query that must come back empty,
and prints a verdict in words: start, start-degraded, or wait and recheck. No
model calls, so it is free and can be rerun while waiting. The shortlist pass
runs the same check itself and prints the verdict, **as a warning and never a
hard stop** -- a degraded service is still worth running against, because a
failed candidate becomes an `ERROR` row and the rerun pays only for those.

The control query is the part that matters. Three different situations look
identical if you only count records: the service is down, the service answered
and the literature genuinely holds nothing, and the service answers everything
with an empty result set. Only the second is a finding. The third is the
dangerous one, because searches "succeed" with nothing in them and a real
candidate is written up as unstudied -- so the probes assert a floor and the
control asserts a zero, and the script reports the three as three different
things.

A healthy line is `ok`, a full record count, and a latency in single-digit
seconds; the healthy verdict reads `VERDICT: START. Europe PMC is answering,
the records are there, and the control query is correctly empty.` **No single
run on the evening of 16 December was clean enough to paste as that
reference.** This is a real run from that evening, verbatim:

```
  ok  osimertinib          8/8 records (>=5 expected)  0.9s
  ok  docetaxel            8/8 records (>=5 expected)  0.9s
  FAIL venetoclax           ReadTimeout: ... (read timeout=30.0)  30.6s
  ok  EGFR target query    8/8 records (>=5 expected)  6.4s
  ok  nonexistent compound 0 records (0 expected)  6.5s

  reached 3/4, 0 returned 5xx, 1 failed another way
  latency median 0.9s, max 6.4s

VERDICT: START, DEGRADED. Everything that answered answered properly, but not
everything answered.
```

That is the state to expect, and it is a go. **Four runs within twenty minutes
gave four different answers**: all four probes full; three of four timing out
while one answered in 15s; nothing reachable at all; then the run above. The
service is not simply up or down, which is the whole reason to look before
committing an hour to it -- and the reason the check is a warning in the
pipeline and not a gate.

`api.anthropic.com` is blocked from the UCSF cluster's proxy, so this runs on a
laptop, never on a compute node.

Expect to run this pass twice. Europe PMC was intermittently returning 503
on 16 December -- whole stretches of queries failing, not isolated requests --
and one of three rehearsal candidates was lost to it. That is what the journal,
the `ERROR` rows and the retry-on-resume exist for: the second run costs only
the candidates that failed. Budget the time for two passes instead of
discovering it at the end of the first.

**The two commands are deliberately different configurations, and the dossiers
say so.** The command above shows the shortlist pass with `--use-targets`;
**the delivered dossier was produced without it** (see the shortlist results
above, where both arms are compared), and **the evaluation never uses it, so
every AUROC in this README was measured without it.** The reason is
the measurement above: without targets the verifier rejects most of what rounds
2 and 3 were sent to find, so a shortlist built that way would be missing real
literature about real targets. The reason it is not simply switched on
everywhere is that the committed AUROCs and the arm comparison were produced
with the strict rule, and the evaluation panel has no target column to supply
anyway -- changing the default would leave the committed results no longer
matching the code that produced them. So it is a flag, off by default, and
`scripts/05_evidence.py` refuses `--use-targets` on a table with no `target`
column instead of silently running without it.

What a reader has to keep in mind when reading a dossier produced that way:
**a paper that names only the target is not evidence about the compound.** The
dossier heads the two groups separately, names the symbol that kept each
target-level source, and says so outright when *every* source for a candidate
is target-level -- in that case the mechanism is an inference from the target
and not an observation about the drug. The model is told the same thing in
the prompt, beside each such citation, because otherwise it will write "drug X
does Y [3]" from a paper that never mentions drug X.

Gene symbols are matched on word boundaries, and symbols of four characters or
fewer case-sensitively. This is not fussiness: a plain substring test rescues
`MET` from *metastasis* and `ACE` from *surface*, and it inflated the measured
gain by about a tenth before it was fixed. `tests/test_agent.py` pins it, along
with targets-off reproducing the previous behaviour exactly.

Interrupting and rerunning is safe. Each candidate is journalled to
`results/evidence.jsonl` as it finishes and a rerun skips the candidates that
produced an assessment, so an interruption costs the candidate in flight rather
than the run. A candidate whose row is `ERROR` or `REFUSED` is **not** treated
as done and is retried, and only the last row per drug is read back, so a
retried candidate appears once. Counting a failure as finished was a real bug
here: with one `ERROR` row in the journal the pass reported "3 of 3 already
done, 0 to go" and the only way to retry the failed candidate was to delete the
journal and pay for all 24 again.

There is a third state between finished and failed, and it used to be invisible.
A candidate can hold a real verdict while one of its retrieval rounds failed
outright -- the dossier says so in bold for exactly those rows and asks for a
rerun -- and the resume counted them done, so the rerun someone starts *for
those rows* reported "17 already done, 0 to go" and spent nothing. They are now
named on every resume, with their count, and `--retry-incomplete` redoes them.
It is off by default because each one costs a model call, and a flag that
quietly multiplies the bill is the worse failure. The rule lives in
`resolve_journal()` instead of inside `main()` so `tests/test_agent.py` can
assert it; all three of these regressions were silent, and two of them read as
reassurance.

A candidate whose call fails -- a refusal, a Europe PMC outage, an unparseable
reply -- is recorded with verdict `ERROR` and **excluded from every metric**,
because scoring a failed search as "no evidence found" would turn an outage
into a finding. The model is pinned to `claude-opus-5`: `claude-opus-5-5`
refuses on thin retrieved literature, which is what an under-studied
repurposing candidate looks like, so its refusals land on exactly the compounds
this pass exists to examine.

### Tier 3: run the screen itself (GPU, and then a cluster)

The GPU is needed **once**. Everything downstream reads the cached rankings.

```bash
python3 scripts/00_check_tahoe_lines.py          # is a usable cell line in Tahoe at all?
SCRATCH=/path bash slurm/stage_assets.sh         # from a login node: compute nodes have no internet
sbatch slurm/calibrate.sbatch                    # measure real throughput on 10 compounds
sbatch slurm/screen.sbatch                       # resumable: re-running picks up where it stopped
```

Then freeze the numbers from the cache the screen wrote:

```bash
bash scripts/freeze.sh --dry-run    # check every input, change nothing
bash scripts/freeze.sh              # rescore, reselect, redraw, rewrite
```

`freeze.sh` needs the cache and refuses to start without it, naming each
missing path and what writes it -- so it is a Tier 3 command, not a first
command to try from a clone. It is CPU only, finishes in under a minute, and can
be rerun whenever more shards finish. Paths are overridable with `RUN_DIR`,
`BENCH_DIR`, `SIGNATURE`, `LIBRARY`, `DISCOVERY_LIBRARY`, `RESULTS`,
`N_CANDIDATES`.

**`LIBRARY` and `DISCOVERY_LIBRARY` are different tables and the distinction
matters.** `LIBRARY` is the annotation table (`moa`, `target`, `control_role`)
and the screen never reads it; `DISCOVERY_LIBRARY` is the library the screen
actually ran, and its row count is the denominator of every "screened N of M"
sentence in the candidate table. `freeze.sh` derives that count from the file
and warns if it cannot find it, because defaulting to the annotation table's
size made a 45%-complete screen report itself as 19%.

On what has and has not been exercised: `freeze.sh` and
`22_select_candidates.py` have been run end to end only against a *synthetic*
run cache built for the purpose -- six steps, 24 candidates, every figure and
`RESULTS.md` written -- which is how two real bugs in `08_manifest.py` were
found. Neither has ever run against the real cluster cache, because that cache
is on the cluster. Only the evidence pass has been rehearsed on real data.

Two deliberate properties, both of which exist because of a failure that
actually happened:

- **It checks every input before writing anything.** A freeze that dies halfway
  leaves a half-regenerated `results/`, which at a deadline is worse than one
  that refuses to start. The preflight also checks `tests/test_pipeline.py`,
  because the selectivity figure is generated from that test's numbers and a
  late failure there would come after the result tables had been rewritten.
- **Nobody types a number, where the table is committed.** Figure scripts take
  their values as arguments, and `25_summarise.py` computes the benchmark ones
  from the result tables and emits them as shell variables, so the figure cannot
  drift from the run. Two figures, the genotype and reproducibility panels, take
  values from analyses whose tables stayed on the cluster, so there the argument
  is typed and the script's docstring records where it came from.

### Notes for anyone working on this tree

A handful of things that would cost someone else an evening, kept because they
generalise beyond this repository. The practices this repository was built to
follow, with their sources, are collected separately in
[docs/publishing-checklist.md](docs/publishing-checklist.md).

**A score that is quietly zero is worse than one that crashes.** The coherence
input carried 40% of the selection weight and returned 0.0000 for every
compound, first because no gene sets were ever supplied and then, once they were,
because the ranking's direction was carried by position while the reader looked
for a `-` prefix. Neither failure raised anything. The habit that catches this is
to check that each input to a score actually *varies* across the rows before
trusting the weighting, which costs one line and would have caught both.

**Pathway gene sets, if you add them.** The sets used here are Reactome release
98, `ReactomePathways.gmt`, 2,874 sets keyed on HGNC symbols, taken from
`reactome.org/download/current/` on 17 December 2026 and openly licensed, so the
file can be committed. That URL serves a **ZIP, not a GMT**: the download begins
with `PK` and has to be unzipped, which is an easy way to commit 300 KB of binary
and then wonder why no pathway ever loads. KEGG through Enrichr is reachable and
was rejected rather than used, because its licence makes redistribution inside a
public repository a problem.

**Say what differed between the two sides before quoting a comparison.** This
caught three near-misses in one day, all the same shape: a hits table sorted by
a selectivity column missing for 88% of its rows; a two-up, two-down verdict
tally between the two evidence arms where one arm had lost 28 retrieval rounds
and the other 2; and a plan to rerun part of a dossier against a second
literature index while the rest came from the first. Each looked like a result
and each had two sides that did not run under the same conditions. The rule this
repository now follows is to state what else differed beside the thing being
tested, next to the number, or not to quote the number. The targets-on
comparison in [`docs/results.md`](docs/results.md) was rerun for that reason,
with both arms on one index and no failed rounds on either side, and its headline
is one convincing gain rather than the six-upgrade tally the raw count supports.

**A failure that does not look like one is the expensive kind.** Europe PMC
answers a degraded request with records whose abstracts are empty and not
with an error, so citation verification silently gets stricter exactly when the
service is unwell, and a well-studied compound comes back looking unstudied.
That is why `scripts/29_pmc_health.py` asserts a floor on four queries with
thousands of papers behind them and a zero on one nonsense query: counting
records cannot tell an outage from a literature that genuinely holds nothing,
and only the second of those is a finding.

**A row that failed is not a row that is finished.** Anything with a resume has
to decide what counts as done, and counting an error as done makes a transient
failure permanent: the flakiness of a service quietly decides which compounds
are in the measurement. Here a candidate whose retrieval failed is retried, a
candidate whose verdict rests on a search that partly failed is named and can be
retried with a flag, and only the last journalled row per candidate is read
back. The same question applies to every checkpoint: the screen writes each
compound to `<drug>.jsonl.partial` and renames, so a half-written file never
looks complete to a requeued job, and the retrieval cache stores through a
`.tmp` and replaces.

A number nobody types cannot drift, and a count that is filtered before it is
written is invisible downstream. The screened fraction in every candidate row
is derived from the library file instead of passed as an argument, and the
scorer records how many compounds it was given on every row it keeps, because
it drops the unrankable ones before writing and a reader of that table would
otherwise have no way to know anything was excluded.

Three casing conventions for drug names are live at once across these
sources: the screen writes `PEMIGATINIB`, the Repurposing Hub writes
`abacavir`, the scored benchmark tables write `Adagrasib`. Every drug-name join
goes through one key function and every gene-symbol comparison through another,
deliberately opposite, because lowercasing a short gene symbol turns it into an
English word and `MET` then matches *metastasis*. A join that matches nothing
at all is a hard error that prints a sample of names from each side: partial
annotation is normal, total failure is a bug, and a pipeline that is orderly and
wrong is worse than one that crashes.

A shell that waits on `pgrep -f "05_evidence.py"` waits on itself, because
the pattern matches the waiting command's own command line, so `until ! pgrep -f
...` never goes false. Wait on a recorded PID, or on a pattern the waiter cannot
satisfy.

- **Regenerated SVGs always look modified.** Files written here get a C2PA
  provenance manifest appended and it differs on every write, so an identical
  figure is byte-different. Compare the markup, not the file hash, and do not
  commit a figure whose only change is that trailing `<metadata>` blob.
- **`assets/preamble.txt` is the model card's prompt preamble, verified word for
  word** (309 bytes). `cellgemma_screen/prompts.py` refuses a full library run
  if that file is replaced by something carrying an `# UNVERIFIED:` banner,
  because a wrong preamble does not raise an error, it silently degrades every
  generation in the screen, and you would not find out until the controls came
  back flat after a night of GPU time.
- **Stage explicit paths, never `git add -A`.** Several sessions wrote to
  this checkout at once; a blanket add sweeps another session's in-flight files
  into the commit.

## Future work

This project produces hypotheses. The shortlist is 36 compounds that a cheap
computational screen says are worth a look, with the literature on each one
gathered and checked, and nothing in it has been tested in a dish by this
project. So the first item is not on this list because it is not computational:
somebody has to dose cells with selinexor and the rest, in a KRAS-mutant lung
line, and measure what happens. Everything below is what would make that
experiment better chosen, or what would tell us sooner that it is pointless.

1. **Finish the screen.** 1,000 of the 2,201 compounds have been screened, of
   which 418 could be ranked. The
   array resumes compound by compound and skips what already exists, so this
   costs GPU hours and no new code, but nothing in this repository bounds when
   it completes, and the shortlist is built from a prefix of a shuffled library
   until it does. A 2,201-compound screen would also let the shortlist be larger
   than what one literature pass costs to run.
2. **Rerun the two candidates whose searches lost rounds**, fexofenadine and
   erlotinib, the two the delivered dossier flags in bold. Europe PMC was
   degraded during the final pass, and a candidate can hold a real verdict while
   one of its retrieval rounds failed outright. Those rows are named on every
   resume and `--retry-incomplete` redoes them. With the PubMed fallback in
   place, one index being down no longer stops the pass, but a rerun served by
   PubMed while the other 34 candidates came from Europe PMC makes the dossier
   mixed in provenance. Each citation records its index, so the mixture is at
   least nameable; treating PubMed as a robustness check instead means running
   all 36 through it, not two.
3. **Dose the comparison properly, or say it cannot be.** A549 in L1000 is 4 to
   10 µM; this screen runs at 0.5 µM because that is a concentration Tahoe
   profiled. The comparison is matched on cell line and signature but not on
   dose. Scoring CellGemma at 5 µM as well would separate a dose artefact from a
   model failure.
4. **A second benchmark cell line.** Every benchmark compound here is scored in
   A549, which is KRAS G12S, and only the genotype arm goes wider.
   Repeating the benchmark in a G12C line would show whether the agreement is a
   property of the model or of one unusually well-profiled line.
5. **The three fixes this repository documents and does not apply.** The panel
   arm of the scorer propagates non-finite draws where the target arm drops
   them, which is why selectivity is missing for 88% of the screen;
   `sign_consistency` is never written, so the stability term measures spread
   alone; and the agent stops on a model judgement when the better rule is
   measurable, stop when a round adds no verified citation. Each is written up
   with its measurement in `FINDINGS.md`. The first two reorder tables that
   results already quote, and the third changes the arm the evaluation was run
   on, so applying them belongs to a version that regenerates everything.
6. **Match compounds on structure, not on name.** Library and catalogue coverage
   are matched on compound name, so the same molecule under two names reads as
   uncovered. Matching on the parent InChIKey would move the coverage figure in
   whichever direction is true. Two training-set gaps, SciPlex 3 and EmeraldBay,
   are also still unsubtracted, which is why the unseen count is quoted as an
   upper bound.

### External validation against real-world outcomes

Everything in this repository is mechanism-based and in silico. A predicted
transcriptional response in a cell line is a hypothesis about what a drug does
to a pathway; it is not an effect in a person, and no amount of agreement with
Tahoe's measured profiles turns it into one. The literature pass does not close
that gap either -- it checks whether a mechanism has been described, which is
coherence, not evidence of benefit.

Outcome-based repurposing sits at the other end of the same problem. Electronic
health records and claims data hold the drug exposures and the cancer outcomes
of large populations, so the evidence is already in humans, at real doses, over
real follow-up. That is why metformin became a cancer-repurposing candidate:
somebody noticed a difference in the outcomes of diabetic patients who were
taking it, and not by predicting it from a mechanism. The weakness of that
design is the mirror image of this one. Relevance is not in question;
confounding is everything -- people who take a drug differ from people who do
not, in their comorbidities, their access to care and their reasons for being
prescribed it, and the whole difficulty of the design is separating a drug
effect from the reason it was prescribed.

The two approaches are sequential, not competing. Mechanism-based
screening is cheap enough to run across every approved drug, including the ones
nobody has taken in a pattern that would ever show up in an outcomes database
-- a drug given briefly, or to a population that does not overlap with lung
adenocarcinoma, produces no signal to notice. Outcome-based evidence cannot
generate those hypotheses but can confirm or kill them before anyone funds a
trial. So the concrete next step, for any shortlist candidate that is widely
prescribed for something else, is to ask whether people taking it have
different lung adenocarcinoma incidence or survival, as a new-user active
comparator design with the usual immortal-time and indication controls.

It is not attempted here, and the reasons are not scheduling. It needs
credentialed access to a clinical data warehouse with linked prescribing and
oncology outcomes, which this project does not have. The design is a serious
epidemiological undertaking -- cohort definition, exposure windows, comparator
choice, sensitivity analyses for unmeasured confounding, and not a script
to be added to `scripts/`. And a careless version is worse than none, because
an uncontrolled association would read as external validation while being an
artefact of who gets prescribed what. It belongs in this list as the thing that
would most change what the shortlist means, and as something that would take a
collaborator with that data and that training.


## Citations and licences

The code in this repository is released under the **MIT licence**, in
[LICENSE](LICENSE), and [CITATION.cff](CITATION.cff) says how to cite it. Every
third-party licence below was checked against the model card, dataset page or
licence page itself on 16 Dec 2026, not written from memory. Where a source
states the citation it wants, that is the one given here.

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
it carries the model's Apache 2.0 licence and is not this project's text.

### The data

| Source | Used for | Licence | Cite |
|---|---|---|---|
| Tahoe-100M | ground truth for the benchmark, the genotype arms and the control cells | **CC0 1.0** (public domain dedication) | Zhang, J., Ubas, A. A., de Borja, R., Svensson, V., Thomas, N., Thakar, N., Lai, I., Winters, A., Khan, U., Jones, M. G., et al. *Tahoe-100M: A Giga-Scale Single-Cell Perturbation Atlas for Context-Dependent Gene Function and Cellular Modeling.* bioRxiv, 2025. doi:10.1101/2025.02.20.639398 |
| LINCS L1000 / Connectivity Map | the classical reversal baseline and the cross-platform agreement check | open for research use | Subramanian, A., Narayan, R., Corsello, S. M., et al. *A Next Generation Connectivity Map: L1000 Platform and the First 1,000,000 Profiles.* Cell 171(6):1437-1452.e17 (2017). doi:10.1016/j.cell.2017.10.049 |
| Broad Drug Repurposing Hub | curated mechanism-of-action and target annotations, which the selector round-robins over | **CC BY 4.0** for the compound metadata; research use only, no commercial repackaging | Corsello, S. M., Bittker, J. A., Liu, Z., Gould, J., McCarren, P., Hirschman, J. E., Johnston, S. E., Vrcic, A., Wong, B., Khan, M., Asiedu, J., Narayan, R., Mader, C. C., Subramanian, A., and Golub, T. R. *The Drug Repurposing Hub: a next-generation drug library and information resource.* Nature Medicine 23:405-408 (2017). doi:10.1038/nm.4306 |
| TCGA-LUAD | the disease signature (tumour vs normal), via UCSC Xena | open access tier, no use restriction stated | Acknowledgement rather than a citation -- see below |
| ChEMBL | the 2,201-compound approved-drug library | **CC BY-SA 3.0** | Zdrazil, B., Felix, E., Hunter, F., et al. *The ChEMBL Database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods.* Nucleic Acids Research 52(D1):D1180-D1192 (2024). doi:10.1093/nar/gkad1004 |
| Europe PMC | the literature the evidence agent retrieves and verifies | open REST API, no key, **10 requests/second** | Europe PMC Consortium. *Europe PMC: a full-text literature database for the life sciences and platform for innovation.* Nucleic Acids Research 43(D1):D1042-D1048 (2015). doi:10.1093/nar/gku1061 |
| NCBI E-utilities (PubMed) | the default literature index since the outage, and the one that served 25 of the 26 delivered citations' URLs | public API, no key required below 3 requests/second, identified by a `tool` parameter; NCBI asks that bulk users register a tool name and email, and this project sends only a tool name | Sayers EW et al. *Database resources of the National Center for Biotechnology Information.* Nucleic Acids Research 50(D1):D20-D26 (2022). doi:10.1093/nar/gkab1112 |

TCGA asks for an acknowledgement rather than a citation, in these words:

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.

### Conditions beyond citation that a public repository has to respect

Three, and this repository already satisfies all three. They are written down
because the first one is easy to break later.

1. **ChEMBL is share-alike (CC BY-SA 3.0).** A redistributed adaptation of
   ChEMBL data has to carry the same licence. No library file is redistributed:
   `.gitignore` excludes `data/`, and `02a_fetch_approved.py` fetches the
   library at run time. One committed file does carry derived values, and it is
   labelled accordingly: `results/FINAL_candidates.csv`, the frozen shortlist,
   whose `skeleton` column is computed from the ChEMBL structure. That file is
   **redistributed under CC BY-SA 3.0**, stated in
   [`results/README.md`](results/README.md), and the condition travels with it
   to anyone who adapts it further.
2. **The Repurposing Hub annotations may not be repackaged for commercial
   purposes.** `02b_repurposing_hub_library.py` fetches them at run time and no
   Hub table is committed. The same 36 shortlist rows carry two Hub-derived
   columns, `moa` and `target`, which is attribution under CC BY 4.0 and well
   short of repackaging the catalogue.
3. **Europe PMC allows 10 requests per second.** `cellgemma_screen/evidence.py`
   is far below that -- it is one query at a time behind an LLM call -- but a
   parallel version of the agent would need a limiter.

Everything else committed is this project's own code and output, the Apache 2.0
preamble above, or `assets/evidence_panel.csv`, a hand-built list of drug names
and approved indications written for this project.
