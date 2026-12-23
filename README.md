# Evaluating CellGemma for drug repurposing in lung adenocarcinoma

I built a computational screen using CellGemma to look for approved drugs worth testing in KRAS-driven lung adenocarcinoma. I screened 2,201 small molecules by predicting how each would change gene expression in an A549 lung cancer cell line. Of those, 905 had enough overlap with the tumor's gene expression signature to score, and I shortlisted 36 compounds across distinct mechanisms, capping the list there to keep literature API costs manageable.

The results were mixed in a specific way. Against measured responses for 372 drugs, the model put a median 0.887 of gene changes in the right direction, against 0.837 for a predictor that ignores which drug was applied, scored over the same 372 drugs, and it loses outright on about a third of them. The two are not scored on identical gene sets, which section 3 sets out. CellGemma was fine-tuned on this dataset, so that is a floor on recall and not evidence it generalizes. In a genotype control, predictions tracked which KRAS mutation a cell line carried: CellGemma predicted that adagrasib, a KRAS G12C drug, would change five to six times as many genes in the two G12C lines as in G12S, where the measured data show about four times, and a drug-blind predictor can't produce that contrast at all. All three lines were in CellGemma's training data, so this shows the model recalls real drug biology rather than proving it generalizes to unseen drugs.

Ranking drugs by how much they reversed the tumor signature is close to random against the measured rankings, and the same scoring ranks known lung cancer drugs poorly even on real lab measurements, so at least part of the problem is this way of scoring rather than the predictions alone.

I also built a LangGraph agent that searches PubMed and screens papers for the shortlisted drugs, compiled in a [cited dossier](results/full2201/dossier.md). Because a real repurposing candidate may have little published literature, thin evidence triggers a broader search, and "no usable evidence" is reported as a real outcome rather than scored as zero. The finding there was pointed: the six candidates with strong literature support were all already known cancer drugs, four of them approved for lung cancer, so a literature search mostly rewards what people have already studied. With follow-up cell assays and real-world patient (EHR) data, I think this combination could surface candidates worth testing.

