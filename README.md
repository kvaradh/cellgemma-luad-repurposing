# CellGemma LUAD repurposing screen

**Kavin Varadharajulu** (sole author)

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served: about one in eight non-squamous lung cancers carries the G12C mutation,
which puts a cysteine at position 12 of the KRAS protein, the two approved drugs
against it help fewer than half of the patients who take them, and no targeted
treatment exists for any other KRAS mutation. A drug already approved for
something else would be a cheaper answer than a new molecule, having cleared
safety testing in humans already. This repository screens 2,201 approved drugs
for that role by predicting what each would do to lung adenocarcinoma cells, and
spends most of its effort measuring whether a prediction of that kind can be
trusted at all. Nothing here has been tested in cells. The 36 candidates it ends
with are hypotheses and nothing more.

The long version of everything below, with the full argument and every caveat
attached to every number, is [docs/report.md](docs/report.md).

## 1. The gap

Finding a repurposing candidate usually means signature reversal. A disease
pushes thousands of genes up or down, and a drug producing the mirror image of
that pattern may nudge sick cells back toward health, so the search becomes a
comparison of two lists. The limit has never been the idea; it is the catalogue.
A drug can only be scored this way once somebody has physically treated cells
with it and sequenced them, and 806 of this project's 2,201 approved small
molecules have no structural match in LINCS, the largest public collection of
measured drug responses. Read that as an upper bound: two further training
datasets could not be reached from the container that built the library, so the
accurate claim is unseen by LINCS and Tahoe, not absent from the literature
entirely. Counted from the other side, only 19% of launched drugs have a
quality-passing profile in A549, the lung adenocarcinoma cell line used here.

