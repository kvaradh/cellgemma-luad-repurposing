# Evidence dossier for the selected candidates

Produced by the graph loop, not the single pass. The loop is the worse classifier and the better evidence gatherer; a shortlist needs the second. See the README.

**The verdict label is an annotation, not the finding.** The evaluation showed the loop's weakness is confidence rather than search: it surfaces the right papers and then over-commits on the label. Read the citations and judge the degree yourself.

Where a pass was run with `--use-targets`, sources are split into those that name the compound and those that name only its curated target. The second group is weaker: it says the target matters in lung adenocarcinoma, not that this drug does anything.

## GALANTAMINE

Mechanism class: acetylcholinesterase inhibitor
Verdict (annotation only): **WEAK** -- 11 verified citations, 4 rejected by the verifier, 2 retrieval round(s)

VERDICT: WEAK

MECHANISM: Galantamine's targets are mechanistically embedded in lung adenocarcinoma biology — ACHE appears in network-pharmacology and prognostic gene analyses of NSCLC/LUAD [8][11], and nicotinic receptor subunits are functionally pro-tumorigenic, with α5-nAChR (CHRNA5) driving chronic stress-induced LUAD progression via FOXM1 [9] and CHRNA7 showing expression/methylation and prognostic associations across tumors including the tumor immune microenvironment [10]. The only drug-level clinical evidence is for the acetylcholinesterase-inhibitor class as a whole, where long-term use showed no significant overall increase in lung cancer risk (aHR 1.198, 95% CI 0.765–1.774) [5]; remaining retrieved reports mention galantamine only as an assay reference standard for anticholinesterase activity in plant/fungal extract screens, not as an agent tested in lung cancer [1][2][3][4][7].

CAVEAT: The target-level links come from papers that never tested galantamine, and the one class-level epidemiological study was essentially null [5]; inferring that galantamine modulates LUAD biology from ACHE/CHRNA involvement alone is an unvalidated leap, especially since galantamine is a weak, reversible AChE inhibitor whose nicotinic allosteric potentiation could in principle act opposite to the tumor-suppressive direction implied by α5-nAChR knockdown [9].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41372461/
- https://pubmed.ncbi.nlm.nih.gov/40365039/
- https://pubmed.ncbi.nlm.nih.gov/40089557/
- https://pubmed.ncbi.nlm.nih.gov/39512543/
- https://pubmed.ncbi.nlm.nih.gov/35241672/
- https://pubmed.ncbi.nlm.nih.gov/32472188/
- https://pubmed.ncbi.nlm.nih.gov/30169542/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/42973480/ (kept for `ACHE`)
- https://pubmed.ncbi.nlm.nih.gov/42947604/ (kept for `CHRNA5`)
- https://pubmed.ncbi.nlm.nih.gov/42292701/ (kept for `CHRNA7`)
- https://pubmed.ncbi.nlm.nih.gov/42180928/ (kept for `ACHE`)


## DIPYRIDAMOLE

Mechanism class: phosphodiesterase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 9 verified citations, 14 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Dipyridamole acts on lung adenocarcinoma cells largely as a transport/second-messenger modulator — it inhibits MRP-mediated prostanoid efflux (PGE2, PGF2α, TXB2) in A549 human lung adenocarcinoma cells [6], and as a PDE5/cGMP-pathway inhibitor it alters cellular uptake and cytotoxicity of chemotherapeutics in lung cancer cells [7]. Consistent with a tumor-microenvironment-directed action, the dipyridamole-containing DBDx combination showed antitumor efficacy in xenografts and enhanced gefitinib activity in human NSCLC models [3,5], and adenosine-receptor signaling (the pathway dipyridamole perturbs via adenosine handling) is itself implicated in NSCLC biology [2].

CAVEAT: Most evidence is in A549/NSCLC cell lines and combination xenograft settings rather than lung adenocarcinoma-specific genetic or clinical validation, and no target–disease association scores were retrieved; the effects may reflect generic transporter/PDE pharmacology (and chemosensitization) rather than a disease-specific mechanistic link — note also that [9] supports only SLC29A1's role in NSCLC drug response, not dipyridamole's action on it.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38407953/
- https://pubmed.ncbi.nlm.nih.gov/38166368/
- https://pubmed.ncbi.nlm.nih.gov/33471533/
- https://pubmed.ncbi.nlm.nih.gov/28875417/
- https://pubmed.ncbi.nlm.nih.gov/25531414/
- https://pubmed.ncbi.nlm.nih.gov/23994649/
- https://pubmed.ncbi.nlm.nih.gov/23884568/
- https://pubmed.ncbi.nlm.nih.gov/11041023/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/22173087/ (kept for `SLC29A1`)


