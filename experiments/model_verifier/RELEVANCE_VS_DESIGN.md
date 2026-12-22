# Relevance to the question, as distinct from quality of design

Two measurements, both of which weaken results reported earlier tonight. The
second was not caught by any check already in the pipeline.

Denominators, because two corpora are in play and they were not labelled
clearly enough earlier. Stage 1 retrieved 507 records, of which 211 were given a
stance rather than being called irrelevant. Stage 2 added 271 records, 99 scored,
for 310 scored records in all. The equal-depth corpus used for the veto is a
different cut again: 456 records, 215 scored, being the round-1 drug-name query
plus the stage-2 mechanism query for every compound, with rounds 2 and 3 excluded
for all of them.

## 1. The veto rested on records that answer a different question

The equal-depth veto removed exactly one compound, caffeine, at opposition 14.0
against support 2.0. Four records carried that opposition. Three are population
studies of cancer **incidence**: two Mendelian-randomisation studies of plasma
caffeine and lung cancer risk, and one dose-response meta-analysis of prospective
cohorts of coffee drinkers. Those ask whether consuming caffeine changes a healthy
person's chance of developing lung cancer. The screen asks whether the compound
perturbs an established A549 tumour toward a healthier state. The first question
does not answer the second in either direction. Only the fourth record tests
caffeine on A549 cells, and it is genuinely opposing.

### The test had to be symmetric, and the first version was not

The first pass dropped population risk studies alone. Those were found by looking
at what carried the one veto, so dropping them could only remove a veto and never
create one. That is not a test of anything.

`answers_question.py` is the stance-blind version. It names six things a study can
measure that are not tumour response to the compound: population risk or
incidence, prognostic marker association, pharmacokinetics, diagnostic assay
performance, safety or adverse events alone, and supportive-care endpoints. Each
is a category of what was measured, not of which side it landed on, and the
patterns are applied to supporting and opposing records alike. This matters
because applied that way it removes **more support than opposition**: 22 against
10 among stage 1's scored records.

Every flagged record was read. Five were flagged in error and restored, each with
its reason recorded in `adjudication.json`, mostly therapy trials caught by a
quality-of-life phrase in a quote. To keep my own adjudication from deciding the
answer, `symmetric_veto.py` reports the result both with and without those five
restorations:

    all records (the retracted result)        215 scored   VETOED: CAFFEINE
    mechanical, drop every flagged record     181 scored   VETOED: (none)
    curated, drop flagged except 5 restored   185 scored   VETOED: (none)

The two relevance-aware arms agree, so the hand review did not decide it. No
compound acquires a veto from losing support either: the closest are amlexanox at
8.0 against 11.5 and olaparib at 8.0 against 10.5, both well short of the 1.5
ratio the rule requires.

**The literature removes no compound from this shortlist.** Evidence-into-selection
changes the 36 picks by zero compounds, so there is no freed slot and no selection
probe to run.

### Where the irrelevant records sit

46 of the 310 scored records are flagged, so this is a minority of the corpus
rather than most of it. They are not distributed evenly. **21 of the 32 flagged in
stage 1 are graded `clinical`**, which is the heaviest weight on the ladder, and
40% of all stage 1 records graded `clinical` are flagged. Human study designs rank
highest on the ladder and include most of the designs that measure something other
than tumour response.

The strength grading was added this evening to stop a docking prediction counting
the same as a cell experiment, which it does correctly. The same ladder puts human
epidemiology at the top, and for this hypothesis human incidence epidemiology is
among the least relevant evidence available. Grading by study design is not
grading by relevance to the question, and the two can pull in opposite directions.

One record is wrong twice over. PMID 40965703 reports a **null** result, that
plasma caffeine is "not causally linked to the risk of lung cancer", and it was
read as opposing. Absence of a risk association is not evidence of absent
anti-tumour activity.

The model saw the mismatch once. In one of the eight reasons it wrote that the
record "addresses cancer risk rather than treatment", and assigned a stance
anyway. The rubric offered stance, basis and strength and no way to record that a
record answers a different question, so an accurate observation had nowhere to go.

Not every flagged category is as clear-cut. Methacholine's opposition outside the
flagged records is mechanistically sound, since activating M3 promotes
proliferation in these cells and methacholine is an M3 agonist, and halcinonide's
rests on dexamethasone inhibiting cisplatin-induced apoptosis, which is a real
argument. The problem is specific to designs that report associations or measure
something adjacent to the tumour, not general to the corpus.

## 2. A contradiction no existing check could see

Six records were judged for more than one compound. Three received `supports` for
one drug and `opposes` for another.

Two have a possible pharmacological explanation. PMID 42129321 finds that
suppressing ESR1 inhibits lung adenocarcinoma growth, and was called supporting
for ospemifene and opposing for quinestrol. Ospemifene is a receptor modulator and
quinestrol an agonist, so opposite stances are at least coherent; whether the
model had that distinction right is not something I have verified against a
pharmacology source. PMID 43047343 is a pharmacovigilance analysis called
supporting for brigatinib and opposing for ceritinib. The model's reason asserts
the signal is specific to ceritinib, which I have not checked against the paper,
and calling a neurotoxicity analysis supporting for anything is generous.

The third has no such explanation. PMID 37351994 was scored supporting for
flunisolide and opposing for halcinonide. Both are glucocorticoid receptor
agonists acting on the pathway the paper studies, so no difference between the
drugs can carry opposite stances. The two judgements quote different sentences of
the same abstract:

    flunisolide, supports:
      "In many solid tumors, the GCs-GR pathway acts as a tumor suppressor;
       however, its function varies depending on the type of cancer."
    halcinonide, opposes:
      "The GR-SGK1-NDRG1 pathway may be involved in the recurrence and prognosis
       of lung adenocarcinoma."

Both quotes verified present in the text. The abstract contains a general remark
about other tumours and the paper's own finding in this one, and each judgement
reached for a different sentence.

This is not simply a noisy draw. The repeat run re-judged the halcinonide side and
returned `opposes` again at the same strength, as it did for the ceritinib and
quinestrol sides of the other two pairs. The flunisolide side was not in the
repeat sample, so what is established is that the opposing half of each pair
reproduces, not that both halves are individually stable.

Two consequences.

The stability measurement cannot detect this. At 96% on stance it re-judges the
same compound and record pair and asks whether the answer repeats. It never asks
whether two compounds sharing a record and a mechanism are judged consistently
with one another. Agreement with itself on a repeated question is not consistency
across related questions, and only the second kind would have caught this.

The quote requirement does not constrain it either. It was added to stop the model
inventing findings and it does that, verifying that the quoted span appears in the
source. It cannot check that the span is the source's conclusion rather than a
sentence chosen to fit a stance already formed. Selective quotation passes an
anti-fabrication guard cleanly.

Six shared records is far too small a sample to put a rate on this. It is enough
to show a check is missing, not to say how often it would fail.

## Deliberately not fixed

The rubric is unchanged. Everything in stages 1 and 2 was measured against
`v2-strength`, and revising it now would leave those numbers unattributable.

What a fix would look like, for later: a fourth field recording what question the
record answers, with records that answer a different one carrying no stance
weight; and judging every compound in a class against the shared class literature
in one call rather than each compound separately, which would make cross-compound
consistency visible and costs less than the separate calls it replaces. Either
change needs the corpus re-run against it and, more importantly, scoring against
human labels rather than against itself. `out/audit_sheet.csv` holds 76 blind
records for exactly that and still needs a person.
