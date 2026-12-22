# An independent check of tonight's literature verdicts, using MeSH subject headings

What was checked: every citation behind the 36 verdicts in
`evidence-rerun/results/evidence_full2201.json`, the file holding tonight's 6 STRONG,
13 PLAUSIBLE, 6 WEAK and 11 INSUFFICIENT_EVIDENCE verdicts. For each cited PubMed record
its own subject headings were fetched from the National Library of Medicine and two
questions asked of them. Does the record carry a heading for the compound itself, as
opposed to merely naming it in the abstract. And does it carry a heading for lung
neoplasms or one of its descendants in the MeSH hierarchy.

MeSH, Medical Subject Headings, is the controlled vocabulary the National Library of
Medicine attaches to a record to say what the record is about. It comes from a different
process from a model reading the abstract, so it is an external signal rather than the
same judgement twice. No model calls were made and nothing was spent.

Per-record stances, the supports and opposes labels, come from the judged corpus in
`model-verifier/out/full_v2-strength.json`, not from the verdict file, which carries only
citation lists and a final verdict. Everything is reproducible from this directory:
`scored.csv` has one row per citation, `records.json` the raw headings,
`heading_search_all.json` the heading-based searches, `missed_records.json` the records
the pipeline never retrieved, and `raw/` the XML as NLM served it.

The two questions and the pass rule were fixed before any scoring was run, and were not
changed afterwards.

## What a subject heading can and cannot tell you

Three limits change how every number below should be read.

It says what a record is about, not which way it points. PMID 36293096 argues that
saquinavir is not a useful repurposing candidate in lung cancer, and it carries headings
for both Saquinavir and Lung Neoplasms/drug therapy, so it passes the check. A record
opposing a compound looks exactly like one supporting it.

It is not uniformly human work. Of the 116 cited records that are indexed at all, 55 were
indexed by a person, 19 curated, and **42 by algorithm**, as each record's own
`IndexingMethod` attribute states. An automated heading is still a different system from
the one that wrote the verdicts, so it is still an external check, but the premise that
these are human indexers holds for about half of them.

It cannot speak about a record that has not been indexed. **59 of the 175 citations, a
third, carry no subject headings at all**, their journals not indexed for MEDLINE, the subset of PubMed
that carries subject headings, or the record too recent. They are reported as not indexed, never as failures, and pass rates
use indexed records as the denominator. They are not spread evenly: 33 of the 59 are from
2026, and the retrieval strongly favoured 2026 papers.

A missing heading is not proof a paper is irrelevant. An indexer assigns roughly a dozen
headings and omits minor aspects on purpose, so a compound mentioned once in a results
section is often left out deliberately.

## Calibration

Chloramphenicol was the test the coordinator set, and the check passes it. Of its 8
citations, 7 are indexed and only 2 carry both headings. Three antimicrobial and
infection papers come out as neither, as does the carcinogenicity review; the case report
on Magnusiomyces, where chloramphenicol is a culture-medium additive, is not indexed at
all; and the hydroxychloroquine nanoparticle paper comes out as lung only, carrying a
lung heading and nothing for chloramphenicol. The record the hand check found genuinely
supporting, PMID 30609861 on chloramphenicol-induced autophagy and HIF-1-alpha, passes.
So does PMID 28477056, the ALK pharmacophore paper the hand check called unrelated, where
chloramphenicol appears as a scaffold and the indexers recorded it. One true supporting
record in eight citations, matching the hand check, with one extra pass a reader would
have to discard.

Dipyridamole is the reagent-overcounting case and the headings show it. Five of its 8
citations are about lung cancer and carry no dipyridamole heading, which is what a paper
looks like when the compound is a transport inhibitor used as a tool rather than the
agent under study.

## Result, per verdict tier

Pass rate is over indexed records only.

| Verdict | Citations | Indexed | Both headings | Compound only | Lung only | Neither | Not indexed |
|---|---|---|---|---|---|---|---|
| STRONG (6 compounds) | 51 | 29 | 15 (52%) | 2 | 7 | 5 | 22 |
| PLAUSIBLE (13) | 84 | 67 | 26 (39%) | 4 | 23 | 14 | 17 |
| WEAK (6) | 27 | 15 | 2 (13%) | 0 | 7 | 6 | 12 |
| INSUFFICIENT (11) | 13 | 5 | 1 | 0 | 1 | 3 | 8 |

