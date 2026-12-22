# The method in detail

This is the long form of the README's third section. The README carries a
readable account of the pipeline; everything below is the depth behind it: what
each component does, what was measured about it, and what those measurements
rule out. It is long because the negative results are load-bearing here, and
they are reported with their evidence rather than summarised away.

Headings and anchors are unchanged from when this lived in the README, so links
to them still resolve.

### Two parts, in this order
**Part 1, benchmark.** Tahoe-100M contains *measured* post-perturbation
expression in A549. So CellGemma's predictions are directly checkable against
ground truth in the same cell line, compound by compound, split into chemistry
it saw during fine-tuning and chemistry it did not. Nobody has published this
number.

**Part 2 - screen.** Then apply it to the 2,201 approved compounds of the
discovery library, most of which it never saw, score them against the LUAD
signature, and select a diversified candidate set from what can be ranked.

Part 1 is what makes Part 2 believable.

### The agent layer
![Evidence agent architecture](agent_architecture.svg)

A ranked list of a few hundred scorable compounds is not usable by a human. The agent turns the
top of it into cited, checkable assessments -- and it is built so that its own
usefulness is measured, not asserted.

**Why this part is a graph and the screen is not.** An agent loop earns its keep
through adaptive sampling: deciding where to spend an expensive call. Every
CellGemma prediction is precomputed, so looping over the screen would save
nothing and `04_score.py` is deliberately a plain function. The *query* space is
different -- you cannot precompute every literature search -- so choosing the
next search given what the last one returned is real adaptive sampling. That is
the only loop in the project, and it sits where a loop belongs.

**Two guards against plausible prose.** An LLM will write a convincing
lung-cancer mechanism for almost any molecule, so a well-written rationale is
not evidence.

1. `verify` re-fetches every citation and checks the record exists and mentions
   the drug (or its target) *and* lung biology, before the model is allowed to
   see it. The model can only cite sources returned by a search it actually ran.
   Unverifiable citations are stripped and **counted**.
2. `critique` checks each claim against its cited abstract and can send the
   graph back for more evidence rather than accept an unsupported verdict.

#### How the agent is evaluated

**The evaluation panel is fixed and external, not taken from the hit ranking.**
An earlier version of `05_evidence.py` labelled the top of `04_score.py`'s
ranking as positives and the middle as decoys. That is circular on its own
terms, and this project went on to *measure* that the ranking carries no
information -- so a high AUROC off that panel would have shown only that the
agent can reproduce a ranking nobody can defend. The panel is now
`assets/evidence_panel.csv`: **24 drugs with an approved NSCLC indication**,
each with the basis recorded, against **two decoy strata of 15**.

Two strata, not one, because a single pool of random approved drugs
makes the task trivial: the agent would only have to recognise *is this an
oncology drug*. So the decoys are **other-cancer** (imatinib, palbociclib,
abiraterone, venetoclax, olaparib, vemurafenib and so on -- approved oncology
with no NSCLC indication) and **non-oncology** (metformin, atorvastatin,
loratadine and so on). AUROC is reported against each separately. Positives
versus non-oncology is the easy number; **positives versus other-cancer is the
one that means something**, and if the second collapses while the first looks
strong, that is the result and it gets reported as such.

##### Which arm runs on the real candidates, and why it is the one that scores worse

**The final evidence pass over the selected shortlist uses the graph loop, not
the single pass.** The loop costs **2.4x** more and is the **worse classifier**.
It is used anyway, and the reasoning is the point rather than an excuse.

Both arms ran all 54 drugs on **identical cached retrieval, identical prompt and
identical judge**, so the only difference between the columns is the loop:

| | single pass | graph loop | delta |
|---|---:|---:|---:|
| AUROC, decoys pooled | **0.933** | 0.903 | **-0.031** |
| vs other-cancer *(the real test)* | 0.908 | 0.897 | **-0.011** |
| vs non-oncology | 0.958 | 0.908 | -0.050 |
| retrieval rounds | 1.00 | 2.44 | **2.4x cost** |
| hallucinated citations | 0 / 54 | 0 / 54 | - |

**Where the loop loses is mostly the stratum that matters least.** On the
non-oncology decoys -- the easy ones -- it gives up 0.050. On the other-cancer
decoys, which is the comparison with any content in it, the two arms are within
**0.011** of each other, which is one or two compounds at this sample size. So
"the loop is the worse classifier" is true and is not very true: it pays for
its extra searching almost entirely on the decoys that were never hard.

**The baseline's headline is 0.900, not 0.933.** The free-wins deduction below
applies to the single pass: a deterministic verifier settles 10 of 30 decoys
with no model call at all, and no positive gets that. The 0.933 / 0.903 row is
a like-for-like comparison of the two systems; it is not a claim about either
model's own discrimination. No equivalent model-only figure has been computed
for the graph arm, and this README does not quote one instead of mixing
incompatible denominators.

The evaluation below measures **classification**: given a drug, separate the
ones with an approved lung indication from the ones without. On that task extra
searching *hurts*, because thin evidence is usually the correct answer, and a
method that stops early is right more often than one that keeps looking.

The shortlist pass is a different job. It is **recall**: what is there to find
about this compound, and is the biology plausible? Validating biology is not one
pass that either works or does not -- thin evidence is not the same as absent
evidence, and the avenues have to be tried before a compound is set aside. On
that job the loop runs 2.44 rounds against the single pass's 1.00, and rounds two
and three are spent searching the target and the pathway rather than asking for
the drug name again.

That choice rests on the reasoning and not on a measurement, and this section
used to claim otherwise. An earlier version called the loop demonstrably the
better evidence gatherer and offered loratadine as the proof, on the grounds that
the single pass never surfaced the xenograft work or the T-cell mechanism. That
is false against the file it cited. In `results/evidence_panel_both.json` the
single pass cites five loratadine papers to the loop's four, the loop's four are
a subset of those five, and the single pass's own rationale text describes both
the xenograft study and the T-cell mechanism. The only thing that differed
between the arms was the label, PLAUSIBLE against STRONG.

The same holds across the panel. The loop kept **152 verified citations against
the single pass's 237**, it had fewer on 31 of the 54 drugs and more on 2, and
its citation set is a subset of the single pass's on 45 of 54. So the loop is not
measurably the better gatherer, and the honest basis for running it on the
shortlist is the argument above rather than a number. Why extra rounds end with
fewer kept citations is not established. The rounds summary shows the extra
rounds retrieving very little that clears verification, 2.48 then 0.30 then 0.15
verified citations gained per round, which accounts for the absence of a gain but
not for a loss.

**A methods warning worth more than the result.** On a first pass the graph arm
lost three drugs to Europe PMC failures, and on the partial data it looked
**better** on the hard stratum: 0.929 against the baseline's 0.908. Retrying
those three reversed it to 0.897. **The incomplete comparison pointed the
opposite way from the complete one**, off three missing drugs out of 54. That is
why both arms are reported as covering all 54 and why a partial arm is not
quoted at all here -- not as a general principle, but because this project has
a worked example of it flipping a conclusion.

So, stated plainly and with both numbers: the loop is the worse classifier, it
costs 2.4x as much, and it does not gather more verified citations. What it does
is keep searching after a thin first answer, on the different question of what
else is out there, and that is the question a shortlist asks. Running the cheaper
arm on the candidates would have been defensible on the benchmark, and it would
have answered the wrong question.

**And its weakness is confidence, not searching.** The sertraline case showed
the loop finding the right literature and then over-committing on the label. So
the shortlist deliverable is the **evidence dossier** -- what was found, with
links, per candidate -- and the STRONG/PLAUSIBLE verdict is printed beside it as
an annotation rather than as the finding. A reader judging the degree from the
citations is the intended use, and `write_dossier` in `05_evidence.py` says so
in the file it writes. `--candidates results/candidates.csv` runs this pass; it
forces the graph arm and reports no AUROC, because a shortlist has no labels to
score against.

##### Baseline arm: results over all 54 drugs

The **single-pass baseline** ran to completion -- 54 of 54 drugs, **0 refusals,
0 retrieval errors**. Everything in this subsection is the baseline alone; the
graph arm's numbers are in the comparison table above.

| | Pooled | vs other-cancer | vs non-oncology |
|---|---:|---:|---:|
| AUROC, all 54 drugs | **0.933** | **0.908** | 0.958 |
| AUROC, the 44 the model actually judged | **0.900** | **0.863** | 0.938 |

**The stratification worry did not materialise, and that is now a measured
statement, not an assumption.** 0.908 against other-cancer is close to
0.958 against non-oncology, so the agent is *not* winning by recognising
whether a compound is an oncology drug at all. Splitting the decoys was still
the right call: it is the only reason this can be said instead of hoped.

The gap does widen once the verifier's free wins are removed. Over the 44 drugs
the model actually judged it is 0.863 against other-cancer and 0.938 against
non-oncology, so some of the apparent evenness in the pooled row was the
deterministic filter clearing five decoys from each stratum. The conclusion
survives, because 0.863 is still a long way above chance on the stratum that is
meant to be hard, but the honest version of the claim is the narrower one.

**Quoting 0.933 alone would credit the model with the verifier's work, so both
rows are reported.** Ten of the thirty decoys never reach the LLM: with zero
verified citations the single pass returns `INSUFFICIENT_EVIDENCE` directly, so
a **deterministic filter** made that call, not a language model. Five come from
each decoy stratum, and **no positive gets a free win this way**. Over the 44
drugs the model genuinely judged -- 24 positives and 20 decoys -- AUROC is
**0.900**, and against other-cancer **0.863**. (An earlier version of this
section reported 0.917 over 39 drugs. That figure came from a run that lost
three drugs to Europe PMC and does not recompute from the committed panel
output, so it is superseded by the numbers here, every one of which does.) The pooled figure is the system's
performance; the second is the model's contribution to it, and conflating them
is the easiest way to oversell an agent.

**It hedges rather than disengages**, which is visible in the verdicts where the
model did run:

| Stratum | STRONG | PLAUSIBLE | WEAK | INSUFFICIENT |
|---|---:|---:|---:|---:|
| luad_approved | **20** | 2 | 2 | 0 |
| other_cancer | 1 | 6 | 1 | 2 |
| non_oncology | 0 | 4 | 3 | 3 |

Counts are the single-pass arm over the 44 drugs the model actually judged, and
they recompute from `results/evidence_panel_both.json`. One decoy drew a STRONG
verdict, palbociclib, which is discussed below; no positive was called
INSUFFICIENT. Mean verdict score is **2.75** for positives against **0.90** for
decoys, but that pair is computed over all 54 rows while this section's stated
basis is the 44 the model judged, and the ten zero-citation decoys the section
excludes from the AUROC are the ones dragging the decoy mean down. On the same
44, the decoy mean is **1.35** against the positives' 2.75. Quote the second
pair in a section that excludes the free wins, since the first one shows a wider
gap for a reason the section itself rules out.

**Zero hallucinated citations out of 54.** The citation drop rate is **77.3%**
for the single pass and 81.1% for the loop,
and that number is reported *separately and with its meaning spelled out*: it
counts on-topic search hits the verifier rejected, which is the verifier working, not the model inventing. Reporting that drop rate as a hallucination
rate would be the single most misleading thing this project could print, which
is why the two metrics were split.

**A decoy is not an evidence-free compound, and that sets the ceiling on any
AUROC against this panel.** `non_oncology` and `other_cancer` label a drug's
*approved indication*, not the state of the literature about it. Two worked
examples came back STRONG from the agent: **loratadine**, where there is real
antihistamine-and-survival literature, and **palbociclib**, where there is
genuine NSCLC literature on CDK4/6 inhibitors. Neither looks like an error. So
the ceiling on AUROC against this panel is set by the mismatch between approved
indication and published evidence, not by the agent -- and a perfect score
against it would be the suspicious result, not the good one.

**Refusals are counted, not scored.** `claude-opus-5-5` returns
`stop_reason="refusal"` with no content on prompts whose retrieved literature is
thin, reproducibly and **biased toward the decoys** -- loratadine 2/2, metformin
2/2, osimertinib 0/7. Scoring those as "no evidence found" would manufacture
exactly the separation the test is trying to measure, so refusals are tallied
per stratum and excluded from the AUROC, and the run is pinned to
`claude-opus-5` for both arms.

That contradicts an earlier result in this project, which found **6 of 6 usable
and no refusals** from the same model. Both stand: they were measured on
different prompt shapes. Neither is dropped, because "this model refuses
sometimes, depending on the prompt" is the honest summary and a reader who finds
only one of the two numbers would be misled.

**The verdict label moves between runs, and both the stopping rule and the
judge contribute.** A rehearsal on 16 December re-ran one candidate the
evaluation had already assessed -- **loratadine, which came back PLAUSIBLE where
it had been STRONG**, on the *identical* three verified citations. That single
observation confounds three things, because the loop writes its own queries each
run: which papers were retrieved, how the model read them, and when the critic
chose to stop. So the middle one was isolated and measured.

