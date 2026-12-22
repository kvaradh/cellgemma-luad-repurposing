# The two candidates worth pursuing, and why they are only hypotheses

> **Superseded.** This page argues for bazedoxifene and saquinavir out of the 36
> candidates selected from the first 1,000 compounds screened. The screen has
> since finished all 2,201, and neither compound is in the resulting shortlist:
> both were displaced from the very same 418-compound pool they were originally
> picked from, by a fix to the selection code alone. The project no longer puts a
> named candidate forward. The page is kept because the reasoning in it, in
> particular how far a literature verdict can carry a drug and where the
> published case for each one actually stops, is the argument the rest of the
> repository rests on. See [`../results/full2201/README.md`](../results/full2201/README.md)
> for the current shortlist.

Everything in this section is a case for an experiment, not a result about a
drug. Nothing here was tested in a dish. In this project the word validation is
reserved for dosing cells and measuring what happens, and no amount of reading
substitutes for it. What follows is an argument that two of the thirty-six
candidates are worth the cost of that experiment, stated alongside the argument
that they are not.

## How these two were chosen

The shortlist of thirty-six was assessed twice by the literature agent, once
with Europe PMC as the search index and once with PubMed, and the two arms
disagree. Starting from the compounds that did best across both, the first
filter is the one that matters for a repurposing claim: a drug already being
developed for lung cancer is not a proposal, it is a reminder that somebody
else got there first. That filter removes most of the top of the list.

Erlotinib is in the shortlist as a sanity check and was never a candidate. It
is an approved EGFR inhibitor and A549, the cell line at the centre of this
screen, carries wild-type EGFR, so a strong literature verdict for erlotinib
tells us the agent can find real literature when it exists and nothing about
this cell line. Selinexor, which blocks the nuclear export protein XPO1 and is
approved in multiple myeloma, has the best mechanistic story in the set and has
already been tested with sotorasib in KRAS G12C lung cancer cells and
xenografts, so it is being pursued. Binimetinib inhibits MEK, the kinase
immediately downstream of KRAS, which sounds like the obvious candidate until
the citations are read: they are about resistance in BRAF V600E melanoma and
lung cancer, a mutation found in a few per cent of cases, and they are not
evidence of efficacy against KRAS. Everolimus, vorinostat and alpelisib have
all been through lung cancer trials. Enasidenib is itself an approved cancer
drug and has a published report of use in a lung cancer patient. Fexofenadine
looked promising until the registry was checked, where it turns out to be in an
active phase two trial in advanced non-small cell lung cancer in combination
with pembrolizumab, which settles the question.

Dipyridamole is worth describing because of how it failed. Its verdict rose
from weak to plausible when the search index changed, on eight verified
citations, which looks like a finding until the titles are resolved. One is
about chlorogenic acid in A549 cells, and dipyridamole appears in it as a
laboratory reagent, since it is the standard tool compound for blocking
nucleoside transport. Any paper that uses it that way in a lung cell line
mentions the drug and a lung term in the same abstract, and so passes a
verification rule that asks only whether both words appear. Drugs that double
as reagents are systematically overcounted by keyword verification, and a
citation count cannot see it. Dipyridamole has also been through a trial with
cisplatin in advanced lung cancer, published in 1995, so it fails the novelty
filter as well.

## Bazedoxifene

Bazedoxifene is approved for postmenopausal osteoporosis and sold both alone
and combined with conjugated estrogens. It is a selective estrogen receptor
modulator, meaning it blocks estrogen signalling in some tissues and mimics it
in others, and that is the activity it was developed and licensed for. The
reason it appears here is a second activity that has nothing to do with
estrogen. Bazedoxifene also binds gp130, the shared signalling subunit used by
interleukin-6 and related cytokines, and prevents the receptor from pairing up
when the cytokine arrives. Blocking that step shuts down STAT3, a transcription
factor that is persistently active in many lung tumours.

