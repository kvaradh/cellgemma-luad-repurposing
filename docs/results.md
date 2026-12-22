# Results: the evidence behind every claim

This is the **evidence file**. It holds the full argument for each result the
README states in one line, in the order the README states them, so a reader who
wants to check a number does not have to read the method again to find it.

Two companion files, so you know which to open:

* `README.md` -- the gap, the approach, the method, and how to run it. It
  summarises these results and links back here.
* `FINDINGS.md` -- the lab notebook, in the order things were measured, with
  every correction left in place and marked. Read that one for how a conclusion
  changed; read this one for what the conclusion is.

Section headings below are unchanged from the README they came out of, so any
link that pointed at them still finds them here.

### Benchmark results, complete arm
![CellGemma against measured Tahoe responses in A549](benchmark_results.svg)

The benchmark arm is **finished: 376 of 376 compounds run, 372 scored**. The
four dropped -- erdafitinib, pemigatinib, SBI-0640756 and encorafenib -- have no
usable ground truth, and they are named rather than counted out silently.

| Metric | Measured (n = 372) | At the half sample (n = 189) | Baseline |
|---|---:|---:|---|
| Direction agreement | **0.887** [0.726-0.960] | 0.890 | 0.517 a coin flip |
| AUROC, up vs down | **0.891** | 0.894 | 0.500 |
| Spearman, gene ranking | **0.533** | 0.533 | 0.000 |
| Top-100 gene agreement | **0.910** | 0.915 | - |
| Beat the shuffled baseline | **93.5%** (348 of 372) | - | - |
| Beat always-guess-the-majority | **87%**, median margin **+0.251** | 88%, +0.246 | - |
| **Below** the majority baseline | **50 of 372 (13%)**, worst **-0.546** | 22 of 189 (12%) | - |

**The half-sample column is kept on purpose.** Nothing moved by more than
**0.011** between 189 compounds and 372, and that stability is itself the
evidence the result is not an artefact of which compounds happened to finish
first. It is cheap to show and it answers the obvious question before it is
asked.

**Quote the margin, not the headline.** 0.887 direction agreement is not a
meaningful number on its own, because a fold-change direction is not a coin
flip: in a cancer line under a drug, one direction dominates. The honest figure
is the **median margin of +0.251 over always guessing the dominant direction**,
which the model achieves on **87% of compounds individually**, not only
in aggregate. The majority baseline is reported beside the headline everywhere
for that reason.

**And the tail travels with the median, every time.** The model is **below** the
majority baseline on **50 of 372 compounds (13%)**, worst case **-0.546**. One
compound in eight is at or under the baseline, so no median is an effect size on
its own, and the figure plots one dot per compound so a reader cannot skim past
it.

**And it is class A.** Every compound here is in Tahoe, which is in CellGemma's
fine-tuning mix, so this measures **recall of training data**. It is a floor --
failing it would have sunk the project -- and it is not evidence of
generalisation. The transfer question is class B and is a separate number.

#### Two confounds, checked

**Accuracy rises with how much the drug moved the transcriptome -- and that is
the right name for it.** The obvious objection is that a model only predicts
compounds that do something dramatic, which would be useless on a screening
library made mostly of quiet ones. Over the **complete 372-compound arm**, by
quartile of genes actually moved, direction agreement runs **0.799, 0.918,
0.891, 0.924** from fewest moved to most. The quartiles are not close together
in magnitude: their median compound moved 567, 1,124, 1,857 and 3,732 genes.

These numbers are recomputed from `results/benchmark_vs_tahoe.csv` by
`scripts/25_summarise.py` and passed straight into the figure, so the figure and
this paragraph cannot disagree. At the earlier n=189 they read 0.799 / 0.891 /
0.941 / 0.922 -- the same shape, with the dip in a different quartile, which is
the honest way to say that quartile-level detail at this n is noisy and only the
first-to-last contrast is solid.

This was called a *potency* confound until two independent partitions were
compared at n=189. One was built from genes moved and one from a potency
annotation, and they agreed to three decimals -- 0.798 / 0.891 / 0.942 / 0.919
against 0.799 / 0.891 / 0.941 / 0.922. Agreement that close across a partition
built from a different variable means it is **the same partition under two
names**, and
"response magnitude" is the one the data supports. "Accuracy rises with potency"
invites a pharmacology reading that was never measured; "accuracy rises with how
much the drug actually moved the transcriptome" is what was measured, and it is
the obvious thing to expect.

Two details that stop the panel being over-read:

- **The trend is not monotonic.** On the complete arm the third quartile
  (0.891) sits below the second (0.918), and at n=189 the dip was in the fourth
  instead. Whichever quartile it lands in, this is not a clean dose-response in
  magnitude -- only the quietest quartile is clearly worse than the rest.
- **The margins rise too**, monotonically, from **+0.201 to +0.315** over the
  majority-direction baseline. That rules out the easy explanation that the
  baseline is simply getting easier for lopsided responses: the baseline itself
  is flat across the quartiles (0.579 / 0.619 / 0.593 / 0.568). The margin is
  the statistic to read here, because it is the one that behaves.

The effect strengthens as the arm fills: the first 96-compound slice gave
0.846 / 0.848 / 0.927 / 0.864 and no clean trend. On the complete arm the
correlation between a compound's score and how many genes it moved is
**+0.240** for direction agreement and **+0.330** for gene-level correlation,
against +0.228 and +0.319 at n=189 and +0.16 and +0.29 on the 96-slice. Both figures were computed
independently in two threads from the same per-compound table and agree exactly.

The honest reading: the weakest quarter of the library -- 93 compounds moving
108 to 828 genes -- is predicted materially worse than the rest. It does not
collapse there, and it still clears its own shuffled baseline on 84 of those 93,
but
a library made of quiet compounds would be scored at the 0.80 end of this range,
not the 0.94 end.

**The tail is longer than the median suggests, and the median is not the
result.** The model fails to beat the majority-direction baseline on **50 of 372
compounds (13%)**, worst case **-0.546** -- the same proportion as the 22 of 189
at the half sample and the 11 of 96 before that. That is more than one compound
in eight at or
below zero, and no median is an effect size under those conditions. The figure
shows one dot per compound for exactly this reason -- a summary statistic lets a
reader skim past a tail that a dot strip does not.

Both numbers are reported because both are the kind of thing that gets found in
review if it is not stated first.

#### How many draws a generative perturbation model actually needs

![Depth buys ranking stability, not accuracy](draw_sensitivity.svg)

This is a result in its own right rather than a methods note, and it is the kind
of thing every user of a generative perturbation model needs and almost nobody
publishes. It also falls straight out of the benchmark design at **zero GPU
cost**: every benchmark compound already has 30 draws, so subsampling them
answers the question (`scripts/13_draw_sensitivity.py`, 20 resamples per point,
186 compounds).

Over the 186 compounds in the committed table, one draw scores **0.815** and
thirty score **0.825**, a difference of a hundredth, while top-20 recall climbs
from **0.80 to 1.00**. Every number below is read from
[`results/draw_sensitivity.csv`](../results/draw_sensitivity.csv):

| Draws | Mean score | Spread | Bias vs 30 | Top-20 recall | Top-100 recall |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.815 | 0.045 | -0.010 | 0.80 | 0.97 |
| 2 | 0.817 | 0.032 | -0.008 | 0.85 | 0.96 |
| 4 | 0.822 | 0.023 | -0.003 | 0.90 | 0.98 |
| 8 | 0.823 | 0.014 | -0.002 | 0.90 | 0.99 |
| 15 | 0.825 | 0.009 | -0.000 | 0.95 | 0.99 |
| 30 | 0.825 | - | +0.000 | 1.00 | 1.00 |

**So depth buys ranking stability, not accuracy.** The accuracy difference
between 1 draw and 30 is 0.0101, roughly a fifth of the spread at one draw,
while the recall gap runs from 0.80 to 1.00. Sampling reduces the spread as
expected, 0.045 down to
0.009 -- without moving the central estimate, because the draw-to-draw variance
is in *which genes get named*, not in whether the aggregate direction is right.

**On retrieval, more draws are fractionally worse**: -0.006 going from one draw
to thirty. That is within noise and is reported because it points the same way
as everything else here -- averaging draws sharpens *which* genes are named
without adding information about *which drug* produced them.

**This contradicts the premise of an argument made earlier in this project.**
The case for matched depth over a shallow-then-deep screen rested on a shallow
selection pass losing true hits. For accuracy that is close to false, since one
draw is 0.0101 from thirty, and for ranking it is only partly true:
a 4-draw pass recovers 98% of the top 100, though top-20 recall does keep
improving all the way to 30 draws. The run is deliberately **not** being
rebuilt -- 29 wall-hours fits the deadline -- but the justification in this
README has been corrected from *matched depth is necessary* to **matched depth
is cheap here and simpler to explain**, which is what it actually is.

> **Read the recall figures as coarse.** Top-20 recall over 186 compounds moves
> 5 percentage points per compound missed, so 0.80 and 0.90 are one or two
> compounds apart, not meaningfully different. A rerun at 376 is queued.

### The deepest result: the predictions are drug-agnostic
Nothing else in this project asked this question, and it explains the
chance-level ranking **without needing a signature, a threshold, or any scoring
choice at all**. That is why it goes first.

Every other metric here compares a prediction to the measurement *for the same
compound*. That cannot distinguish real drug-specific knowledge from a plausible
generic drug response. So: correlate each prediction against **every** measured
response and ask where its own lands. Over **371 compounds**:

| | |
|---|---:|
| Retrieval score (0.5 = nothing drug-specific) | **0.595** mean, 0.643 median |
| Own measurement ranked **first** | **3%** of compounds |
| Own measurement in the **top 10%** | **22%** of compounds |
| Correlation with its own compound's measurement | **+0.145** |
| Correlation with a *different* compound's measurement | **+0.125** |

**The gap is 0.02.** Statistically real at p = 0.0016, and practically almost
nothing on its own.

#### The ceiling, which has to be quoted beside it

Read alone, 0.595 looks like an indictment. It is not, and the controls that
show why were run afterwards -- two of them, by independent routes:

| retrieving its own Tahoe A549 measurement | mean | median |
|---|---:|---:|
| CellGemma prediction (n = 371) | 0.595 | 0.643 |
| **Tahoe technical replicate**, same drug on a second plate | **0.611** | **0.658** |
| real L1000 experiment, A549 (different platform) | 0.610 | 0.657 |
| real L1000 experiment, HT-29 | 0.540 | 0.529 |

CellGemma sits *inside the range set by actual experiments*, and the
within-platform replicate agrees with the cross-platform number to the third
digit. The model is below the replicate by 0.016 on the mean and 0.015 on the
median -- a gap that is statistically real (paired p = 4.3e-06) and, on a scale
whose floor is 0.5, about 15% of the distance a real experiment travels above
chance.

The replicate control matters more than the L1000 one, because it removes the
objection that L1000 was handicapped by being a foreign platform at a foreign
dose. This is Tahoe measuring the same drug twice, and it retrieves itself no
better than the model does.

And the same comparison run gene by gene, instead of as a ranking, is the
sharpest single number in the project: **two real replicates of the same
experiment correlate at a median of +0.032 across genes, while CellGemma's
predictions correlate with the measurement at +0.145.** The model matches the
measurement more closely than two repeats of the experiment match each other.

That changes the claim materially. An earlier version of this README said "the
information is in the data and the model does not have it". That overstated what
these measurements can show, and it is retracted. The sharper version:

> **Retrieving drug identity from a transcriptional response is near the limit
> of what the available measurements support at all, and the model sits at that
> limit.** Whether CellGemma is drug-specific is not answerable from this data,
> because the measurement-to-measurement ceiling is itself close to the floor.

Two things remain true and are not softened by the ceiling. **Two random drugs'
real responses correlate at only +0.066**, so drugs genuinely do differ -- the
difficulty is in recovering that difference across sources, not in its absence.
And the compounds the model *does* retrieve are panobinostat, belinostat,
digitoxin, harringtonine and clobetasol: HDAC inhibitors, a cardiac glycoside, a
protein synthesis inhibitor, a corticosteroid. That is the profile of a model
operating on **drug classes** more than on individual drugs, whatever the
ceiling.

