# The method in detail

What each component does, where it runs, and what is known to be wrong with it.
The evidence behind every measured claim is in [results.md](results.md), so this
file quotes a number only where the design cannot be read without it.

### Two parts, in this order

Part 1 is a benchmark. Tahoe-100M, a published single-cell atlas of drug-treated
cancer lines, holds measured post-perturbation expression in A549, the lung
adenocarcinoma line used throughout, so predictions are checkable against ground
truth in the same line. They cannot be split seen against unseen, since having a
measured Tahoe profile is what puts a compound in the fine-tuning mix, so the
benchmark is a floor and not evidence of generalisation. Part 2 is the screen: the same model over 2,201 approved
compounds, scored against a lung adenocarcinoma signature, with a diversified
candidate set selected from whatever can be scored.

### The discovery library

Source is ChEMBL with `max_phase=4` and `molecule_type == "Small molecule"`,
fetched on 2026-12-15 by `scripts/02a_fetch_approved.py`; proteins and
oligonucleotides are excluded, since CellGemma takes a SMILES string as its only
description of a compound.

| Step | Compounds |
|---|---:|
| ChEMBL approved small molecules | 3,311 |
| **Unique after desalting and InChIKey dedup** | **2,201** |
| Duplicate records collapsed | 1,110 |
| ...of which the raw SMILES differed | 968 |

A third of the raw library was duplicates, so keying on name or on a raw string
would have let one drug enter three times as an apparent reproducible hit. Every
SMILES goes through one RDKit path whatever its source (largest fragment, uncharge,
normalise) and compounds are keyed on the InChIKey of the desalted parent, though
the benchmark arm prompts with the source's own SMILES, since canonicalising would
change the input compared against Tahoe's measurements.

How much of the library is new to the model is measured against the LINCS L1000
compound set, 28,574 SMILES from the LINCS 2020 `compoundinfo` table.

| Class | Meaning | Compounds | Share |
|---|---|---:|---:|
| `seen` | exact InChIKey is in a fine-tuning set | 1,171 | 53.2% |
| `near_seen` | skeleton matches, stereochemistry or protonation differs | 224 | 10.2% |
| `unseen` | skeleton absent from every fine-tuning set | **806** | **36.6%** |

`near_seen` exists because an enantiomer of a training compound is not honestly
unseen chemistry; without it, 63% of the library would read as unseen. SciPlex 3
and EmeraldBay are in the fine-tuning mix and not yet
subtracted, so 806 is an upper bound, worded "unseen by LINCS and Tahoe". The
thirteen fine-tuning sets are read from the weights by `chem.decoder_sets()`, and
`tisch`, patient cohorts treated with real therapies including bortezomib, was the
one nearly missed.

### The signature and the prompt

The disease signature is a paired differential-expression contrast over 58
TCGA-LUAD patients with both tumour and adjacent-normal tissue
(`scripts/06_build_signature.py`), cut to its 300 strongest genes.

The prompt schema is fixed and order-sensitive, and the preamble is loaded
verbatim from `assets/preamble.txt`, since rewording it degrades every generation
silently. It gives the drug name, SMILES and concentration, then a `Source:` block
holding the top 1,000 expressed genes of one real A549 vehicle cell in rank order,
a `Mean Global prediction:` block, and an empty `Target:` line for the model to
fill.

That `Source:` block forces the control-cell selection: it requires exactly 1,000
non-zero genes and `top_genes` keeps only genes expressed strictly above zero, so of
the 86 A549 vehicle cells scanned, 66 were rejected as too sparse and 20 kept
(`scripts/01_build_control_cells.py`). Every compound is predicted at 10 control
cells times 3 samples, so 30 draws, at 0.5 micromolar, the only sensible dose since
Tahoe profiled 0.05, 0.5 and 5 micromolar. Generation is stochastic at temperature
0.7, so the draws carry cell and sampling variance and the hit criteria test a
median and an interquartile range.

### Scoring, which is deliberately not an LLM

