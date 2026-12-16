# CellGemma LUAD repurposing screen: findings so far

> Filed as `FINDINGS.md`, not `RESULTS.md`, because that name is taken by a
> generated file. `scripts/08_manifest.py --write` reads the run cache and
> writes the repository's root `RESULTS.md`, so anything hand-written under that
> name is silently overwritten by the next manifest run -- which is why this
> file has a different name and must not be regenerated.
>
> This is a notebook, so it cites tables that are not committed: the screen's
> bulk outputs are regenerated rather than kept, and five tables referenced
> below (`signature_coverage.csv`, `connectivity_vs_measured_allgenes.csv`,
> `responsive_signature.csv`, `noise_or_information.csv` and the pseudobulk
> file index) live only in a run cache. The headline numbers the README quotes
> are a different set, and all of those are committed; `results/README.md` says
> which.
>
> `RESULTS.md` is not in the repository, and that is not an oversight: the
> manifest reports what the cache actually holds, and the cache lives on the
> cluster. Run the manifest in a checkout without one and it correctly reports
> zero generations for every arm. `scripts/freeze.sh` runs it as its last step,
> after a preflight that has already confirmed the cache is there.

Written 15 December 2026, while the cluster is unreachable. Every number below
was re-derived from the file named beside it rather than quoted from memory, so
each one can be checked independently. Where I reported something wrong earlier,
the wrong version is kept and marked, because the corrections matter as much as
the results.

Status at the last reading: benchmark 258 of 376 compounds, no failures since the
batch-size fix. Genotype arms and the discovery screen are queued behind it.

---

## 1. What the model gets right

`results/benchmark_vs_tahoe.csv`, 189 compounds scored against their measured
responses in A549 at 0.5 µM.

| metric | median [IQR] |
|---|---|
| direction agreement | **0.890** [0.748–0.961] |
| shuffled baseline | 0.520 [0.506–0.549] |
| AUROC | 0.896 [0.748–0.964] |
| Spearman | 0.544 [0.365–0.657] |
| top-100 agreement | 0.920 [0.760–0.975] |

96% of compounds beat their own shuffled baseline.

A shuffled baseline is too easy, because a compound whose response is mostly
in one direction can be matched by always guessing that direction.
`results/majority_baseline.csv` adds that control: always-guess-majority scores
**0.599**, the model **0.890**, and **88%** of compounds beat it with a median
margin of +0.246. Twelve per cent do not, and the tail runs to −0.546. Report
the fraction below baseline and the tail beside the median, not the median
alone.

**State the basis of any accuracy figure.** 0.890 is accuracy on genes the
experiment significantly moved. Over *all* genes including unmoved ones the same
quantity is **0.703** (`results/failure_mode.csv`). Both are true and they answer
different questions. A gene the drug never moved has a near-zero fold change
whose sign is arbitrary, so accuracy on it measures nothing.

---

## 2. How many samples a compound needs: none of the ones we used

`results/draw_sensitivity.csv`, subsampling the 30 draws each compound has.

| draws | score | top-20 recall |
|---|---|---|
| 1 | 0.815 | 0.80 |
| 4 | 0.822 | 0.90 |
| 8 | 0.823 | 0.90 |
| 30 | 0.825 | 1.00 |

**A single draw lands within 0.010 of the thirty-draw answer.** Four draws
recover 90% of the top-20 ranking. The depth debate was about something that was
never the lever; the queued run stays at full depth because it fits the deadline
and matched depth is simpler to explain, not because accuracy requires it.

---

## 3. Two ways the hit scoring produced numbers that mean nothing

Both produce values that *rank*, so neither looks like a failure.

**Near-empty intersections score as measured neutrals.** A draw names a few
hundred to a few thousand genes out of ~17,800 the model ever names, so expected
overlap with a 300-gene signature is about six genes for a short draw. At zero
overlap the enrichment statistic returns 0.0, and 0.0 ranks mid-table as though
it had been measured. Adagrasib and bortezomib both came out at exactly +0.000
this way. The dangerous direction is the other one: **vilanterol scored +1.618,
the strongest signal in the set, off a median of three overlapping genes.**
`results/signature_coverage.csv`: **83 of 204 compounds (41%)** fall under five
signature genes per draw. `04_score.py` now writes a `coverage` column and a
`scorable` flag and ranks among scorable rows only, 123 of 206.

**The exclusion is not neutral**, which belongs in the write-up. Compounds that
pass move a median 1,721 genes in the measured data against 1,348 for those
dropped. The filter keeps compounds about a fifth more active. The safe
direction, but the dropped 40% cannot be called "no effect found", only "not
measurable with this signature".

### A fix I nearly shipped, which was wrong

The signature's strongest down genes are lung-identity genes and only 8 of the
top 150 are expressed in A549, so restricting signatures to expressed genes
looked obviously right. **It is wrong: the model does not stay inside the cell
it is shown.** 86% of a typical draw's genes are absent from that draw's own
prompt, and 11,352 of the 17,769 genes it names lie outside the union of all
prompts. The restriction would have discarded most of what the model can reach,
behind a confident and wrong rationale.