[CellGemma](https://huggingface.co/google/cellgemma-e4b), released on 1 December
2026, predicts how cells respond to a compound from its chemical structure alone,
so it can score a drug nobody has ever measured. Whether those predictions carry
enough drug-specific information to decide what goes into a dish is the question
this project set out to answer, and nobody had published one.

## 2. The approach

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

A disease signature is built from 58 TCGA lung adenocarcinoma patients with
matched tumour and normal tissue. A library of approved drugs comes from ChEMBL,
shuffled under a recorded seed so that an unfinished screen is still an unbiased
sample. CellGemma is prompted with real untreated A549 cells and one drug at a
time, 30 predictions per compound, and returns the expression changes it expects.
Those predictions are scored against the signature and several other properties,
a shortlist is chosen across mechanisms instead of off the top of a ranking, and
each shortlisted compound goes to a literature agent built with LangGraph that
plans a search, retrieves papers, verifies that each one genuinely names the
compound, and judges what survives. The band under the figure is what decides
whether any of it means anything: two baselines and two controls, described in
[docs/method.md](docs/method.md). Everything after the cached predictions is
arithmetic and runs on a laptop in minutes.

## 3. What I measured

Each row names the file or script it comes from, and the second column is not
optional; none of these numbers should be quoted without it.

| Result | What travels with it |
|---|---|
| Gene-direction agreement against real Tahoe-100M measurements, median **0.887** over 372 compounds against **0.835** for a predictor that never sees which drug was applied; paired, the margin is **+0.051**, interval +0.039 to +0.060 (`scripts/25_summarise.py`, `32_agnostic_baseline.py`) | the margin is real and it is small. CellGemma loses outright on 34% of compounds, and the two sides are not scored on identical gene sets. The flattering version, 0.887 against 0.517 for shuffled labels, shows only that the output is not noise |
| Predictions track which KRAS mutation a cell line carries: adagrasib moves 436 genes in A549, which is G12S, against 2,314 and 2,612 in two G12C lines, six-fold against four-fold measured, while trametinib acting downstream stays flat to within 6.5% (`results/genotype_scored.csv`) | a drug-blind baseline cannot produce this, so it is where the drug-specific evidence sits. All three lines are in the training data, so this is faithful recall and not generalisation, and TP53 status differs across them |
| Ranking compounds by signature reversal is close to random, Spearman **+0.161** against the measured ranking (`scripts/17_connectivity_vs_measured.py`) | the identical scoring on real laboratory measurements fails the same way, putting the fault in the method and not the model. Hence the cap holding reversal to 15% of the selection score. Its inputs are gitignored, so a clone cannot recompute it |
| The completed screen covers **2,201 of 2,201** compounds, **905** rankable, **36** selected across 36 mechanism classes and 36 chemical scaffolds (`results/full2201/candidates.csv`) | the 1,296 excluded moved too few signature genes to rank and were not scored zero. Only 17 of the 36 oppose the signature at all, and the one-per-mechanism rule shapes the list more than the scores do |
| **175 verified citations** across the 36, none fabricated, 20 of 20 sampled identifiers resolving on PubMed (`results/full2201/evidence.json`) | a model judging those same 175 records one at a time finds 98 supporting, **59 with no bearing on the question and 18 arguing against** while counted in favour. The committed rule's tiers, 6 strong, 13 plausible, 6 weak and 11 with nothing usable, have to be read through that |

That last row is why the tier counts are not the headline. The committed rule
asks only whether a paper's title or abstract names the drug and names a lung
term, and the follow-up experiment in
[`experiments/model_verifier/`](experiments/model_verifier/) shows what that
admits. Judging relevance with a model instead moves 6 of 36 verdicts, 5 of them
downward, and amantadine's weak verdict rested on 8 records of which none
survive. The marginals barely shift, 7/12/7/10 under the keyword rule against
6/13/2/15 under the corrected one, so the transitions are the result and the
totals are not. The noise floor was measured before any of it was attributed: on
byte-identical records the keyword rule gives a different verdict on 2 of 36
compounds between runs, while both model-judged arms agree with themselves 36 of
36.

## 4. What this does not establish

Eight limits, each expanded in [docs/report.md](docs/report.md#5-what-this-does-not-establish).
The scope is KRAS-driven lung adenocarcinoma, since the ground-truth dataset has
no EGFR-mutant lung line. The genotype result is confounded by TP53. The control
cells shown to the model are the deepest-sequenced fraction of the culture, which
the prompt format forces. A transcriptional prediction says nothing about dose,
toxicity or pharmacokinetics, so the clinical gate can rule a candidate out and
never in. Checking candidates against published work favours well-studied drugs,
which are also the drugs most likely to sit in the model's training corpora.
Cells in a dish are not tumours. Every target-driven step can only look where the
curated annotation already points. And how much evidence a compound appears to
have depends on which literature index was searched: across 33 identical queries
Europe PMC and PubMed share only 41 of the identifiers they return, and
verification keeps 79 of Europe PMC's 264 records against 224 of PubMed's 253, so
the count of candidates with nothing behind them is partly a property of the
retrieval path.

## 5. Running it

Tier 0 recomputes every benchmark number from a clone in under a minute, with no
graphics processor, no download, no API key and no third-party package.

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> N=372  DIRECTION=0.887  CHANCE=0.517  MAJORITY=0.594  AUROC=0.891
#      SPEARMAN=0.533  FAIL_COUNT=50 ... MEDIAN_MARGIN=0.251 is the margin over
#      the majority baseline, NOT the +0.051 this file argues from.
```

Tier 1 runs the eight test suites after `pip install numpy pandas scipy rdkit
langgraph`. Tier 2 rebuilds inputs and runs the evidence agent, which is the one
step costing money and needing an Anthropic API key. Tier 3 runs the screen
itself, needing a graphics processor and then a cluster. Every command, including
the drug-blind baseline the headline comparison depends on, is in
[docs/running.md](docs/running.md).

## 6. Where things live

`cellgemma_screen/` is the package holding the parts worth testing on their own,
`scripts/` the runnable steps numbered in rough execution order, `tests/` the
eight suites, and `results/` every committed table, with `results/README.md`
saying which run produced each. `experiments/` holds the two investigations run
against the pipeline's own output. In `docs/`, the full write-up is
[report.md](docs/report.md), the method [method.md](docs/method.md), the evidence
behind each claim [results.md](docs/results.md), and every figure is generated by
a script. The lab notebook, in the order things happened and with the corrections
left in, is [FINDINGS.md](FINDINGS.md).

The code is MIT licensed, in [LICENSE](LICENSE). The data is not, and the
conditions differ by source, so each one is checked against its own dataset page
in [docs/licences.md](docs/licences.md). Both committed shortlists carry a column
derived from ChEMBL and are **redistributed under CC BY-SA 3.0**. CellGemma is
Apache 2.0, with one limitation stated on its model card and not in its licence:
research use only, never clinical diagnosis.

I wrote this project with Claude Code as a coding and drafting tool, and commits
are marked where it contributed. The experimental design, the measurements chosen
and every judgement about what the results mean are mine, including the three the
rest of this page turns on: leading with the weakest honest baseline, refusing to
rank candidates by a statistic measured as near-random, and reporting that the
agent loop lost to a single pass.

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.