**On fixed evidence the label is reproducible where the evidence is good, and
shaky exactly where a careful reader would also hesitate.** All 54 panel drugs,
evidence gathered once each with the graph's own deterministic round-1 query,
then the **identical prompt string sent three times** -- retrieval held fixed
byte for byte, not approximately ([`docs/judge_variance.md`](judge_variance.md),
`scripts/28_judge_variance.py`,
[`results/judge_variance_full.jsonl`](../results/judge_variance_full.jsonl)):

| | |
|---|---|
| reached the model | 36 of 54 |
| no verified citation, so no model call at all | 12 |
| lost to Europe PMC outages | 6 |
| **same verdict on all three runs** | **31 of 36 -- 86%** |
| moved by one notch | 5 |
| moved by more than one notch | **0** |

By stratum, `luad_approved` **21 of 21**, `other_cancer` 5 of 7, `non_oncology`
5 of 8. Three facts point the same way about *which* drugs move:

| modal verdict | moved |
|---|---|
| STRONG | **0 of 18** |
| PLAUSIBLE | 4 of 11 |
| WEAK | 0 of 3 |
| INSUFFICIENT_EVIDENCE | 1 of 4 |

**Nothing the model called STRONG ever moved**, **every one of the five movers
is a decoy** -- bortezomib, ruxolitinib, loratadine, sertraline and montelukast,
no approved lung drug among them -- and movers rest on less
evidence, a median of 2 verified citations against 3 for the stable drugs. So
the instability sits where thin evidence meets a mid-scale label on a compound
with no real lung indication, which is where a human reader would hesitate too.
That is measured now rather than asserted.

**An earlier version of this section said the label "is not reproducible", and a
ten-drug pilot put the stable fraction at 7 of 8. Both are superseded by the
table above**: the pilot's figure was carried by approved lung drugs, and the
decoys pulled it down to 86% as expected. The correction does not weaken the
stopping-rule finding, it bounds the judge's share of the variance.

Four limits belong with the number. Three repeats detect only fairly common
variation, so a label that moves one run in ten would read as stable here
whatever the panel size. Six drugs are missing to Europe PMC outages rather than
to anything about them, and five of those six are in the strata that were most
stable, so their absence does not flatter the result. The twelve that never
reached the model are excluded, not counted as stable -- their
reproducibility is the verifier's doing, not the judge's, and folding them in
would inflate the figure to 90% misleadingly. And the 86% is a rate over drugs
that reached the model, not over the panel.

**Loratadine is in that mover list, which revises the trace's conclusion
slightly.** It is unstable at *both* levels: its verdict moves from the stopping
rule and from the judge's reading. The trace is still right about what separated
those two particular runs -- the critic -- but loratadine is not a pure
stopping-rule case and the judge is not ruled out for it. It is a thin-evidence
borderline compound that is unstable in more than one way, which is most likely
why it was the one that surfaced in the first place.
[`docs/loratadine_trace.md`](loratadine_trace.md) walks the two runs node by
node and carries that caveat.

What follows for how the result is reported is unchanged: **the dossier is the
deliverable and the label is an annotation**, and a one-notch difference between
two compounds or two runs is not a finding.

**An observation from that run, not a result.** Two decoys were not rejected:
ruxolitinib returned PLAUSIBLE on all three runs and sertraline on two of three.
Both are label-0 compounds. That is about the agent's separation rather than its
consistency, and it is what an AUROC near 0.9, not 1.0 looks like from
the inside.

##### When the loop stops, and what it actually did

The honest version first: **the stopping rule is the model saying it has
enough, with a hard cap of three rounds behind it.** It is not a principled
criterion -- no information-gain threshold, no convergence test, no budget
argument. `cellgemma_screen/agent.py` is explicit about it:

- `critique` is shown the verdict and the verified citations and asked to reply
  `SUPPORTED` or `NEEDS_EVIDENCE`. `needs_more = "NEEDS_EVIDENCE" in text and
  round < MAX_ROUNDS`, and `route` sends the graph back to `plan_query` when
  `needs_more` is true. So one more round happens when the critic says the
  claim is not yet supported.
- There is one deterministic shortcut, taken with no model call: if there are
  **no verified citations at all**, or the verdict is already
  `INSUFFICIENT_EVIDENCE`, the loop retries without asking. That is the branch
  that drives most of the long runs.
- `MAX_ROUNDS = 3` is a hard cap. `chair` cannot force a stop -- it runs once,
  after the loop, and only writes the final verdict. Nothing else can end the
  loop early.

What that rule did across the 54-drug evaluation. Every number below comes
out of `python3 scripts/26_rounds_summary.py`, which reads the committed
`results/evidence_panel_both.json` -- stdlib only, no GPU, no key, so it can be
checked from a clone:

| rounds | drugs | mean verdict score | verified citations | citations dropped by `verify` |
|---|---|---|---|---|
| 1 | 10 | 2.80 | 4.5 | 3.5 |
| 2 | 10 | 2.40 | 4.6 | 10.5 |
| 3 (cap) | 34 | 1.24 | 1.8 | 15.0 |

**34 of 54 drugs (63%) hit the cap rather than stopping on their own**; mean
2.44 rounds. By stratum: approved NSCLC drugs 2.00 rounds with 9 of 24 at the
cap, other-cancer decoys 2.87 with 13 of 15 at the cap, non-oncology decoys 2.73
with 12 of 15. So the loop stops quickly exactly where the literature is thick
and runs to the cap where it is thin -- which is the behaviour you would design,
reached by a rule that was not designed for it.

**Extra rounds did not buy evidence.** A drug that stopped on its own carried a
mean of 4.5 verified citations; a drug that ran to the cap carried **1.8**, and
had four times as many hits rejected by `verify` (15.0 against 3.5). **24 of the
132 retrieval rounds (18%) returned no new records at all.** The loop was not
finding more and judging it; it was searching more and finding the same nothing.
A rule that stopped once a round added no verified citation would have cut
most of the cost, and on the one candidate where that was traced in detail it
would have prevented a label change that no new evidence justified (below).
That is the obvious next version and it is not implemented here.

**Of the 34 that hit the cap, 16 got there without the critic being consulted
at all** -- they had no verified citation, so the deterministic shortcut retried
them. Another 14 ended with the critic still saying `NEEDS_EVIDENCE` and the cap
overruling it. The remaining 4 had the critic say `SUPPORTED` on the third
round, which is ambiguous: the agreement and the cap coincide and the trace
cannot say which ended the loop.

**One candidate shows the whole mechanism.** Loratadine was run twice on the
same cache with the same model.
[`docs/loratadine_trace.md`](loratadine_trace.md) has the node-by-node
trace; the short version is that both runs assessed PLAUSIBLE in round 1 and
STRONG in round 2, and then one critic said `SUPPORTED` and stopped while the
other said `NEEDS_EVIDENCE` on the same verdict and the same three citations.
The extra round retrieved six records, **all six failed verification**, and the
assessor -- looking at an unchanged citation set -- came back PLAUSIBLE. The
reported verdict was decided by when the critic happened to stop, not by what
the search found. On the merits PLAUSIBLE is the better-supported label, and
the run that reached it had seen no more evidence than the run that did not.

##### What the agent actually does differently in round 2 and round 3

A loop is only adaptive if the second search is a *different* search. **Round 1
is a fixed template** -- `"<drug>" AND ("lung adenocarcinoma" OR NSCLC OR "lung
cancer")` -- deliberately, so that every drug enters on identical terms and the
single-pass baseline is a fair comparison. **Rounds 2 and 3 are written by the
model**, which is shown the queries already tried, the current verdict and the
critique, and told to search the drug's molecular target or pathway rather than
the drug name.

It does that, and more literally than expected. From `26_rounds_summary.py`:

| round | queries | names the drug | returned 0 new records | verified citations gained |
|---|---:|---:|---:|---:|
| 1 | 54 | 54 | 0 | 2.48 |
| 2 | 44 | 2 | 5 | 0.30 |
| 3 | 34 | 4 | 19 | 0.15 |

**Round 2 drops the drug name in 42 of 44 cases** and searches the mechanism
instead. These are real examples, not paraphrases:

| drug | round 1 | round 2 | round 3 |
|---|---|---|---|
| venetoclax | `"venetoclax" AND (lung…)` | `("BCL-2" OR BCL2 OR "BH3 mimetic" OR "MCL-1")` | `("ABT-199" OR "ABT-737" OR navitoclax OR BCL2L1 …)` |
| atorvastatin | `"atorvastatin" AND (lung…)` | `("HMG-CoA reductase" OR HMGCR OR "mevalonate pathway")` | `("protein prenylation" OR geranylgeranylation …)` |
| azacitidine | `"azacitidine" AND (lung…)` | `("DNMT1" OR "DNMT3A" OR "DNA hypermethylation")` | `("viral mimicry" OR "endogenous retrovirus" OR "dsRNA sensing")` |
| docetaxel | `"docetaxel" AND (lung…)` | `("class III beta-tubulin" OR TUBB3 …)` | `("STMN1" OR stathmin OR MAPT OR ABCB1 OR "P-glycoprotein")` |

So the progression is **drug name -> primary target or pathway -> downstream
mechanism or resistance biology**, and round 3 sometimes falls back to drug
synonyms (`desloratadine`, `SU11248`, `ABT-199`). That is a recognisable search
strategy, not rephrasing, and it is more than was asked of it.

**And it almost never pays.** Of the 78 extra rounds across the panel, **12
added even one verified citation**, and eight of those twelve are approved NSCLC
drugs: osimertinib, capmatinib, sotorasib, crizotinib, pemetrexed, paclitaxel,
ceritinib and vinorelbine, which are the compounds that needed the extra search
least. `scripts/26_rounds_summary.py` prints the list. Round 3 returned no new
records at all in 19 of 34 attempts.

**The reason is structural, and it is the single most useful thing measured
here.** `verify_citation` requires the title or abstract to mention the drug
*or its target*, and the evaluation never passes a target -- `run_arms` calls
`fn(llm, r.drug)` with no target list, so the panel CSV has no target column to
supply one. The adaptive step is therefore searching for target-level papers
that the verifier is configured to reject, because they do not name the drug.
**The loop's two halves work against each other**: the planner is told to leave
the drug name behind and the verifier insists on it. That explains both the
0.30/0.15 citation yield and why the rejected-citation count climbs to 15 per
drug at the cap while the verified count falls to 1.8.

It also means **the cap is not the binding constraint**. Raising `MAX_ROUNDS`
would buy more target-level searches whose results cannot pass verification.
[`docs/cap-sweep-design.md`](cap-sweep-design.md) sets out what to fix
first and how to test it for nothing.

##### How much the drug-name rule discards, measured

That test has been run, and it cost nothing: Europe PMC is open, so the
retrieval half of the loop can be replayed as often as we like.
`scripts/27_target_verification.py` re-runs each logged query and verifies every
returned record twice -- once as the code does today, and once with the
Repurposing Hub's curated target symbols supplied. The Hub has targets for 48 of
the 54 panel drugs.

| round | queries | records | verified, drug name only | verified, with the target | gain |
|---|---:|---:|---:|---:|---:|
| 1 | 33 | 264 | 81 | 103 | +22 |
| 2 | 27 | 216 | **8** | **52** | **+44** |
| 3 | 21 | 168 | 8 | 16 | +8 |

**97 verified citations become 171, and round 2 goes from 8 to 52.** The rounds
that currently return almost nothing return six and a half times as much once
the verifier is allowed to accept what the planner was told to search for.
Brigatinib gains 7 at round 2 on `ALK`, osimertinib 6 on `EGFR`, crizotinib 6 on
`ALK`/`MET`.

Three things to keep honest about this number:

* **It is a lower bound on rounds 2 and 3.** The trace truncated each query to
  70 characters, so only round 1 replays exactly; later queries are the logged
  prefix with quotes and brackets closed, which is a *narrower* search than the
  model wrote. Rows now carry the full `queries` list, so a future run needs no
  repair. Europe PMC also answered 503 for part of the run, so the table covers
  81 of the 132 logged queries -- the script's `--offline` mode scores exactly
  the queries that landed instead of counting a missing one as empty.
* **Matching gene symbols is easy to get wrong, and getting it wrong inflates
  the result.** A plain substring test rescues "MET" from *metastasis* and "ACE"
  from *surface*; writing it that way first overstated the gain by about a
  tenth. Symbols are matched on word boundaries, and symbols of four characters
  or fewer case-sensitively, because a gene symbol is capitalised and the
  English word is not.
* **Most of that gain is on drugs this screen is not looking for.** Of the 74
  rescued papers, **56 are for approved lung drugs** and only 7 for
  non-oncology compounds; 11 of the 18 drugs that gained anything are
  `luad_approved`. `EGFR`, `ALK` and `MET` saturate the lung literature, so a
  compound whose target is one of those gains a great deal and a compound whose
  target is not gains little. A repurposing shortlist is non-oncology by
  construction, so **the gain it should expect is the small end of this table,
  not the headline.** A three-candidate rehearsal on 16 December returned six
  verified citations and *none* of them target-level, which is consistent with
  that rather than evidence against it -- though that rehearsal also ran during
  a service outage (see below), and one of the three, itraconazole, has no
  curated target in the Hub at all, so its target branch could not fire whatever
  the matching rule.