STRONG above PLAUSIBLE above WEAK is the main positive finding: the tiers are not
arbitrary with respect to what an outside catalogue says the records are about. The
ordering is not monotonic, because INSUFFICIENT sits above WEAK, but that rests on 5
indexed records and should not be read as anything.

Even at the top, **only about half of the STRONG tier's indexed citations are catalogued
as being about both the compound and lung cancer**, and 22 of its 51 citations cannot be
checked this way at all.

Across the whole verdict file, 44 citations carry both headings and 38 carry a lung
heading with nothing for the compound. That second group is the dipyridamole pattern:
real lung cancer papers in which the compound was never the subject.

### STRONG

| Compound | Citations | Indexed | Both | Compound only | Lung only | Neither | Not indexed |
|---|---|---|---|---|---|---|---|
| Encorafenib | 9 | 7 | 4 | 1 | 0 | 2 | 2 |
| Erlotinib | 8 | 2 | 2 | 0 | 0 | 0 | 6 |
| Olmutinib | 7 | 6 | 3 | 0 | 3 | 0 | 1 |
| Ceritinib | 11 | 7 | 4 | 0 | 2 | 1 | 4 |
| Palbociclib | 8 | 6 | 1 | 1 | 2 | 2 | 2 |
| Brigatinib | 8 | 1 | 1 | 0 | 0 | 0 | 7 |

Erlotinib and brigatinib are almost uncheckable here, 6 of 8 and 7 of 8 citations
unindexed, because their retrieval returned 2026 papers. Their verdicts may well be
right, and for these two drugs almost certainly are, but these headings cannot say so.

Palbociclib is the weakest of the six. One of its 8 citations carries both headings, a
microRNA expression signature paper. Its most substantive-looking mechanistic citation,
PMID 41436723 on simultaneous targeting of KRAS and CDK4, is catalogued as pancreatic
cancer with no lung heading. Another, PMID 42341570, is a chemistry paper in which
palbociclib is the comparator compound that the new molecules beat.

### PLAUSIBLE

| Compound | Citations | Indexed | Both | Compound only | Lung only | Neither | Not indexed |
|---|---|---|---|---|---|---|---|
| Etoricoxib | 8 | 8 | 5 | 0 | 3 | 0 | 0 |
| Cobimetinib | 6 | 4 | 1 | 1 | 1 | 1 | 2 |
| Fexofenadine | 4 | 3 | 1 | 0 | 2 | 0 | 1 |
| Chloramphenicol | 8 | 7 | 2 | 0 | 1 | 4 | 1 |
| Quinidine | 5 | 4 | 1 | 0 | 2 | 1 | 1 |
| Diltiazem | 4 | 3 | 1 | 0 | 2 | 0 | 1 |
| Amlexanox | 5 | 4 | 1 | 1 | 1 | 1 | 1 |
| Olaparib | 7 | 4 | 4 | 0 | 0 | 0 | 3 |
| Dipyridamole | 8 | 8 | 2 | 0 | 5 | 1 | 0 |
| Sulfinpyrazone | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| Belinostat | 8 | 8 | 2 | 1 | 2 | 3 | 0 |
| Caffeine | 12 | 10 | 4 | 1 | 2 | 3 | 2 |
| Alpelisib | 8 | 3 | 1 | 0 | 2 | 0 | 5 |

### WEAK

| Compound | Citations | Indexed | Both | Compound only | Lung only | Neither | Not indexed |
|---|---|---|---|---|---|---|---|
| Dapsone | 4 | 1 | 1 | 0 | 0 | 0 | 3 |
| Benzbromarone | 3 | 1 | 0 | 0 | 1 | 0 | 2 |
| Methacholine | 3 | 2 | 0 | 0 | 1 | 1 | 1 |
| Amantadine | 8 | 5 | 0 | 0 | 1 | 4 | 3 |
| Gemfibrozil | 2 | 2 | 0 | 0 | 2 | 0 | 0 |
| Olanzapine | 7 | 4 | 1 | 0 | 2 | 1 | 3 |

Amantadine is the one worth a look: 5 indexed citations, none with both headings, 4 with
neither. Its WEAK verdict is not supported by anything an outside catalogue says those
records are about.

### Reading the qualifiers

Subheadings say which aspect of a topic a paper covers, and two STRONG passes change
character once they are read.

PMID 43047343 is a pharmacovigilance study of neurotoxicity from ALK inhibitors.
Neurotoxicity Syndromes is a major topic and every drug heading in it carries the
qualifier adverse effects. It is cited as supporting evidence for brigatinib, and it is
brigatinib's only indexed citation. PMID 42849684 is a drug-drug interaction and dosing
model for rivaroxaban, cited for ceritinib, and PMID 42462551 is a fluorescence probe
paper. Of ceritinib's four passes, one is an efficacy study, the ALK-degrading iridium
complex.