The filters carrying the most weight are arithmetic, kept out of the agent layer
because a filter computable from the screen's own output needs no model. `scoring.connectivity` measures how strongly a predicted response opposes
the signature; `scoring.selectivity` scores it against other tumour signatures,
since anything reversing all of them is a generic cytotoxic, though here it covers
too few compounds to do that job, see [Selectivity is missing for most of the
screen](#selectivity-is-missing-for-most-of-the-screen); and
`scoring.dose_is_feasible` is the clinical gate, a hit at 10 micromolar for a drug
whose human Cmax is 50 nanomolar being no hit.

An unscorable compound is never a zero. The signature is 300 genes and a
generation names a few hundred to a few thousand of about 17,800, so expected
overlap is about six genes: `connectivity()` returns `NaN` below
`MIN_SIGNATURE_OVERLAP`, `04_score.py` drops those compounds from the ranking and
`select()` rejects them with a stated reason, where scoring them as 0.0 parked
adagrasib and bortezomib mid-table at exactly `+0.000`. Only 905 of the 2,201
screened compounds are rankable, so most approved drugs do not perturb a
solid-tumour signature enough to be scored against it. Restricting the signature to
genes A549 expresses is not the repair it looks like, since 86% of a typical
output's genes are absent from its own prompt anyway.

### So how are candidates picked instead?

The ranking statistic the screen was designed around was measured against real
experiments and found to be at chance ([results.md](results.md)), so sorting the
library by reversal score survives as a reported baseline and chooses nothing. The
shortlist is a diversified candidate set from `cellgemma_screen/selection.py` and
`scripts/22_select_candidates.py`: a round robin across mechanism-of-action
classes, where pass one takes the best candidate of every class and pass two the
second-best; at most one compound per chemical scaffold (InChIKey block 1), which
stops salts and analogues filling the panel; rejection with a stated reason for
compounds whose predicted response is mostly the generic stress programme; and a
priority score over four inputs, weighted coherence 0.40, genotype consistency 0.25,
stability 0.20 and connectivity 0.15, with `select()` raising above
`CONNECTIVITY_WEIGHT_CAP = 0.25`, so any weighting that makes the reversal score the
sort key fails with an error naming that result. Coherence asks whether the
predicted response looks like the compound's curated target pathway, a weak proxy
since a drug need not move its target's transcript. The scaffold rule excluded
nothing in these runs: the annotation table gave a mechanism for 35 of the 36
picks and a structure for none of them, so the key fell back to the drug name,
every compound counted as its own scaffold, and the mechanism-class rule shaped
the shortlist on its own.

Two of those four inputs decided nothing in the submitted run: coherence was
silently 0.0 everywhere, and `genotype_delta` was empty because `freeze.sh` passes
no `--genotype`. `sign_consistency` is never written either and reads `1.0`, so
stability is draw-to-draw spread alone, the ordering came from stability and
connectivity inside hard diversity constraints, and connectivity was 43% of the
weight that varied.

The head of a predicted response is not compound-specific either, two unrelated
candidates sharing 42% of their consensus top-50 upward genes, mostly ribosomal
and translation machinery, and connectivity is computed over exactly those heads.
Connectivity enters as `-connectivity`, so only a minority of the shortlist
opposes the signature at all, and nobody should read it as a set of predicted
reversers. When the score cannot say which compound is best, spending the slots on
different hypotheses costs nothing, since all 2,201 compounds are predicted
anyway.

### The genotype control

A549 is KRAS G12S. The G12C comparison lines were chosen by counting vehicle cells
in Tahoe, since the field-standard NCI-H358 and Calu-1 are absent from the atlas
and NCI-H2122 has 12 usable cells, leaving NCI-H1792 (heterozygous) and NCI-H2030
(homozygous). Adagrasib binds the G12C cysteine covalently and does nothing to
G12S, while trametinib acts on MEK downstream of KRAS, so adagrasib should separate
the lines and trametinib hit all three, making trametinib the control that turns a
correlation into a drug-by-genotype interaction. The predicted and measured counts
are in [results.md](results.md). Both compounds and all three lines are in Tahoe, so this
is recall of fine-tuning data, and it is one compound per arm, so the exact
multiples are indicative.

### The evidence agent

![Evidence agent architecture](agent_architecture.svg)

An LLM will write a convincing lung-cancer mechanism for almost any molecule, so a
rationale is not evidence. The agent turns the top of the ranking into cited,
checkable assessments, and the deliverable is a dossier of what was found per
candidate, the verdict beside it as an annotation. This layer is a graph and the
screen is not, every prediction being precomputed while a query cannot be.

In `cellgemma_screen/agent.py` the loop plans a query, retrieves, verifies,
assesses, critiques and routes, with a chair step that runs once at the end and
writes only the final verdict. Round 1's query is a fixed template, `"<drug>" AND
("lung adenocarcinoma" OR NSCLC OR "lung cancer")`, so every drug enters on
identical terms; later rounds are written by the model from the queries tried, the
verdict and the critique, and search the drug's target or pathway. `verify` re-fetches every citation and keeps a record only if its title or
abstract names the drug or its target together with lung biology, before the
assessing model sees it; the rest are stripped and counted. `critique` replies
`SUPPORTED` or `NEEDS_EVIDENCE`, `needs_more = "NEEDS_EVIDENCE" in text and round
< MAX_ROUNDS` routes the graph back to `plan_query`, and `MAX_ROUNDS = 3` is a
hard cap.

So the stopping rule is the model saying it has enough, with that cap behind it,
and it behaves accordingly: 34 of the 54 evaluation drugs hit the cap instead of
stopping on their own, at a mean of 2.44 rounds, while verified citations gained
per round fall from 2.48 to 0.30 to 0.15. The reason is structural: the planner is
told to drop the drug name and search the target, `verify_citation` insists on the
drug name unless a target is supplied, and `run_arms` passes no target list, so
that branch is dead in the evaluation and the cap is not the binding constraint
([`cap-sweep-design.md`](cap-sweep-design.md) has the diagnosis). Targets stay off
by default, because a paper about the target is not a paper about the drug.

#### How the agent is evaluated

The panel is fixed and external. `assets/evidence_panel.csv` holds 24 drugs with
an approved NSCLC indication, each with its basis recorded, against two decoy
strata of 15: other-cancer decoys, approved oncology with no NSCLC indication such
as imatinib and venetoclax, and non-oncology decoys such as metformin and
loratadine. A random pool would test only whether the agent recognises an oncology
drug, so positives against other-cancer is the comparison that means something, and
the label never enters a prompt. `--arm both` also runs
`run_single_pass`, which retrieves once and assesses once with no loop, both arms
sharing retrieval, prompt and judge.

| | single pass | graph loop |
|---|---:|---:|
| AUROC, decoys pooled | 0.933 | 0.903 |
| vs other-cancer, the real test | 0.908 | 0.897 |
| vs non-oncology | 0.958 | 0.908 |
| retrieval rounds per drug | 1.00 | 2.44 |
| hallucinated citations | 0 / 54 | 0 / 54 |

The loop costs 2.4 times as much and is the worse classifier. The shortlist pass
uses it anyway, on reasoning and not on measurement: the evaluation measures
classification, where extra searching hurts because thin evidence is usually the
right answer, while the shortlist measures recall, where every avenue has to be
tried before a compound is set aside.

Two deductions belong beside the 0.933: ten of the thirty decoys never reach the
model, so over the 44 drugs actually judged AUROC is 0.900 pooled and 0.863 against
other-cancer, and the strata label approved indications and not literature, which
caps any AUROC here.

The verdict label moves between runs, so the judge's share was isolated by
gathering each drug's evidence once and sending the identical prompt three times
(`scripts/28_judge_variance.py`): of the 36 drugs that reached the model, 31 gave
the same verdict all three times, 86%, the five movers moving by one notch. One
methods warning outweighs every figure here. With three drugs lost to an outage the
graph arm looked better on the hard stratum, and retrying them reversed it, so both
arms are reported over all 54 drugs.

### Where each step runs

CoreHPC proxies all egress through an allowlist and `api.anthropic.com` fails at
CONNECT, so nothing that calls Claude can run on the cluster.

| Step | Where | Why |
|---|---|---|
| `03_run_screen.py` | cluster compute node | needs the GPU |
| `01` / `02` / `06` | cluster login node | needs ordinary internet |
| `04_score.py`, `07`, `08` | anywhere | pure CPU, no network |
| `05_evidence.py`, `09_model_check.py` | off-cluster | need `api.anthropic.com` |

`results/hits.csv` is small, so the usual flow is to screen on the cluster and run
the agent locally.

### Compute budget

Generation is sequence-bound and not compute-bound, since CellGemma ranks about
2,000 genes every time, so throughput scales almost linearly with batch size, batch
16 is the default, and the ceiling of 8 concurrent GPUs binds, at about 12.6
seconds per generation per GPU.

| Arm | Generations | Wall-h on 8 GPUs |
|---|---:|---:|
| Discovery screen: 2,201 compounds x 30 draws, A549 | 66,030 | 29.0 |
| Benchmark: 376 Tier A compounds x 30 draws | 11,280 | 5.0 |
| Genotype control: 60 compounds x 2 lines x 30 draws | 3,600 | 1.6 |
| **Total** | **80,910** | **35.6** |

The original plan of 15,000 compounds was about 14 days against a budget near 48
hours, so the cut is a smaller library and not a shallower one. The library order
is shuffled under a recorded seed with shards strided, so any subset of finished
shards is a uniform sample and the screen is safe to leave unfinished.

### Layout

`README.md` is the landing page and `docs/method.md` is this file. In `docs/`,
[`results.md`](results.md) holds the evidence for every result,
[`cap-sweep-design.md`](cap-sweep-design.md) why more agent rounds would not have
helped, [`running.md`](running.md) every command by tier,
[`engineering_notes.md`](engineering_notes.md) the general lessons and
[`licences.md`](licences.md) each data source against its own terms; every
`docs/*.svg` is script-generated and [`archive/lab-notebook.md`](archive/lab-notebook.md)
is the lab notebook, wrong
earlier versions kept and marked. `RESULTS.md` is generated from the run cache by
`08_manifest.py` and not committed, so notes filed under that name are overwritten
without a word.

| Module in `cellgemma_screen/` | What it does | Needs |
|---|---|---|
| `prompts.py` | prompt construction and output parsing | |
| `inference.py` | batched generation, checkpointed per compound | GPU |
| `scoring.py` | connectivity, selectivity, dose gate | |
| `selection.py` | the candidate set, not a top-N | |
| `chem.py` | canonicalisation, InChIKey identity | rdkit |
| `agent.py` | evidence agent plus single-pass baseline | API key |
| `evidence.py` | retrieval and citation verification | network |
| `l1000.py` | L1000 Level 5 access, classical baseline | network |
| `compare.py` | agreement, hit-overlap, coverage metrics | |

`scripts/` builds the inputs (`00` to `02`, `06`, `10`), runs and scores the screen
(`03`, `04`, `22`, `05`, `freeze.sh`, `08`) and measures whether any of it means
anything (`11` to `21`, `25` to `32`); the numbers are rough stage labels and the
run order is the tiers in [running.md](running.md). Analysis scripts are committed
as the exact versions that produced the committed tables, and
`21_retrieval_ceiling.py` computes the wrong ceiling on purpose, since Tahoe
pools cell lines into shared wells, so it carries that warning in its header while
`22b_replicate_ceiling.py` is the honest version. The suites in `tests/` are all
CPU, with no network and no API key, `tests/test_selection.py` among them.

### Limitations, stated up front

The control cells are the deepest-sequenced fraction of the pool, forced by the
prompt's demand for exactly 1,000 non-zero genes, so the control state the model
is shown is not the average control state.

TP53 confounds the genotype contrast, being wild-type in A549 and mutated in every
G12C lung line in Tahoe's panel, so an adagrasib-only difference could be a TP53
effect, and no line in the atlas would let the project do better.

The screen is KRAS-driven LUAD and not LUAD, Tahoe holding no EGFR-mutant lung
adenocarcinoma line.

Signature reversal generates hypotheses and not drugs, since a transcriptional
readout says nothing about pharmacokinetics, toxicity or dose, so the Cmax gate can
only rule a candidate out.

Retrospective validation favours well-studied drugs, which are also the ones most
likely to sit in the training corpora, and every target-driven step can only look
where the curated annotation points.

Cell lines in a dish are not tumours: everything CellGemma learned came from cancer
lines, so applying it to a TCGA tumour signature is extrapolation however it is
dressed up.

Neither comparator is independent of the model, since Tahoe-100M and LINCS L1000
are both in the fine-tuning mix, so every measured accuracy figure here is
measured against data the model was trained on.

How much evidence a compound appears to have depends on which literature index
was searched. Over 33 identical queries Europe PMC and PubMed share 41 of the
identifiers they return, and verification keeps 79 of Europe PMC's 264 records
against 224 of PubMed's 253, so the count of candidates with nothing behind them
is partly a property of the retrieval path.

### Selectivity is missing for most of the screen

Only 52 of the 418 rankable compounds of the submitted run, 12%, have a
selectivity value at all, both positive controls among the blanks, so the sanity
check is available and its answer is that it cannot be performed. The cause is an
inconsistency between the scorer's two arms and not a threshold: the target
arm summarises draws with `aggregate()`, which drops non-finite draws, while the
panel arm takes a raw mean, which propagates one, and with 30 draws against 5
panel signatures that is 150 chances per compound to lose the number. All 52
survivors have `n_scored = 30`, so they are the compounds whose predictions name
enough signature genes in every draw, the same response-magnitude confound measured
in [results.md](results.md), and no selectivity number here is reported as a
property of the screen. `selectivity` is still the sort key for `hits.csv` whenever
a panel is passed, leaving that table ordered by a column missing for 88% of its
rows, which `04_score.py` warns about, while candidate selection does not read the
column, so the selected candidates are unaffected. The fix is deliberately not
applied, because it would reorder every hits table this project has produced to
improve a column nothing downstream reads.