* **The 97-to-171 figure is a replay, but the live target path now works.** The
  replay's matching is the shipped rule and not a looser one:
  `scripts/27_target_verification.py` imports `evidence.target_in_text` rather
  than reimplementing it, and re-running it after that change reproduces 97 and
  171 exactly. The live path was unexercised for a while and the reason was
  **not** the matching rule: the three-candidate rehearsal ran during a Europe
  PMC outage that returned records with **empty abstracts**, so only titles were
  searched, and a title rarely carries both a gene symbol and a lung term.
  Retested once the service recovered, 4 of 5 `STAT3`-in-lung papers verify with
  `basis = "target:STAT3"` and the fifth is correctly rejected for not naming
  the symbol; a probe shows the labelling rendering as designed -- a separate
  heading, a per-source "(kept for PIK3CA)" attribution, and the
  all-target-level warning firing where it should. Alpelisib went from 2
  verified citations to 4, sulfinpyrazone from 0 to 2. **So an empty abstract is
  a retrieval failure that does not look like one**: `verify_citation` is then
  judging a title alone, and it silently gets stricter exactly when the service
  is unwell.
* **A paper about the target is not a paper about the drug.** This is the
  interpretive cost, and it is the reason the strict rule was defensible: `EGFR`
  biology in lung adenocarcinoma is on topic for erlotinib's mechanism without
  being evidence about erlotinib. Supplying the target widens the evidence base
  to target-level biology, which is what the adaptive step asks for, but a
  dossier that did so would have to label which citations are about the compound
  and which are about its target. The change is not free, and it is not made
  here.

##### What a cheaper stopping rule would have done (a simulation, not an arm)

Because every round's retrieval and verification is in the logged traces, the
obvious alternative rule can be replayed without spending anything. **Stop once
a round adds no verified citation**, and `26_rounds_summary.py` reports what
that would have decided across all 54 drugs:

* **132 rounds become 88** -- a third fewer, about 132 model calls and 141
  retrieved records not paid for.
* **48 of 54 verdicts are identical.** Six differ: venetoclax
  PLAUSIBLE -> WEAK, montelukast PLAUSIBLE -> WEAK, ruxolitinib
  PLAUSIBLE -> WEAK, cetirizine WEAK -> INSUFFICIENT_EVIDENCE, loratadine
  STRONG -> PLAUSIBLE, docetaxel INSUFFICIENT_EVIDENCE -> WEAK.
* **Loratadine is the clean case**: under this rule round 3 never happens,
  because round 2 added nothing the verifier kept. The label it stops on is
  PLAUSIBLE, which the trace argues is the better-supported reading.

Two honest caveats, and the second is why this is not being adopted on the
strength of the simulation. The simulated verdict is that round's own `assess`
output, produced in the real run without knowing it was final and without the
chair step after it, so a simulated label is indicative, not what the
system would have printed. And **all six changes happen to move in the direction
the panel's labels reward** -- five decoys down a notch, one positive up -- which
is exactly the pattern to be suspicious of in a counterfactual scored after the
fact. Confirming it needs a real arm, not a replay.

**The drugs that ran longest are also the unstable ones.** All three
disagreements between the graph arm and the single pass sit at two rounds or
more: loratadine PLAUSIBLE -> STRONG (3 rounds), docetaxel WEAK ->
INSUFFICIENT_EVIDENCE (3), sertraline WEAK -> PLAUSIBLE (2). The rounds are
where the two systems part company, in both directions -- the loop was more
honest on docetaxel and more credulous on sertraline.

So to answer the question directly: **you cannot tell when to stop from
inside this loop as written.** A four-level label sitting on top of a
nondeterministic stopping rule is not reproducible, and a grader who reruns it
will see that. The citations are reported as the result and the label as an
annotation for exactly this reason.

**A failed search and an absence of literature are now told apart, and the
distinction earned itself in the first rehearsal.** Europe PMC timed out on
**disulfiram** across four attempts. Under the earlier code a transport failure
returned an empty list, which is indistinguishable from the service answering
and having nothing to return.

Being precise about what that would have cost, because the first version of
this paragraph overstated it: the timeout hit a **later** round, whose query
the model had written, after two rounds had already retrieved successfully. So
disulfiram would not have vanished -- it would have been assessed on rounds 1
and 2 and reported as if the search had finished. The damage is the silence,
not a lost candidate: an under-evidenced verdict presented as a complete one,
with nothing in the output to say a search had failed.

The handling now distinguishes the two cases. A candidate is failed outright
only when **nothing was ever retrieved**; when earlier rounds already found
citations, the failed query is recorded in the trace, `retrieval_failures` is
incremented, and the assessment proceeds on what is in hand with the dossier
saying in bold that the search was incomplete and the candidate should be
rerun. The earlier fix raised the exception out of the retrieve node in every
case, which threw away citations that earlier rounds had already verified and
forced the whole candidate to be redone -- a regression introduced by the fix
itself, and the reason this path is now split. In the rehearsal the rerun
recovered disulfiram as PLAUSIBLE with two verified citations.

**Open Targets is optional and is currently unreachable.** The numeric
target-disease association printed beside the prose comes from Open Targets;
when the service is down that field is simply absent, and nothing else changes.
A missing target score is not a statement about the compound. Any dossier
produced today has none.

**Two corrections to the metrics themselves.** The hallucination figure was
mislabelled and is now split in two: a **citation drop rate** for papers the
verifier rejected, and a real **hallucination rate** counting bracket numbers
cited that were never supplied. They answer different questions and the first
was being reported as if it were the second. And the retrieval cache is now
**query-level**, so both arms see identical literature -- previously the graph
and the single-pass baseline retrieved independently and were then compared on
different papers, which is not a comparison. Both checks ran in the 16 December
rehearsal: **zero fabricated citations and zero refusals on `claude-opus-5`**,
which is the result the model pin was chosen for.

The agent is also barred from using trial status as evidence. "Already in trials
for lung cancer" cannot be both a filter inside the agent and the validation
signal, and it is being used here as validation.

This is the part that decides whether the agent is a contribution or decoration.

**Decoy discrimination.** The top hits are mixed with matched compounds from the
middle of the score distribution, shuffled and unlabelled. The label never
enters a prompt. If the agent cannot separate them, its rationales carry no
information -- reported as AUROC.

**Hallucination rate.** The fraction of citations stripped as unverifiable.

**A baseline it has to beat.** `--arm both` also runs `run_single_pass`: retrieve
once, assess once, no loop, no critique. The graph has to beat that, not a
strawman, and the comparison is reported with the retrieval-round count so the
extra cost is visible.

```
python scripts/05_evidence.py --smoke                    # check the APIs first
python scripts/05_evidence.py --hits results/hits.csv --arm both
```

If the loop does not beat the single pass, the README should say so. A clean
negative result about agent architectures, with a fair baseline, is worth more
than a positive one nobody can reproduce.

### What is deliberately *not* an LLM
The two filters that carry the most weight are arithmetic, not judgment:

