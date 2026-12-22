# Evidence dossier for the selected candidates

Produced by the graph loop, not the single pass. On the 54-drug panel the loop scored worse as a classifier and kept fewer verified citations (152 against 237); it was used here because a shortlist asks what else is out there rather than asking for a label. See the README.

**STRONG means strong published literature about this drug in lung cancer. It does not mean a good bet in this cell line.** A known lung drug the selector happened to pick will draw STRONG on its own clinical literature and still say nothing about A549, and support that rests on a resistance mechanism or a rare mutation is recorded in the caveat field rather than in the verdict. Read both.

**The verdict label is an annotation, not the finding.** The evaluation showed the loop's weakness is confidence rather than search: it surfaces the right papers and then over-commits on the label. Read the citations and judge the degree yourself.

Where a pass was run with `--use-targets`, sources are split into those that name the compound and those that name only its curated target. The second group is weaker: it says the target matters in lung adenocarcinoma, not that this drug does anything.

## CAFFEINE

Mechanism class: adenosine receptor antagonist|phosphodiesterase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 12 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: In lung adenocarcinoma A549 cells, caffeine lowers claudin-2 and Nrf2 protein levels — both implicated in chemoresistance of this tumor type — thereby sensitizing spheroids to anticancer drugs, with the 7-methyl group of methylxanthines appearing key [9]. Caffeine also shows cytotoxic/antiproliferative and pro-apoptotic activity in A549 cells with modulation of p53 signaling [1], and interacts with metformin in lung cancer cells (HCC827) in a manner altered by hypoxia [5].

CAVEAT: The mechanistic data are in vitro at pharmacologically high concentrations, and Mendelian randomization analyses find no causal link between plasma caffeine levels and lung cancer risk [4][8]; the metformin–caffeine interaction was reported as time-dependent antagonism [1], so cell-line effects may not translate to disease-relevant biology or benefit.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42280181/
- https://pubmed.ncbi.nlm.nih.gov/42003060/
- https://pubmed.ncbi.nlm.nih.gov/41317429/
- https://pubmed.ncbi.nlm.nih.gov/40965703/
- https://pubmed.ncbi.nlm.nih.gov/40507826/
- https://pubmed.ncbi.nlm.nih.gov/40258526/
- https://pubmed.ncbi.nlm.nih.gov/40205075/
- https://pubmed.ncbi.nlm.nih.gov/40186783/
- https://pubmed.ncbi.nlm.nih.gov/36555089/
- https://pubmed.ncbi.nlm.nih.gov/31168028/
- https://pubmed.ncbi.nlm.nih.gov/28441013/
- https://pubmed.ncbi.nlm.nih.gov/18511169/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## CERITINIB

Mechanism class: ALK tyrosine kinase receptor inhibitor
Verdict (annotation only): **STRONG** -- 11 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: STRONG

MECHANISM: Ceritinib is an ALK tyrosine kinase inhibitor, and ALK is a key oncogenic driver in non-small cell lung cancer, with ALK inhibitors showing selective activity against ALK-positive NSCLC cell lines and established clinical efficacy in ALK-rearranged disease [2][9]. Ceritinib is one of the marketed ALK inhibitors clinically evaluated and used, including in sequential ALK-TKI regimens, for advanced ALK-positive NSCLC [7][8], and it is also recognized as effective treatment in ALK-positive NSCLC in pharmacovigilance and genetic-susceptibility studies of this drug class [1][3].

CAVEAT: The retrieved sources discuss NSCLC broadly rather than lung adenocarcinoma specifically, and benefit is restricted to the ALK-rearranged molecular subset (with ceritinib showing weak activity in EGFR-driven NSCLC [4]) plus acquired resistance limiting durability [2].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43100496/
- https://pubmed.ncbi.nlm.nih.gov/43097867/
- https://pubmed.ncbi.nlm.nih.gov/43047343/
- https://pubmed.ncbi.nlm.nih.gov/42883206/
- https://pubmed.ncbi.nlm.nih.gov/42849684/
- https://pubmed.ncbi.nlm.nih.gov/42642542/
- https://pubmed.ncbi.nlm.nih.gov/42639549/
- https://pubmed.ncbi.nlm.nih.gov/42505144/
- https://pubmed.ncbi.nlm.nih.gov/42431869/
- https://pubmed.ncbi.nlm.nih.gov/42462551/
- https://pubmed.ncbi.nlm.nih.gov/42263913/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## ENCORAFENIB

Mechanism class: RAF inhibitor
Verdict (annotation only): **STRONG** -- 9 verified citations, 6 rejected by the verifier, 2 retrieval round(s)

VERDICT: STRONG

MECHANISM: Encorafenib is a potent, selective ATP-competitive inhibitor of mutant BRAF V600 kinase, a node in the MAPK pathway that drives proliferation and survival when mutated [7][9], and BRAF V600E mutations occur in roughly 2–3% of advanced non-small cell lung cancer [1]. Encorafenib plus the MEK1/2 inhibitor binimetinib is approved for BRAF V600E-mutant metastatic NSCLC on the basis of the PHAROS trial, with companion diagnostics validated for BRAF V600E detection in tissue and plasma and additional prospective trials confirming activity [4][5][6][1][3].

