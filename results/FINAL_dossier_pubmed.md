# Evidence dossier for the selected candidates

Produced by the graph loop, not the single pass. The loop is the worse classifier and the better evidence gatherer; a shortlist needs the second. See the README.

**The verdict label is an annotation, not the finding.** The evaluation showed the loop's weakness is confidence rather than search: it surfaces the right papers and then over-commits on the label. Read the citations and judge the degree yourself.

Where a pass was run with `--use-targets`, sources are split into those that name the compound and those that name only its curated target. The second group is weaker: it says the target matters in lung adenocarcinoma, not that this drug does anything.

## SELINEXOR

Mechanism class: exportin antagonist
Verdict (annotation only): **STRONG** -- 9 verified citations, 3 rejected by the verifier, 2 retrieval round(s)

VERDICT: STRONG

MECHANISM: Selinexor is a selective inhibitor of nuclear export that blocks XPO1, which is frequently overexpressed in NSCLC and drives cytoplasmic mislocalization/inactivation of tumor suppressors such as p53, FOXO and RB, thereby restoring their nuclear tumor-suppressive function [3][9]. This dependency is particularly relevant to KRAS-mutant lung adenocarcinoma, where XPO1 cooperates with Ran-GTP and XPO1 inhibition sensitizes KRAS G12C-mutant NSCLC cells to sotorasib preclinically [1][8], and selinexor has been evaluated clinically with docetaxel in previously treated advanced KRAS-mutant NSCLC [6].

CAVEAT: Most evidence is preclinical or in heterogeneous "NSCLC"/KRAS-mutant populations rather than histologically defined lung adenocarcinoma, and the retrieved phase I/II abstract is truncated before reporting efficacy, so clinical benefit in this indication is not established by these sources.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42607542/
- https://pubmed.ncbi.nlm.nih.gov/41574242/
- https://pubmed.ncbi.nlm.nih.gov/41440011/
- https://pubmed.ncbi.nlm.nih.gov/40481101/
- https://pubmed.ncbi.nlm.nih.gov/39887933/
- https://pubmed.ncbi.nlm.nih.gov/39651955/
- https://pubmed.ncbi.nlm.nih.gov/39473203/
- https://pubmed.ncbi.nlm.nih.gov/35573474/
- https://pubmed.ncbi.nlm.nih.gov/28647672/


## ALPELISIB

Mechanism class: PI3K inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE
MECHANISM: Alpelisib (BYL719) is a selective PI3Kα inhibitor with demonstrated anti-tumor activity in PI3K-mutated non-small cell lung cancer models, where the frequently activated PI3K pathway is a viable therapeutic target [4]. PI3K/AKT signaling is implicated as a driver of malignant progression in NSCLC more broadly [2], and alpelisib's efficacy in these models is limited by compensatory autophagy, which can be overcome by autophagy inhibition [4].

CAVEAT: The supporting evidence concerns NSCLC generally and PIK3CA-mutant subsets rather than lung adenocarcinoma specifically, so benefit may be confined to a small mutation-defined minority of LUAD rather than reflecting core adenocarcinoma biology; no clinical LUAD outcome data are cited here.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43038756/
- https://pubmed.ncbi.nlm.nih.gov/42999431/
- https://pubmed.ncbi.nlm.nih.gov/41107133/
- https://pubmed.ncbi.nlm.nih.gov/41043199/
- https://pubmed.ncbi.nlm.nih.gov/40861802/
- https://pubmed.ncbi.nlm.nih.gov/40047238/
- https://pubmed.ncbi.nlm.nih.gov/39107782/
- https://pubmed.ncbi.nlm.nih.gov/38576565/


## DIPYRIDAMOLE

Mechanism class: phosphodiesterase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Dipyridamole acts on lung adenocarcinoma cells through transporter and cyclic-nucleotide pathways — it inhibits MRP-mediated prostanoid (PGE2, PGF2α, TXB2) efflux from A549 human lung adenocarcinoma cells [6] and, as a PDE5 inhibitor raising intracellular cGMP, modulates cytotoxicity and cellular uptake of anticancer drugs in lung cancer cells [7]. In vivo, the dipyridamole-containing DBDx combination targets the tumor microenvironment and shows antitumor efficacy against human cancer xenografts [5], including enhancement of gefitinib efficacy in human NSCLC models [3]; related adenosine-receptor signaling, a pathway dipyridamole intersects via adenosine handling, is implicated in NSCLC biology [2].

