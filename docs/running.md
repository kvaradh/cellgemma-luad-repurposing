# Running the heavier tiers

Tier 0 and Tier 1 run from a clone and are in the
[README](../README.md#5-running-it). This covers Tier 2 onward.

### What Tier 0 prints

`MEDIAN_MARGIN=0.251` is the median margin over the majority-direction baseline,
which gives every gene whichever direction is commoner across the dataset. The
README's +0.051 is the margin over the much stronger drug-blind gene consensus in
`scripts/32_agnostic_baseline.py` (Tier 2). The two measure different things.

`MAJORITY=0.594` and `CHANCE=0.517` are those weak baselines, so
`make_benchmark_figure.py` redraws the 0.887-against-0.517 comparison the README
itself calls flattering. The honest one, 0.887 against 0.835, needs the Tahoe
ground-truth tables.

`scripts/31_pubmed_arm.py` prints 3/4/3/26, 4/11/2/19 and 5/12/5/14, none of
which is the README's 6/13/6/11. Those arms assess the 36 candidates from the
first 1,000 compounds (`results/submitted_1000/`); 6/13/6/11 is the 36 from the
completed 2,201 (`results/full2201/evidence.json`).

### Tier 2: rebuild the inputs, or run the evidence agent

Tier 1's five packages are not enough from here on. `pip install -r
requirements.txt` takes every tier at once, and groups packages by tier.

Rebuilding the library and signature needs the network, no GPU:

```bash
python3 scripts/02a_fetch_approved.py           # ChEMBL approved small molecules
python3 scripts/02_build_library.py             # desalt, InChIKey-dedup, tier A/B/C
python3 scripts/06_build_signature.py           # TCGA-LUAD tumour vs normal
python3 scripts/02b_repurposing_hub_library.py  # curated MoA and target
```

The evidence agent needs an Anthropic API key and is the one step that costs
money: 130 to 160 seconds per candidate, about ninety minutes for 36, and expect
to run it twice.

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

Run `29_pmc_health.py` first, because the hour is wasted if Europe PMC is down.
It sends four probe queries that must return records plus one control query that
must come back empty, then prints `VERDICT: START`, `VERDICT: START, DEGRADED`,
or a wait-and-recheck. The control query is the point: a service answering
everything emptily looks identical to a literature that holds nothing, and gets a
real candidate written up as unstudied. The shortlist pass runs the check itself
as a warning, never a hard stop; a degraded verdict is a go.

`api.anthropic.com` is blocked from the UCSF cluster's proxy, so this runs on a
laptop, not a compute node.

The two commands differ deliberately: the delivered dossier and every AUROC were
produced without `--use-targets`, which `05_evidence.py` refuses on a table with
no `target` column. With it, a paper naming only the target is not evidence about
the compound, so the dossier heads those sources separately and says when every
source for a candidate is target-level. Gene symbols match on word boundaries,
and symbols of four characters or fewer case-sensitively, so `MET` is not rescued
from *metastasis*.

Interrupting and rerunning is safe. Each candidate is journalled to
`results/evidence.jsonl` as it finishes and a rerun skips candidates with an
assessment; `ERROR` and `REFUSED` rows are not counted as done, and only the last
row per drug is read back. A candidate can also hold a verdict while one
retrieval round failed outright; every resume names those rows, and
`--retry-incomplete` redoes them, off by default because each costs a model call.
An `ERROR` is excluded from every metric, since scoring a failed search as "no
evidence found" would turn an outage into a finding. The model is pinned to
`claude-opus-5`: `claude-opus-5-5` refuses on thin retrieved literature, which is
what an under-studied candidate looks like.

### Tier 3: the screen itself (GPU, then a cluster)

The GPU is needed once; everything downstream reads the cached rankings.

```bash
python3 scripts/00_check_tahoe_lines.py     # usable cell line in Tahoe?
SCRATCH=/path bash slurm/stage_assets.sh    # from a login node: compute nodes have no internet
sbatch slurm/calibrate.sbatch               # throughput on 10 compounds
sbatch slurm/screen.sbatch                  # resumable
```

Then freeze the numbers from the cache the screen wrote:

```bash
bash scripts/freeze.sh --dry-run    # check every input, change nothing
bash scripts/freeze.sh              # rescore, reselect, redraw, rewrite
```

`freeze.sh` checks every input (including `tests/test_pipeline.py`) before
writing anything, and refuses to start without the cache, naming each missing
path. CPU only, under a minute, rerunnable as more shards finish. Paths override
with `RUN_DIR`, `BENCH_DIR`, `SIGNATURE`, `LIBRARY`, `DISCOVERY_LIBRARY`,
`RESULTS`, `N_CANDIDATES`. `LIBRARY` is the
annotation table (`moa`, `target`, `control_role`) and the screen never reads it;
`DISCOVERY_LIBRARY` is the library the screen ran, and its row count is the
denominator of every "screened N of M" sentence. `freeze.sh` reads that count
from the file and warns if it cannot, because defaulting to the annotation
table's size made a 45%-complete screen report 19%.

`freeze.sh` was re-run on the complete 2,201-compound prediction cache on 20
December 2026, which is where `results/full2201/` comes from. Before that it and
`22_select_candidates.py` had only ever been exercised against a synthetic cache.