## ALPELISIB

Mechanism class: PI3K inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Alpelisib (BYL719) is a selective PI3Kα inhibitor with preclinical antitumor activity in PI3K-mutated non-small cell lung cancer, where PI3K pathway activation is frequent and targetable, though its efficacy is blunted by compensatory autophagy and is enhanced by autophagy inhibition [4][3]. PI3K/AKT signaling is independently implicated as a driver of malignant progression in NSCLC subtypes, supporting target relevance in this tumor context [2].

CAVEAT: The supporting data are preclinical and framed around "NSCLC" and PI3K-mutant models rather than lung adenocarcinoma specifically, so benefit may be restricted to the minority of PIK3CA-altered tumors and may not generalize to unselected LUAD.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43038756/
- https://pubmed.ncbi.nlm.nih.gov/42999431/
- https://pubmed.ncbi.nlm.nih.gov/41107133/
- https://pubmed.ncbi.nlm.nih.gov/41043199/
- https://pubmed.ncbi.nlm.nih.gov/40861802/
- https://pubmed.ncbi.nlm.nih.gov/40047238/
- https://pubmed.ncbi.nlm.nih.gov/39107782/
- https://pubmed.ncbi.nlm.nih.gov/38576565/


## ERLOTINIB

Mechanism class: EGFR inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Activating EGFR mutations (exon 19 deletions, L858R) are among the most common oncogenic drivers in NSCLC, and in lung adenocarcinoma models mutant EGFR sustains downstream PLCγ1–PKCα–AKT–mTORC1 signaling [8][6]. Erlotinib is an EGFR tyrosine kinase inhibitor administered at 150 mg daily to EGFR-mutated (e.g., L858R) advanced NSCLC patients in randomized phase 3 and real-world studies, directly engaging this driver pathway [4][1][7].

CAVEAT: The retrieved sources frame efficacy at the level of "EGFR-mutant NSCLC" rather than lung adenocarcinoma histology specifically, and they show erlotinib is now largely a comparator/later-line agent (ineffective against exon 20 insertions and superseded by osimertinib), so the mechanistic link is to the EGFR-mutant subset rather than to lung adenocarcinoma broadly [8][4].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43173839/
- https://pubmed.ncbi.nlm.nih.gov/43165040/
- https://pubmed.ncbi.nlm.nih.gov/43135495/
- https://pubmed.ncbi.nlm.nih.gov/43126165/
- https://pubmed.ncbi.nlm.nih.gov/43114294/
- https://pubmed.ncbi.nlm.nih.gov/43113446/
- https://pubmed.ncbi.nlm.nih.gov/43107001/
- https://pubmed.ncbi.nlm.nih.gov/43087681/


## NOREPINEPHRINE

Mechanism class: adrenergic receptor agonist
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Norepinephrine directly stimulated proliferation and EMT in lung cancer cells (H1975), acting through upregulation of PFKFB3, histone lactylation, and downstream NF-κB activation, modeling a stress-adrenergic signaling environment [3]. This is consistent with evidence that sympathetic innervation of the lung forms a brain–lung neural circuit whose disruption (superior cervical ganglionectomy, aerobic exercise) suppresses lung adenocarcinoma invasion [2], and with broader pulmonary neuroimmune crosstalk frameworks [4].

CAVEAT: The supporting mechanism rests largely on a single in vitro cell-line study [3] plus indirect denervation data [2]; no target–disease association scores or human/genetic evidence were retrieved, and adrenergic signaling may be a systemic stress modifier rather than a causal driver of lung adenocarcinoma, so a pharmacological agent given exogenously (e.g., as a vasopressor) may have no meaningful tumor-biology effect at clinical exposures.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43065539/
- https://pubmed.ncbi.nlm.nih.gov/43058594/
- https://pubmed.ncbi.nlm.nih.gov/42157854/
- https://pubmed.ncbi.nlm.nih.gov/41601146/
- https://pubmed.ncbi.nlm.nih.gov/41569981/
- https://pubmed.ncbi.nlm.nih.gov/41149497/
- https://pubmed.ncbi.nlm.nih.gov/40726025/
- https://pubmed.ncbi.nlm.nih.gov/40672589/


## VORINOSTAT

Mechanism class: HDAC inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Vorinostat (SAHA) is a pan-HDAC inhibitor, and HDACs are described as central epigenetic regulators in NSCLC, with SAHA shown to rewire lineage-specific transcriptional programs in LUAD-like cells (NCI-H1299) distinctly from LUSC-like cells, revealing subtype-specific vulnerabilities [8]. Vorinostat has been advanced into clinical testing in advanced NSCLC in combination with pembrolizumab [1], and HDAC inhibition synergizes with apoptosis/autophagy-inducing agents in NSCLC models [4].