CAVEAT: The evidence supports dipyridamole as a chemosensitizer/microenvironment-modulating adjuvant (and an in vitro transport-pathway tool in A549 cells), not as an agent acting on a validated lung adenocarcinoma driver target; no target–disease association scores were retrieved, and the A549/xenograft effects may require concentrations or combinations not achievable with standard antiplatelet dosing.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38407953/
- https://pubmed.ncbi.nlm.nih.gov/38166368/
- https://pubmed.ncbi.nlm.nih.gov/33471533/
- https://pubmed.ncbi.nlm.nih.gov/28875417/
- https://pubmed.ncbi.nlm.nih.gov/25531414/
- https://pubmed.ncbi.nlm.nih.gov/23994649/
- https://pubmed.ncbi.nlm.nih.gov/23884568/
- https://pubmed.ncbi.nlm.nih.gov/11041023/


## ERLOTINIB

Mechanism class: EGFR inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 8 rejected by the verifier, 2 retrieval round(s)

VERDICT: STRONG

MECHANISM: Erlotinib is an EGFR tyrosine kinase inhibitor used as first-line therapy in EGFR-mutated advanced NSCLC, including head-to-head randomised comparison with osimertinib in EGFR L858R-mutated disease [4], and as combination therapy with ramucirumab after prior EGFR-TKI failure [7]. The mechanistic rationale is that activating EGFR mutations drive lung adenocarcinoma growth through downstream signalling such as PLCγ1-PKCα and AKT-mTORC1 [6], and these classical activating mutations (exon 19 deletions, L858R) are the sensitising alterations targeted by earlier-generation TKIs including erlotinib [8].

CAVEAT: The retrieved sources mostly describe "NSCLC" and EGFR-mutant disease broadly rather than histologically confirmed lung adenocarcinoma, and erlotinib's benefit is restricted to EGFR-mutant subsets (notably not exon 20 insertions, which resist earlier-generation TKIs [8]), so the mechanistic link is biomarker-dependent rather than general to lung adenocarcinoma.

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
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 8 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Norepinephrine directly treated lung cancer cells (H1975) enhanced proliferation, upregulated PFKFB3, and promoted EMT with activation of NF-κB signaling via histone lactylation, simulating a stress-adrenergic signaling environment [3]. Consistent with this, sympathetic innervation of lung tissue is present in human LUAD tissue microarrays and mouse lung, and surgical sympathetic denervation (superior cervical ganglionectomy) modulates LUAD invasion, supporting an adrenergic neural axis in LUAD biology [2], within a broader framework of pulmonary neuroimmune crosstalk driving respiratory pathology [4].

CAVEAT: The mechanistic support rests largely on a single in vitro study in one cell line [3], and the ganglionectomy/exercise work [2] implicates sympathetic signaling generically without demonstrating that norepinephrine itself is the mediator; moreover, norepinephrine's clinical use is as a vasopressor, so a tumor-promoting signaling role does not establish it as a disease-modifying drug for lung adenocarcinoma.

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
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Vorinostat (SAHA) is a pan-HDAC inhibitor, and HDACs are central epigenetic regulators in NSCLC; SAHA has been shown to rewire lineage-specific transcriptional programs in LUAD-like cells, with LUAD and LUSC responding differently and SAHA-aligned gene modules mapping onto subtype-specific vulnerabilities [8]. Consistent with a tumor-directed role, vorinostat has been combined with pembrolizumab in a Phase I trial in advanced NSCLC [1] and synergizes with BH3-mimetic agents to induce apoptosis/autophagy in NSCLC models [4].

CAVEAT: The LUAD-specific mechanistic evidence rests largely on a single in vitro cell-line comparison (NCI-H1299, TP53-del/NRAS-mutant, which is not a typical EGFR/KRAS-driven LUAD) [8], and none of the retrieved sources demonstrate clinical efficacy of vorinostat in lung adenocarcinoma — the trial source reports only radiomic progression-free survival modeling in a 23-patient mixed NSCLC cohort [1].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42794999/
- https://pubmed.ncbi.nlm.nih.gov/42386709/
- https://pubmed.ncbi.nlm.nih.gov/42062606/
- https://pubmed.ncbi.nlm.nih.gov/42062032/
- https://pubmed.ncbi.nlm.nih.gov/42016144/
- https://pubmed.ncbi.nlm.nih.gov/42001433/
- https://pubmed.ncbi.nlm.nih.gov/41731832/
- https://pubmed.ncbi.nlm.nih.gov/41593801/


