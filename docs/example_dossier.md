# Evidence dossier for the selected candidates

Produced by the graph loop, not the single pass. The loop is the worse classifier and the better evidence gatherer; a shortlist needs the second. See the README.

**The verdict label is an annotation, not the finding.** The evaluation showed the loop's weakness is confidence rather than search: it surfaces the right papers and then over-commits on the label. Read the citations and judge the degree yourself.

## Itraconazole

Mechanism class: hedgehog pathway inhibitor
Verdict (annotation only): **INSUFFICIENT_EVIDENCE** -- 3 verified citations, 13 rejected by the verifier, 3 retrieval round(s)

VERDICT: INSUFFICIENT_EVIDENCE

MECHANISM: The retrieved sources describe itraconazole only as a strong CYP3A4 inhibitor used to probe or explain pharmacokinetic drug–drug interactions with NSCLC-directed agents such as erlotinib [1], vebreltinib [2], and brigatinib [3]. None of these sources implicates itraconazole or its molecular targets in lung adenocarcinoma tumor biology — the link is metabolic/pharmacokinetic, not mechanistic for disease pathogenesis.

CAVEAT: Itraconazole may well have genuine antitumor mechanisms (e.g., via signaling pathways or angiogenesis) that simply were not captured by this retrieval set, so absence of evidence here is not evidence of absence; a targeted search on itraconazole's non-antifungal targets could change the verdict.

Verified sources:
- https://pubmed.ncbi.nlm.nih.gov/41953502/
- https://pubmed.ncbi.nlm.nih.gov/42348314/
- https://pubmed.ncbi.nlm.nih.gov/42481921/

## Loratadine

Mechanism class: histamine receptor antagonist
Verdict (annotation only): **PLAUSIBLE** -- 3 verified citations, 15 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Loratadine, an HRH1 antagonist, exerts an off-target effect in lung adenocarcinoma cells that triggers autophagy-mediated apoptosis by deactivating JNK, p38 and STAT3 signaling via PP2A-dependent and -independent pathways, with activity confirmed in a LUAD xenograft model [3]. Separately, HRH1 blockade with loratadine abolished histamine-driven regulatory T cell suppression in a basophil-dependent axis that restrains early lung metastatic seeding, suggesting an immune-mediated route to the same tissue context [2].

CAVEAT: Both supporting studies are preclinical (cell lines, xenografts, mouse metastasis models) and the LUAD effect is explicitly described as "off-target," so the activity may require concentrations unattainable at antihistamine dosing and has no demonstrated clinical anticancer benefit; the only clinical citation [1] uses loratadine merely as supportive care for EGFR-inhibitor urticaria, not as an antitumor agent.

Verified sources:
- https://pubmed.ncbi.nlm.nih.gov/42125848/
- https://pubmed.ncbi.nlm.nih.gov/42977840/
- https://pubmed.ncbi.nlm.nih.gov/39886963/

## Disulfiram

Mechanism class: aldehyde dehydrogenase inhibitor
Verdict (annotation only): **PLAUSIBLE** -- 2 verified citations, 20 rejected by the verifier, 3 retrieval round(s)

VERDICT: PLAUSIBLE

MECHANISM: Disulfiram's known pharmacologic target ALDH1A1 is upregulated via NF-κB/RELA signaling in EGFR-mutant NSCLC and drives stem-like, non-mutational resistance to EGFR-TKIs, implying ALDH1A1 inhibition could be therapeutically relevant in this lineage [1]. Separately, the disulfiram metabolite CuET retains cytotoxicity against cisplatin-resistant human lung cancer cell lines, acting through proteotoxic stress rather than platinum-sensitivity pathways [2].

CAVEAT: Neither source demonstrates that disulfiram itself engages ALDH1A1 to reverse resistance in lung adenocarcinoma — [1] implicates the target but not the drug, and [2]'s CuET activity appears to work through a proteotoxic/NPL4-type mechanism that may be entirely ALDH-independent and not adenocarcinoma-specific.

Verified sources:
- https://pubmed.ncbi.nlm.nih.gov/42493544/
- https://pubmed.ncbi.nlm.nih.gov/42979729/
