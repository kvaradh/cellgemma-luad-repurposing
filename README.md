# CellGemma LUAD repurposing screen

**Author:** Kavin Varadharajulu (sole author)

## Abstract

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served. Around one in eight non-squamous lung cancers carries the G12C mutation,
the two drugs approved against it shrink tumours in fewer than half of patients
and buy roughly a month and a half before the disease progresses, and for every
other KRAS mutation there is no targeted treatment at all. Finding something
that already exists and works would be worth more than finding something new,
because an approved drug has already cleared safety in humans.

The usual way to look is signature reversal. A disease leaves a characteristic
pattern in which genes are turned up or down, and the idea is to find a drug
whose effect on those same genes runs the opposite way. Doing that for real
means treating cells with each drug and sequencing them. The largest public
collection of such experiments, called L1000, covers only part of the approved
pharmacopoeia, and more than a third of the approved drugs in this project's own
library have never been profiled in either L1000 or the single-cell dataset used
here. So the compounds worth testing have to be chosen before anything is known
about them, which is the bottleneck this project is about.

CellGemma is a model trained on large single-cell experiments to predict how a
given cell line responds to a given drug, returning the set of genes whose
expression changes. If its predictions are close enough to reality, they can
fill in the measurements nobody has made, and a whole library of approved drugs
can be screened computationally for a tiny fraction of the cost of the bench
equivalent. That is the hypothesis this project tests: not whether the model is
accurate in the abstract, but whether it is accurate enough to choose what to
put in a dish.

Testing it needed a ground truth, so the predictions were compared against the
Tahoe-100M dataset, which contains real drug experiments in the same cell line
and had never been used this way before. The predictions agree with measured
responses gene by gene, and they reproduce a real effect that depends on the
exact KRAS mutation a cell carries, which is a demanding thing to get right.
Ranking compounds by how well they reverse the disease signature, however, turns
out to be close to random. Repeating that ranking using real laboratory
measurements instead of predictions is no better, which places the fault in the
ranking method rather than in the model. The shortlist was therefore built by
spreading across drug mechanisms and chemical families instead of taking the top
of a list, and 1,000 of the 2,201 compounds have been screened so far.

Deciding whether any of those candidates is worth a bench experiment means
reading the literature, and that is harder than it sounds, because a genuine
repurposing candidate is by definition one nobody has written about. Asking "is
there published evidence this drug works in this disease" rewards drugs that
have already been tried. So the agent is built to keep two questions apart
rather than collapse them into that one: does the drug engage its target, which
is settled pharmacology, and does that target matter in this disease, which is
published independently of any drug. It is barred from treating "already in
trials for lung cancer" as evidence, since that is the signal being validated
and cannot also be an input. The two kinds of source are retrieved, verified and
labelled separately, and a paper that names only the target is reported as
evidence about the target rather than about the drug. The run that produced the
candidate dossier below asked the drug-level question only; a second run over
the same 36 candidates exercised the target-level half, and both are reported.
The agent itself is built with LangGraph as a loop with explicit state. It
plans a search, retrieves papers from Europe PMC, checks that each
paper actually supports the claim before it counts, judges the evidence,
criticises its own judgement, and decides whether to search again. It was then
measured rather than demonstrated: against a single-pass baseline, against a
panel of drugs with known answers fixed before anything ran, and for whether it
gives the same verdict when asked the same question repeatedly. It never
fabricated a citation across more than a hundred assessments, and its verdicts
are reproducible where the evidence is solid and unstable exactly where a
careful reader would also hesitate.

Of the 1,000 compounds screened, 418 produced predictions detailed enough to
rank at all, a limit of the method's reach rather than of the screen. From
those, 36 were taken forward, spread across 36 distinct drug mechanisms and 36
chemical families, with the number set by what the literature pass costs to run
rather than by any natural cut-off. Of those 36, 3 have strong published
support, 7 have some, and 26 have essentially none, which is an absence of
evidence rather than evidence against. None of this is validation. Validation
means treating cells and measuring what happens, and that is what these 36 are
for.