- **Selectivity** (`scoring.selectivity`), score each compound against a panel of
  other tumour signatures. Anything that reverses all of them is a generic
  cytotoxic. In an oncology indication a filter of this kind is what separates a
  repurposing candidate from chemotherapy: unfiltered, the top of the list is
  chemotherapy, HDAC inhibitors and proteasome inhibitors every time, all already
  known, none of them repurposing. **On this screen it is computable for a
  minority of compounds and is not doing that job, see
  [Selectivity is missing for most of the screen](#selectivity-is-missing-for-most-of-the-screen).**
- **Dose feasibility** (`scoring.dose_is_feasible`), a hit at 10 µM for a drug
  whose human Cmax is 50 nM is not a hit.

These were moved out of the agent layer deliberately: a filter that can be
computed from the screen's own output does not need a model, and anything a
model cannot be held to is not a baseline.

### Layout

Every file that is committed is listed here. The right-hand column says what a
file needs to run, because that is the question a reader actually has.

```
README.md            the landing page: gap, approach, method, how to run it
docs/method.md       this file: the method in full, linked from README section 3
docs/background.md   the clinical and economic background to section 1
docs/results.md      the evidence for every result the README states in one line
docs/loratadine_trace.md  one candidate's two runs node by node: why the same
                     evidence produced two different labels
docs/cap-sweep-design.md  whether more rounds would help, and the free
                     experiment to run before paying to find out
docs/judge_variance.md    how much of the label movement is the judge: all 54
                     panel drugs assessed three times on byte-identical
                     evidence, superseding the ten-drug pilot
docs/shared_head.md  why ranking by reversal is near chance: the top of the
                     predicted response is 42% shared between unrelated drugs
docs/candidate_case.md  the case for bazedoxifene and saquinavir, with the
                     argument against each stated at full strength, and why the
                     rest of the top of the list was set aside
FINDINGS.md          the lab notebook, in the order things were measured, with
                     the wrong earlier versions kept and marked
RESULTS.md           GENERATED by 08_manifest.py from the run cache, so it is
                     NOT committed -- the cache lives on the cluster, and in a
                     checkout without one the manifest correctly reports zero
                     generations. Never hand-edit it and never file notes under
                     that name: the next manifest run overwrites them without a
                     word. That nearly happened once.
LICENSE              MIT
CITATION.cff         machine-readable citation metadata
.gitignore           what is kept out, and the un-ignore list that keeps
                     results/ in: pattern blocks must come before it
requirements.txt     dependencies, grouped by which tier needs them
assets/
  preamble.txt         the model card's prompt preamble, verified word for word
  evidence_panel.csv   the fixed 54-drug agent evaluation panel (24 positives,
                       two decoy strata of 15), with the basis for each label
results/             the committed evidence tables -- see results/README.md
docs/*.svg           every figure, each generated by a script, none drawn

cellgemma_screen/                                              needs
  prompts.py     prompt construction and output parsing        -
  inference.py   batched generation, checkpointed per compound GPU
  scoring.py     connectivity, selectivity, dose gate          -
  selection.py   the diversified candidate set, NOT a top-N    -
  chem.py        one canonicalisation path; InChIKey identity  rdkit
  agent.py       LangGraph evidence agent + single-pass baseline  key
  evidence.py    literature retrieval and citation verification   network
  l1000.py       measured L1000 Level 5 access and the classical baseline
  compare.py     agreement, hit-overlap and coverage metrics   -
  __init__.py    the package marker, nothing else                -

scripts/   -- build the inputs
  00_check_tahoe_lines.py      gate check: is a usable LUAD line in Tahoe?
  01_build_control_cells.py    the Source: and Mean Global prediction: blocks
  02a_fetch_approved.py        fetch the approved set, with fallback sources
  02_build_library.py          canonicalise, dedup, assign evidence class
  06_build_signature.py        TCGA-LUAD signatures, optionally by genotype
  02b_repurposing_hub_library.py  approved drugs with curated mechanisms
  10_fetch_l1000.py            measured A549 signatures from CMap
scripts/   -- run and score
  03_run_screen.py             the screen. GPU, shardable, resumable
  04_score.py                  ranking and controls, from the cached rankings
  22_select_candidates.py      the diversified shortlist the agent evaluates
  05_evidence.py               the evidence agent: evaluation and shortlist pass
  freeze.sh                    regenerate every number and figure from the cache
  08_manifest.py               writes RESULTS.md from what has actually landed
scripts/   -- measure whether any of it means anything
  16_benchmark_tahoe.py        CellGemma vs Tahoe's own differential expression
  17b_benchmark_confounds.py    is the benchmark score explained by something else?
  18_pseudobulk_contrast.py    recompute a contrast Tahoe did not publish
  18b_signature_responsiveness.py  do drugs move the signature's genes at all?
  11_baseline_l1000.py         classical reversal over measured profiles
  15_baseline_sweep.py         choose the baseline's configuration without cheating
  12_compare_methods.py        the three CellGemma-vs-L1000 comparisons
  14b_measurement_ceiling.py    how well the measured catalogue agrees with itself
  16b_platform_agreement.py     how well two measured platforms agree
  19_retrieval_control.py      can a real experiment retrieve its own compound?
  07_budget_sweep.py           the cost of truncation and of fewer draws
  09_model_check.py            does the model refuse the assess step?
  17_connectivity_vs_measured.py  does the hit score predict anything real?
  20_drug_identity.py          does the model predict THIS drug's response, or
                               merely A drug's response?
  19_retrieval_control.py      the L1000 route to the ceiling: can a real
                               experiment retrieve its own compound?
  21_retrieval_ceiling.py      **COMPUTES THE WRONG CEILING ON PURPOSE.** Kept,
                               with the warning first in the file, because its
                               cross-cell-line retrieval comes out at 0.992-0.996
                               and would read as the model failing badly. That
                               number is inflated -- Tahoe pools cell lines into
                               shared wells, so the two measurements are
                               technical siblings. Never quote it as a ceiling.
                               The honest one is the plate-replicate route,
                               0.611, computed in the cluster checkout's
                               22b_replicate_ceiling.py
  13_draw_sensitivity.py       how many control-cell draws a compound needs
  12c_allele_specificity.py    allele specificity across three lung lines,
                               from measured data only -- no model involved
  14_salt_replicates.py        the replicates nobody designed: the same drug
                               entered the screen twice, as two salt forms
  11b_index_pseudobulk.py      indexes which pseudobulk files hold which cell
                               lines, because that table's layout resists
                               guessing and three searches were wasted on it
  22b_replicate_ceiling.py      the HONEST retrieval ceiling, 0.611: the same
                               drug and line on a different plate, so separate
                               wells and handling. This is the one to quote
  12b_majority_baseline.py     the always-guess-the-dominant-direction baseline,
                               0.594. The shuffled baseline does not catch that
                               attack, because shuffling preserves the model's
                               own sign mix
  25_summarise.py              result tables -> shell variables, so no number is typed
  26_rounds_summary.py         what the agent's stopping rule did: rounds per
                               drug, cap hits, citations bought per round, and
                               a simulation of the cheaper rule
  27_target_verification.py    replays the logged queries and re-verifies with
                               the drug's target supplied -- free, no model
  28_judge_variance.py         the assessment step three times on fixed
                               evidence, as run
  29_pmc_health.py             is Europe PMC healthy enough to start? Four
                               known-good queries plus one that must be empty;
                               free, no model, rerunnable while waiting
  dump_prompt.py               print the assembled prompt bytes, for diffing
  30_index_comparison.py       the two literature indexes on identical
                               queries; no model calls
  31_pubmed_arm.py             recomputes the two-index arm comparison from
                               the two committed evidence files; stdlib only
scripts/   -- figures, all generated, none drawn
  make_concept_figures.py      reversal_concept, agent_architecture, pipeline_overview
  make_benchmark_figure.py       benchmark_results
  make_draw_sensitivity_figure.py  draw_sensitivity
  make_reproducibility_figure.py   reproducibility
  make_genotype_figure.py          genotype_control
  make_retrieval_figure.py       retrieval_control
  make_comparison_figure.py      method_comparison
  make_validation_figure.py      selectivity_validation, from the test's own numbers

tests/     -- all CPU, no network, no API key, about a second each
  test_pipeline.py        the scoring path on synthetic data
  test_agent.py           the agent graph, with network and model stubbed out
  test_selection.py       the selector cannot degenerate into top-N
  test_chem.py            compound identity across sources
  test_l1000.py           baseline and comparison metrics
  test_benchmark_tahoe.py the Tahoe benchmark metrics
  test_pseudobulk.py      the recomputed contrast, including its two old bugs
  test_score.py           the scorer over a fixture, run as step 0 of freeze.sh

slurm/
  stage_assets.sh   run on a LOGIN node: compute nodes have no internet
  calibrate.sbatch  measure real throughput before sizing the array
  screen.sbatch     the screen array
  run_arm.sbatch    one parameterised arm
```

**On the numbers in script names.** They are rough stage labels, not a sequence
to run in order, and some numbers repeat (`16_`, `17_`, `18_`, `19_`) because
two analyses were written for the same stage. Run order is the tiers in
section 4, not the numbers.

Seven of the analysis scripts were written and run in the cluster checkout and
are committed here as the exact versions that produced the committed tables, so
they are not tidied -- one carries an unused import, which is left alone rather
than lose that correspondence. Nothing is left behind there now: the cluster
directory and this one were diffed in both directions rather than fetched file
by file, which is how the three that existed only on the cluster were found.

### Where to start, by claim

Every headline number traces to one file. The first row is the cheapest and the
one everything else depends on.

| To check | Open or run |
|---|---|
| **the benchmark numbers, from a clone** | `python3 scripts/25_summarise.py --benchmark results/benchmark_vs_tahoe.csv --majority results/majority_baseline.csv` |
| the per-compound tail, not just the median | the `direction_agreement` and `majority` columns of those two tables, 50 of 372 below baseline |
| that the model is at the replicate ceiling | [`results/drug_identity.csv`](../results/drug_identity.csv), and [the ceiling](results.md#the-ceiling-which-has-to-be-quoted-beside-it) |
| that depth is not the lever | [`results/draw_sensitivity.csv`](../results/draw_sensitivity.csv): 1 draw scores 0.815 against 0.825 at 30, while top-20 recall runs 0.80 to 1.00 |
| the allele-specificity control | [`results/genotype_scored.csv`](../results/genotype_scored.csv) -- adagrasib against trametinib in three KRAS backgrounds |
| why the ranking step fails | [`results/failure_mode.csv`](../results/failure_mode.csv) and [the central negative result](results.md#the-central-negative-result-the-ranking-step-does-not-work) |
| that the selector cannot become a top-N | `python3 tests/test_selection.py` |
| the agent's evaluation panel and its labels | [`assets/evidence_panel.csv`](../assets/evidence_panel.csv) |
| how much the drug-name rule discards | `python3 scripts/27_target_verification.py --offline`, and [`results/target_verification.json`](../results/target_verification.json) |
| where the label is stable on fixed evidence, and where it is not | [`results/judge_variance_full.jsonl`](../results/judge_variance_full.jsonl) and [the write-up](judge_variance.md) |
| when the agent loop stops, and what that cost | `python3 scripts/26_rounds_summary.py`, and [one trace node by node](loratadine_trace.md) |
| what the loop searches differently in round 2 and 3 | the query table in [the stopping-rule section](#what-the-agent-actually-does-differently-in-round-2-and-round-3), same script |
| that the scorer finds its controls and survives one with no score | `python3 tests/test_score.py`, run as step 0 of `freeze.sh` |
| what the shortlist actually found | [the verdicts and their caveats](#what-the-shortlist-actually-found), and `results/dossier.md` for the citations themselves |
| whether the literature service is healthy enough to start | `python3 scripts/29_pmc_health.py` -- prints a verdict in words, costs nothing |
| CellGemma against the classical method | [`results/comparison_discovery.md`](../results/comparison_discovery.md) |

### Where each step runs
CoreHPC proxies all egress through an allowlist and `api.anthropic.com` fails at
CONNECT, so **nothing that calls Claude can run on the cluster**. The split:

| Step | Where | Why |
|---|---|---|
| `03_run_screen.py` | cluster compute node | needs the GPU |
| `01` / `02` / `06` | cluster login node | needs ordinary internet |
| `04_score.py`, `07`, `08` | anywhere | pure CPU, no network |
| `05_evidence.py`, `09_model_check.py` | **off-cluster** | need `api.anthropic.com` |

The agent runs against `results/hits.csv`, which is a small file, so the usual
flow is: screen on the cluster, rsync the hit table down, run the agent locally.
Nothing about the agent needs the cluster.

### Compute budget
Measured on an L40S: generation is **sequence-bound**, not compute-bound. Wall
time per batch is nearly flat from batch 4 to 16 (319 / 320 / 350 s), because
CellGemma ranks ~2,000 genes (~6,000 output tokens) every time. So throughput
scales almost linearly with batch size, and the QOS ceiling of 8 concurrent GPUs
is the hard limit.

The original plan -- 15,000 compounds x 10 cells x 3 samples -- is 450,000
generations, about **14 days**. The budget is ~48 hours. The cut is a smaller
*library*, not a shallower one: every compound in it is predicted at the same
depth the benchmark was validated at.

Throughput is measured from completing shards, not extrapolated from a
sweep, and the cluster's cards are not uniform -- 14 at 48 GB and 20 at ~95 GB
-- so the screen picks its batch size from the card it lands on. The effective
rate is **~12.6 s per generation per GPU**, against 21.9 s from the original
single-card sweep.

| Arm | Generations | Wall-h on 8 GPUs |
|---|---:|---:|
| Discovery screen: 2,201 approved small molecules x 30 draws, A549 | 66,030 | 29.0 |
| Benchmark: 376 Tier A compounds x 30 draws (full length, never truncated) | 11,280 | 5.0 |
| Genotype control: 60 compounds x 2 lines x 30 draws | 3,600 | 1.6 |
| **Total** | **80,910** | **35.6** |

**The library is defined, not truncated.** "Approved small molecules" (3,311
after dropping biologics, salts and mixtures; 2,201 unique by InChIKey) is a
complete, nameable population and it is exactly what repurposing means. "The
first 3,300 of 15,000" is not.

**One depth everywhere, because it is cheap and simpler to explain.** Every
compound is predicted at 10 control cells x 3 samples, the same depth as the
benchmark arm, so the benchmark's error bars apply to the reported hits
directly and there is no argument to have about depth transfer. Note that this
is a *convenience*, not a necessity: the draw-sensitivity result below shows a
4-draw pass would recover 98% of the top 100 anyway. Matched depth costs 29
wall-hours, which fits, and it removes a paragraph of explanation from the
writeup. That is the whole justification, and it is weaker than the one this
README used to give.

**Replication comes from both axes.** Ten control cells at three samples each is
thirty draws carrying both the cell variance and the sampling variance.
Generation is stochastic at temperature 0.7, so a single draw is not a
prediction, and the hit criteria test a median and an IQR rather than a point
estimate.

**The draw count is measured, not assumed.** `scripts/07_budget_sweep.py`
re-scores cached full-length runs under every truncation and draw count and
reports Spearman correlation and top-K overlap against the full-precision
answer. Nothing now depends on it -- the screen runs at full depth -- but run it
on the finished benchmark anyway: how fast the ranking degrades with fewer draws
is a free robustness result, and it tells anyone reusing this pipeline on a
smaller allocation what it costs them.

```
python scripts/07_budget_sweep.py --run-dir runs/benchmark \
    --signature data/signatures/luad_all.csv
```

#### Run order: what the submission needs vs what keeps running

The writeup is built from whatever has finished by Wednesday morning, and the
screen keeps running afterwards so the repo grows into a complete project. So
arms are queued smallest-and-most-decisive first, and the big one last:

| Order | Arm | Wall-h | Safe to leave unfinished? |
|---|---|---:|---|
| 1 | benchmark | 5.0 | No -- it licenses every other claim |
| 2 | genotype control | 1.6 | No -- it is the specificity evidence |
| 3 | discovery screen | 29.0 | **Yes** |

Critical path to a writeable submission is about **7 wall-hours plus however
much of the discovery screen you let run**. The reordering does not change the
totals, only which results exist first.

**Partial results are valid results, and that took a deliberate shuffle.** The
library order is randomised with a recorded seed and shards are strided
(`items[shard::n]`), so any subset of completed shards is a uniform sample of
the library. Without the shuffle it would not have been: ChEMBL returns
compounds in roughly **drug registration order**, so a partial run would have
been a biased sample of *older* drugs -- which on a repurposing screen is
exactly the axis you would least want confounded with completeness.
A discovery screen that is 60% done is a 60% random sample of the approved
pharmacopoeia and can be reported as one. This matters more now that the
discovery arm is the long pole.

**Nothing waits on a run finishing.** Every compound is checkpointed as it
completes, and `04_score.py` scores whatever has landed. `08_manifest.py
--write` regenerates `RESULTS.md` from the cache, so each commit states exactly
which results it covers, not what was planned.

#### The genotype control

Tahoe has **adagrasib** at all three doses (18 samples) and **trametinib**;
sotorasib is absent. A549 is KRAS **G12S**. The G12C line is **NCI-H2030**,
and which line that is was decided by counting cells rather than by reputation.

| Candidate | Vehicle control cells in 12M scanned | Verdict |
|---|---|---|
| NCI-H358, Calu-1 | **absent from Tahoe entirely** | the field-standard G12C lines are simply not in the atlas |
| NCI-H2122 | 12 | too shallow to build a control pool from |
| NCI-H1792, NCI-H2030, NCI-H23 | thousands each | usable |

Of the three usable lines, **NCI-H2030 is KRAS G12C homozygous**; H1792 and H23
retain a wild-type allele, which was expected to blunt the contrast. So H2030
it is. **The measured data does not bear out the zygosity part of that
reasoning**, and the choice is recorded with its own refutation below.

##### What the measured data already says, before any prediction

This is measured Tahoe data only -- no CellGemma involved -- and it is the bar
the prediction has to clear (`scripts/12c_allele_specificity.py`):

| line | KRAS | adagrasib genes moved | trametinib genes moved | ratio | adagrasib genes >2-fold |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 420 | 7,184 | 0.058 | 76 |
| NCI-H1792 | G12C het | 1,594 | 2,079 | 0.767 | 308 |
| NCI-H2030 | G12C hom | 1,178 | 9,273 | 0.127 | 285 |

**The allele effect is real**: both G12C lines beat the G12S line on both
statistics. But the *heterozygous* line shows the larger normalised response, so
**zygosity does not order the magnitude** -- the opposite of what the line
choice above assumed.

Which statistic to lead with matters, and the ratio is the wrong one. The
trametinib normalisation is only valid when the denominators are comparable and
they are not: trametinib moves 9,273 genes in H2030 against 2,079 in H1792, so
H2030's ratio inherits a 4.5x larger denominator and collapses. **The effect-size
count is not a ratio and does not inherit that variance**: adagrasib genes above
two-fold come to 4.1x and 3.8x A549 for the two G12C lines, which agree closely
with each other and separate cleanly from G12S. Lead with the count, carry the
ratio beside it with the caveat.

Cells with at least 1,000 detected genes, counted across 12M (vehicle /
adagrasib): NCI-H1792 4,949 / 2,311 - A549 4,871 / 2,500 - **NCI-H2030 4,497 /
1,924** - NCI-H23 4,403 / 1,893 - NCI-H2122 12 / 3. With 4,497 vehicle cells
available there is no scarcity to work around, so this arm runs at **10 cells x
3 samples, the same depth as everything else**, one Slurm task per line so a
failure cannot take out both halves of the contrast. An earlier version of this
design ran it at 4 cells x 6 samples on the assumption that control cells were
scarce; the count removed the need.
Adagrasib binds the G12C cysteine covalently and does nothing to G12S, so:

> Adagrasib should separate NCI-H2030 from A549. Trametinib, acting on MEK
> downstream of KRAS, should hit both.

##### What is measured and what is predicted

This arm has two halves and **they do not have the same evidential standing**.
Stated separately so the stronger half cannot borrow credibility from the
weaker, and so the arm degrades gracefully if the second half never arrives.

**Half one, A549: measured, confirmed.** In Tahoe's own pseudobulk contrasts for
A549, adagrasib moves **420 significant genes** and trametinib moves **7,184**.
The allele-specificity asymmetry is visible in the measurement before any
prediction is made -- the G12C-specific drug does little to a line with no G12C
protein, and the MEK inhibitor downstream of it does a great deal. So for A549
this is a prediction against an answer that is already known, and the test is
whether CellGemma reproduces that 17-fold asymmetry.

**Half two, NCI-H2030: the measured contrast was found, and the arm is
two-sided.** An earlier version of this section said no pseudobulk contrast for
NCI-H2030 could be located. That was wrong, and the reason is worth keeping:
cell lines sit in contiguous but **not lexicographic** blocks in the pseudobulk
table, so the binary search used to look for it was invalid. H2030 is there, in
files **984-1005**. The measured numbers are in the table above, and both G12C
lines separate from G12S on the effect-size count.

So, precisely:

| Claim | Standing |
|---|---|
| Adagrasib does little in a KRAS G12S line; trametinib does a lot | **measured** in Tahoe, independently of any prediction |
| CellGemma reproduces that asymmetry in A549 | **tested** against the measurement |
| The asymmetry is larger in a G12C line than in G12S | **measured** in Tahoe for both G12C lines (4.1x and 3.8x A549 on adagrasib genes above two-fold) |
| Zygosity orders the size of the effect | **refuted** -- the heterozygous line shows the larger normalised response |
| CellGemma reproduces the cross-line asymmetry | **tested, and it does** -- see below |

With the second measured contrast in hand the arm is **two-sided**: both halves
of the comparison have a measured answer for the prediction to be checked
against, instead of one measured half and one argued from covalent chemistry.

##### The genotype arms came back, and this is the project's clearest positive

![CellGemma reproduces the KRAS-allele interaction](genotype_control.svg)

Genes moved in the **predicted** response to adagrasib, beside the measured
counts from the same three lines:

| Line | KRAS | Predicted genes moved | vs A549 | Measured | vs A549 |
|---|---|---:|---:|---:|---:|
| A549 | G12S | 436 | 1.0x | 76 | 1.0x |
| NCI-H1792 | G12C het | 2,314 | **5.3x** | 308 | **4.1x** |
| NCI-H2030 | G12C hom | 2,612 | **6.0x** | 285 | **3.8x** |

Right direction, roughly the right magnitude. The absolute counts differ between
prediction and measurement -- they are different quantities, one a model's gene
list and one a DESeq2 contrast -- so the *ratios* are what is being compared, and
those line up.

**The control is what turns this from a correlation into a result.** Trametinib
acts on MEK, downstream of RAS, so it should not care which KRAS allele a line
carries. The predicted counts are **2,896 / 2,718 / 2,856** -- a **6% spread**
against adagrasib's six-fold. The model is therefore reproducing a
**drug-by-genotype interaction**, not "NCI-H2030 reacts more than A549 to
everything". Without the trametinib arm there would be no way to tell those
apart, which is why it was run.

**And it does not invent a response where there is none.** Per-gene direction
agreement for adagrasib is **0.509 in A549 -- chance** -- against **0.73 and
0.78** in the two G12C lines. In the line where the drug genuinely does almost
nothing, the model's prediction is accordingly uninformative rather than
confidently wrong, which is the more reassuring of the two failure modes.
Trametinib sits at **0.89, 0.89 and 0.86 across the three lines**, as it should, since it works
everywhere.

Two caveats that travel with it. Both compounds and all three lines are **in
Tahoe**, so this is recall of fine-tuning data, not generalisation -- the
same class A caveat as the main benchmark. And it is **one compound per arm
across three lines**, so the exact multiples are indicative; the pattern is what
carries, not 5.3 versus 4.1.

**And the raw cells are there as a fallback.** NCI-H2030 has **4,497 vehicle and
1,924 adagrasib cells** with at least 1,000 detected genes, counted when the line
was chosen. So even where a precomputed contrast is missing for some line, that
is not absence of ground truth; it is a contrast nobody has run.
`scripts/18_pseudobulk_contrast.py` computes one from the raw cells and emits
the same columns `16_benchmark_tahoe.py` consumes, so a found contrast and a
computed one are interchangeable downstream.

This recommendation changed twice, both times because a count contradicted the
prior. NCI-H2122 was picked first for genotype similarity, then NCI-H358 as the
field standard; neither survived being counted in the atlas. The check costs
minutes and the arm would have produced nothing without it.

Trametinib is not decoration -- it is the confounder control. **TP53 is
wild-type in A549 and mutated in every G12C lung line in the panel**, so TP53
status rides along with KRAS allele and *this design cannot separate them*. An
adagrasib-only difference is consistent with either. Trametinib narrows it: if
adagrasib separates the lines and trametinib does not, the separation tracks
something KRAS-allele-specific rather than a general difference between the
lines. It does not prove the allele. State that limitation in the writeup instead of having it found in review -- there is no line in the atlas that would
let the project do better, so the honest move is to name the confound.

Dose: **0.5 µM** throughout. Tahoe profiled only 0.05, 0.5 and 5 µM, so any
other value is off-distribution and breaks the ground-truth comparison.

### Compound identity across sources
The benchmark library comes from Tahoe's own SMILES; the discovery library comes
from ChEMBL. Those are not guaranteed to be the same strings for the same drug,
and two failures follow if they diverge:

- a drug entering the screen twice under two structures **double-counts** in the
  ranking and can look like a reproducible hit;
- the **seen-vs-unseen split breaks**, and that split is the project's central
  claim.

So every SMILES goes through one RDKit path regardless of source -- largest
fragment (desalt), uncharge, normalise -- and compounds are keyed on the
**InChIKey of the parent**, never on name and never on a raw SMILES string.
Erlotinib hydrochloride from ChEMBL and erlotinib from Tahoe collapse to one
record.

**One rule that is easy to get backwards:** match on the canonical key, but
*prompt with the source's original SMILES* for the benchmark arm. The benchmark
compares predictions against Tahoe's measurements, so the prompt must carry the
exact string the model was trained on. Canonicalising the prompt would quietly
change the input being compared. `Compound` keeps both.

#### The discovery library

**Source: ChEMBL `max_phase=4`, `molecule_type == "Small molecule"`**, fetched
2026-12-15 via `scripts/02a_fetch_approved.py`. Proteins, oligonucleotides and
oligosaccharides are excluded -- CellGemma takes SMILES, and an antibody has no
structure to give it.

| Step | Compounds |
|---|---:|
| ChEMBL approved, with a name and SMILES | 3,417 |
| Small molecules only | 3,311 |
| Parsed by RDKit | 3,311 |
| **Unique after desalting + InChIKey dedup** | **2,201** |
| Duplicate records collapsed | 1,110 |
| ...of which the raw SMILES differed | 968 |
| Distinct skeletons | 2,118 |

**A third of the raw library was duplicates.** 1,110 records collapsed, 968 of
them written as different SMILES strings -- salt forms, stereo variants, the
same drug under two entries. Keyed on name or raw SMILES, those would have
entered the screen as separate compounds, inflated the library by 50%, and a
drug appearing three times could have looked like a reproducible hit.

The population is nameable, which is the property that makes it defensible: it
is not "the first 2,201 compounds", it is "approved small molecules in ChEMBL
as of 2026-12-15, deduplicated by parent InChIKey".

#### The real size of the discovery screen

Measured against the LINCS L1000 compound set (28,574 SMILES from the LINCS
2020 `compoundinfo` table, which supersedes the GSE92742/GSE70138 metadata):

| Class | Compounds | Share |
|---|---:|---:|
| `seen` -- exact InChIKey in LINCS | 1,171 | 53.2% |
| `near_seen` -- skeleton match only | 224 | 10.2% |
| **`unseen` -- the real discovery set** | **806** | **36.6%** |

**63% of the library would have been mislabelled as unseen chemistry.** Without
this check the generalisation claim -- the project's central result -- would
have been inflated nearly threefold, reported over 2,201 compounds when only
806 are genuinely novel to the model.

806 is still a real screen, and it is now an honest number.

Still outstanding: SciPlex 3 and EmeraldBay are also in CellGemma's fine-tuning
mix and are not yet subtracted, so 806 is an **upper bound** on the discovery
set. Both are small next to LINCS, but the README should say "unseen by LINCS
and Tahoe" until they are folded in.

#### Three match classes, not two

| Class | Tier | Meaning |
|---|---|---|
| `seen` | A | Full InChIKey is in a fine-tuning set |
| `near_seen` | A* | Skeleton matches, stereochemistry or protonation differs |
| `unseen` | B | Skeleton absent from every fine-tuning set |

`near_seen` exists because an enantiomer of a training compound is not honestly
"unseen chemistry". Counting it as unseen would overstate the generalisation
result. `02_build_library.py` reports the three counts and flags any drug name
that maps to more than one structure, which means a source has it wrong.

**The fine-tuning list comes from the weights, not the paper.** The downloaded
snapshot ships **one decoder per fine-tuning dataset**, and there are thirteen:
`dong`, `emeraldbay`, `hepg2`, `jurkat`, `k562`, `l1000`, `norman`, `parse`,
`rpe1`, `sciplex`, `tahoe`, `tisch`, `vcc`. That is the authoritative list, read
off the model rather than inferred from the technical report, and
`chem.decoder_sets()` reads it from the snapshot so it cannot drift from the
weights in hand.

It is also four more than the four this repo used to name, which matters:

| Dataset | Compound overlap checked? |
|---|---|
| `tahoe`, `l1000` | **yes** -- measured, numbers above |
| `sciplex`, `emeraldbay` | identities not yet fetched |
| the other nine | **not checked** |

So **class C is defined against all thirteen**, not against the checked subset,
and any compound that clears only the checked sets is reported as `C?` rather
than `C`. Several of the nine are genetic or cytokine perturbation sets and may
contain no small molecules at all -- but "probably no compounds" is a guess, and
it runs in the direction that inflates the headline claim, so it is declared as
unchecked, not assumed empty.

One useful consequence: the SciPlex and EmeraldBay fetches are now needed only
for **compound identities**. That they were training sources is already settled
by the decoder being in the snapshot.

#### What each class can actually be used to claim

This is the part a reviewer attacks first, so it is stated first. **Neither
comparator is independent of the model.** Tahoe-100M and LINCS L1000 are both
in CellGemma's fine-tuning mix, so every measured accuracy number in this repo
is measured against data the model was trained on. Compounds are therefore
reported in three classes and never pooled into one headline figure.

| Class | Definition | Comparator | What a correlation there means |
|---|---|---|---|
| **A** | in Tahoe | Tahoe pseudobulk DESeq2, same line, same dose | **Recall of training data.** A floor, not a result: failing here sinks everything, passing proves only that the fine-tuning took |
| **B** | in LINCS L1000 but not Tahoe | measured L1000 A549 signatures | **Intended** as the nearest thing to measurable generalisation. In practice the comparator is unusable: Tahoe and L1000 agree with each other at chance on the same compound, so a score against L1000 cannot separate a good model from a bad one. Reported anyway, and the expectation was recorded in advance |
| **C** | in none of Tahoe, LINCS, SciPlex 3, EmeraldBay | **none exists** | nothing. No correlation can ever be reported for class C |

**How the library divides.** Measured over the 2,427 launched drugs of the
Broad Drug Repurposing Hub (the set the classical arm is scored on; the ChEMBL
discovery library is counted separately above):

| Class | Compounds | Share | Matched on |
|---|---:|---:|---|
| **A** -- in Tahoe | 227 | 9% | normalised name against Tahoe's 379-compound list |
| **B** -- seen elsewhere, not in Tahoe | 1,408 | 58% | exact SMILES or name (L1000), named TISCH2 cohorts |
| **C** -- in no fine-tuning source | **791** | **33%** | absence from all of them |
| **U** -- withheld | **1** | 0.04% | falls under a TISCH2 cohort named only as a drug class |

Class **U** is one compound, **nedaplatin**, and it exists because one cohort is
described as "neoadjuvant platinum/taxane chemo" with no agent named. It is held
out of every claim in both directions: it is not evidence of generalisation and
not evidence of memorisation, because this project cannot determine which. One
compound does not need a category, but inventing one is cheaper than quietly
choosing a side, and the category documents the reasoning for the next person.

Rank agreement is reported **stratified by class**, so the memorisation number
and the transfer number cannot be quoted as one figure -- which is the single
easiest way to accidentally overstate this project's result.

**The 33% is an upper bound, not a measurement**, because only 2 of the 13
decoders have been checked for compound overlap. The other 11 are now resolved
from the technical report rather than guessed at, and the result reorders which
ones matter:

| Dataset | What it is | Compounds |
|---|---|---|
| `tahoe`, `l1000` | small-molecule atlases | **checked** |
| `norman` | CRISPRa gene pairs | none |
| `k562`, `rpe1`, `jurkat`, `hepg2` | the four cell lines of the Nadig & Replogle CRISPRi screen | none |
| `vcc` | Virtual Cell Challenge, genetic | none |
| `dong` | PBMC cytokine treatments | none |
| `parse` | split-pool PBMC cytokine screen, ~20 cytokines | none |
| `tisch` | **class "Single-cell Clinical" -- the perturbations are real patient therapies** | **yes** |
| `sciplex`, `emeraldbay` | small-molecule screens | identities not yet fetched |

**`tisch` was nearly missed, and it was the dangerous one.** Its name reads like
an atlas, and this repo had it on the "unlikely to hold compounds" list. It is
20 patient cohorts, and report Table A.1 names the therapy for each. Sixteen are
antibodies, CAR T products or radiotherapy, which are out of scope because
CellGemma takes a SMILES. The rest are **bortezomib**, **ibrutinib** and
**temozolomide** (the last with radiotherapy, not as a single agent), plus
two cohorts named only as classes: "neoadjuvant platinum/taxane chemo" and
"targeted anti-myeloma drug regimens".

Bortezomib is why this is a real problem rather than a technicality. It is the
top-ranked compound in the classical baseline's own positive control, and a
transcriptional reversal screen surfaces proteasome inhibitors readily. The
screen nominating bortezomib while the writeup called it unseen would have been
a wrong claim that anyone could check in one search.

`chem.tisch2_exposure()` handles it, and distinguishes the two cases. A compound
**named** in a cohort is simply seen, so bortezomib, ibrutinib and temozolomide
are class A -- they are in Tahoe as well. A compound covered only by a cohort
named as a drug *class* is withheld into class U: any platinum (detected from a
Pt atom in the structure, since a name list would never be complete), any
taxane, and the common anti-myeloma agents.

**Being careful here cost exactly one compound.** Everything else in those
classes was already in L1000, so it was in class B regardless. The exposure was
real and worth an hour of checking; it turned out to be almost nil. Both halves
of that are worth saying, because "we checked and it was fine" is a result and
not an admission.

**Remaining exposure: SciPlex 3 and EmeraldBay only.** Their realistic effect is
to move some compounds out of C and into B -- weakening the headline slightly
instead of invalidating anything -- so the bound on class C is narrow and
directional rather than open-ended. Sets confirmed to hold no compounds are
treated as a fact and not as a gap, so they no longer degrade every compound to
`C?`.

> **Caveat on all of this.** Mapping decoder *filenames* to datasets is a reading
> of the filenames. The report states only that a separate decoder is trained per
> dataset and per training partition; it does not publish the mapping. `hepg2` is
> the standing reminder -- it is not a dataset at all, but one cell line of a
> CRISPRi screen, and a naive reading would have made it one.

**Class C is the class this project most wants to make a claim about, and it is
the one with no measurement.** That is not an oversight in the experiment; it is
structural. A compound nobody has ever profiled has nothing to be compared
against, and running more GPU hours cannot change that. So the claim about class
C rests on three things that are not correlations, and it is worded that way:

1. the **genotype controls** -- adagrasib separating G12C from G12S, trametinib
   hitting both -- which test whether predictions track biology the model was
   not told about at prompt time;
2. **mechanism coherence** of the hit list, which is a consistency check, not
   an accuracy measurement;
3. **retrospective clinical validation** -- whether compounds already in lung
   cancer trials surface near the top without being filtered on that fact.

`cellgemma_screen/chem.py` computes the split (`evidence_class`,
`evidence_split`). It raises instead of guessing if a fine-tuning set is not
supplied, and returns `C?` rather than `C` when one was declared unavailable, so
an incomplete subtraction shows up in the output instead of inflating class C.
As of 15 Dec, SciPlex 3 and EmeraldBay are not yet subtracted, so the current
numbers are `C?`.

#### So how are candidates picked instead?

The ranking statistic this screen was designed around was then measured
against real experiments and found to be [at
chance](results.md#the-central-negative-result-the-ranking-step-does-not-work).
That result changes how candidates are chosen, so it belongs here in the method.

**The screen is not cancelled by this result; one selection rule is.** What was
measured to be at chance is specifically *sort the library by reversal score and
take the top N*. That rule is now kept in the repository as a reported baseline
and is not allowed to choose anything.

The shortlist the evidence agent evaluates is built as a **diversified candidate
set** instead (`cellgemma_screen/selection.py`,
`scripts/22_select_candidates.py`):

- **Round-robin across mechanism-of-action classes**, not top-N. Pass one takes
  the best candidate from every class, pass two the second-best, so a class
  cannot occupy the shortlist however strong its members look.
- **At most one compound per chemical scaffold** (InChIKey block 1), which is
  what stops four salts or four analogues of one drug filling the panel. The
  salt-pair control measured how tightly those cluster: 0.054 within a pair
  against 0.317 between random compounds.
- **The predicted response enters as one input among four**, weighted
  coherence 0.40, genotype consistency 0.25, stability 0.20, connectivity 0.15.
  The connectivity weight is capped at **0.25 in code**: passing a weighting
  that makes the reversal score the sort key raises an error that names this
  result. The cap is the finding expressed as a guard, not as a comment,
  because the comment is what gets ignored.
- **The missing gene sets were hiding a second defect, and that is the part
  worth keeping.** Reactome release 98 was loaded afterwards, 2,874 sets, every
  drug given between 2,197 and 9,419 expected genes, and all 36 still scored
  exactly 0.0000. The cause is a composition fault: `signed_ranking` returns
  bare gene names with the direction carried by position, while `coherence`
  read the direction from a `-` prefix that was never there, so every gene read
  as up-regulated while the caller passed the whole pathway in as expected-down.
  A match was impossible. **Supplying the missing file would not have fixed it**;
  the selection would have been rerun, every score would still have been zero,
  and the defect would have shipped. A quietly zero score is harder to notice
  than a crash. Fixed here by `scoring.signed_tokens`, which keeps the direction
  in each token, and by `coherence` raising on a position-coded list instead of
  scoring it; `tests/test_selection.py` pins both.
- **With the direction read correctly the measure behaves sensibly, which is a
  check on the measure and not validation of the candidates.** Erlotinib, the
  accidental positive control, ranks first at 0.1841, then selinexor at 0.1580
  and binimetinib at 0.1048, which are the three real oncology drugs in the set.
  28 of 36 are nonzero, median nonzero 0.0493. The 8 with no curated Hub target
  score zero by construction, which is a **structural bias** worth naming: an
  input carrying 40% of the priority silently penalises every compound the Hub
  has not annotated.
- **The scores are not strictly comparable between drugs.** `expected_genes()`
  unions every set whose name mentions the target or whose members contain it,
  so the result is dominated by set size, and a broad and a tight variant
  disagree badly: propiverine is first on broad and tenth on tight. Even the
  tight variant, the five smallest sets containing the target, is not uniformly
  tight, because CHRM1 and HRH1 sit inside large GPCR sets, so propiverine and
  fexofenadine carry 543 expected genes against eliglustat's 2,197. Read the
  erlotinib ordering as the measure behaving sensibly on drugs with clean,
  specific targets, not as a league table.
- **Bazedoxifene's 0.0582, twelfth of the 28, is not a verdict on it.** The Hub
  annotates its target as ESR1 and ESR2 only, so this measure compares the
  prediction against oestrogen receptor pathways, while the gp130 mechanism the
  compound's case actually rests on is not in its target annotation at all. The
  hand check that found IL6ST down in 24 of 30 draws and this score are looking
  at different mechanisms, and only the hand check is looking at the relevant
  one.
- **The 36 were not reselected when this measurement was taken.** Selection has
  since been rerun over the completed screen, and the answer is that the
  shortlist changes substantially: 8 of the 36 survive. The comparison that
  isolates the code from the data is in
  [results.md](results.md#how-much-of-this-shortlist-is-the-selector-and-how-much-the-data).
- **In the submitted run two of those four weights decided nothing**, and
  coherence is live again in the completed screen, spanning 0.0 to 1.0 across 26
  distinct values. The cause of the zeros was **not** the missing `--pathways`
  flag, which is the explanation this file used to give: `scripts/freeze.sh`
  still passes no `--pathways` and the full run has live coherence anyway,
  because `expected_genes` falls back to the curated target symbols and needs no
  gene-set file. The actual cause is named in `coherence()`'s own docstring,
  which is that it was handed `scoring.signed_ranking`, whose entries are bare
  gene names carrying direction by position, so every entry read as
  up-regulated and the score was silently 0.0 for every compound. The genotype
  term does need `--genotype`, which `freeze.sh` does not pass, so
  `genotype_delta` is empty in all 36 rows of both shortlists. `_normalise` maps a flat column to 0.5 for
  every compound, which is the right behaviour for an input carrying no
  information in this batch, and the consequence is that 65% of the weight
  entered as the same constant for every candidate. The ordering came from
  stability at 0.20, connectivity at 0.15 and the generic-response discount,
  with `sign_consistency` a constant 1.0 as recorded below, so stability was its
  IQR half alone. The code computes all four; this run did not supply the inputs
  for two of them, and the honest description of the submitted shortlist is a
  two-input score inside hard diversity constraints.
- **The connectivity cap was bypassed, not breached.** The declared weight
  stayed at 0.15 and `select()` raises above `CONNECTIVITY_WEIGHT_CAP = 0.25`,
  so the guard did what it says. But of the 0.35 of weight that varied between
  compounds, connectivity was 0.15, or **43%**. The cap bounds the declared
  weight and not the influence, and the thing it was written to prevent, a
  near-random reversal score driving the selection, happened by a route it does
  not see. There is also no GMT file anywhere in the tree, so coherence has
  never been computed in this project rather than merely not passed here.
- **The head of the predicted response is not compound-specific, and that is
  the mechanism behind the near-random ranking.** Over all 630 pairs of the 36
  candidates, consensus top-50 upward gene lists overlap by a mean of 21.2 genes
  of 50 against a uniform control's 0.22, so unrelated compounds share 42% of
  their top fifty, two thirds of it ribosomal and translation machinery.
  Connectivity is computed over those heads. `generic_fraction` cannot see it:
  `GENERIC_PROGRAMME` is 27 hand-listed proliferation and stress genes with no
  ribosomal protein among them, and since only RPL12 and RPL26 appear in 90% or
  more of the compounds, a guard built on a fixed list of always-on genes is the
  wrong shape for a family effect. Method, quartiles and the limit of the control
  are in [shared_head.md](shared_head.md).
- **The picks mostly do not reverse the signature.** Connectivity enters as
  `-connectivity`, so a reversing compound scores negative, and only 8 of the 36
  are negative: bazedoxifene sits at +0.189, saquinavir at +0.126 and selinexor
  at +0.231. Those were selected despite the reversal term, on class diversity
  and stability. Consistent with the measured result that reversal ranking is
  near random, and worth stating so that nobody reads the shortlist as a set of
  predicted signature reversers.
- **Coherence** asks whether the predicted response looks like the compound's
  own curated target pathway rather than the generic stress programme. It is a
  weak proxy and is labelled as one -- a drug need not move its target's
  transcript -- so it is weighted, never used as a filter, and compounds with no
  annotation compete in an `unannotated` class instead of being dropped.
- **Compounds whose predicted response is mostly the generic programme are
  rejected with a reason**, not ranked low. TOP2A moves in 247-251 of 375
  compounds and CYP24A1 in 212-226; a panel built on those genes is the
  cytotoxic-dominated hit list oncology screens always produce.

Why a diverse panel is the right answer to an uninformative ranking rather than
a consolation prize: if the score cannot tell you which compound is best, the
rational move is to spend the slots on *different hypotheses*, not on
twenty versions of whichever compound the statistic liked. A panel spread over
mechanisms also survives the ranking being wrong, which a top-N list does not.
It does mean testing a wider slice of the library, which costs nothing here --
every one of the 2,201 compounds is predicted anyway.

The script prints the top-N-by-reversal-score beside the selected set and
reports how many compounds they share, so a reader can see the two disagree.
That overlap is a reported number, not an input.

##### The candidate set is drawn from a partial screen, and says so

**Every number describing the screen's extent lives in generated files, not in
this prose.** `RESULTS.md` is rewritten from the cache on each freeze and states
what was actually computed; every row of `results/candidates.csv` carries
`n_screened`, `n_library`, `selectable_pool` and the funnel sentence. This
section describes a **snapshot**, and the same text stays correct whenever a
larger one is pushed -- only the generated files change.

At the submission snapshot the screen is a **prefix of the library in the low
hundreds of compounds**, of which about 40% are scorable, so the usable pool is
smaller again. The array stays live after the cutoff and keeps working through
the library, so a later push is a bigger snapshot described by the same
sentences.

**Whether it reaches all 2,201, and when, is not something this project
controls.** The screen shares a contended cluster: at 07:16 UTC on 16 December
it stood at 524 compounds with two tasks running against eight earlier, both at
their four-hour wall, no free GPUs and 18 jobs queued ahead. Twelve shards are
partial and owe 105 compounds between them, each killed mid-shard at the wall;
those compounds are not lost, because a compound already written is skipped on
resubmission and the watchdog resubmits once the array drains, but they sit
behind 53 shards that have not started. Completion depends on the array
draining, and nothing in this repository bounds that. The snapshot is unaffected
either way -- a compound counts wherever in the library it sits.

That prefix is **an unbiased random sample**, because the library order is
shuffled with a recorded seed and read in strides -- a point that is load-bearing
rather than decorative: ChEMBL returns compounds in roughly registration order,
so an unshuffled partial run would have been a biased sample of older drugs.

"An unbiased sample of a third of the library" and "the library" are still
different claims, and only the first is true of a partial run. So the fraction
is generated from one place, `selection.screened_note`, and written into **every
row of the candidate table**, into the console output and into the figure
caption, where it cannot be separated from the candidates it qualifies. The
table also carries `class_pool_size` per row, and the runner names any mechanism
class that had exactly one candidate -- on a partial library that pick was not
chosen over its peers, it had none, and it is the row most likely to change as
more compounds finish.

##### Most approved drugs cannot be ranked at all, and that is a finding

Measured on the **first 320 discovery compounds: 186 of them, 58%, move too few
signature genes to produce a score** and are flagged `scorable=False`. Only 134
can be ranked. That is far worse than the benchmark arm's 41%, and the reason is
the libraries differ -- the benchmark is Tahoe's compound set, while the
discovery library is mostly non-oncology drugs that barely touch these genes.

This is not a pipeline problem to be tidied away. **A majority of approved drugs
do not perturb a solid-tumour signature enough to be scored against it**, which
is a statement about how far signature reversal reaches across a real
repurposing library, and it sits beside the ranking result, not under it.

Two consequences are handled in code rather than noted:

- **An unscorable compound is never a zero.** `connectivity()` returns `NaN`
  below `MIN_SIGNATURE_OVERLAP`, `aggregate()` marks the compound unscorable,
  `04_score.py` removes it from the ranking, and `select()` rejects it with a
  reason. Scoring it as 0.0 would park it mid-table looking like a measured
  neutral -- the exact bug found earlier in this project, when adagrasib and
  bortezomib both came back at `+0.000`.
- **The selectable pool is about 40% of what was screened, and the
  share-of-pool figure is computed against that.** At 320 screened, 24
  candidates is **18% of the 134 scorable**, not 7.5% of 320. The funnel is
  printed and written into the candidate table: *screened to scorable to
  not-generic to selected*, with the count rejected at each step. The caution
  threshold is therefore crossed much earlier than the screened count suggests,
  which is the correct behaviour and not a bug.

**Does the selector need a minimum n? No, and here is the check.** Simulated
over a library with the Repurposing Hub's actual long-tailed mechanism
distribution, the round-robin fills all 24 slots with **24 distinct mechanism
classes at every size from 120 compounds to 2,201**. Nothing about the
algorithm needs a floor.

What changes with n is not the spread but **what the shortlist means**, and
that is reported, not left implicit:

Simulated over the Hub's mechanism distribution at the measured 42% scorable
rate, three seeds per row, to show how the reported figures move with the
snapshot size. **These are projections for orientation; the real values come
from the candidate table.**

| Compounds screened | Selectable pool | Share | Picks the scoring chose |
|---:|---:|---:|---:|
| 360 | 92-104 | **23-26%** | **11-16 of 24** |
| 500 | 130-143 | 17-18% | 12-15 of 24 |
| 700 | 185-194 | 12-13% | 12-15 of 24 |
| 2,201 | ~600 | 4% | 17 of 24 |

Pool is the scorable count after the generic-response filter; the last column is
explained below. Note the spread *within* a row: which compounds finish first
moves "picks the scoring chose" by five, which is why it is read off the run and
not off this table.

##### What stops being meaningful at this scale -- say it before you are asked

Two statistics degrade at a few hundred compounds, and one of them was
misleading at *every* size:

- **Mechanism entropy is degenerate and is no longer printed.** It is 1.00
  whenever every pick is a distinct mechanism class, which is almost always,
  because the library has hundreds of classes and the per-mechanism cap never
  binds. It was 1.00 at every screen size from 350 to 2,201 in simulation, and
  it is 1.00 both when every class has one candidate and when every class has
  three. Quoting it as evidence of diversity would be quoting a constant.
- **About half the shortlist is not chosen by the scoring at all.** The
  statistic that does move is how many picks came from a class with more than
  one candidate, where the coherence, genotype and stability weighting actually
  decided something. At a snapshot of a few hundred compounds that is **11 to 16
  of 24** depending on which compounds finished; at the full library **17 of
  24**. The other picks were the only candidate in their class,
  so the diversity constraint placed them and the scoring had no say. This is
  now printed beside the funnel and written into the candidate table as
  `picks_chosen_within_class`.

So the sentence to lead with, rather than wait to be asked: **the panel's
breadth is real, and at this snapshot size roughly half of its composition is
the diversity constraint, not the model's scoring.** The exact count is
`picks_chosen_within_class` in the candidate table, so it is never a guess. The thin-class list names which rows those are. That is not
a failure of the selector -- it is what selecting 24 compounds from a pool of
ninety looks like, and it stops being true as the screen fills in.

At the full library a 24-compound shortlist is a genuine selection from what
was available. At a hundred-odd compounds it is a third of everything
selectable, which is barely a selection at all -- so `selectivity_note` prints
the share and, above 20%, says in the output that the set should be read as a
*sample of the selectable pool* rather than a *selection from* it. The share is
written into the table as well, beside the screened fraction.

This is also why the "absent from the sample, not from the library" sentence
matters far more at 350 screened than at 1,400: with a pool near ninety
compounds, the great majority of the library's mechanism classes are not
represented at all, and a reader who skips that line will read a thin panel as
a statement about the drug universe. At this scale that sentence is doing more
work than any number in the table.

#### A bug that put unmeasured compounds in ranked positions

Found by running the hit scorer early against benchmark compounds, which is the
argument for running it early.

The disease signature is 300 genes and CellGemma names a few hundred to a few
thousand of about 17,800, so **expected overlap is roughly six genes**. The
statistic returned `0.0` on zero overlap, and 0.0 ranks -- so a compound nobody
measured sat mid-table looking like a measured neutral. Adagrasib and bortezomib
both came back at exactly `+0.000`, which is what exposed it.

**The opposite direction is the dangerous one.** A tiny overlap produces a real
number off almost nothing: **vilanterol scored +1.618, the strongest signal in
the entire set, off a median of three overlapping genes.** A screen that
reported that as its top hit would have been reporting an artefact of output
length.

Output length varies roughly tenfold between compounds, so this is a property of
the **compound**, not of the signature: **83 of 206 compounds (40%) name fewer
than five signature genes per draw**. `connectivity()` now returns NaN below
that threshold, `aggregate()` refuses to summarise mostly-unscorable draws, and
`04_score.py` removes those compounds from the ranking and prints how many it
dropped. A compound the model said too little about is **not scored weakly, it
is not scored**.

> **The obvious alternative fix is wrong, and it is worth knowing why before
> anyone reaches for it.** The signature's strongest genes are lung-identity
> genes, and only **8 of the top 150** are expressed in A549 at all, so
> restricting the signature to genes the cell expresses looks clearly correct.
> It is not: **86% of a typical output's genes are not in that output's own
> prompt**, so the model does not stay inside the cell it is shown, and the
> restriction would discard most of what it can reach.

#### The pipeline reproduces, and the control was free

![The same molecule, scored twice, independently](reproducibility.svg)

Tahoe lists several drugs in two salt forms. The salts differ in SMILES, so they
ran as **separate compounds, on separate shards, with separately drawn control
cells** -- while being the same molecule in solution. Six such pairs were already
sitting in the compound list.

| Pair | Gap between the two runs |
|---|---:|
| larotrectinib | 0.018 |
| neratinib | 0.033 |
| belumosudil | 0.050 |
| irinotecan | 0.058 |
| fluvoxamine | 0.081 |
| crizotinib | 0.107 |

**Median within-pair gap 0.054, against 0.317 between random compounds, on a
scale spanning 1.45.** Six-fold tighter, which says control-cell sampling, prompt
construction and scoring all reproduce across runs that shared nothing.

It does not test whether the predictions are *right* -- only that the pipeline
returns the same answer when asked the same question. That is worth separating,
and the figure says so.

#### Why mid-pack positive controls are the correct result

The scorer used to print "if these are not near the top, stop and fix the
pipeline". **That instruction was wrong**, and it has been replaced.

A549 is **EGFR wild-type and KRAS G12S**. Erlotinib and adagrasib have no target
in it, and bortezomib is pan-cytotoxic -- the selectivity panel exists
specifically to push compounds like those down. **Mid-pack is the correct
outcome for this cell line**, and a pipeline that put them at the top would be
showing that the selectivity filter was not working.

What would actually indicate a fault is different and more specific: a
genotype-*matched* control scoring near zero, or a control that cannot be scored
at all. The scorer now says that instead.

### What the shortlist actually found

The screen has run to completion over **all 2,201 compounds in the discovery
library**, of which **905 were rankable**, and the evidence agent ran over the
whole shortlist. All 36 candidates were assessed, with zero `ERROR` rows and
**175 verified citations**, none fabricated.

| Verdict | n | Compounds |
|---|---:|---|
| STRONG | 6 | encorafenib (9 citations), ceritinib (11), erlotinib (8), olmutinib (7), palbociclib (8), brigatinib (8) |
| PLAUSIBLE | 13 | alpelisib, amlexanox, belinostat, caffeine, chloramphenicol, cobimetinib, diltiazem, dipyridamole, etoricoxib, fexofenadine, olaparib, quinidine, sulfinpyrazone |
| WEAK | 6 | amantadine, benzbromarone, dapsone, gemfibrozil, methacholine, olanzapine |
| INSUFFICIENT_EVIDENCE | 11 | armodafinil, buflomedil, capecitabine, flunisolide, halcinonide, ospemifene, pretomanid, probucol, pyrazinamide, quinestrol, travoprost |

**The result, stated as a result and not a shortfall: of 36 mechanistically
distinct candidates drawn from a complete screen of 2,201 approved drugs, 6 have
strong published support, 19 have some, and 11 have essentially none. For those
11 there is no published evidence either way**, not evidence against but an
absence of evidence, **which is the reason the next step is dosing cells and not
reading more papers.** A repurposing shortlist that came back mostly
well-supported would mean the selector had rediscovered the textbook.

The earlier shortlist, drawn from the first 1,000 compounds and reported as
3 / 7 / 26, is in `results/submitted_1000/` and is kept for the turnover
comparison. **Only 8 of those 36 survive the full run**, and holding the
418-compound pool fixed while changing only the selection code keeps 22 of 36, so
the code change and the extra screening contributed about equally. The full
decomposition, and the robustness arms that were run against that earlier
shortlist, are in [results.md](results.md#the-superseded-shortlist-and-the-arms-that-were-run-on-it).

#### What STRONG means here, and what it does not

**The whole strong tier is drugs already in oncology.** All six are cancer drugs,
five hold a United States approval (olmutinib does not), four of those five are
approved for lung cancer, and **none matches A549's genotype**: every citation
naming a genotype names BRAF V600E, EGFR-mutant or ALK-rearranged disease, while
A549 is KRAS G12S. Encorafenib now holds an approval in metastatic BRAF V600E
NSCLC with a limitation of use against wild-type BRAF, so it is not repurposing
at all; palbociclib is the only one of the six with no lung indication and is the
weakest under the subject-heading audit, at 1 passing citation of 8. This is the
concrete reason the selector may not reward published evidence: a term that did
so would turn a repurposing screen into a detector of drugs already in use.

The three strong verdicts of the submitted run are read individually below, and
the general point they establish applies unchanged to the six above.

**STRONG means "there is strong published literature about this drug in lung
cancer". It does not mean "good bet in this cell line", and the difference
decides how all three are read.** The dossier records a caveat per compound for
this reason, and in two of the three the caveat is the more informative field.

- **Erlotinib is not a discovery and must not be read as one.** It is a known
  EGFR inhibitor that the selector happened to pick, and **A549 is EGFR
  wild-type**, so there is no mechanistic reason to expect it to work in the
  cell line this screen is built on. The model's own caveat says so: the direct
  clinical support is *"a single case report plus a review"* and *"efficacy is
  confined to the EGFR-mutant subset of lung adenocarcinoma, so the mechanistic
  link does not generalize to EGFR-wild-type disease."* **Its value here is
  solely as a sanity check on the literature step** -- a candidate with real
  published evidence comes back STRONG, which is what licenses reading the 26
  zeros as absent literature rather than a broken retrieval step. Without a
  compound like it in the set, `INSUFFICIENT_EVIDENCE` and "the agent is not
  working" would be indistinguishable.
- **Binimetinib's STRONG rests on the wrong 2--3% of patients.** The citations
  are BRAF V600E literature -- encorafenib plus binimetinib in BRAF-mutant NSCLC
  -- and BRAF V600E is 2--3% of cases, not the KRAS biology this screen targets.
  The dossier's caveat is explicit: *"driven by BRAF V600E (2--3% of cases), not lung adenocarcinoma biology as a whole; in the more common
  KRAS-mutant setting, binimetinib's single-agent benefit is unproven and the
  cited work addresses resistance rather than efficacy."* **A reader who sees
  only the verdict will take this for a KRAS result**, and so did the first
  summary written of this run, before anyone opened the caveat field. That is
  the argument for the dossier being the deliverable and the label an
  annotation, made by the run itself.
- **Selinexor is the one that is actually interesting.** An exportin (XPO1)
  inhibitor approved in multiple myeloma, which nobody screening for lung
  adenocarcinoma would reach for by hand. The retrieved work is specific rather
  than generic: XPO1 is overexpressed in NSCLC and mislocalises p53, FOXO and
  RB, and **selinexor has been tested directly in KRAS G12C-mutant NSCLC cells
  and xenografts in combination with sotorasib** -- the same genotype this
  project is built around, arrived at independently of it. Its caveat is the
  honest limit: *"the supporting data are preclinical (cell lines and mouse
  xenografts) ... with no retrieved clinical evidence that selinexor produces
  benefit in lung adenocarcinoma patients."* So it is a preclinical lead with a
  mechanism, not a clinical claim -- which is precisely what a repurposing
  shortlist is supposed to produce.

#### Reading the verdict scale honestly

Two things keep the scale from being over-read. **The verdict tracks verified
citation count**, and the number of records the verifier rejected varies enormously
between compounds -- binimetinib kept 5 and dropped 3, while erlotinib kept 2
and dropped 14 and saquinavir kept 1 and dropped 20. A low verdict is therefore
partly a statement about retrieval, not only about the literature. And the
label is **measured to move by one notch between runs on identical evidence**
(86% stable over the evaluation panel), so no one-notch difference between two
compounds here is a finding. Both are why the dossier, not the label, is the
deliverable.

This pass ran the **graph arm without `--use-targets`**, so every citation is
about the compound itself and none is a target-level source.

**The same 36 were run again with `--use-targets`, and the flag recovers
breadth at the target level rather than changing conclusions.** Both arms ran on
PubMed with the index pinned, sharing one retrieval cache, and neither lost a
retrieval round, which an earlier Europe PMC attempt could not claim. Verified
citations go 102 -> 140 while **citations naming the compound stay at exactly
102**, so the whole gain is 38 target-level sources. Six verdicts moved upward,
and the tally is the wrong thing to quote: vorinostat moved on the *same eight
citations* before and after, which is judge movement on identical evidence and
is discounted; buflomedil, eliglustat and thiothixene moved with no
drug-naming citation at all, on ADRA1A, UGCG and DRD2, and the adrenergic and
dopaminergic receptors among those have no established role in lung
adenocarcinoma. **Paricalcitol is the one gain that holds**, zero citations to
seven with two naming the drug and a target, VDR, that has real lung cancer
literature. So: one convincing gain and four resting on target inference.
Neither candidate the project puts forward moved, and **bazedoxifene gained no
target-level source at all** because the Hub annotates it as ESR1/ESR2 while its
case rests on gp130, the same annotation blind spot that made its coherence
score meaningless. A target-driven method can only look where the annotation
points. Full comparison in
[docs/results.md](results.md#the-same-36-candidates-run-again-with---use-targets).

### Hazards
Four ways this work fails silently. The first is an analysis trap; the other
three are pipeline bugs, now blocked in code. All are recorded because the next
person to touch this will not know.

**Tahoe pools cell lines into shared wells, so two of its cell lines are not two
experiments.** The first attempt at a replicate ceiling compared each drug's
A549 response with its own HT-29 response and got **0.992–0.996**, which would
have put the model 0.41 below a near-perfect bar and inverted the conclusion of
this README. It is inflated because a drug's A549 and HT-29 measurements can
come from the *same well*, sharing dose, batch and handling. They are technical
siblings, not independent experiments. The honest comparison is the same cell
line on **different plates**, which is what `0.611` above comes from. The
original script, `scripts/21_retrieval_ceiling.py`, is left in the tree with a
header saying it computes the wrong thing, not deleted, so that anyone
who later wonders whether the cross-cell-line ceiling was checked finds it
answered instead of absent.

**Resubmitting a repair array with a different size repartitions everything.**
A shard's compounds are `items[task_id::n_shards]`, and `n_shards` comes from
`SLURM_ARRAY_TASK_COUNT`. Resubmit only the failed tasks of a 32-task array as
a 4-task array and every compound is reassigned against a new stride: some
redone, most never run, **no error**, and a final count that simply never
reaches the expected total. `03_run_screen.py` now stamps the shard count in
the output directory and refuses a mismatch. To rerun failures, resubmit the
**same** array size and let per-compound checkpointing skip finished work.

**Reasoning models return a thinking block first.** `response.content[0].text`
raises `AttributeError` on Opus 5.5. This cost a run: the screen completed,
reached the evidence step, and died on its first model call. Use
`evidence.first_text()`, which selects the first text-type block and names the
`stop_reason` if there is none.

**Batch 32 OOMs on a 44 GB card.** Peak memory is set by the *longest* sequence
in a batch, and output length varies enormously: median 1,196 genes, mean 1,756,
p95 3,682, max 3,972, with **49% of generations over 2,000**. A batch that draws
several long ones blows the margin. Batch 16 leaves ~17 GB spare and is the
default. (An earlier median of 266 came from an unrepresentative file; the
figures above are over 1,050 records, with zero duplicate genes at any length.)

### Limitations, stated up front
Things a reviewer would find; better to have named them first.

**The control cells are the deepest-sequenced fraction of the pool.** The prompt
requires exactly 1,000 non-zero genes, and `top_genes` keeps only genes with
expression strictly above zero. Of the A549 vehicle cells scanned, 66 were
rejected as too sparse and 20 kept -- so baseline states are biased toward
high-depth cells rather than being a random sample. This is forced by the prompt
format, not a choice, but it means the "control state" the model is shown is not
the average control state.

**TP53 confounds the genotype contrast.** TP53 is wild-type in A549 and mutated
in every G12C lung line in Tahoe's panel, so an adagrasib-only difference between
the lines could be a TP53 effect, not a KRAS-allele effect. Trametinib is
the control that distinguishes them: acting at MEK, downstream of KRAS, it should
affect both lines regardless of allele.

**The screen is KRAS-driven LUAD, not LUAD.** Tahoe contains no EGFR-mutant lung
adenocarcinoma line, so the osimertinib-style contrast is unavailable and the
hits are specific to a KRAS-driven context.

**Signature reversal generates hypotheses, not drugs.** A transcriptional readout
says nothing about PK, toxicity, tissue distribution or achievable dose -- which
is why the Cmax gate exists, and it only rules candidates out.

**Retrospective validation is biased toward well-studied drugs**, which are also
the ones most likely to appear in the training corpora.

**Cell lines in a dish are not tumours.** Everything CellGemma learned about
small molecules came from cancer lines; applying it to a TCGA tumour signature is
extrapolation however it is dressed up.

### Selectivity is missing for most of the screen

**Measured on the submitted run, whose rankable pool is the one committed in
full: only 52 of the 418 rankable compounds (12%) have a selectivity value at
all**, every panel column (`brca`, `kirc`, `lihc`,
`prad`, `thca`) is blank for the other 366. Both positive controls, erlotinib
and alectinib, are among the blanks, so **the sanity check is available and its
answer is that it cannot be performed.** Only **4 of the 36 selected
candidates** have a value (prednicarbate, propiverine, binimetinib, selinexor),
and the selector did not use it for any of them.

The cause is an inconsistency between the two arms of the scorer, not a
threshold. The target arm summarises a compound's draws with `aggregate()`,
which **drops** non-finite draws; the panel arm takes a raw mean over draws,
which **propagates** one. `connectivity()` returns `NaN` below
`MIN_SIGNATURE_OVERLAP`, so one thin draw against one panel signature loses the
number, and with 30 draws against 5 panel signatures that is 150 chances per
compound. **Every one of the 52 survivors has `n_scored = 30`**, i.e. all thirty
of its target-arm draws were scorable, against 15–30 for the compounds with no
value. Verified on a fixture: 29 good draws plus one thin one leaves
connectivity scored at n=29/30 and selectivity `NaN`.

**So the 52 compounds with a value are not a random subset of the screen.** They
are precisely the ones whose predictions name enough signature genes in every
draw, which is the same response-magnitude confound measured in
[the benchmark confounds](results.md#two-confounds-checked). A selectivity
statistic computed over them is biased toward verbose, strongly-responding
compounds by construction. **No selectivity number from this screen is reported
as a property of the screen, and no figure is drawn from these 52.** The
synthetic check under [Pipeline validation](#pipeline-validation) is a different
thing: it shows the selectivity *code* behaves correctly on data whose answer is
known, and it makes no claim about coverage.

Two things follow that are worth stating plainly. **`selectivity` is the sort key
for `hits.csv` whenever a panel is passed**, so that table is ordered by a column
missing for 88% of its rows; `04_score.py` now says so in a warning rather than
leaving it to be noticed. And **the candidate selection does not read this
column**, `selection.priority` reads connectivity, coherence, genotype delta,
stability and generic fraction, and the stability term's spread comes from the
target arm's own IQR, so the 36 selected candidates are unaffected by any of
this. That was checked rather than assumed.

The fix is to make the panel arm drop non-finite draws as the target arm does.
It is **deliberately not applied here**: it would reorder every hits table this
project has produced, on the day of the deadline, to improve a column nothing
downstream reads.

**A smaller finding in the same place.** `04_score.py` never writes a
`sign_consistency` column, `scoring.stable_selectivity` is its only producer and
the scorer does not call it, and `22_select_candidates.py` reads
`row.get("sign_consistency", 1.0)`. So it is `1.0` for every compound and the
stability term reduces to its IQR half alone. That does not reorder anything,
because a constant multiplier is not a ranking signal, but **the stability weight
measures draw-to-draw spread only, not sign agreement**, and this write-up does
not claim otherwise.

### Pipeline validation
![Selectivity separates a real hit from a cell-killer](selectivity_validation.svg)

```
python tests/test_pipeline.py          # scoring assertions
python tests/test_agent.py             # agent graph assertions
python tests/test_chem.py              # compound identity assertions
python scripts/make_validation_figure.py   # regenerates the figure above
```

Three synthetic compounds are constructed with known ground truth and pushed
through the real scoring code:

| Compound | Built to | Connectivity | Selectivity |
|---|---|---|---|
| True reverser | oppose the LUAD signature only | **-1.95** | **+1.16** |
| Noise | random ranking | -0.09 | +0.04 |
| Generic cytotoxic | oppose LUAD *and* the panel | -0.23 | **-1.15** |

The third row is the point. By raw connectivity the cytotoxic looks like a hit,
and in a real oncology screen compounds like it dominate the top of the list --
chemotherapy, HDAC inhibitors, proteasome inhibitors, all already known and none
of them repurposing. Selectivity sends it negative while the true reverser stays
positive. The noise compound also shows the widest spread across draws, which is
the reproducibility check doing its job.

**What this does and does not show.** It demonstrates that the scoring and
selectivity pipeline behaves correctly on data whose right answer is known by
construction. It is **not** evidence about CellGemma's predictions, and it is not
a biological result. The model's accuracy is a separate question, measured in
Part 1 against Tahoe ground truth. The value of this check is that it runs
anywhere, in seconds, with no GPU and no data, so a failure in the scoring layer
can never be mistaken for a finding about the model.
