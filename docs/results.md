# Results: the evidence behind every claim

The evidence behind each result the front page states in one line, in the same
order it states them. The narrative version of the same material is
[report.md](report.md), and `FINDINGS.md` is the lab notebook, in measurement
order, with every correction left in place.

### Benchmark results, complete arm
![CellGemma against measured Tahoe responses in A549](benchmark_results.svg)

The benchmark arm is finished: 376 of 376 compounds run, 372 scored. The four
dropped, erdafitinib, pemigatinib, SBI-0640756 and encorafenib, have no usable
ground truth and are named instead of counted out silently.

| Metric | Measured (n = 372) | At the half sample (n = 189) | Baseline |
|---|---:|---:|---|
| Direction agreement | **0.887** [0.726-0.960] | 0.890 | 0.517 a coin flip |
| AUROC, up vs down | **0.891** | 0.894 | 0.500 |
| Spearman, gene ranking | **0.533** | 0.533 | 0.000 |
| Top-100 gene agreement | **0.910** | 0.915 | - |
| Beat the shuffled baseline | **93.5%** (348 of 372) | - | - |
| Beat always-guess-the-majority | **87%**, median margin **+0.251** | 88%, +0.246 | - |
| **Below** the majority baseline | **50 of 372 (13%)**, worst **-0.546** | 22 of 189 (12%) | - |

The half-sample column is kept because nothing moved by more than 0.011 between
189 compounds and 372, which is the evidence that the result is not an artefact
of which compounds finished first.

Quote the margin, not the headline: one direction dominates in a cancer line under
a drug, so the honest figure is the median margin of +0.251 over always guessing
it, achieved on 87% of compounds individually. Since 13% of compounds sit at or
below that baseline, no median is an effect size by itself, and the figure plots
one dot per compound.

Every compound here is in Tahoe, which is in CellGemma's fine-tuning mix, so this
measures recall of training data. It is a floor, not evidence of generalisation;
the transfer question is class B and a separate number.

#### Two confounds, checked

Accuracy rises with how much the drug moved the transcriptome, which is the right
name for the effect. By quartile of genes moved, recomputed from
`results/benchmark_vs_tahoe.csv` by `scripts/25_summarise.py` and passed into the
figure, so figure and text cannot disagree
(`scripts/17b_benchmark_confounds.py` ran the n = 189 column):

| Quartile of genes moved | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| Median genes moved | 567 | 1,124 | 1,857 | 3,732 |
| Direction agreement, n = 372 | **0.799** | **0.918** | **0.891** | **0.924** |
| at n = 189 | 0.799 | 0.891 | 0.941 | 0.922 |
| on the first 96 | 0.846 | 0.848 | 0.927 | 0.864 |
| majority-direction baseline | 0.579 | 0.619 | 0.593 | 0.568 |

The dip moved between n = 189 and n = 372, so quartile detail at this n is noisy
and only the first-to-last contrast is solid; the 96-slice had no clean trend at
all. The margin over the baseline, unlike the agreement, rises monotonically from
+0.201 to +0.315, and the baseline itself is flat, so it is not simply getting
easier for lopsided responses.

It was called a potency confound until, at n = 189, a partition built from genes
moved and one built from a potency annotation agreed to three decimals, 0.798 /
0.891 / 0.942 / 0.919 against 0.799 / 0.891 / 0.941 / 0.922: one partition under
two names, and response magnitude is the name the data supports.

The correlation between a compound's score and how many genes it moved is +0.240
for direction agreement and +0.330 for gene-level correlation on the complete arm,
against +0.228 and +0.319 at n = 189 and +0.16 and +0.29 on the 96-slice, computed
independently in two threads from the same table. The weakest quarter, 93 compounds
moving 108 to 828 genes, is predicted materially worse than the rest; it still
clears its own shuffled baseline on 84 of those 93, but a library of quiet
compounds would score at the 0.80 end of this range, not the 0.94 end.

The 50 of 372 below the baseline, worst case -0.546 (larotrectinib sulfate), match
22 of 189 at the half sample and 11 of 96 before that, so the tail is stable.

#### How many draws a generative perturbation model actually needs

![Depth buys ranking stability, not accuracy](draw_sensitivity.svg)

This falls out of the benchmark design at zero GPU cost, since every benchmark
compound already has 30 draws (`scripts/13_draw_sensitivity.py`, 20 resamples per
point, 186 compounds). Every number below is read from
[`results/draw_sensitivity.csv`](../results/draw_sensitivity.csv):

| Draws | Mean score | Spread | Bias vs 30 | Top-20 recall | Top-100 recall |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.815 | 0.045 | -0.010 | 0.80 | 0.97 |
| 2 | 0.817 | 0.032 | -0.008 | 0.85 | 0.96 |
| 4 | 0.822 | 0.023 | -0.003 | 0.90 | 0.98 |
| 8 | 0.823 | 0.014 | -0.002 | 0.90 | 0.99 |
| 15 | 0.825 | 0.009 | -0.000 | 0.95 | 0.99 |
| 30 | 0.825 | - | +0.000 | 1.00 | 1.00 |

Depth buys ranking stability and not accuracy. The accuracy difference between 1
draw and 30 is 0.0101, roughly a fifth of the spread at one draw, while top-20
recall climbs from 0.80 to 1.00; sampling cuts the spread from 0.045 to 0.009
without moving the central estimate, the draw-to-draw variance being in which genes
get named. On retrieval, more draws are fractionally worse, -0.006 from one draw to
thirty, within noise.

This contradicts an earlier argument in the project, that a shallow selection pass
would lose true hits. For accuracy that is close to false, one draw being 0.0101
from thirty; for ranking it is partly true, a 4-draw pass recovering 98% of the top
100 while top-20 recall improves to 30 draws. The 29-wall-hour run is not being
rebuilt, but the justification is corrected from "matched depth is necessary" to
matched depth being cheap here.

> Read the recall figures as coarse. Top-20 recall over 186 compounds moves 5
> percentage points per compound missed, so 0.80 and 0.90 are one or two
> compounds apart, not meaningfully different. A rerun at 376 is queued.

### The deepest result: the predictions are drug-agnostic

![A real experiment does no better than the model](retrieval_control.svg)

Every other metric compares a prediction to the measurement for the same compound,
which cannot distinguish drug-specific knowledge from a plausible generic
response. So correlate each prediction against every measured response and ask
where its own lands; 0.5 means no drug-specific information, 1.0 perfect retrieval
(`scripts/19_retrieval_control.py`). Over 371 compounds the retrieval score is
0.595 mean, 0.643 median, the own measurement ranking first for 2.7% of compounds
and in the top 10% for 21.6%, rounded elsewhere in the repo to 3% and 22%. A
prediction correlates with its own compound's measurement at +0.145 and with a
different compound's at +0.125: a gap of 0.02, statistically real at p = 0.0016
and practically almost nothing.

