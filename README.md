# CellGemma LUAD repurposing screen

[![tests](https://github.com/kvaradh/cellgemma-luad-repurposing/actions/workflows/tests.yml/badge.svg)](https://github.com/kvaradh/cellgemma-luad-repurposing/actions/workflows/tests.yml)

**Kavin Varadharajulu** (sole author)

Most approved drugs have never been put on lung adenocarcinoma cells and
sequenced, so the standard way of finding a repurposing candidate, matching a
drug's measured effect on gene activity against the disease's, cannot score them
at all. I built a pipeline that predicts those effects instead, screened all
2,201 approved small molecules against KRAS-driven lung adenocarcinoma, and put
the 36 compounds it shortlisted through a literature agent that has to verify a
paper before it may cite it. The predictions do carry drug-specific information
and less of it than the headline suggests: they beat a predictor that never sees
which drug was applied by a median of 0.051 on a 0 to 1 scale, and lose to it
outright on a third of compounds.

Built with Python, [CellGemma](https://huggingface.co/google/cellgemma-e4b),
LangGraph and the Anthropic API, RDKit, PubMed and Europe PMC, and Slurm on a
GPU cluster. Nothing here has been tested in cells; the 36 candidates are
hypotheses and nothing more.

## 1. The gap

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served. About one in eight non-squamous lung cancers carries the G12C mutation,
which puts a cysteine at position 12 of the KRAS protein, the two approved drugs
against it help fewer than half of the patients who take them, and nothing
targeted exists for any other KRAS mutation.

Finding a repurposing candidate usually means signature reversal. A disease
pushes thousands of genes up or down, and a drug producing the mirror image of
that pattern may nudge sick cells back toward health, so the search becomes a
comparison of two lists. The limit has never been the idea; it is the catalogue.
A drug can only be scored this way once somebody has physically treated cells
with it and sequenced them, and 806 of this project's 2,201 approved small
molecules have no structural match in LINCS, the largest public collection of
measured drug responses. Read 806 as an upper bound, since two further training
datasets could not be reached from the container that built the library, so the
accurate claim is unseen by LINCS and Tahoe. Counted the other way, only 19% of
launched drugs have a quality-passing profile in A549, the lung adenocarcinoma
cell line used here. CellGemma, released on 1 December 2026, predicts a response
from chemical structure alone and so can score any of them; whether those
predictions carry enough drug-specific information to decide what goes into a
dish is what this project set out to measure, and nobody had published an
answer.

## 2. The approach

![The approach: six stages, two baselines and two controls](docs/pipeline_overview.svg)

A disease signature is built from 58 TCGA lung adenocarcinoma patients with
matched tumour and normal tissue. A library of approved drugs comes from ChEMBL,
shuffled under a recorded seed so that an unfinished screen is still an unbiased
sample. CellGemma is prompted with real untreated A549 cells and one drug at a
time, 30 predictions per compound, and returns the expression changes it expects.
Those predictions are scored against the signature and several other properties,
a shortlist is chosen across mechanisms instead of off the top of a ranking, and
each shortlisted compound goes to the literature agent. The band under the figure
is what decides whether any of it means anything: two baselines and two controls,
set out in [docs/method.md](docs/method.md). Everything after the cached
predictions is arithmetic and runs on a laptop in minutes.

## 3. What I measured

Each row names where it comes from. The second column is not optional, and the
long form of every row is in [docs/results.md](docs/results.md).

| Result | What travels with it |
|---|---|
| Gene-direction agreement against measured Tahoe-100M responses is a median **0.887** over 372 compounds, against **0.835** for a predictor blind to which drug was applied; paired, the margin is **+0.051** with a 95% interval of +0.039 to +0.060 (`scripts/25_summarise.py`, `32_agnostic_baseline.py`) | the margin is small and CellGemma loses outright on 34% of compounds, and the two predictors are not scored on identical gene sets |
| Predictions track which KRAS mutation a cell line carries, six-fold across the three lines against four-fold measured, with the pathway-level control varying by under 7%; the figure below has the values (`results/genotype_scored.csv`) | all three lines are in the training data and their TP53 status differs, so this is faithful recall of a real corpus and not generalisation |
| Ranking compounds by signature reversal is close to random, Spearman **+0.161** against the measured ranking (`scripts/17_connectivity_vs_measured.py`) | the identical scoring on real laboratory measurements fails the same way, which indicts the method and not the model, and is why reversal is capped at 15% of the selection score |
| The screen covers **2,201 of 2,201** compounds, **905** rankable, **36** selected across 36 mechanism classes and 36 chemical scaffolds (`results/full2201/candidates.csv`) | the 1,296 excluded moved too few signature genes to rank and were not scored zero, only 17 of the 36 oppose the signature, and the one-per-mechanism rule shapes the list more than the scores do |
| The agent returned **175 verified citations** across the 36 with none fabricated, and 20 of 20 sampled identifiers resolve on PubMed (`results/full2201/evidence.json`) | of those same 175 records, a model judging relevance one at a time calls only 98 supporting, **59 irrelevant and 18 opposed** (`experiments/model_verifier/`) |

That last row is why the tier counts are not the headline. The committed rule
asks only whether a paper's title or abstract names the drug and names a lung
term, and judging relevance with a model instead moves 6 of 36 verdicts, 5 of
them downward; amantadine's weak verdict rested on 8 records of which none
survive. The totals barely shift, and that is the honest reading. The delivered
run gives 6 strong, 13 plausible, 6 weak and 11 with nothing usable, while
replaying the same records through the two rules gives 7/12/7/10 keyword against
6/13/2/15 corrected, and those counts come from different runs. So the
transitions are the finding and the marginals are not. The noise floor was
measured first: on byte-identical records the keyword rule changes its own
verdict on 2 of 36 compounds, where both model-judged arms agree with themselves
36 of 36.

![The model reproduces a drug-by-genotype interaction](docs/genotype_control.svg)

Adagrasib binds the cysteine that the G12C mutation adds, and the predictions
follow: a mean 436.5 genes moved in the G12S line against 2,314.5 and 2,612.5 in
the two G12C lines, while trametinib, which acts downstream of KRAS, varies by
under 7% across all three. A predictor blind to the compound has to give both
drugs the same answer, so this is the one result it cannot imitate. Every value
is read from `results/genotype_scored.csv`.

## 4. What this does not establish

Eight limits, each expanded in
[docs/method.md](docs/method.md#limitations-stated-up-front). The scope is
KRAS-driven lung adenocarcinoma, since the ground truth holds no EGFR-mutant lung
line. The genotype result is confounded by TP53. The control cells shown to the
model are the deepest-sequenced fraction of the culture, which the prompt format
forces. A transcriptional prediction says nothing about dose, toxicity or
pharmacokinetics, so the clinical gate can rule a candidate out and never in.
Checking against published work favours well-studied drugs, which are also the
drugs likeliest to sit in the model's training corpora. Cells in a dish are not
tumours. Every target-driven step can only look where the curated annotation
already points. And how much evidence a compound appears to have depends on which
index was searched: over 33 identical queries Europe PMC and PubMed share only 41
of the identifiers they return, and verification keeps 79 of Europe PMC's 264
records against 224 of PubMed's 253, so the count of candidates with nothing
behind them is partly a property of the retrieval path.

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
langgraph`, which is also what the GitHub Actions workflow in
[`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs on every push.
Tier 2 rebuilds inputs and runs the evidence agent, the one step that costs money
and needs an Anthropic API key. Tier 3 runs the screen itself, needing a graphics
processor and then a cluster. Every command, including the drug-blind baseline
the headline comparison depends on, is in [docs/running.md](docs/running.md).

## 6. Where things live

`cellgemma_screen/` holds the parts worth testing on their own, `scripts/` the
runnable steps numbered in rough execution order, `tests/` the eight suites, and
`results/` every committed table, with `results/README.md` saying which run
produced each. `experiments/` holds the two investigations run against the
pipeline's own output. In `docs/`, the method is [method.md](docs/method.md), the
evidence behind each claim [results.md](docs/results.md), the lab notebook
[archive/lab-notebook.md](docs/archive/lab-notebook.md), and every figure is
generated by a script.

The code is MIT licensed, in [LICENSE](LICENSE). The data is not, and the
conditions differ by source, so each is checked against its own dataset page in
[docs/licences.md](docs/licences.md); both committed shortlists carry a column
derived from ChEMBL and so are redistributed under CC BY-SA 3.0. CellGemma is
Apache 2.0, with one limitation stated on its model card and not in its licence:
research use only, never clinical diagnosis.

I wrote this project with Claude Code as a coding and drafting tool, and commits
are marked where it contributed. The experimental design, the measurements chosen
and every judgement about what the results mean are mine, including the three
this page turns on: measuring against the toughest fair comparison instead of a
flattering one, refusing to rank candidates by a statistic measured as
near-random, and reporting that the agent loop lost to a single pass.

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.