## OLANZAPINE

Mechanism class: dopamine receptor antagonist|serotonin receptor antagonist
Verdict (annotation only): **WEAK** -- 7 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: The retrieved sources document olanzapine almost entirely as supportive care in lung cancer — antiemetic prophylaxis for emetogenic chemotherapy [1][6], management of cancer cachexia/appetite in NSCLC [3], and control of lorlatinib-induced psychosis permitting TKI rechallenge [7] — none of which engage lung adenocarcinoma tumor biology. The only hint of a biological link is a retrospective cohort reporting improved immune parameters in lung cancer patients with anxiety/depression treated with olanzapine, a correlative finding that does not establish a tumor-intrinsic or antitumor immune mechanism [5]; the evidence that atypical antipsychotics can suppress lung cancer cell tumorigenesis here concerns aripiprazole, not olanzapine [2].

CAVEAT: The apparent immunomodulatory signal [5] is retrospective and confounded by psychological distress, disease stage, and concurrent anticancer therapy, so it may reflect reverse causation rather than any direct olanzapine effect on lung adenocarcinoma; extrapolating the aripiprazole antitumor data [2] to olanzapine as a class effect would be unsupported.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43149066/
- https://pubmed.ncbi.nlm.nih.gov/43132560/
- https://pubmed.ncbi.nlm.nih.gov/42240544/
- https://pubmed.ncbi.nlm.nih.gov/41663276/
- https://pubmed.ncbi.nlm.nih.gov/41446305/
- https://pubmed.ncbi.nlm.nih.gov/41091406/
- https://pubmed.ncbi.nlm.nih.gov/40291168/


## GALANTAMINE

Mechanism class: acetylcholinesterase inhibitor
Verdict (annotation only): **WEAK** -- 7 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: WEAK

MECHANISM: Galantamine's primary pharmacology is acetylcholinesterase inhibition, and a nationwide cohort of 116,106 AChEI users found no significant overall increase in lung cancer risk (aHR 1.198, 95% CI 0.765–1.774), providing only equivocal epidemiologic linkage of this drug class to lung tumour biology [5]. A secondary galantamine target class, nicotinic acetylcholine receptors containing α4/β2/α5 subunits, is characterised in the retrieved literature only with respect to channel assembly and addiction-related CNS signalling, not lung adenocarcinoma pathogenesis [6].

CAVEAT: The retrieved set contains no study of galantamine in lung adenocarcinoma cells or tissue, and the remaining sources are plant/fungal extract screens that merely use cholinesterase assays [1][2][3][4][7]; a genuine nicotinic-receptor-mediated link to lung adenocarcinoma (e.g., CHRNA5 locus effects) could exist but is simply not documented here, so "weak" reflects retrieval gaps as much as biology.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41372461/
- https://pubmed.ncbi.nlm.nih.gov/40365039/
- https://pubmed.ncbi.nlm.nih.gov/40089557/
- https://pubmed.ncbi.nlm.nih.gov/39512543/
- https://pubmed.ncbi.nlm.nih.gov/35241672/
- https://pubmed.ncbi.nlm.nih.gov/32472188/
- https://pubmed.ncbi.nlm.nih.gov/30169542/


## BINIMETINIB

Mechanism class: MEK inhibitor
Verdict (annotation only): **STRONG** -- 7 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Binimetinib is a selective MEK1/2 inhibitor that blocks MAPK signaling downstream of BRAF, and it is approved in combination with encorafenib for BRAF-mutant non-small cell lung cancer [4], with FDA-approved tissue and liquid companion diagnostics identifying BRAF V600E-mutant metastatic NSCLC patients who benefit from this regimen [5]. Prospective phase 2 trials (PHAROS-based IFCT-1904 ENCO-BRAF and OCEAN II) evaluated encorafenib plus binimetinib in BRAF V600E-mutant metastatic NSCLC, a mutation occurring in 2-3% of advanced NSCLC [1,3], and the combination is also being used against acquired BRAF alterations driving osimertinib resistance in EGFR-mutant NSCLC [2], as well as in KRAS-mutant NSCLC where MEK inhibitor resistance arises via compensatory FGFR signaling [7].

