# CellGemma LUAD repurposing screen

**Kavin Varadharajulu** (sole author)

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served: about one in eight non-squamous lung cancers carries the G12C mutation, which
puts a cysteine at position 12 of the KRAS protein,
the two approved drugs against it help fewer than half of the patients who take
them, and no targeted treatment exists for any other KRAS mutation. A drug that
is already approved for something else would be a far cheaper answer than a new
molecule, because it has already cleared safety testing in humans. Finding one
usually means signature reversal: looking for a drug whose effect on gene
activity runs opposite to the effect the disease has. The catch is that scoring
a drug that way requires somebody to have treated cells with it and sequenced
them, and 806 of the 2,201 approved drugs in this project's library have a
chemical structure that appears nowhere in LINCS, the largest public catalogue of
measured drug responses.

This project asks whether a model can fill that gap.
[CellGemma](https://huggingface.co/google/cellgemma-e4b), released on 1 December
2026, predicts how cells will respond to a compound from its chemical structure,
so it can score a drug nobody has measured. The question is whether the
predictions are good enough to decide what to put in a dish.

Four things came out of it, and the ground truth for all of them is Tahoe-100M, a
very large collection of real experiments in which cells were treated with drugs
and sequenced.

First, the predictions are better than a predictor that never looks at which drug
was applied, but only by a median of 0.051 on a 0 to 1 scale, and they lose to it
outright on a third of compounds. Second, the predictions do track which KRAS
mutation a cell line carries, meaning which immortalised population of human
tumour cells the prediction was made for, and the drug-blind baseline cannot
imitate that. Third, ranking drugs by signature reversal came out close to
random, and the same ranking computed from real laboratory measurements comes out
no better, which puts the fault in the method and not in the model. Fourth, of 36
candidates carried through to a literature check, 6 have strong published
support, 19 have some, and 11 have essentially none. That last line comes with a
measurement of its own reliability: run twice on identical evidence, the rule
behind those verdicts disagrees with itself about 2 to 5 compounds out of the 36.

Nothing here has been tested in cells. The 36 candidates are hypotheses, and
that is all they are.

<sub>Clinical figures in the first paragraph are from
[*Targeting RAS in Lung Cancer: Where KRAS G12C Stands in 2026*](https://ascopost.com/articles/2026/12-december/targeting-ras-in-lung-cancer-where-kras-g12c-stands-in-2026/),
reporting the CodeBreaK 100 and 200 and KRYSTAL-1 and 12 trials. Every result in this file is read out of
a committed table by a named script, except where the text says it was read back
from a cluster run.</sub>

## Results at a glance

Each row names the script or file it comes from, and most recompute from a clone
in seconds. Three do not, and say so in their own caveat. Every row carries a
caveat, because none of these numbers should be quoted without one.

| What was measured | Result | What it does not say |
|---|---|---|
| Gene-direction agreement against measured responses, against a predictor that never sees the compound (`scripts/25_summarise.py`, `scripts/32_agnostic_baseline.py`) | median **0.887** against **0.835** for the drug-blind baseline; paired over the 372 compounds both score, the margin is +0.051, 95% CI +0.039 to +0.060 | the model loses outright on 34% of compounds, and the two sides are not scored on identical gene sets. Against shuffled gene labels it is 0.887 against 0.517, the flattering comparison |
| Whether a prediction picks out its own measurement among every other compound's (`results/drug_identity.csv`) | **0.595** mean over 371 compounds, where 0.5 would mean nothing drug-specific | a second plate of the same real experiment scores 0.611, but over only 20 compounds, so the two sides differ in sample size as well as in what they measure |
| The KRAS-allele contrast, adagrasib across three lines (`results/genotype_scored.csv`) | predicted 436.5 / 2,314.5 / 2,612.5 genes moved, a six-fold spread tracking the allele against four-fold measured; trametinib, acting downstream, varies 6.5% | all three lines are in CellGemma's training data, so this is faithful recall of a real effect and not generalisation |
| Ranking compounds by signature reversal (`scripts/17_connectivity_vs_measured.py`) | near random: Spearman **+0.161** against the measured ranking, top 20 recovering 2 of 20 known drugs where chance recovers 3 | real L1000 measurements scored the same way fail the same way, so this indicts the method and not the predictions. The inputs to this one are gitignored, so it is sourced and not recomputable from a clone |
| The completed screen and the shortlist (`results/full2201/candidates.csv`) | **2,201 of 2,201** screened, **905** rankable, **36** selected across 36 mechanism classes and 36 scaffolds | the 1,296 (59%) that move too few signature genes to rank are a statement about reach and not a score of zero. Only 17 of the 36 oppose the signature at all |
| How much of the shortlist is the selector and how much the data (`results/full2201/README.md`) | 8 of the submitted 36 survive the full run; holding the compound pool fixed and changing only the code keeps **22 of 36** | the turnover splits about evenly, so neither explains it alone. The selector records no reason for the 869 it rejected, and the 22 is read back from a cluster run, the one figure here a clone cannot recompute |
| Literature verdicts on the 36, and their stability (`results/full2201/evidence.json`, `experiments/model_verifier/STAGE1_RESULTS.md`) | **6 strong, 13 plausible, 6 weak, 11 with essentially nothing**, zero fabricated citations | the keyword relevance rule disagrees with itself on 2 to 5 of these compounds between identical runs, so smaller changes are noise. A verdict counts citations and cannot read which way they point |

The long form of each row, with its controls, is in
[`docs/results.md`](docs/results.md). The lab notebook, in the order things were
measured and with the corrections left in, is [`FINDINGS.md`](FINDINGS.md).

## 1. The gap in drug discovery

Signature reversal is about twenty years old and the idea has not changed. A
disease disturbs the activity of thousands of genes, pushing some up and some
down, and that pattern is the disease signature. If a drug produces the mirror
image of that pattern, pushing down what the disease pushes up, it may nudge sick
cells back toward a healthy state. Finding such a drug is a matter of comparing
two lists.

What has always limited the method is the catalogue and not the idea. A drug can
only be compared against a cell line somebody physically treated and sequenced,
and most drugs have never been through that in the cell line that matters here.
This repository measures the shortfall and does not merely assert it. Of the 2,427
launched drugs in the Broad Institute's Drug Repurposing Hub, 49% have any
profile at all in A549, the lung adenocarcinoma line used throughout this
project, within the Connectivity Map's L1000 collection of measured drug
responses, and only 19% have one that passes the Connectivity Map's own quality
control. Counted from the other side, 806 of this project's 2,201 approved small
molecules have no structural match in the LINCS compound table at all, and that
is an upper bound on how many are genuinely new to the model, since two further
training datasets could not be reached from the container that built the library
and so have not been subtracted. Four fifths of the pharmacopoeia is invisible to
the standard method for a reason that has nothing to do with biology.

So the hard problem is not scoring drugs. It is deciding which drugs to measure
before anything about them is known, when a wrong choice costs weeks of bench
time and not a wasted database query. CellGemma changes what is possible there,
because it takes a compound's structure written as a SMILES string, a standard
text encoding of a molecule, and so can produce a response for any compound with
a structure, measured or not. That only removes the limit if the predictions
carry information specific to the drug, as opposed to recalling the datasets the
model was trained on or reproducing a generic response that any drug would
produce. Nobody has published an answer to that question, which is why this
project both runs a screen and spends most of its effort measuring whether the
screen means anything.

![What a repurposing candidate looks like](docs/reversal_concept.svg)

The longer clinical background, with the case for repurposing in this disease, is
in [docs/background.md](docs/background.md).

## 2. The technical approach

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

Six stages, reading left to right, with two of them on a graphics processor. A
disease signature is built from patient tumours. A library of approved drugs is
assembled from ChEMBL, a public chemistry database, and shuffled with a recorded
random seed so that a screen which has not finished is still an unbiased sample
of the library. CellGemma is prompted with real untreated A549 cells and one
drug at a time, and returns the gene-expression changes it expects. Those
predictions are scored against the disease signature and against several other
properties. A shortlist is then selected from the scored compounds, spread
deliberately across mechanisms, not taken from the top of a ranking. Each
shortlisted compound finally goes to a literature agent, a small program that
searches published papers and judges what it finds.

Everything downstream of the cached predictions is ordinary arithmetic and runs
on a laptop in minutes. The band underneath the six stages is the part that
decides whether any of it means anything: two baselines the method is measured
against, being classical reversal over real measured profiles and a predictor
that ignores the drug entirely, and two controls that ask whether the predictions
carry drug-specific biology. The word measured is doing real work there. The
method does not beat either baseline in the way the setup suggests it should,
which is most of what section 4 reports. `python3 scripts/make_concept_figures.py` redraws this
figure.

## 3. The method in detail

The work has two halves and the order matters. The first half benchmarks
CellGemma against real experiments, because a hit list from an oracle nobody has
checked is not a result. The second screens the library and picks candidates. The
full depth of both, with every negative result and its evidence, is in
[docs/method.md](docs/method.md).

### The library and the predictions

The screen covers 2,201 approved small molecules taken from ChEMBL at maximum
clinical phase, desalted and deduplicated by chemical structure down from an
initial 3,311, since roughly a third of that list turned out to be salts or
duplicate forms of the same molecule. Mechanism of action and protein target come
from the Drug Repurposing Hub, which is read only for annotation and is never the
source of the compounds themselves.

CellGemma is prompted with a set of real untreated A549 cells, one drug as a
SMILES string, and a dose of 0.5 micromolar, which is one of the three
concentrations the ground-truth dataset uses, so predictions and measurements can
be compared directly. Each compound is predicted 30 times, from ten different
control cells sampled three times each, and the draws are aggregated, never
trusted one at a time. Which control cells can be used is not a free choice: the
model requires a context of exactly 1,000 expressed genes and most sequenced
cells do not reach that depth, so 66 of 86 candidate cells were rejected and the
screen runs on the deepest-sequenced quarter of the pool. Those are the most
transcriptionally rich cells available and not a random sample of the culture.

The disease signature is built from TCGA-LUAD, using the 58 patients who have
both tumour and matched normal tissue, so the comparison is within-patient. It
never enters the prompt. It is applied afterwards at scoring time, which means it
can be rebuilt and every compound rescored without rerunning a single prediction.

### The benchmark, and what it is compared against

Ground truth is Tahoe-100M, a very large single-cell atlas of real drug
experiments, which includes A549 treated at the same 0.5 micromolar dose. The
headline measure is gene-direction agreement: for each gene that actually moved,
did the prediction get the direction of the change right. Over 372 compounds the
median is 0.887.

That number needs a comparison to mean anything, and the comparison it was first
given was too weak. Shuffling gene labels gives 0.517, which only establishes
that the predictions are not noise. The informative comparison is a predictor
that never sees which compound was applied: for each gene, take the majority
direction across all the other compounds and use it for every compound. It is
fitted in five folds so that no compound is ever scored against a consensus
containing its own measurement, it needs no model and no graphics processor, and
it is in `scripts/32_agnostic_baseline.py`. That predictor reaches 0.835.

Two further caveats belong here. CellGemma was fine-tuned on Tahoe-100M, so the
benchmark is measured inside the model's training distribution and shows faithful
recall of a real corpus and not generalisation to an experiment nobody has
run. The compound library is split by whether the model has seen the chemistry,
giving 1,171 compounds whose structure is in LINCS, 224 near matches and 806 that
are absent, and the shortlist is drawn almost entirely from the last group, but
the benchmark itself cannot be split that way: having a measured profile is
exactly what puts a compound in the seen class, so an unseen stratum would have
no ground truth to score against. That is structural and more analysis will not
fix it. The second caveat is that the model and the drug-blind baseline are not
scored on identical gene sets, which is set out with the margin in
[docs/response_to_review.md](docs/response_to_review.md).

### From scores to a shortlist

Taking the top of the ranking is the obvious move and this project's own
measurements say it does not work, so the shortlist is built differently.
Candidates are taken round-robin across mechanism classes, with at most one
compound per chemical scaffold, meaning its core ring structure, so that two
compounds built on the same chemistry cannot both be picked.

Within a class, compounds are ordered by a weighted score over four inputs, and
the reversal score is only one of them. Pathway coherence carries the most weight
at 40% and asks whether the predicted response looks like the pathway the drug's
known target sits in. The genotype delta carries 25% and asks whether the
response changes with the KRAS mutation the cell line carries. Stability carries
20% and asks whether the prediction survives resampling the 30 draws, since an
unstable prediction is not evidence of anything. Reversal carries 15% and is
capped at 0.25 in code, with `select()` refusing any caller that passes more,
precisely so that a statistic measured as near-random cannot grow back into the
term that decides the shortlist.

Not every compound can be scored. If a compound moves too few of the signature's
genes, the statistic has nothing to work with, and the compound is recorded as
unrankable, not scored at zero. That happened to 1,296 of the 2,201, which
is 59%, and the rate was 58% when only 1,000 compounds had been screened, so it
is stable. Much of the library is non-oncology medicine that barely moves these
genes, which is a finding about how far the method reaches.

### The literature agent

![Evidence agent architecture](docs/agent_architecture.svg)

Each shortlisted compound then goes to an agent that asks whether published work
supports the mechanism being plausible in lung adenocarcinoma. It is built with LangGraph, a library for
writing an agent as a graph of named steps with a state object passed between
them, and it follows the ReAct pattern, in which a model alternates between
reasoning about what it needs and acting through a tool: plan a search query, retrieve
papers from PubMed or Europe PMC, verify that each retrieved paper genuinely
names the compound or its target before the paper is allowed to count, assess
what survived, criticise that assessment, and either stop or search again, up to
three rounds. A paper the verifier rejects never reaches the model, and the model
may cite only what it was given. It keeps two questions apart, whether the drug
engages its target and whether that target matters in this disease, and it may
not count trial status as evidence, since approval status is the very signal
being tested.

Asking "is there published evidence this drug works in this disease" is an
awkward question in the first place, because a genuine repurposing candidate is
by definition one nobody has written about, so the question rewards drugs already
in trials. The agent was therefore measured against a single pass over the same
literature, on a panel of 54 drugs whose labels were fixed before anything ran.
The loop came out the worse classifier, measured by AUROC, the probability that
a randomly chosen positive is scored above a randomly chosen decoy, where 0.5 is
a coin flip and 1.0 is perfect. The loop scored a pooled 0.903 against
0.933 for the single pass at 2.44 retrieval rounds per drug against 1.00. That
pair is a like-for-like comparison of two systems and not a measure of either
one's discrimination, because a deterministic verifier settles 10 of the 30
decoys with no model call at all and no positive gets that free win. Over the 44
drugs the model actually judged, the single pass scores 0.900, which is the
figure to quote for the model's own accuracy. The loop was
still used for the shortlist, because classification and recall are different
jobs: for a compound nobody has studied, missing the one real paper costs more
than reading three extra ones. The panel detail is in
[docs/method.md](docs/method.md), and the point the panel made about itself is
that an AUROC against approval status cannot score a repurposing hypothesis at
all. Loratadine is the proof: it counts as a decoy because it is sold as an
antihistamine, while the literature holds two independent mechanisms for it in
lung cancer with animal data behind them.

## 4. What I found

### The model beats a predictor that never sees the drug, by a little

This is the central measurement and it was run after a reviewer asked for
comparison against simpler baselines. Paired over the 372 compounds both
predictors score, CellGemma's margin over the drug-blind gene consensus is a
median of **+0.051**, with a bootstrap 95% confidence interval of +0.039 to
+0.060 over 5,000 resamples, and CellGemma is the better predictor on 66% of
compounds. So it loses outright on 34%, where against the cruder
guess-the-majority-direction baseline it lost on 13%. The two per-compound scores
correlate at +0.66, which says the compounds CellGemma predicts well are largely
the compounds whose responses are generic.

The margin is real and it is small, and the honest way to quote the headline is
0.887 against 0.835 and not 0.887 against 0.517. The denominators differ slightly
and are worth naming: 0.835 is the baseline's median over the 375 compounds it
can score, and over the 372 that both predictors score it is 0.837, which is the
figure the paired margin is computed from. What has to be stated beside it
is that the two sides were not scored on identical gene sets. The benchmark
scores CellGemma on the genes each generation emitted that also moved
significantly, a median of about 500 per draw, while the baseline is scored on
every gene that moved significantly, a median of 1,356 over the same 372. The committed benchmark
table does not record the per-draw intersection, so the main run cannot be
matched after the fact. `scripts/32b_matched_gene_sets.py` repeats the comparison
on identical per-draw gene sets using the one run cache available and gets +0.056
against the main run's +0.051, which is corroboration and not proof: it rests on
11 compounds, they score far above the benchmark median on both sides, and they
come from a different arm of the project.

### The KRAS contrast, which the baseline cannot produce

Adagrasib binds covalently to the cysteine that the G12C mutation puts in the
KRAS protein, so it should do a great deal in a G12C cell line and very little in
a line carrying a different KRAS mutation. The predictions follow that: 436.5
genes moved in A549, which is G12S, against 2,314.5 and 2,612.5 in two G12C
lines, each figure a mean over 30 draws, which is a six-fold spread against a
four-fold spread in the measured data. Trametinib acts further down the same
pathway and should not care which KRAS allele is present, and it is flat across
the same three lines to within 6.5%, so the effect is an interaction between the
drug and the genotype and not a property of one cell line. The model also
declines to invent a response where the drug does nothing: per-gene direction
agreement for adagrasib in A549 is 0.509, which is chance, against 0.729 and
0.782 in the two G12C lines.

A gene consensus has to give adagrasib and trametinib the same answer, so it
cannot produce this contrast at all. That is where the drug-specific evidence
sits. It is not evidence of generalisation, though, because all three lines are
in the training data, and the TP53 gene is a confounder here, being intact in
A549 and mutated in every available G12C lung line, which is part of why the
trametinib control exists.

### Ranking by reversal is close to random, and the reason is measurable

The predicted reversal ranking correlates with the ranking computed from real
measurements at a Spearman rank correlation, which compares two orderings and
runs from -1 to +1 with 0 meaning unrelated, of +0.161, and the model's top 20 recovers 2 of the 20
known lung drugs where chance recovers 3. Running the identical scoring on real
L1000 measurements instead of predictions fails the same way: against the same
signature, known lung cancer drugs land at ranks 237 for bortezomib, 511 for
docetaxel, 828 for pemetrexed and 1,635 for afatinib out of 3,078, and the top of
that list is uncharacterised screening compounds and two corticosteroids. In the
configuration chosen in the baseline's own favour, with the known-drug ranks never
read during tuning, those drugs sit at a median 38th percentile of the 2,564
compounds the method can score, where chance is the 50th. A real experiment does
no better than a prediction, which places the fault in the test.

Why it fails became measurable late on. Take each candidate's 50 most strongly
up-regulated genes and compare those lists across all 630 pairs of candidates.
Unrelated drugs share a mean of 21.2 genes out of 50, against 0.22 for a control
drawn uniformly from each compound's own observed genes, and ribosomal and
translation genes account for two thirds of each pair's overlap. The reversal
score is computed over exactly those lists, so it reads largely the same genes
whichever compound it is handed. Two details keep this honest. It is a family and
not a fixed list, since only RPL12 and RPL26 appear in the top 50 of 90% or more
of compounds, so different drugs draw different members of the same large family.
And the uniform control ignores that highly expressed genes reach any such list
more easily, so it shows the lists are not random and bounds the effect from
below without sizing it exactly. The method is in
[docs/shared_head.md](docs/shared_head.md).

### What the 36 are, and what decided them

The one-per-mechanism rule shapes the list more than the scores do, and three
independent observations say so. Of the 36 candidates in the completed run, only
17 oppose the disease signature at all, which is the direction a reversal
candidate is supposed to have. Three compounds score better on reversal than
any compound in the shortlist does and none of the three was selected. And
chloramphenicol was seated with the most positive score in the run, entering as
the representative of its mechanism class. The first and third of those come
straight out of `results/full2201/candidates.csv`. The middle one does not: it
rests on the 905-row table of every scored compound, which lives on the cluster
and is not in this repository, so the three compounds are named in that run's
report and not in any file here, and a clone cannot check the claim.

How much of the turnover between the submitted shortlist and this one comes from
the extra screening was settled by experiment and not by argument. Only 8 of the
submitted 36 survive the full run. Running the current selection code on the
frozen 418-compound pool, holding the compounds fixed and changing only the code,
keeps 22 of 36. That rerun also happened on the cluster, so the 22 is read back
from its output and not recomputed here. The code change alone therefore replaced
14 candidates and screening the rest of the library replaced a further 14, so
neither one explains the turnover by itself. The operative code change is a fix
to the pathway-coherence score, which
returned exactly 0.0 for all 36 rows of the submitted table and now spans 0.0 to
1.0 across 26 distinct values.

One limit on all of this is worth stating plainly: the selector writes no account
of why it rejected anything. 905 compounds were scored and 36 selected, and the
rejection file comes out with a single newline in it, so why pantoprazole was not
seated cannot be recovered from the outputs at all. Two separate attempts to
explain individual exclusions both had to guess.

### How much the literature verdicts can be trusted

#### The noise floor, measured before anything was attributed to a change

The keyword rule that decided which retrieved papers count, by asking whether the
title or abstract names the drug and names a lung term, was run twice on
byte-identical records with an identical prompt. It gave a different verdict on 2
of 36 compounds, and on up to 5 of 36 under other conditions tested the same way.
Any comparison of that size is therefore indistinguishable from the rule
disagreeing with itself, so every figure below counts only compounds whose
verdict is stable across both draws of both arms being compared. Two arms that
replace the keyword rule with a model judging relevance are stable 36 of 36.

#### What then changed, and what did not

Replacing the keyword rule with a model judging relevance moves 6 verdicts, 5 of
them downward. That direction is the result: of the 175 records the keyword rule
had kept, the model judges 98 to support the hypothesis, 59 to be irrelevant to
it, and 18 to argue the other way while being counted in favour. Amantadine's
weak verdict rested on 8 records and not one of them survives.

Giving the planner one extra query per compound, aimed at mechanism and target,
added 271 records of which 70 support the hypothesis, but only 8 of those are
about the compounds themselves. Not a single verdict moved in the headline arm,
and in the arm that also admits class-level papers 4 moved against a noise floor
of 3, so that is marginal at best. This is a clean
negative result about one more keyword query of the kind this planner writes, and
not a finding that retrieval does not matter, since embedding search with
reranking is untested here.

Letting the assessing step read whole abstracts instead of the first 600
characters moved 6 verdicts, every one upward, on record sets that did not change
at all. The median abstract in this corpus is 1,703 characters, so the shorter
setting was removing the end of each abstract, which is usually where results are
stated. What is distinctive here is the direction and not the size. Measured at
the same abstract length so that only one thing differs, the relevance change
moves 5 verdicts and the abstract length moves 6, which are the same size, so
neither is the larger effect. But the relevance change moves verdicts both ways
while abstract length moves all six the same way, and a uniform direction is
systematic in a way that noise is not. It does not establish that the
longer-abstract verdicts are the right ones, only that the assessing step was
responding to material it had not been shown before. The page size that decides
how many records each query returns matters for borderline compounds too, which
the capecitabine case below shows.

Finally, letting the literature remove candidates changes nothing. The rule is
deliberately one-directional, since published evidence may only strike a compound
out and never promote one. The reason is visible in the strong tier itself: every
one of the six compounds that drew a strong verdict is a cancer drug, five of them
approved in the United States and four of those for lung cancer specifically, so a
term rewarding published evidence would turn a repurposing screen into a detector
of drugs already in use. None of the four matches A549's genotype, which is worth saying because a strong
verdict here means strong published literature about the drug in lung cancer and
not a good bet in this particular cell line. On a corpus with search effort held equal
across all 36 compounds, the rule removes exactly one, caffeine. Reading the four
records that carried caffeine's opposition, three are population studies of
whether coffee drinkers develop lung cancer, which is a different question from
whether the compound perturbs an established tumour. Counting only records that
answer the question asked, with the filter applied to supporting and opposing
records alike so that it can create a veto as readily as remove one, nothing is
removed at all.

### An outside check, using library subject headings

Everything above is the pipeline being measured against itself. The National
Library of Medicine attaches subject headings to indexed papers through a
separate process, so those headings are an outside opinion about what each cited
paper is actually about. Every citation behind the 36 verdicts was checked
against them, with no model involved and nothing spent.

The verdict tiers are not arbitrary with respect to that outside opinion.
Citations catalogued as being about both the compound and lung cancer are 52% of
the indexed citations behind strong verdicts, 39% behind plausible and 13% behind
weak. That ordering is the main positive result, and it is also the strongest
caution available here, because even at the top only about half of the strong
tier's checkable citations are catalogued as being about both things.

Three limits travel with it. A heading says what a paper is about and not which
way it points, so a paper arguing that saquinavir is not worth pursuing in lung
cancer passes the check exactly like one arguing the opposite. A third of the 175
citations, 59 of them, carry no headings at all, mostly because they are 2026
papers their journals have not yet had indexed, and those are reported as
uncheckable and never as failures. And 42 of the 116 indexed records were indexed
by algorithm instead of by a person, so the premise that this is human work holds
for about half of them.

The check also found one genuine retrieval failure. Capecitabine came out with
essentially no evidence, and searching by heading returns 153 records, of which
114 are lung metastases from other primary cancers, which is capecitabine's
actual indication and not evidence about lung adenocarcinoma. Reading the other
39 turns up 9 phase II trials of capecitabine combinations in advanced
non-small-cell lung cancer. The agent's own query was not at fault: rerunning it
returns 116 records and all 9 trials are among them. The agent kept only the
first 8 records the query returned, and all 8 are from 2025 and 2026. For six of
the eleven compounds with no evidence the absence is real, and no indexed paper
anywhere is catalogued as being about the compound and about lung cancer.

## 5. What this does not establish

This is a computational screen and nothing in it has been near a cell. Seven
limits are worth holding in mind. The scope is KRAS-driven lung adenocarcinoma
specifically, since the ground-truth dataset contains no EGFR-mutant lung line.
The genotype result is confounded by TP53 as described above. The control cells
the model is shown are the deepest-sequenced fraction of the culture and not a
random sample, which the prompt format forces. A transcriptional prediction says
nothing about pharmacokinetics, toxicity or achievable dose, so the clinical dose
gate can rule candidates out and never in. Checking candidates against published
literature is biased toward well-studied drugs, which are also the drugs most
likely to sit in the model's training corpora. Cells in a dish are not tumours,
so applying any of this to a signature built from patient tissue is extrapolation
however carefully it is dressed up. And every target-driven step can only look
where the curated annotation points, which is a problem precisely because a
repurposing hypothesis is interesting when it rests on an activity the annotation
does not record.

One further limit belongs to the agent and is easy to miss. Its relevance
judgements are self-consistent, agreeing with themselves on 96% of records, and
the arms above differ by more than the noise floor. But no human label has ever
been scored against them, so consistency is all that has been shown. A blind
sheet of 76 records across four compounds is prepared for that measurement and
carries no model output. Each of these is stated at greater length in
[docs/method.md](docs/method.md#limitations-stated-up-front).

## 6. Running it

Four tiers, cheapest first. Tier 0 works from a clone in under a minute with no
graphics processor, no data download, no API key and no third-party package,
being pure standard-library Python. It recomputes the benchmark headline from the
committed per-compound table and redraws its figure from exactly those values, so
no number in that figure is typed by hand. Read the comments in the block below
before comparing its output against the findings, because two of the figures it
prints answer a different question from the ones the findings argue from, and the
drug-blind baseline that the headline comparison needs lives in Tier 2.

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing

# Recompute every benchmark number from the committed per-compound table.
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> sixteen KEY=VALUE lines, so the next command can eval them. The ones
#      quoted in this file are:
#        N=372  DIRECTION=0.887  AUROC=0.891  SPEARMAN=0.533  TOP100=0.910
#        CHANCE=0.517  MAJORITY=0.594  BEAT_MAJORITY=0.87
#        FAIL_COUNT=50  WORST=-0.546
#      Two of the lines are easy to misread. MEDIAN_MARGIN=0.251 is the margin
#      over the majority-direction baseline and NOT the +0.051 margin this file
#      argues from, which is over the drug-blind baseline and comes from
#      scripts/32_agnostic_baseline.py in Tier 2. And MAJORITY and CHANCE are
#      the two weak baselines, so the figure this redraws is the 0.887 against
#      0.517 comparison, not the 0.887 against 0.835 one the findings use.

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

# Recompute the three evidence arms of the SUBMITTED 36. No network, no key.
python3 scripts/31_pubmed_arm.py
#   -> 3/4/3/26 served by Europe PMC, 4/11/2/19 by PubMed, 5/12/5/14 by PubMed
#      with target-level sources admitted. None of these is the 6/13/6/11 in
#      the table above, which belongs to a different and later shortlist: these
#      three arms assess the 36 candidates chosen from the first 1,000
#      compounds, and 6/13/6/11 is the 36 chosen once all 2,201 had been
#      screened. Count that one yourself from results/full2201/evidence.json.
```

`results/README.md` says what each committed table is and which run produced it.

Tier 1 runs the test suites and the pipeline validation, needing five packages
and no network: `pip install numpy pandas scipy rdkit langgraph`, then
`for t in tests/test_*.py; do python3 "$t"; done`. Eight suites cover the scoring
path, the agent graph with the network and the model stubbed out, compound
identity across sources, both sets of benchmark metrics, the recomputed
pseudobulk contrast, the selector's guarantee that it cannot degenerate into
taking the top N, and the scorer end to end over a fixture whose answers are
known.

Tier 2 rebuilds the inputs or runs the evidence agent, and needs
`pip install -r requirements.txt`. Rebuilding the library and the signature needs
the network but no graphics processor. The drug-blind baseline belongs here too,
since it reads the Tahoe ground-truth tables:
`python3 scripts/32_agnostic_baseline.py`. The evidence agent is the one step
that costs money and needs an Anthropic API key. Budget between thirty-five and
ninety minutes for 36 candidates, and the spread is not uncertainty: the ninety
came from a rehearsal against Europe PMC while that service was degraded, at 130
to 160 seconds a candidate, and the thirty-five from the completed run against
PubMed when it was healthy. Which index serves the pass, and how it is behaving
that day, is most of the difference. Run
`python3 scripts/29_pmc_health.py` first, which costs nothing and reports whether
the literature service is answering properly.

Tier 3 runs the screen itself, which needs a graphics processor once and then a
cluster, and `bash scripts/freeze.sh` afterwards to rescore, reselect and redraw
from the cache the screen wrote. The commands, the Slurm job files and the
operating notes are in [docs/running.md](docs/running.md).

## 7. Where things live, and what comes next

`cellgemma_screen/` is the Python package holding the parts worth testing on
their own: prompt construction, scoring, candidate selection, chemical identity,
and the evidence agent with its literature retrieval. `scripts/` are the runnable
steps, numbered roughly in the order they execute. `tests/` holds the eight
suites. `results/` holds every committed table, with `results/README.md`
recording which run produced each one, `results/full2201/` the completed screen's
shortlist and dossier, `results/submitted_1000/` the earlier 1,000-compound
shortlist it is compared against, and `results/baselines/` the drug-blind
comparison.
`experiments/` holds two investigations that were run against the pipeline's own
output and are committed because this README quotes them. Every figure in `docs/`
is generated by a script and none is drawn by hand. The file-by-file listing,
with what each script needs in order to run, is in
[docs/method.md](docs/method.md#layout), and the handful of engineering problems
worth keeping, each of which would cost somebody else an evening, is in
[docs/engineering_notes.md](docs/engineering_notes.md).

Four things would change what the shortlist means. Somebody has to dose cells
with these compounds in a KRAS-mutant lung line and measure what happens, which
is not computational and is why it is not on this list. Scoring CellGemma at 5
micromolar as well as 0.5 would separate a dose artefact from a model failure,
since the L1000 comparison runs at 4 to 10 micromolar and the arms are matched on
cell line and signature but not on dose. Repeating the benchmark in a G12C line
would show whether the agreement is a property of the model or of one unusually
well-profiled cell line. And copying the measured response of each compound's
closest structural analogue in Tahoe is the one baseline a reviewer asked for
that is still unrun, and it would measure directly what chemical memorisation
alone buys. The response to that review, with both criticisms answered in full
and the places this repository does not escape them, is in
[docs/response_to_review.md](docs/response_to_review.md).

## 8. Citations and licences

The code is released under the **MIT licence**, in [LICENSE](LICENSE), and
[CITATION.cff](CITATION.cff) says how to cite it. The data it draws on is not MIT
licensed and the conditions differ by source, so the full table, with every
licence checked against the dataset page itself, is in
[docs/licences.md](docs/licences.md). Three conditions bear
directly on this repository and all three are satisfied here.

ChEMBL is share-alike under CC BY-SA 3.0, which means a redistributed adaptation
has to carry the same licence. No library file is redistributed, since `data/` is
excluded and `scripts/02a_fetch_approved.py` fetches the library at run time. Two
committed tables do carry derived values and are labelled accordingly: the two
shortlists, `results/submitted_1000/FINAL_candidates.csv` and `results/full2201/candidates.csv`,
each have a `skeleton` column computed from the ChEMBL structure, so both are
**redistributed under CC BY-SA 3.0**, as stated in
[`results/README.md`](results/README.md), and that condition travels with them to
anyone who adapts them further. The Drug Repurposing Hub annotations may not be
repackaged commercially, and only two Hub-derived columns appear in those tables,
which is attribution under CC BY 4.0 and well short of repackaging the catalogue.
Europe PMC allows 10 requests per second and this project sends one query at a
time behind a model call, far below that, though a parallel version of the agent
would need a limiter.

CellGemma itself is released under Apache 2.0, and the one condition that bears
on this work is a stated limitation on its model card and not a licence term:
**CellGemma is for research only and must not be used for clinical diagnosis.**
Nothing here is a clinical claim, and the shortlist is a set of hypotheses to
test in cells.

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.