#### The ceiling, which has to be quoted beside it

Read alone, 0.595 looks like an indictment. Two controls, run afterwards by
independent routes, show why it is not.

| retrieving its own Tahoe measurement | n | mean | median | ranked 1st | top 10% |
|---|---:|---:|---:|---:|---:|
| CellGemma prediction, A549 | 371 | 0.595 | 0.643 | 2.7% | 21.6% |
| **Tahoe technical replicate**, same drug on a second plate | | **0.611** | **0.658** | | |
| real L1000 experiment, A549 (different platform) | 157 | 0.610 | 0.657 | 3.2% | 12.7% |
| real L1000 experiment, HT-29 | 188 | 0.540 | 0.529 | 1.6% | 11.2% |

Read that table down a column and not across one: the CellGemma row is scored
against its own training atlas at matched platform and dose, the L1000 rows are a
different platform at a different dose over smaller n, and the `top 10%` column
depends on pool size. The weight falls on CellGemma against the Tahoe technical
replicate, the same platform and the honest ceiling, Tahoe having run 20 of the
A549 compounds on more than one plate. CellGemma sits inside the range set by
actual experiments, the within-platform replicate agreeing with the cross-platform
number to the third digit. The model is below the replicate by 0.016 on the mean
and 0.015 on the median, statistically real (paired p = 4.3e-06) and, on a scale
whose floor is 0.5, about 15% of the distance a real experiment travels above
chance. Gene by gene: two real replicates of one experiment correlate at a median
of +0.032 across genes, CellGemma's predictions with the measurement at +0.145.

An earlier README said "the information is in the data and the model does not have
it"; that overstated what these measurements show and is retracted. Retrieving drug
identity from a transcriptional response is near the limit of what the available
measurements support, so whether CellGemma is drug-specific is not answerable here.

