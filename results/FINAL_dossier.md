# Evidence dossier for the selected candidates

Produced by the graph loop, not the single pass. On the 54-drug panel the loop scored worse as a classifier and kept fewer verified citations (152 against 237); it was used here because a shortlist asks what else is out there rather than asking for a label. See the README.

**STRONG means strong published literature about this drug in lung cancer. It does not mean a good bet in this cell line.** A known lung drug the selector happened to pick will draw STRONG on its own clinical literature and still say nothing about A549, and support that rests on a resistance mechanism or a rare mutation is recorded in the caveat field rather than in the verdict. Read both.

**The verdict label is an annotation, not the finding.** The evaluation showed the loop's weakness is confidence rather than search: it surfaces the right papers and then over-commits on the label. Read the citations and judge the degree yourself.

Where a pass was run with `--use-targets`, sources are split into those that name the compound and those that name only its curated target. The second group is weaker: it says the target matters in lung adenocarcinoma, not that this drug does anything.

## BINIMETINIB

Mechanism class: MEK inhibitor
Verdict (annotation only): **STRONG** -- 5 verified citations, 3 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Binimetinib is a MEK inhibitor acting downstream of BRAF in the MAPK pathway, and its combination with the BRAF inhibitor encorafenib is approved for BRAF^V600E-mutant metastatic NSCLC based on the PHAROS trial, with confirmatory activity in the IFCT-1904 ENCO-BRAF and OCEAN II phase 2 studies [1][2]. MAPK reactivation is also a clinically relevant resistance mechanism in lung cancer, as acquired BRAF alterations arise in ~3% of EGFR-mutant NSCLC progressing on osimertinib and have been targeted with encorafenib plus binimetinib added to osimertinib, while MEK inhibition with binimetinib has been explored in KRAS-mutant NSCLC where FGFR upregulation drives MEKi resistance [4][5].

CAVEAT: The cited evidence is for "NSCLC" generally and is driven by BRAF^V600E (2–3% of cases) rather than lung adenocarcinoma biology as a whole; in the more common KRAS-mutant setting, binimetinib's single-agent benefit is unproven and the cited work addresses resistance rather than efficacy [5].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43110490/
- https://pubmed.ncbi.nlm.nih.gov/42612509/
- https://europepmc.org/article/PMC/PMC13579456
- https://pubmed.ncbi.nlm.nih.gov/42751032/
- https://pubmed.ncbi.nlm.nih.gov/42149426/


## OLANZAPINE

Mechanism class: dopamine receptor antagonist|serotonin receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 3 verified citations, 12 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The retrieved olanzapine sources address only supportive care roles — appetite/body weight improvement in non-small cell lung cancer cachexia [2] and antiemetic use during cancer treatment with incidental mood effects [3] — neither of which describes an effect on lung adenocarcinoma tumor biology. The one source reporting antipsychotic suppression of lung cancer cell tumorigenesis concerns aripiprazole, a different agent, and cannot be used to infer olanzapine's actions [1].

CAVEAT: Antipsychotics as a class (including atypicals) have been proposed as drug-repositioning candidates in lung cancer [1], so a shared dopaminergic/off-target antiproliferative mechanism for olanzapine may exist but is simply not captured in these retrieved sources.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43132560/
- https://pubmed.ncbi.nlm.nih.gov/42240544/
- https://pubmed.ncbi.nlm.nih.gov/43149066/


## FEXOFENADINE

Mechanism class: histamine receptor antagonist
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 5 rejected by the verifier, 3 retrieval round(s)

**1 retrieval round(s) failed outright**, so this assessment rests on an incomplete search and should be rerun.

VERDICT: PLAUSIBLE

MECHANISM: Fexofenadine has been shown in vitro to induce ROS-dependent mitochondrial dysfunction and apoptosis while suppressing pro-survival PI3K/AKT and MAPK signaling in A549 lung cancer cells, a lung adenocarcinoma-derived line [1]. Its target, the histamine H1 receptor, is an actionable GPCR whose signaling supports tumor cell biology in adenocarcinoma, providing a rationale for repurposing approved H1-antihistamines in oncology [3].