## The same record, judged two ways

Across the judged corpus of 507 records, 45 are used for more than one compound and 8 of
those carry different stances. Taking all 45: 31 are not indexed, 13 carry no heading for
any of the compounds sharing them, and exactly 1 carries headings for all of them. **In
no shared record do the headings distinguish the compounds the way the stances do.**

The one record with headings for both is PMID 43047343, the ALK neurotoxicity study. It
carries headings for brigatinib and for ceritinib, and was judged supporting for
brigatinib and opposing for ceritinib. Nothing in its subject matter separates them, and
its qualifiers say adverse effects throughout, so the supporting reading is the harder
one to defend.

PMID 37351994, the glucocorticoid receptor pathway paper, is judged supporting for
flunisolide and opposing for halcinonide. Its headings are Adenocarcinoma of Lung and
Lung Neoplasms, with **no heading for either compound**. It is a class-level record about
the receptor, so it cannot distinguish two corticosteroids, and opposite stances from it
are not supported by what the record is about. PMID 42129321, judged supporting for
ospemifene and opposing for quinestrol, has the same shape. The other two ospemifene and
quinestrol pairs are supports against irrelevant rather than opposite stances, but again
with no heading for either compound.

## The eleven with no evidence, searched by heading and then read

For each compound PubMed was searched by subject heading, the compound's own heading
combined with Lung Neoplasms exploded, meaning the search also
returns records carrying any heading below it in the hierarchy, independently of any query the
agent wrote. Every one of the 36 compounds has a heading of its own, so none is
unsearchable, though armodafinil's is not its own: it is indexed under the
descriptor Modafinil, a descriptor being a main heading in the vocabulary, which covers both
enantiomers and cannot separate them.

Two structural cautions. A heading search returns only indexed records, while the agent's
citations skew heavily to unindexed 2026 papers, so a low overlap is partly built into
the comparison. And co-occurrence of two headings is not evidence, as the calibration
above showed, so for every record the search returned I read its title, its publication
type and the qualifiers on its lung heading. The right-hand column below is that reading,
which is my judgement rather than a mechanical result, and anyone who wants to check it
has the records in `missed_records.json`.

| Compound | Both headings | Agent got | In both | Not retrieved | Dropped by verifier | What the unretrieved records actually are |
|---|---|---|---|---|---|---|
| Halcinonide | 0 | 16 | 0 | 0 | 0 | nothing exists |
| Buflomedil | 0 | 16 | 0 | 0 | 0 | nothing exists |
| Pretomanid | 0 | 16 | 0 | 0 | 0 | nothing exists |
| Flunisolide | 0 | 17 | 0 | 0 | 0 | nothing exists |
| Quinestrol | 0 | 16 | 0 | 0 | 0 | nothing exists |
| Travoprost | 0 | 15 | 0 | 0 | 0 | nothing exists |
| Ospemifene | 1 | 8 | 0 | 1 | 0 | one preclinical cancer-vaccine immune study |
| Armodafinil | 4 | 16 | 4 | 0 | 4 | fatigue in lung cancer patients, and one PK study |
| Probucol | 5 | 16 | 0 | 5 | 0 | lung metastasis of breast cancer, and one chemoprevention study |
| Pyrazinamide | 9 | 24 | 2 | 7 | 1 | tuberculosis in lung cancer patients, and one cytotoxicity study |
| Capecitabine | 153 | 24 | 0 | 153 | 0 | 114 are lung metastases from other primaries; 9 are NSCLC phase II trials |

**For six of the eleven the absence is real.** Halcinonide, buflomedil, pretomanid,
flunisolide, quinestrol and travoprost have no indexed record anywhere catalogued as
being about the compound and about lung cancer. The pipeline was right and the headline
claim holds for them.

**Armodafinil is neither a retrieval nor a verification failure, once the records are
read.** All four records the heading search returns were retrieved and all four were
discarded by the keyword verifier, which looked like a verifier failure on counts alone.
Reading them, three are modafinil for cancer-related fatigue in lung cancer patients,
including a placebo-controlled trial and an editorial about it, and the fourth is a phase
I study of modafinil's effect on lorlatinib pharmacokinetics in healthy volunteers. None
is evidence of antitumour activity. The verifier was right to drop them.