Two things survive the ceiling. Two random drugs' real responses correlate at only
+0.066, so drugs do differ and the difficulty is in recovering that difference
across sources. And the compounds the model does retrieve are panobinostat,
belinostat, digitoxin, harringtonine and clobetasol: HDAC inhibitors, a cardiac
glycoside, a protein synthesis inhibitor, a corticosteroid, the profile of a model
operating on drug classes. This agrees with the [measurement
ceiling](#the-measurement-ceiling-and-what-it-does-to-the-generalisation-claim)
result, and both share one consequence: ranking compounds by connectivity cannot
work, for CellGemma or for L1000, neither carrying enough drug-specific signal. That
is the honest explanation for the 38th-percentile baseline below.

#### What this does to the one result that was holding up

The scope table below used to call gene-level prediction "untouched and good". A
model predicting the average drug response and ignoring its input would score much
of that 0.89, so any claim built on the gene-level number has to say how much is
drug-specific, and these measurements cannot separate the two.

#### The rescue was tried and it failed

Rebuilding the disease signature from drug-responsive genes instead of
tumour-versus-normal extremes, the fix the weighting diagnosis points to, made
things worse: on held-out compounds Spearman went from +0.189 to -0.023, below
doing nothing at all, with top-10 recall falling from 2 of 10 to 0 of 10 (quoted
elsewhere as +0.19 to -0.02). The responsive genes surviving such a filter are the
generic proliferation genes, so restricting to them concentrates the drug-agnostic
component, and the diagnosis below does not prescribe intersecting before taking
the top k.

### The central negative result: the ranking step does not work

On the benchmark arm the ranking statistic can be computed twice, once from
CellGemma's output and once from the experimental data. They do not agree.

| | |
|---|---|
| Correlation between predicted and measured hit score | **+0.161** (p = 0.063) |
| Of the 20 compounds a perfect predictor would pick, the model's top 20 recovers | **2** (chance expectation 3) |

Two of twenty is chance. The hit score carries essentially no information about
which compounds actually reverse the signature.

#### Scope: what this does and does not invalidate

Gene-level prediction is real but mostly not drug-specific: 0.887 direction
agreement over 372 compounds against two null baselines, yet a prediction matches
its own compound's measurement barely better than another compound's (+0.145 vs
+0.125). The ranking step, which turns those predictions into a ranked candidate
list, has no support at all, r = +0.16 with top-20 recall at chance, and it is the
step a repurposing screen rests on. The model works; the method built on it does
not, at least for this disease and signature, so what follows is a change to how
the shortlist is built, see [how candidates are picked
instead](method.md#so-how-are-candidates-picked-instead).

#### Why: the statistic's weights land where the signature is uninformative

At the set level the signature is not the problem. The canonical counts,
reconciled between two threads that measured this independently
(`scripts/18b_signature_responsiveness.py`):

| | |
|---|---:|
| Signature genes at k=150 | 300 |
| Present in Tahoe's A549 gene space | **279** (21 absent entirely) |
| Measured for any one compound | median **237**, range 207-258 |
| Significantly moved per compound | median **15** |
| Never moved by any of 375 compounds | **60** of the 279 present (81 of 300 counting the absent) |
| Signature genes moved, as a share of gene-compound pairs | **7.4%** vs **6.4%** for genes generally |

Signature genes move slightly more often than genes in general. An earlier README
said "about 3 of 300", a different quantity, and the two threads briefly disagreed
on the denominator, a per-compound median (237) being quoted where the gene-space
count (279) belonged; the per-compound count varies because the cell-count filter
drops different genes for different contrasts.

The mechanism is narrower and worse. The weighted-KS statistic leans hardest on
the signature's extremes, and in a solid tumour those are tissue-identity genes:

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

Surfactant protein C is the most tumour-depleted gene in lung adenocarcinoma and
not one of 375 compounds moved it; FABP4 is another signature gene at zero. What
does move is generic proliferation and xenobiotic response: TOP2A in 247 to 251 of
396 contrasts, CYP24A1 in 212 to 226, then RRM2 and CENPF. So the score rests on a
handful of proliferation genes while the genes that define the disease contribute
noise at the heaviest weights. The weighting is standard CMap practice and exactly
wrong here, which is why no amount of model quality fixes it, and it unifies two
results that looked separate: the classical baseline's 38th percentile on known
LUAD drugs and CellGemma's hit-score correlation of +0.161 are one failure, that
of connectivity scoring a bulk tumour signature against a cell-line response.

The first explanation was wrong. Direction accuracy on signature genes appeared
clearly worse than elsewhere, 0.61 against 0.70 and worse in 80% of compounds, but
restricted to genes the experiment actually moved the gap disappears: 0.833
against 0.887, a per-compound difference of +0.002. The deficit came from scoring
genes the drug never touched, where the measured direction is arbitrary noise.

If the signature rebuild does not help, the conclusion is that signature reversal
against a bulk tumour signature does not work in a cell line for this disease, the
reason being a near-disjoint gene-set problem. Rescoring is CPU-only, so it does
not change the queued runs.

#### The measurement ceiling, and what it does to the generalisation claim

Tahoe and L1000 do not agree with each other about the same compound in A549. Over
the 158 compounds measured on both platforms, on the 978 genes L1000 physically
measures instead of inferring:

| | n | median Spearman | direction agreement |
|---|---:|---:|---:|
| Tahoe vs L1000 in **A549** (lung) | 158 | **+0.010** | 0.503 |
| …restricted to compounds active on both | 66 | +0.024 | 0.508 |
| Tahoe vs L1000 in **HT-29** (colon) | 188 | **+0.000** | 0.499 |
| …restricted to compounds active on both | 67 | +0.035 | 0.510 |
| within L1000, two replicates, matched conditions | | +0.70 | |
| CellGemma vs Tahoe (its own training data) | 372 | +0.53 | 0.887 |

Direction agreement of 0.503 is a coin flip, so two real measurements of one drug
in one cell line agree essentially not at all. The all-gene version is +0.006, so
L1000's imputed genes are not the cause.

It is not a property of A549: repeated in HT-29, a different tissue with different
driver biology, the same 375 compounds and an independent L1000 pull, it reproduces
at median +0.000 and direction agreement 0.499. Nor is the pipeline broken, since
the compounds that do agree are the ones with overwhelming effects, in A549
panobinostat 0.36, idarubicin 0.28, amsacrine 0.20, mitoxantrone 0.19, and in HT-29
artesunate 0.28, vinblastine 0.24, bortezomib 0.24, trametinib 0.19, which is
sensible in both lines. The signal is simply tiny. Conditioning on activity lifted
the within-L1000 reproducibility ceiling from 0.09 to 0.70, and here it moves the
number only from 0.010 to 0.024 and from 0.000 to 0.035, so inactive compounds are
not the cause.

What is confounded: Tahoe is 0.5 µM, A549 L1000 is 4 to 10 µM at 24 h, and dose,
timepoint, assay and analysis pipeline all differ at once, so this measures
platform plus protocol. It is still the only comparison available.

Three consequences, the first two unwelcome.

1. CellGemma's 0.53 against Tahoe is far above cross-platform agreement, not near
   it, so the hoped-for reading that the benchmark has hit the resolution of the
   assays is wrong, and on its own fine-tuning data it reads as recall. There is no
   meaningful cross-platform ceiling for 0.53 to be near.
2. The class B comparison will land near zero and that null will say almost nothing
   about the model: if two real measurements of one compound in one cell line agree
   at 0.01, scoring a prediction learned from one platform against the other cannot
   separate a good model from a bad one. The expectation is recorded before the
   run, and the comparison will still be reported.
3. The coverage argument gets stronger, a catalogue disagreeing with another this
   badly being a weak alternative to prediction whatever share of the library it
   covers.

> This project has no measurement of generalisation, and cannot obtain one from
> the available data. Class A measures recall of fine-tuning data. Class B's
> comparator disagrees with class A's comparator at chance, so it cannot measure
> anything. Class C has no ground truth by construction.

What it does have is three real things: a recall benchmark the model passes
convincingly, an allele-specificity control with one measured side, and a
demonstration that the classical alternative is weak.

### What the stability finding changes in this arm

Both arms score the same way against the same signatures, so two findings of the
baseline sweep ([Choosing the baseline's configuration without
cheating](#choosing-the-baselines-configuration-without-cheating)) apply here
identically. Signatures are 500 genes per direction, not 150, since
`Signature.from_lfc` defaults to `k=500`: the conventional 150 comes from L1000's
978 landmark genes, which is not the space either arm works in, and short
signatures measured unstable under cohort resampling.

Selectivity is reported as a distribution and not a number, being a difference of
two noisy connectivity scores. `scoring.stable_selectivity` takes one score dict
per resampled signature and returns a median, an IQR and a sign consistency, the
fraction of resamples in which the compound is selective at all. Sign consistency
decides a hit, since selectivity that flips sign with the patient draw is not
selectivity however good its median, and the value is reported beside the compound
instead of serving as a threshold. The filter also makes the hit list look
mechanistically worse, correctly, since it demotes HDAC and proteasome inhibitors,
the catalogue's most coherent compounds precisely because they perturb
everything.

### Part 3: does predicting a response beat looking it up?
![What the measured catalogue can and cannot answer](method_comparison.svg)

Signature reversal against measured profiles is twenty years old, so the classical
method is implemented here as a first-class arm and the two are compared on three
questions. The baseline uses CMap / LINCS 2020 Level 5 profiles, 9,294 measured
A549 compound signatures from the published GCTX, scored with the same signature,
statistic and cell line as the CellGemma arm; only the source of the expression
estimate differs.

```
python scripts/10_fetch_l1000.py --cell A549          # ~30 s, no GPU
python scripts/02b_repurposing_hub_library.py          # approved-drug library
python scripts/11_baseline_l1000.py --self-test vorinostat --library data/library_hub_all.parquet
python scripts/14b_measurement_ceiling.py --library data/library_hub.parquet
python scripts/12_compare_methods.py --library data/library_hub.parquet \
    --siginfo data/lincs/siginfo_beta.txt
```

`10_fetch_l1000.py` does not download the 35.5 GB Level 5 matrix: it reads the
GCTX's byte offset, works out where each wanted signature lives, and pulls those
rows with HTTP range requests, 9,294 signatures in about twelve seconds.

#### The baseline works, and that is checked on real data

A synthetic test proves arithmetic, not that the pulled matrix is oriented
correctly or that the gene symbols line up. So the positive control inverts one
compound's real measured profile and asks which compound best reverses it; the
answer must be that compound.

| Seed | Its own rank | Of the next 20 hits | Library base rate |
|---|---|---|---|
| vorinostat (HDAC inhibitor) | **1 / 3,078** | 5 of 6 annotated are HDAC inhibitors | 0.7% |
| bortezomib (proteasome inhibitor) | **1 / 3,078** | | 0.6% |

Recovering the seed shows the cache is wired up; recovering its mechanism class
from independent molecules, ricolinostat, resminostat, abexinostat, droxinostat,
shows the measured profiles carry real pharmacology.

#### Choosing the baseline's configuration without cheating

Setting the classical arm's knobs by watching where the known lung-cancer drugs
land would be fitting to the comparison's own outcome measure. So
`scripts/15_baseline_sweep.py` sweeps 40 configurations and selects on two criteria
fixed in advance: agreement between the hit lists built from the paired and the
unpaired TCGA signature, and whether the top 100 shares curated mechanisms more
often than a random draw of the same size. The known-drug list lives in the same
file but is never read during selection.

One criterion misbehaved. With the selectivity panel on, mechanism coherence goes
sharply negative, around z = −5, which is the filter working: the classes it
demotes (HDAC inhibitors, proteasome inhibitors, topoisomerase poisons) are exactly
the coherent ones. The configuration was chosen on stability alone, from this
mechanism and not from where any drug ranked.

| Knob | Effect on hit-list stability |
|---|---|
| signature gene count | **large**, mean Jaccard 0.53 at k=50 vs 0.75 at k=500 (no panel) |
| the selectivity panel | **large**, stability falls from 0.49–0.80 to 0.44–0.63 |
| `qc_pass` filter | small (0.66 vs 0.68) |
| minimum TAS | small (0.65 vs 0.68) |
| median vs consensus consolidation | negligible (0.668 vs 0.666) |

Two of these carry into the writeup: a short signature is unstable, hence k=500
and not the conventional 150, and selectivity costs stability, so the filter the
repo argues is the method also makes the hit list more sensitive to which patients
built the signature.

Chosen configuration: k = 500, no `qc_pass` requirement, minimum TAS 0.2,
consensus consolidation, five-cohort selectivity panel (BRCA, KIRC, LIHC, PRAD,
THCA, each paired primary-only from the same Xena source as the LUAD signature).
The CellGemma arm inherits every one of these identically. The one choice that
cannot be shared is dose, and it is stated wherever results appear.

#### The baseline's own hit list, and an honest negative

Scored against the paired TCGA-LUAD signature (58 patients, each contributing
their own adjacent normal), over the 3,078 compounds with a QC-passing A549
profile, classical reversal does not recover the drugs that treat this disease. At
the configuration above, selectivity filter on, the known drugs sit at a median
38th percentile of 2,564 compounds, where chance is the 50th. Vinorelbine at 66 is
the one real hit; afatinib is at 1,702, gemcitabine 1,268, pemetrexed 963,
etoposide 970, docetaxel 424, and erlotinib, gefitinib, osimertinib, crizotinib,
carboplatin and cisplatin drop out entirely at this TAS threshold. So the fair,
filtered, best-configured classical baseline is very slightly better than random.
The unfiltered run, scored before the panel existed, over the same 3,078
QC-passing compounds against the paired signature:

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

The top of that list is instead uncharacterised BRD screening compounds, a
glucagon receptor antagonist, a serotonin partial agonist and two corticosteroids.
Two entries are mechanistically coherent, idasanutlin (RG-7388, MDM2 inhibitor;
A549 is TP53 wild-type) and NCH-51 (HDAC inhibitor), but they sit among noise. Part
of this is correct behaviour, afatinib ranking low in A549 being right since A549
is KRAS G12S and EGFR-wild-type; the chemotherapies landing mid-pack is the harder
result. This run has no selectivity panel, so it is the unfiltered baseline. Either
way it is the number CellGemma has to beat, and it is a low bar.

#### How much does the signature choice matter?

The paired and unpaired signatures correlate at Spearman 0.967 over all 20,530
genes, but their top-20 hit lists share only 16 compounds and their top-100 only
85, so a signature can look robust by every global statistic and still move a
quarter of the hits at the top. Both signatures are kept and both arms scored
against each.

#### 0. What has the model already seen?

Both datasets available as ground truth are ones CellGemma was fine-tuned on,
which decides what any accuracy number can mean. Of 2,427 launched drugs:

| Category | Compounds | What a comparison there measures |
|---|---:|---|
| A, in Tahoe or TISCH2 | 227 (9%) | recall of training data: a floor, not an accuracy |
| B, in L1000, not Tahoe | 1,408 (58%) | seen on another platform, under other conditions: the nearest measurable thing to generalisation |
| C, in neither | 791 (33%) | nothing, no ground truth exists for these by construction |
| U, unresolved | 1 (<1%) | could sit inside TISCH2's two unnamed regimens; held out of every claim |

Category B asks whether the model learned transferable biology or per-dataset
artefacts. Category C is the part the screen is for, and the part validated not
against a measurement but against the genotype controls, mechanism coherence and
retrospective clinical history.

CellGemma ships thirteen decoders, one per fine-tuning dataset: `dong`,
`emeraldbay`, `hepg2`, `jurkat`, `k562`, `l1000`, `norman`, `parse`, `rpe1`,
`sciplex`, `tahoe`, `tisch`, `vcc`, taken from the weights and not the paper, so
the mapping from filenames to datasets is a reading of the names. Compound lists
were obtained and checked for `tahoe` and `l1000`. Eight of the remainder contain
no compounds: `norman` is CRISPRa in K562, `k562`, `rpe1`, `jurkat` and `hepg2` are
CRISPRi, `vcc` is single-gene knockdown, `dong` and `parse` are PBMC cytokine
screens. Three gaps remain: `sciplex` and `emeraldbay`, compound datasets not
reachable from here, and `tisch`, clinical single-cell data whose perturbations are
real therapies, bortezomib and ibrutinib as single agents plus platinum and taxane
chemotherapy.

That last was a live risk, bortezomib being a positive control elsewhere in this
repo. Resolved by transcribing Table A.1: of TISCH2's 20 cohorts, 16 are
antibodies, CAR T products or radiotherapy, out of scope because CellGemma takes
SMILES; three name a small molecule (bortezomib, ibrutinib, temozolomide) and are
now category A; two are regimens the paper does not name, "neoadjuvant
platinum/taxane chemo" and "targeted anti-myeloma drug regimens". Every drug those
two could contain is held in category U, which costs exactly one compound,
nedaplatin, the platinums, taxanes and anti-myeloma agents having been in L1000
already. So category C means "not found in the two sources that could be checked",
an upper bound on what is genuinely unseen.

#### 1. Agreement: run on the discovery arm

The first run used the wrong arm: the earlier numbers here (n = 46, Spearman
+0.154) came from `benchmark_hits.csv`, the Tahoe-seen benchmark arm. The screen
the repurposing claim rests on is the discovery arm, now at 320 compounds in
`discovery_hits.csv`, and everything below is that arm.

Only 134 of the 320 can be ranked at all. 186 (58%) move fewer than five signature
genes per draw and are flagged `scorable=False`; scored anyway their connectivity
is an artefact of an almost-empty intersection, so they are dropped before ranking
and the count is printed. The benchmark arm's figure was 41%, the discovery library
being largely non-oncology, and that gap between arms is itself a finding about
what a signature-based screen can be pointed at.

Result, n = 24 shared with a measured A549 profile at the baseline's chosen
configuration:

| | value |
|---|---:|
| Spearman | **+0.045** |
| 95% CI (bootstrap, 2,000 resamples) | −0.408 to +0.497 |
| Kendall tau | +0.043 |
| Pearson r | +0.198 |

No detectable agreement, the interval far too wide to say anything else,
p(rho ≤ 0) = 0.42. This was predicted and written down before the run, the two
platforms agreeing with each other at +0.010. n = 24 is underpowered, and the
target moved: detecting a correlation of this size at 80% power needs n ≈ 328
scorable compounds, which at a 42% scorable rate means roughly 800 compounds
screened, not 328.

| category | n | Spearman |
|---|---:|---:|
| A, in Tahoe (recall) | 8 | +0.238 |
| B, L1000 only (the interesting one) | 16 | +0.050 |
| C, neither | 0 | |

Category B is now two-thirds of the overlap, where in the benchmark arm it was
empty. Both strata are far too small to separate, and the A row sitting above the
B row at n = 8 is not evidence of anything yet.

#### 1b. Gene-level agreement: run for the first time

The raw run cache has landed: 123 compounds of per-draw JSONL, 30 draws each, 32 of
them with a measured A549 L1000 profile for the same molecule. Predicted against
measured gene ordering, over the ~5,000 genes they share:

| | Spearman rho |
|---|---:|
| median | **−0.007** |
| 25th–75th pct | −0.054 to +0.052 |
| fraction > 0 | 0.47 |
| median, single draw instead of the consensus | −0.007 |

Read it against what a real experiment scores on the same test, not against 1.0:
Tahoe's own measured A549 responses correlate with L1000's at a median +0.006 over
all genes (n = 158). A prediction and a plate somebody ran land in the same place,
so what fails is the bridge between platforms. Depth does not help either, the
consensus over 30 draws and the first draw alone agreeing to three decimals. The
consensus pools draws on within-draw percentile and not position, since rank 200
means different things in a 400-gene draw and a 3,000-gene one, and a gene a draw
never mentions counts as that draw's middle.

#### 2. Hit overlap: chance, where it is measurable at all

| top k | in both | expected by chance | Jaccard |
|---:|---:|---:|---:|
| 5 | 2 | 1.0 | 0.25 |
| 10 | 5 | 4.2 | 0.33 |
| 15 | 9 | 9.4 | 0.43 |
| 25 | 24 | 24.0 | 1.00 |

Overlap tracks chance at every cut-off that is not degenerate, and the k = 25 row
is degenerate: with 24 shared compounds a top-25 list is every compound, so its
Jaccard of 1.00 is arithmetic, printed so that nobody finds it and believes it. A
top-k comparison needs roughly 10k shared compounds, so k = 10 needs about 100 and
k = 25 about 250, and neither is available yet.

#### A name join can break in both directions, and it did

Tahoe writes `Crizotinib (hydrochloride)`, CMap writes `crizotinib`. Joined on the
raw string, the first run of this comparison matched 4 compounds and reported a
confident-looking +0.80, so the join normalises salts, stereo prefixes and
punctuation. But Tahoe also holds `crizotinib`, `(S)-Crizotinib` and `Crizotinib
(hydrochloride)` as three separate wells with three separate measurements, and
`Trametinib` beside `Trametinib (DMSO_TF solvate)`, 20 such collisions among its
379 compounds. Within-pair agreement for a salt pair is 0.054 against 0.317
between random compounds, so these are not replicates of one experiment, and
keeping whichever row came first quietly halves n. The join therefore groups by
normalised name, names every collision, and resolves it by a stated policy
(`--salt-policy base|drop|mean`, default `base` = the unadorned form); the
compound-level tables above have no collisions.

The already-published numbers were audited for this. Tahoe rows were always grouped
on the raw name in `16b_platform_agreement.py` and `19_retrieval_control.py`, so no
measurements were merged, but two wells of one molecule can share one L1000
consensus profile, mild pseudo-replication in the n. Restricting to one well per
molecule:

| | as published | one well per molecule |
|---|---:|---:|
| A549 platform agreement, median Spearman | +0.010 (n=158) | +0.009 (n=150) |
| HT-29 platform agreement | +0.000 (n=188) | −0.001 (n=173) |
| retrieval control, A549 mean | 0.610 (n=157) | 0.610 (n=149) |
| retrieval control, HT-29 mean | 0.540 (n=188) | 0.531 (n=173) |

Nothing moves by more than 0.009, so the numbers stand.

#### What each comparison needs before it is quotable

Comparison 3 is done and needed no screen; 1 is underpowered with an interval
spanning zero; 1b has run and sits at the cross-platform floor; 2 is at chance
where it is not degenerate. Nothing here needs the full library: the order was
shuffled with a recorded seed, so any prefix is an unbiased random sample, and
every number above is reported with its n.

#### Superseded: the benchmark-arm run of this comparison

Kept because the substitution should be checkable. Over 46 compounds of
`benchmark_hits.csv`: Spearman +0.154, bootstrap 95% CI −0.129 to +0.416, Kendall
+0.100; top-k overlap 1/5, 1/10, 6/15, 15/25 against 0.5, 2.2, 4.9, 13.6 expected.
Every compound was category A. Same conclusion, wrong arm, and run without the
`scorable` filter, which on that arm would have removed 41%.

#### 3. Coverage: measured, and it is the real argument

Of 2,427 launched drugs with a structure in the Broad Drug Repurposing Hub:

| Catalogue | Can be scored by reversal | Cannot |
|---|---:|---:|
| A549, any dose/time/QC | 1,201 (49%) | **1,226 (51%)** |
| any L1000 cell line | 1,548 (64%) | 879 (36%) |
| A549, the strict exemplar cache scored here | 917 (38%) | 1,510 (62%) |
| A549, exemplar **and** passing CMap's own QC | 457 (19%) | **1,970 (81%)** |

Half the approved pharmacopoeia has never been profiled in a lung adenocarcinoma
line, and only one drug in five has a profile the catalogue's own quality control
passes: 3,126 of the 9,294 A549 exemplar signatures survive `qc_pass`, so the
usable catalogue is a third of its nominal size. 88 of those compounds are in a
mechanism class with a LUAD prior. The widest row is a bound the baseline cannot
reach, a profile in MCF7 being no answer about lung adenocarcinoma.

#### The ceiling, which makes every agreement number readable

An agreement number is meaningless without knowing how well the measurement agrees
with itself. Over 45,120 replicate pairs in A549:

| Replicate pairs | Median Spearman |
|---|---:|
| all pairs | 0.09 |
| active compounds only (TAS ≥ 0.2) | 0.36 |
| same dose and timepoint | 0.45 |
| **active, same dose and timepoint** | **0.70** |

Read the first row before the last. Pooled across doses and timepoints, two
measurements of the same compound in one cell line correlate at 0.09, because most
L1000 signatures are of a compound that did nothing at that dose. Under matched
conditions on active compounds the ceiling is 0.70, not 1.0. So a modest
predicted-versus-measured correlation is not evidence the model failed, and any
claim resting on a single measured profile, the baseline's hits included, is
weaker than it looks.

---

## The completed screen, and what the shortlist found

Everything above is about whether the method works; this is what came out of it.
The screen has since run to completion, so the result below is the full library.
The shortlist submitted in December, drawn from the first 1,000 compounds, is kept
in `results/submitted_1000/` and compared against here.

### Provenance

The screen covers all 2,201 compounds in the discovery library, so it is complete
and not a sample, and every number below recomputes from
`results/full2201/candidates.csv`. The run is named by its inputs, not by a commit
hash that breaks on a rebase: the library is `data/library_discovery.csv`,
shuffled with seed `20261215`, and `library_hub.parquet` (2,427 rows) supplies
annotation only, the screen never reading it. The funnel:

| Step | n | |
|---|---:|---|
| screened | 2,201 | the whole discovery library, complete |
| rankable | 905 | **1,296 excluded (59%)**, too few signature genes named to be scored at all |
| selected | 36 | across **36 mechanism classes and 36 scaffolds** |

The 59% exclusion is a finding about the method's reach, not a pipeline wrinkle.
An excluded compound is never scored as a zero: `connectivity()` returns `NaN`,
the row is dropped before ranking, and `select()` cannot see it. The rate was 58%
at 1,000 compounds and 59% at 2,201, so it is a stable property of the library.

Three further properties, all printed and not inferred. The shortlist is 4% of the
905 rankable compounds. 25 of the 36 picks came from a mechanism class with more
than one candidate, where the coherence, genotype and stability weighting decided
something, and the other 11 were the only candidate in their class, so the
diversity constraint placed them. Only 17 of the 36 oppose the disease signature at
all, the direction a reversal candidate should have, so the shortlist says for
itself that reversal is not what selected it.

Pathway coherence is live in this run, spanning 0.0 to 1.0 across 26 distinct
values, where the submitted run's table carried exactly 0.0 in all 36 rows.
`genotype_delta` is still empty in all 36, so of the four declared inputs three
vary and one does not.

### The verdicts

All 36 assessed, zero `ERROR` rows, 175 verified citations, zero fabricated.

| Verdict | n | Compounds |
|---|---:|---|
| STRONG | 6 | encorafenib (9 citations), ceritinib (11), erlotinib (8), olmutinib (7), palbociclib (8), brigatinib (8) |
| PLAUSIBLE | 13 | alpelisib, amlexanox, belinostat, caffeine, chloramphenicol, cobimetinib, diltiazem, dipyridamole, etoricoxib, fexofenadine, olaparib, quinidine, sulfinpyrazone |
| WEAK | 6 | amantadine, benzbromarone, dapsone, gemfibrozil, methacholine, olanzapine |
| INSUFFICIENT_EVIDENCE | 11 | armodafinil, buflomedil, capecitabine, flunisolide, halcinonide, ospemifene, pretomanid, probucol, pyrazinamide, quinestrol, travoprost |

Of 36 mechanistically distinct candidates from a complete screen of 2,201 approved
drugs, 6 have strong published support, 19 have some, and 11 have essentially none.
Those 11 are an absence of published evidence and not evidence against, the state
in which the next step is dosing cells.

The strong tier is made entirely of drugs already in oncology: all six are cancer
drugs, five hold a United States approval (olmutinib does not), and four of those
five are approved for lung cancer. None matches A549's genotype, every citation
naming a genotype naming BRAF V600E, EGFR-mutant or ALK-rearranged disease while
A549 is KRAS G12S with no EGFR, BRAF or ALK variant listed. A strong verdict
therefore means strong published literature about the drug in lung cancer, not a
good bet in the cell line screened, and it is why the selector may not reward
published evidence. Encorafenib is the clearest case, now approved in metastatic
BRAF V600E NSCLC with a limitation of use against wild-type BRAF, which makes it
not repurposing at all. Palbociclib is the only one of the six with no lung
indication, and the weakest under the subject-heading audit, 1 passing citation of
8 ([`experiments/mesh_audit/RESULTS.md`](../experiments/mesh_audit/RESULTS.md)).

One `INSUFFICIENT_EVIDENCE` verdict has a named cause. Capecitabine's round-one
query returns 116 records, including all nine phase II trials of capecitabine
combinations in advanced NSCLC, and the agent kept the first eight: an
eight-record page size discarded the trial literature. Of the other ten, six are
real absences with nothing indexed anywhere and three (armodafinil, probucol,
pyrazinamide) return records that do not bear on the question.

### How much of this shortlist is the selector and how much the data

Only 8 of the 36 submitted candidates survive the full run: alpelisib,
armodafinil, buflomedil, dipyridamole, erlotinib, fexofenadine, olanzapine and
sulfinpyrazone. That turnover was decomposed by experiment. Running the current
selection code against the frozen 418-compound pool, changing only the code, keeps
22 of 36, a figure read back from the cluster run and not recomputed from a clone.
So the code change alone replaced 14 candidates and screening the remaining 1,201
compounds replaced a further 14, and neither explains the turnover by itself.

The operative code change is the pathway-coherence fix. With coherence dead at
exactly 0.0 for every compound, `_normalise` mapped the column to a constant 0.5
and 40% of the declared weight could not order anything; live across 26 values that
weight does real work, and compounds whose curated annotation retrieves nothing now
score at the floor. Bazedoxifene is the worked example, in
[candidate_case.md](candidate_case.md), which carries a superseded banner for this
reason.

One limit of the selector: it writes no account of why it rejected anything. 905
compounds were scored and 36 selected, and the rejection file comes out holding a
single newline, so two separate attempts to explain individual exclusions both had
to reason from the selection code instead of from a record.

### The superseded shortlist, and the arms that were run on it

Everything from here on is about the 36 candidates chosen from the first 1,000
compounds, the submitted result, now superseded. It is kept because the robustness
arms below were run against it.

#### Provenance of the submitted run

The submitted run was frozen at 1,000 of the discovery library's 2,201 compounds,
45%, on the same inputs and seed as above, and every number below recomputes from
the committed tables in `results/submitted_1000/`. The funnel for that run:

| Step | n | |
|---|---:|---|
| screened | 1,000 | the shuffled prefix the cluster had completed at the cutoff (45% of 2,201) |
| rankable | 418 | **582 excluded (58%)**, too few signature genes named to be scored at all |
| selected | 36 | across **36 mechanism classes and 36 scaffolds** |

That 58% is the same property the completed screen measures at 59%, and worse than
the benchmark arm's 41% because the discovery library is mostly non-oncology drugs
that barely move these genes. The shortlist is 9% of the 418 rankable compounds. 20
of the 36 picks came from a mechanism class with more than one candidate and the
other 16 were the only candidate in their class, so roughly half the shortlist's
composition is the diversity constraint. Overlap with a top-36 by reversal score is
5 of 36 (14%), the two orderings disagreeing as the measured near-random ranking
implies, and the runner prints it beside the set.

Erlotinib, one of the two positive controls, is in the submitted set and is
unscorable on selectivity; alectinib, the other, is among the rankable 418 and in
the same state, so the panel-based sanity check cannot be performed, see
[docs/method.md](method.md#selectivity-is-missing-for-most-of-the-screen). The
candidate selection does not read that column, so the 36 are unaffected.

#### The verdicts

All 36 assessed, zero `ERROR` rows. Four candidates were lost to Europe PMC during
the pass and recovered by a rerun, the second run paying only for the four.

| Verdict | n | Compounds (verified citations) |
|---|---:|---|
| STRONG | 3 | erlotinib (2), binimetinib (5), selinexor (3) |
| PLAUSIBLE | 4 | alpelisib (2), fexofenadine (3), saquinavir (1), bazedoxifene (2) |
| WEAK | 3 | dipyridamole (1), norepinephrine (1), vorinostat (1) |
| INSUFFICIENT_EVIDENCE | 26 | |

Of 36 mechanistically distinct candidates drawn from 1,000 screened compounds, 3
had strong published support, 7 had some, and 26 had essentially none, again an
absence of evidence and not evidence against. A shortlist that came back mostly
well-supported would mean the selector had rediscovered the textbook. The
completed screen's higher strong tier, 6 against 3, is made entirely of oncology
drugs, a fact about what the literature holds and not about what the screen
found.

#### The same 36 candidates, run again on PubMed

Europe PMC spent hours of the final evening returning 503, so a second retrieval
backend was built and the whole pass was rerun on it, all 36 candidates, paired
against the delivered run. The result changes how the 26 should be read.

| Arm | records retrieved | kept by the verifier | pass rate | failed rounds | STRONG / PLAUSIBLE / WEAK / INSUFFICIENT |
|---|---:|---:|---:|---:|---|
| Europe PMC, delivered | 508 | 26 | **5.1%** | 2 | 3 / 4 / 3 / 26 |
| PubMed, robustness arm | 495 | 102 | **20.6%** | 0 | 4 / 11 / 2 / 19 |

Both arms are committed, `results/submitted_1000/FINAL_evidence.json` and
`results/submitted_1000/FINAL_evidence_pubmed.json`, with the dossiers beside them
and a per-candidate table in `results/submitted_1000/pubmed_arm_table.md`. Every
figure in this section, the eleven upward moves included, comes back out of those
two files with `python3 scripts/31_pubmed_arm.py`, which is standard library only
and runs from a clone. Retrieved is kept plus rejected, because the verifier is
shown every record that comes back.

These are whole-pass rates and they are far below the round-one rates quoted
earlier in the index comparison, 29.9% and 88.5%. The difference is not a
contradiction. Round one always names the drug, while 60 of the delivered run's 67
later-round queries drop the drug name to search the mechanism, and with
`--use-targets` off the verifier could only ask whether the compound itself was
named, so nearly every record those rounds returned failed by construction. See
[cap-sweep-design.md](cap-sweep-design.md) for the same effect measured on the
panel.

The delivered arm says 26 of 36 have essentially no published evidence. The PubMed
arm says 19. The two retrieved almost exactly the same number of records, 495
against 508, a difference of under 3%, so this is not one index covering more of
the literature than the other. It is the fraction of retrieved records that clears
the same verification rule, and that fraction differs fourfold with identical
verification code running on both sides.

Within the submitted run the delivered 3 / 7 / 26 was the reported figure. It was
the arm with a complete dossier, a journal recording every assessment, and a named
index behind every citation, and the PubMed arm sat beside it as a robustness
check and not as a replacement. Read together, the pair measures this project's
own instrument instead of reporting a better hit rate. The completed screen's
6 / 13 / 6 / 11 was run on PubMed throughout, so it carries the higher pass rate
by construction and is not comparable to the 26 without saying so.

Eleven of the 36 verdicts moved and every one of them moved upward, each tracking
a rise in its own verified citation count. That is worth separating from judge
variance, measured on the full 54-drug panel in
[docs/judge_variance.md](judge_variance.md): labels there move in both directions
and concentrate at PLAUSIBLE, the middle of the scale. Citation counts come out of
deterministic retrieval followed by deterministic verification and never reach the
judge. Monotone movement across eleven candidates, each with more verified sources
behind it, is what added evidence looks like and not what noise looks like.

The group pattern holds; individual moves do not all survive inspection, and the
reason generalises past this project. A drug that doubles as a laboratory reagent
is systematically overcounted by a keyword verification rule. Dipyridamole, one of
the eleven movers, is a standard nucleoside-transport inhibitor used as a tool
compound. Any paper using it as a reagent in a lung cell line names the drug and a
lung term in one abstract, and `verify_citation` asks only whether both appear.
Resolving its citation titles turned up one about chlorogenic acid in A549 cells,
which almost certainly mentions dipyridamole in passing, so that particular upward
move is probably an artifact. Bazedoxifene, the other mover whose titles were
resolved, holds up: the drug is named in the title of two of its five citations, in
the right disease, one of them an osimertinib combination.

The cheap mitigation is stated and not implemented on the final evening: prefer
citations that name the drug in the title, which would have caught dipyridamole
without touching anything else. Whether reagent mentions also contribute to the
fourfold pass-rate gap, on the reasoning that fuller abstracts give a reagent
mention more chances to land, is a hypothesis and not a measured cause.

Why the pass rate differs fourfold is not established, and is left open instead of
guessed at. The leading suspect is the order of results and not the membership of
the two corpora: `search_pubmed` calls `esearch` with no `sort` parameter, so
PubMed returns its own default ordering, while Europe PMC returns results ranked by
relevance. If that is the cause, the two arms differ in which records reach the
verifier at all, and they were never a clean comparison of two indexes. Testing it
needs one flag and a working Europe PMC.

#### STRONG means strong *literature*, not a good bet

In two of the three STRONG verdicts the dossier's caveat field is more informative
than the verdict.

Erlotinib is the control and not a discovery: a known EGFR inhibitor the selector
happened to pick, and A549 is EGFR wild-type. Its caveat says the direct clinical
support is "a single case report [1] plus a review [2]" and that efficacy "is
confined to the EGFR-mutant subset of lung adenocarcinoma." Its value is as the
sanity check on the literature step, since a candidate with real published evidence
returning STRONG is what licenses reading the 26 zeros as absent literature.

Binimetinib is the right drug class and the wrong 2 to 3% of patients: the
citations are BRAF V600E literature, encorafenib plus binimetinib being approved in
BRAF V600E-mutant NSCLC on the PHAROS trial, and BRAF V600E is 2 to 3% of cases,
not the KRAS biology this screen targets. The dossier says the cited evidence "is
driven by BRAF V600E (2–3% of cases) rather than lung adenocarcinoma biology as a
whole; in the more common KRAS-mutant setting, binimetinib's single-agent benefit
is unproven." The first summary written of this run read it as a KRAS result before
anyone opened the caveat field, which is the argument for the dossier being the
deliverable and the label an annotation.

Selinexor has the best mechanistic story and is already being pursued. An exportin
(XPO1) inhibitor approved in multiple myeloma is not a compound anyone screening
lung adenocarcinoma by hand would reach for, and the retrieved work is specific:
XPO1 is overexpressed in NSCLC and mislocalises p53, FOXO and RB, and selinexor has
been tested in KRAS G12C-mutant NSCLC cells and xenografts with sotorasib, the
genotype this project is built around, arrived at independently of it. The caveat
is the limit: the data are "preclinical (cell lines and mouse xenografts) ... with
no retrieved clinical evidence that selinexor produces benefit in lung
adenocarcinoma patients." It is not the candidate put forward, since a drug already
in development for this disease is no proposal. The two that survive that filter,
bazedoxifene and saquinavir, are argued through in
[candidate_case.md](candidate_case.md).

#### Two limits on the verdict scale

The verdict tracks verified citation count, and the drop rate varies enormously:
binimetinib kept 5 citations and lost 3, erlotinib kept 2 and lost 14, saquinavir
kept 1 and lost 20. A low verdict is therefore partly a statement about what the
verifier rejected.

The label moves by one notch between runs on identical evidence, measured at 86%
stability over the 54-drug evaluation panel, with every mover a borderline case
resting on thin evidence. So no one-notch difference between two compounds in the
table above is a finding. This pass ran the graph arm without `--use-targets`, so
every citation is about the compound itself and none is a target-level source.

#### The same 36 candidates, run again with `--use-targets`

The identical 36 candidates were also run with `--use-targets`, which lets a paper
verify on the compound's curated Repurposing Hub target as well as on its name;
the flag exists because the verifier was rejecting what the planner had been told
to search for. An earlier attempt at this comparison was abandoned, having put a
drug-only run on Europe PMC against a targets-on run that lost 28 retrieval rounds
across 17 of the 36 candidates while the service degraded. The comparison below
replaces it, both arms on PubMed with the index pinned, one shared retrieval cache,
and no lost retrieval rounds on either side.

| | drug-only | targets-on |
|---|---:|---:|
| Records retrieved | 495 | 457 |
| Kept by the verifier | 102 | 140 |
| Verifier pass rate | 20.6% | 30.6% |
| …citations naming the compound | 102 | 102 |
| …citations naming only the target | 0 | 38 |
| Failed retrieval rounds | 0 | 0 |
| STRONG / PLAUSIBLE / WEAK / INSUFFICIENT | 4 / 11 / 2 / 19 | 5 / 12 / 5 / 14 |

Read the middle rows before the last one. Compound-naming citations are 102 on both
sides, exactly, so the entire 102 to 140 gain is the 38 target-level sources.
Nothing here is new evidence about these drugs; it is evidence about their
annotated targets, which the dossier keeps under its own heading and labels per
source.

Six verdicts moved, all upward, and thirty did not, but the tally alone is the
wrong thing to quote.

- Vorinostat, plausible to strong, rests on the same eight citations before and
  after: nothing retrieved, nothing added, the judge reading one evidence set
  differently. That is one notch inside the measured 86% label stability and should
  be discounted.
- Three upgrades have no citation naming the drug at all. Buflomedil moved on two
  sources about ADRA1A, eliglustat on three about UGCG, thiothixene on three about
  DRD2, so each verdict is about the target, which is the labelling working as
  designed.
- A target-level upgrade is only as good as the target being a real mechanism
  here. ADRA1A and DRD2 are adrenergic and dopaminergic receptors, and ADRB1,
  behind oxprenolol's smaller move, is another; none has an established role in
  lung adenocarcinoma, and ADRA1A being expressed in lung tissue is no reason to
  dose buflomedil on A549.
- Paricalcitol is the one upgrade that holds, going from zero citations to seven,
  two of which name the drug itself, with real lung cancer literature behind its
  target VDR.

So the honest summary is one convincing gain and four resting on target inference,
not six upgrades. Of the 36 candidates, only three changed their compound-level
citation count at all (selinexor 9 → 6, paricalcitol 0 → 2, natamycin 0 → 1). This
is consistent with the earlier replay over cached records, where supplying targets
took verified citations from 97 to 171 on the evaluation panel, a floor on
retrieval and not a gain in support: 56 of the 74 papers it rescued were for drugs
already approved in lung cancer, the compounds needing the extra search least.

Neither candidate the project puts forward moved. Bazedoxifene stayed STRONG on
five citations and gained no target-level source at all; saquinavir stayed
PLAUSIBLE on three. Both for the same reason, a limitation of the method rather
than a result about the compounds: bazedoxifene's Repurposing Hub annotation is
ESR1 and ESR2 while its case here rests on gp130, which the annotation does not
record, and saquinavir's only annotated target is CYP3A4, a metabolising enzyme and
not a disease mechanism. The same blind spot made the pathway coherence score
useless for bazedoxifene. A target-driven method can only look where the
annotation points, and a repurposing hypothesis is interesting exactly when it
rests on an activity the annotation does not record.

Both dossiers and both evidence files are committed, and
`python3 scripts/31_pubmed_arm.py` recomputes every number in this section,
including which movers rose with no rise in their own citation count, from the
committed files with the standard library alone.
