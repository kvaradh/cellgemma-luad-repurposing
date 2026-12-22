# CellGemma LUAD repurposing screen: the full write-up

This is the long form of the project. The front page, [README.md](../README.md),
is the one-page version; everything here expands it, and the section numbering is
the same. Author: **Kavin Varadharajulu** (sole author).

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served: about one in eight non-squamous lung cancers carries the G12C mutation,
which puts a cysteine at position 12 of the KRAS protein, the two approved drugs
against it help fewer than half of the patients who take them, and no targeted
treatment exists for any other KRAS mutation. A drug already approved for
something else would be a far cheaper answer than a new molecule, having cleared
safety testing in humans. Finding one usually means signature reversal: looking
for a drug whose effect on gene activity runs opposite to the disease's. The
catch is that scoring a drug that way requires somebody to have treated cells
with it and sequenced them, and 806 of the 2,201 approved drugs in this project's
library appear nowhere in LINCS, the largest public catalogue of measured drug
responses.

This project asks whether a model can fill that gap.
[CellGemma](https://huggingface.co/google/cellgemma-e4b), released on 1 December
2026, predicts how cells will respond to a compound from its chemical structure,
so it can score a drug nobody has measured. The question is whether the
predictions are good enough to decide what to put in a dish.

Four things came out of it, all measured against Tahoe-100M, a very large
collection of real experiments in which cells were treated with drugs and
sequenced. The predictions beat a predictor that never looks at which drug was
applied, but only by a median of 0.051 on a 0 to 1 scale, and they lose to it
outright on a third of compounds. They do track which KRAS mutation a cell line
carries, meaning which immortalised population of human tumour cells the
prediction was made for, which the drug-blind baseline cannot imitate. Ranking
drugs by signature reversal came out close to random, and so does the same
ranking computed from real laboratory measurements, which puts the fault in the
method and not in the model. And the literature check over the 36 candidates
reads better as an audit of itself than as a tally: of the 175 papers the
committed keyword rule admitted as evidence, a model asked to judge relevance one
record at a time finds 98 that support the hypothesis, 59 with no bearing on it
and 18 arguing the other way while being counted in favour. The tier counts that
rule produces are 6 strong, 13 plausible, 6 weak and 11 with nothing usable, and
they are reported in section 4 with the two things that have to travel with them:
the rule disagrees with itself on 2 of 36 between identical runs, and which
literature index served a compound changes its verdict.

Nothing here has been tested in cells. The 36 candidates are hypotheses, and that
is all they are.

<sub>Clinical figures above are from
[*Targeting RAS in Lung Cancer: Where KRAS G12C Stands in 2026*](https://ascopost.com/articles/2026/12-december/targeting-ras-in-lung-cancer-where-kras-g12c-stands-in-2026/),
reporting the CodeBreaK 100 and 200 and KRYSTAL-1 and 12 trials. Every result in
this file is read out of a committed table by a named script, except where the
text says it was read back from a cluster run.</sub>

## Results at a glance

Each row names the file or script it comes from, and most recompute from a clone
in seconds. Every row carries a caveat, because none of these numbers should be
quoted without one.

| What was measured | Result | What it does not say |
|---|---|---|
| Gene-direction agreement, against a predictor that never sees the compound (`scripts/25_summarise.py`, `scripts/32_agnostic_baseline.py`) | median **0.887** against **0.835**; paired over the 372 compounds both score, the margin is +0.051, 95% CI +0.039 to +0.060 | it loses outright on 34% of compounds, and the two sides are not scored on identical gene sets. Against shuffled labels it is 0.887 against 0.517, the flattering comparison |
| Whether a prediction picks out its own measurement among every other compound's (`results/drug_identity.csv`) | **0.595** mean over 371 compounds, where 0.5 would mean nothing drug-specific | a second plate of the same real experiment scores 0.611, but over 20 compounds, so the sides differ in sample size too |
| The KRAS-allele contrast, adagrasib across three lines (`results/genotype_scored.csv`) | predicted 436.5 / 2,314.5 / 2,612.5 genes moved, six-fold and tracking the allele, against four-fold measured; trametinib, acting downstream, varies 6.5% | all three lines are in the training data, so this is faithful recall and not generalisation |
| Ranking compounds by signature reversal (`scripts/17_connectivity_vs_measured.py`) | near random: Spearman **+0.161** against the measured ranking, top 20 recovering 2 of 20 known drugs where chance recovers 3 | real L1000 measurements fail the same way, so this indicts the method. Its inputs are gitignored, so it is not recomputable from a clone |
| The completed screen and the shortlist (`results/full2201/candidates.csv`) | **2,201 of 2,201** screened, **905** rankable, **36** selected across 36 mechanism classes and 36 scaffolds | the 1,296 (59%) that move too few signature genes to rank say something about reach, not that they scored zero. Only 17 of the 36 oppose the signature at all |
| How much of the shortlist is the selector and how much the data (`results/full2201/README.md`) | 8 of the earlier 36 survive the full run; holding the pool fixed and changing only the code keeps **22 of 36** | the turnover splits about evenly, so neither explains it alone. The selector records no reason for the 869 it rejected, and the 22 is read back from a cluster run |
| Literature verdicts on the 36, and their stability (`results/full2201/evidence.json`, `experiments/model_verifier/STAGE1_RESULTS.md`) | **6 strong, 13 plausible, 6 weak, 11 with nothing usable**, from 175 verified citations with no fabrication | the rule that admitted those 175 keeps records that do not answer the question: a model judging them one at a time calls 59 irrelevant and 18 opposed. The rule also disagrees with itself on 2 of these compounds between identical runs, and the counts shift when a different literature index serves the search |

The long form of each row is in [`docs/results.md`](results.md). The lab
notebook, in the order things were measured and with the corrections left in, is
[`FINDINGS.md`](../FINDINGS.md).

## 1. The gap in drug discovery

Signature reversal is about twenty years old and the idea has not changed. A
disease disturbs the activity of thousands of genes, pushing some up and some
down, and that pattern is the disease signature. A drug that produces the mirror
image of it may nudge sick cells back toward a healthy state, so finding one is a
matter of comparing two lists.

What has always limited the method is the catalogue and not the idea. A drug can
only be compared against a cell line somebody physically treated and sequenced,
and most drugs have never been through that in the cell line that matters here.
This repository measures the shortfall and does not merely assert it. Of the
2,427 launched drugs in the Broad Institute's Drug Repurposing Hub, 49% have any
profile at all in A549, the lung adenocarcinoma line used throughout this
project, within the Connectivity Map's L1000 collection of measured drug
responses, and only 19% have one that passes its quality control. Counted the
other way, 806 of this project's 2,201 approved small molecules have no
structural match in the LINCS compound table, an upper bound on how many are
genuinely new to the model, since two further training datasets could not be
reached from the container that built the library. Four fifths of the
pharmacopoeia is invisible to the standard method for a reason that has nothing
to do with biology.

So the hard problem is not scoring drugs. It is deciding which drugs to measure
before anything about them is known, when a wrong choice costs weeks of bench
time and not a wasted database query. CellGemma changes what is possible there,
because it takes a compound's structure written as a SMILES string, a standard
text encoding of a molecule, and so can score any compound with a structure. That
only removes the limit if the predictions carry information specific to the drug,
as opposed to recalling the model's training data or reproducing a generic
response any drug would produce. Nobody has published an answer, which is why
this project both runs a screen and spends most of its effort measuring whether
the screen means anything.

![What a repurposing candidate looks like](reversal_concept.svg)

The longer clinical background is in [docs/background.md](background.md).

## 2. The technical approach

![The approach: six stages, two baselines and two controls](pipeline_overview.svg)

Six stages, reading left to right, two of them on a graphics processor. A disease
signature is built from patient tumours. A library of approved drugs is assembled
from ChEMBL, a public chemistry database, and shuffled with a recorded random
seed so that a screen which has not finished is still an unbiased sample.
CellGemma is prompted with real untreated A549 cells and one drug at a time, and
returns the gene-expression changes it expects. Those predictions are scored
against the disease signature and against several other properties. A shortlist
is then selected, spread deliberately across mechanisms and not taken from the
top of a ranking. Each shortlisted compound finally goes to a literature agent, a
small program that searches published papers and judges what it finds.

Everything downstream of the cached predictions is ordinary arithmetic and runs
on a laptop in minutes. The band underneath is what decides whether any of it
means anything: two baselines the method is measured against, being classical
reversal over real measured profiles and a predictor that ignores the drug
entirely, and two controls that ask whether the predictions carry drug-specific
biology. The word measured is doing real work, because the method does not beat
either baseline in the way the setup suggests it should, which is most of what
section 4 reports. `python3 scripts/make_concept_figures.py` redraws this figure.

## 3. The method in detail

The work has two halves and the order matters. The first benchmarks CellGemma
against real experiments, because a hit list from an oracle nobody has checked is
not a result. The second screens the library and picks candidates. The full depth
of both is in [docs/method.md](method.md).

### The library and the predictions

The screen covers 2,201 approved small molecules from ChEMBL at maximum clinical
phase, desalted and deduplicated by structure down from an initial 3,311, since
roughly a third of that list turned out to be salts or duplicate forms of the
same molecule. Mechanism of action and protein target come from the Drug
Repurposing Hub, read only for annotation.

CellGemma is prompted with a set of real untreated A549 cells, one drug as a
SMILES string, and a dose of 0.5 micromolar, one of the three concentrations the
ground-truth dataset uses, so predictions and measurements are directly
comparable. Each compound is predicted 30 times, from ten control cells sampled
three times each, and the draws are aggregated, never trusted one at a time.
Which control cells can be used is not a free choice: the model requires a
context of exactly 1,000 expressed genes and most sequenced cells do not reach
that depth, so 66 of 86 candidates were rejected and the screen runs on the
deepest-sequenced quarter of the pool, which is not a random sample of the
culture.

The disease signature is built from TCGA-LUAD, the lung adenocarcinoma arm of The
Cancer Genome Atlas, using the 58 patients with both tumour and matched normal
tissue, so the comparison is within-patient. It never enters the prompt. It is
applied at scoring time, so it can be rebuilt and every compound rescored without
rerunning a single prediction.

### The benchmark, and what it is compared against

Ground truth is Tahoe-100M, which includes A549 treated at the same 0.5
micromolar dose. The headline measure is gene-direction agreement: for each gene
that actually moved, did the prediction get the direction right. Over 372
compounds the median is 0.887.

That number needs a comparison to mean anything, and the comparison it was first
given was too weak. Shuffling gene labels gives 0.517, which only establishes
that the predictions are not noise. The informative comparison is a predictor
that never sees which compound was applied: for each gene, take the majority
direction across all the other compounds and use it for every compound. It is
fitted in five folds so no compound is scored against a consensus containing its
own measurement, it needs no model and no graphics processor, and it lives in
`scripts/32_agnostic_baseline.py`. That predictor reaches 0.835.

Two caveats belong here. CellGemma was fine-tuned on Tahoe-100M, so the benchmark
is measured inside the model's training distribution and shows faithful recall of
a real corpus and not generalisation. The library is split by whether the model
has seen the chemistry, giving 1,171 compounds whose structure is in LINCS, 224
near matches and 806 absent, and the shortlist comes almost entirely from the
last group. But the benchmark cannot be split that way, because having a measured
profile is exactly what puts a compound in the seen class, so an unseen stratum
would have no ground truth to score against. That is structural and more analysis
will not fix it. The second caveat, that the two predictors are not scored on
identical gene sets, is set out with the margin in
[docs/response_to_review.md](response_to_review.md).

### From scores to a shortlist

Taking the top of the ranking is the obvious move and this project's own
measurements say it does not work, so the shortlist is built differently.
Candidates are taken round-robin across mechanism classes, with at most one
compound per chemical scaffold, meaning its core ring structure.

Within a class, compounds are ordered by a weighted score over four inputs, and
reversal is only one. Pathway coherence carries the most weight at 40% and asks
whether the predicted response looks like the pathway the drug's known target
sits in. The genotype delta carries 25% and asks whether the response changes
with the KRAS mutation the cell line carries. Stability carries 20% and asks
whether the prediction survives resampling the 30 draws, since an unstable
prediction is not evidence of anything. Reversal carries 15% and is capped at
0.25 in code, with `select()` refusing any caller that passes more, precisely so
a statistic measured as near-random cannot grow back into the term that decides
the shortlist.

Not every compound can be scored. If a compound moves too few of the signature's
genes the statistic has nothing to work with, and it is recorded as unrankable,
not scored at zero. That happened to 1,296 of the 2,201, which is 59%, and the
rate was 58% at 1,000 compounds, so it is stable. Much of the library is
non-oncology medicine that barely moves these genes, which is a finding about how
far the method reaches.

### The literature agent

![Evidence agent architecture](agent_architecture.svg)

Each shortlisted compound goes to an agent that asks whether published work
supports the mechanism being plausible in lung adenocarcinoma. It is built with
LangGraph, a library for writing an agent as a graph of named steps with a state
object passed between them, and it follows the ReAct pattern, in which a model
alternates between reasoning about what it needs and acting through a tool: plan
a search query, retrieve papers from PubMed or Europe PMC, verify that each
retrieved paper genuinely names the compound or its target before it is allowed
to count, assess what survived, criticise that assessment, and either stop or
search again, up to three rounds. A paper the verifier rejects never reaches the
model, and the model may cite only what it was given. It keeps apart whether the
drug engages its target and whether that target matters in this disease, and it
may not count trial status as evidence, since approval status is the signal being
tested.

The loop was measured against a single pass over the same literature on a panel
of 54 drugs whose labels were fixed before anything ran, and it came out the
worse classifier, with a pooled AUROC of 0.903 against 0.933. It was still used
for the shortlist, because classification and recall are different jobs: for a
compound nobody has studied, missing the one real paper costs more than reading
three extra ones. The panel detail, including why an AUROC against approval
status cannot score a repurposing hypothesis at all, is in
[docs/method.md](method.md).

## 4. What I found

### The model beats a predictor that never sees the drug, by a little

This is the central measurement, run after a reviewer asked for comparison
against simpler baselines. Paired over the 372 compounds both predictors score,
CellGemma's margin over the drug-blind gene consensus is a median of **+0.051**,
with a bootstrap 95% confidence interval of +0.039 to +0.060 over 5,000
resamples, and CellGemma is better on 66% of compounds. So it loses outright on
34%, where against the cruder guess-the-majority-direction baseline it lost on
13%. The two per-compound scores correlate at +0.66, which says the compounds
CellGemma predicts well are largely the compounds whose responses are generic.

The margin is real and it is small, so the honest way to quote the headline is
0.887 against 0.835 and not 0.887 against 0.517. Two things travel with it. The
denominators differ: 0.835 is the baseline's median over the 375 compounds it can
score, and over the 372 both score it is 0.837, which is what the paired margin
is computed from. And the two sides are not scored on identical gene sets, since
the benchmark scores CellGemma on the genes each generation emitted that also
moved significantly, a median of about 500 per draw, while the baseline is scored
on every gene that moved significantly, a median of 1,356 over the same 372.
`scripts/32b_matched_gene_sets.py` repeats the comparison on identical per-draw
gene sets and gets +0.056, which is corroboration and not proof: it rests on 11
compounds that score far above the benchmark median on both sides.

### The KRAS contrast, which the baseline cannot produce

Adagrasib binds covalently to the cysteine the G12C mutation puts in the KRAS
protein, so it should do a great deal in a G12C cell line and very little in a
line carrying a different KRAS mutation. The predictions follow that: 436.5 genes
moved in A549, which is G12S, against 2,314.5 and 2,612.5 in two G12C lines, each
a mean over 30 draws, a six-fold spread against four-fold in the measured data.
Trametinib acts further down the same pathway and should not care which allele is
present, and it is flat across the same three lines to within 6.5%, so this is an
interaction between drug and genotype and not a property of one cell line. The
model also declines to invent a response where the drug does nothing: per-gene
agreement for adagrasib in A549 is 0.509, which is chance, against 0.729 and
0.782 in the two G12C lines.

A gene consensus has to give adagrasib and trametinib the same answer, so it
cannot produce this contrast at all, and that is where the drug-specific evidence
sits. It is still not evidence of generalisation, because all three lines are in
the training data, and TP53 is a confounder, being intact in A549 and mutated in
every available G12C lung line, which is part of why the trametinib control is
there.

### Ranking by reversal is close to random

The predicted reversal ranking correlates with the ranking computed from real
measurements at a Spearman rank correlation, which compares two orderings and
runs from -1 to +1 with 0 meaning unrelated, of +0.161, and the top 20 recovers 2
of the 20 known lung drugs where chance recovers 3. Running the identical scoring
on real L1000 measurements fails the same way: known lung cancer drugs land at
ranks 237 for bortezomib, 511 for docetaxel, 828 for pemetrexed and 1,635 for
afatinib out of 3,078, and the top of that list is uncharacterised screening
compounds and two corticosteroids. In the configuration chosen in the baseline's
own favour, with the known-drug ranks never read during tuning, those drugs sit
at a median 38th percentile of the 2,564 compounds the method can score, where
chance is the 50th. A real experiment does no better than a prediction, which
places the fault in the test.

Why it fails was then measured. Across all 630 pairs of shortlisted compounds,
the 50 most strongly up-regulated genes of two unrelated drugs overlap by a mean
of 21.2 out of 50, against 0.22 for a uniform control, two thirds of the shared
set being ribosomal and translation machinery. The reversal score is computed
over exactly those lists, so it reads largely the same genes whichever compound
it is handed. The method, and why the control bounds the effect from below
without sizing it, is in [docs/shared_head.md](shared_head.md).

### What the 36 are, and what decided them

The one-per-mechanism rule shapes the list more than the scores do, and three
observations say so. Of the 36 candidates, only 17 oppose the disease signature
at all, which is the direction a reversal candidate is supposed to have. Three
compounds score better on reversal than anything in the shortlist and none was
selected. And chloramphenicol was seated with the most positive score in the run,
entering as the representative of its mechanism class. The first and third come
out of `results/full2201/candidates.csv`; the middle rests on the 905-row table
of every scored compound, which lives on the cluster, so a clone cannot check it.

How much of the turnover between the earlier shortlist and this one comes from
the extra screening was settled by experiment and not by argument. Only 8 of the
36 chosen from the first 1,000 compounds survive the full run. Running the
current selection code on the frozen 418-compound pool, holding the compounds
fixed and changing only the code, keeps 22 of 36, also read back from the
cluster. So the code change alone replaced 14 candidates and screening the rest
of the library replaced a further 14, and neither explains the turnover by
itself. The operative change is a fix to the pathway-coherence score, which
returned exactly 0.0 for all 36 rows of the earlier table and now spans 0.0 to
1.0 across 26 distinct values. That earlier shortlist is kept in
`results/submitted_1000/` for this comparison.

One limit is worth stating plainly: the selector writes no account of why it
rejected anything. 905 compounds were scored and 36 selected, and the rejection
file comes out holding a single newline, so why a given compound was not seated
cannot be recovered from the outputs. Two separate attempts to explain individual
exclusions both had to guess.

### How much the literature verdicts can be trusted

#### The noise floor, measured before anything was attributed to a change

The keyword rule that decided which retrieved papers count, by asking whether the
title or abstract names the drug and names a lung term, was run twice on
byte-identical records with an identical prompt. It gave a different verdict on 2
of 36 compounds, and on up to 5 of 36 under other conditions tested the same way.
Any comparison of that size is indistinguishable from the rule disagreeing with
itself, so every figure below counts only compounds whose verdict is stable
across both draws of both arms being compared. Two arms that replace the keyword
rule with a model judging relevance are stable 36 of 36.

#### What then changed, and what did not

Three changes were tested against that floor and one more question asked of the
rule itself. Replacing the keyword rule with a model judging relevance moves 6
verdicts, 5 of them downward, and the direction is the result: of the 175 records
the keyword rule had kept, the model judges 98 to support the hypothesis, 59 to
be irrelevant to it, and 18 to argue the other way while being counted in favour.
Amantadine's weak verdict rested on 8 records and not one survives. Giving the
planner one extra query per compound, aimed at mechanism and target, added 271
records of which only 8 are about the compounds themselves, and no verdict moved,
which is a clean negative result about one more keyword query of this kind and
not a finding that retrieval does not matter, since embedding search with
reranking is untested here. Letting the assessing step read whole abstracts in
place of the first 600 characters, against a median abstract of 1,703, moved 6
verdicts, every one upward, on record sets that did not change at all. Measured
at the same abstract length, so only one thing differs, the relevance change
moves 5 and abstract length 6, the same size; what is distinctive is that all six
run the same way, which is systematic where noise is not.

Finally, letting the literature remove candidates changes nothing, and the rule
is deliberately one-directional: published evidence may strike a compound out and
never promote one. The reason is visible in the strong tier, where every one of
the six compounds is a cancer drug, five approved in the United States and four
of those for lung cancer, so a term rewarding published evidence would turn a
repurposing screen into a detector of drugs already in use. None of the four
matches A549's genotype, which is worth saying because a strong verdict here
means strong published literature about the drug in lung cancer and not a good
bet in this particular cell line. With search effort held equal across all 36
compounds the rule removes exactly one, caffeine, and three of the four records
carrying caffeine's opposition are population studies of whether coffee drinkers
develop lung cancer, a different question from whether the compound perturbs an
established tumour. Counting only records that answer the question asked, with
the filter applied to supporting and opposing records alike so it can create a
veto as readily as remove one, nothing is removed at all. The arms, the repeat
draws and the frozen caches are in
[`experiments/model_verifier/`](../experiments/model_verifier/).

### An outside check, using library subject headings

Everything above is the pipeline measured against itself. The National Library of
Medicine attaches subject headings to indexed papers through a separate process,
so they are an outside opinion about what each cited paper is about, and every
citation behind the 36 verdicts was checked against them with no model involved.
The tiers hold up: citations catalogued as being about both the compound and lung
cancer are 52% of the indexed citations behind strong verdicts, 39% behind
plausible and 13% behind weak. Even at the top, though, only about half of the
strong tier's checkable citations clear that bar, a third of the 175 citations
carry no headings at all, and a heading says what a paper is about and not which
way it points. The check also found one genuine retrieval failure, capecitabine,
where the agent's query was right and returned 116 records but the agent kept
only the first 8. The full audit is in
[`experiments/mesh_audit/RESULTS.md`](../experiments/mesh_audit/RESULTS.md).

## 5. What this does not establish

This is a computational screen and nothing in it has been near a cell. Eight
limits are worth holding in mind. The scope is KRAS-driven lung adenocarcinoma
specifically, since the ground-truth dataset contains no EGFR-mutant lung line.
The genotype result is confounded by TP53. The control cells the model is shown
are the deepest-sequenced fraction of the culture and not a random sample, which
the prompt format forces. A transcriptional prediction says nothing about
pharmacokinetics, toxicity or achievable dose, so the clinical dose gate can rule
candidates out and never in. Checking candidates against published literature is
biased toward well-studied drugs, which are also the drugs most likely to sit in
the model's training corpora. Cells in a dish are not tumours, so applying any of
this to a signature built from patient tissue is extrapolation however carefully
it is dressed up. And every target-driven step can only look where the curated
annotation points, which is a problem precisely because a repurposing hypothesis
is interesting when it rests on an activity the annotation does not record.
Finally, how much published evidence a compound appears to have depends on which
literature index was searched. Over 33 identical queries Europe PMC and PubMed
share only 41 of the identifiers they return, and verification keeps 79 of Europe
PMC's 264 records against 224 of PubMed's 253, so the count of candidates with
nothing usable behind them is partly a property of the retrieval path and not
only of the literature. The earlier shortlist makes the size of this visible: the
same 36 compounds assessed on Europe PMC and on PubMed give 3/4/3/26 and
4/11/2/19 across the four tiers.

One further limit belongs to the agent. Its relevance judgements are
self-consistent, agreeing with themselves on 96% of records, but no human label
has been scored against them, so consistency is all that has been shown. A blind
sheet of 76 records across four compounds is prepared for that measurement and
carries no model output. Each limit is stated at greater length in
[docs/method.md](method.md#limitations-stated-up-front).

## 6. Running it

Four tiers, cheapest first. Tier 0 works from a clone in under a minute with no
graphics processor, no data download, no API key and no third-party package,
being pure standard-library Python. Read the comments in the block before
comparing its output against the findings, because two of the figures it prints
answer a different question from the ones the findings argue from, and the
drug-blind baseline the headline comparison needs lives in Tier 2.

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing

# Recompute every benchmark number from the committed per-compound table.
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> sixteen KEY=VALUE lines, so the next command can eval them. Quoted here:
#        N=372  DIRECTION=0.887  AUROC=0.891  SPEARMAN=0.533  TOP100=0.910
#        CHANCE=0.517  MAJORITY=0.594  BEAT_MAJORITY=0.87  FAIL_COUNT=50
#      MEDIAN_MARGIN=0.251 is the margin over the majority baseline, NOT the
#      +0.051 this file argues from. See docs/running.md, "What Tier 0 prints".

# Redraw the benchmark figure from exactly those values.
eval "$(python3 scripts/25_summarise.py \
          --benchmark results/benchmark_vs_tahoe.csv \
          --majority  results/majority_baseline.csv)"
python3 scripts/make_benchmark_figure.py --n "$N" --n-available "$N" \
    --direction "$DIRECTION" --direction-chance "$CHANCE" \
    --direction-majority "$MAJORITY" --majority-n "$N" \
    --median-margin "$MEDIAN_MARGIN" --auroc "$AUROC" \
    --spearman "$SPEARMAN" --top100 "$TOP100" \
    --beat-majority "$BEAT_MAJORITY" --fail-count "$FAIL_COUNT" \
    --worst "$WORST" --magnitude-quartiles "$MAG_QUARTILES" \
    --magnitude-margins "$MAG_MARGINS" \
    --magnitude-r-direction "$MAG_R_DIRECTION" \
    --magnitude-r-gene "$MAG_R_GENE" --magnitude-n "$N" \
    --as-of '16 Dec 2026'

# Redraw the explainer figures, which take no numbers at all.
python3 scripts/make_concept_figures.py

# Recompute the three evidence arms of the EARLIER 36. No network, no key.
python3 scripts/31_pubmed_arm.py
#   -> 3/4/3/26 on Europe PMC, 4/11/2/19 on PubMed, 5/12/5/14 on PubMed with
#      target-level sources admitted. None is the 6/13/6/11 above: these arms
#      assess the 36 chosen from the first 1,000 compounds. Count the other
#      from results/full2201/evidence.json.
```

`results/README.md` says what each committed table is and which run produced it.

Tier 1 runs the eight test suites, needing five packages and no network:
`pip install numpy pandas scipy rdkit langgraph`, then
`for t in tests/test_*.py; do python3 "$t"; done`. They cover the scoring path,
the agent graph with the network and the model stubbed out, compound identity
across sources, both sets of benchmark metrics, the recomputed pseudobulk
contrast, the selector's guarantee that it cannot degenerate into taking the top
N, and the scorer end to end over a fixture whose answers are known.

Tier 2 rebuilds the inputs or runs the evidence agent, after
`pip install -r requirements.txt`. The drug-blind baseline belongs here because
it reads the Tahoe ground-truth tables: `python3 scripts/32_agnostic_baseline.py`.
The evidence agent is the one step that costs money and needs an Anthropic API
key, and it takes between thirty-five and ninety minutes for 36 candidates
depending on which literature index serves it and how that index is behaving.

Tier 3 runs the screen itself, needing a graphics processor once and then a
cluster, with `bash scripts/freeze.sh` afterwards to rescore, reselect and redraw
from the cache. Every command for both tiers, the Slurm job files and the
operating notes are in [docs/running.md](running.md).

## 7. Where things live, and what comes next

`cellgemma_screen/` is the Python package holding the parts worth testing on
their own: prompt construction, scoring, candidate selection, chemical identity,
and the evidence agent with its literature retrieval. `scripts/` are the runnable
steps, numbered roughly in the order they execute, and `tests/` holds the eight
suites. `results/` holds every committed table, with `results/README.md` saying
which run produced each one, `results/full2201/` the completed screen's shortlist
and dossier, `results/submitted_1000/` the earlier shortlist it is compared
against, and `results/baselines/` the drug-blind comparison. `experiments/` holds
two investigations run against the pipeline's own output, committed because this
README quotes them. Every figure in `docs/` is generated by a script. The
file-by-file listing is in [docs/method.md](method.md#layout), and the
engineering problems worth keeping are in
[docs/engineering_notes.md](engineering_notes.md).

Four things would change what the shortlist means. Somebody has to dose cells
with these compounds in a KRAS-mutant lung line and measure what happens, which
is not computational and is why it heads this list. Scoring CellGemma at 5
micromolar as well as 0.5 would separate a dose artefact from a model failure,
since the L1000 comparison runs at 4 to 10 micromolar and the arms are matched on
cell line and signature but not on dose. Repeating the benchmark in a G12C line
would show whether the agreement is a property of the model or of one unusually
well-profiled cell line. And copying the measured response of each compound's
closest structural analogue in Tahoe is the one baseline a reviewer asked for
that is still unrun, measuring directly what chemical memorisation alone buys.
The response to that review is in
[docs/response_to_review.md](response_to_review.md).

## 8. Citations and licences

The code is released under the **MIT licence**, in [LICENSE](../LICENSE), and
[CITATION.cff](../CITATION.cff) says how to cite it. The data it draws on is not MIT
licensed and the conditions differ by source, so the full table, each licence
checked against the dataset page itself, is in
[docs/licences.md](licences.md). Three conditions bear directly on this
repository and all three are satisfied here.

ChEMBL is share-alike under CC BY-SA 3.0, so a redistributed adaptation has to
carry the same licence. No library file is redistributed, since `data/` is
excluded and `scripts/02a_fetch_approved.py` fetches the library at run time. Two
committed tables carry derived values and are labelled accordingly: the two
shortlists, `results/submitted_1000/FINAL_candidates.csv` and
`results/full2201/candidates.csv`, each have a `skeleton` column computed from
the ChEMBL structure, so both are **redistributed under CC BY-SA 3.0**, as stated
in [`results/README.md`](../results/README.md), and that condition travels with them
to anyone who adapts them further. The Drug Repurposing Hub annotations may not
be repackaged commercially, and only two Hub-derived columns appear in those
tables, which is attribution under CC BY 4.0 and well short of repackaging the
catalogue. Europe PMC allows 10 requests per second and this project sends one
query at a time behind a model call.

CellGemma itself is released under Apache 2.0, and the one condition bearing on
this work is a stated limitation on its model card and not a licence term:
**CellGemma is for research only and must not be used for clinical diagnosis.**
Nothing here is a clinical claim, and the shortlist is a set of hypotheses to
test in cells.

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.
