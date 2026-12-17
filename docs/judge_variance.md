# How much of the label instability is the judge?

Full evidence panel, all 54 drugs, 16 December 2026. **Supersedes the ten-drug
pilot**, whose 7-of-8 figure was carried by approved lung drugs.

Each drug's evidence was gathered **once** with the graph's deterministic round-1
query and the identical prompt string sent **three times**, so retrieval is held
fixed and the only thing varying is the model's reading.

## Result

| | |
|---|---|
| drugs in panel | 54 |
| reached the model | 36 |
| no verified citations (deterministic, no model call) | 12 |
| excluded by Europe PMC outages | 6 |
| **same verdict on all three runs** | **31 of 36, 86%** |
| moved by one notch | 5 |
| moved by more than one notch | **0** |

By stratum: `luad_approved` **21/21**, `other_cancer` 5/7, `non_oncology` 5/8.

## Movers are the borderline cases, not arbitrary

This is what the pilot could not answer, and the answer is unambiguous:

| modal verdict | moved |
|---|---|
| STRONG | **0 of 18** |
| PLAUSIBLE | 4 of 11 |
| WEAK | 0 of 3 |
| INSUFFICIENT_EVIDENCE | 1 of 4 |

Three things point the same way. **Nothing the model called STRONG ever moved.**
**Every one of the five movers is a decoy**, two `other_cancer`, three
`non_oncology`; no approved lung drug moved at all. And movers rest on **less
evidence**: median 2 verified citations against 3 for the stable drugs.

    bortezomib    WEAK, INSUFFICIENT, INSUFFICIENT      3 citations
    ruxolitinib   PLAUSIBLE, WEAK, PLAUSIBLE            2
    loratadine    STRONG, PLAUSIBLE, PLAUSIBLE          3
    sertraline    PLAUSIBLE, PLAUSIBLE, WEAK            2
    montelukast   PLAUSIBLE, PLAUSIBLE, WEAK            2

So the instability sits exactly where a careful reader would also hesitate:
thin evidence, a label that is mid-scale for four of the five and at the bottom
of it for bortezomib, and in every case a compound with no real lung
indication. Where the
evidence is good the label is perfectly reproducible.

## What this changes about the loratadine story

Loratadine is in the mover list, so it moves at **both** levels, since its verdict
shifts from the stopping rule *and* from the judge's reading. The earlier trace
is still right that the two runs' divergence came from the critic, but loratadine
is not a pure stopping-rule case. It is a thin-evidence borderline compound that
is unstable in more than one way, which is why it was the one that showed up.

## Limits, stated rather than buried

- **Three repeats detect only fairly common variation.** A label that moves one
  run in ten would read as stable here, whatever the panel size.
- **Six drugs are missing to Europe PMC outages**, not to any property of theirs:
  gefitinib, crizotinib, gemcitabine, abiraterone, venetoclax, olaparib. All six
  are `luad_approved` or `other_cancer`, the strata that were most stable, so
  their absence does not flatter the result.
- **Twelve drugs never reached the model**, having no citation survive
  verification. Their perfect stability is the verifier's doing, not the judge's,
  and they are excluded from the 36 above rather than counted as stable.
- The 86% figure covers only drugs that reached the model. Counting the
  deterministic 12 as stable would inflate it to 90% and would be misleading.