CAVEAT: The LUAD-specific mechanistic data come from a single cell-line comparison [8], and the clinical NSCLC experience cited [1] is a small Phase I imaging-biomarker analysis rather than demonstrated LUAD efficacy, so transcriptomic "rewiring" may not translate into a therapeutically meaningful or adenocarcinoma-selective effect.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42794999/
- https://pubmed.ncbi.nlm.nih.gov/42386709/
- https://pubmed.ncbi.nlm.nih.gov/42062606/
- https://pubmed.ncbi.nlm.nih.gov/42062032/
- https://pubmed.ncbi.nlm.nih.gov/42016144/
- https://pubmed.ncbi.nlm.nih.gov/42001433/
- https://pubmed.ncbi.nlm.nih.gov/41731832/
- https://pubmed.ncbi.nlm.nih.gov/41593801/


## PIRACETAM

Mechanism class: acetylcholine receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 8 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: None of the retrieved sources mention piracetam or any effect of it on lung adenocarcinoma biology; the only link available is through the putative targets GRIA1/GRIA2, which appear in LUAD bioinformatic prognostic/signature analyses (e.g., propionate-metabolism, triaptosis, hypoxia-metabolic, and RNA-methylation writer gene models) [1][2][3][7] and in methylation profiling of apoptosis-associated genes in non-small cell lung cancer [6]. These target-level associations are correlative gene-signature findings and provide no evidence that piracetam engages these receptors in lung tissue or alters tumor behavior.

CAVEAT: GRIA1/GRIA2 may not even be genuine pharmacological targets of piracetam at therapeutic exposures (its AMPA-receptor modulatory action is weak and indirect), so the entire inferred chain could rest on a spurious target annotation; conversely, absence of retrieved evidence does not exclude an untested real effect.

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/43141107/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/43127375/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/42444878/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/42201688/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/41258524/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/40843670/ (kept for `GRIA2`)
- https://pubmed.ncbi.nlm.nih.gov/40529813/ (kept for `GRIA1`)
- https://pubmed.ncbi.nlm.nih.gov/39791348/ (kept for `GRIA1`)

**Every source here is target-level.** Nothing retrieved mentions this compound by name, so the mechanism is an inference from the target rather than an observation about the drug.


## OLANZAPINE

Mechanism class: dopamine receptor antagonist|serotonin receptor antagonist
Verdict (annotation only): **WEAK** -- 7 verified citations, 1 rejected by the verifier, 1 retrieval round(s)

VERDICT: WEAK

MECHANISM: The retrieved evidence places olanzapine in lung cancer care almost entirely as supportive therapy — as an antiemetic for chemotherapy-induced nausea [1][6], for cancer cachexia/appetite and weight in NSCLC [3], and for drug-induced psychosis or depression during treatment [7][1] — rather than acting on lung adenocarcinoma tumor biology. The only hints at a tumor-relevant mechanism are indirect: a retrospective cohort reporting improved immune parameters in lung cancer patients with anxiety/depression treated with olanzapine [5], and evidence that a different atypical antipsychotic, aripiprazole, suppresses lung cancer cell tumorigenesis [2], which suggests a possible class effect but says nothing specific about olanzapine.

CAVEAT: The immune-function association [5] is retrospective and confounded by psychological improvement, nutritional status and concurrent anticancer therapy, and extrapolating aripiprazole's in vitro antitumor activity [2] to olanzapine is unjustified since these drugs have distinct receptor pharmacology; no retrieved source demonstrates a direct olanzapine–lung adenocarcinoma molecular target.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43149066/
- https://pubmed.ncbi.nlm.nih.gov/43132560/
- https://pubmed.ncbi.nlm.nih.gov/42240544/
- https://pubmed.ncbi.nlm.nih.gov/41663276/
- https://pubmed.ncbi.nlm.nih.gov/41446305/
- https://pubmed.ncbi.nlm.nih.gov/41091406/
- https://pubmed.ncbi.nlm.nih.gov/40291168/


## PARICALCITOL

Mechanism class: vitamin D receptor agonist
Verdict (annotation only): **PLAUSIBLE** -- 7 verified citations, 9 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Paricalcitol is a vitamin D analogue that acts through VDR signaling, and VDR modulation has been shown to alter NSCLC biology — VDR expression is linked to gefitinib resistance via an EGFR/FASN loop, with 1,25-dihydroxyvitamin D3 inhibiting that resistance [3]. Paricalcitol itself has demonstrated tumor-directed activity in another adenocarcinoma context, potentiating 5FU/oxaliplatin-based chemotherapy and remodeling the extracellular matrix in pancreatic ductal adenocarcinoma [6][7], suggesting a transferable VDR-dependent stromal/chemosensitization mechanism.