Four separate pieces of work point the same way, and the convergence is what
makes the case rather than any one of them. A 2019 screen in a fruit fly model
of EGFR-driven lung tumours tested a thousand approved compounds against a
lethal phenotype, and bazedoxifene came out as the one compound that rescued
the animals when given with a low dose of the EGFR inhibitor afatinib. That
screen had no prior interest in bazedoxifene, which is the kind of evidence
hardest to talk yourself into. A 2023 study found that bazedoxifene raises
reactive oxygen species, damages mitochondria and makes lung cancer cells more
sensitive to osimertinib, working through the STAT3 and NRF2 pathways, and that
study includes animal experiments and not only cells. A 2024 paper in a
respiratory journal measured the drug directly in A549 and H1299 lung cancer
cells, reporting half-maximal inhibition of viability at 8.0 and 12.7
micromolar, reduced colony formation and reduced migration, with synergy when
combined with paclitaxel or gemcitabine. A 2026 paper shows bazedoxifene
blocking interleukin-11 signalling through the same gp130 subunit and reducing
the migration of lung cancer cells. Two of these name the drug in their title,
which matters given how easily a keyword rule inflates a count.

Against that, the registry is empty. Searching ClinicalTrials.gov for
bazedoxifene returns fifty-four studies, in osteoporosis, menopause, multiple
sclerosis, schizophrenia, breast cancer prevention and metastatic pancreatic
cancer. Not one is in lung cancer of any kind. The pancreatic and breast
entries are useful in a different way, because they show that this drug has
already been taken into oncology trials by somebody, so the regulatory and
safety path is not hypothetical. Lung is simply untouched.

## What the screen itself contributed, which is less than it sounds

It would be convenient to write that the model predicted bazedoxifene reverses
the lung adenocarcinoma signature. It predicted the opposite. The selection
code rewards a negative connectivity score, meaning a predicted response that
runs against the disease signature, and bazedoxifene scores positive 0.1889,
putting it on the wrong side of that rule. Only eight of the thirty-six
candidates have a negative score at all. Since this project's own benchmark
measured that ranking compounds by signature reversal performs close to chance,
for real measurements as much as for the model, a score on the wrong side of a
rule that does not work carries almost no information in either direction. It
is still worth saying out loud, because the alternative is a reader assuming
the screen pointed at this drug, and it did not.

Two of the four inputs the selector is supposed to weigh turn out to have been
unavailable. The pathway coherence term, which carries the largest single
weight and is meant to ask whether a predicted response looks like the drug's
own target biology, is zero for all thirty-six candidates, and the reason is
not a reporting problem. Coherence is computed only when a pathway gene set is
supplied, the freeze script never supplies one, and there is no gene set file
anywhere in the repository, so those gene sets have never existed in this
project and the number could not have been anything other than zero. The
genotype term is empty for all thirty-six as well. Together those two carry
0.65 of the declared weighting, which means only stability and the reversal
score varied between compounds at all. There is a cap in the code holding the
reversal score's declared weight down to 0.15 precisely so it cannot drive the
selection, and that cap did hold, but of the weight that actually varied
between compounds the reversal score was 0.15 of 0.35, which is 43 per cent. A
cap on declared weight does not bound influence once the other inputs collapse
to a constant, so the thing the cap exists to prevent happened anyway, by a
route nobody was watching.

What the screen did contribute is real but narrow. It put bazedoxifene in front
of the literature agent, as the only selective estrogen receptor modulator in
its mechanism class, which is how a drug with no lung cancer trials came to be
read about at all. That is the diversification working as intended. It is not a
prediction that the drug works.

## What the model predicted at the gene level, which cuts both ways

The predicted response can be read directly, and it is the sharpest check
available here because it does not depend on any of the selector's arithmetic.
Across thirty replicate draws per compound, bazedoxifene's prediction contains
one coherent signal and it happens to be the right one. IL6ST, the gene for
gp130, moves down in twenty-four of thirty draws at a mean rank of 450. That is
the exact protein the repurposing literature says bazedoxifene binds, and the
model was given no information about the drug or its targets.