This also lines up with the [measurement
ceiling](#the-measurement-ceiling-and-what-it-does-to-the-generalisation-claim)
result, and the two reinforce each other: Tahoe and L1000 agree about the same
compound at chance gene-by-gene, and they can barely retrieve each other's
identity either. The same limitation produces both.

#### What this does to the one result that was holding up

The scope table below used to call gene-level prediction "untouched and good".
That needs qualifying rather than defending: a model that predicted the average
drug response and ignored its input entirely would score much of that 0.89.
**Any claim built on the gene-level number has to say how much of it is
drug-specific** -- and the honest answer is that these measurements cannot
separate the two, because a real experiment scores the same way.

#### The rescue was tried and it failed

Rebuilding the disease signature from drug-responsive genes rather than
tumour-versus-normal extremes -- the fix the weighting diagnosis points to --
**made things worse**: tested on held-out compounds it went from **+0.19 to
-0.02**, below doing nothing at all. Reported here, not dropped, because
a failed rescue that is not reported is how a method survives longer than it
should.

### The central negative result: the ranking step does not work
This is the most important finding in the project and it is a negative one, so
it goes above the results it qualifies rather than below them.

The benchmark arm runs on compounds whose real responses are measured, which
means **the ranking statistic can be computed twice** -- once from CellGemma's
output and once from the experimental data. They do not agree.

| | |
|---|---|
| Correlation between predicted and measured hit score | **+0.161** |
| Of the 20 compounds a perfect predictor would pick, the model's top 20 recovers | **2** |

Two of twenty is chance. **The hit score carries essentially no information
about which compounds actually reverse the signature.**

#### Scope: what this does and does not invalidate

This has to be stated carefully, because the two results sit next to each other
and are easy to conflate.

| Layer | Status |
|---|---|
| **Gene-level prediction** -- does the model get the direction of individual genes right? | **Real, but mostly not drug-specific.** 0.887 direction agreement over 372 compounds, beating two null baselines -- yet a prediction matches its own compound's measurement barely better than another compound's (+0.145 vs +0.125). See above |
| **The ranking step** -- converting gene-level predictions into a ranked candidate list | **No support.** r = +0.16, top-20 recall at chance |

The second is the step a repurposing screen rests on. The model works; the
*method built on top of it* does not, at least for this disease and this
signature. What follows from that is a change to how the shortlist is built, not
the end of the screen -- see [how candidates are picked
instead](method.md#so-how-are-candidates-picked-instead).

#### Why: the statistic's weights land where the signature is uninformative

**The gene sets are not disjoint, and the signature is not the problem at the
set level.** The canonical counts, reconciled between two threads that measured
this independently:

| | |
|---|---:|
| Signature genes at k=150 | 300 |
| Present in Tahoe's A549 gene space | **279** (21 absent entirely) |
| Measured for any one compound | median **237**, range 207-258 |
| Significantly moved per compound | median **15** |
| Never moved by any of 375 compounds | **60** of the 279 present (81 of 300 counting the absent) |
| Signature genes moved, as a share of gene-compound pairs | **7.4%** vs **6.4%** for genes generally |

Signature genes are moved *slightly more often* than genes in general, so at the
set level nothing is wrong. An earlier version of this README said "about 3 of
300", which was a different quantity entirely; and the two threads briefly
disagreed on the denominator because a per-compound median (237) was quoted where
the gene-space count (279) belonged. Both are resolved above. The per-compound
count varies because the cell-count filter drops different genes for different
contrasts.

The real mechanism is narrower and worse. **The weighted-KS statistic leans
hardest on the signature's extremes**, and in a solid tumour the extremes are
tissue-identity genes:

| Signature gene | Significantly moved, of 375 compounds |
|---|---:|
| SFTPC -- the most tumour-depleted gene in LUAD | **0** |
| ITLN2 | 0 |
| FABP4 | 0 |
| MMP11 | 1 |
| CLDN18 | 3 |
| SLC6A4 | 3 |

What *does* move is generic proliferation: **TOP2A in 247-251 compounds**,
CYP24A1 in 212-226, then RRM2 and CENPF.

So the score rests on a handful of proliferation genes while **the genes that
define the disease contribute noise at the heaviest weights**. The weighting is
standard CMap practice and it is exactly wrong here, which is why no amount of
model quality fixes it.

#### It is the same failure in both arms

This unifies two results that looked separate, which is the strongest reason to
believe it:

- the classical L1000 baseline putting known LUAD drugs at the **38th
  percentile**, and
- CellGemma's predicted-versus-measured hit-score correlation of **+0.161**

are **the same failure**. It also predicts the thing signature reversal has
always done in oncology: cytotoxic-dominated hit lists, because proliferation
genes are the only part of the signature that anything moves.

> **Neither CellGemma nor L1000 is failing. Connectivity scoring of a bulk
> tumour signature against a cell-line response is failing.** That is the
> sentence to defend, and it is supported by both arms independently.

Measured by `scripts/18b_signature_responsiveness.py`.

#### The wrong diagnosis, recorded because it was convincing

The first explanation looked clean and was wrong, which is worth keeping.

Direction accuracy on signature genes appeared clearly worse than elsewhere --
**0.61 against 0.70, and worse in 80% of compounds** -- which reads as a screen
that samples the model exactly where it is weakest. That is a tidy,
publishable-sounding story.

Restricted to genes the experiment actually moved, **the gap disappears**:
0.833 against 0.887, a per-compound difference of **+0.002**. The entire
apparent deficit came from scoring genes the drug never touched, where the
measured direction is arbitrary noise. The model was not weak on signature
genes; the comparison was scoring coin flips.

#### What is being tried on the signature itself

Building the disease signature from **genes that drugs actually move in the cell
line**, not from tumour-versus-normal extremes. That targets the
diagnosed cause directly. A number on whether it helps is expected shortly, and
nothing about it changes the queued runs -- the predictions are cached and
rescoring is CPU-only.

If it does not help, the honest conclusion is that **signature reversal against
a bulk tumour signature does not work in a cell line for this disease, and the
reason is a near-disjoint gene-set problem that no amount of model quality
fixes**. That is a real finding, measured rather than asserted, with a diagnosed
mechanism, not a shrug -- and it is more useful to the next person than a
hit list would have been.

#### The measurement ceiling, and what it does to the generalisation claim

The ceiling came back and it is not what was expected, so the sentence reserved
for it has been replaced rather than filled in.

**Tahoe and L1000 do not agree with each other about the same compound in
A549.** Over 158 compounds measured on both platforms, landmark genes only:
median Spearman **+0.010**, direction agreement **0.503**. A coin flip.

The pipeline producing that number is demonstrably sound, which is why the
result has to be taken seriously, not debugged away:

- Restricting to compounds active on both platforms moves it to +0.024, and that
  same conditioning lifted the *within*-L1000 reproducibility ceiling from 0.09
  to 0.70. The lever works where signal exists.
- The all-gene version is +0.006, so L1000's imputed genes are not the cause.
- The compounds that do agree are the overwhelming cytotoxics -- panobinostat
  0.36, idarubicin 0.28, amsacrine 0.20, mitoxantrone 0.19 -- which is a sensible
  ordering on a tiny signal rather than noise.

It is confounded, and is written up that way: Tahoe is 0.5 µM, A549 L1000 is
4-10 µM at 24 h, and the assay and the analysis differ as well. This measures
**platform plus protocol together**, and these two datasets cannot separate
them.

Three consequences, and the first two are unwelcome.

**1. CellGemma's 0.53 against Tahoe is far above cross-platform agreement, not
near it.** The hoped-for reading -- "the benchmark has hit the resolution of the
assays" -- is simply wrong. The model reproduces Tahoe *much better than another
real experiment does*. On its own fine-tuning data, that reads as recall, and
the writeup does not soften it.

**2. The class B comparison will land near zero, and that null will say almost
nothing about the model.** If two real measurements of the same compound in the
same cell line agree at 0.01, then scoring a prediction learned from one
platform against the other cannot distinguish a good model from a bad one. **This
expectation is recorded here before the run, so that it cannot look like an
excuse invented afterwards**, and the comparison will still be reported rather
than quietly dropped.

That has a cost worth stating plainly, because it is the honest headline:

> **This project has no measurement of generalisation, and cannot obtain one
> from the available data.** Class A measures recall of fine-tuning data. Class
> B's comparator disagrees with class A's comparator at chance, so it cannot
> measure anything. Class C has no ground truth by construction. That is a
> property of what has been measured in the world, not a gap in the experimental
> design, and no amount of GPU time changes it.

What the project does have is three things that are real: a recall benchmark
that the model passes convincingly and that would have sunk it had it failed; an
allele-specificity control with one measured side; and a demonstration that the
classical alternative is weak. Those are worth more stated accurately than a
generalisation number would be stated loosely.

**3. The coverage argument gets stronger, not weaker.** A catalogue that
disagrees with another catalogue this badly is a weak alternative to prediction
*regardless of how much of the library it covers*. The original argument for
predicting was that half the pharmacopoeia has never been profiled in a lung
line. The stronger argument is that even where it has been profiled, the profile
does not replicate across platforms.

### What the stability finding changes in this arm
The baseline sweep established two things about the scoring that apply to the
CellGemma arm identically, because both arms score the same way against the same
signatures. The measurements and the reasoning are in [Choosing the baseline's
configuration without cheating](#choosing-the-baselines-configuration-without-cheating);
what follows is what this arm does about them.

**Signatures are 500 genes per direction, not 150.** `Signature.from_lfc`
defaults to `k=500`. The conventional 150 comes from L1000's 978 landmark genes,
which is not the space either arm works in, and short signatures measured
unstable under cohort resampling.

**Selectivity is reported as a distribution, not a number.** The filter is the
core of the method and it is also the least stable thing in it, because it is a
difference of two noisy connectivity scores and so inherits the patient-sampling
noise of both. `scoring.stable_selectivity` takes one score dict per resampled
signature and returns a median, an IQR and a **sign consistency** -- the
fraction of resamples in which the compound is selective at all. Sign
consistency is what decides a hit. A compound whose selectivity flips sign
depending on which patients were drawn is not selective for this disease however
good its median, and the value is reported beside the compound, not used
as an internal threshold.

**The filter will make the hit list look mechanistically worse, and that is
correct.** Selectivity demotes HDAC and proteasome inhibitors, which are the
most mechanistically coherent compounds in the catalogue precisely because they
perturb everything. Any criterion that rewards coherence therefore punishes the
filter, so a pipeline tuned to look tidy has quietly turned the filter off.
Configuration is chosen on stability alone for this reason.

### Part 3: does predicting a response beat looking it up?
![What the measured catalogue can and cannot answer](method_comparison.svg)

Signature reversal against measured profiles is twenty years old. If CellGemma's
rankings merely reproduce it where both exist, and are unverifiable where they
do not, this repo is a reimplementation with extra steps. So the classical
method is implemented here as a first-class arm, not described as a strawman,
and the two are compared on three questions.

The baseline uses **CMap / LINCS 2020 Level 5** profiles, 9,294 measured A549
compound signatures, pulled straight from the published GCTX, scored with the
**same** disease signature, the **same** weighted-KS connectivity statistic and
the **same** cell line as the CellGemma arm. The only thing that differs between
the arms is where the expression estimate comes from.

```
python scripts/10_fetch_l1000.py --cell A549          # ~30 s, no GPU
python scripts/02b_repurposing_hub_library.py          # approved-drug library
python scripts/11_baseline_l1000.py --self-test vorinostat --library data/library_hub_all.parquet
python scripts/14b_measurement_ceiling.py --library data/library_hub.parquet
python scripts/12_compare_methods.py --library data/library_hub.parquet \
    --siginfo data/lincs/siginfo_beta.txt
```

`10_fetch_l1000.py` does not download the 35.5 GB Level 5 matrix. It reads the
GCTX's byte offset, works out where each wanted signature lives, and pulls those
rows with HTTP range requests, 9,294 signatures in about twelve seconds.

#### The baseline works, and that is checked on real data

A synthetic test proves arithmetic; it cannot prove the pulled matrix is
oriented correctly or that the gene symbols line up. So the baseline's positive
control inverts one compound's **real measured profile** and asks which compound
best reverses it. The answer must be that compound.

| Seed | Its own rank | Of the next 20 hits | Library base rate |
|---|---|---|---|
| vorinostat (HDAC inhibitor) | **1 / 3,078** | 5 of 6 annotated are HDAC inhibitors | 0.7% |
| bortezomib (proteasome inhibitor) | **1 / 3,078** | | 0.6% |

Recovering the seed itself shows the cache is wired up. Recovering its
*mechanism class* from independent molecules, ricolinostat, resminostat,
abexinostat, droxinostat, shows the measured profiles carry real pharmacology.

#### Choosing the baseline's configuration without cheating

The classical arm has knobs, how many genes make the signature, which quality
gates a measured profile must pass, how a compound's several profiles are
consolidated. Setting them by watching where the known lung-cancer drugs land
would be fitting to the comparison's own outcome measure, by a slower route.

So `scripts/15_baseline_sweep.py` sweeps 40 configurations and selects on two
criteria fixed in advance, **neither of which can be gamed by the known drugs
climbing**: agreement between the hit lists built from the paired and the
unpaired TCGA signature, and whether the top 100 shares curated mechanisms more
often than a random draw of the same size. The known-drug list lives in the
same file but is never read during selection.

**One of the two criteria misbehaved, and that is reported rather than
quietly dropped.** With the selectivity panel switched on, mechanism coherence
goes sharply *negative*, around z = −5. That is not a bug, it is the filter
working: selectivity exists to demote the compound classes that dominate an
oncology screen, and those classes, HDAC inhibitors, proteasome inhibitors,
topoisomerase poisons, are exactly the mechanistically coherent ones. A
criterion that rewards coherence therefore punishes the filter. The
configuration was chosen on stability alone, and that decision was made from
this mechanism, not from where any drug ranked.

What actually moved the ranking:

| Knob | Effect on hit-list stability |
|---|---|
| signature gene count | **large**, mean Jaccard 0.53 at k=50 vs 0.75 at k=500 (no panel) |
| the selectivity panel | **large**, stability falls from 0.49–0.80 to 0.44–0.63 |
| `qc_pass` filter | small (0.66 vs 0.68) |
| minimum TAS | small (0.65 vs 0.68) |
| median vs consensus consolidation | negligible (0.668 vs 0.666) |

Two of these are worth carrying into the writeup. A short signature is unstable,
so k=500 rather than the conventional 150. And **selectivity costs stability**:
the filter the repo argues is the method also makes the hit list more sensitive
to which patients built the signature, because it is a difference of two noisy
scores, not one.

Chosen configuration: **k = 500, no `qc_pass` requirement, minimum TAS 0.2,
consensus consolidation**, five-cohort selectivity panel (BRCA, KIRC, LIHC,
PRAD, THCA, each paired primary-only from the same Xena source as the LUAD
signature). The CellGemma arm inherits every one of these identically. The one
choice that cannot be shared is dose, and it is stated wherever results appear.

#### The baseline's own hit list, and an honest negative

Scored against the paired TCGA-LUAD signature (58 patients, each contributing
their own adjacent normal), over the 3,078 compounds with a QC-passing A549
profile, **classical reversal does not recover the drugs that treat this
disease**:

At the configuration above, selectivity filter on, panel of five, every knob
chosen by the criteria rather than by outcome, the known drugs sit at a
**median 38th percentile of 2,564 compounds**. Chance is the 50th. Vinorelbine
at 66 is the one real hit; afatinib is at 1,702, gemcitabine 1,268, pemetrexed
963, etoposide 970, docetaxel 424. Erlotinib, gefitinib, osimertinib,
crizotinib, carboplatin and cisplatin drop out entirely at this TAS threshold.

So the fair, filtered, best-configured classical baseline is **very slightly
better than random at finding the drugs that treat this disease**. That is the
bar, and it was not lowered to make a point: the unfiltered run below, scored
before the panel existed, is reported too so the two can be compared.

Unfiltered, against the paired signature, over 3,078 QC-passing compounds:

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

The top of the list is instead uncharacterised BRD screening compounds, a
glucagon receptor antagonist, a serotonin partial agonist and two
corticosteroids. Two entries are mechanistically coherent, idasanutlin
(RG-7388, MDM2 inhibitor; A549 is TP53 wild-type) and NCH-51 (HDAC inhibitor), 
but they sit among noise.

Part of this is correct behaviour, not failure: afatinib ranking low in A549 is
*right*, because A549 is KRAS G12S and EGFR-wild-type, so an EGFR inhibitor
should do little. The chemotherapies landing mid-pack is the harder result.
This is also run without a selectivity panel, which the repo argues elsewhere is
the method, not a refinement, so it is the unfiltered baseline.

**This is the number CellGemma has to beat, and it is a low bar.** Saying so
plainly is more useful than tuning the baseline until it looks respectable: the
comparison is only meaningful if the classical arm is run the way the field
actually runs it, and then reported as it came out.

#### How much does the signature choice matter?

The paired and unpaired signatures correlate at Spearman 0.967 over all 20,530
genes, but their top-20 hit lists share only 16 compounds, and their top-100
only 85.

That gap is worth internalising. A signature can look robust by every global
statistic and still move a quarter of the hits at the top of the list, which is
the only part anybody reads. Both signatures are kept and both arms are scored
against each, so the writeup can state hit stability rather than assume it.

#### 0. What has the model already seen?

Both datasets available as ground truth are datasets CellGemma was fine-tuned
on. That is not a detail to put in limitations; it decides what any accuracy
number can mean, so the comparison reports it first. Of 2,427 launched drugs:

| Category | Compounds | What a comparison there measures |
|---|---:|---|
| A, in Tahoe or TISCH2 | 227 (9%) | recall of training data: a floor, not an accuracy |
| B, in L1000, not Tahoe | 1,408 (58%) | seen on another platform, under other conditions: the nearest measurable thing to generalisation |
| C, in neither | 791 (33%) | nothing, no ground truth exists for these by construction |
| U, unresolved | 1 (<1%) | could sit inside TISCH2's two unnamed regimens; held out of every claim |

Category B is where the interesting number lives. It asks whether the model
learned transferable biology or per-dataset artefacts, which is as close to
generalisation as anything here can get. Category C is the part the screen is
actually *for*, and it is precisely the part that cannot be validated against a
measurement, only against the genotype controls, mechanism coherence and
retrospective clinical history.

**What was checked, and what was not.** CellGemma ships thirteen decoders, one
per fine-tuning dataset: `dong`, `emeraldbay`, `hepg2`, `jurkat`, `k562`,
`l1000`, `norman`, `parse`, `rpe1`, `sciplex`, `tahoe`, `tisch`, `vcc`. Taken
from the weights, not the paper, and the mapping from those filenames to
datasets is a reading of the names, since the report says only that a decoder is
trained per dataset and per training partition.

Compound lists were obtained and checked for `tahoe` and `l1000`. Eight of the
remainder contain no compounds at all: `norman` is CRISPRa in K562, `k562`,
`rpe1`, `jurkat` and `hepg2` are CRISPRi, `vcc` is single-gene knockdown, and
`dong` and `parse` are PBMC cytokine screens. Three gaps remain, and one of them
matters:

- `sciplex` and `emeraldbay`, compound datasets, not reachable from here.
- `tisch`, **single-cell clinical data whose perturbations are real
  therapies**, including bortezomib and ibrutinib as single agents, plus
  platinum and taxane chemotherapy. Those are small molecules with structures.

That last one looked like a live risk, bortezomib is used as a positive control
elsewhere in this repo, and a screen nominating it while the writeup called it
unseen would be a wrong claim a reviewer could catch in one search. Resolved by
transcribing Table A.1: of TISCH2's 20 cohorts, 16 are antibodies, CAR T
products or radiotherapy and are out of scope because CellGemma takes SMILES.
Three name a small molecule, bortezomib, ibrutinib, temozolomide, and those
are now category A. Two are small-molecule regimens the paper does not name,
"neoadjuvant platinum/taxane chemo" and "targeted anti-myeloma drug regimens".

Every drug those two could plausibly contain is held in category U rather than
guessed in either direction. **It costs exactly one compound**, nedaplatin, 
because the platinums, taxanes and anti-myeloma agents were all already in
L1000, so they were never counted as unseen to begin with. The TISCH2 exposure
was real and worth checking, and it turned out to be almost nil.

So **category C means "not found in the two sources that could be checked"** and
is an upper bound on what is genuinely unseen. Saying 33% unseen without that
sentence would be overclaiming.

#### The retrieval control: a real experiment does no better

![A real experiment does no better than the model](retrieval_control.svg)

The sharpest test of whether a model knows anything drug-*specific* needs no
signature and no scoring choice at all. Correlate one predicted response against
every measured response, and ask where the matching compound's own measurement
ranks. 0.5 means no drug-specific information; 1.0 is perfect retrieval.
CellGemma scores a mean of 0.595 over 371 compounds and ranks the correct
compound first 2.7% of the time.

That looks damning until the same test is run with a **real experiment** in
place of the prediction, an L1000 measurement of the same compound in the same
cell line, which has every piece of drug-specific information a measurement can
have (`scripts/19_retrieval_control.py`):

| retrieving its own Tahoe measurement | mean | median | ranked 1st | top 10% |
|---|---:|---:|---:|---:|
| CellGemma prediction, A549 (n=371) | 0.595 | 0.643 | 2.7% | 21.6% |
| **real L1000 experiment, A549** (n=157) | **0.610** | **0.657** | **3.2%** | 12.7% |
| **real L1000 experiment, HT-29** (n=188) | **0.540** | **0.529** | **1.6%** | 11.2% |
| **Tahoe technical replicate, A549** | **0.611** | **0.658** | | |

A real experiment scores 0.611. The model scores 0.595. **There is almost
nothing between them** -- 0.016 on a scale whose floor is 0.5, significant when
paired (p = 4.3e-06) and negligible in size.

Read the rows of that table down a column and not across one. The CellGemma row
is scored against its own training atlas, at matched platform and dose, over 371
compounds; the L1000 rows are a different platform at a different dose over 157
and 188. The comparison that carries the weight is CellGemma against the Tahoe
technical replicate, which is the same platform and the honest ceiling. The
`top 10%` column in particular depends on pool size and should not be compared
between rows of different n at all. The training confound is set out at greater
length below.

This cuts in two directions and the writeup should give both:

**In the model's favour.** The retrieval test is bounded by how much
drug-specific information survives *between datasets at all*, and that bound is
low, about 0.61, not 1.0. So 0.595 is not the model failing a test a competent
method would pass. Nothing available passes it. Any claim of the form "the model
carries almost no drug-specific information" has to explain why a real
experiment carries barely more.

**Against it, and this used to be the stronger reading.** CellGemma is being
scored against **its own training distribution**, same platform, same atlas,
same dose. L1000 is a different platform at a different dose. The model should
have an enormous advantage here and it does not have one. A model that had
learned drug-specific biology, tested on the data it was trained on, ought to
retrieve far better than a foreign platform's experiment. It retrieves the same.

**That objection is now answered, and it is why the replicate control was run.**
Tahoe ran 20 of the A549 compounds on more than one plate, which gives a
same-platform, same-atlas, same-dose comparison with no cross-platform handicap
at all. A real Tahoe replicate retrieving its own repeat scores **0.611**, the
same as the foreign platform, and the same as the model. The bound is not an
artefact of comparing across platforms. A single transcriptional contrast simply
does not carry enough drug-specific information to be retrieved, from anywhere.

Both readings agree on the practical consequence: **ranking compounds by
connectivity cannot work**, for CellGemma or for L1000, because neither carries
enough drug-specific signal to rank on. That is the honest explanation for the
38th-percentile baseline, and it does not depend on anything about how the
signature was built.

#### Why the signature cannot be rescued either

The natural fix, rebuild the signature from genes drugs actually move, was
tried on the cluster and made things worse: Spearman −0.023 from +0.189, top-10
recall 0 of 10 from 2 of 10. The reason is visible in the next section. The
responsive genes that survive such a filter are the generic proliferation genes,
so restricting to them concentrates exactly the drug-agnostic component. The
section below should be read with that in mind: it diagnoses the problem, it
does not prescribe intersecting before taking the top k.

#### Why both arms are near-random: the signature and the drugs barely overlap

The classical baseline lands at the 38th percentile on known drugs. The
compound-level CellGemma score does not predict the measured response either
(Spearman +0.161, p = 0.063, top-20 recovering 2 of 20 against a chance
expectation of 3). Two methods failing the same way is usually the method's
fault, and `scripts/18b_signature_responsiveness.py` shows it is.

At the set level nothing looks wrong: the signature's 300 genes move about as
often as any gene, 7.4% of signature gene-compound pairs are significant
against 6.4% overall, a median of 15 moved per compound. But the weighted-KS
statistic does not weight genes equally. It leans hardest on the *extremes* of
the signature, and in a solid tumour those are tissue-identity genes:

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

Surfactant protein C is the single most tumour-depleted gene in lung
adenocarcinoma, and **not one of 375 compounds moved it**. Of the 300 signature
genes, 279 appear in Tahoe's gene space at all, a median of 237 are measured for
any given compound, and **60 of the 279 were never significantly moved by
anything**, 81 of 300 counting the 21 that are absent entirely.

The genes that *do* move, TOP2A in 251 of 396 contrasts, CYP24A1 in 226, RRM2,
CENPF, are proliferation and xenobiotic-response genes that happen to sit in
the signature. So the score is driven by a handful of generic
proliferation genes while the genes that actually define the disease contribute
nothing but noise at the heaviest weights.

**This is a limitation of the method, and it applies identically to both arms.**
A tumour-versus-normal signature describes the difference between cancerous and
healthy *tissue*; a drug in a dish perturbs proliferation and stress. The two
are close to orthogonal where the statistic looks hardest. Neither CellGemma nor
L1000 is being shown to fail here, connectivity scoring of a bulk tumour
signature against a cell-line response is.

That is worth stating as a finding, not burying: it is the most likely
reason a twenty-year-old method keeps producing hit lists dominated by
cytotoxics, and it predicts that any repurposing screen built this way will do
the same.

#### Checking the Tahoe benchmark for the two obvious attacks

The Tahoe arm reports direction agreement 0.887 against a shuffled baseline of
0.517, beating it on 93.5% of compounds, and a median margin of +0.251 over
always guessing the dominant direction. Two
confounds would make that number mean less than it looks, and both are checked
against the per-compound table rather than argued away
(`scripts/17b_benchmark_confounds.py` ran these at n = 189;
`scripts/25_summarise.py` recomputes them from the committed table at the
complete n = 372, and the complete-arm values are the ones quoted here):

**Does accuracy just track how much the drug did?** Partly, and that is the
confound's real name, response magnitude, not potency. Correlation between the
number of genes a compound actually moved and its score is **+0.240** for
direction agreement and **+0.330** for the gene-level correlation over the
complete arm (+0.228 / +0.319 at n = 189, +0.16 / +0.29 on the first 96, it
strengthens as the arm fills). By quartile of genes moved, direction agreement
runs **0.799, 0.918, 0.891, 0.924** against a flat majority baseline (0.579 /
0.619 / 0.593 / 0.568), and the margin over that baseline rises monotonically
with it, **+0.201 to +0.315**. The agreement itself is not monotonic, and which
quartile dips moved between n = 189 and n = 372, so read the margin rather than
the quartile ordering. That matters for the screen: the library is mostly quiet
compounds, and the quietest quartile is where the model is clearly weakest.

**How long is the tail?** The model fails to beat the majority-direction
baseline on **50 of 372 compounds** (13%), worst case **−0.546** (larotrectinib
sulfate). The median margin of **+0.251** is real, but a median is not an effect
size when an eighth of compounds are at or below zero, so both go in the
writeup. The proportion barely moved from the half sample (22 of 189, 12%) or
the first slice (11 of 96), so the tail is a stable property of the benchmark, not a small-sample artefact.

#### The two measured platforms do not agree with each other

This is the most consequential number in the comparison, and it is now
measured. Over the **158 compounds measured in A549 on both platforms**, on the
978 genes L1000 physically measures rather than infers:

| | n | median Spearman | direction agreement |
|---|---:|---:|---:|
| Tahoe vs L1000 in **A549** (lung) | 158 | **+0.010** | 0.503 |
| …restricted to compounds active on both | 66 | +0.024 | 0.508 |
| Tahoe vs L1000 in **HT-29** (colon) | 188 | **+0.000** | 0.499 |
| …restricted to compounds active on both | 67 | +0.035 | 0.510 |
| within L1000, two replicates, matched conditions | | +0.70 | |
| CellGemma vs Tahoe (its own training data) | 372 | +0.53 | 0.887 |

Direction agreement of 0.503 is a coin flip. **Two real measurements of the same
drug in the same cell line agree essentially not at all.**

**It is not a property of A549.** The obvious objection to a result like this is
that one cell line is broken, so it was repeated in HT-29, different tissue,
different driver biology, the same 375 compounds, an independent L1000 pull, 
and it reproduces exactly: median +0.000, direction agreement 0.499.

The pipeline is not broken either, and that is checkable: the compounds that do
agree are the ones with overwhelming effects. In A549, panobinostat 0.36,
idarubicin 0.28, amsacrine 0.20. In HT-29, artesunate 0.28, vinblastine 0.24,
bortezomib 0.24, trametinib 0.19. Different lines, different top compounds,
both biologically sensible, a broken pipeline does not produce the right drugs
in the right order in two tissues. The signal is simply tiny. Conditioning on
activity is what lifted the within-L1000 ceiling from 0.09 to 0.70, and here it
moves the number only from 0.010 to 0.024 and from 0.000 to 0.035, so the
disagreement is not an artefact of inactive compounds.

**What is confounded, stated plainly.** Tahoe is 0.5 µM; L1000 is 4–10 µM
at 24 h. Dose, timepoint, assay and analysis pipeline all differ at once, and
with these two datasets they cannot be separated. So this measures *platform
plus protocol*, not platform alone. It is nonetheless the comparison that is
available, and any claim that these two catalogues describe the same biology has
to survive it.

**Three things follow.**

1. CellGemma's 0.53 against Tahoe is far *above* cross-platform agreement, not
   near it. The model does not merely reach the resolution of the
   measurements, it reproduces Tahoe much better than another real experiment
   does. On its own training data, that is evidence of recall, not of biology.
2. **It sets a hard limit on comparison 1 below.** Scoring CellGemma's
   predictions against L1000 will produce a number near zero, and that number
   will say almost nothing about the model, because the platform the model
   learned from and the platform it is being scored against do not agree with
   each other. A null result there must not be read as a failed model. This is
   recorded *before* the comparison is run, so it cannot be an excuse made
   afterwards.
3. The coverage argument is unaffected and arguably strengthened. If measured
   catalogues disagree this much, "look it up in the catalogue" is a weaker
   alternative than it appears, quite apart from covering only half the library.

#### The number this replaces: how well do two *measurements* agree?

CellGemma reproduces Tahoe at a median Spearman of 0.53, on data it was trained
on. Whether 0.53 is good cannot be answered until the same question is asked of
two real experiments. Within L1000, two replicate profiles of the same compound
agree at 0.70 under matched conditions. Across platforms it is 0.01, as above.

The question this was asked to settle, is 0.53 near the ceiling of what any
method could score, or far from it, has an answer, and it is not the one that
was expected. There is no meaningful cross-platform ceiling to hit, because the
platforms do not agree. Quoting 0.53 without that context invites the question
in review instead of answering it.

#### 1. Agreement: run on the discovery arm

**The arm matters and the first run used the wrong one.** The earlier numbers in
this section (n = 46, Spearman +0.154) came from `benchmark_hits.csv`, which is
the *benchmark* arm, the Tahoe-seen compounds run to measure recall. The
screen the repurposing claim rests on is the *discovery* arm, and it is now at
320 compounds in `discovery_hits.csv`. Everything below is that arm. The old
numbers are kept at the end of this section, not deleted, because the
substitution is the kind of thing a reader should be able to check.

**Only 134 of the 320 can be ranked at all.** 186 (58%) move fewer than five
signature genes per draw and are flagged `scorable=False`. Scored anyway, their
connectivity is an artefact of an almost-empty intersection and it places them
mid-table, indistinguishable from a compound that was measured and found inert.
So they are dropped before ranking, by default, and the count is printed. The
benchmark arm's figure was 41%, the discovery library is worse because it is
largely non-oncology, and non-oncology compounds do not move the genes a tumour
signature is built from. That gap between arms is itself a finding about what a
signature-based screen can and cannot be pointed at.

**Result, n = 24** shared with a measured A549 profile at the baseline's chosen
configuration:

| | value |
|---|---:|
| Spearman | **+0.045** |
| 95% CI (bootstrap, 2,000 resamples) | −0.408 to +0.497 |
| Kendall tau | +0.043 |
| Pearson r | +0.198 |

**No detectable agreement**, and the interval is far too wide to say anything
else, p(rho ≤ 0) = 0.42. This is what was predicted and written down before the
comparison ran: the platform CellGemma learned from and the platform it is
scored against agree with *each other* at +0.010, so there is little room for
their derived rankings to agree.

**n = 24 is underpowered, and the target moved.** Detecting a correlation of
this size at 80% power needs **n ≈ 328 scorable compounds**, which at a 42%
scorable rate means roughly **800 compounds screened**, not 328. That is the
honest version of the earlier estimate.

**Category B has opened.** Stratified by what the model had already seen:

| category | n | Spearman |
|---|---:|---:|
| A, in Tahoe (recall) | 8 | +0.238 |
| B, L1000 only (the interesting one) | 16 | +0.050 |
| C, neither | 0 | |

Category B is now two-thirds of the overlap, where in the benchmark arm it was
empty. B is the nearest measurable thing to generalisation: seen, but seen on
another platform under other conditions. Both strata are far too small to
separate, and the A row sitting above the B row at n = 8 is not evidence of
anything yet.

#### 1b. Gene-level agreement: run for the first time

This is the comparison that was blocked on the raw run cache, and the cache has
landed: 123 compounds of per-draw JSONL, 30 draws each. **32 of them have a
measured A549 L1000 profile for the same molecule.** Predicted gene ordering
against measured gene ordering, over the ~5,000 genes they share:

| | Spearman rho |
|---|---:|
| median | **−0.007** |
| 25th–75th pct | −0.054 to +0.052 |
| fraction > 0 | 0.47 |
| median, single draw instead of the consensus | −0.007 |

**Read it against the right thing.** Not 1.0, against what a *real experiment*
scores on the same test. Tahoe's own measured A549 responses correlate with
L1000's at a median **+0.006** over all genes (n = 158). A prediction and a
plate somebody ran land in the same place: indistinguishable from zero. What
fails on this test is the bridge between two platforms, not the model, the same
conclusion the retrieval control reached from the opposite direction, and now
confirmed at the level of individual genes rather than compound rankings.

**Depth does not help here either.** The consensus over 30 draws and the first
draw alone agree to three decimal places. The benchmark arm found the same thing
by comparing 1 draw with 30 on a different statistic; this is an independent
route to it. Draws buy ranking stability, not accuracy.

The consensus pools draws on within-draw *percentile*, not position: rank 200
means different things in a 400-gene draw and a 3,000-gene one, and a gene a
draw never mentions counts as that draw's middle, not as absent.

#### 2. Hit overlap: chance, where it is measurable at all

| top k | in both | expected by chance | Jaccard |
|---:|---:|---:|---:|
| 5 | 2 | 1.0 | 0.25 |
| 10 | 5 | 4.2 | 0.33 |
| 15 | 9 | 9.4 | 0.43 |
| 25 | 24 | 24.0 | 1.00 |

Overlap tracks chance at every cut-off that is not degenerate, and **the k = 25
row is degenerate**: with 24 shared compounds a top-25 list is every compound,
so a Jaccard of 1.00 is arithmetic and nothing else. It is printed rather than
hidden because a reader scanning for the biggest number would otherwise find it
and believe it. **A top-k comparison needs roughly 10k shared compounds**, so
k = 10 needs about 100 and k = 25 about 250. Neither is available yet.

#### A name join can break in both directions, and it did

Worth recording as a method note, because the two failures look identical from
the outside and point opposite ways.

Tahoe writes `Crizotinib (hydrochloride)`, CMap writes `crizotinib`. Joined on
the raw string, the first run of this comparison matched **4 compounds** and
reported a confident-looking **+0.80**. So the join normalises: salts, stereo
prefixes and punctuation are stripped.

But Tahoe *also* holds `crizotinib`, `(S)-Crizotinib` and
`Crizotinib (hydrochloride)` as three separate wells with three separate
measurements, and `Trametinib` beside `Trametinib (DMSO_TF solvate)`, 20 such
collisions among its 379 compounds. Within-pair agreement for a salt pair is
0.054, against 0.317 between random compounds, so these are not replicates of
one experiment. Normalising and keeping whichever row came first is the same
error wearing a cleaner face: it quietly halves n while looking like a tidier
join.

So the join groups by normalised name, **names every collision in the report**,
and resolves it by a stated policy (`--salt-policy base|drop|mean`, default
`base` = the unadorned form). The compound-level tables above have no collisions
at all; the exposure is on the Tahoe side.

**The already-published numbers were audited for this.** Tahoe rows were always
grouped on the raw name in `16b_platform_agreement.py` and `19_retrieval_control.py`,
so no measurements were ever merged, but two wells of one molecule can share one
L1000 consensus profile, which is mild pseudo-replication in the n. Restricting
to one well per molecule:

| | as published | one well per molecule |
|---|---:|---:|
| A549 platform agreement, median Spearman | +0.010 (n=158) | +0.009 (n=150) |
| HT-29 platform agreement | +0.000 (n=188) | −0.001 (n=173) |
| retrieval control, A549 mean | 0.610 (n=157) | 0.610 (n=149) |
| retrieval control, HT-29 mean | 0.540 (n=188) | 0.531 (n=173) |

Nothing moves by more than 0.009. The numbers stand; the check is recorded
because "it did not matter" is only worth something if someone looked.

#### What each comparison needs before it is quotable

| comparison | needs | have | status |
|---|---|---|---|
| 3, coverage | library + L1000 only | | **done**, no screen needed |
| 1, rank agreement | ≈328 scorable ⇒ ≈800 screened | 24 scorable of 320 | underpowered, interval spans zero |
| 1b, gene-level | the raw run cache | 123 compounds, 32 matched | **run**; at the cross-platform floor |
| 2, hit overlap | ≈10× the top-k cut | 24 | chance where not degenerate |

Nothing here needs the *full* library to mean something. The library order was
shuffled with a recorded seed, so any prefix is an unbiased random sample, and
every number above is reported with its n.

#### Superseded: the benchmark-arm run of this comparison

Kept because the substitution should be checkable. Over 46 compounds of
`benchmark_hits.csv`: Spearman **+0.154**, bootstrap 95% CI −0.129 to +0.416,
Kendall +0.100; top-k overlap 1/5, 1/10, 6/15, 15/25 against 0.5, 2.2, 4.9, 13.6
expected. Every compound was category A. Same conclusion, wrong arm, and run
without the `scorable` filter, which on that arm would have removed 41%.

#### 3. Coverage: measured, and it is the real argument

Of **2,427 launched drugs** with a structure in the Broad Drug Repurposing Hub:

| Catalogue | Can be scored by reversal | Cannot |
|---|---:|---:|
| A549, any dose/time/QC | 1,201 (49%) | **1,226 (51%)** |
| any L1000 cell line | 1,548 (64%) | 879 (36%) |
| A549, the strict exemplar cache scored here | 917 (38%) | 1,510 (62%) |
| A549, exemplar **and** passing CMap's own QC | 457 (19%) | **1,970 (81%)** |

**Half the approved pharmacopoeia has never been profiled in a lung
adenocarcinoma line, and only one drug in five has a profile the catalogue's own
quality control passes**, 3,126 of the 9,294 A549 exemplar signatures survive
`qc_pass`, so the usable catalogue is a third of its nominal size. 88 of those compounds are in a mechanism class with a
LUAD prior. The widest row is a bound the baseline cannot actually reach, a
profile in MCF7 is not an answer about lung adenocarcinoma, and is reported so
the claim cannot be accused of resting on a narrow slice of the catalogue.

#### The ceiling, which makes every agreement number readable

An agreement number is meaningless without knowing how well the measurement
agrees with *itself*. Over 45,120 replicate pairs in A549:

| Replicate pairs | Median Spearman |
|---|---:|
| all pairs | 0.09 |
| active compounds only (TAS ≥ 0.2) | 0.36 |
| same dose and timepoint | 0.45 |
| **active, same dose and timepoint** | **0.70** |

Read the first row before the last. Pooled across doses and timepoints, two
measurements of the same compound in the same cell line correlate at **0.09**, 
because most L1000 signatures are of a compound that did nothing at that dose,
and two measurements of nothing agree only by chance. Under matched conditions
on active compounds the ceiling is 0.70, not 1.0.

This cuts both ways and the writeup should say so. It means a modest
predicted-vs-measured correlation is not evidence the model failed. It also
means the "ground truth" this project benchmarks against is itself noisy, so
*any* claim resting on a single measured profile, the baseline's hits
included, is weaker than it looks.

---

## The completed screen, and what the shortlist found

Everything above is about whether the method works. This is what came out of the
end of it. The screen has since run to completion, so the result below is the
full library; the shortlist that was submitted in December, drawn from the first
1,000 compounds, is kept in `results/submitted_1000/` and is treated here as the
superseded run it is compared against.

### Provenance

The screen covers **all 2,201 compounds in the discovery library**, so it is a
complete screen and no longer a sample of one. Every number below recomputes
from `results/full2201/candidates.csv`. The run is named by its inputs rather
than by a commit hash, which breaks on any later rebase: the library is
`data/library_discovery.csv`, shuffled with seed `20261215`;
`library_hub.parquet` (2,427 rows) supplies annotation only and the screen never
reads it. The funnel:

| Step | n | |
|---|---:|---|
| screened | 2,201 | the whole discovery library, complete |
| rankable | 905 | **1,296 excluded (59%)**, too few signature genes named to be scored at all |
| selected | 36 | across **36 mechanism classes and 36 scaffolds** |

The 59% exclusion is a finding about the method's reach and not a pipeline
wrinkle. An excluded compound is never scored as a zero: `connectivity()` returns
`NaN`, the row is dropped before ranking, and `select()` cannot see it. The rate
was 58% at 1,000 compounds and 59% at 2,201, so it is a stable property of the
library and not an artefact of where the screen happened to stop.

Three further properties of the set, all printed rather than inferred:

- The shortlist is **4% of the 905 rankable compounds**, a real selection.
- **25 of the 36 picks came from a mechanism class with more than one
  candidate**, where the coherence, genotype and stability weighting decided
  something. The other 11 were the only candidate in their class, so the
  diversity constraint placed them and the scoring had no say.
- **Only 17 of the 36 oppose the disease signature at all**, which is the
  direction a reversal candidate is supposed to have. This is the shortlist's own
  statement that reversal is not what selected it, and it follows from the
  measured near-random ranking rather than contradicting it.

Pathway coherence is live in this run, spanning **0.0 to 1.0 across 26 distinct
values**, where the submitted run's table carried exactly 0.0 in all 36 rows.
`genotype_delta` is still empty in all 36, so of the four declared inputs three
vary and one does not.

### The verdicts

All 36 assessed, zero `ERROR` rows, **175 verified citations** and zero
fabricated ones.

| Verdict | n | Compounds |
|---|---:|---|
| STRONG | 6 | encorafenib (9 citations), ceritinib (11), erlotinib (8), olmutinib (7), palbociclib (8), brigatinib (8) |
| PLAUSIBLE | 13 | alpelisib, amlexanox, belinostat, caffeine, chloramphenicol, cobimetinib, diltiazem, dipyridamole, etoricoxib, fexofenadine, olaparib, quinidine, sulfinpyrazone |
| WEAK | 6 | amantadine, benzbromarone, dapsone, gemfibrozil, methacholine, olanzapine |
| INSUFFICIENT_EVIDENCE | 11 | armodafinil, buflomedil, capecitabine, flunisolide, halcinonide, ospemifene, pretomanid, probucol, pyrazinamide, quinestrol, travoprost |

**Of 36 mechanistically distinct candidates drawn from a complete screen of 2,201
approved drugs, 6 have strong published support, 19 have some, and 11 have
essentially none.** The 11 are an *absence* of published evidence and not
evidence against: for those compounds the literature does not answer the question
either way, which is the state in which the next step is dosing cells.

**The strong tier is made entirely of drugs already in oncology**, and that is
the most important thing to know about it. All six are cancer drugs, five hold a
United States approval (olmutinib does not), and four of those five are approved
for lung cancer. **None matches A549's genotype**: every citation naming a
genotype names BRAF V600E, EGFR-mutant or ALK-rearranged disease, while A549 is
KRAS G12S with no EGFR, BRAF or ALK variant listed. So a strong verdict here
means strong published literature about the drug in lung cancer, not a good bet
in the cell line that was screened, and it is the reason the selector is not
allowed to reward published evidence: a term that did so would turn a repurposing
screen into a detector of drugs already in use. Encorafenib is the clearest case,
since it now holds an approval in metastatic BRAF V600E NSCLC with a limitation
of use against wild-type BRAF, which makes it not repurposing at all. Palbociclib
is the only one of the six with no lung indication, and it is also the weakest
under the subject-heading audit, with 1 passing citation of 8. The audit is in
[`experiments/mesh_audit/RESULTS.md`](../experiments/mesh_audit/RESULTS.md).

One `INSUFFICIENT_EVIDENCE` verdict has a named cause rather than an absence
behind it. **Capecitabine's own round-one query returns 116 records, including
all nine phase II trials of capecitabine combinations in advanced NSCLC, and the
agent kept the first eight.** An eight-record page size discarded the trial
literature. Of the other ten, six are real absences with nothing indexed
anywhere, and three (armodafinil, probucol, pyrazinamide) return records that do
not bear on the question at all.

### How much of this shortlist is the selector and how much the data

Only **8 of the 36 submitted candidates survive the full run**: alpelisib,
armodafinil, buflomedil, dipyridamole, erlotinib, fexofenadine, olanzapine and
sulfinpyrazone. That is a large turnover for a screen that merely got longer, so
it was decomposed by experiment. Running the current selection code against the
frozen 418-compound pool, holding the compounds fixed and changing only the code,
keeps **22 of 36**, a figure read back from the cluster run rather than
recomputed from a clone. So the code change alone replaced 14 candidates and
screening the remaining 1,201 compounds replaced a further 14, and neither
explains the turnover by itself.

The operative code change is the pathway-coherence fix. With coherence dead at
exactly 0.0 for every compound, `_normalise` mapped the column to a constant 0.5
and 40% of the declared weight could not order anything; with it live across 26
values that weight does real work, and compounds whose curated annotation
retrieves nothing now score at the floor instead of at the middle. Bazedoxifene
is the worked example, in [candidate_case.md](candidate_case.md), which carries a
superseded banner for exactly this reason.

One limit of the selector is worth stating plainly: **it writes no account of why
it rejected anything.** 905 compounds were scored and 36 selected, and the
rejection file comes out holding a single newline, so why a given compound was
not seated cannot be recovered from the outputs. Two separate attempts to explain
individual exclusions both had to reason from the selection code rather than from
a record.

### The superseded shortlist, and the arms that were run on it

Everything from here to the end of this section is about the **36 candidates
chosen from the first 1,000 compounds**, which was the submitted result and is
now superseded by the shortlist above. It is kept because the robustness arms
below were paid for and run against it, and because the comparison with it is
what separates the selector's contribution from the data's.

#### Provenance of the submitted run

The submitted run was frozen at **1,000 of the discovery library's 2,201
compounds, 45%**, and every number below recomputes from the committed tables in
`results/submitted_1000/`. The run is
named by its inputs rather than by a commit hash, which breaks on any later
rebase: the library is `data/library_discovery.csv`, shuffled with
seed `20261215`; `library_hub.parquet` (2,427 rows) supplies annotation only and
the screen never reads it, so the screened fraction is against 2,201. The funnel
for that run:

| Step | n | |
|---|---:|---|
| screened | 1,000 | the shuffled prefix the cluster had completed at the cutoff (45% of 2,201) |
| rankable | 418 | **582 excluded (58%)**, too few signature genes named to be scored at all |
| selected | 36 | across **36 mechanism classes and 36 scaffolds** |

The 58% exclusion rate is the same property the completed screen measures at
59%, and it is worse than the benchmark arm's 41% because the discovery library
is mostly non-oncology drugs that barely move these genes.

Two further properties of the set, both printed rather than inferred:

- The shortlist is **9% of the 418 rankable compounds**, a real selection, not
  a sample of nearly everything, which is what the share would have meant at a
  few hundred screened.
- **20 of the 36 picks came from a mechanism class with more than one
  candidate**, where the coherence, genotype and stability weighting actually
  decided something. The other 16 were the only candidate in their class, so the
  diversity constraint placed them and the scoring had no say. So roughly
  **half the shortlist's composition is the diversity constraint**, which is
  what selecting 36 compounds from a pool of 418 looks like.
- Overlap with a **top-36 by reversal score: 5 of 36 (14%)**. The two orderings
  disagree, which is the measured result, not an accident, the reversal
  ranking is the thing this project showed to be at chance, and the runner
  prints it beside the set so the disagreement is a number rather than a claim.

**Erlotinib, one of the two positive controls, is in the submitted set and is
unscorable on selectivity**; alectinib, the other, is among the rankable 418 and
in the same state. So the panel-based sanity check is
available and its answer is that it cannot be performed, see
[docs/method.md](method.md#selectivity-is-missing-for-most-of-the-screen). The
candidate selection does not read that column, so the 36 are unaffected.

#### The verdicts

All 36 assessed, **zero `ERROR` rows**. Four candidates were lost to Europe PMC
during the pass and recovered by a rerun, which is what the journalling and the
resume exist for: the second run paid only for the four.

| Verdict | n | Compounds (verified citations) |
|---|---:|---|
| STRONG | 3 | erlotinib (2), binimetinib (5), selinexor (3) |
| PLAUSIBLE | 4 | alpelisib (2), fexofenadine (3), saquinavir (1), bazedoxifene (2) |
| WEAK | 3 | dipyridamole (1), norepinephrine (1), vorinostat (1) |
| INSUFFICIENT_EVIDENCE | 26 | |

**Of 36 mechanistically distinct candidates drawn from 1,000 screened
compounds, 3 had strong published support, 7 had some, and 26 had essentially
none.** The 26 were an *absence* of published evidence and not evidence against,
the same way the completed screen's 11 are. A shortlist that came back mostly
well-supported would mean the selector had rediscovered the textbook, and would
be the worse outcome. The completed screen returns a higher strong tier, 6
against 3, and the composition of that tier is why: it is made entirely of
oncology drugs, which is a fact about what the literature holds and not about
what the screen found.

#### The same 36 candidates, run again on PubMed

Europe PMC spent hours of the final evening returning 503, so a second retrieval
backend was built and the whole pass was rerun on it, all 36 candidates, paired
against the delivered run. The result changes how the 26 should be read.

| Arm | records retrieved | kept by the verifier | pass rate | failed rounds | STRONG / PLAUSIBLE / WEAK / INSUFFICIENT |
|---|---:|---:|---:|---:|---|
| Europe PMC, delivered | 508 | 26 | **5.1%** | 2 | 3 / 4 / 3 / 26 |
| PubMed, robustness arm | 495 | 102 | **20.6%** | 0 | 4 / 11 / 2 / 19 |

Both arms are committed, `results/submitted_1000/FINAL_evidence.json` and
`results/submitted_1000/FINAL_evidence_pubmed.json`, with the dossiers beside them and a
per-candidate table in `results/submitted_1000/pubmed_arm_table.md`. Every figure in this
section, the eleven upward moves included, comes back out of those two files with
`python3 scripts/31_pubmed_arm.py`, which is standard library only and runs from
a clone. Retrieved is kept plus rejected, because the verifier is shown every
record that comes back.

These are whole-pass rates and they are far below the round-one rates quoted
earlier in the index comparison, 29.9% and 88.5%. The difference is not a
contradiction. Round one always names the drug, while 60 of the delivered run's
67 later-round queries drop the drug name to search the mechanism, and with
`--use-targets` off the verifier could only ask whether the compound itself was
named, so nearly every record those rounds returned failed by construction. See
[cap-sweep-design.md](cap-sweep-design.md) for the same effect measured on the
panel.

The delivered arm says 26 of 36 have essentially no published evidence. The
PubMed arm says 19. The two retrieved almost exactly the same number of records,
495 against 508, a difference of under 3%, so this is not one index covering more
of the literature than the other. It is the fraction of retrieved records that
clears the same verification rule, and that fraction differs fourfold with
identical verification code running on both sides.

Within the submitted run the delivered 3 / 7 / 26 was the reported figure. It
was the arm with a complete dossier, a journal recording every assessment, and a
named index behind every citation, and the PubMed arm sat beside it as a
robustness check rather than a replacement. Read together, the pair measures this
project's own instrument rather than reporting a better hit rate. The completed
screen's 6 / 13 / 6 / 11 was run on PubMed throughout, so it carries the higher
pass rate by construction and is not comparable to the 26 without saying so.

**Eleven of the 36 verdicts moved and every one of them moved upward**, each
tracking a rise in its own verified citation count. That is worth separating
from judge variance, measured on the full 54-drug panel in
[docs/judge_variance.md](judge_variance.md): labels there move in both
directions and concentrate at PLAUSIBLE, the middle of the scale. Citation
counts come out of deterministic retrieval followed by deterministic
verification and never reach the judge. Monotone movement across eleven
candidates, each with more verified sources behind it, is what added evidence
looks like and not what noise looks like.

The group pattern holds; individual moves do not all survive inspection, and the
reason generalises past this project. **A drug that doubles as a laboratory
reagent is systematically overcounted by a keyword verification rule.**
Dipyridamole, one of the eleven movers, is a standard nucleoside-transport
inhibitor used as a tool compound. Any paper that uses it as a reagent in a lung
cell line names the drug and a lung term in one abstract, and `verify_citation`
asks only whether both appear. Resolving its citation titles turned up one about
chlorogenic acid in A549 cells, which almost certainly mentions dipyridamole in
passing, so that particular upward move is probably an artifact. Bazedoxifene,
the other mover whose titles were resolved, holds up: the drug is named in the
title of two of its five citations, in the right disease, one of them an
osimertinib combination.

The cheap mitigation is stated rather than implemented on the final evening:
**prefer citations that name the drug in the title**, which would have caught
dipyridamole without touching anything else. Whether reagent mentions also
contribute to the fourfold pass-rate gap, on the reasoning that fuller abstracts
give a reagent mention more chances to land, is a **hypothesis and not a measured
cause**.

Why the pass rate differs fourfold is **not established, and is left open rather
than guessed at**. The leading suspect is the order of results rather than the
membership of the two corpora: `search_pubmed` calls `esearch` with no `sort`
parameter, so PubMed returns its own default ordering, while Europe PMC returns
results ranked by relevance. If that is the cause, the two arms differ in which
records reach the verifier at all, and they were never a clean comparison of two
indexes. Testing it needs one flag and a working Europe PMC.

#### STRONG means strong *literature*, not a good bet

The three STRONG verdicts need reading individually, and in two of the three the
dossier's caveat field is more informative than the verdict.

**Erlotinib, the control, not a discovery.** A known EGFR inhibitor the
selector happened to pick, and A549 is EGFR wild-type, so nothing about this
cell line predicts it would work. The model's own caveat says the direct
clinical support is *"a single case report [1] plus a review [2]"* and that
*"efficacy is confined to the EGFR-mutant subset of lung adenocarcinoma, so the
mechanistic link does not generalize to EGFR-wild-type disease."* Its value is
as the **sanity check on the literature step**: a candidate with real published
evidence returns STRONG, which is what licenses reading the 26 zeros as absent
literature, not a broken retrieval step. Without such a compound in the
set, `INSUFFICIENT_EVIDENCE` and "the agent is broken" are indistinguishable.

**Binimetinib, the right drug class, the wrong 2–3% of patients.** The
citations are BRAF V600E literature: encorafenib plus binimetinib is approved in
BRAF V600E-mutant NSCLC on the PHAROS trial. BRAF V600E is 2–3% of cases and is
not the KRAS biology this screen targets. The dossier says so: *"the cited
evidence is for 'NSCLC' generally and is driven by BRAF V600E (2–3% of cases)
rather than lung adenocarcinoma biology as a whole; in the more common
KRAS-mutant setting, binimetinib's single-agent benefit is unproven and the
cited work addresses resistance, not efficacy."* **The first summary
written of this run read it as a KRAS result**, before anyone opened the caveat
field. That mistake, made in-house on the project's own output, is the argument
for the dossier being the deliverable and the label an annotation.

**Selinexor, the best mechanistic story, and already being pursued.** An exportin (XPO1) inhibitor approved in
multiple myeloma: not a compound anyone screening lung adenocarcinoma by hand
would reach for. The retrieved work is specific rather than generic, XPO1 is
overexpressed in NSCLC and mislocalises p53, FOXO and RB, and **selinexor has
been tested directly in KRAS G12C-mutant NSCLC cells and xenografts in
combination with sotorasib**, which is the genotype this project is built
around, arrived at independently of it. The caveat is the honest limit: *"the
supporting data are preclinical (cell lines and mouse xenografts) ... with no
retrieved clinical evidence that selinexor produces benefit in lung
adenocarcinoma patients."* A preclinical lead with a mechanism is what a
repurposing shortlist is supposed to produce; a clinical claim is not. The
reason selinexor is not the candidate this project puts forward is that same
sotorasib work: a drug already being developed for this disease is not a
proposal. The two that survive that filter, bazedoxifene and saquinavir, are
argued through in [candidate_case.md](candidate_case.md), with the case against
each of them at full strength.

#### Two limits on the verdict scale

The verdict tracks verified citation count, and the drop rate varies
enormously. Binimetinib kept 5 citations and lost 3; erlotinib kept 2 and lost
14; saquinavir kept 1 and lost 20. A low verdict is therefore partly a statement
about what the verifier rejected, not only about what the literature holds.

**The label moves by one notch between runs on identical evidence**, measured
at 86% stability over the 54-drug evaluation panel, with every mover a borderline
case resting on thin evidence. So no one-notch difference between two compounds
in the table above is a finding.

This pass ran the graph arm **without `--use-targets`**, so every citation is
about the compound itself and none is a target-level source.

#### The same 36 candidates, run again with `--use-targets`

The delivered dossier is the drug-only arm. The identical 36 candidates were
also run with `--use-targets`, which lets a paper verify on the compound's
curated Repurposing Hub target as well as on its name. The flag exists because
the verifier was rejecting what the planner had been told to search for, and
until the final evening that claim had only ever been measured as a replay over
cached records.

An earlier attempt at this comparison was abandoned. It put a drug-only run on
Europe PMC against a targets-on run that lost 28 retrieval rounds across 17 of
the 36 candidates while the service degraded, so the two sides were not reading
the same literature and the tally could not be interpreted. The comparison below
replaces it: **both arms ran on PubMed, with the index pinned, sharing one
retrieval cache, and neither side lost a single retrieval round.**

| | drug-only | targets-on |
|---|---:|---:|
| Records retrieved | 495 | 457 |
| Kept by the verifier | 102 | 140 |
| Verifier pass rate | 20.6% | 30.6% |
| …citations naming the compound | 102 | 102 |
| …citations naming only the target | 0 | 38 |
| Failed retrieval rounds | 0 | 0 |
| STRONG / PLAUSIBLE / WEAK / INSUFFICIENT | 4 / 11 / 2 / 19 | 5 / 12 / 5 / 14 |

Read the middle rows before the last one. Compound-naming citations are **102 on
both sides, exactly**, so the entire 102 → 140 gain is the 38 target-level
sources. Nothing in this comparison is new evidence about these drugs. It is
evidence about their annotated targets, which the dossier keeps under its own
heading and labels per source for precisely this reason.

Six verdicts moved, all upward, and thirty did not. **Six is not six**, and the
tally on its own is the wrong thing to quote.

- **Vorinostat, plausible → strong, rests on the same eight citations before and
  after.** Nothing was retrieved, nothing was added, and the judge read an
  identical evidence set differently. That is one notch inside the measured 86%
  label stability and it should be discounted outright, not counted as a gain.
- **Three of the upgrades have no citation naming the drug at all.** Buflomedil
  moved on two sources about ADRA1A, eliglustat on three about UGCG, thiothixene
  on three about DRD2. The verdict is about the target in each case, which is the
  labelling working as designed, and is not a statement about the compound.
- **A target-level upgrade is only as good as the target being a real mechanism
  in this disease.** ADRA1A and DRD2 are adrenergic and dopaminergic receptors,
  and ADRB1, behind oxprenolol's smaller move, is another. None has an
  established role in lung adenocarcinoma. A paper establishing that ADRA1A is
  expressed in lung tissue is not a reason to dose buflomedil on A549.
- **Paricalcitol is the one upgrade that holds.** It went from zero citations to
  seven, two of which name the drug itself, and its target VDR has real lung
  cancer literature behind it. A vitamin D receptor agonist is also a plausible
  thing to find in a repurposing screen.

So the honest summary is **one convincing gain and four resting on target
inference**, rather than six upgrades. Stated the other way: of the 36
candidates, only three changed their compound-level citation count at all
(selinexor 9 → 6, paricalcitol 0 → 2, natamycin 0 → 1), which is what it looks
like when a run adds breadth at the target level and almost nothing at the drug
level.

This is consistent with the earlier replay over cached records, where supplying
targets took verified citations from 97 to 171 on the evaluation panel. That
measurement was and remains a floor on retrieval, not a gain in support: 56 of
the 74 papers it rescued were for drugs already approved in lung cancer, which
are the compounds that needed the extra search least.

**Neither candidate the project puts forward moved.** Bazedoxifene stayed
STRONG on five citations and gained **no** target-level source at all; saquinavir
stayed PLAUSIBLE on three. The reason is the same in both cases and it is worth
stating as a limitation of the method rather than as a result about the
compounds. Bazedoxifene's annotation in the Repurposing Hub is ESR1 and ESR2,
the oestrogen receptors, while its case here rests on gp130, which the
annotation does not record, so a target search looked in the wrong place and
returned nothing. Saquinavir's only annotated target is CYP3A4, a metabolising
enzyme rather than a disease mechanism. The same blind spot made the pathway
coherence score useless for bazedoxifene, and it was found independently from
both directions. **A target-driven method can only look where the annotation
points, and a repurposing hypothesis is interesting exactly when it rests on an
activity the annotation does not record.**

Both dossiers and both evidence files are committed, and
`python3 scripts/31_pubmed_arm.py` recomputes every number in this section,
including which movers rose with no rise in their own citation count, from the
committed files with the standard library alone.
