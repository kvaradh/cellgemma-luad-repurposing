# PubMed arm 1 (drug-level search), all 36 candidates

Paired against the delivered Europe PMC run. Sorted by verdict then citations.

| drug | PubMed verdict | cites | dropped | EPMC verdict | EPMC cites | moved up | MOA |
|---|---|---|---|---|---|---|---|
| SELINEXOR | STRONG | 9 | 3 | STRONG | 3 |  | exportin antagonist |
| ERLOTINIB | STRONG | 8 | 8 | STRONG | 2 |  | EGFR inhibitor |
| BINIMETINIB | STRONG | 7 | 0 | STRONG | 5 |  | MEK inhibitor |
| BAZEDOXIFENE | STRONG | 5 | 0 | PLAUSIBLE | 2 | **YES** | selective estrogen receptor mo |
| ALPELISIB | PLAUSIBLE | 8 | 0 | PLAUSIBLE | 2 |  | PI3K inhibitor |
| DIPYRIDAMOLE | PLAUSIBLE | 8 | 0 | WEAK | 1 | **YES** | phosphodiesterase inhibitor |
| NOREPINEPHRINE | PLAUSIBLE | 8 | 8 | WEAK | 1 | **YES** | adrenergic receptor agonist |
| VORINOSTAT | PLAUSIBLE | 8 | 0 | WEAK | 1 | **YES** | HDAC inhibitor |
| EVEROLIMUS | PLAUSIBLE | 7 | 9 | INSUFFICIENT_EVIDENCE | 1 | **YES** | mTOR inhibitor |
| PROCARBAZINE | PLAUSIBLE | 5 | 3 | INSUFFICIENT_EVIDENCE | 0 | **YES** | monoamine oxidase inhibitor |
| FEXOFENADINE | PLAUSIBLE | 4 | 10 | PLAUSIBLE | 3 |  | histamine receptor antagonist |
| MEFLOQUINE | PLAUSIBLE | 3 | 14 | INSUFFICIENT_EVIDENCE | 0 | **YES** | adenosine receptor antagonist| |
| SAQUINAVIR | PLAUSIBLE | 3 | 15 | PLAUSIBLE | 1 |  | HIV protease inhibitor |
| SULFINPYRAZONE | PLAUSIBLE | 1 | 18 | INSUFFICIENT_EVIDENCE | 0 | **YES** | uricosuric blocker |
| ENASIDENIB | PLAUSIBLE | 1 | 15 | INSUFFICIENT_EVIDENCE | 0 | **YES** | isocitrate dehydrogenase inhib |
| OLANZAPINE | WEAK | 7 | 16 | INSUFFICIENT_EVIDENCE | 3 | **YES** | dopamine receptor antagonist|s |
| GALANTAMINE | WEAK | 7 | 0 | INSUFFICIENT_EVIDENCE | 1 | **YES** | acetylcholinesterase inhibitor |
| DOCUSATE | INSUFFICIENT_EVIDENCE | 1 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | laxative |
| OXPRENOLOL | INSUFFICIENT_EVIDENCE | 1 | 17 | INSUFFICIENT_EVIDENCE | 0 |  | adrenergic receptor antagonist |
| PIPOBROMAN | INSUFFICIENT_EVIDENCE | 1 | 14 | INSUFFICIENT_EVIDENCE | 0 |  | DNA alkylating agent |
| BUFLOMEDIL | INSUFFICIENT_EVIDENCE | 0 | 4 | INSUFFICIENT_EVIDENCE | 0 |  | adrenergic receptor antagonist |
| ARMODAFINIL | INSUFFICIENT_EVIDENCE | 0 | 8 | INSUFFICIENT_EVIDENCE | 0 |  | unannotated |
| PARICALCITOL | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | vitamin D receptor agonist |
| PREDNICARBATE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | phospholipase activator |
| PHENACEMIDE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | sodium channel blocker |
| BIMATOPROST | INSUFFICIENT_EVIDENCE | 0 | 8 | INSUFFICIENT_EVIDENCE | 0 |  | prostanoid receptor agonist |
| THIOTHIXENE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | dopamine receptor antagonist |
| METAXALONE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | muscle relaxant |
| PROPIVERINE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | acetylcholine receptor antagon |
| DOCOSANOL | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | lipase clearing factor inhibit |
| NATAMYCIN | INSUFFICIENT_EVIDENCE | 0 | 11 | INSUFFICIENT_EVIDENCE | 0 |  | fungal ergosterol inhibitor |
| TELITHROMYCIN | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | bacterial 30S ribosomal subuni |
| ELIGLUSTAT | INSUFFICIENT_EVIDENCE | 0 | 17 | INSUFFICIENT_EVIDENCE | 0 |  | glycosyl transferase inhibitor |
| VILOXAZINE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | norepinephrine reuptake inhibi |
| HEXETIDINE | INSUFFICIENT_EVIDENCE | 0 | 16 | INSUFFICIENT_EVIDENCE | 0 |  | local anesthetic |
| PIRACETAM | INSUFFICIENT_EVIDENCE | 0 | 19 | INSUFFICIENT_EVIDENCE | 0 |  | acetylcholine receptor agonist |

## Before building a case on the eleven that moved up: read the titles

The citation counts are deterministic, but a count is not quality. I resolved
the citations for two of the upward movers and they are not equally sound.

**BAZEDOXIFENE (PLAUSIBLE -> STRONG) holds up, and looks like the best case in
the set.** Two of its five citations are directly on point:

- *Bazedoxifene Inhibits Cell Viability, Colony-Forming Activity, and Cell
  Migration in Human [lung cancer cells]*
- *Bazedoxifene-induced ROS promote mitochondrial dysfunction and enhance
  osimertinib sensitivity*

Those are about this drug in this disease, and the second concerns an
EGFR-inhibitor combination, which is directly relevant to lung adenocarcinoma.
Bazedoxifene is an approved SERM with IL-6/GP130 activity and is **not** being
pursued as a lung cancer therapy, which is exactly the brief.

**DIPYRIDAMOLE (WEAK -> PLAUSIBLE) does not hold up as well.** One of its
citations is *Chlorogenic acid regulates apoptosis and stem cell marker-related
gene expression in A549 cells* -- an A549 paper that almost certainly mentions
dipyridamole only in passing.

That points at a specific, nameable failure mode:

> **Drugs that double as laboratory reagents are systematically overcounted by
> keyword verification.** Dipyridamole is a standard nucleoside-transport
> inhibitor used as a tool compound. Any paper using it as a reagent in a lung
> cell line mentions the drug and a lung term in the same abstract, and so
> passes a rule that asks only whether both appear.

This may be part of the unexplained fourfold pass-rate difference, since fuller
abstracts give reagent mentions more chances to appear. It is a hypothesis, not
a measured cause.

Practical guidance: of the upward movers, treat **bazedoxifene** as a real
finding and check the others drug by drug before building on them. Prefer
candidates whose citations name the drug in the **title**.