CAVEAT: The retrieved sources refer to "non-small cell lung cancer" generically rather than lung adenocarcinoma specifically, and the clearest benefit is confined to the small BRAF V600E-mutant subset — in unselected or KRAS-mutant adenocarcinoma, single-agent MEK inhibition has limited efficacy due to compensatory pathway activation [7].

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
Verdict (annotation only): **PLAUSIBLE** -- 7 verified citations, 9 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE
MECHANISM: Everolimus is an mTOR inhibitor that has been shown to upregulate phosphatase expression and inhibit migration and proliferation of A549 lung adenocarcinoma cells [2], and mTOR inhibitors including everolimus have been evaluated for antiproliferative activity in pulmonary carcinoma cells with PI3K/AKT/mTOR pathway activation [7]. It also exerts anti-angiogenic effects in lung cancer models, supporting a tumor-microenvironment-directed mechanism in addition to direct antiproliferative action [4].

CAVEAT: The supporting evidence is limited to in vitro work in a single adenocarcinoma cell line [2] and non-adenocarcinoma models (small-cell lung cancer [4], canine pulmonary carcinoma [7]); no clinical or genetic evidence linking mTOR inhibition to lung adenocarcinoma outcomes was retrieved, so the link may not translate to patients.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42630346/
- https://pubmed.ncbi.nlm.nih.gov/41622447/
- https://pubmed.ncbi.nlm.nih.gov/41410376/
- https://pubmed.ncbi.nlm.nih.gov/41318139/
- https://pubmed.ncbi.nlm.nih.gov/40903666/
- https://pubmed.ncbi.nlm.nih.gov/40762824/
- https://pubmed.ncbi.nlm.nih.gov/40563640/


## PROCARBAZINE

Mechanism class: monoamine oxidase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 5 verified citations, 3 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Procarbazine is an alkylating-type cytotoxic drug whose cumulative dose in Hodgkin lymphoma treatment is associated with an increased, dose-related risk of subsequent lung cancer, independent of and additive to radiotherapy and tobacco exposure [5], consistent with a mutagenic/carcinogenic effect on bronchopulmonary epithelium. This carcinogenic link is reinforced by the recognition of mustine/procarbazine-treated survivors as a lung-cancer high-risk group warranting dedicated screening [3] and by the two- to fourfold excess of second malignancies, including lung cancer, after HL chemotherapy [4], with alkylating agents appearing among IARC group I pharmaceuticals linked to elevated cancer risk [2].

CAVEAT: The retrieved evidence is epidemiological and concerns lung cancer as a treatment-induced second malignancy without histologic specificity for adenocarcinoma, and no source demonstrates a molecular target or pathway of procarbazine in lung adenocarcinoma cells (the A549 study tested vincristine/nimodipine, not procarbazine [1]); confounding by concomitant radiotherapy and smoking cannot be fully excluded.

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

MECHANISM: Bazedoxifene blocks IL6-induced GP130 homodimerization and IL6/IL6R/GP130 signaling, and in NSCLC lines including the lung adenocarcinoma line A549 it reduces cell viability, colony formation, and migration while potentiating paclitaxel and gemcitabine [2]. It also induces ROS-mediated mitochondrial dysfunction via inhibition of p-STAT3/SOCS3 and KEAP1/NRF2 signaling, synergizing with osimertinib in EGFR-mutant NSCLC [4], and separately acts as a degrader of the replication/repair factor And1, reversing radio-resistance and sensitizing NSCLC cells to PARP1 inhibition [3]; the IL-6 family axis itself (IL11/IL11RA/IL6ST-PI3K/Akt/NF-κB) is upregulated in NSCLC and drives metastasis, supporting the relevance of this pathway [1].