The downstream programme is not there. STAT3 appears in one draw of thirty,
SOCS3 in three, and NFKB1, MMP12, IL6 and ESR1 in none at all. The antioxidant
story does not hold either. NQO1 rises in twenty-two of thirty draws, which
looks like activation of NRF2 until the rest of that battery is checked, and
HMOX1, GCLM and TXNRD1 are absent from every single draw while SLC7A11, which
is also controlled by NRF2 and should rise if NRF2 were switched on, instead
falls in sixteen of thirty. One member of a battery is not a battery. The
honest statement is that the predicted response contains the right receptor and
not its pathway, and a reader is entitled to treat that as coincidence until
the same thing is shown for compounds whose targets were held out.

Saquinavir fares worse. CLDN2, the gene its published mechanism turns on, does
not appear in a single one of its thirty draws. CLDN1, CLDN3 and CLDN4 turn up
in two to four draws, which is indistinguishable from noise. ATF4 rises in
fourteen of thirty, which would be on mechanism for a protease inhibitor
causing stress in the endoplasmic reticulum, but DDIT3 appears in two draws and
HSPA5 falls in five, so that programme is not coherently present either. The
screen does not support the claudin-2 hypothesis. The published organoid work
does, and those are separate claims that should not be merged.

## The annotation points away from the mechanism, and that is a real limit

Both halves of this project that try to reason from a drug's target failed on
bazedoxifene for the same reason, and it is worth naming once rather than
explaining twice. The curated annotation for bazedoxifene lists its targets as
ESR1 and ESR2, the two estrogen receptors. That is correct as far as it goes and
it is what the drug was licensed for. It does not mention gp130. So the pathway
coherence score, even in the counterfactual where somebody had supplied the gene
sets it needs, would have been scored against estrogen receptor biology and
would have found nothing, because the predicted response never touches ESR1. And
when the literature agent was given the curated targets and told to search for
them as well as for the drug, bazedoxifene gained no target-level citations at
all, since searching for the estrogen receptors in lung cancer does not reach the
work this case is built on. Saquinavir has the same problem in a different shape:
its only annotated target is CYP3A4, an enzyme that metabolises drugs rather than
a mechanism of action, so the target search had nothing useful to look for there
either.

The general statement is that a target-driven method can only look where the
annotation points, and a repurposing hypothesis is interesting precisely when it
rests on an activity the annotation does not record. The second, less famous
activity is the whole point of repurposing, and it is the thing a curated target
field is least likely to contain. Every target-aware component in this pipeline
inherits that blind spot, and no amount of searching fixes it, because the search
is pointed in the wrong direction before it starts.

## The thing that is more interesting than either drug

Comparing the two predictions side by side produces something neither compound
produces alone. A selective estrogen receptor modulator and an HIV protease
inhibitor share more than thirty of the genes in their top fifty upward moves,
in thirty of thirty draws. The shared list is almost entirely translation
machinery: RPS6, RPS19, RPL12, RPLP0 and most of the rest of the ribosomal
protein family, along with MT2A, EIF1, TPT1, NAP1L1, TMSB10 and VIM. Two drugs
with no mechanistic relationship to one another produce nearly the same head of
the ranked list.

That matters because it offers a mechanism for a negative result this project
had already measured and could not explain. Ranking compounds by signature
reversal performs close to chance, and the reversal score is computed over
these ranked lists. If the top of every list is largely the same programme
whatever the compound, then the quantity being ranked is mostly shared and only
slightly drug-specific, and a near-random ranking is what you would expect. The
symptom was measured days before anything explained it.

It also shows that the guard built to catch exactly this is blind to it. The
selector discards compounds whose predicted response is mostly the generic
stress and proliferation programme, and it reports that no candidate exceeds
one per cent on that measure. Reading the code explains why. The reference set
is twenty-seven hand-listed genes, all markers of proliferation or stress such
as TOP2A, MKI67 and CDK1, and it contains no ribosomal protein, no MT2A and no
VIM. The shared programme these two compounds actually have in common is not in
the list the guard checks against, so the guard cannot see it, and it returns a
number near zero while two unrelated drugs share most of their top fifty.

