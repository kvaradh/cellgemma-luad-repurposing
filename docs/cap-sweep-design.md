# Would more rounds help? Experiment A says fix the verifier first

The loop's round cap is `MAX_ROUNDS = 3`. That number was chosen, not measured.
The obvious experiment is to sweep it -- 3, 6, 10 rounds on hard candidates --
and see whether the evidence improves. This file is the design for that sweep
and the argument for doing one free thing before it.

## The question behind the question

A repurposing candidate is, by construction, under-studied. "It appears in the
literature" is not the test; whether the mechanism holds up *in this biology* is.
That takes more than two or three looks, which is the honest reason to suspect
the cap is too low.

## Why the cap is probably not what is limiting it

Measured on the 54-drug evaluation (`scripts/26_rounds_summary.py`):

* Round 2 abandons the drug name in **42 of 44** queries and searches the
  molecular target or pathway instead, exactly as instructed.
* `verify_citation` keeps a record only if the title or abstract mentions the
  drug **or its target** -- and `run_arms` calls the agent as `fn(llm, r.drug)`
  with **no target list**, because the panel CSV has no target column. So the
  "or its target" branch is dead in every run so far.
* Consequently a target-level paper is rejected unless it happens to name the
  drug, and the verified-citation yield per extra round is **0.30** at round 2
  and **0.15** at round 3, against 2.48 at round 1.

Raising the cap under those conditions buys more searches whose results cannot
pass verification. **The planner and the verifier are working against each
other, and that is the thing to fix before spending anything on rounds.**

## Experiment A -- RUN, 16 December. Result first

**97 verified citations become 171 when the target is supplied, and round 2
goes from 8 to 52.** Per round, verified citations drug-name-only against
with-target: round 1 81 -> 103, round 2 **8 -> 52**, round 3 8 -> 16. The Hub
has curated targets for 48 of the 54 panel drugs. So the rounds that currently
return almost nothing return six and a half times as much once the verifier is
allowed to keep what the planner was told to look for. Reproduce with
`python3 scripts/27_target_verification.py --offline`; output in
`results/target_verification.json`.

Caveats, all three stated in the README beside the table: the rounds 2-3 figures
are a **lower bound** (the trace truncated queries to 70 characters, so later
queries were replayed as repaired prefixes, and Europe PMC answered 503 for part
of the run, leaving 81 of 132 queries covered); gene-symbol matching is on word
boundaries and case-sensitive for short symbols, because a substring test
rescues "MET" from *metastasis* and inflated the first version of this result by
about a tenth; and **a paper about the target is not a paper about the drug**,
which is the interpretive cost of the change rather than a measurement problem.

**Open question, from a rehearsal that could not be finished.** A direct check
of the ideal case -- papers retrieved for a target symbol in lung
adenocarcinoma, verified with and without the target -- rescued nothing, and
Europe PMC began returning 503 on every query before the diagnosis could be
completed. Three things are known about it. The replay's matching is the shipped
rule, not a looser one: `27_target_verification.py` imports
`evidence.target_in_text`, and re-running it after that change reproduces 97 and
171 exactly, so the committed number and the committed rule agree. Itraconazole,
one of the compounds checked, has **no curated target in the Hub at all** (its
annotation is "cytochrome P450 inhibitor" with an empty target field), so its
target branch could never fire. And **8% of cached records have an empty
abstract**, where `verify_citation` is left judging a title alone -- a title
rarely carries both a gene symbol and a lung term, so those records fail both
tests for a reason that is about metadata rather than content. Re-fetching when
the abstract is empty would fix that, and it is not done here because it is the
verifier's core path. The rescued-zero check needs repeating when the service
recovers.

**What this means for the sweep.** The cap is not the binding constraint, and a
sweep run before the verifier is fixed would measure a loop that discards most
of what it finds. Fix the verification first, then sweep.

## Experiment A -- the design, as it was written

Replaying a Europe PMC query costs nothing: the API is open, no key, 10 req/s.
So the retrieval half of the loop can be re-measured offline.

1. Replay every logged query from the evaluation.
2. Verify each returned record twice: once as the code does today (drug name
   only) and once with the drug's target supplied.
3. Report the difference in verified citations per round.

That bounds, for nothing, how much evidence extra rounds could *possibly*
convert. If the drug-or-target verification roughly doubles the yield of rounds
2 and 3, the cap sweep is worth running and should be run with the verifier
fixed. If it barely moves, the loop is retrieval-limited rather than
verification-limited and the sweep is the right next experiment after all.

**One blocker, now removed.** The trace truncates each query to 70 characters
for readability, so the logged runs cannot be replayed exactly past round 1
(round 1 is a fixed template and *can* be reconstructed). Each row now carries
the full `queries` list, so the next run is replayable. Until then Experiment A
can be run exactly on round 1 and on reconstructed round-2 queries only.

## Experiment B -- the cap sweep itself

**Drugs.** Not the whole panel. Two candidate subsets, both read off the
committed record:

* **16 drugs** that hit the cap and ended `INSUFFICIENT_EVIDENCE` -- sunitinib,
  azacitidine, docetaxel, metformin, imatinib, abiraterone, enzalutamide,
  vemurafenib, lenalidomide, propranolol, fluvoxamine, levothyroxine,
  lisinopril, amlodipine, warfarin, furosemide. The sharpest test: the loop ran
  out of rounds with nothing it would assert.
* **30 drugs** if the 14 that hit the cap with the critic still saying
  `NEEDS_EVIDENCE` are added -- venetoclax, olaparib, atorvastatin, sorafenib
  and so on, where a verdict exists but the critic was overruled by the cap.

Start with the 16. Adding drugs that stopped at round 1 would spend money
confirming that they still stop at round 1.

**Caps.** 3 (the current value, as the control), 6, and 10.

**Outcome measure.** *Not* the verdict label. The label has measured run-to-run
variance of one notch on identical evidence
([`loratadine_trace.md`](loratadine_trace.md)), so a sweep scored on labels
would mostly measure that noise. The measure is **verified citations gained per
round**, with two supporting series: the fraction of rounds returning no new
records, and the rejected-citation count. Those are deterministic given the
retrieved set and the verifier, so they can be compared across arms honestly.
A label change is recorded as an observation, never as the outcome.

**Stopping-rule variants worth testing in the same run**, since the extra rounds
are being paid for anyway:

* stop after *k* consecutive rounds that add no verified citation (k = 1, 2);
* stop when a round returns no new records at all -- 18% of rounds qualify, and
  this costs one retrieval rather than a retrieval plus two model calls.

**Cost and wall time.** A round is three model calls (query, assess, critique),
roughly 8K input and 1.5K output tokens on `claude-opus-5` at $5/$25 per MTok,
so about **$0.08 a round**. The 16-drug version across the three caps is
16 x (3 + 6 + 10) = **304 rounds, about $25**; the 30-drug version is 570 rounds
and about **$46**. At the measured 40-50 s a round that is **3.5-4 hours
serial** for the smaller set, or roughly an hour at four-way concurrency, which
Europe PMC's 10 req/s comfortably allows. Both figures are estimates from the
measured per-candidate timing, not from a billing record.

**Can it run tonight?** Yes, and it does not touch the morning's critical path:
it needs only a laptop with the API key, reads nothing the submission writes,
and writes to its own output directory. But it should not run *before* the
shortlist evidence pass, which is the deliverable and needs the same laptop and
the same hour.

## Recommendation

Run Experiment A, which is free. Only then decide on B. Running B first would
cost around $25 to measure a loop whose adaptive step is being thrown away by its own
verifier, and the result would be a number nobody should quote.