**Probucol's unretrieved records cannot be blamed on the page size at all,** since its
drug-name query returned zero records, so there was nothing to truncate. Its five records
are four nanoformulation studies of lung metastasis from breast cancer and one 1995
chemoprevention study of benzo[a]pyrene-induced lung tumorigenesis. Pyrazinamide's query
did return eight records, so truncation applies there, but what the search finds does not
reward deeper retrieval: eight of its nine are tuberculosis papers in patients who also
had lung cancer, and the ninth is a 1994 study of pyrazinamide as a benzamide analogue
enhancing cyclophosphamide cytotoxicity. Neither set supports treatment of established
lung adenocarcinoma, so both INSUFFICIENT verdicts survive the check.

**Ospemifene's single unretrieved record is relevant but thin.** PMID 27922937 carries
Lung Neoplasms with the qualifier drug therapy and is titled "Repurposing ospemifene for
potentiating an antigen-specific immune response". Reading it, it is a preclinical study
of ospemifene as an immune modulator alongside a peptide cancer vaccine, not a study of
ospemifene against lung tumour cells. A reader could reasonably count it as weak
mechanistic support, so the verdict is defensible but not untouched.

**Capecitabine is a genuine retrieval failure, though smaller than the raw count
suggests.** Of the 153 records, 114 carry Lung Neoplasms/secondary, meaning lung
metastases from colorectal or breast primaries, which is capecitabine's actual indication
and not evidence about lung adenocarcinoma. Reading the remaining 39, there are **9 phase
II trials of capecitabine combinations in advanced NSCLC**, published between 2003 and
2013, plus thymidine phosphorylase and DPD expression work in lung tumours. The pipeline
retrieved 24 records for capecitabine and none of those 9. The mechanism was then tested rather than assumed. Running the agent's own round-1 query,
`"CAPECITABINE" AND ("lung adenocarcinoma" OR NSCLC OR "lung cancer")`, against PubMed
returns 116 records, and **all 9 of the trials are in that result set**. The query was
right; the agent kept only the first 8 records it returned, and those 8 are all from 2026
and 2025. So the cause is the page size and the order the results come back in, not the
wording of the query. One further caveat against calling the
verdict purely a page-size artifact: `STAGE2_RESULTS.md` records that capecitabine moves
from INSUFFICIENT_EVIDENCE to WEAK on the same records when the assessing step is given
whole abstracts instead of the first 600 characters, so the 600-character cap is also
holding it down.

The 8-record page size is not confined to the eleven. Across all 36 compounds the heading
search returns far more than the agent retrieved, including 2823 records for erlotinib,
235 for ceritinib, 202 for brigatinib, 153 for capecitabine, 94 for olaparib and 42 for
palbociclib. For drugs already approved in lung cancer this changes nothing, since they
were going to be STRONG on any sample. For a borderline compound, as capecitabine shows,
it decides the outcome.

## The six STRONG, against what each drug is approved for and what the line is

The screened line is A549. Cellosaurus (CVCL_0023) lists KRAS p.Gly12Ser homozygous,
STK11 p.Gln37Ter homozygous, and no reported TP53 variant. It lists **no EGFR, BRAF or ALK variation for the
parent line**, which is silence rather than a positive statement of
wild-type status; the EML4-ALK entry in its hierarchy is a separate engineered
derivative. The project's own `docs/archive/lab-notebook.md` already records A549 as EGFR wild-type and
KRAS G12S.

Indications are from labels on DailyMed, read 20 December 2026. One qualification: the
current brand TARCEVA label was not reachable, so erlotinib's row comes from a 2021
generic label, which does carry the EGFR mutation requirement. The other five are current
brand labels.

| Compound | Approved for | Genotype the label requires | Matches A549 |
|---|---|---|---|
| Encorafenib (BRAFTOVI) | melanoma, colorectal cancer, **metastatic NSCLC**, all in combination | BRAF V600E, with an explicit limitation of use against wild-type BRAF NSCLC | No |
| Erlotinib | metastatic NSCLC, pancreatic cancer | EGFR exon 19 deletion or L858R | No |
| Olmutinib | **not FDA approved, no US label exists** | reported Korean approval in 2016 for T790M-positive NSCLC, which I could not confirm from a regulatory primary source | No |
| Ceritinib (ZYKADIA) | metastatic NSCLC | ALK-positive | No |
| Palbociclib (IBRANCE) | breast cancer only, three indications | HR-positive, HER2-negative or HER2-positive | No |
| Brigatinib (ALUNBRIG) | metastatic NSCLC | ALK-positive | No |

