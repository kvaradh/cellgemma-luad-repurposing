# Results: the evidence behind every claim

Every number the front page quotes, in the order it states them, with the
committed file or script it comes from. [`archive/lab-notebook.md`](archive/lab-notebook.md) is the lab notebook and
[method.md](method.md) carries the design and the limitations in full.

## Gene-direction prediction, and the baseline that matters

![CellGemma against measured Tahoe responses in A549](benchmark_results.svg)

The benchmark arm is finished: 376 of 376 compounds run and 372 scored, the
four without usable ground truth being named: erdafitinib, pemigatinib,
SBI-0640756, encorafenib. Everything here recomputes from
`results/benchmark_vs_tahoe.csv` and `results/majority_baseline.csv` with
`scripts/25_summarise.py`.

| Predictor, direction agreement | Median | Mean | n |
|---|---:|---:|---:|
| CellGemma | 0.887 | 0.815 | 372 |
| Drug-blind gene consensus (`scripts/32_agnostic_baseline.py`, `results/baselines/`) | 0.835 | 0.788 | 375 |
| Always guess the compound's majority direction | 0.594 | 0.611 | 372 |
| Shuffled gene labels | 0.517 | 0.530 | 372 |

The drug-blind consensus gives every compound the same direction for a gene,
the majority sign among compounds that moved it significantly, fitted five-fold
on the project shuffle seed so no compound is scored against a consensus that
saw its own measurement. Paired over the 372 compounds both predictors score,
where the consensus median is 0.837 and not the 0.835 it reaches over its own
375, CellGemma's margin is a median of **+0.051**, bootstrap 95% interval
+0.039 to +0.060, and CellGemma is the better predictor on 66% of compounds. It
loses outright on the other 34%, against 13% for the cruder majority baseline,
and the two per-compound scores correlate at +0.655, which says the compounds
CellGemma predicts well are largely the compounds whose responses are generic.
So the honest way to quote the headline is 0.887 against 0.835; the flattering
0.887 against 0.517 shows only that the output is not noise.

Two things besides the predictor differ between those sides. The denominators,
as above. And the gene sets: CellGemma is scored on the genes each generation
emitted that also moved significantly, a median of about 500 per draw, while
the consensus is scored on every significantly moved gene, a median of 1,356,
and the committed table does not record the per-draw intersection, so the main
run cannot be matched after the fact. `scripts/32b_matched_gene_sets.py`
repeats the comparison on identical per-draw gene sets from the one committed
run cache and gets +0.056, which is corroboration and not proof: it rests on 11
compounds against 372, which score far above the benchmark median on both sides
and come from the discovery arm.

| Also from the same table, n = 372 | |
|---|---:|
| AUROC, up against down, chance 0.500 | 0.891 |
| Spearman, gene ranking | 0.533 |
| Top-100 gene agreement | 0.910 |
| Beat the shuffled baseline | 348 (93.5%) |
| Beat the majority baseline | 87%, median +0.251 |
| At or below it | 50 (13%), worst -0.546 |

At the half sample of 189 compounds nothing moved by more than 0.011, which is
evidence against an artefact of run order. Accuracy tracks response magnitude,
agreement by quartile of genes moved running 0.799 / 0.918 / 0.891 / 0.924
while the margin over a flat majority baseline rises from +0.201 to +0.315.
Draw depth is not a lever either: one draw lands 0.0101 from thirty on accuracy
and cuts only the per-compound spread, 0.045 to 0.009
([`results/draw_sensitivity.csv`](../results/draw_sensitivity.csv)).

Having a measured Tahoe profile is exactly what puts a compound in CellGemma's
fine-tuning mix, so the benchmark cannot be stratified seen against unseen; it
measures recall of a real corpus at high fidelity, a floor and not evidence of
generalisation. The discovery library is split by chemistry instead: of 2,201
approved small molecules 1,171 have an exact InChIKey in LINCS, 224 match on
carbon skeleton alone and 806 are absent, from the library table, which is
gitignored and so cannot be checked from a clone. The candidates can: 34 of the
36 carry tier `B`, the unseen label, in the committed
[`results/full2201/candidates.csv`](../results/full2201/candidates.csv), the
other two being a control and one row with no tier. SciPlex 3 and EmeraldBay
were unreachable, so 806 is an upper bound.

## Drug identity: how specific is a prediction to its compound?