CAVEAT: The mechanistic link applies only to the small BRAF V600E-mutant subset (and acquired BRAF alterations after osimertinib [2]); the cited trials are single-arm and report "NSCLC" rather than lung adenocarcinoma specifically, so benefit cannot be generalized to BRAF-wild-type lung adenocarcinoma, and MAPK reactivation drives acquired resistance [9].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43110490/
- https://pubmed.ncbi.nlm.nih.gov/42751032/
- https://pubmed.ncbi.nlm.nih.gov/42612509/
- https://pubmed.ncbi.nlm.nih.gov/42507094/
- https://pubmed.ncbi.nlm.nih.gov/42391424/
- https://pubmed.ncbi.nlm.nih.gov/41910021/
- https://pubmed.ncbi.nlm.nih.gov/41817901/
- https://pubmed.ncbi.nlm.nih.gov/41604820/
- https://pubmed.ncbi.nlm.nih.gov/40141317/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## ETORICOXIB

Mechanism class: cyclooxygenase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Etoricoxib selectively inhibits COX-2, an inflammation-associated enzyme that is upregulated in lung cancer and has been pursued as a lung cancer therapeutic target [3], and in DMBA-induced rat lung carcinogenesis etoricoxib normalized pro-inflammatory cytokines (IL-1β, TNF-α, IFN-γ) [5], downregulated NF-κB and PCNA while restoring intrinsic apoptotic signaling [6][7], and suppressed tumor angiogenesis [8]. In human-relevant settings, etoricoxib showed anticancer activity against lung cancer cells when reformulated as a nanoemulsion [2] and was a component of a low-dose combination active against NSCLC patient-derived xenografts including adenocarcinomas [1].

CAVEAT: Nearly all mechanistic support comes from a chemically induced rat model and in vitro/PDX work rather than human lung adenocarcinoma, and at least one study found etoricoxib lacked the antitumorigenic (ICAM-1 upregulating) activity of celecoxib in lung cancer cells [4], suggesting key anticancer effects of coxibs may be COX-2-independent and not shared by etoricoxib.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/35039644/
- https://pubmed.ncbi.nlm.nih.gov/34948081/
- https://pubmed.ncbi.nlm.nih.gov/26548623/
- https://pubmed.ncbi.nlm.nih.gov/26513172/
- https://pubmed.ncbi.nlm.nih.gov/22991065/
- https://pubmed.ncbi.nlm.nih.gov/22814015/
- https://pubmed.ncbi.nlm.nih.gov/22752388/
- https://pubmed.ncbi.nlm.nih.gov/22681911/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## CHLORAMPHENICOL

Mechanism class: bacterial 50S ribosomal subunit inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Chloramphenicol represses the oxygen-labile transcription factor HIF-1α in hypoxic A549 (lung adenocarcinoma) and H1299 non-small cell lung cancer cells, with downstream suppression of VEGF and glucose transporter 1 mRNA [5]. It also induces autophagy in these NSCLC cells, providing a second candidate anticancer mechanism beyond its antibacterial action [5].

CAVEAT: The link rests on a single in vitro study in cell lines [5]; no in vivo, clinical, or target-disease association data were retrieved, and chloramphenicol concentrations achieving HIF-1α inhibition may be unattainable or unsafe systemically — notably it has been scrutinized among pharmaceuticals with limited carcinogenicity evidence [7], so its net effect on lung adenocarcinoma biology is unestablished.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38681078/
- https://pubmed.ncbi.nlm.nih.gov/37762406/
- https://pubmed.ncbi.nlm.nih.gov/35755768/
- https://pubmed.ncbi.nlm.nih.gov/33180420/
- https://pubmed.ncbi.nlm.nih.gov/30609861/
- https://pubmed.ncbi.nlm.nih.gov/28477056/
- https://pubmed.ncbi.nlm.nih.gov/19585498/
- https://pubmed.ncbi.nlm.nih.gov/19121680/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## ERLOTINIB

Mechanism class: EGFR inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG
MECHANISM: Erlotinib is an EGFR tyrosine kinase inhibitor used as targeted therapy in EGFR-mutated advanced NSCLC, where it is given at 150 mg daily (with ramucirumab) and compared head-to-head with osimertinib in L858R-mutant disease [5][8]. Activating EGFR mutations drive lung adenocarcinoma growth through downstream PLCγ1–PKCα and AKT–mTORC1 signaling, providing the biological rationale for EGFR inhibition, and erlotinib reduces viability of NSCLC cells in a concentration-dependent manner in vitro [7][1].
CAVEAT: The retrieved evidence concerns "NSCLC" and EGFR-mutant subsets generally rather than lung adenocarcinoma histology specifically, and erlotinib's benefit is largely confined to EGFR-mutant tumors, so the mechanistic link may not generalize to EGFR–wild-type lung adenocarcinoma (notably, erlotinib-based therapy is now often second-line to osimertinib) [5][8].

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43211592/
- https://pubmed.ncbi.nlm.nih.gov/43173839/
- https://pubmed.ncbi.nlm.nih.gov/43165040/
- https://pubmed.ncbi.nlm.nih.gov/43135495/
- https://pubmed.ncbi.nlm.nih.gov/43126165/
- https://pubmed.ncbi.nlm.nih.gov/43114294/
- https://pubmed.ncbi.nlm.nih.gov/43113446/
- https://pubmed.ncbi.nlm.nih.gov/43107001/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## DIPYRIDAMOLE