### The control expectations in the scorer are wrong for this cell line

`04_score.py` printed *"if these are not near the top, stop and fix the
pipeline."* That would send someone chasing a bug that is not there. **A549 is
EGFR wild-type and KRAS G12S**, so erlotinib and adagrasib have no target to
hit, and the selectivity panel exists specifically to push pan-cytotoxics like
bortezomib down. Mid-pack is correct for all three. No EGFR-mutant LUAD line
exists in Tahoe at all, so the conventional erlotinib control is unavailable in
this benchmark. Corrected in the code.

---

## 4. A technical control nobody designed

Tahoe lists several drugs in two salt forms. They differ in SMILES, so they ran
as separate compounds, on separate shards, with independently drawn control
cells, but they are the same molecule in solution.

| pair | gap |
|---|---|
| Larotrectinib / sulfate | 0.018 |
| Neratinib / maleate | 0.033 |
| Belumosudil / mesylate | 0.050 |
| Irinotecan / hydrochloride | 0.058 |
| Fluvoxamine / maleate | 0.081 |
| Crizotinib / hydrochloride | 0.107 |

**Median within-pair gap 0.054 against 0.317 between random compounds**, on a
scale spanning 1.45. Six-fold tighter. Validates control-cell sampling, prompt
construction and scoring end to end, across separate GPUs and jobs.
`scripts/14_salt_replicates.py`.

---

## 5. The main negative result: compound ranking does not work

`results/connectivity_vs_measured_allgenes.csv`. The same statistic computed
twice, once from the model's ranking, once from the measured fold changes.

- Scorable compounds: Spearman **+0.161** (p = 0.063, n = 134)
- Unscorable: **−0.122**, sign agreement 0.22, which independently validates
  the coverage filter, since it separates scores that correlate positively from
  ones that anti-correlate
- The model's top 20 recovers **2 of 20** of what a perfect predictor would
  select. Chance here is 20×20/134 = 3.0.

Four causes were each ruled out by its own measurement.

**Not the model.** Accuracy on moved signature genes is 0.833 against 0.893
overall, a per-compound median difference of **+0.002**, worse in 49% of
compounds, a coin flip. *The first version of this test said the opposite*
(0.611 against 0.703, worse in 80%) because it scored genes the drug never
moved. That wrong answer was convincing and the control is the only reason it is
not in this document as a finding.

**Not the gene set.** Rebuilding the signature from drug-responsive genes,
tested on held-out compounds, went to **−0.023 from +0.189** and top-10 recall to
0/10 from 2/10. Worse than doing nothing. `results/responsive_signature.csv`.

**Not the statistic.** A plain correlation over 14,394 shared genes, no
thresholds, nothing discarded, gives **+0.127**, the same as the weighted-KS
+0.161.

**Not the sampling.** `results/noise_or_information.csv`: retrieval at 1, 2, 4,
8, 15, 30 draws gives 0.600, 0.595, 0.599, 0.595, 0.591, 0.593. **Dead flat.**
This forecloses the standard objection to a negative result, that it was
under-sampled.

### Why the statistic cannot work here

Weighted-KS does not weight genes equally; it leans hardest on the signature's
**extremes**, and in a solid tumour those are tissue-identity genes that never
move in a cell line. **SFTPC, the most tumour-depleted gene in lung
adenocarcinoma, was moved by none of 375 compounds.** ITLN2 none, FABP4 none,
MMP11 one, CLDN18 three; 60 of 279 never moved by anything. What *does* move is
TOP2A (247 compounds) and CYP24A1 (212), generic proliferation and xenobiotic
genes sitting incidentally in the signature. The heaviest weights land on noise
and what remains is the same for every drug. This also explains the
cytotoxic-heavy hit lists this method has always produced, and it indicts
connectivity scoring of a bulk tumour signature against a cell-line response, not any one platform.

**Canonical denominators**, settled across both threads: 300 at k=150, 279 in
Tahoe's A549 gene space (21 absent), median 237 measured per compound (207–258,
the cell-count filter drops different genes per contrast), median **15**
significantly moved, 60 of 279 never moved, 81 of 300 counting the absent ones.
*I earlier reported "3 of 300", which was signature ∩ model-emitted ∩
significant, a triple intersection described as if it were the simple one. It
will not reproduce as stated.*

---

## 6. The result to lead with

`results/drug_identity.csv`, 231 compounds. Correlate each prediction against
*every* compound's measurement and ask where its own ranks. 0.5 means no
drug-specific knowledge. **This needs no signature, no threshold and no scoring
choice, so none of the caveats above apply to it.**

| | retrieval |
|---|---|
| **CellGemma** | **0.585** mean, 0.630 median |
| real replicate retrieving its own repeat (different plate, n=20) | **0.611** |
| real L1000 experiment vs Tahoe, A549 | 0.610 |
| real L1000 experiment vs Tahoe, HT-29 | 0.540 |