![A real experiment does no better than the model](retrieval_control.svg)

Correlating a prediction against every measured response and asking where its
own lands separates drug-specific knowledge from a plausible generic response,
0.5 meaning none (`results/drug_identity.csv`).

| Retrieving its own Tahoe measurement | n | Mean | Median | 1st |
|---|---:|---:|---:|---:|
| CellGemma prediction, A549 | 371 | 0.595 | 0.643 | 2.7% |
| Tahoe technical replicate, second plate | 20 | 0.611 | 0.658 | |
| Real L1000 experiment, A549 | 157 | 0.610 | 0.657 | 3.2% |
| Real L1000 experiment, HT-29 | 188 | 0.540 | 0.529 | 1.6% |

Read that table down a column and not across one: CellGemma is scored against
its own training atlas at matched platform and dose, while the L1000 rows are
at 4 to 10 µM on a different platform over smaller and differing n. The weight
falls on CellGemma against the Tahoe technical replicate, the same platform and
the honest ceiling, available for 20 of the A549 compounds. The model sits
0.016 below that replicate on the mean and 0.015 on the median, real at a
paired p = 4.3e-06 and about 15% of the distance a real experiment travels
above a floor of 0.5, and a prediction correlates with its own compound's
measurement at +0.145 against +0.125 for another compound's, a gap real at p =
0.0016 and practically almost nothing. An earlier README said the information
is in the data and the model does not have it, which overstated this and is
retracted.

The predicted responses share a head. Across all 630 pairs of the 36 delivered
candidates, 30 draws each from the screen's run cache under seed 20261217, the
consensus top-50 upward gene lists of unrelated compounds overlap by a mean of
21.2 of 50 against 0.22 for a control drawing 50 genes uniformly from each
compound's own gene universe, two thirds of that overlap being ribosomal and
translation genes. No single gene is always on, so the `generic_fraction`
guard, which looks for a fixed list of always-on genes, reports a maximum of
0.0097 where the real shared fraction is 42%. The uniform control ignores that
highly expressed genes are likelier to reach any head at all, so it establishes
that the heads are not compound-specific and bounds the effect from below
without sizing it.

## The KRAS-allele contrast, which a drug-blind baseline cannot produce

![CellGemma reproduces the KRAS-allele interaction](genotype_control.svg)

Adagrasib binds covalently to the cysteine G12C puts in the KRAS protein, so it
should do a great deal in a G12C line and little in a line carrying another
allele (`results/genotype_scored.csv`).

| Line | KRAS | Predicted genes moved | vs A549 | Measured, above two-fold | vs A549 |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 436.5 | 1.0x | 76 | 1.0x |
| NCI-H1792 | G12C het | 2,314.5 | 5.3x | 308 | 4.1x |
| NCI-H2030 | G12C hom | 2,612.5 | 6.0x | 285 | 3.8x |

The predicted counts are means over 30 draws, so a six-fold predicted spread
sits against four-fold measured, and the ratios and not the counts are compared
because a model's gene list and a DESeq2 contrast are different quantities. The
control is what makes this a result: trametinib acts on MEK downstream of RAS
and should not care which allele is present, and its predicted counts are flat
across the same three lines by under 7%, so this is an interaction between
drug and genotype and not a line that reacts more to everything. The model also
declines to invent a response where the drug does nothing, per-gene direction
agreement for adagrasib being 0.509 in A549, which is chance, against 0.729 and
0.782 in the two G12C lines. A gene consensus must give adagrasib and
trametinib the same answer, so it cannot produce this contrast. Three caveats
travel with it: all three lines and both compounds are in Tahoe, so this is
recall again; TP53 is intact in A549 and mutated in every available G12C lung
line; and it is one compound per arm.

## Ranking by signature reversal is close to random

On the benchmark arm the ranking statistic can be computed from CellGemma's
output and from the experimental data, and the two do not agree. Spearman is
**+0.161** (p = 0.063) and the model's top 20 recovers 2 of the 20 compounds a
perfect predictor would pick, where chance recovers 3
(`scripts/17_connectivity_vs_measured.py`, whose inputs are gitignored, so a
clone cannot recompute this one).