Built with Python, [CellGemma](https://huggingface.co/google/cellgemma-e4b),
LangGraph and the Anthropic API, RDKit, PubMed and Europe PMC, Claude Code, and
Slurm on a GPU cluster. Nothing here has been tested in cells; the 36 candidates
are hypotheses and nothing more.

## 1. The gap

Lung adenocarcinoma driven by mutations in the KRAS gene is common and badly
served. About one in eight non-squamous lung cancers carries the G12C mutation,
the two approved drugs against it help fewer than half of the patients who take
them, and nothing targeted exists for any other KRAS mutation.

The method that cannot reach them is signature reversal. A disease pushes
thousands of genes up or down, and a drug producing the mirror image of that
pattern may nudge sick cells back toward health, so the search becomes a
comparison of two lists, one of which has to be measured first. The limit has
never been the idea; it is the catalogue. 806 of this project's 2,201 approved
small molecules have no structural match in LINCS, the largest public collection
of measured drug responses. That 806 is an upper bound: two further training
datasets could not be reached from the container that built the library, so what
the figure supports is unseen by LINCS and Tahoe rather than never measured at
all. CellGemma, released on 1 December
2026, predicts a response for a compound it has no measurement for, from its
structure and a real untreated A549 cell, and so can score any of them; whether those predictions carry enough drug-specific information to decide
what goes into a dish is what this project set out to measure, and nobody had
published an answer.

## 2. The approach

![The approach: six stages, with the baselines and controls that license each claim](docs/pipeline_overview.svg)

A disease signature is built from 58 TCGA lung adenocarcinoma patients with
matched tumour and normal tissue. CellGemma is prompted with real untreated A549
cells and one drug at a time, 30 predictions per compound, and returns the
expression changes it expects. Those are scored, a shortlist is chosen across
mechanisms instead of off the top of a ranking, and each shortlisted compound
goes to the literature agent. The band underneath is what decides whether any of
it means anything: two baselines, one control, and a panel on what cannot
be checked at all, set out in
[docs/method.md](docs/method.md).

## 3. What I measured

Each row names where it comes from, and the second column is not optional. The
long form is in [docs/results.md](docs/results.md).

| Result | What travels with it |
|---|---|
| Gene-direction agreement against measured Tahoe-100M responses is a median **0.887** over 372 compounds, against **0.837** for a drug-blind predictor over those same 372 (**0.835** over its own 375); paired, the margin is **+0.051**, interval +0.039 to +0.060 (`scripts/25_summarise.py`, `32_agnostic_baseline.py`) | CellGemma was fine-tuned on Tahoe, so this measures recall of a corpus it was trained on and cannot be split seen against unseen. The margin is also small, it loses outright on 34% of compounds, and the two predictors are not scored on identical gene sets |
| Predictions track which KRAS mutation a cell line carries, five to six-fold across the two G12C lines against about four-fold measured, with the pathway-level control varying by under 7% (`results/genotype_scored.csv`, figure below) | all three lines are in the training data and their TP53 status differs, so this is faithful recall and not generalisation |
| Ranking compounds by signature reversal is close to random, Spearman **+0.161** against the measured ranking (`scripts/17_connectivity_vs_measured.py`) | the same scoring on real laboratory measurements fails the same way, so at least part of the problem is this way of scoring rather than the predictions alone. It is why reversal carries only 15% of the selection score by design, with the code refusing any caller that asks for more than 25% |
| The screen covers **2,201 of 2,201** compounds, **905** rankable, **36** selected across 36 mechanism classes (`results/full2201/candidates.csv`) | the 1,296 excluded moved too few signature genes to rank and were not scored zero, only 17 of the 36 oppose the signature, and the one-per-mechanism rule shapes the list more than the scores do |
| The agent returned **175 citations that passed its keyword check**, meaning the title or abstract names the drug and a lung term, across the 36 with none fabricated, and 20 of 20 sampled identifiers resolve on PubMed (`results/full2201/evidence.json`) | of those same 175 records, a model judging relevance one at a time calls only 98 supporting, **59 irrelevant and 18 opposed** (`experiments/model_verifier/`) |

The committed rule's tiers are 6 strong, 13 plausible, 6 weak and 11 with
nothing usable, and judging relevance with a model instead moves 6 of 36
verdicts, 5 of them downward, while the totals barely shift. So the transitions
are the finding and the marginals are not.
[docs/results.md](docs/results.md) has the three sets of counts, which come from
different runs, and the noise floor any difference has to clear.

![The model reproduces a drug-by-genotype interaction](docs/genotype_control.svg)

Adagrasib binds the cysteine the G12C mutation adds, and the predictions follow:
a mean 436.5 genes moved in the G12S line against 2,314.5 and 2,612.5 in the two
G12C lines, while trametinib, acting downstream, varies by under 7% across all
three. A predictor blind to the compound must give both drugs the same answer, so
this is the one result it cannot imitate. Every value is read from
`results/genotype_scored.csv`.

## 4. What this does not establish

Five of the eight, the ones that bear hardest, with the rest in
[docs/method.md](docs/method.md#limitations-stated-up-front). The scope is
KRAS-driven lung adenocarcinoma, since the ground truth holds no EGFR-mutant lung
line, and the genotype result is confounded by TP53. A transcriptional prediction
says nothing about dose, toxicity or pharmacokinetics, so the clinical gate can
rule a candidate out and never in. Cells in a dish are not tumours, so carrying
any of this to a signature built from patient tissue is extrapolation. And how
much evidence a compound appears to have depends on which index was searched:
over 33 identical queries Europe PMC and PubMed share only 41 of the identifiers
they return, and verification keeps 79 of Europe PMC's 264 records against 224 of
PubMed's 253, so the count of candidates with nothing behind them is partly a
property of the retrieval path.

## 5. Running it

Tier 0 recomputes the Tahoe benchmark summary from a clone in under a minute, with
no graphics processor, download, API key or third-party package. Two figures
quoted above need inputs that are not committed and so are not part of it: the
drug-blind baseline, which reads the ground-truth tables, and the reversal
comparison in section 3.

```bash
git clone https://github.com/kvaradh/cellgemma-luad-repurposing
cd cellgemma-luad-repurposing
python3 scripts/25_summarise.py \
    --benchmark results/benchmark_vs_tahoe.csv \
    --majority  results/majority_baseline.csv
#   -> N=372  DIRECTION=0.887  CHANCE=0.517  MAJORITY=0.594  AUROC=0.891
#      SPEARMAN=0.533  FAIL_COUNT=50 ... MEDIAN_MARGIN=0.251 is the margin
#      over the majority baseline. The +0.051 quoted in section 3 is the
#      margin over the drug-blind predictor, which needs Tier 2.
```

Tier 1 runs the eight test suites after `pip install numpy pandas scipy rdkit
langgraph`, which is what [`.github/workflows/tests.yml`](.github/workflows/tests.yml)
runs on every push, alongside a check that the figures quoted here still come out
of the committed tables. Tier 2 runs the evidence agent, the one step that costs
money and needs an Anthropic API key, and Tier 3 runs the screen itself on a
cluster. Every command is in [docs/running.md](docs/running.md).

## 6. Where things live

`cellgemma_screen/` holds the parts worth testing on their own, `scripts/` the
runnable steps, `tests/` the eight suites, and `results/` every committed table
with `results/README.md` saying which run produced each. In `docs/`, the method
is [method.md](docs/method.md), the evidence behind each claim
[results.md](docs/results.md), and the lab notebook
[archive/lab-notebook.md](docs/archive/lab-notebook.md).

The code is MIT licensed, in [LICENSE](LICENSE). The data is not, and each source
is checked against its own terms in [docs/licences.md](docs/licences.md); both
committed shortlists carry a column derived from ChEMBL and so are redistributed
under CC BY-SA 3.0. CellGemma is Apache 2.0, with one limitation stated on its
model card and not in its licence: research use only, never clinical diagnosis.

> The results shown here are in whole or part based upon data generated by the
> TCGA Research Network: <https://www.cancer.gov/tcga>.