Mechanism class: phosphodiesterase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 8 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Dipyridamole acts in lung adenocarcinoma-relevant cells as a transporter/phosphodiesterase modulator — it inhibits MRP-mediated prostanoid (PGE2, PGF2α, TXB2) efflux from A549 lung adenocarcinoma cells [6] and, as a PDE5 inhibitor raising intracellular cGMP, alters cytotoxicity and cellular uptake of anticancer drugs in lung cancer cells [7]. In vivo, the dipyridamole-containing DBDx combination targets the tumor microenvironment and shows antitumor efficacy across human xenografts [5], with enhanced efficacy and mechanistic interaction when combined with gefitinib in human NSCLC models [3].

CAVEAT: The evidence is preclinical and largely combination-based (dipyridamole's individual contribution is not isolated), and its effects on MRP/PDE5 are generic pharmacological actions in A549 cells rather than engagement of a driver pathway specific to lung adenocarcinoma biology; no clinical efficacy data in lung adenocarcinoma are presented here.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38407953/
- https://pubmed.ncbi.nlm.nih.gov/38166368/
- https://pubmed.ncbi.nlm.nih.gov/33471533/
- https://pubmed.ncbi.nlm.nih.gov/28875417/
- https://pubmed.ncbi.nlm.nih.gov/25531414/
- https://pubmed.ncbi.nlm.nih.gov/23994649/
- https://pubmed.ncbi.nlm.nih.gov/23884568/
- https://pubmed.ncbi.nlm.nih.gov/11041023/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## AMANTADINE

Mechanism class: glutamate receptor antagonist
Verdict (annotation only): **WEAK** -- 8 verified citations, 12 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: Amantadine is a substrate for spermidine/spermine N1-acetyltransferase (SSAT-1), an enzyme of the polyamine pathway that is upregulated in human cancer cells, so its conversion to acetylamantadine in urine/plasma reflects tumor SSAT-1 activity in lung and breast cancer patients [3][1]; metabolic perturbation of the SSAT-1/polyamine axis has been explored as a discriminator between lung cancer patients and healthy controls, and acetylamantadine levels fall with chemotherapy response [2][1]. This positions amantadine as a passive metabolic probe of a cancer-relevant enzyme rather than as an agent acting on a driver of lung adenocarcinoma biology [5].

CAVEAT: None of the retrieved sources show amantadine modulating tumor growth, signaling, or any lung adenocarcinoma–specific pathway, and the SSAT-1 studies are small pilot/diagnostic studies in mixed "lung cancer" cohorts not stratified by adenocarcinoma histology — so the link may be purely analytical rather than mechanistic.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/33815824/
- https://pubmed.ncbi.nlm.nih.gov/31362354/
- https://pubmed.ncbi.nlm.nih.gov/30820345/
- https://pubmed.ncbi.nlm.nih.gov/28387447/
- https://pubmed.ncbi.nlm.nih.gov/25181750/
- https://pubmed.ncbi.nlm.nih.gov/24524365/
- https://pubmed.ncbi.nlm.nih.gov/22258985/
- https://pubmed.ncbi.nlm.nih.gov/19056913/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## BELINOSTAT

Mechanism class: HDAC inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Belinostat is a pan-HDAC inhibitor [2] that, at clinically relevant concentrations, kills KRAS-mutant human lung cancer cells by altering NRF2-dependent redox control and mitochondrial metabolic reprogramming [1] — a genotype present in a large fraction of lung cancer patients [1]. More broadly, HDAC inhibition in RAS-mutant NSCLC restores FOXO3a/BIM-mediated apoptotic signaling and potentiates MEK inhibition [8], and HDAC inhibitors increase Ac-H4/p21 and reverse cisplatin resistance in the A549 lung adenocarcinoma line [5], supporting an on-pathway epigenetic mechanism in this tumor type.

CAVEAT: Most supporting data are preclinical cell-line studies or concern the HDAC target class rather than belinostat itself; the retrieved clinical trials of belinostat are in unselected solid tumors or SCLC/neuroendocrine cancers [3][7], with no demonstrated efficacy in lung adenocarcinoma, so target engagement may not translate into disease-modifying activity.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/37144836/
- https://pubmed.ncbi.nlm.nih.gov/34082029/
- https://pubmed.ncbi.nlm.nih.gov/31522242/
- https://pubmed.ncbi.nlm.nih.gov/31267876/
- https://pubmed.ncbi.nlm.nih.gov/30831531/
- https://pubmed.ncbi.nlm.nih.gov/30426904/
- https://pubmed.ncbi.nlm.nih.gov/29420340/
- https://pubmed.ncbi.nlm.nih.gov/29079711/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## PALBOCICLIB

Mechanism class: CDK inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 7 rejected by the verifier, 2 retrieval round(s)

VERDICT: STRONG

MECHANISM: Palbociclib is a CDK4/6 inhibitor [7], and CDK4 alterations are common in lung adenocarcinoma where CDK4/6 inhibitors suppress growth of patient-derived LUAD organoids and cell lines, with resistance arising through HES1-driven cancer stemness [3]. The downstream RB1–E2F1 axis that CDK4/6 activity controls is itself an operative regulatory node in lung cancer proliferation [1], and CDK4 blockade with palbociclib synergizes with KRAS-G12C inhibition to enforce durable growth arrest in KRAS-mutant tumor cells [7], a genotype class relevant to LUAD.

CAVEAT: The LUAD-specific evidence [3] refers to the CDK4/6 inhibitor class and does not confirm palbociclib itself was the agent tested, and the same source notes clinical responses in LUAD trials have been only modest — so a real mechanistic target engagement may not translate into meaningful disease-modifying effect.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43120589/
- https://pubmed.ncbi.nlm.nih.gov/42511755/
- https://pubmed.ncbi.nlm.nih.gov/42365328/
- https://pubmed.ncbi.nlm.nih.gov/42341570/
- https://pubmed.ncbi.nlm.nih.gov/41845230/
- https://pubmed.ncbi.nlm.nih.gov/41563073/
- https://pubmed.ncbi.nlm.nih.gov/41436723/
- https://pubmed.ncbi.nlm.nih.gov/41126309/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## BRIGATINIB

Mechanism class: ALK tyrosine kinase receptor inhibitor|EGFR inhibitor
Verdict (annotation only): **STRONG** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: STRONG

MECHANISM: Brigatinib is an ALK tyrosine kinase inhibitor used to treat ALK-rearranged (e.g., EML4::ALK fusion-positive) non-small cell lung cancer, including lung adenocarcinoma, where it produced a 90% overall response rate in a prospective phase II trial [2][3]. Its activity is mechanistically tied to direct inhibition of the oncogenic ALK kinase, as shown by responses in tumors harboring specific resistance mutations such as ALK I1171S and I1171N/G1269A after alectinib and lorlatinib failure [1][8].

CAVEAT: The evidence links brigatinib to the ALK-driven molecular subset of lung adenocarcinoma/NSCLC (a minority of cases), so ALK biology may not be mechanistically relevant to lung adenocarcinoma as a whole; also several cited sources are single case reports or safety/pharmacovigilance analyses rather than mechanistic studies.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43199141/
- https://pubmed.ncbi.nlm.nih.gov/43145132/
- https://pubmed.ncbi.nlm.nih.gov/43106619/
- https://pubmed.ncbi.nlm.nih.gov/43100496/
- https://pubmed.ncbi.nlm.nih.gov/43084214/
- https://pubmed.ncbi.nlm.nih.gov/43069778/
- https://pubmed.ncbi.nlm.nih.gov/43047343/
- https://pubmed.ncbi.nlm.nih.gov/43039865/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## ALPELISIB

Mechanism class: PI3K inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 8 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Alpelisib (BYL719) is a selective PI3Kα inhibitor with demonstrated preclinical antitumor activity in PI3K-mutated non-small cell lung cancer, where the PI3K pathway is frequently activated and targeted options are limited [4]. Supporting the target's relevance, PI3K/AKT signaling is implicated as a driver of malignant progression across NSCLC molecular subtypes [2], and alpelisib's pathway blockade is sufficiently active to synergize with MAPK-directed therapy in PIK3CA-co-mutated tumors [8].

CAVEAT: The direct drug evidence is preclinical and framed around PI3K-mutant NSCLC broadly rather than lung adenocarcinoma specifically [4]; PIK3CA mutations are relatively uncommon in LUAD (more typical of squamous histology), and compensatory autophagy limited single-agent efficacy [4], so the mechanistic link may not translate to clinical benefit in unselected LUAD.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43038756/
- https://pubmed.ncbi.nlm.nih.gov/42999431/
- https://pubmed.ncbi.nlm.nih.gov/41107133/
- https://pubmed.ncbi.nlm.nih.gov/41043199/
- https://pubmed.ncbi.nlm.nih.gov/40861802/
- https://pubmed.ncbi.nlm.nih.gov/40047238/
- https://pubmed.ncbi.nlm.nih.gov/39107782/
- https://pubmed.ncbi.nlm.nih.gov/38576565/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## OLAPARIB

Mechanism class: PARP inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 7 verified citations, 1 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Olaparib inhibits PARP1, a DNA repair enzyme whose loss in the A549 lung adenocarcinoma model alters the response to DNA-damaging agents such as topotecan, indicating PARP1-dependent DNA damage repair operates in lung adenocarcinoma cells [1]. A subset of NSCLC tumors harbor somatic BRCA1/BRCA2 mutations that could confer homologous recombination deficiency, the context in which olaparib has demonstrated efficacy [2,3].

CAVEAT: Nearly all retrieved clinical evidence for olaparib in lung cancer is in small-cell lung cancer or EGFR-mutant NSCLC transformed to SCLC [3,4,5,7], not lung adenocarcinoma itself; the adenocarcinoma link rests on a single preclinical knockout cell-line study [1] and a case report [2], with no demonstrated clinical benefit or HRD prevalence data in LUAD.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43144912/
- https://pubmed.ncbi.nlm.nih.gov/42923081/
- https://pubmed.ncbi.nlm.nih.gov/42710416/
- https://pubmed.ncbi.nlm.nih.gov/42605066/
- https://pubmed.ncbi.nlm.nih.gov/42601174/
- https://pubmed.ncbi.nlm.nih.gov/42445397/
- https://pubmed.ncbi.nlm.nih.gov/42337800/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## OLMUTINIB

Mechanism class: Bruton's tyrosine kinase (BTK) inhibitor|EGFR inhibitor
Verdict (annotation only): **STRONG** -- 7 verified citations, 9 rejected by the verifier, 2 retrieval round(s)

VERDICT: STRONG

MECHANISM: Olmutinib is a third-generation EGFR tyrosine kinase inhibitor that selectively inhibits the EGFR L858R/T790M mutant receptor, the activating and resistance mutations that drive EGFR-mutant NSCLC [2][5]. Clinically, once-daily olmutinib produced objective responses in a global phase 2 trial of T790M-positive advanced NSCLC progressing on prior EGFR-TKI therapy, confirming on-target activity in this lineage [6][7].

CAVEAT: The evidence is framed at the level of "NSCLC"/EGFR-mutant disease rather than histologically confirmed lung adenocarcinoma, and olmutinib's clinical development was limited (preclinical/derivative work dominates the retrieved set [1][2][3]), so target engagement does not guarantee a disease-modifying role specific to adenocarcinoma.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/39167867/
- https://pubmed.ncbi.nlm.nih.gov/38327635/
- https://pubmed.ncbi.nlm.nih.gov/38003971/
- https://pubmed.ncbi.nlm.nih.gov/34844510/
- https://pubmed.ncbi.nlm.nih.gov/34558640/
- https://pubmed.ncbi.nlm.nih.gov/33434335/
- https://pubmed.ncbi.nlm.nih.gov/33338652/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## OLANZAPINE

Mechanism class: dopamine receptor antagonist|serotonin receptor antagonist
Verdict (annotation only): **WEAK** -- 7 verified citations, 1 rejected by the verifier, 1 retrieval round(s)

VERDICT: WEAK

MECHANISM: The retrieved evidence links olanzapine to lung cancer only through supportive care roles — antiemetic prophylaxis for chemotherapy-induced nausea [1][6], appetite/weight gain in cancer cachexia [3], and management of lorlatinib-induced psychosis permitting continued ALK-TKI therapy [7] — none of which engage tumor-cell biology. The only quasi-biological signal is a retrospective association between olanzapine use and altered immune parameters in lung cancer patients with anxiety/depression, a correlative observation attributed to relief of psychological distress rather than a defined antitumor target [5].

CAVEAT: A class effect is plausible but unproven for this drug — the direct antitumorigenic data in lung cancer cells are for aripiprazole, a different atypical antipsychotic [2], and cannot be extrapolated to olanzapine; conversely, absence of retrieved target-disease association scores may reflect retrieval gaps rather than true absence of a mechanism.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43149066/
- https://pubmed.ncbi.nlm.nih.gov/43132560/
- https://pubmed.ncbi.nlm.nih.gov/42240544/
- https://pubmed.ncbi.nlm.nih.gov/41663276/
- https://pubmed.ncbi.nlm.nih.gov/41446305/
- https://pubmed.ncbi.nlm.nih.gov/41091406/
- https://pubmed.ncbi.nlm.nih.gov/40291168/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## COBIMETINIB

Mechanism class: MEK inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 6 verified citations, 11 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Cobimetinib is a MEK inhibitor that has been clinically combined with alectinib in ALK-rearranged lung cancer on the rationale that ALK-independent resistance frequently proceeds through reactivation of MAPK/MEK-ERK signaling, a pathway central to lung adenocarcinoma driver biology [5][4]. Cobimetinib has additionally been identified as an inhibitor of the YAP-TEAD transcriptional complex, a second oncogenic axis implicated broadly in cancer growth [1].

CAVEAT: The strongest evidence is a small phase Ib trial in ALK-rearranged lung cancer rather than lung adenocarcinoma generally, and none of the retrieved sources report efficacy outcomes or demonstrate that MEK inhibition by cobimetinib produces clinical benefit in lung adenocarcinoma.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42018668/
- https://pubmed.ncbi.nlm.nih.gov/40734624/
- https://pubmed.ncbi.nlm.nih.gov/40210129/
- https://pubmed.ncbi.nlm.nih.gov/40117844/
- https://pubmed.ncbi.nlm.nih.gov/39615410/
- https://pubmed.ncbi.nlm.nih.gov/38276485/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## PYRAZINAMIDE

Mechanism class: fatty acid synthase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 6 verified citations, 18 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The retrieved sources place pyrazinamide only as a component of standard anti-tuberculosis therapy in patients who happen to also have lung adenocarcinoma or other malignancy, i.e., a diagnostic/comorbidity overlap rather than a tumor-biology mechanism [1][4]. The remaining literature addresses TB treatment completion and drug–drug interaction concerns in lung cancer patients and antimycobacterial chemistry, none of which implicate a pyrazinamide target in adenocarcinoma pathogenesis [3][6].

CAVEAT: Absence of retrieved mechanistic evidence is not proof of absence—chronic TB-associated inflammation and its treatment could plausibly interact with lung carcinogenesis [2], and no target-disease association data were available to test whether pyrazinamide engages any human target relevant to lung adenocarcinoma.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41646577/
- https://pubmed.ncbi.nlm.nih.gov/35116724/
- https://pubmed.ncbi.nlm.nih.gov/34600134/
- https://pubmed.ncbi.nlm.nih.gov/30314434/
- https://pubmed.ncbi.nlm.nih.gov/27330780/
- https://pubmed.ncbi.nlm.nih.gov/25903147/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## CAPECITABINE

Mechanism class: DNA synthesis inhibitor|thymidylate synthase inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 6 verified citations, 18 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The retrieved sources describe capecitabine only as a cytotoxic fluoropyrimidine used in gastrointestinal malignancies — e.g., in CAPOX regimens for colorectal cancer [1] and adjuvant therapy for gastric adenocarcinoma, where its toxicity is governed by DPD/DPYD-mediated catabolism [3] — with no data on lung adenocarcinoma biology or targets. The only lung-related sources concern a pulmonary neuroendocrine tumor [5] and colorectal adenocarcinoma metastatic to lung with aberrant TTF-1 expression [6], neither of which establishes a mechanistic link between capecitabine and lung adenocarcinoma.

CAVEAT: Absence of a mechanism in this small, largely case-report-based retrieval set does not mean none exists — a generic antimetabolite acting on DNA/RNA synthesis [3] could plausibly affect any proliferating tumor, including lung adenocarcinoma, and the literature search may simply have missed relevant trials or preclinical work.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/43122222/
- https://pubmed.ncbi.nlm.nih.gov/42871527/
- https://pubmed.ncbi.nlm.nih.gov/42614302/
- https://pubmed.ncbi.nlm.nih.gov/42588704/
- https://pubmed.ncbi.nlm.nih.gov/41503033/
- https://pubmed.ncbi.nlm.nih.gov/41310725/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## QUINIDINE

Mechanism class: sodium channel blocker
Verdict (annotation only): **PLAUSIBLE** -- 5 verified citations, 3 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Quinidine-class compounds act as potassium channel modulators, and ion channel activity regulates proliferation and cell death in lung cancer cells, with the quinidine analog hydroquinidine showing antineoplastic effects in non-small cell lung cancer cells [2]. Quinidine itself has shown selective targeting of lung cancer cells when formulated as methylparaben–quinidine cocrystals in 3D spheroid models [1], and quinidine-epimer cinchona–ferrocene hybrids act as pro-oxidants that sensitize multidrug-resistant NSCLC (NCI-H460/R) cells to paclitaxel [3].

CAVEAT: Nearly all the supporting data concern chemical derivatives or formulations (hydroquinidine, cocrystals, ferrocene–cinchona hybrids) rather than quinidine as administered clinically, in generic NSCLC/cell-line systems rather than lung adenocarcinoma specifically, and no target–disease association data link quinidine's molecular targets to lung adenocarcinoma biology.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38107962/
- https://pubmed.ncbi.nlm.nih.gov/37592773/
- https://pubmed.ncbi.nlm.nih.gov/28737782/
- https://pubmed.ncbi.nlm.nih.gov/24524365/
- https://pubmed.ncbi.nlm.nih.gov/16845450/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## AMLEXANOX

Mechanism class: histamine receptor modulator
Verdict (annotation only): **PLAUSIBLE** -- 5 verified citations, 0 rejected by the verifier, 1 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Amlexanox's targets TBK1 and IKBKE are mechanistically implicated in NSCLC/lung adenocarcinoma biology: TBK1 phosphorylates AGO2 at S417 to form an oncogenic miRISC that drives NSCLC progression and is induced by gefitinib (linking it to EGFR-inhibitor resistance) [2], while IKBKE is a direct substrate of mutant EGFR that activates AKT/NF-κB and is proposed as a therapeutic target in EGFR-mutant NSCLC [5]; TBK1 blockade also suppresses EMT in lung cells via Akt-Erk inactivation [4]. Amlexanox itself has been incorporated into platinum(IV) prodrugs that were active against cisplatin-resistant A549/DDP lung cancer cells, inducing apoptotic and autophagic death [3].

CAVEAT: No retrieved source tests amlexanox as a single agent in lung adenocarcinoma models or confirms that its reported target engagement (TBK1/IKBKE) is achievable at tolerated exposures — the A549 activity in [3] may derive from the platinum moiety rather than amlexanox's kinase inhibition.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/41614858/
- https://pubmed.ncbi.nlm.nih.gov/38351659/
- https://pubmed.ncbi.nlm.nih.gov/36029563/
- https://pubmed.ncbi.nlm.nih.gov/30988282/
- https://pubmed.ncbi.nlm.nih.gov/27287717/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## FEXOFENADINE

Mechanism class: histamine receptor antagonist
Verdict (annotation only): **PLAUSIBLE** -- 4 verified citations, 1 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: In A549 lung adenocarcinoma cells, fexofenadine has been reported to induce ROS-dependent mitochondrial dysfunction and apoptosis while suppressing the pro-survival PI3K/AKT and MAPK pathways, with non-tumorigenic Beas-2B bronchial epithelial cells used as a comparator [1]. This provides a direct, lung adenocarcinoma-relevant cell-based mechanism rather than a target-genetics link, and is the only mechanistic evidence retrieved — the remaining lung cancer citations use fexofenadine merely as a P-glycoprotein probe substrate in drug–drug interaction studies with osimertinib and lorlatinib, not as an anticancer agent [3][4].

CAVEAT: The entire mechanistic case rests on a single in vitro repurposing study in one cell line [1], with no in vivo, clinical, or target-disease association support; fexofenadine is a P-gp substrate with limited tissue distribution [4], so the concentrations producing ROS-mediated cytotoxicity may be unachievable at therapeutic antihistamine dosing, and the effects may be nonspecific rather than H1-receptor- or tumor-biology-driven.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42449698/
- https://pubmed.ncbi.nlm.nih.gov/42108863/
- https://pubmed.ncbi.nlm.nih.gov/38079095/
- https://pubmed.ncbi.nlm.nih.gov/30875094/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## DAPSONE

Mechanism class: bacterial antifolate
Verdict (annotation only): **WEAK** -- 4 verified citations, 20 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: The retrieved literature documents dapsone only as a supportive/dermatologic agent in lung adenocarcinoma patients — resolving osimertinib-induced leukocytoclastic vasculitis without interrupting anticancer therapy [2] and controlling severe afatinib-induced acneiform eruption in EGFR+ non-small-cell lung carcinoma [4] — effects attributable to its anti-neutrophilic/anti-inflammatory action rather than to any tumor-cell pathway. A general proposal to repurpose non-oncology drugs to reduce malignant growth drives is described [3], but no source provides evidence that dapsone engages a specific lung adenocarcinoma oncogenic target.

CAVEAT: Enabling continuation of EGFR-TKI therapy by managing cutaneous toxicity [2,4] could produce apparent associations with lung adenocarcinoma outcomes that reflect adherence and confounding by indication, not any direct mechanistic link to tumor biology.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/42887847/
- https://pubmed.ncbi.nlm.nih.gov/36275908/
- https://pubmed.ncbi.nlm.nih.gov/35626167/
- https://pubmed.ncbi.nlm.nih.gov/34391331/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## DILTIAZEM

Mechanism class: calcium channel blocker
Verdict (annotation only): **PLAUSIBLE** -- 4 verified citations, 6 rejected by the verifier, 2 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Diltiazem, an L-type calcium channel blocker, has been tested directly on A549 lung adenocarcinoma chemoresistant sublines and reported to exert anticancer effects via autophagy and apoptosis, alone or combined with docetaxel or vincristine [2]. More broadly, L-type calcium channel blockers reverse docetaxel/vincristine-induced multidrug resistance in A549 and H1299 NSCLC lines in an ABCB1-independent manner, suggesting a chemosensitizing mechanism relevant to lung adenocarcinoma biology [4].

CAVEAT: The supporting evidence is limited to in vitro cell-line studies at potentially supratherapeutic concentrations, with no target-disease association data or clinical outcomes, so calcium-channel blockade may not be a genuine driver of lung adenocarcinoma biology in patients; [4] also does not clearly specify diltiazem itself among the agents tested.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/38288787/
- https://pubmed.ncbi.nlm.nih.gov/32214849/
- https://pubmed.ncbi.nlm.nih.gov/25731063/
- https://pubmed.ncbi.nlm.nih.gov/19944135/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## BENZBROMARONE

Mechanism class: chloride channel blocker
Verdict (annotation only): **WEAK** -- 3 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: The only link is computational: benzbromarone-type candidates emerge from in silico drug-repositioning and prognostic-signature pipelines that match drug target genes to dysregulated LUAD genes [1][2]. A possible biological handle is efflux transport, since MRP is expressed in non-small-cell lung cancer lines and contributes to drug-transporting activity and chemoresistance [3], but the retrieved sources do not demonstrate that benzbromarone acts on this pathway in LUAD.

CAVEAT: Repositioning predictions [1][2] are hypothesis-generating rankings with no experimental validation in lung adenocarcinoma, and no retrieved source documents any benzbromarone target engagement or antitumor effect, so the apparent association may be an artifact of the prediction algorithm rather than real biology.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/36081949/
- https://pubmed.ncbi.nlm.nih.gov/35261881/
- https://pubmed.ncbi.nlm.nih.gov/9334814/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## METHACHOLINE

Mechanism class: acetylcholine receptor agonist
Verdict (annotation only): **WEAK** -- 3 verified citations, 10 rejected by the verifier, 3 retrieval round(s)

VERDICT: WEAK

MECHANISM: Methacholine appears in the lung adenocarcinoma literature only as an inhaled bronchoprovocation agent used to quantify airway responsiveness, and in that role it distinguished patients by tumour histology (BHR in 17/33 squamous cell vs 3/44 adenocarcinoma cases) rather than acting on tumour biology [3]. Its other retrieved uses are as a physiological challenge in non-malignant models of lung dysfunction, including hypoxia-induced hyperresponsiveness in Malat1-deficient mice and post-ischemic airway function, where the adenocarcinoma connection is via the lncRNA MALAT1 and not via methacholine itself [1][2].

CAVEAT: The apparent link is confounded by use: methacholine is a diagnostic muscarinic agonist, and the association with adenocarcinoma in [3] is an observational histology correlation (indeed a negative one) with no evidence that cholinergic receptor stimulation drives or modifies adenocarcinoma pathogenesis.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/36105289/
- https://pubmed.ncbi.nlm.nih.gov/21148340/
- https://pubmed.ncbi.nlm.nih.gov/12421242/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## GEMFIBROZIL

Mechanism class: lipoprotein lipase activator
Verdict (annotation only): **WEAK** -- 2 verified citations, 1 rejected by the verifier, 1 retrieval round(s)

VERDICT: WEAK

MECHANISM: Gemfibrozil belongs to the fibrate class of PPAR-α agonists, and fibrate use in patients with NSCLC was associated with reduced skeletal muscle loss, consistent with preclinical data that PPAR-α–dependent hepatic ketone production is lost in cancer cachexia [1]. This is a host/metabolic (cachexia) effect in NSCLC patients rather than a demonstrated action on lung adenocarcinoma tumor-cell biology, and no retrieved source shows gemfibrozil affecting adenocarcinoma initiation, growth, or signaling [1].

CAVEAT: The only supporting source is a retrospective observational study of the drug class in NSCLC generally (not gemfibrozil specifically, not adenocarcinoma specifically) addressing muscle wasting, so it is confounded-prone and does not establish any tumor-intrinsic mechanistic link; the second retrieved source [2] is unrelated to gemfibrozil entirely.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/40833872/
- https://pubmed.ncbi.nlm.nih.gov/9816069/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## SULFINPYRAZONE

Mechanism class: uricosuric blocker
Verdict (annotation only): **PLAUSIBLE** -- 1 verified citations, 18 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Sulfinpyrazone acts as an inhibitor of the drug efflux transporter MRP7/ABCC10, whose expression correlates inversely with paclitaxel sensitivity across non-small cell lung cancer cell lines, and pretreatment with sulfinpyrazone altered paclitaxel sensitivity in a resistant lung cancer subline [1]. This links the drug to NSCLC biology indirectly, via chemoresistance modulation rather than via a tumor-initiating or proliferative pathway [1].

CAVEAT: The only supporting evidence is in vitro cell-line work in NSCLC/SCLC lines without adenocarcinoma-specific or clinical data, and sulfinpyrazone's effect is on drug efflux (a pharmacologic modifier) rather than on lung adenocarcinoma pathogenesis itself — so the "mechanistic link to disease biology" may be an artifact of a chemosensitization assay and of sulfinpyrazone's known non-selective transporter/anion-handling activity.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/18445659/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## FLUNISOLIDE

Mechanism class: cytochrome P450 inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 1 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The only retrieved source characterizes flunisolide's aqueous solubility and partitioning into lung surfactant alongside other glucocorticosteroids, framed by an interest in identifying chemopreventive agents with a high therapeutic index for lung cancer [1]. This is a formulation/biodistribution observation and provides no data on glucocorticoid receptor signaling, oncogenic pathways, or lung adenocarcinoma cell biology, so no mechanistic link can be established from the available evidence [1].

CAVEAT: Absence of retrieved mechanistic literature is not absence of a mechanism — flunisolide is a glucocorticoid receptor agonist, and GR signaling could have adenocarcinoma-relevant effects documented in sources not returned here, so this verdict may reflect a retrieval gap rather than true biological irrelevance.

Verified sources that mention the compound:
- https://pubmed.ncbi.nlm.nih.gov/10699268/

Retrieved from pubmed, which is a different corpus from the Europe PMC run the rest of this project reports.


## HALCINONIDE

Mechanism class: glucocorticoid receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PROBUCOL

Mechanism class: atherogenesis inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## BUFLOMEDIL

Mechanism class: adrenergic receptor antagonist|calcium channel blocker
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## PRETOMANID

Mechanism class: nitric oxide donor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## ARMODAFINIL

Mechanism class: unannotated
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## QUINESTROL

Mechanism class: estrogen receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 16 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## OSPEMIFENE

Mechanism class: selective estrogen receptor modulator (SERM)
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 8 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.

## TRAVOPROST

Mechanism class: prostanoid receptor agonist
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 0 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

(no citations passed verification)

No citation survived verification. That is a statement about what this search found, not about the compound.
