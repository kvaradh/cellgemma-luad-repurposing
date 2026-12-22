# Engineering notes

Moved out of the README, which a reader arriving cold does not need these to
follow. Each one would cost somebody else an evening, and each generalises past
this repository. The practices this repository was built to follow, with their
sources, are in [publishing-checklist.md](publishing-checklist.md).

A handful of things that would cost someone else an evening, kept because they
generalise beyond this repository. The practices this repository was built to
follow, with their sources, are collected separately in
[docs/publishing-checklist.md](publishing-checklist.md).

**A score that is quietly zero is worse than one that crashes.** The coherence
input carried 40% of the selection weight and returned 0.0000 for every
compound, first because no gene sets were ever supplied and then, once they were,
because the ranking's direction was carried by position while the reader looked
for a `-` prefix. Neither failure raised anything. The habit that catches this is
to check that each input to a score actually *varies* across the rows before
trusting the weighting, which costs one line and would have caught both.

**Pathway gene sets, if you add them.** The sets used here are Reactome release
98, `ReactomePathways.gmt`, 2,874 sets keyed on HGNC symbols, taken from
`reactome.org/download/current/` on 17 December 2026 and openly licensed, so the
file can be committed. That URL serves a **ZIP, not a GMT**: the download begins
with `PK` and has to be unzipped, which is an easy way to commit 300 KB of binary
and then wonder why no pathway ever loads. KEGG through Enrichr is reachable and
was rejected rather than used, because its licence makes redistribution inside a
public repository a problem.

**Say what differed between the two sides before quoting a comparison.** This
caught three near-misses in one day, all the same shape: a hits table sorted by
a selectivity column missing for 88% of its rows; a two-up, two-down verdict
tally between the two evidence arms where one arm had lost 28 retrieval rounds
and the other 2; and a plan to rerun part of a dossier against a second
literature index while the rest came from the first. Each looked like a result
and each had two sides that did not run under the same conditions. The rule this
repository now follows is to state what else differed beside the thing being
tested, next to the number, or not to quote the number. The targets-on
comparison in [`docs/results.md`](results.md) was rerun for that reason,
with both arms on one index and no failed rounds on either side, and its headline
is one convincing gain rather than the six-upgrade tally the raw count supports.

**A failure that does not look like one is the expensive kind.** Europe PMC
answers a degraded request with records whose abstracts are empty and not
with an error, so citation verification silently gets stricter exactly when the
service is unwell, and a well-studied compound comes back looking unstudied.
That is why `scripts/29_pmc_health.py` asserts a floor on four queries with
thousands of papers behind them and a zero on one nonsense query: counting
records cannot tell an outage from a literature that genuinely holds nothing,
and only the second of those is a finding.

**A row that failed is not a row that is finished.** Anything with a resume has
to decide what counts as done, and counting an error as done makes a transient
failure permanent: the flakiness of a service quietly decides which compounds
are in the measurement. Here a candidate whose retrieval failed is retried, a
candidate whose verdict rests on a search that partly failed is named and can be
retried with a flag, and only the last journalled row per candidate is read
back. The same question applies to every checkpoint: the screen writes each
compound to `<drug>.jsonl.partial` and renames, so a half-written file never
looks complete to a requeued job, and the retrieval cache stores through a
`.tmp` and replaces.

A number nobody types cannot drift, and a count that is filtered before it is
written is invisible downstream. The screened fraction in every candidate row
is derived from the library file instead of passed as an argument, and the
scorer records how many compounds it was given on every row it keeps, because
it drops the unrankable ones before writing and a reader of that table would
otherwise have no way to know anything was excluded.

Three casing conventions for drug names are live at once across these
sources: the screen writes `PEMIGATINIB`, the Repurposing Hub writes
`abacavir`, the scored benchmark tables write `Adagrasib`. Every drug-name join
goes through one key function and every gene-symbol comparison through another,
deliberately opposite, because lowercasing a short gene symbol turns it into an
English word and `MET` then matches *metastasis*. A join that matches nothing
at all is a hard error that prints a sample of names from each side: partial
annotation is normal, total failure is a bug, and a pipeline that is orderly and
wrong is worse than one that crashes.

A shell that waits on `pgrep -f "05_evidence.py"` waits on itself, because
the pattern matches the waiting command's own command line, so `until ! pgrep -f
...` never goes false. Wait on a recorded PID, or on a pattern the waiter cannot
satisfy.

- **Regenerated SVGs always look modified.** Files written here get a C2PA
  provenance manifest appended and it differs on every write, so an identical
  figure is byte-different. Compare the markup, not the file hash, and do not
  commit a figure whose only change is that trailing `<metadata>` blob.
- **`assets/preamble.txt` is the model card's prompt preamble, verified word for
  word** (309 bytes). `cellgemma_screen/prompts.py` refuses a full library run
  if that file is replaced by something carrying an `# UNVERIFIED:` banner,
  because a wrong preamble does not raise an error, it silently degrades every
  generation in the screen, and you would not find out until the controls came
  back flat after a night of GPU time.
- **Stage explicit paths, never `git add -A`.** Several sessions wrote to
  this checkout at once; a blanket add sweeps another session's in-flight files
  into the commit.