CAVEAT: The supporting evidence is a single in vitro study using supraphysiologic exposures in one cell line [1], with no in vivo, clinical, or lung adenocarcinoma genetic-association data; fexofenadine is poorly cell-permeant (a P-glycoprotein substrate with low tissue penetration), so the observed effects may be off-target and unattainable at clinical plasma concentrations, and the HRH1 overexpression evidence comes from pancreatic, not lung, tumors [3].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42449698/
- https://pubmed.ncbi.nlm.nih.gov/42108863/
- https://pubmed.ncbi.nlm.nih.gov/42524585/


## SELINEXOR

Mechanism class: exportin antagonist
Verdict (annotation only): **STRONG** -- 3 verified citations, 9 rejected by the verifier, 3 retrieval round(s)

VERDICT: STRONG

MECHANISM: Selinexor's target XPO1 is frequently overexpressed in NSCLC, where it drives cytoplasmic mislocalization and functional inactivation of tumor suppressors such as p53, FOXO, and RB involved in cell cycle control, apoptosis, and DNA repair, making it a resistance-associated therapeutic target in lung cancer [3]. Selinexor itself has been tested directly in KRAS G12C-mutant NSCLC cells and xenografts, where XPO1 inhibition (acting on Ran-GTP/AURKA-linked signaling implicated in sotorasib resistance) produced anticancer effects in combination with sotorasib [1].

CAVEAT: The supporting data are preclinical (cell lines and mouse xenografts) and framed around NSCLC/KRAS G12C rather than lung adenocarcinoma histology specifically, with no retrieved clinical evidence that selinexor produces benefit in lung adenocarcinoma patients.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42607542/
- https://pubmed.ncbi.nlm.nih.gov/41574242/
- https://pubmed.ncbi.nlm.nih.gov/41440011/


## ALPELISIB

Mechanism class: PI3K inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 2 verified citations, 6 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Alpelisib's target pathway, PI3K/AKT signaling, is implicated as a driver of malignant progression in non-small cell lung cancer, where a subtype-associated regulator (CALB1) was shown to act through this axis [1]. Class IA PI3K isoforms, including p110α, are also pursued as therapeutic targets in lung cancer more broadly, with isoform-directed p110α inhibition producing measurable transcriptional effects in PIK3CA-altered lung cancer cells [2].

CAVEAT: Neither retrieved source actually studies alpelisib, and the only p110α-directed pharmacology shown is in small-cell (not adenocarcinoma) cells with a different compound whose isoform attribution the authors themselves call unresolved [2]; the NSCLC pathway evidence [1] is correlative/computationally nominated and not adenocarcinoma-specific, so the link rests on target-class inference rather than direct drug–disease data.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42999431/
- https://pubmed.ncbi.nlm.nih.gov/43038756/


## ERLOTINIB

Mechanism class: EGFR inhibitor
Verdict (annotation only): **STRONG** -- 2 verified citations, 14 rejected by the verifier, 3 retrieval round(s)

**1 retrieval round(s) failed outright**, so this assessment rests on an incomplete search and should be rerun.

VERDICT: STRONG

MECHANISM: Erlotinib is a first-generation tyrosine kinase inhibitor of EGFR, a receptor tyrosine kinase whose aberrant overactivation drives proliferation and growth signaling in non-small cell lung cancer [2]. It is approved for advanced NSCLC harboring EGFR mutations, and a durable complete response has been documented in a patient with EGFR-mutant metastatic lung adenocarcinoma treated with such TKIs [1].

CAVEAT: The direct clinical support here rests on a single case report [1] plus a review [2]; efficacy is confined to the EGFR-mutant subset of lung adenocarcinoma, so the mechanistic link does not generalize to EGFR-wild-type disease, and acquired resistance limits durability.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42249509/
- https://pubmed.ncbi.nlm.nih.gov/40194950/