CAVEAT: No retrieved source tests paricalcitol in lung adenocarcinoma at all; the link is inferred by chaining target-level NSCLC data [3] to drug-level data from a different tumor type [6][7], and VDR effects are notoriously context-dependent (in [3] the benefit required *decreased* VDR, which could mean a VDR agonist is ineffective or even counterproductive in LUAD).

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41015572/
- https://pubmed.ncbi.nlm.nih.gov/40386428/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/42585793/ (kept for `VDR`)
- https://pubmed.ncbi.nlm.nih.gov/40877163/ (kept for `VDR`)
- https://pubmed.ncbi.nlm.nih.gov/40872626/ (kept for `VDR`)
- https://pubmed.ncbi.nlm.nih.gov/40760541/ (kept for `VDR`)
- https://pubmed.ncbi.nlm.nih.gov/35328609/ (kept for `VDR`)


## BINIMETINIB

Mechanism class: MEK inhibitor
Verdict (annotation only): **STRONG** -- 7 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Binimetinib is a selective MEK1/2 inhibitor that blocks MAPK pathway signaling downstream of BRAF, and is approved in combination with encorafenib for BRAF V600E-mutant metastatic NSCLC based on the PHAROS trial [4][5], with BRAF V600E occurring in 2-3% of advanced NSCLC [1]. Independent prospective trials confirm activity of encorafenib plus binimetinib in BRAF V600E-mutant NSCLC [1][3], and MEK inhibition is also mechanistically relevant to KRAS-mutant NSCLC [7] and to acquired BRAF alterations driving osimertinib resistance in EGFR-mutant NSCLC [2].

CAVEAT: The cited trials enroll "NSCLC" broadly rather than histologically confirmed lung adenocarcinoma, and binimetinib's clinical benefit is always demonstrated in combination with a BRAF (or EGFR) inhibitor, so single-agent MEK inhibition may have limited efficacy in this disease.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43110490/
- https://pubmed.ncbi.nlm.nih.gov/42751032/
- https://pubmed.ncbi.nlm.nih.gov/42612509/
- https://pubmed.ncbi.nlm.nih.gov/42507094/
- https://pubmed.ncbi.nlm.nih.gov/42391424/
- https://pubmed.ncbi.nlm.nih.gov/42182717/
- https://pubmed.ncbi.nlm.nih.gov/42149426/


## EVEROLIMUS

Mechanism class: mTOR inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 7 verified citations, 1 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Everolimus is an mTOR inhibitor [4] and has been shown to inhibit proliferation and migration of A549 lung cancer cells, a lung adenocarcinoma-derived line, with everolimus-loaded albumin nanocarriers further reducing A549 viability [2]. Supporting the pathway rationale, mTOR inhibitors including everolimus were tested against pulmonary carcinoma cell lines on the basis of PI3K/AKT/mTOR activation [7], and everolimus's mTOR blockade also suppresses tumor angiogenesis in lung cancer models [4].

CAVEAT: The retrieved evidence is limited to in vitro/cell-line and non-human (canine) models with no clinical data showing everolimus benefit in lung adenocarcinoma patients, and A549 activity may reflect generic antiproliferative effects rather than a lung adenocarcinoma-specific dependency on mTOR.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42630346/
- https://pubmed.ncbi.nlm.nih.gov/41622447/
- https://pubmed.ncbi.nlm.nih.gov/41410376/
- https://pubmed.ncbi.nlm.nih.gov/41318139/
- https://pubmed.ncbi.nlm.nih.gov/40903666/
- https://pubmed.ncbi.nlm.nih.gov/40762824/
- https://pubmed.ncbi.nlm.nih.gov/40563640/


## ENASIDENIB

Mechanism class: isocitrate dehydrogenase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 7 verified citations, 2 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: IDH2 gain-of-function mutations drive 2-hydroxyglutarate–mediated DNA hypermethylation that blocks cellular differentiation and are associated with poor outcomes in NSCLC, providing a rationale for the IDH2 inhibitor enasidenib in this setting [1]. Clinical proof-of-concept is limited to a single reported IDH2-mutant NSCLC patient treated with enasidenib, in whom a differentiation syndrome occurred—pharmacodynamically consistent with on-target differentiating activity in a lung tumor [1]; separately, accumulation of D-/L-2-hydroxyglutarate has been documented in lung neuroendocrine tumor tissue, indicating that this metabolic axis is operative in lung cancer biology [4].