Two corrections to the reading the coordinator offered. Erlotinib, olmutinib, ceritinib
and brigatinib are indeed EGFR or ALK agents whose strong lung literature is close to
guaranteed, so they behave as positive controls. But **encorafenib now carries an FDA
indication in metastatic NSCLC itself**, in combination with binimetinib, so it is not
repurposing either, and its label states explicitly that it is not indicated in wild-type
BRAF NSCLC. Palbociclib is the only one of the six with no lung indication at all.

Olmutinib is also not an approved drug in the United States. DailyMed has no label for
it. A Korean approval for T790M-positive NSCLC in 2016 is reported, but only from a
secondary source, and a Korean safety alert over toxic epidermal necrolysis followed the
same year. A screen described as repurposing approved drugs should probably not carry it.

### Does each compound's evidence concern a genotype A549 has

Headings cover only the 29 indexed citations, so all 51 were also pattern-searched in the
cached abstracts, which exist for every one. That search is mechanical; the judgements I
draw from it below are not.

Encorafenib is unambiguous. All nine of its citations name BRAF, four of them are BRAF
V600E phase II trials or companion diagnostics, and none names KRAS or A549. This is the
binimetinib trap exactly: real, strong, clinical evidence in a mutation A549 does not
have. Erlotinib names EGFR in five of eight, the other three being a ramucirumab
pharmacokinetics study, a nanoparticle spectroscopy paper and a national precision
oncology survey, none of which names a driver; KRAS appears nowhere. Ceritinib names ALK
in ten of eleven, the eleventh being an EGFR inhibitor paper, and brigatinib names ALK in
all eight. Neither names KRAS anywhere.

Olmutinib is the one partial exception among the five kinase inhibitors. Six of its seven
citations are EGFR T790M resistance work, but PMID 38003971 tested olmutinib and
poziotinib in A549 cells directly, at 1, 2.5 and 5 micromolar, and reports reduced
proliferation. That is the only citation in the whole STRONG tier whose experiment was
run on the screened line, and it is a point in olmutinib's favour that the verdict file
does not make explicit. Its framing is still EGFR-mutant NSCLC.

Palbociclib does not fit the pattern at all. Its evidence is about CDK4 and CDK6 rather
than a driver A549 lacks, and two of its citations do touch A549's own genotype: PMID
41436723 carries the KRAS heading but is pancreatic cancer, so it is the wrong tissue
rather than the wrong genotype, and PMID 41845230 is a computational drug-response method
paper whose lung adenocarcinoma case study names KRAS, EGFR and STK11. A third, PMID
42341570, tests new beta-carboline compounds in A549 with palbociclib as the comparator
they outperform, which is close to the opposite of support.

So for four of the six, every citation that names a genotype names BRAF, EGFR or ALK and
none names KRAS: real papers about a disease subtype that is not the one screened.
Olmutinib is the same with one genuine A549 experiment inside it. Palbociclib's problem is
not the genotype but that its evidence is thin, in the wrong tissue, or about palbociclib
as a benchmark rather than a candidate.

### One extra signal, outside the fixed rule

MeSH has a heading for the cell line itself, A549 Cells, and since it was not part of the
rule fixed in advance it is reported separately. Across the verdict file, 11 citations
carry it, all of them in the PLAUSIBLE tier, spread over caffeine, etoricoxib,
chloramphenicol, quinidine, olaparib, dipyridamole, belinostat and alpelisib. **None of
the 29 indexed STRONG citations carries it.** The olmutinib A549 experiment above is
indexed and still lacks the heading, which is a good illustration of why a missing heading
is not proof: the indexers recorded that paper as being about EGFR and lung neoplasms and
left the cell line out.

## What this does and does not establish

It establishes that the top three tiers order correctly against an external catalogue,
STRONG above PLAUSIBLE above WEAK, with INSUFFICIENT too small to place; that
six of the eleven absences are real and that armodafinil's, probucol's and pyrazinamide's
also survive once the records are read, that capecitabine's rests on 9 unretrieved NSCLC trials
that its own query does return and that an 8-record page size cut off, that no shared record's headings justify the opposite
stances taken from it, and that the STRONG verdicts rest almost entirely on
evidence in genotypes A549 is not recorded as having.

It does not establish that any verdict is correct. A heading says what a paper is about,
not which way it points, a third of the citations have no headings at all, and about half
of those that do were indexed by algorithm rather than by a person.