Two limits belong with this, since the project has been caught before by
comparisons whose two sides were not alike. These are two compounds and not a
measurement over the set, so the general claim needs the overlap computed
across all thirty-six and against a shuffled control; what is here illustrates
the effect without sizing it. And both predictions come from the same run, the
same cell line, the same concentration and the same thirty-draw depth, which is
what makes them comparable to each other and also means this says nothing about
how the effect behaves anywhere else.

## The argument against bazedoxifene, stated at full strength

The concentrations do not obviously work. A 20 mg daily dose produces a peak
plasma concentration around 6.9 nanograms per millilitre at steady state, which
is roughly 15 nanomolar, and the drug is 98 to 99 per cent bound to plasma
protein. The concentration that halved A549 viability was 8 micromolar, more
than five hundred times higher. Even the lower concentration used in the
synergy experiments, 2.5 micromolar, is more than a hundredfold above what a
patient on the approved dose achieves. A hypothesis that requires an
unreachable exposure is not a hypothesis about this drug at this dose. It may
still be a hypothesis about higher doses, or about a different formulation, or
about the combination settings where the effective concentration appears to
drop, but that has to be said rather than skipped.

The second problem is which patients the evidence is about. The strongest
mechanistic work is in the setting of osimertinib resistance, and osimertinib
is used in EGFR-mutant lung adenocarcinoma. That is precisely the population
this project could not study, because the Tahoe-100M dataset contains no
EGFR-mutant lung line, which is why the scope was narrowed to KRAS-driven
disease in the first place. A549 is EGFR wild-type and carries KRAS G12S. So
the literature's best support for bazedoxifene concerns a disease context the
screen cannot model, and the screen's own cell line sits outside it. The
remaining support that does apply to A549 is a single in vitro paper with no
animal work, whose authors say in as many words that their study is limited to
the cell level and lacks molecular evidence. In the 2026 interleukin-11 paper
the animal experiment knocked the cytokine down genetically; it did not dose
the drug.

For the hypothesis to be wrong it is enough that any one of these holds: that
the effect requires concentrations no tolerated dose reaches, that it depends on
estrogen receptor activity instead of gp130 and so will not appear in a line
indifferent to estrogen signalling, or that it is specific to cells already
under EGFR inhibition and does nothing to KRAS-driven cells on their own. Each
is plausible, and none has been excluded. The model's own prediction leans
faintly against the second of the three, since it moves gp130 down and never
mentions the estrogen receptor, but it also fails to move anything downstream of
gp130, so it is a weak vote at best.

## Saquinavir, the weaker second case

Saquinavir is an HIV protease inhibitor, which means it blocks the viral enzyme
that cuts HIV proteins into their working parts. Its interest here is unrelated
to the virus. A 2026 study screened approved drugs for compounds that reduce
claudin-2, a protein in the junctions between cells that is abundant in lung
adenocarcinoma and contributes to resistance against chemotherapy. Saquinavir
came out of a structure-based screen, then reduced claudin-2 protein in A549
cells without touching its messenger RNA, by pushing the protein into the cell
and degrading it. Note that this is the published work and not this screen:
CLDN2 is absent from all thirty of saquinavir's predicted responses, so the
model offers no support for the mechanism here. Two other HIV drugs did not do this, which argues the effect
is specific to saquinavir and not a general consequence of blocking viral
enzymes. The same work shows saquinavir increasing the killing effect of
doxorubicin, cisplatin and SN-38 in three-dimensional spheroids and in
organoids grown from patients, which is a better model than flat cell culture.
The registry has no saquinavir trial in lung cancer, and no anticancer trial of
it at all; the single cancer study that mentions it is a Kaposi's sarcoma trial
of paclitaxel where saquinavir is part of the patients' HIV treatment.

Saquinavir has one advantage bazedoxifene lacks, which is that its
concentrations are in the right range. Taken with ritonavir at the licensed
dose it reaches an average plasma concentration near 1.8 micromolar and a
trough around 0.55 micromolar, the same order as the 0.5 micromolar the screen
modelled and as the concentrations used in cell experiments, though it too is
about 98 per cent protein bound, so the free concentration is far lower and
that caveat applies to both drugs.