The identical scoring on real L1000 measurements fails the same way, which puts
the fault in the method and not the model. Scored against the paired TCGA-LUAD
signature over the 3,078 compounds with a quality-passing A549 profile, the
drugs that treat this disease land at ranks 237 (bortezomib), 511 (docetaxel),
828 (pemetrexed) and 1,635 (afatinib), with uncharacterised screening compounds
and two corticosteroids at the top. The fairly configured version, selected on
criteria fixed in advance with the known-drug ranks never read, is worse still,
a median 38th percentile where chance is the 50th, vinorelbine at 66 being the
one genuine hit. More than the configuration differs between those runs: the
unfiltered one has no selectivity panel and scores 3,078 compounds where the
filtered one scores 2,564.

The reason is where the statistic's weight lands. At the set level the
signature is no problem, signature genes moving in 7.4% of gene-compound pairs
against 6.4% for genes generally (`scripts/18b_signature_responsiveness.py`).
But the weighted-KS statistic leans hardest on the signature's extremes, which
in a solid tumour are tissue-identity genes that no compound moves, while what
does move is generic proliferation; the archived lab notebook carries the per-gene counts
and the failed attempt at rebuilding the signature from drug-responsive genes
instead.

## What the measurements themselves agree on

![What the measured catalogue can and cannot answer](method_comparison.svg)

Tahoe and L1000 do not agree about the same compound in the same line, on the
978 genes L1000 physically reads (`scripts/16b_platform_agreement.py`).

| | n | Median Spearman | Direction agreement |
|---|---:|---:|---:|
| Tahoe vs L1000 in A549 | 158 | +0.010 | 0.503 |
| Tahoe vs L1000 in HT-29 | 188 | +0.000 | 0.499 |
| Within L1000, replicates at matched conditions, active compounds | | +0.70 | |
| CellGemma vs Tahoe, its own training data | 372 | +0.53 | 0.887 |

Restricting to compounds active on both sides moves those rows only to +0.024
and +0.035, so inactive compounds are not the cause. Dose, timepoint, assay and
analysis pipeline all differ at once, Tahoe at 0.5 µM against 4 to 10 µM at 24
hours, so this measures platform plus protocol and nothing finer. So
CellGemma's 0.53 against Tahoe sits far above cross-platform agreement and not
near it, and scoring a prediction against L1000 for compounds absent from Tahoe
cannot separate a good model from a bad one. Coverage is the argument this
leaves standing: of 2,427 launched drugs with a structure in the Broad Drug
Repurposing Hub, 1,201 (49%) have any A549 profile and only 457 (19%) have one
passing CMap's own quality control.

## The completed screen

Every number here recomputes from
[`results/full2201/candidates.csv`](../results/full2201/candidates.csv), for a
run named by its inputs and not by a commit hash: `data/library_discovery.csv`,
shuffled with seed `20261215`.

| Step | n | |
|---|---:|---|
| screened | 2,201 | the whole library |
| rankable | 905 | 1,296 excluded (59%), too few signature genes to score |
| selected | 36 | across 36 mechanism classes and 36 scaffolds |

An excluded compound is never scored as a zero: `connectivity()` returns `NaN`
and the row is dropped before `select()` can see it. The rate was 58% at 1,000
compounds and 59% at 2,201, against 41% on the benchmark arm, whose compounds
are oncology drugs where the discovery library's largely are not. Of the 36
picks, 11 were the only candidate in their mechanism class, so the diversity
constraint placed those, and only 17 oppose the disease signature, so reversal
is plainly not what selected the list.

Only 8 of the 36 candidates submitted from the first 1,000 compounds survive
the full run, and running the current selection code against the frozen
418-compound pool, changing only the code, keeps 22 of 36, both figures read
back from the cluster and not recomputed from a clone. So the code change alone
replaced 14 and screening the remaining 1,201 compounds replaced a further 14,
and neither explains the turnover by itself. The operative code change is the
pathway-coherence fix: with coherence dead at 0.0 `_normalise` mapped the
column to a constant 0.5, so 40% of the declared weight could not order
anything, where it now spans 26 values. `genotype_delta` is still empty in
all 36 rows, and the selector writes no account of its rejections, that file
holding a single newline.

## The literature step, measured against itself

All 36 were assessed with zero `ERROR` rows, on **175 verified citations and
none fabricated**, 20 of 20 sampled identifiers resolving on PubMed
([`results/full2201/evidence.json`](../results/full2201/evidence.json)). The
committed rule asks only whether a title or abstract names the drug and a lung
term, and its tiers are 6 strong, 13 plausible, 6 weak and 11 with nothing
usable. All six in the strong tier are cancer drugs, four of them approved for
lung cancer, and none matches A549's KRAS G12S genotype, so a strong verdict
means strong literature about the drug in lung cancer and not a good bet in the
line screened, which is why the selector does not reward published evidence.
The 11 with nothing usable are an absence of evidence and not evidence against.

