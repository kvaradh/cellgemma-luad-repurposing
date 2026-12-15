# CellGemma LUAD repurposing screen

Scoring every approved drug against lung adenocarcinoma with CellGemma, and
measuring whether the oracle actually carries the information the method needs.

> **Status: v0 complete.** All seven steps are written and the scoring path is
> covered by a test that runs without a GPU.
>
> The **disease signature is not needed to run the screen** -- it never enters
> the prompt and is applied at scoring time, so it can be built in parallel with
> the overnight job, and re-scored as often as you like afterwards.
>
> The prompt format is verified byte-for-byte against the README.md inside the
> model snapshot. `python scripts/dump_prompt.py --hash` prints a digest; two
> checkouts showing the same digest have not diverged.

![What a repurposing candidate looks like](docs/reversal_concept.svg)

## The gap

Signature reversal is twenty years old: find a drug whose transcriptional effect
is the mirror image of a disease's, and it may push sick cells back toward
healthy. It has always been capped by the **size of the measured perturbation
catalogue** — you can only score drug–cell combinations somebody physically ran.

CellGemma (released 1 Dec 2026) takes a **SMILES string**, so in principle it
scores any compound with a structure. That removes the cap. Whether it actually
generalises over chemistry, rather than recalling its fine-tuning sets, is an
open question — and it is the question this repo answers before it screens
anything.

## Two parts, in this order

**Part 1 — benchmark.** Tahoe-100M contains *measured* post-perturbation
expression in A549. So CellGemma's predictions are directly checkable against
ground truth in the same cell line, compound by compound, split into chemistry
it saw during fine-tuning and chemistry it did not. Nobody has published this
number.

**Part 2 — screen.** Then apply it to ~15,000 approved compounds it never saw,
rank by reversal of the LUAD signature, and validate retrospectively.

Part 1 is what makes Part 2 believable.

## The agent layer

![Evidence agent architecture](docs/agent_architecture.svg)

A ranked list of 15,000 compounds is not usable by a human. The agent turns the
top of it into cited, checkable assessments -- and it is built so that its own
usefulness is measured rather than asserted.

**Why this part is a graph and the screen is not.** An agent loop earns its keep
through adaptive sampling: deciding where to spend an expensive call. Every
CellGemma prediction is precomputed, so looping over the screen would save
nothing and `04_score.py` is deliberately a plain function. The *query* space is
different -- you cannot precompute every literature search -- so choosing the
next search given what the last one returned is real adaptive sampling. That is
the only loop in the project, and it sits where a loop belongs.

**Two guards against plausible prose.** An LLM will write a convincing
lung-cancer mechanism for almost any molecule, so a well-written rationale is
not evidence.

1. `verify` re-fetches every citation and checks the record exists and mentions
   the drug (or its target) *and* lung biology, before the model is allowed to
   see it. The model can only cite sources returned by a search it actually ran.
   Unverifiable citations are stripped and **counted**.
2. `critique` checks each claim against its cited abstract and can send the
   graph back for more evidence rather than accept an unsupported verdict.

### How the agent is evaluated

This is the part that decides whether the agent is a contribution or decoration.

**Decoy discrimination.** The top hits are mixed with matched compounds from the
middle of the score distribution, shuffled and unlabelled. The label never
enters a prompt. If the agent cannot separate them, its rationales carry no
information -- reported as AUROC.

**Hallucination rate.** The fraction of citations stripped as unverifiable.

**A baseline it has to beat.** `--arm both` also runs `run_single_pass`: retrieve
once, assess once, no loop, no critique. The graph has to beat that, not a
strawman, and the comparison is reported with the retrieval-round count so the
extra cost is visible.

```
python scripts/05_evidence.py --smoke                    # check the APIs first
python scripts/05_evidence.py --hits results/hits.csv --arm both
```

If the loop does not beat the single pass, the README should say so. A clean
negative result about agent architectures, with a fair baseline, is worth more
than a positive one nobody can reproduce.

## What is deliberately *not* an LLM

The two filters that carry the most weight are arithmetic, not judgment:

- **Selectivity** (`scoring.selectivity`) — score each compound against a panel of
  other tumour signatures. Anything that reverses all of them is a generic
  cytotoxic. In an oncology indication this filter *is* the method: unfiltered,
  the top of the list is chemotherapy, HDAC inhibitors and proteasome inhibitors
  every time, all already known, none of them repurposing.
- **Dose feasibility** (`scoring.dose_is_feasible`) — a hit at 10 µM for a drug
  whose human Cmax is 50 nM is not a hit.

See `../plan/architecture-review.md` for why these were moved out of the agent
layer, and what baselines any agent component has to beat.