CAVEAT: The only drug-specific source is a single case report describing a toxicity, not antitumor efficacy, and IDH1/IDH2 mutations are vanishingly rare in lung adenocarcinoma (IDH1-mutant NSCLC was reportedly a first-in-literature event [7]), so the link may be mechanistically coherent but clinically irrelevant for the disease as a whole; none of the retrieved sources are specific to lung adenocarcinoma histology.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/39346744/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/42456541/ (kept for `IDH1`)
- https://pubmed.ncbi.nlm.nih.gov/41986521/ (kept for `IDH1`)
- https://pubmed.ncbi.nlm.nih.gov/41950604/ (kept for `IDH1`)
- https://pubmed.ncbi.nlm.nih.gov/41717185/ (kept for `IDH1`)
- https://pubmed.ncbi.nlm.nih.gov/41102000/ (kept for `IDH1`)
- https://pubmed.ncbi.nlm.nih.gov/40268596/ (kept for `IDH1`)


## SELINEXOR

Mechanism class: exportin antagonist
Verdict (annotation only): **STRONG** -- 6 verified citations, 2 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Selinexor inhibits exportin 1 (XPO1), which is frequently overexpressed in NSCLC and drives cytoplasmic mislocalization/inactivation of tumor suppressors such as p53, FOXO, and RB, making nuclear export a druggable dependency in lung cancer [3]. This dependency is particularly relevant in KRAS-mutant NSCLC, where XPO1 cooperates with Ran-GTP and selinexor shows anticancer activity combined with sotorasib in vitro and in xenografts [1], and where selinexor plus docetaxel has been formally evaluated in a phase I/II trial in previously treated advanced KRAS-mutant NSCLC [6].

CAVEAT: The retrieved sources frame the evidence at the level of NSCLC/KRAS-mutant disease rather than histologically confirmed lung adenocarcinoma, and the cited phase I/II trial abstract reports safety/tolerability as primary endpoints without efficacy results shown here, so clinical benefit in adenocarcinoma specifically remains unproven.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42607542/
- https://pubmed.ncbi.nlm.nih.gov/41574242/
- https://pubmed.ncbi.nlm.nih.gov/41440011/
- https://pubmed.ncbi.nlm.nih.gov/40481101/
- https://pubmed.ncbi.nlm.nih.gov/39887933/
- https://pubmed.ncbi.nlm.nih.gov/39651955/


## FEXOFENADINE

Mechanism class: histamine receptor antagonist
Verdict (annotation only): **PLAUSIBLE** -- 5 verified citations, 13 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Fexofenadine has been shown in vitro to induce ROS-dependent mitochondrial dysfunction and apoptosis while suppressing pro-survival PI3K/AKT and MAPK signaling in A549 lung cancer cells, with comparison against non-tumorigenic Beas-2B bronchial epithelium [1]. This is consistent with target-level evidence that HRH1 antagonism (by the related antihistamine loratadine) triggers autophagy-mediated apoptosis and deactivates JNK/p38/STAT3 signaling in lung adenocarcinoma cells and xenografts [5], though that study does not involve fexofenadine itself.

CAVEAT: The only direct fexofenadine evidence is a single in vitro cell-line study at likely supraphysiological concentrations with no in vivo or clinical anti-tumor data; fexofenadine's other appearances in the lung cancer literature are purely as a P-glycoprotein/pharmacokinetic probe substrate for TKI drug-interaction studies [3,4], not as a therapeutic agent, and the proposed ROS/PI3K/MAPK effects may be off-target and unrelated to HRH1.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42449698/
- https://pubmed.ncbi.nlm.nih.gov/42108863/
- https://pubmed.ncbi.nlm.nih.gov/38079095/
- https://pubmed.ncbi.nlm.nih.gov/30875094/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/39886963/ (kept for `HRH1`)


## PROCARBAZINE

Mechanism class: monoamine oxidase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 5 verified citations, 19 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Procarbazine is a cytotoxic alkylating-type agent whose cumulative dose in Hodgkin lymphoma chemotherapy is associated with treatment-related lung cancer, consistent with mutagenic damage to bronchopulmonary epithelium as the mechanistic link [5]. This carcinogenic association is strong enough that mustine/procarbazine exposure is used as an eligibility criterion for lung cancer screening in HL survivors, and alkylating-agent chemotherapy is recognized as a driver of second malignancies including lung cancer [3][4].

CAVEAT: The link is carcinogenic (procarbazine causes lung cancer) rather than a therapeutic target-disease mechanism in established lung adenocarcinoma, and none of the retrieved sources resolve risk by histological subtype or demonstrate procarbazine-specific effects on adenocarcinoma biology — the epidemiological signal is confounded by concurrent radiotherapy, other combination-regimen drugs, and smoking [5].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/39408743/
- https://pubmed.ncbi.nlm.nih.gov/38172159/
- https://pubmed.ncbi.nlm.nih.gov/37981893/
- https://pubmed.ncbi.nlm.nih.gov/27913498/
- https://pubmed.ncbi.nlm.nih.gov/11830608/