**0.585 and 0.611 are the same number**, with 20 compounds the score moves in
steps of 1/19 = 0.053. Two independent routes to the ceiling agree.

Sharper: two real replicates correlate at a median **+0.032** across genes, while
the model's predictions correlate with the measurement at **+0.145**. *The model
matches the measurement more closely than two repeats of the experiment match
each other.*

Compounds it identifies best, panobinostat, belinostat, digitoxin,
harringtonine, clobetasol, are HDAC inhibitors, a cardiac glycoside, a
protein-synthesis inhibitor and a steroid. It tells apart drug *classes* with
large distinctive responses rather than individual drugs.

### Two ceilings, one of them wrong

I first reported 0.585 as showing the model "carries almost no drug-specific
information." **Retracted.** 0.585 only reads as failure if 1.0 were attainable.

And a ceiling that looks right and is not: cross-cell-line retrieval within
Tahoe (A549 against HT-29) comes out at **0.992–0.996**, which would put the
model 0.41 below a near-perfect bar. **Inflated, do not use it.** Tahoe pools
many cell lines into shared wells, so a drug's A549 and HT-29 measurements can
come from the same well and share dose, batch and handling: technical siblings,
not independent experiments. Different *plates* is the valid comparison.
`scripts/21_retrieval_ceiling.py` computes the inflated one and says so in its
header instead of having been deleted.

---

## 7. Allele specificity, and what it does not show

Measured data only, before any prediction. `scripts/12c_allele_specificity.py`.

| line | KRAS | adagrasib sig | trametinib sig | ratio | adagrasib >2-fold |
|---|---|---|---|---|---|
| A549 | G12S | 420 | 7,184 | 0.058 | 76 |
| NCI-H1792 | G12C het | 1,594 | 2,079 | 0.767 | 308 |
| NCI-H2030 | G12C hom | 1,178 | 9,273 | 0.127 | 285 |

Both G12C lines beat the G12S line on both statistics, so **the allele effect is
real**. But the *heterozygous* line shows a larger normalised response than the
homozygous one, **zygosity does not order the magnitude**, and an earlier
version of my script asserted that it did.

Which statistic to report matters. The trametinib normalisation only works when
denominators are comparable, and they are not: trametinib moves 9,273 genes in
H2030 against 2,079 in H1792, so H2030's ratio inherits a 4.5× larger
denominator and collapses. **The effect-size count is not a ratio and does not
inherit that variance**: adagrasib genes above two-fold come to 4.1× and 3.8×
A549 for the two G12C lines, agreeing closely with each other and separating
cleanly from G12S. Lead with that, carry the ratio beside it with the caveat.

---

## 8. Data facts worth not rediscovering

- **Only 50 of Tahoe's 102 cell lines** have pseudobulk contrasts at all.
  `data/pseudobulk_file_index.json` maps every line to its files;
  `scripts/11b_index_pseudobulk.py` rebuilds it in ~7 minutes with 12 threads.
- Cell lines sit in **contiguous but not lexicographic** blocks, so binary
  search over the table is invalid. A line with few contrasts occupies only
  *part* of a file, so checking each file's first row group misses it, that is
  what produced "MCF-7 is not the first cell line of any file", which reads
  exactly like absence and is a different claim.
- **MCF-7 (CVCL_0031) has no contrasts** in the pseudobulk table despite being
  in Tahoe's cell-line metadata. HT-29 (CVCL_0320) does, files 41–61.
- **NCI-H2030 is in the table**, files 984–1005. My earlier "not found" was the
  invalid binary search.
- **NCI-H358 and Calu-1 are absent from Tahoe entirely**, as is every
  EGFR-mutant LUAD line (PC-9, H1975, HCC827, H1650, HCC4006, H3255).
- Cellosaurus: **NCI-H2030 = CVCL_1517, NCI-H1792 = CVCL_1495** (I had these
  swapped at one point).
- `sample_metadata` has no `cell_line_id` column, so it cannot answer
  line×drug coverage.

---

## 9. The story these add up to

1. CellGemma gets gene directions right 0.89 of the time on genes the experiment
   moved, beating both a shuffled and an always-guess-majority baseline.
2. It retrieves drug identity at the level of a **repeat of the experiment**,
   confirmed two independent ways.
3. Its predictions track the measurement **more closely than two replicates
   track each other**.
4. Compound-level connectivity ranking is nonetheless **at chance**, for the
   real L1000 experiment too.
5. Not the model, not the gene set, not the statistic, not the sampling. Each
   ruled out by its own measurement.
6. **A single transcriptional contrast does not support ranking compounds by
   signature reversal.** That is the finding. It indicts the method rather than
   either platform, and every step is supported by data in this repository.

The useful framing is not "our screen found no hits" but "a generative cell
model predicts drug responses about as well as a repeat of the experiment, and
the standard screening method fails for both." Almost nobody runs this check,
because it needs predictions and measurements for the same compounds in the same
cells.