CAVEAT: All supporting data are preclinical (cell lines, a Drosophila EGFR lung tumor screen [5]) with no clinical evidence in lung adenocarcinoma, and the multiple proposed mechanisms (GP130/STAT3, And1 degradation, ROS) raise the possibility that effects are off-target or driven by supra-physiologic concentrations rather than a single definable target-disease link.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42276992/
- https://pubmed.ncbi.nlm.nih.gov/39152779/
- https://pubmed.ncbi.nlm.nih.gov/39072709/
- https://pubmed.ncbi.nlm.nih.gov/36646328/
- https://pubmed.ncbi.nlm.nih.gov/31217165/


## FEXOFENADINE

Mechanism class: histamine receptor antagonist
Verdict (annotation only): **PLAUSIBLE** -- 4 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: In A549 lung adenocarcinoma cells, fexofenadine induced ROS-dependent mitochondrial dysfunction and apoptosis while suppressing the pro-survival PI3K/AKT and MAPK pathways, with non-tumorigenic Beas-2B bronchial epithelial cells included as a comparator [1]. Its other documented roles in lung cancer are purely pharmacokinetic — it is used as a P-glycoprotein probe substrate in NSCLC drug-interaction studies with osimertinib and lorlatinib, which is a disposition property rather than an antitumor mechanism [3][4].

CAVEAT: The only mechanistic support is a single in vitro repurposing study in an immortalized cell line [1]; such ROS/PI3K–MAPK effects are often seen at supraphysiologic concentrations unattainable at antihistamine dosing, and no in vivo, clinical, or genetic target–disease association evidence was retrieved.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42449698/
- https://pubmed.ncbi.nlm.nih.gov/42108863/
- https://pubmed.ncbi.nlm.nih.gov/38079095/
- https://pubmed.ncbi.nlm.nih.gov/30875094/


## MEFLOQUINE

Mechanism class: adenosine receptor antagonist|hemoglobin antagonist
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 14 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Mefloquine induces ferroptosis in melanoma and lung cancer cells via an IFN-γ–STAT1–IRF1–LPCAT3 axis, as shown in cytotoxicity, colony formation, flow cytometry and animal experiments [1]. This ferroptotic sensitization was reported to enhance the efficacy of anti-PD-1 immunotherapy in lung cancer models, providing a mechanistic route by which the drug could act on lung tumor biology [1].

CAVEAT: The single supporting study refers generically to "lung cancer" (likely murine models such as LLC) rather than specifically to human lung adenocarcinoma, and no target-disease association scores or independent replication were retrieved, so the adenocarcinoma-specific relevance is extrapolated rather than demonstrated.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38471712/
- https://pubmed.ncbi.nlm.nih.gov/34377151/
- https://pubmed.ncbi.nlm.nih.gov/17617844/


## SAQUINAVIR

Mechanism class: HIV protease inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Structure-based screening predicted saquinavir binds the second extracellular loop of claudin-2, a tight junction protein that is highly expressed in lung adenocarcinoma and drives chemoresistance, and saquinavir reduced CLDN2 expression and enhanced anticancer drug-induced cytotoxicity [1]. Consistent with direct antitumor activity, saquinavir was cytotoxic in A549 lung adenocarcinoma cells alone and in combination with 5-fluorouracil [2], and the HIV protease inhibitor class has shown anticancer activity in NSCLC models via ER stress, autophagy and apoptosis (shown for nelfinavir, not saquinavir) [3].

CAVEAT: All supporting data are in vitro/preclinical cell-line work with no clinical or in vivo lung adenocarcinoma evidence for saquinavir, and the CLDN2 binding is a virtual-screening prediction, so the observed cytotoxicity may reflect off-target or nonspecific effects at supraphysiologic concentrations rather than a genuine CLDN2-mediated mechanism [1][2].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42081994/
- https://pubmed.ncbi.nlm.nih.gov/36293096/
- https://pubmed.ncbi.nlm.nih.gov/17785575/


## SULFINPYRAZONE

Mechanism class: uricosuric blocker
Verdict (annotation only): **PLAUSIBLE** -- 1 verified citations, 18 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Sulfinpyrazone inhibits the drug efflux transporter MRP7/ABCC10, whose expression is inversely correlated with paclitaxel sensitivity across NSCLC cell lines and is elevated in paclitaxel-resistant lung cancer sublines [1]. Pretreatment with sulfinpyrazone altered paclitaxel sensitivity in these models, suggesting the drug could act in lung adenocarcinoma biology indirectly by reversing ABCC10-mediated taxane resistance rather than by targeting an oncogenic driver [1].