## BAZEDOXIFENE

Mechanism class: selective estrogen receptor modulator (SERM)
Verdict (annotation only): **STRONG** -- 5 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Bazedoxifene is a SERM that blocks IL6-induced GP130 homodimerization and thereby IL6/IL6R/GP130 signaling, and it reduced viability, colony formation, and migration in NSCLC cells (A549, H1299) while sensitizing them to paclitaxel and gemcitabine [2]; this pathway axis is relevant to lung cancer biology, as IL-6-family cytokine signaling through IL11RA/IL6ST(GP130) drives PI3K/Akt/NF-κB–dependent MMP12 expression and metastatic behavior in NSCLC [1]. Independently, bazedoxifene induces ROS-mediated mitochondrial dysfunction and inhibits p-STAT3/SOCS3 and KEAP1/NRF2 signaling to synergize with osimertinib in EGFR-driven NSCLC [4], and acts as an And1 degrader that reverses radioresistance and synergizes with PARP1 inhibition in NSCLC cells [3].

CAVEAT: All supporting data are preclinical (cell lines, a Drosophila EGFR lung tumor screen [5]) with no histology-specific adenocarcinoma clinical validation, and the multiple proposed mechanisms (GP130, STAT3, And1, ROS) may reflect off-target effects at supraphysiologic concentrations rather than a single disease-relevant target.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42276992/
- https://pubmed.ncbi.nlm.nih.gov/39152779/
- https://pubmed.ncbi.nlm.nih.gov/39072709/
- https://pubmed.ncbi.nlm.nih.gov/36646328/
- https://pubmed.ncbi.nlm.nih.gov/31217165/


## SULFINPYRAZONE

Mechanism class: uricosuric blocker
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Sulfinpyrazone acts as an inhibitor of the ABC efflux transporter MRP7/ABCC10, and pretreatment with it altered paclitaxel sensitivity in non-small cell lung cancer cells in which ABCC10 expression inversely correlated with paclitaxel sensitivity [2]. ABC-family efflux transporters are broadly implicated in acquired resistance of NSCLC lines (including the lung adenocarcinoma line A549) to taxanes and vinca alkaloids, providing a target-level rationale for transporter inhibition in this disease context [1][3].

CAVEAT: The link is to chemoresistance modulation, not to lung adenocarcinoma oncogenesis itself, and rests on a single in vitro pharmacological study [2]; sulfinpyrazone is a non-selective agent (also acting on urate transport and platelet function) with no retrieved clinical evidence of efficacy or achievable intratumoral concentrations in lung adenocarcinoma.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/18445659/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/19082471/ (kept for `ABCC1`)
- https://pubmed.ncbi.nlm.nih.gov/37913733/ (kept for `ABCC1`)


## MEFLOQUINE

Mechanism class: adenosine receptor antagonist|hemoglobin antagonist
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Mefloquine has been reported to induce ferroptosis in melanoma and lung cancer cells, reducing survival and colony formation in vitro and tumor growth in animal models [1]. Mechanistically, the drug is described as acting through an IFN-γ–STAT1–IRF1–LPCAT3 axis that promotes lipid peroxidation and thereby sensitizes tumors to anti-PD-1 immunotherapy [1].

CAVEAT: The single supporting study addresses "lung cancer" generically rather than lung adenocarcinoma specifically, and provides no validated molecular target of mefloquine linked to adenocarcinoma driver biology (no target–disease association scores were retrieved), so the link is preclinical and histology-nonspecific; the other two sources are unrelated to oncology [2][3].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38471712/
- https://pubmed.ncbi.nlm.nih.gov/34377151/
- https://pubmed.ncbi.nlm.nih.gov/17617844/


## THIOTHIXENE

Mechanism class: dopamine receptor antagonist
Verdict (annotation only): **WEAK** -- 3 verified citations, 13 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: The drug's principal target, DRD2, is expressed in alveolar epithelial cells and human lung tumours, and dopaminergic signalling inhibits tumour cell proliferation, xenograft growth and VEGF-driven angiogenesis, with DRD2/DAT1 polymorphisms associated with NSCLC risk [3]; mechanistically, DRD2 overexpression suppresses NSCLC proliferation and colony formation by inhibiting NF-κB signalling [2], and DRD2 also emerges as a lung-cancer-relevant node in network-pharmacology analyses [1]. No retrieved source tests THIOTHIXENE itself in lung adenocarcinoma, so any link rests entirely on target-level inference.

