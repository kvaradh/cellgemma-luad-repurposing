# `results/baselines/`: what the model is worth against a predictor that ignores the drug

These three tables answer a question this project was asked after the submitted
version: how much of the benchmark headline does a trivial predictor already
get? The headline is gene-direction agreement, meaning how often CellGemma
predicts the right direction of change for a gene that actually moved, and the
submitted README quoted it as 0.887 against 0.517 for shuffled gene labels. A
shuffle is a weak comparison. The stronger one is a predictor that never sees
which compound was applied.

That predictor is in `scripts/32_agnostic_baseline.py`. For each gene it takes
one direction, the majority sign among the compounds that moved that gene
significantly, falling back to the sign of the mean fold change where the vote
ties, and it uses that same direction for every compound. It is fitted in five
folds on the project's shuffle seed, 20261215, so each compound is held out
exactly once and the consensus it is scored against was never fitted on its own
measurement. It needs no GPU, no model and no data beyond the Tahoe ground
truth the benchmark already uses.

| File | Rows | What it is |
|---|---:|---|
| `agnostic_baseline.csv` | 375 | the drug-agnostic predictor's score per compound, with the fold it was held out in |
| `agnostic_baseline_paired.csv` | 372 | that score joined to CellGemma's own score for the same compound, with the per-compound difference |
| `agnostic_matched_gene_sets.csv` | 11 | the smaller check described below, where both sides are scored on identical gene sets |

## What it measured

Over the 375 compounds with usable ground truth the drug-agnostic predictor
reaches a median of 0.835, mean 0.788. Paired against CellGemma over the 372
compounds both score, CellGemma's margin is a median of +0.051, with a bootstrap
95% confidence interval of +0.039 to +0.060 over 5,000 resamples, and CellGemma
is the better predictor on 66% of compounds. So it loses outright on 34%, where
against the cruder majority baseline it lost on 13%.

The margin is real and it is small. The honest way to quote the headline is
0.887 against 0.835 rather than 0.887 against 0.517, because most of the
gene-direction figure is available without knowing which drug was applied. The
two per-compound scores correlate at +0.66, which is to say the compounds
CellGemma predicts well are largely the compounds whose responses are generic.
That agrees with this project's own shared-response-head measurement from the
other direction: across all pairs of shortlisted compounds, the top-50 upward
gene lists of unrelated drugs overlap by a mean of 21.2 genes out of 50 against
0.22 for a uniform control.

## What it does not reach

Two of the project's results are out of this baseline's reach by construction,
and they are where the drug-specific evidence sits. The KRAS-allele arm asks
whether adagrasib's predicted response tracks which KRAS mutation a cell line
carries, and a per-gene consensus has to give adagrasib and trametinib the same
answer, so it cannot produce an allele contrast at all. The drug-identity
retrieval test asks whether a prediction can pick out its own measurement among
every other compound's, which is a different question that a consensus cannot
answer.

## The caveat that has to travel with the margin

The two sides are not scored on identical gene sets. The benchmark scores
CellGemma on the genes each generation emitted that also moved significantly, a
median of about 500 per draw in the one run cache available here, while this
baseline is scored on every significantly moved gene, a median of 1,356. The
committed benchmark table does not record the per-draw intersection, so the main
run cannot be matched after the fact.

`scripts/32b_matched_gene_sets.py` repeats the comparison on identical per-draw
gene sets, using the per-compound run cache from the discovery arm, and gets a
median margin of +0.056 against the main run's +0.051. Read that as
corroboration and not as proof: it rests on 11 compounds against 372, those 11
are not a random subset, and both sides score far above the benchmark median
there, 0.994 for the model and 0.897 for the baseline. The run cache it reads is
gitignored, so that script takes both of its inputs as arguments.

One baseline named in the same review is still unrun, and is named here rather
than quietly dropped: copying the measured response of a compound's closest
structural analogue in Tahoe, which would measure what chemical memorisation
alone buys.

## Reproducing

```bash
python3 scripts/32_agnostic_baseline.py \
    --ground-truth 'data/ground_truth_A549*.parquet'
```

Needs `pandas`, `numpy` and `pyarrow`, and the Tahoe A549 pseudobulk parquet
shards, which are gitignored and are fetched by the benchmark scripts. The run
takes under a minute on a laptop and rewrites both of the first two tables
above; the figures in this file came from exactly that command.
