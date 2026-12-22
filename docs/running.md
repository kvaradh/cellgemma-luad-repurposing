# Running the heavier tiers

Tier 0 and Tier 1 are in the [README](../README.md#6-running-it) in full, since
they run from a clone. What follows is everything from Tier 2 onward: rebuilding
the inputs, running the evidence agent, running the screen on a cluster, and the
operating notes that go with each.

### What Tier 0 prints

Tier 0 is the one path a reader runs from a clone, and three of the numbers it
prints look like the README's headlines without being them. Each is correct for
the question it answers.

`MEDIAN_MARGIN=0.251` is the median margin over the **majority-direction**
baseline, which assigns every gene whichever direction is commoner across the
whole dataset. The margin the README argues from is **+0.051**, over the
**drug-blind gene consensus**, which is a different and much stronger baseline
and lives in `scripts/32_agnostic_baseline.py` under Tier 2. The two are not
alternative estimates of the same thing.

`MAJORITY=0.594` and `CHANCE=0.517` are those two weak baselines, so the figure
`make_benchmark_figure.py` redraws from them is the 0.887-against-0.517
comparison the README itself calls the flattering one. The honest comparison,
0.887 against 0.835, is not in that figure because the baseline behind it needs
the Tahoe ground-truth tables and so cannot run at Tier 0.

`scripts/31_pubmed_arm.py` prints **3/4/3/26**, **4/11/2/19** and **5/12/5/14**.
None of these is the **6/13/6/11** in the README's results table. Those three arms
assess the 36 candidates chosen from the first 1,000 compounds, now in
`results/submitted_1000/`; the 6/13/6/11 belongs to the 36 chosen from the
completed 2,201 and is counted from `results/full2201/evidence.json`.

### Tier 2: rebuild the inputs, or run the evidence agent

Install the rest of the dependencies first, because Tier 1's five packages are
not enough from here on: `pip install -r requirements.txt` takes every tier at
once, and `requirements.txt` says which group each package belongs to if you
would rather install only what a given command needs.

Rebuilding the library and the signature needs the network but no GPU:

```bash
python3 scripts/02a_fetch_approved.py          # ChEMBL approved small molecules
python3 scripts/02_build_library.py            # desalt, InChIKey-dedup, tier A/B/C
python3 scripts/06_build_signature.py          # TCGA-LUAD tumour vs normal
python3 scripts/02b_repurposing_hub_library.py  # curated MoA and target
```

The evidence agent needs an Anthropic API key in the environment. It is the one
step that costs money. **Measured in a rehearsal on 16 December: 130-160
seconds per candidate, so budget about ninety minutes for 36**, not the ten minutes a
per-call estimate suggests. A warm retrieval cache barely helps, because the
loop writes a new query each round and a new query is a cache miss by
construction -- the cache makes the two evaluation arms comparable, it is not a
speed-up.

```bash
python3 scripts/29_pmc_health.py                                   # check first, costs nothing
python3 scripts/05_evidence.py --panel assets/evidence_panel.csv   # the evaluation
# results/candidates.csv is written by 22_select_candidates.py (Tier 3) and is
# not committed. From a clone, point this at the frozen snapshot instead:
#   --candidates results/submitted_1000/FINAL_candidates.csv
python3 scripts/05_evidence.py --candidates results/candidates.csv \
    --arm graph --use-targets --index europepmc \
    --out results/evidence.json --dossier results/dossier.md
```

Check the literature service before starting, because the hour is wasted if it
is down. `scripts/29_pmc_health.py` sends four queries whose literature
runs to thousands of papers, plus one control query that must come back empty,
and prints a verdict in words: start, start-degraded, or wait and recheck. No
model calls, so it is free and can be rerun while waiting. The shortlist pass
runs the same check itself and prints the verdict, **as a warning and never a
hard stop** -- a degraded service is still worth running against, because a
failed candidate becomes an `ERROR` row and the rerun pays only for those.

The control query is the part that matters. Three different situations look
identical if you only count records: the service is down, the service answered
and the literature genuinely holds nothing, and the service answers everything
with an empty result set. Only the second is a finding. The third is the
dangerous one, because searches "succeed" with nothing in them and a real
candidate is written up as unstudied -- so the probes assert a floor and the
control asserts a zero, and the script reports the three as three different
things.

A healthy line is `ok`, a full record count, and a latency in single-digit
seconds; the healthy verdict reads `VERDICT: START. Europe PMC is answering,
the records are there, and the control query is correctly empty.` **No single
run on the evening of 16 December was clean enough to paste as that
reference.** This is a real run from that evening, verbatim:

```
  ok  osimertinib          8/8 records (>=5 expected)  0.9s
  ok  docetaxel            8/8 records (>=5 expected)  0.9s
  FAIL venetoclax           ReadTimeout: ... (read timeout=30.0)  30.6s
  ok  EGFR target query    8/8 records (>=5 expected)  6.4s
  ok  nonexistent compound 0 records (0 expected)  6.5s

  reached 3/4, 0 returned 5xx, 1 failed another way
  latency median 0.9s, max 6.4s

VERDICT: START, DEGRADED. Everything that answered answered properly, but not
everything answered.
```

That is the state to expect, and it is a go. **Four runs within twenty minutes
gave four different answers**: all four probes full; three of four timing out
while one answered in 15s; nothing reachable at all; then the run above. The
service is not simply up or down, which is the whole reason to look before
committing an hour to it -- and the reason the check is a warning in the
pipeline and not a gate.

`api.anthropic.com` is blocked from the UCSF cluster's proxy, so this runs on a
laptop, never on a compute node.

Expect to run this pass twice. Europe PMC was intermittently returning 503
on 16 December -- whole stretches of queries failing, not isolated requests --
and one of three rehearsal candidates was lost to it. That is what the journal,
the `ERROR` rows and the retry-on-resume exist for: the second run costs only
the candidates that failed. Budget the time for two passes instead of
discovering it at the end of the first.

**The two commands are deliberately different configurations, and the dossiers
say so.** The command above shows the shortlist pass with `--use-targets`;
**the delivered dossier was produced without it** (see the shortlist results
above, where both arms are compared), and **the evaluation never uses it, so
every AUROC in this README was measured without it.** The reason is
the measurement above: without targets the verifier rejects most of what rounds
2 and 3 were sent to find, so a shortlist built that way would be missing real
literature about real targets. The reason it is not simply switched on
everywhere is that the committed AUROCs and the arm comparison were produced
with the strict rule, and the evaluation panel has no target column to supply
anyway -- changing the default would leave the committed results no longer
matching the code that produced them. So it is a flag, off by default, and
`scripts/05_evidence.py` refuses `--use-targets` on a table with no `target`
column instead of silently running without it.

What a reader has to keep in mind when reading a dossier produced that way:
**a paper that names only the target is not evidence about the compound.** The
dossier heads the two groups separately, names the symbol that kept each
target-level source, and says so outright when *every* source for a candidate
is target-level -- in that case the mechanism is an inference from the target
and not an observation about the drug. The model is told the same thing in
the prompt, beside each such citation, because otherwise it will write "drug X
does Y [3]" from a paper that never mentions drug X.

Gene symbols are matched on word boundaries, and symbols of four characters or
fewer case-sensitively. This is not fussiness: a plain substring test rescues
`MET` from *metastasis* and `ACE` from *surface*, and it inflated the measured
gain by about a tenth before it was fixed. `tests/test_agent.py` pins it, along
with targets-off reproducing the previous behaviour exactly.

Interrupting and rerunning is safe. Each candidate is journalled to
`results/evidence.jsonl` as it finishes and a rerun skips the candidates that
produced an assessment, so an interruption costs the candidate in flight rather
than the run. A candidate whose row is `ERROR` or `REFUSED` is **not** treated
as done and is retried, and only the last row per drug is read back, so a
retried candidate appears once. Counting a failure as finished was a real bug
here: with one `ERROR` row in the journal the pass reported "3 of 3 already
done, 0 to go" and the only way to retry the failed candidate was to delete the
journal and pay for all 24 again.

There is a third state between finished and failed, and it used to be invisible.
A candidate can hold a real verdict while one of its retrieval rounds failed
outright -- the dossier says so in bold for exactly those rows and asks for a
rerun -- and the resume counted them done, so the rerun someone starts *for
those rows* reported "17 already done, 0 to go" and spent nothing. They are now
named on every resume, with their count, and `--retry-incomplete` redoes them.
It is off by default because each one costs a model call, and a flag that
quietly multiplies the bill is the worse failure. The rule lives in
`resolve_journal()` instead of inside `main()` so `tests/test_agent.py` can
assert it; all three of these regressions were silent, and two of them read as
reassurance.

A candidate whose call fails -- a refusal, a Europe PMC outage, an unparseable
reply -- is recorded with verdict `ERROR` and **excluded from every metric**,
because scoring a failed search as "no evidence found" would turn an outage
into a finding. The model is pinned to `claude-opus-5`: `claude-opus-5-5`
refuses on thin retrieved literature, which is what an under-studied
repurposing candidate looks like, so its refusals land on exactly the compounds
this pass exists to examine.

### Tier 3: run the screen itself (GPU, and then a cluster)

The GPU is needed **once**. Everything downstream reads the cached rankings.

```bash
python3 scripts/00_check_tahoe_lines.py          # is a usable cell line in Tahoe at all?
SCRATCH=/path bash slurm/stage_assets.sh         # from a login node: compute nodes have no internet
sbatch slurm/calibrate.sbatch                    # measure real throughput on 10 compounds
sbatch slurm/screen.sbatch                       # resumable: re-running picks up where it stopped
```

Then freeze the numbers from the cache the screen wrote:

```bash
bash scripts/freeze.sh --dry-run    # check every input, change nothing
bash scripts/freeze.sh              # rescore, reselect, redraw, rewrite
```

`freeze.sh` needs the cache and refuses to start without it, naming each
missing path and what writes it -- so it is a Tier 3 command, not a first
command to try from a clone. It is CPU only, finishes in under a minute, and can
be rerun whenever more shards finish. Paths are overridable with `RUN_DIR`,
`BENCH_DIR`, `SIGNATURE`, `LIBRARY`, `DISCOVERY_LIBRARY`, `RESULTS`,
`N_CANDIDATES`.

**`LIBRARY` and `DISCOVERY_LIBRARY` are different tables and the distinction
matters.** `LIBRARY` is the annotation table (`moa`, `target`, `control_role`)
and the screen never reads it; `DISCOVERY_LIBRARY` is the library the screen
actually ran, and its row count is the denominator of every "screened N of M"
sentence in the candidate table. `freeze.sh` derives that count from the file
and warns if it cannot find it, because defaulting to the annotation table's
size made a 45%-complete screen report itself as 19%.

On what has and has not been exercised: `freeze.sh` and
`22_select_candidates.py` have been run end to end only against a *synthetic*
run cache built for the purpose -- six steps, 24 candidates, every figure and
`RESULTS.md` written -- which is how two real bugs in `08_manifest.py` were
found. Neither has ever run against the real cluster cache, because that cache
is on the cluster. Only the evidence pass has been rehearsed on real data.

Two deliberate properties, both of which exist because of a failure that
actually happened:

- **It checks every input before writing anything.** A freeze that dies halfway
  leaves a half-regenerated `results/`, which at a deadline is worse than one
  that refuses to start. The preflight also checks `tests/test_pipeline.py`,
  because the selectivity figure is generated from that test's numbers and a
  late failure there would come after the result tables had been rewritten.
- **Nobody types a number, where the table is committed.** Figure scripts take
  their values as arguments, and `25_summarise.py` computes the benchmark ones
  from the result tables and emits them as shell variables, so the figure cannot
  drift from the run. Two figures, the genotype and reproducibility panels, take
  values from analyses whose tables stayed on the cluster, so there the argument
  is typed and the script's docstring records where it came from.