<sub>Clinical figures from [*Targeting RAS in Lung Cancer: Where KRAS G12C Stands
in 2026*](https://ascopost.com/articles/2026/12-december/targeting-ras-in-lung-cancer-where-kras-g12c-stands-in-2026/)
(CodeBreaK 100/200 and KRYSTAL-1/12). Every figure about this screen is computed
from the committed tables, not typed in.</sub>

### Results at a glance

Every number here is computed from a committed table by
`scripts/25_summarise.py`, not typed in, and each row carries its own caveat
because none of them should be quoted without one.

| What was measured | Result | What it does not say |
|---|---|---|
| Gene-direction agreement against measured Tahoe responses, 372 compounds | **0.887**, against 0.517 shuffled and 0.594 for always guessing the majority direction | 50 of the 372 fall below the majority baseline, worst at 0.546 below, so the tail travels with the median |
| Drug identity: does a prediction retrieve its own measurement? | **0.595** mean, 0.643 median over 371 compounds, where 0.5 is nothing drug-specific | a second plate of the same real experiment scores 0.611, so this is the ceiling, not a shortfall |
| The KRAS-allele effect, adagrasib across three lines | predicted 436 / 2,314 / 2,612 genes moved, a six-fold spread tracking the allele; trametinib, which acts downstream, is flat at 6% | all three lines are in the training data, so this is recall of a real effect rather than generalisation |
| Ranking compounds by signature reversal | near random, and it correlates with the same statistic from real experiments at **r = +0.161** | a real L1000 experiment put through the same scoring fails the same way, so this indicts the method rather than the model |
| Screen coverage | **1,000 of 2,201** compounds, of which **418** moved enough signature genes to be rankable | the 582 excluded are mostly non-oncology drugs that barely move these genes; unrankable is not a score of zero |
| The shortlist | **36 candidates across 36 mechanism classes and 36 scaffolds**, of which only 5 would have been picked by ranking on reversal score | roughly half the panel's composition is the diversity constraint rather than the model's scoring |
| Literature assessment of those 36 | **3 strong, 7 partial, 26 essentially nothing**, with **zero fabricated citations across 108 assessments** | the verdict is an annotation on the citations and moves by one notch between runs on identical evidence |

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

That gap is measured in this repository rather than quoted. Of 2,427 launched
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
time rather than a wasted query. CellGemma, released on 1 December 2026, changes
what is possible there because it takes a SMILES string and so can score any
compound with a structure, measured or not. That removes the cap only if the
predictions carry information specific to the drug, rather than recalling the
datasets the model was fine-tuned on or reproducing a generic drug response.
Nobody has published an answer to that.

![What a repurposing candidate looks like](docs/reversal_concept.svg)

This repository therefore does two things that need each other. It screens, and
it measures whether the screen means anything. A hit list from an unvalidated
oracle is not a result, and validating the oracle needs predictions and
measurements for the same compounds in the same cells, which this design has.
The longer form of the clinical picture and the case for repurposing is in
[docs/background.md](docs/background.md); the coverage figures above come from
[the coverage argument](docs/results.md#3-coverage--measured-and-it-is-the-real-argument).

## 2. The technical approach

**The whole method on one page.** Section 3 walks through this diagram stage by
stage, and [docs/method.md](docs/method.md) is the same thing in full detail.
The two other figures in this README explain an idea rather than report a
result; the result figures are in [docs/results.md](docs/results.md).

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
cells sampled three times each, and the 30 draws are aggregated rather than
trusted individually.

Which control cells are used is not a free choice. The model requires a context
of exactly 1,000 expressed genes, and most sequenced cells do not reach that
depth, so 66 of 86 candidate cells were rejected and the screen runs on the
deepest-sequenced quarter of the pool. That is a real limitation and it is
stated with the results rather than buried: these are the most transcriptionally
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
produces are rejected with that reason recorded, rather than being ranked low
and quietly surviving.

Not every compound gets a score. If a compound moves too few of the signature's
genes, the statistic has nothing to work with and the compound is unrankable
rather than scored at zero. That happened to 582 of the 1,000 screened, which is
58%, and it is a finding about how far the method reaches rather than a
pipeline fault: much of the library is non-oncology medicine that barely moves
these genes at all. An unrankable compound is never treated as a compound that
failed.

### From scores to a shortlist

Ranking the survivors and taking the top of the list is the obvious thing to do
and the benchmark shows it does not work, so the shortlist is built differently.
Candidates are taken round-robin across mechanism classes, with at most one
compound per chemical scaffold, and the predicted response is one input among
four rather than the sort order. The weighting is deliberately capped so the
reversal score cannot grow back into the dominant term and turn the selection
into the ranking it replaced.

That produced 36 candidates across 36 distinct mechanism classes and 36
scaffolds. Five of those 36 would also have been chosen by ranking on reversal
score alone, which is the clearest statement of how much the two approaches
disagree, and it is reported rather than left implicit.

### From a shortlist to an assessment

![Evidence agent architecture](docs/agent_architecture.svg)

Each candidate then goes to the evidence agent, which asks whether there is
published support for the mechanism being plausible in lung adenocarcinoma. It
is a loop with explicit state: plan a query, retrieve from Europe PMC, verify
that each retrieved paper genuinely mentions the compound or its target before
it is allowed to count, assess the verified evidence, criticise that assessment,
and either stop or search again, up to three rounds. A paper the verifier
rejects never reaches the model, and the model may cite only what it was given.

The output is a dossier of citations per candidate, and the STRONG to
INSUFFICIENT_EVIDENCE verdict beside it is an annotation on that evidence rather
than the finding. That is a measured decision, not modesty: the agent's weakness
is confidence rather than search, and the same evidence put to it repeatedly
returns the same label about 86% of the time, moving by one notch on exactly the
borderline cases where a careful reader would hesitate too. The citations are
the deliverable; the label is a summary of them.

### How the agent was tested, and why the loop was kept

This is the part of the project that answers the class, so it is worth being
exact about what was measured and what it showed.

The loop is a ReAct cycle with explicit state. The model reasons about what to
search for, a tool acts, the result comes back as an observation, and the model
decides whether that is enough or whether to search again. What makes it
testable rather than decorative is that the state is explicit and every citation
passes a deterministic check before it can be used. The agent layer is
orchestration rather than deep learning; the model-level contribution of this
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
rather than noise: more searching surfaces marginal literature, and marginal
literature lifts decoys.

So the loop was still chosen for the shortlist, deliberately, and the reason is
that the evaluation and the shortlist are different jobs. The evaluation
measures classification, where extra searching hurts because for most drugs thin
evidence is the right answer. The shortlist needs recall: for a candidate nobody
has studied, the cost of missing the one real paper is much higher than the cost
of reading three more. The loop's measured weakness is confidence rather than
searching, it finds the right papers and then overstates the label, which is
exactly why the dossier of citations is the deliverable and the verdict is an
annotation on it.

**The panel's own limitation is the most useful thing the evaluation produced.**
An AUROC against approval status cannot score a repurposing hypothesis. The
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
reached the model, with every one of the movers resting on thin evidence at a
mid-scale verdict. Reproducible where the evidence is good, shaky exactly where
a careful reader would also hesitate.

### What is in the repository

The code is a Python package, `cellgemma_screen/`, holding the parts that are
worth testing on their own: prompt construction, scoring, the candidate
selection, chemical identity, and the evidence agent with its Europe PMC
retrieval. Around it, `scripts/` are the runnable steps, numbered roughly in the
order they execute, from building the library and the disease signature through
the screen itself to the measurement scripts that ask whether any of it means
anything. `tests/` holds eight suites that run with no GPU and no API key.
Committed results live in `results/`, with `results/README.md` recording which
run produced each table, and every figure in `docs/` is generated by a script
rather than drawn. The full file-by-file listing, with what each one needs in
order to run, is in [docs/method.md](docs/method.md#layout).

### What this does not establish

Six limits are worth having in mind before reading any of it. The screen is
KRAS-driven lung adenocarcinoma rather than lung adenocarcinoma, because the
ground-truth dataset contains no EGFR-mutant lung line. The genotype result is
confounded by TP53, which is wild type in A549 and mutated in every G12C lung
line available, which is exactly why the trametinib control is there. The
control cells the model is shown are the deepest-sequenced fraction of the
culture rather than a random sample of it, forced by the prompt format. A
transcriptional prediction says nothing about pharmacokinetics, toxicity or
achievable dose, so the clinical dose gate can only rule candidates out and
never in. Checking candidates against published literature is biased toward
well-studied drugs, which are also the ones most likely to sit in the model's
training corpora. And cells in a dish are not tumours, so applying any of this
to a signature built from patient tissue is extrapolation however carefully it
is dressed. Each of these is stated at greater length in
[docs/method.md](docs/method.md#limitations-stated-up-front).

## 4. Running it

Four tiers, cheapest first. **Tier 0 works from a clone in under a minute with
no GPU, no data download, no API key and no third-party package** -- it is pure
standard-library Python -- and it reproduces every headline number in this
README. Each tier after that buys something the one before it cannot do.

### Tier 0 — check the results from a clone, in a minute

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing

# 1. Recompute every benchmark number from the committed per-compound table.
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> N=372  DIRECTION=0.887  AUROC=0.891  SPEARMAN=0.533  TOP100=0.910
#      MEDIAN_MARGIN=0.251  FAIL_COUNT=50  WORST=-0.546
#   Those are the numbers quoted at the top of this file. Nothing is typed in:
#   they are computed from the 372 rows beside them.

# 2. Redraw the benchmark figure from exactly those values.
eval "$(python3 scripts/25_summarise.py \
          --benchmark results/benchmark_vs_tahoe.csv \
          --majority  results/majority_baseline.csv)"
python3 scripts/17_benchmark_figure.py \
    --n "$N" --n-available "$N" --direction "$DIRECTION" \
    --direction-chance "$CHANCE" --direction-majority "$MAJORITY" \
    --majority-n "$N" --median-margin "$MEDIAN_MARGIN" --auroc "$AUROC" \
    --spearman "$SPEARMAN" --top100 "$TOP100" --beat-majority "$BEAT_MAJORITY" \
    --fail-count "$FAIL_COUNT" --worst "$WORST" \
    --magnitude-quartiles "$MAG_QUARTILES" --magnitude-margins "$MAG_MARGINS" \
    --magnitude-r-direction "$MAG_R_DIRECTION" --magnitude-r-gene "$MAG_R_GENE" \
    --magnitude-n "$N" --as-of "$(date -u +'%d %b %Y')"
#   -> wrote docs/benchmark_results.svg
#   --n-available is how many compounds have USABLE ground truth, which is 372,
#   not the 376 the arm ran: four have none and are named rather than dropped.
#   Passing 376 here produces a caption saying the arm is still filling.

# 3. Redraw the explainer figures, which take no numbers at all.
python3 scripts/make_concept_figures.py
```

`results/README.md` says what each committed table is and which run produced
it. Everything in `results/` is one generation -- the complete benchmark arm --
because quoting two generations side by side is how a figure ends up
contradicting a number.

### Tier 1 — run the tests and the pipeline validation

```bash
python3 -m pip install -r requirements.txt   # numpy, pandas, scipy, rdkit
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

### Tier 2 — rebuild the inputs, or run the evidence agent

Rebuilding the library and the signature needs the network but no GPU:

```bash
python3 scripts/02a_fetch_approved.py          # ChEMBL approved small molecules
python3 scripts/02_build_library.py            # desalt, InChIKey-dedup, tier A/B/C
python3 scripts/06_build_signature.py          # TCGA-LUAD tumour vs normal
python3 scripts/13_repurposing_hub_library.py  # curated MoA and target
```

The evidence agent needs an Anthropic API key in the environment. It is the one
step that costs money. **Measured in a rehearsal on 16 December: 130-160
seconds per candidate, so budget about an hour for 24**, not the ten minutes a
per-call estimate suggests. A warm retrieval cache barely helps, because the
loop writes a new query each round and a new query is a cache miss by
construction -- the cache makes the two evaluation arms comparable, it is not a
speed-up.

```bash
python3 scripts/29_pmc_health.py                                   # check first, costs nothing
python3 scripts/05_evidence.py --panel assets/evidence_panel.csv   # the evaluation
python3 scripts/05_evidence.py --candidates results/candidates.csv \
    --arm graph --use-targets \
    --out results/evidence.json --dossier results/dossier.md
```

**Check the literature service before starting, because the hour is wasted if
it is down.** `scripts/29_pmc_health.py` sends four queries whose literature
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
pipeline rather than a gate.

`api.anthropic.com` is blocked from the UCSF cluster's proxy, so this runs on a
laptop, never on a compute node.

**Expect to run this pass twice.** Europe PMC was intermittently returning 503
on 16 December -- whole stretches of queries failing, not isolated requests --
and one of three rehearsal candidates was lost to it. That is what the journal,
the `ERROR` rows and the retry-on-resume exist for: the second run costs only
the candidates that failed. Budget the time for two passes rather than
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
column rather than silently running without it.

What a reader has to keep in mind when reading a dossier produced that way:
**a paper that names only the target is not evidence about the compound.** The
dossier heads the two groups separately, names the symbol that kept each
target-level source, and says so outright when *every* source for a candidate
is target-level -- in that case the mechanism is an inference from the target
rather than an observation about the drug. The model is told the same thing in
the prompt, beside each such citation, because otherwise it will write "drug X
does Y [3]" from a paper that never mentions drug X.

Gene symbols are matched on word boundaries, and symbols of four characters or
fewer case-sensitively. This is not fussiness: a plain substring test rescues
`MET` from *metastasis* and `ACE` from *surface*, and it inflated the measured
gain by about a tenth before it was fixed. `tests/test_agent.py` pins it, along
with targets-off reproducing the previous behaviour exactly.

**It is safe to interrupt and rerun.** Each candidate is journalled to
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
`resolve_journal()` rather than inside `main()` so `tests/test_agent.py` can
assert it; all three of these regressions were silent, and two of them read as
reassurance.

A candidate whose call fails -- a refusal, a Europe PMC outage, an unparseable
reply -- is recorded with verdict `ERROR` and **excluded from every metric**,
because scoring a failed search as "no evidence found" would turn an outage
into a finding. The model is pinned to `claude-opus-5`: `claude-opus-5-5`
refuses on thin retrieved literature, which is what an under-studied
repurposing candidate looks like, so its refusals land on exactly the compounds
this pass exists to examine.

### Tier 3 — run the screen itself (GPU, and then a cluster)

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

**`freeze.sh` needs the cache and will refuse to start without it**, naming each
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

**What has and has not been exercised:** `freeze.sh` and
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
- **Nobody types a number.** Figure scripts take their values as arguments;
  `25_summarise.py` computes those values from the result tables and emits them
  as shell variables. There is no step where a wrong number can be pasted in.

### Notes for anyone working on this tree

A handful of things that would cost someone else an evening, kept because they
generalise beyond this repository.

**A failure that does not look like one is the expensive kind.** Europe PMC
answers a degraded request with records whose abstracts are empty rather than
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

**A number nobody types cannot drift, and a count that is filtered before it is
written is invisible downstream.** The screened fraction in every candidate row
is derived from the library file rather than passed as an argument, and the
scorer records how many compounds it was given on every row it keeps, because
it drops the unrankable ones before writing and a reader of that table would
otherwise have no way to know anything was excluded.

**Three casing conventions for drug names are live at once** across these
sources: the screen writes `PEMIGATINIB`, the Repurposing Hub writes
`abacavir`, the scored benchmark tables write `Adagrasib`. Every drug-name join
goes through one key function and every gene-symbol comparison through another,
deliberately opposite, because lowercasing a short gene symbol turns it into an
English word and `MET` then matches *metastasis*. A join that matches nothing
at all is a hard error that prints a sample of names from each side: partial
annotation is normal, total failure is a bug, and a pipeline that is orderly and
wrong is worse than one that crashes.

**A shell that waits on `pgrep -f "05_evidence.py"` waits on itself,** because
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
- **Stage explicit paths rather than `git add -A`.** Several sessions wrote to
  this checkout at once; a blanket add sweeps another session's in-flight files
  into the commit.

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
taking it, rather than predicting it from a mechanism. The weakness of that
design is the mirror image of this one. Relevance is not in question;
confounding is everything -- people who take a drug differ from people who do
not, in their comorbidities, their access to care and their reasons for being
prescribed it, and the whole difficulty of the design is separating a drug
effect from the reason it was prescribed.

The two approaches are sequential rather than competing. Mechanism-based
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
choice, sensitivity analyses for unmeasured confounding -- rather than a script
to be added to `scripts/`. And a careless version is worse than none, because
an uncontrolled association would read as external validation while being an
artefact of who gets prescribed what. It belongs in this list as the thing that
would most change what the shortlist means, and as something that would take a
collaborator with that data and that training.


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