## Layout

```
cellgemma_screen/
  agent.py       LangGraph evidence agent + single-pass baseline
  chem.py        one canonicalisation path; InChIKey identity
  prompts.py     prompt construction + output parsing
  inference.py   batched generation, checkpointed per compound
  scoring.py     connectivity, selectivity, dose gate  (no GPU, no LLM)
scripts/
  00_check_tahoe_lines.py   gate check: is a LUAD line in Tahoe?
  01_build_control_cells.py Source: + Mean Global prediction: blocks
  02a_fetch_approved.py     fetch the approved set, with fallback sources
  02_build_library.py       canonicalise, dedup, tier A/A*/B/C
  03_run_screen.py          GPU, shardable, resumable
  04_score.py               ranking + controls (CPU)
  05_evidence.py            literature agent + decoy eval (CPU, login node)
  06_build_signature.py     TCGA signatures, optionally by genotype (CPU)
  07_budget_sweep.py        measures the cost of truncation and fewer draws
  08_manifest.py            writes RESULTS.md from what has actually landed
  make_concept_figures.py   regenerates the two explainer figures
  dump_prompt.py            print assembled prompt bytes, for diffing
  make_validation_figure.py regenerates docs/selectivity_validation.svg
tests/
  test_pipeline.py          synthetic scoring check, no GPU needed
  test_agent.py             agent graph check, no API key or network needed
  test_chem.py              compound identity across sources
slurm/
  queue_arms.sh    submits the arms in priority order
  run_arm.sbatch   one parameterised arm
  stage_assets.sh  run on a LOGIN node
  calibrate.sbatch measure tok/s before sizing the array
  screen.sbatch    60-task array
```

## Compute budget

Measured on an L40S: generation is **sequence-bound**, not compute-bound. Wall
time per batch is nearly flat from batch 4 to 16 (319 / 320 / 350 s), because
CellGemma ranks ~2,000 genes (~6,000 output tokens) every time. So throughput
scales almost linearly with batch size, and the QOS ceiling of 8 concurrent GPUs
is the hard limit.

The original plan -- 15,000 compounds x 10 cells x 3 samples -- is 450,000
generations, about **14 days**. The budget is ~48 hours. The cut is 24x, so it
has to be principled rather than a truncation.

| Arm | Generations | Wall-h on 8 GPUs |
|---|---|---|
| Stage 1 coarse screen: approved small molecules x 4 draws, A549 | 13,200 | 10.0 |
| Stage 2 precision: top 200 x 12 draws | 2,400 | 1.8 |
| Benchmark: 300 Tier A compounds x 8 draws (full length) | 2,400 | 1.8 |
| Genotype control: 60 compounds x 2 lines x 8 draws | 960 | 0.7 |
| **Total** | **18,960** | **14.4** |

**The library is defined, not truncated.** "Approved small molecules" (~3,300
after dropping biologics, salts and mixtures) is a complete, nameable population
and it is exactly what repurposing means. "The first 3,300 of 15,000" is not.

**Two stages, because the two stages need different things to be true.** Stage 1
only needs its *ranking* good enough that real hits reach the top 200. Stage 2
needs a stable median and IQR, because those numbers are reported and the hit
criteria test them. Spending uniform precision across 3,300 compounds to report
200 wastes it.

**Replication is not optional, but it need not come from `n_samples`.** Four
control cells at one sample each is four independent draws, and both the cell
and the sampling variance are in them. One cell at one sample is not
replication. The quantity to protect at stage 1 is **recall**, not score
stability: a compound dropped there is never looked at again, so
under-sampling costs a missed hit rather than a noisy number.

**Both cuts are measured, not assumed.** `scripts/07_budget_sweep.py` re-scores
cached full-length runs under every truncation and draw count and reports
Spearman correlation and top-K recall against the full-precision answer. Run it
on a pilot before committing the rest of the budget.

```
python scripts/07_budget_sweep.py --run-dir runs/pilot \
    --signature data/signatures/luad_all.csv
```

### Run order: what the submission needs vs what keeps running

The writeup is built from whatever has finished by Wednesday morning, and the
screen keeps running afterwards so the repo grows into a complete project. So
arms are queued smallest-and-most-decisive first, and the big one last:

| Order | Arm | GPU-h | Safe to leave unfinished? |
|---|---|---:|---|
| 1 | benchmark | 1.8 | No -- it licenses every other claim |
| 2 | genotype control | 0.7 | No -- it is the specificity evidence |
| 3 | stage 1 coarse screen | 10.0 | **Yes** |
| 4 | stage 2 precision | 1.8 | No, but it only needs stage 1 to have *ranked* |

