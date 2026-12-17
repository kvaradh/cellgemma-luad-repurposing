# Why loratadine came back STRONG once and PLAUSIBLE once

Both rehearsal runs, 16 December 2026. Same candidate, same cache, same model.

## It was not the evidence

Both runs finished with the **identical three verified citations**, with no paper in
one and not the other:

    PMID 42125848, PMID 42977840, PMID 39886963

## It was not the assessor disagreeing on one look either

Both runs assessed the same way for as long as they ran in parallel:

| round | run 1 | run 2 |
|---|---|---|
| 1 | assess **PLAUSIBLE** → critique NEEDS_EVIDENCE | assess **PLAUSIBLE** → critique NEEDS_EVIDENCE |
| 2 | assess **STRONG** → critique **SUPPORTED** → stop | assess **STRONG** → critique **NEEDS_EVIDENCE** → continue |
| 3 | n/a | assess **PLAUSIBLE** → critique SUPPORTED → stop |

## It was the stopping rule

The divergence is a single node: **the critic**. Run 1's critic accepted STRONG
and ended the loop. Run 2's critic rejected the same STRONG verdict, on the same
three citations, and demanded another round.

That third round retrieved 6 new records and **every one failed verification**,
so the evidence going into the final assessment was unchanged. The assessor then
called PLAUSIBLE what it had called STRONG one round earlier, **on an identical
citation set**.

So the verdict was decided by *when the critic happened to stop*, not by what the
search found. The assessor's own label oscillated PLAUSIBLE → STRONG →
PLAUSIBLE across rounds while the evidence stood still.

## Which verdict was better supported?

**PLAUSIBLE**, and run 2 reached it having seen no more than run 1 did.

Both caveats describe a purely preclinical case. Run 2's is the sharper reading:
it notices that the only clinical citation uses loratadine **as supportive care
for EGFR-inhibitor urticaria, not as an antitumour agent**, a distinction run 1
did not draw. For a drug whose LUAD effect is explicitly off-target and may need
doses unreachable at antihistamine dosing, STRONG overstates it.

## Revision: loratadine is unstable at more than one level

Measured after this trace was written. In the full 54-drug judge-variance run --
evidence held byte-identical, the same prompt sent three times -- **loratadine is
one of only five drugs whose label moved**, coming back STRONG, PLAUSIBLE,
PLAUSIBLE on an unchanged dossier. So the judge is *not* ruled out for this
compound. What follows below is still right about what separated these two
particular runs, which was the critic; it is not a demonstration that the
assessment step is stable for loratadine, because it is not. Loratadine is a
thin-evidence borderline compound (3 verified citations, a mid-scale label, no
real lung indication) that is unstable in more than one way, which is probably
why it was the case that surfaced at all. See `judge_variance.md`.

## What this says about knowing when to stop

The loop has **no principled stopping rule**. It stops when a nondeterministic
critic says SUPPORTED, bounded only by MAX_ROUNDS = 3.

One honest caveat: run 2 stopped at exactly round 3, where the critic agreed
*and* the cap was reached, so this trace cannot tell which of the two ended it.

The practical consequence is that extra rounds are not free and not reliably
useful. Here round 3 cost a retrieval and an LLM call, added zero evidence, and
changed the reported label. That is the same conclusion the arm comparison
reached from the other direction, since the loop costs 2.44x the retrieval of a
single pass and scores 0.903 against 0.933, but this trace shows the mechanism
rather than just the totals.

**For the write-up:** report the citations as the finding and the verdict as an
annotation, which is what the dossier already does. A four-level label on top of
a nondeterministic stopping rule is not reproducible, and a grader who reruns it
will see that.