CAVEAT: The evidence is limited to a single in vitro chemosensitivity study in NSCLC/SCLC cell lines with no adenocarcinoma-specific or in vivo/clinical data, and sulfinpyrazone is a non-selective organic anion transport inhibitor, so the effect may not be ABCC10-specific or achievable at clinical exposures.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/18445659/


## DOCUSATE

Mechanism class: laxative
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes docusate-class laxatives as supportive-care agents prescribed to prevent opioid-induced constipation in lung cancer patients receiving opioid analgesia [1]. No retrieved evidence identifies a molecular target of docusate or links it to lung adenocarcinoma tumor biology, and no target-disease association scores were available.

CAVEAT: Absence of retrieved mechanistic literature is not proof of absence — docusate's surfactant/stool-softener action could have untested effects on epithelial membranes or drug absorption, but nothing in the provided sources speaks to this.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/32124025/


## ENASIDENIB

Mechanism class: isocitrate dehydrogenase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 1 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: IDH2 gain-of-function mutations drive DNA hypermethylation that blocks cellular differentiation and are associated with poor outcomes in NSCLC, providing a target rationale in lung cancer biology [1]. Enasidenib is an IDH2 inhibitor that has been administered to a patient with IDH2-mutant NSCLC, in whom it produced a differentiation syndrome — a pharmacodynamic signal consistent with on-target differentiating activity in lung tumor tissue [1].

CAVEAT: The only supporting evidence is a single case report describing a toxicity, not antitumor efficacy, in NSCLC broadly rather than lung adenocarcinoma specifically; IDH2 mutations are rare in this histology, so the link may be restricted to a tiny molecular subset and the "differentiation" interpretation remains unproven.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/39346744/


## OXPRENOLOL

Mechanism class: adrenergic receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 17 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes altered alpha-1-acid glycoprotein concentration and consequent changes in oxprenolol serum protein binding in lung carcinoma patients, which is a pharmacokinetic observation rather than a mechanistic link to tumour biology [1]. No retrieved evidence connects oxprenolol's target (beta-adrenergic receptors) to lung adenocarcinoma initiation, proliferation, or progression.

CAVEAT: Beta-adrenergic signalling has been proposed more broadly in tumour biology, so a genuine mechanistic link could exist but simply be absent from the retrieved sources here.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/3203044/


## PIPOBROMAN

Mechanism class: DNA alkylating agent
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 14 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source describes pipobroman as long-term therapy in young polycythemia vera patients and examines risks of thrombosis, myelofibrosis and acute leukemia [1]; it provides no molecular target, pathway, or any data concerning lung adenocarcinoma biology. No target-disease association scores were retrieved, so no mechanistic link to lung adenocarcinoma can be constructed from the available evidence.

CAVEAT: Pipobroman is a cytotoxic/alkylating-type agent whose general DNA-damaging action could in principle affect any proliferating epithelial tumor (and such agents can be secondarily leukemogenic/carcinogenic [1]), so a nonspecific pharmacological link might exist that this sparse retrieval simply failed to surface.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/12551821/


## BUFLOMEDIL

Mechanism class: adrenergic receptor antagonist|calcium channel blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 4 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ARMODAFINIL

Mechanism class: unannotated
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PARICALCITOL

Mechanism class: vitamin D receptor agonist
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
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## BIMATOPROST

Mechanism class: prostanoid receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## THIOTHIXENE

Mechanism class: dopamine receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## METAXALONE

Mechanism class: muscle relaxant
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PROPIVERINE

Mechanism class: acetylcholine receptor antagonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## DOCOSANOL

Mechanism class: lipase clearing factor inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## NATAMYCIN

Mechanism class: fungal ergosterol inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## TELITHROMYCIN

Mechanism class: bacterial 30S ribosomal subunit inhibitor|bacterial 50S ribosomal subunit inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ELIGLUSTAT

Mechanism class: glycosyl transferase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 17 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## VILOXAZINE

Mechanism class: norepinephrine reuptake inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## HEXETIDINE

Mechanism class: local anesthetic
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PIRACETAM

Mechanism class: acetylcholine receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 19 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.
