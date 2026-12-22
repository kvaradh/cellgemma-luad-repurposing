# The literature veto, and why no compound survives it

## The rule

Evidence may only remove a candidate, never raise one. There is no promote path
in the code at all, not even one weighted to zero. The reason is measured: of the
10 STRONG verdicts in this corpus, 8 are approved oncology drugs and 4 are
approved for lung cancer specifically, so a term rewarding published evidence
would turn a repurposing screen into a detector of drugs already used for the
disease. `evidence.py` already holds that trial status must never promote a hit.

Each record weighs by its evidence strength (computational 1, in vitro 2, in vivo
3, clinical 4, none 0). Class-level records are discounted by half, because
inferring from a drug class to the molecule is weaker than evidence about the
molecule. A compound is removed when its opposing weight clears a floor of 4.0
and exceeds its supporting weight by 1.5x or more. A compound with no retrieved
literature is never removed: absence of evidence is neutral, not negative.

## The confound, which invalidated the first answer

Computed over every record the 20 December run retrieved, the veto removed
halcinonide, methacholine and travoprost. That answer was wrong, and the reason
is retrieval depth rather than literature.

The agent loop ran rounds 2 and 3 only where the keyword verifier had kept little
from round 1, and rounds 2 and 3 are the ones that search the mechanism and
target, which is where class-level opposing papers come from. A compound whose
drug-name query returned plenty was therefore never searched for mechanism-level
evidence at all and could not accumulate opposition whatever the literature says.
All three of the vetoed compounds ran three rounds, and two of them returned no
records at all from their drug-name query.

Because deeper searching happened exactly where literature was thin, the rule
removed under-studied compounds preferentially. That is the opposite of why a
veto was chosen over a promoting term.

## The corrected result

Equal depth means the same NUMBER AND KIND of queries per compound, not the same
number of records. Record count is what the index happens to hold, which is the
thing being measured; query count is the search effort, which has to be held
constant. Every one of the 36 compounds has exactly two qualifying queries: the
round-1 drug-name query, and the stage-2 planned mechanism query written from one
prompt for all 36 at the same page size. Rounds 2 and 3 are excluded for every
compound, including those that have them.

On that corpus of 456 records the veto removes **one** compound, caffeine, and
the three earlier vetoes do not fire:

    CAFFEINE       opposition 14.0 vs support  2.0  = 7.0x   VETOED
    HALCINONIDE    opposition  2.0 vs support  0.0          kept
    METHACHOLINE   opposition  0.0 vs support  1.0          kept
    TRAVOPROST     opposition  3.0 vs support  1.0          kept

The confound cut both ways, which is worth noting. Caffeine ran three rounds too,
and on the full corpus its support rose to 13.5 and it survived. The later rounds
were inflating its support, so the unequal corpus hid a real veto as well as
creating three false ones.

Caffeine's veto survives the one parameter that could have manufactured it:
sweeping the class-level discount from 0.0 to 1.0, caffeine is vetoed at every
value, while the other candidates appear and disappear. All of its opposing
weight is compound-level, none class-level.

## The corrected result does not survive either

Reading the four records behind it undoes it. Three of the four are population
studies of cancer **incidence**: two Mendelian-randomisation studies of plasma
caffeine and lung cancer risk, and one dose-response meta-analysis of prospective
cohorts of coffee drinkers. Those ask whether consuming caffeine changes a
healthy person's chance of developing lung cancer. The screen asks whether the
compound perturbs an established A549 tumour toward a healthier state. The first
question does not answer the second in either direction. Only the fourth record
tests caffeine on A549 cells, and it is genuinely opposing.

Testing that properly required applying relevance to BOTH sides, since dropping
only the category that carried the veto can only ever remove a veto. Applied
stance-blind the same question removes more support than opposition, 22 records
against 10 in stage 1, so it can move the answer either way:

    all records (the retracted result)        215 scored   VETOED: CAFFEINE
    mechanical, drop every flagged record     181 scored   VETOED: (none)
    curated, drop flagged except 5 restored   185 scored   VETOED: (none)

    CAFFEINE   unfiltered oppose 14.0 / support 2.0   VETOED
               filtered   oppose  2.0 / support 2.0   kept

No compound acquires a veto from losing support either; the closest are amlexanox
at 8.0 against 11.5 and olaparib at 8.0 against 10.5, both short of the 1.5 ratio.

So the final answer is that **the literature removes no compound from this
shortlist**. Evidence-into-selection changes the 36 picks by zero compounds, not
one, and the selection probe has nothing left to probe.

The veto was carried entirely by records that do not bear on the hypothesis,
which is the same failure as the keyword rule counting antibiotic papers, one
level up. The full measurement is in `RELEVANCE_VS_DESIGN.md`, including that 21
of the 32 flagged stage 1 records are graded `clinical` and so carry the heaviest
weight. The rubric is deliberately left unchanged.

## What this does to the selection probe

`select()` is round-robin over mechanism classes: pass one takes the best member
of each class in priority order, and with 36 slots it filled them with 36 distinct
classes in that first pass. So a freed slot does not stay empty, and who fills it
depends on what the veto removes:

- Remove the COMPOUND and the class survives, so its next-best member takes the
  slot. Those are the 89 runners-up.
- Remove the CLASS, which is what class-level mechanism evidence implies, and the
  slot passes to the next class in priority order that pass one never reached.

Caffeine's veto was entirely compound-level, so had it stood it would have been
the compound that went and its class-mate that replaced it. Caffeine's class,
`adenosine receptor antagonist|phosphodiesterase inhibitor`, has a pool size of
2, so the probe would have been exactly **one** replacement compound to retrieve
and judge: a few cents rather than the planned $10.53.

With the veto retracted there is no freed slot and no probe. That collapse is
itself the result. The veto-only decision is what makes it so: a veto cannot lift
a runner-up into the shortlist, so the only non-picks that can ever matter are
those filling slots a veto frees, and no veto fires. The write-up should say that
evidence-into-selection changes this shortlist by zero compounds, and that the
reason is not that the literature is silent but that the records carrying the
most weight were the ones least able to answer the question. 46 of 310 scored
records are off-question, a minority of the corpus, but they touch 18 of the 36
compounds and they cluster in the heaviest grade.

## Still unmeasured

Whether the judgements are correct. Everything here is self-consistency: the
judge agrees with itself on 96% of records and the arms differ above the noise
floor, but no human label has been scored against. A blind sheet of 76 records
across four compounds is prepared for that and carries no model output.
