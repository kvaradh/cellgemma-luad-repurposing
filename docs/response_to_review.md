# Response to review

Peter Washington reviewed this project on 19 December 2026 and raised two
criticisms. Both are fair, and this section answers them with the numbers that
are already in the repository, plus a statement of where the repository does not
escape the first point.

## 1. The evaluation data was in CellGemma's training data

This is correct, and it is the more serious of the two.

CellGemma was fine-tuned on Tahoe-100M, LINCS L1000, SciPlex 3 and EmeraldBay.
The ground truth used for the headline benchmark is Tahoe's own pseudobulk
differential expression for A549 at 0.5 µM, which means the measurements the
model is scored against come from one of the datasets it was trained on. The
gene-direction agreement of 0.887 over 372 compounds, the drug-identity
retrieval figure of 0.595, and the KRAS-allele result are therefore all measured
inside the training distribution. They are evidence that the model recalls a
real experimental corpus with high fidelity. They are not evidence of what it
would do on an experiment nobody has run yet, and the gap between those two
things is unmeasured here.

### What the repository already does about it

The compound library is split by whether CellGemma has seen the chemistry.
Matching the 2,201 approved small molecules against the 28,574 SMILES strings in
the LINCS 2020 compound table gives 1,171 compounds whose exact InChIKey is in
LINCS (53.2%), 224 whose carbon skeleton matches but whose stereochemistry or
protonation state differs (10.2%), and 806 whose skeleton is absent (36.6%).
That last class is the real discovery set. The near-match class exists because an
enantiomer of a training compound is not honestly unseen chemistry, and counting
it as unseen would have inflated the generalisation claim. SciPlex 3 and
EmeraldBay are not yet subtracted, both being unreachable from the container that
built the library, so 806 is an upper bound and the repository says so wherever
the number appears.

That split reaches the deliverable. Of the 36 shortlisted candidates, 34 carry
the unseen label, one is erlotinib, which is in the shortlist as a declared
sanity control, and one row (armodafinil) carries no label because its name did
not join to the library table. So the candidate set is not made of compounds the
model was trained on, within the limits of that upper bound.

### Where the repository does not escape the point

The split protects the discovery screen. It does nothing for the benchmark. Every
compound in the benchmark table has a measured Tahoe A549 profile, and having one
is precisely what puts a compound in the seen class. The benchmark therefore
cannot be stratified by seen against unseen, because an unseen stratum would be a
set of compounds with no ground truth to score against. This is a structural
property of the design and not an oversight that more analysis would fix. The
repository states the training overlap in two places, as a caveat on the genotype
row and in the discussion of the retrieval control, but it does not appear in the
seven limitations in "What this does not establish", and the abstract does not
mention it. A reader can reach the headline number without meeting the caveat.
That is an under-statement of a known limit, and this section is the correction.

The design the review proposes, a frozen model checkpoint evaluated on
proprietary measurements or on literature published after the checkpoint date, is
the correct one. For the model arm it is out of reach here, since generating new
perturbation measurements means a wet lab. For the literature agent it is
cheaper than it looks: both retrieval backends, Europe PMC and PubMed, accept a
publication-date filter, so the agent could be rerun against papers published
after the checkpoint and scored on those alone. That is a concrete experiment and
it has not been run.

### One measurement that bears on how large the inflation is

The retrieval control in `docs/results.md` is the closest thing here to a
contamination probe. The test asks whether a predicted response identifies its
own compound: correlate one prediction against every measured response and see
where the matching compound ranks, where 0.5 means no drug-specific information
at all. CellGemma scores 0.595 over 371 compounds. Substituting a real L1000
plate for the prediction and asking the same question of the Tahoe measurements
gives 0.610 in A549 over 149 compounds.

The comparison is confounded and should not be read as a tie on equal terms. The
two sides differ in platform, dose and sample size: CellGemma predicts at Tahoe's
own 0.5 µM on Tahoe's own assay, while L1000 contributes a measurement at 4 to 10
µM on a different platform with a different analysis, and the two n values are
371 and 149. What survives the confound is a one-directional argument. CellGemma
is being scored on the distribution it was trained on and L1000 is foreign to that
distribution, so the prediction should hold a large advantage on this particular
test and it holds none. Memorisation is not visibly carrying the retrieval result.
It says nothing about the gene-direction number, which is where the review's point
bites hardest.

The baseline described under the second criticism bears on this one too. A gene
consensus fitted on the same Tahoe measurements reaches 0.835 where CellGemma
reaches 0.887, which puts a ceiling on how much of the headline figure could be
evidence of anything a cheap statistical summary of the training corpus does not
already contain.

## 2. Compare against simpler baselines

More of this is in the repository than the README makes visible, and one clear
gap remains.

### The statistics-based baseline is here and it is the negative result