CAVEAT: The direction of effect is wrong for a DRD2 antagonist — if DRD2 activity is tumour-suppressive in NSCLC [2], blocking it with thiothixene would be predicted to promote rather than inhibit lung adenocarcinoma, and no cited evidence establishes that thiothixene engages DRD2 in lung tissue at clinically achievable exposures.

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/31275410/ (kept for `DRD2`)
- https://pubmed.ncbi.nlm.nih.gov/30114693/ (kept for `DRD2`)
- https://pubmed.ncbi.nlm.nih.gov/17175058/ (kept for `DRD2`)

**Every source here is target-level.** Nothing retrieved mentions this compound by name, so the mechanism is an inference from the target rather than an observation about the drug.


## SAQUINAVIR

Mechanism class: HIV protease inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Saquinavir was predicted by structure-based virtual screening to bind the second extracellular loop of claudin-2, a tight junction protein highly expressed in lung adenocarcinoma that drives chemoresistance, and it reduced CLDN2 expression and enhanced anticancer drug–induced cytotoxicity in cancer cells [1]. Consistent with direct antitumor activity in this histology, saquinavir was cytotoxic in A549 lung adenocarcinoma cells alone and in combination with 5-fluorouracil [2], and the HIV protease inhibitor class more broadly shows anticancer effects in NSCLC via Akt inhibition, ER stress, autophagy and apoptosis [3].

CAVEAT: All supporting data are in vitro (or xenograft for a different drug, nelfinavir [3]); the CLDN2 interaction rests partly on docking prediction, and saquinavir's cytotoxicity in A549 cells may reflect off-target or class-level effects at supraphysiologic concentrations rather than a specific lung adenocarcinoma mechanism, with no clinical evidence presented.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42081994/
- https://pubmed.ncbi.nlm.nih.gov/36293096/
- https://pubmed.ncbi.nlm.nih.gov/17785575/


## ELIGLUSTAT

Mechanism class: glycosyl transferase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Eliglustat's target, glucosylceramide synthase (UGCG), is mechanistically implicated in lung adenocarcinoma biology: pharmacologic GCS inhibition reduces the emergence of osimertinib-resistant colonies in EGFR-mutated NSCLC models [1], and UGCG-mediated ceramide glycosylation modulates ceramide-driven organelle stress and cell death [2]. UGCG-derived glycosphingolipids/gangliosides also regulate TGF-β-induced EMT in A549 lung adenocarcinoma cells, linking the pathway to tumor progression phenotypes [3].

CAVEAT: None of the retrieved sources test eliglustat itself — the NSCLC resistance data come from a different GCS inhibitor (venglustat) [1] — so eliglustat's tissue distribution, potency, and achievable intratumoral exposure may not translate, and UGCG loss has context-dependent effects (pro-EMT-suppressive in [3] versus pro-death-permissive in [2]) that could make the directionality of benefit uncertain.

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/43068729/ (kept for `UGCG`)
- https://pubmed.ncbi.nlm.nih.gov/42818015/ (kept for `UGCG`)
- https://pubmed.ncbi.nlm.nih.gov/36504224/ (kept for `UGCG`)

**Every source here is target-level.** Nothing retrieved mentions this compound by name, so the mechanism is an inference from the target rather than an observation about the drug.


## OXPRENOLOL

Mechanism class: adrenergic receptor antagonist
Verdict (annotation only): **WEAK** -- 3 verified citations, 7 rejected by the verifier, 2 retrieval round(s)

VERDICT: WEAK

MECHANISM: Target-level evidence indicates adrenergic signaling through ADRB1 drives T cell exhaustion and immune suppression in the lung cancer microenvironment, with ADRB1+ T cells linked to LUAD/LUSC progression and prognosis [2], and ADRB1 expression has been proposed as a tumor-suppressor-like prognostic biomarker across cancers including lung [3]. The only oxprenolol-specific lung cancer source concerns altered alpha-1-acid glycoprotein levels and drug protein binding in lung carcinoma patients, which is a pharmacokinetic observation rather than a tumor-biology mechanism [1].

CAVEAT: No retrieved source shows oxprenolol itself engaging ADRB1 in lung adenocarcinoma or altering tumor behavior; the mechanistic link is inferred purely from class/target biology, and [3] suggests ADRB1 may be protective, so blocking it could be directionally wrong [3].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/3203044/

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/42056648/ (kept for `ADRB1`)
- https://pubmed.ncbi.nlm.nih.gov/40379922/ (kept for `ADRB1`)


## BUFLOMEDIL

Mechanism class: adrenergic receptor antagonist|calcium channel blocker
Verdict (annotation only): **WEAK** -- 2 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: Buflomedil's putative link to lung adenocarcinoma rests entirely on its annotated target ADRA1A, which has been examined in lung cancer contexts through prognostic gene-signature and regulatory-variant association work [1][2]. Neither retrieved source mentions buflomedil, and neither establishes that pharmacological α1A-adrenoceptor blockade alters lung adenocarcinoma cell growth, so no drug-level mechanism can be asserted [1][2].