## BAZEDOXIFENE

Mechanism class: selective estrogen receptor modulator (SERM)
Verdict (annotation only): **PLAUSIBLE** -- 2 verified citations, 12 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Bazedoxifene is a SERM that additionally blocks IL6/IL6R/GP130 signaling by preventing IL6-induced GP130 homodimerization, and in NSCLC cells (A549, a lung adenocarcinoma line) it reduced cell viability, colony formation, and migration while enhancing paclitaxel and gemcitabine efficacy [2]. The GP130/IL6ST axis is mechanistically relevant to lung cancer biology, as IL11 signaling through IL11RA/IL6ST drives PI3K/Akt/NF-κB–dependent MMP12 upregulation and metastatic migration in NSCLC [1].

CAVEAT: The supporting evidence is limited to in vitro cell-line experiments with no in vivo or clinical data in lung adenocarcinoma, and the observed antiproliferative effects could stem from off-target or estrogen-receptor-mediated activity rather than GP130 inhibition.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42276992/
- https://pubmed.ncbi.nlm.nih.gov/39152779/


## DIPYRIDAMOLE

Mechanism class: phosphodiesterase inhibitor
Verdict (annotation only): **WEAK** -- 1 verified citations, 15 rejected by the verifier, 2 retrieval round(s)

VERDICT: WEAK

MECHANISM: The only retrieved source establishes that adenosine metabolism and adenosine receptor signaling play a role in lung cancer biology and that adenosine receptors are being explored as drug targets in non-small cell lung cancer [1]. No retrieved source addresses dipyridamole itself, so any link rests on the general relevance of adenosine pathway biology to NSCLC rather than on demonstrated drug action in lung adenocarcinoma [1].

CAVEAT: The pathway-level relevance of adenosine signaling in NSCLC [1] does not establish that dipyridamole engages that pathway in a tumor-relevant way; its effects on extracellular adenosine, platelets, or vasculature could be irrelevant or even opposite in direction to the receptor-targeting strategies described, and no retrieved evidence connects the drug to lung adenocarcinoma specifically.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38166368/


## GALANTAMINE

Mechanism class: acetylcholinesterase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 7 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: No retrieved source addresses galantamine, its target (acetylcholinesterase/nicotinic receptors), or any link to lung adenocarcinoma biology; the single available source concerns extraction optimization and assorted bioactivities of apricot fruit extracts, including generic anticholinesterase and antiproliferative assays, not galantamine or lung adenocarcinoma [1]. No mechanistic claim connecting this drug to lung adenocarcinoma can be supported from the provided evidence [1].

CAVEAT: Absence of retrieved evidence is not evidence of absence — cholinergic signaling (e.g., nicotinic acetylcholine receptor and acetylcholine autocrine loops) has been discussed in lung cancer biology generally, so a real mechanistic link could exist but simply was not captured by this retrieval.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41372461/


## SAQUINAVIR

Mechanism class: HIV protease inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 1 verified citations, 20 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Claudin-2 is a tight junction protein highly expressed in lung adenocarcinoma that contributes to chemoresistance, and structure-based virtual screening predicted that saquinavir binds the second extracellular loop of CLDN2 [1]. Consistent with this prediction, saquinavir reduced CLDN2 expression in human lung adenocarcinoma cells, a screening endpoint selected for its ability to enhance anticancer drug-induced cytotoxicity [1].

CAVEAT: The evidence rests on a single in vitro/in silico screening study with no in vivo, clinical, or independent target-validation data, and saquinavir's known pharmacology is HIV protease inhibition, so the CLDN2 effect could be off-target, indirect, or an artifact of high-concentration cytotoxicity rather than a genuine lung adenocarcinoma mechanism.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42081994/


## EVEROLIMUS