Connectivity scoring, which ranks compounds by how strongly a measured
transcriptional profile opposes a disease signature, is the established
statistics-based repurposing method and it is implemented against real L1000
measurements, not against predictions. Scored against the paired TCGA-LUAD
signature over the 3,078 compounds with a QC-passing A549 profile, the drugs that
actually treat this disease land at rank 237 (bortezomib), 511 (docetaxel), 732
(paclitaxel), 828 (pemetrexed), 1,488 (vorinostat) and 1,635 (afatinib). The top
of that list is uncharacterised screening compounds and two corticosteroids.

The fairly configured version is worse for the baseline and is the number to
quote. Forty configurations were swept and one was selected on criteria fixed in
advance, hit-list stability and mechanism coherence, with the known-drug ranks
never read during selection, because reading them would have been fitting to the
test. At that configuration the known drugs sit at a median 38th percentile of
the 2,564 compounds the method can score at all, where chance is the 50th.
Vinorelbine at 66 is the one genuine hit.

So the established baseline was run, was configured in the baseline's own favour,
and is slightly worse than chance at the task. That is the bar this project's
reversal ranking fails to clear, and the repository's conclusion is that the
scoring method is broken for predictions and measurements alike.

### The trivial baselines on the benchmark

The gene-direction benchmark carries two of them. Shuffling gene labels gives
0.517. Always guessing the dominant direction for a compound, which uses the
measured answer's own class balance and is therefore a generous baseline, gives a
mean of 0.611 against the model's 0.815, and 50 of the 372 compounds (13.4%) fall
below it individually, the worst by 0.546. A second plate of the same real
experiment agrees with the first at 0.611 on the drug-identity test, which bounds
what any method can score there.

### The baseline the review asked for, run after the review

The gap the review identified was a simple learned baseline. One was missing, and
the repository's own findings said which one to build. Across all 630 pairs of the
36 candidates, the top-50 upward gene lists of unrelated drugs overlap by a mean
of 21.2 of 50 against 0.22 for a uniform control, two thirds of the shared set
being ribosomal and translation machinery. If predictions share that much of their
content whatever compound they are given, a predictor that ignores the compound
entirely should recover much of the 0.887.

That predictor is in `scripts/32_agnostic_baseline.py`. For each gene it takes one
direction, the majority sign among the compounds that moved it significantly, and
uses that same direction for every compound. It is fitted five-fold on the project
shuffle seed, so each compound is held out exactly once and the consensus it is
scored against never saw its own measurement. It needs no GPU, no model and no
data beyond the Tahoe ground truth already in the repository.

| Predictor | Median | Mean |
|---|---:|---:|
| CellGemma, 372 compounds | 0.887 | 0.815 |
| Drug-agnostic gene consensus, 375 compounds | 0.835 | 0.788 |
| Always guess the compound's majority direction | 0.594 | 0.611 |
| Shuffled gene labels | 0.517 | 0.530 |

Paired over the 372 compounds both score, CellGemma's margin is a median of
**+0.051**, bootstrap 95% confidence interval +0.039 to +0.060, and it is the
better predictor on 66% of compounds. So the margin is real and it is small. A
predictor with no concept of a drug reaches 0.835 where the model reaches 0.887,
and the model is beaten outright on 34% of compounds, against 13% for the crude
majority baseline. The two per-compound scores correlate at +0.66, which is to say
the compounds CellGemma predicts well are largely the compounds whose responses
are generic.

This does not say the model is doing nothing. The genotype arm is drug-specific by
construction and a gene consensus cannot produce it, since it gives the same answer
for adagrasib and trametinib, and the drug-identity retrieval test is a different
question that the consensus cannot answer at all. What it says is that the headline
gene-direction figure is a weak discriminator, because most of it is available
without knowing which compound was applied, and the figure should not be read as
0.887 against 0.517 when the informative comparison is 0.887 against 0.835.

The two sides are not scored on identical gene sets, which has to be said before
the margin is quoted. The benchmark scores CellGemma on the genes each generation
emitted and that also moved significantly, which in the one run cache available
is a median of 500 per draw, while the baseline is scored on every significantly
moved gene, a median of 1,356 across the benchmark compounds. The
committed benchmark table does not record the per-draw intersection, so the main
run cannot be matched after the fact. `scripts/32b_matched_gene_sets.py` repeats
the comparison on identical per-draw gene sets using the one committed run cache,
and gets a median margin of +0.056 against the main run's +0.051. That agreement
is corroboration and not proof: it rests on 11 compounds against 372, they are a
non-random subset that scores far above the benchmark median on both sides, 0.994
and 0.897, and they come from the discovery arm.

One further baseline named in the review is still unrun. Copying the measured
response of a compound's closest structural analogue in Tahoe would measure
directly what chemical memorisation alone buys, and it bears on the first
criticism as much as the second.