`bash slurm/queue_arms.sh` submits 1-3 in that order. Critical path to a
writeable submission is about **4 GPU-hours plus however much of stage 1 you
let run** -- the reordering does not change the totals, only which results
exist first.

**Partial results are valid results.** The library order is randomised with a
fixed seed and shards are strided (`items[shard::n]`), so any subset of
completed shards is a uniform sample of the library, not an alphabetical slice.
A stage 1 that is 60% done is a 60% random sample and can be reported as one.

**Nothing waits on a run finishing.** Every compound is checkpointed as it
completes, and `04_score.py` scores whatever has landed. `08_manifest.py
--write` regenerates `RESULTS.md` from the cache, so each commit states exactly
which results it covers rather than what was planned.

### The genotype control

Tahoe has **adagrasib** at all three doses (18 samples) and **trametinib**;
sotorasib is absent. A549 is KRAS **G12S**, NCI-H2122 is **G12C** and is the
closest match to A549 in the panel (both homozygous KRAS, STK11 loss,
CDKN2A/B deletion). Adagrasib binds the G12C cysteine covalently and does
nothing to G12S, so:

> Adagrasib should separate NCI-H2122 from A549. Trametinib, acting on MEK
> downstream of KRAS, should hit both.

Trametinib is not decoration -- it is the confounder control. **TP53 is
wild-type in A549 and mutated in every G12C lung line in the panel**, so an
adagrasib-only difference could be a TP53 effect. If adagrasib separates the
lines and trametinib does not, the separation tracks the KRAS allele rather
than TP53. State the confounder in the writeup rather than have it found in
review.

Dose: **0.5 µM** throughout. Tahoe profiled only 0.05, 0.5 and 5 µM, so any
other value is off-distribution and breaks the ground-truth comparison.

## Before you run anything

**1. Verify the preamble.** `assets/preamble.txt` now holds the preamble text,
but it is marked **UNVERIFIED** -- it came from a cached copy of the model card
rather than the card itself. Check it word for word against the
[model card](https://huggingface.co/google/cellgemma-e4b), then delete the
comment block at the top of the file.

Until you do, `--limit` calibration runs work but a full-library run is refused.
That gate is deliberate: a wrong preamble does not error at run time, it
silently degrades every generation in the screen, and you would not find out
until the controls came back flat after a night of GPU time.

**2. Run the gate check.** `python scripts/00_check_tahoe_lines.py`. If no NSCLC
line is in Tahoe's panel, the design needs revisiting before any GPU time.

**3. Stage assets from a login node.** `SCRATCH=/path bash slurm/stage_assets.sh`.
Compute nodes usually have no outbound internet.

**4. Calibrate, then size the array.** `sbatch slurm/calibrate.sbatch` measures
real throughput on 10 compounds. The plan's estimate (~0.5 s/generation, ~62
GPU-hours for 15,000 compounds) could be off 3× in either direction.

**5. Queue it.** `sbatch slurm/screen.sbatch`. Resumable — re-running picks up
where it stopped.

The GPU is needed **once**. Scoring and controls run on the cached rankings.

## Compound identity across sources

The benchmark library comes from Tahoe's own SMILES; the discovery library comes
from ChEMBL. Those are not guaranteed to be the same strings for the same drug,
and two failures follow if they diverge:

- a drug entering the screen twice under two structures **double-counts** in the
  ranking and can look like a reproducible hit;
- the **seen-vs-unseen split breaks**, and that split is the project's central
  claim.

So every SMILES goes through one RDKit path regardless of source -- largest
fragment (desalt), uncharge, normalise -- and compounds are keyed on the
**InChIKey of the parent**, never on name and never on a raw SMILES string.
Erlotinib hydrochloride from ChEMBL and erlotinib from Tahoe collapse to one
record.

**One rule that is easy to get backwards:** match on the canonical key, but
*prompt with the source's original SMILES* for the benchmark arm. The benchmark
compares predictions against Tahoe's measurements, so the prompt must carry the
exact string the model was trained on. Canonicalising the prompt would quietly
change the input being compared. `Compound` keeps both.

### The discovery library

**Source: ChEMBL `max_phase=4`, `molecule_type == "Small molecule"`**, fetched
2026-12-15 via `scripts/02a_fetch_approved.py`. Proteins, oligonucleotides and
oligosaccharides are excluded -- CellGemma takes SMILES, and an antibody has no
structure to give it.

| Step | Compounds |
|---|---:|
| ChEMBL approved, with a name and SMILES | 3,417 |
| Small molecules only | 3,311 |
| Parsed by RDKit | 3,311 |
| **Unique after desalting + InChIKey dedup** | **2,201** |
| Duplicate records collapsed | 1,110 |
| ...of which the raw SMILES differed | 968 |
| Distinct skeletons | 2,118 |

