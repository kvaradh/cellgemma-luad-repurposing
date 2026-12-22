# Stage 2 and the abstract-length probe

Both measured the same way as stage 1: two independent draws of every arm, and a
verdict counted as moved only where it is stable across both draws in both
conditions being compared. Arm A disagrees with itself on 2 to 5 of 36 compounds
depending on the condition, so a handful of moving verdicts is not on its own
evidence of anything.

## Stage 2: one extra planned query per compound

The planner was given each compound, its mechanism, its curated target and the
queries already run, and asked for one more covering ground they miss. It
returned a usable query for all 36 compounds, so no template fallback was used.
Retrieval went to the same index at the same page size as the 20 December run,
into a separate cache; the frozen cache stage 1 depends on was never written to.

That added 271 records. Of those the model judges 70 supporting, 29 opposing and 172 irrelevant. But only 8 of the supporting records are about the
compounds themselves; the rest are class-level or target-level.

Record counts across all 36 compounds:

  A keyword       175 ->  186
  B compound      101 ->  109
  C plus class    161 ->  231

Verdict movement:

  B compound only: 35/36 stable, 0 moved (0 up, 0 down)
  C plus class   : 33/36 stable, 4 moved (3 up, 1 down)

The answer is that one extra query bought essentially nothing. In the
compound-only arm not a single verdict moved, even though the arm gained 8
records. In the class-level arm 4 moved, against a noise floor of 3 compounds
that disagree with themselves, so that is at best marginal.

This is a negative result and it should be reported as one. It does NOT show
that retrieval is unimportant: it shows that one additional keyword query, of
the kind the existing planner writes, does not change conclusions. A different
retrieval mode, such as embedding search with reranking, is untested here and is
where the remaining coverage would have to come from.

## How much of each abstract the verdict step reads

The relevance judge reads whole abstracts. The assessing step reads the first
600 characters of each one, which is a parameter in the prompt builder rather
than any limit of the model. Across the retrieved corpus the median abstract is
1703 characters, so the cap removes roughly two thirds of the average abstract,
and the part it removes is the end, which is usually where results are stated.

Raising the cap is a single-variable change on identical records, so it can be
measured cleanly. The local prompt builder is checked by string equality against
the committed one at 600 characters before any call, so the only difference
between the two conditions is how much abstract is in the prompt.

Noise floor at full abstracts:

  A keyword       32/36 identical across draws
  B compound only 36/36 identical across draws
  C plus class    36/36 identical across draws

Movement from 600 characters to the full abstract:

  A keyword       31/36 stable, 2 moved (2 up, 0 down)
  B compound only 35/36 stable, 6 moved (6 up, 0 down)
  C plus class    33/36 stable, 7 moved (7 up, 0 down)

In the compound-only arm all six moves are upward and none is downward, on
record sets that did not change at all. The direction is the informative part: a
random effect would move verdicts both ways, so this is the assessing step
recognising support it previously could not see. The compounds and their moves:

  ALPELISIB        PLAUSIBLE             -> STRONG                (7 records, unchanged)
  AMLEXANOX        PLAUSIBLE             -> STRONG                (4 records, unchanged)
  BELINOSTAT       PLAUSIBLE             -> STRONG                (5 records, unchanged)
  BENZBROMARONE    INSUFFICIENT_EVIDENCE -> WEAK                  (2 records, unchanged)
  CAPECITABINE     INSUFFICIENT_EVIDENCE -> WEAK                  (2 records, unchanged)
  FLUNISOLIDE      INSUFFICIENT_EVIDENCE -> WEAK                  (1 records, unchanged)

How this compares with the verifier change needs care, and an earlier draft of
this file got it wrong. Measured at the SAME abstract length, so that only one
thing differs, the verifier change (arm A to arm B at full abstracts) moves 5
verdicts, 2 up and 3 down, against 6 for the abstract length. Those are the same
size. The claim that abstract length is the largest effect measured is not
supported and has been removed.

What is distinctive about the abstract-length effect is its direction, not its
size: 6 of 6 upward with none downward, where the verifier change moves verdicts
both ways. A uniform direction means the effect is systematic rather than noise.
It does not mean the longer-abstract verdicts are the correct ones, which
nothing here establishes; it means the assessing step was responding to material
it had not previously been shown.

Both effects are far larger than the extra query, which moved nothing in the
headline arm.