What that rule admits is the result. Replaying the same 507 retrieved records
from a frozen cache through the same prompt and model, changing only which
records enter it
([`experiments/model_verifier/`](../experiments/model_verifier/)), a model
judging the 175 one at a time finds **98 supporting, 59 with no bearing on the
question and 18 arguing against** while counted in favour. That moves 6 of 36
verdicts, 5 of them downward, and amantadine's weak verdict rested on 8
records, none of which survive. The noise floor was measured before any of it
was attributed, on byte-identical records with an identical prompt: the keyword
rule gives a different verdict on 2 of 36 compounds between runs, while both
model-judged arms agree with themselves 36 of 36. The marginals barely shift,
7/12/7/10 under the keyword rule against 6/13/2/15 under the corrected one, so
the transitions are the result and the totals are not. Both sides see each
abstract truncated to 600 characters, so only the relevance rule differs.

The label is stable where the evidence is good. On the 54-drug evaluation panel
each drug's evidence was gathered once with the graph's deterministic round-1
query and the identical prompt sent three times, so only the model's reading
varies: of the 36 drugs that reached the model, **31 gave the same verdict all
three times, 86%**, all five movers moved by one notch and no more, and every
mover was a decoy with no real lung indication. Twelve drugs never reached the
model, no citation of theirs surviving verification, and are excluded instead
of counted as stable, which would inflate the figure to 90%; three repeats also
detect only common variation. The stopping rule moves verdicts as well.
Loratadine is the traced case: two runs ended on the identical three verified
citations, then diverged at one node when one critic accepted STRONG and
stopped where the other rejected that verdict on the same citations and
demanded a round whose 6 new records all failed verification. The assessor then
called PLAUSIBLE what it had called STRONG a round earlier, so the verdict was
decided by when the critic stopped, the loop having no rule beyond its
`MAX_ROUNDS` cap of 3. The citations are therefore the finding and the verdict
an annotation.

How much evidence a compound appears to have depends on which index was
searched. Over 33 identical queries Europe PMC and PubMed share only **41 of
the identifiers** they return, and verification keeps **79 of Europe PMC's 264
records against 224 of PubMed's 253**
([`results/index_comparison.json`](../results/index_comparison.json),
`scripts/30_index_comparison.py`). On the earlier 36-candidate shortlist the
same compounds give **3/4/3/26 on Europe PMC against 4/11/2/19 on PubMed**,
recomputable with `scripts/31_pubmed_arm.py`. Those arms retrieved almost the
same number of records, 508 against 495, so this is not one index covering more
of the literature but the fraction clearing the same rule, 5.1% against 20.6%,
with identical code on both sides. More than the index differs between them:
Europe PMC searches full text while the verifier reads title and abstract, it
ranks by relevance where `search_pubmed` passes no `sort` parameter, and its
arm lost 2 rounds to the outages that prompted the second backend. Which of
those drives the fourfold gap is left open.

An outside check against library subject headings
([`experiments/mesh_audit/RESULTS.md`](../experiments/mesh_audit/RESULTS.md))
grades the same citations and names the one genuine retrieval failure,
capecitabine, whose query returned 116 records including nine phase II trials
in advanced NSCLC while an eight-record page size kept 8. Nothing above has
been scored against a human label.

## Configuration both arms inherit

Both arms inherit the configuration `scripts/15_baseline_sweep.py` chose from
40: k = 500 genes per direction, no `qc_pass` requirement, minimum TAS 0.2,
consensus consolidation and a five-cohort selectivity panel, dose being the one
choice they cannot share. Two of its findings carry into every number above. A
short signature is unstable under cohort resampling, mean hit-list Jaccard 0.53
at k=50 against 0.75 at k=500 with the panel off. And the panel itself costs
stability, 0.49 to 0.80 falling to 0.44 to 0.63, so the filter this repository
argues for makes the hit list more sensitive to which patients built the
signature. The paired and unpaired TCGA signatures correlate at Spearman 0.967
over 20,530 genes while sharing only 16 of their top 20 hits, so both are kept
and both arms scored against each.