The case is weaker for two reasons and both should be read before anyone gets
excited. The claim is narrower: saquinavir is proposed as something that makes
chemotherapy work better, not as a treatment in its own right, so any
experiment has to be a combination experiment and the comparison is against
chemotherapy alone. And one of its own three verified citations argues against
it. That paper tested saquinavir with 5-fluorouracil in prostate and lung
cancer cells and concluded that in lung cancer the combination was not
efficient and therefore not of much interest. A verdict label counts citations
and does not read their direction, which is a good illustration of why the
citations and not the label are the output of this pipeline.

## The experiment that would settle it

The next step is not more reading. It is to dose bazedoxifene in A549, which
carries KRAS G12S, and in NCI-H358, which carries KRAS G12C and is the standard
line for that genotype, across a concentration range that brackets both the
reported 8 micromolar inhibitory concentration and the roughly 15 nanomolar
plasma level, so that the gap between them becomes a measurement instead of an
argument. Viability is the first readout. The second is the transcriptional
response, and the model has already committed itself there in a way that can be
graded. It predicts gp130 falling and nothing downstream of it moving. If the
measured response shows gp130 down and STAT3 targets quiet, the prediction was
right and the mechanistic story in the literature is wrong about this cell line.
If STAT3 targets do move, the literature is right and the model saw only the
receptor. If gp130 does not move at all, both fail together. All three outcomes
are informative, which is the mark of a worthwhile experiment. A vehicle arm and
a paclitaxel combination arm are needed because the published synergy is with
chemotherapy, and an osimertinib arm would test whether the effect really is
confined to cells under EGFR inhibition, which is the sharpest version of the
objection. Saquinavir would run in the same plates with cisplatin, measuring
claudin-2 protein as the mechanistic check, where the model predicts nothing
and the published work predicts a drop.

Running the same thirty-six through a second search index and then again with
curated targets supplied did not change either pick. Bazedoxifene stayed strong
on the same five citations and gained nothing from the target search, for the
reason given above. Six other candidates rose, but that six should not be quoted
as six: one is the assessment label moving on identical evidence, which this
project has measured happening about one time in seven, and three rest on papers
that never mention the drug, whose targets are adrenergic and dopaminergic
receptors with no established role in lung adenocarcinoma. One upgrade,
paricalcitol, looks genuine and nobody has examined it closely.

Until those plates are read, bazedoxifene is a drug with four independent
literature signals, no lung cancer trials, a plausible mechanism the annotation
does not record, and an exposure problem large enough to sink it. That is a reason to run the
experiment. It is not a result.

---

## Short version, for the closing paragraph of the abstract

If the screen produced one candidate worth an experiment, it is bazedoxifene.
It is an approved osteoporosis drug that, besides its intended effect on
estrogen signalling, blocks gp130 and so shuts down STAT3, a transcription
factor active in many lung tumours. Four independent pieces of published work
support it in lung cancer, including an unbiased screen of a thousand approved
compounds in a fly model of EGFR-driven lung tumours in which bazedoxifene was
the single compound that rescued the animals alongside a low dose of an EGFR
inhibitor, and ClinicalTrials.gov lists fifty-four bazedoxifene studies with
none of them in lung cancer, so this is not a drug somebody is already
developing for this disease. Saquinavir, an HIV protease inhibitor shown to
degrade claudin-2 and to sensitise lung adenocarcinoma spheroids and
patient-derived organoids to chemotherapy, is a weaker second. In the screen's
own predicted response for bazedoxifene, gp130 is pushed down in twenty-four of
thirty draws, which is the right receptor, while nothing downstream of it moves,
so the model found the target and not the pathway. Neither drug is a result. The
concentration that halved viability in A549 cells is more than five hundred
times the plasma level a patient on the approved bazedoxifene dose reaches, the
strongest mechanistic evidence concerns EGFR-mutant disease and not the
KRAS-driven disease this screen modelled, and the screen's reversal score for
bazedoxifene points the wrong way, on a ranking this project measured as close
to random. What these two have is enough converging evidence to justify the only
thing that would settle the question, which is dosing them in A549 and a KRAS
G12C line and reading the response.
