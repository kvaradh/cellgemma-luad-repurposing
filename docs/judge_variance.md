# How much of the label instability is the judge?

Measured 16 December 2026. Ten drugs from the fixed evidence panel, chosen by a
seeded stratified sample rather than by hand, each assessed **three times on
byte-identical evidence**.

## Why it was done this way

The loratadine trace showed a verdict moving, but the loop writes its own search
queries each run, so that one observation mixes three sources: which papers were
retrieved, how the judge read them, and when the critic chose to stop. This
isolates the middle one. Evidence was gathered **once** per drug using the
graph's own deterministic round-1 query and the identical prompt string was sent
three times, so the only thing varying is the model.

## The result

| | |
|---|---|
| reached the model | 8 of 10 |
| never reached it (0 verified citations) | 2 — lenalidomide, enzalutamide |
| **identical verdict on all three runs** | **7 of 8** |
| moved by one notch | 1 — sertraline |
| moved by more than one notch | 0 |

By stratum: `luad_approved` 4/4 stable, `other_cancer` 2/2, `non_oncology` 1/2.

## What it means, and what it corrects

**The judge is substantially more stable than the loratadine case suggested.**
On fixed evidence, 7 of 8 drugs returned the same label every time and nothing
moved by more than one notch.

I had told Kavin that the four-level label "is not reproducible". On identical
evidence it largely **is**. The loratadine instability came from the other two
sources, which the trace itself shows: both runs assessed identically at every
round they shared, and the divergence was the **critic** deciding whether to
stop. The variance lives in the stopping rule and the self-written queries, not
in the reading of a fixed dossier.

## Limits, stated rather than buried

- n = 8 drugs that reached the model. One mover out of eight is 12.5% with a
  very wide interval; this bounds the judge's contribution as small, it does not
  pin it to a number.
- The one mover is a **decoy**, not a borderline positive, so this run cannot
  answer whether movers are preferentially the borderline cases. One mover
  cannot distinguish borderline from arbitrary.
- Three repeats detect only fairly common variation. A label that moves one run
  in ten would most likely read as stable here.

Stopped at ten drugs and three repeats because the headline was already clear
and further spend would refine a number that does not change the conclusion.

**Update, later the same evening.** A full-panel version was attempted and
reached 43 of 54 drugs before dying with no traceback; the 11 it never reached
are all `non_oncology`, so its strata are badly unbalanced and no rate from it
is quoted anywhere -- the figure could only fall as the decoys came in. A
17-drug recovery run is queued. The partial data does support something better
than a rate, though: **nothing moved among the drugs called STRONG and nothing
moved anywhere in `luad_approved`, and both movers sit at the low-confidence end
with few verified citations** (bortezomib on 3, ruxolitinib on 2). So the
movement concentrates where the evidence is thin and the label sits near a
boundary, rather than being arbitrary -- which is also the answer to the second
limit above, and it came from more drugs rather than more repeats, as predicted.

## One thing found on the way, which is not about variance

Two decoys were not rejected. **Ruxolitinib** (`other_cancer`) returned
PLAUSIBLE on all three runs, and **sertraline** (`non_oncology`) returned
PLAUSIBLE twice. Both are label-0 compounds. That is a statement about the
agent's separation, not its consistency — and it is consistent with the AUROC
being 0.9 rather than 1.0. Reported here because it turned up, not because it
was the question.
