# Replacing the keyword relevance rule with a model judgement

The committed agent verifies a retrieved paper by checking that its title or
abstract names the drug, or the drug's curated target, and names a lung term.
That rule decides what the assessing step is allowed to read, so the model only
ever judges what the rule passed. This directory asks what changes if a model
judges relevance instead, one record at a time, and it holds the records, the
judgements and the reruns behind every figure the README quotes from it.

Four reports, in the order they were produced:

| File | What it covers |
|---|---|
| `STAGE1_RESULTS.md` | the three arms, the noise floor measured before anything is attributed, and what replacing the relevance test alone does to the verdicts |
| `STAGE2_RESULTS.md` | one extra planned query per compound, a clean negative, and how much of each abstract the assessing step reads |
| `VETO_RESULT.md` | letting the literature remove a candidate from the shortlist, and the retrieval-depth confound that invalidated the first answer |
| `RELEVANCE_VS_DESIGN.md` | records that grade as strong evidence by study design while not bearing on the question, and two judgements of the same paper that disagree |

## How the comparison is kept fair

Every arm judges the same 507 records. They were replayed from the delivered
run's own retrieval cache, `cache_frozen.json`, with the network closed, and the
replay was checked by matching PubMed identifiers against the delivered run for
all 36 compounds rather than by counting them. All arms then go through the same
committed prompt and parser on the same model. The only thing that differs is
which records enter the prompt.

Each judgement returns a stance, whether the record is about the compound itself
or only about its class or target, a one-sentence reason, and a span the model
has to copy out of the abstract, which is checked to be a real substring. That
span check is the guard against judging from memory of a paper rather than from
the text in front of it.

## The files

`judge.py` holds the rubric and the span check. `replay.py` rebuilds the frozen
record set. `run_full.py` judges every record, `run_stage2.py` plans and
retrieves one extra query per compound, and `run_assess.py` and `run_assess2.py`
re-run the assessing step on each arm's kept records. `veto.py`,
`equal_depth.py`, `symmetric_veto.py` and `sweep_veto.py` are the selection
experiment and its corrections. `out/` holds the judgements, the repeat draws
that establish the noise floor, the per-arm assessments and the veto tables.

`cache_frozen.json` and `cache_stage2.json` are the retrieved records, committed
so the judging can be repeated without going back to the literature index.

## What is still unmeasured, and it is the important one

Whether the judgements are correct. Everything here is self-consistency: the
judge agrees with itself on 96% of records, measured on a sample stratified
across stance and basis, and the arms differ by more than the noise floor. No
human label has been scored against, so nothing here says the judgements are
right, only that they are stable. A blind sheet of 76 records across four
compounds was prepared for that and is not committed, because it carries the
model's answers in a separate key and is only useful to someone who fills it in
without seeing them.