CAVEAT: The two sources were retained only as target-level evidence and their abstracts do not actually demonstrate that ADRA1A is a functional driver in lung adenocarcinoma (inclusion in a multi-gene signature or a GWAS-adjacent variant screen is correlative at best), so even the target link may be spurious — and buflomedil's vasoactive pharmacology is non-selective, making any attribution to ADRA1A unreliable.

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/37622313/ (kept for `ADRA1A`)
- https://pubmed.ncbi.nlm.nih.gov/34818854/ (kept for `ADRA1A`)

**Every source here is target-level.** Nothing retrieved mentions this compound by name, so the mechanism is an inference from the target rather than an observation about the drug.


## BIMATOPROST

Mechanism class: prostanoid receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: Bimatoprost's molecular target PTGFR was retained as a gene of interest in a ceRNA/differential-expression analysis of non-small cell lung cancer tissues, suggesting at most that this receptor appears among transcripts altered in NSCLC [1]. No retrieved source describes bimatoprost itself acting on lung adenocarcinoma cells, nor does any source establish that PTGFR agonism or antagonism changes tumor growth, so no drug-level mechanism can be asserted.

CAVEAT: The single available source is a bioinformatic screen that does not mention bimatoprost and provides no functional validation of PTGFR in lung adenocarcinoma, so even the target-level link may be an artifact of differential-expression noise; conversely, a genuine prostaglandin F2α–receptor mechanism could exist in literature not retrieved here.

Verified sources about the compound's target, which do **not** mention the compound. These are evidence about the target's role in lung adenocarcinoma, not about what this drug does:

- https://pubmed.ncbi.nlm.nih.gov/34714841/ (kept for `PTGFR`)

**Every source here is target-level.** Nothing retrieved mentions this compound by name, so the mechanism is an inference from the target rather than an observation about the drug.


## NATAMYCIN

Mechanism class: fungal ergosterol inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 3 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes PRDX1 as a thiol-dependent peroxidase with context-dependent roles in tumorigenesis, suppressing early transformation but promoting survival, proliferation and chemoresistance in advanced cancers [1]. No retrieved source links natamycin to PRDX1, to any other target, or to lung adenocarcinoma biology, and no target–disease association scores were returned, so no drug-level mechanism can be asserted.

CAVEAT: The retrieval may simply be incomplete — natamycin could have a documented target (e.g., sterol/membrane or redox-related effects) with genuine relevance to lung adenocarcinoma that was not surfaced here, so absence of evidence should not be read as evidence of absence.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41407173/


## DOCUSATE

Mechanism class: laxative
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes laxative prescribing (supportive care for opioid-induced constipation) in patients with lung cancer, which is a symptom-management context rather than any action on tumor biology [1]. No retrieved target-disease association data or molecular evidence links docusate to lung adenocarcinoma pathways.

CAVEAT: Absence of retrieved mechanistic sources is not proof of absence — docusate's surfactant/membrane-permeabilizing properties could have untested effects on epithelial cells, and a broader literature search might surface drug-repurposing or co-medication data not captured here.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/32124025/


## PIPOBROMAN

Mechanism class: DNA alkylating agent
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes pipobroman as a long-term cytoreductive therapy in young polycythemia vera patients, assessed for risks of thrombosis, myelofibrosis and acute leukemia [1]; it provides no molecular target, pathway, or any data connecting pipobroman to lung adenocarcinoma biology. No target-disease association scores were retrieved, so no mechanistic link to lung adenocarcinoma can be supported from these sources.

CAVEAT: Pipobroman is a DNA-reactive/alkylating-type agent, so a generic cytotoxic or secondary-malignancy-related link to epithelial tumors could exist in the broader literature not retrieved here — absence of evidence in this narrow source set is not evidence of absence.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/12551821/


## ARMODAFINIL

Mechanism class: unannotated
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PREDNICARBATE

Mechanism class: phospholipase activator
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PHENACEMIDE

Mechanism class: sodium channel blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## METAXALONE

Mechanism class: muscle relaxant
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PROPIVERINE

Mechanism class: acetylcholine receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 2 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## DOCOSANOL

Mechanism class: lipase clearing factor inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## TELITHROMYCIN

Mechanism class: bacterial 30S ribosomal subunit inhibitor|bacterial 50S ribosomal subunit inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## VILOXAZINE

Mechanism class: norepinephrine reuptake inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## HEXETIDINE

Mechanism class: local anesthetic
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.
