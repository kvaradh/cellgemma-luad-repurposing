# Stage 1 result: replacing the keyword verifier with a model judgement

## What was held fixed

All three arms judge the same 507 retrieved records, replayed from a frozen
cache with the network closed off. The replay was verified by matching PubMed
IDs against the 20 December run rather than by counting them, for all 36
compounds. All three then go through the committed `evidence_prompt` and
`parse_verdict` on the same model in the same session. The only thing that
differs between arms is which records enter the prompt.

## The arms

A, keyword. The committed rule: the title or abstract names the drug and names
a lung term. This is the rule every delivered result was produced with.

B, model, compound only. Records the model judges to support the hypothesis AND
to be about the compound itself. B differs from A in the relevance test alone,
and its prompts carry no extra notes, so the template is identical to A.

C, B plus class-level. B plus records that support the hypothesis but are only
about the compound's class, target or pathway, each labelled in the prompt with
the curated target symbol so it cannot carry a claim about the drug alone.

Separating B from C matters because the first attempt at this changed both
things at once and nothing could be attributed. Splitting them is also how the
rule that a class-level paper never carries a verdict alone is enforced in code:
a compound with no compound-level support is INSUFFICIENT_EVIDENCE in B by
construction, which is true of 12 of the 36.

Opposing records are kept out of every prompt and reported separately. Passing
them in was tried and rejected: the prompt asks for a plausible mechanistic
link, and a paper showing a drug class protects tumour cells satisfies that,
which would repeat the failure where a paper arguing against a drug counted
toward it.

## The noise floor, measured before anything is attributed

  A keyword        same verdict on both draws: 34/36
  B compound only  same verdict on both draws: 36/36
  C plus class     same verdict on both draws: 36/36

Arm A is the unstable one. Two compounds change verdict between identical runs
of the same arm on the same records, so any single-draw comparison of a similar
size would be indistinguishable from noise. Everything below counts only
compounds whose verdict is stable across both draws in both arms being compared.

## What the relevance test alone does (A to B)

34 of 36 compounds are stable in both arms. Of those, 6 change verdict:
1 up and 5 down.

  AMANTADINE       WEAK                  -> INSUFFICIENT_EVIDENCE (8 records -> 0)
  BENZBROMARONE    WEAK                  -> INSUFFICIENT_EVIDENCE (3 records -> 2)
  DAPSONE          WEAK                  -> PLAUSIBLE             (4 records -> 3)
  GEMFIBROZIL      WEAK                  -> INSUFFICIENT_EVIDENCE (2 records -> 0)
  METHACHOLINE     WEAK                  -> INSUFFICIENT_EVIDENCE (3 records -> 0)
  QUINIDINE        PLAUSIBLE             -> WEAK                  (5 records -> 1)

The movement is mostly downward, and that is the finding: the old rule was
granting verdicts on evidence that does not bear on the question. Amantadine,
gemfibrozil and methacholine each had a WEAK verdict resting entirely on records
the model judges irrelevant.

## What admitting class-level evidence does (A to C)

34 of 36 stable; 9 change, 5 up and 4 down.

  AMANTADINE       WEAK                  -> INSUFFICIENT_EVIDENCE (8 -> 0 records, 0 opposing)
  DAPSONE          WEAK                  -> PLAUSIBLE             (4 -> 5 records, 0 opposing)
  GEMFIBROZIL      WEAK                  -> INSUFFICIENT_EVIDENCE (2 -> 0 records, 1 opposing)
  HALCINONIDE      INSUFFICIENT_EVIDENCE -> PLAUSIBLE             (0 -> 2 records, 4 opposing)
  METHACHOLINE     WEAK                  -> INSUFFICIENT_EVIDENCE (3 -> 0 records, 10 opposing)
  OSPEMIFENE       INSUFFICIENT_EVIDENCE -> WEAK                  (0 -> 5 records, 0 opposing)
  PRETOMANID       INSUFFICIENT_EVIDENCE -> WEAK                  (0 -> 5 records, 0 opposing)
  QUINIDINE        PLAUSIBLE             -> WEAK                  (5 -> 3 records, 0 opposing)
  TRAVOPROST       INSUFFICIENT_EVIDENCE -> WEAK                  (0 -> 2 records, 4 opposing)

## Where this design is still wrong

Five compounds have as many or more opposing records than supporting ones:

  GEMFIBROZIL      0 supporting, 1 opposing (1 about the compound) -> C says INSUFFICIENT_EVIDENCE
  HALCINONIDE      2 supporting, 4 opposing (0 about the compound) -> C says PLAUSIBLE
  METHACHOLINE     0 supporting, 10 opposing (0 about the compound) -> C says INSUFFICIENT_EVIDENCE
  QUINESTROL       0 supporting, 2 opposing (0 about the compound) -> C says INSUFFICIENT_EVIDENCE
  TRAVOPROST       2 supporting, 4 opposing (0 about the compound) -> C says WEAK

Halcinonide is the clearest failure. In C it reads PLAUSIBLE on two class-level
papers while four papers arguing the opposite sit outside the prompt. Holding
opposing records back keeps them from being miscounted as support, which was the
old failure, but it also keeps the verdict from accounting for them at all.
In B, where class-level evidence is not admitted, halcinonide is correctly
INSUFFICIENT_EVIDENCE. That is the argument for reading B as the headline arm and
C as a sensitivity check rather than the other way round.

A second limit: `evidence_prompt` truncates each abstract to 600 characters in
every arm, so the assessing step often cannot see the sentence the relevance
judge quoted. That is a property of the committed prompt, equal across arms, and
so a limit on the design rather than a confound in the comparison.

## Verdict distributions, for reference only

  A keyword        strong  7, plausible 12, weak  7, insufficient 10
  B compound only  strong  6, plausible 13, weak  2, insufficient 15
  C plus class     strong  7, plausible 14, weak  6, insufficient  9
  stored 20 Dec    strong  6, plausible 13, weak  6, insufficient 11

The distributions barely move, which is why the transitions above are the
result and the marginals are not. The stored column came from a loop whose later
rounds planned their queries from what the keyword verifier had kept, so it is a
reference point and not arm A's result.