Mechanism class: mTOR inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The single retrieved source describes a pulmonary carcinoid with a KRAS G12C mutation treated with sotorasib and makes no mention of everolimus, mTOR/PI3K signaling, or any pharmacological target of everolimus [1]. No retrieved target-disease association scores or mechanistic data link everolimus to lung adenocarcinoma biology, so no mechanism can be asserted from these sources.

CAVEAT: This reflects a retrieval gap rather than true absence of a link — everolimus has a well-defined molecular target whose pathway could be relevant to lung adenocarcinoma, but none of the permitted sources document it, so a genuine mechanistic association may exist and simply be unrepresented here.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42630346/


## NOREPINEPHRINE

Mechanism class: adrenergic receptor agonist
Verdict (annotation only): **WEAK** -- 1 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: Sympathetic nerves innervate lung adenocarcinoma tissue, a brain–lung neural circuit was traced to the superior cervical ganglion, and pulmonary sympathetic denervation/aerobic exercise suppressed LUAD invasion, implicating sympathetic neurotransmission in tumor invasiveness [1]. Norepinephrine is the principal effector of this sympathetic outflow, so adrenergic signaling is a mechanistically adjacent axis — but the retrieved source does not itself report norepinephrine measurements or administration [1].

CAVEAT: The link is inferential: no retrieved source shows norepinephrine (or adrenergic receptor agonism/blockade) directly altering lung adenocarcinoma cells, and the denervation phenotype could be mediated by co-released neuropeptides (e.g., NPY, ATP) or indirect systemic/immune effects rather than norepinephrine itself.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43058594/


## VORINOSTAT

Mechanism class: HDAC inhibitor
Verdict (annotation only): **WEAK** -- 1 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: Dysregulated histone modification is implicated in non-small cell lung cancer biology, which includes adenocarcinoma, and is proposed as a therapeutic target class in that disease [1]. However, none of the retrieved sources mention vorinostat or document its specific pharmacologic action, so the link here rests only on the general relevance of chromatin-modifying enzymes to lung adenocarcinoma [1], not on drug-specific evidence.

CAVEAT: The sole retrieved source does not mention vorinostat at all, so the inference that this drug engages the histone-modification axis relevant to lung adenocarcinoma is an unverified assumption; class-level relevance of chromatin targets also does not establish that this agent has activity or clinical benefit in lung adenocarcinoma.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/34769131/


## BUFLOMEDIL

Mechanism class: adrenergic receptor antagonist|calcium channel blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ARMODAFINIL

Mechanism class: unannotated
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## SULFINPYRAZONE

Mechanism class: uricosuric blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PARICALCITOL

Mechanism class: vitamin D receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PREDNICARBATE

Mechanism class: phospholipase activator
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## MEFLOQUINE

Mechanism class: adenosine receptor antagonist|hemoglobin antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PHENACEMIDE

Mechanism class: sodium channel blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## BIMATOPROST

Mechanism class: prostanoid receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## THIOTHIXENE

Mechanism class: dopamine receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PROCARBAZINE

Mechanism class: monoamine oxidase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## METAXALONE

Mechanism class: muscle relaxant
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 12 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PROPIVERINE

Mechanism class: acetylcholine receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## DOCOSANOL

Mechanism class: lipase clearing factor inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## NATAMYCIN

Mechanism class: fungal ergosterol inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## TELITHROMYCIN

Mechanism class: bacterial 30S ribosomal subunit inhibitor|bacterial 50S ribosomal subunit inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ELIGLUSTAT

Mechanism class: glycosyl transferase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 13 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## DOCUSATE

Mechanism class: laxative
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 23 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ENASIDENIB

Mechanism class: isocitrate dehydrogenase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## VILOXAZINE

Mechanism class: norepinephrine reuptake inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## HEXETIDINE

Mechanism class: local anesthetic
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## OXPRENOLOL

Mechanism class: adrenergic receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PIPOBROMAN

Mechanism class: DNA alkylating agent
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PIRACETAM

Mechanism class: acetylcholine receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.
