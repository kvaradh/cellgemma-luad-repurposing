# Would more rounds help? No, the verifier was the limit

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

## The sweep itself was not run

Experiment B, sweeping the cap at 3, 6 and 10 rounds over a subset of the panel,
was designed and deliberately left unrun. Experiment A had already shown the cap
is not what limits the loop, so a sweep would have measured a loop discarding
most of what it retrieved, at roughly $0.08 a round, which is about $25 for a
16-drug version across the three caps and some 3.5 to 4 hours serially. Two
stopping-rule variants belong in that run whenever it happens: stop after one or
two consecutive rounds adding no verified citation, and stop when a round returns
no new records at all, which 18% of rounds already qualify for and which costs one
retrieval in place of a retrieval plus two model calls.

The verifier problem this page identified was the one taken up instead, and the
executed work is in
[`../experiments/model_verifier/`](../experiments/model_verifier/).