**A third of the raw library was duplicates.** 1,110 records collapsed, 968 of
them written as different SMILES strings -- salt forms, stereo variants, the
same drug under two entries. Keyed on name or raw SMILES, those would have
entered the screen as separate compounds, inflated the library by 50%, and a
drug appearing three times could have looked like a reproducible hit.

The population is nameable, which is the property that makes it defensible: it
is not "the first 2,201 compounds", it is "approved small molecules in ChEMBL
as of 2026-12-15, deduplicated by parent InChIKey".

### Three match classes, not two

| Class | Tier | Meaning |
|---|---|---|
| `seen` | A | Full InChIKey is in a fine-tuning set |
| `near_seen` | A* | Skeleton matches, stereochemistry or protonation differs |
| `unseen` | B | Skeleton absent from every fine-tuning set |

`near_seen` exists because an enantiomer of a training compound is not honestly
"unseen chemistry". Counting it as unseen would overstate the generalisation
result. `02_build_library.py` reports the three counts and flags any drug name
that maps to more than one structure, which means a source has it wrong.

**This needs all four fine-tuning sources, not just Tahoe.** CellGemma was
fine-tuned on Tahoe-100M, LINCS L1000, SciPlex 3 and EmeraldBay. Pass each with
`--training-smiles`; with Tahoe alone, compounds LINCS profiled would be
mislabelled unseen and the generalisation claim would be inflated.

## Limitations, stated up front

Things a reviewer would find; better to have named them first.

**The control cells are the deepest-sequenced fraction of the pool.** The prompt
requires exactly 1,000 non-zero genes, and `top_genes` keeps only genes with
expression strictly above zero. Of the A549 vehicle cells scanned, 66 were
rejected as too sparse and 20 kept -- so baseline states are biased toward
high-depth cells rather than being a random sample. This is forced by the prompt
format, not a choice, but it means the "control state" the model is shown is not
the average control state.

**TP53 confounds the genotype contrast.** TP53 is wild-type in A549 and mutated
in every G12C lung line in Tahoe's panel, so an adagrasib-only difference between
the lines could be a TP53 effect rather than a KRAS-allele effect. Trametinib is
the control that distinguishes them: acting at MEK, downstream of KRAS, it should
affect both lines regardless of allele.

**The screen is KRAS-driven LUAD, not LUAD.** Tahoe contains no EGFR-mutant lung
adenocarcinoma line, so the osimertinib-style contrast is unavailable and the
hits are specific to a KRAS-driven context.

**Signature reversal generates hypotheses, not drugs.** A transcriptional readout
says nothing about PK, toxicity, tissue distribution or achievable dose -- which
is why the Cmax gate exists, and it only rules candidates out.

**Retrospective validation is biased toward well-studied drugs**, which are also
the ones most likely to appear in the training corpora.

**Cell lines in a dish are not tumours.** Everything CellGemma learned about
small molecules came from cancer lines; applying it to a TCGA tumour signature is
extrapolation however it is dressed up.

## Pipeline validation

![Selectivity separates a real hit from a cell-killer](docs/selectivity_validation.svg)

```
python tests/test_pipeline.py          # scoring assertions
python tests/test_agent.py             # agent graph assertions
python tests/test_chem.py              # compound identity assertions
python scripts/make_validation_figure.py   # regenerates the figure above
```

Three synthetic compounds are constructed with known ground truth and pushed
through the real scoring code:

| Compound | Built to | Connectivity | Selectivity |
|---|---|---|---|
| True reverser | oppose the LUAD signature only | **-1.95** | **+1.16** |
| Noise | random ranking | -0.09 | +0.04 |
| Generic cytotoxic | oppose LUAD *and* the panel | -0.23 | **-1.15** |

The third row is the point. By raw connectivity the cytotoxic looks like a hit,
and in a real oncology screen compounds like it dominate the top of the list --
chemotherapy, HDAC inhibitors, proteasome inhibitors, all already known and none
of them repurposing. Selectivity sends it negative while the true reverser stays
positive. The noise compound also shows the widest spread across draws, which is
the reproducibility check doing its job.

**What this does and does not show.** It demonstrates that the scoring and
selectivity pipeline behaves correctly on data whose right answer is known by
construction. It is **not** evidence about CellGemma's predictions, and it is not
a biological result. The model's accuracy is a separate question, measured in
Part 1 against Tahoe ground truth. The value of this check is that it runs
anywhere, in seconds, with no GPU and no data, so a failure in the scoring layer
can never be mistaken for a finding about the model.
