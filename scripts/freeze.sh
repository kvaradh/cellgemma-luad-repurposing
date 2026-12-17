#!/usr/bin/env bash
# Freeze the numbers for submission. CPU only: no GPU, no model, no network,
# except the one step that is marked as needing an API key.
#
# Everything here reads the cache written by the screen, so it reruns in
# minutes and can be rerun as often as you like. Run it once at the cutoff;
# run it again whenever more shards finish.
#
#   bash scripts/freeze.sh                 # check inputs, then do it
#   bash scripts/freeze.sh --dry-run       # check inputs only, change nothing
#
# Override any path with an environment variable, e.g.
#   RUN_DIR=runs/discovery SIGNATURE=data/luad_all_paired.csv bash scripts/freeze.sh
#
# DISCOVERY_LIBRARY is the library the screen ran and is where the screened
# fraction's denominator comes from; LIBRARY is only the annotation table.
set -euo pipefail

RUN_DIR="${RUN_DIR:-runs/discovery}"
BENCH_DIR="${BENCH_DIR:-runs/benchmark}"
SIGNATURE="${SIGNATURE:-data/luad_all_paired.csv}"
PANEL_DIR="${PANEL_DIR:-data/panel}"
LIBRARY="${LIBRARY:-data/library_hub.parquet}"
# The library the SCREEN ran, which is NOT $LIBRARY. $LIBRARY is the annotation
# table (moa, target, control_role) and the screen never reads it. They have
# different sizes -- 2,427 for the Repurposing Hub annotations against 2,201 for
# the discovery library -- and the screened fraction is a fraction of the one
# the screen ran. Defaulting the denominator to $LIBRARY's row count put 2,427
# into the deliverable and made a 45%-complete screen read as 19%.
DISCOVERY_LIBRARY="${DISCOVERY_LIBRARY:-data/library_discovery.csv}"
# Derived from that file, not typed. Set LIBRARY_SIZE to override.
LIBRARY_SIZE="${LIBRARY_SIZE:-}"
RESULTS="${RESULTS:-results}"
# 36 is what the submitted run used; the earlier default was 24, and the
# shortlist size is bounded by what one literature pass costs, not by the
# selector.
N_CANDIDATES="${N_CANDIDATES:-36}"
GENOTYPE_DIR="${GENOTYPE_DIR:-}"
DRY=""
[ "${1:-}" = "--dry-run" ] && DRY=1

cd "$(dirname "$0")/.."

say()  { printf '\n=== %s\n' "$*"; }

# Row count of the discovery library, csv or parquet. Nobody types this number:
# it is the denominator of every "screened N of M" sentence in the candidate
# table, and a hand-typed one is exactly the kind of figure that goes stale.
library_rows() {
  case "$1" in
    *.csv)  awk 'END{print NR-1}' "$1" ;;
    *)      python3 -c "import sys,pandas as pd; print(len(pd.read_parquet(sys.argv[1])))" "$1" ;;
  esac
}
need() {
  if [ ! -e "$1" ]; then
    echo "MISSING: $1  ($2)" >&2
    MISSING=1
  else
    echo "  ok  $1"
  fi
}

# ---------------------------------------------------------------- preflight
# Check every input BEFORE touching anything. A freeze that dies halfway
# leaves a half-regenerated results directory, which is worse at a deadline
# than one that refuses to start.
say "preflight"
MISSING=0
need "$RUN_DIR" "cached discovery rankings from 03_run_screen.py"
need "$BENCH_DIR" "cached benchmark rankings"
need "$SIGNATURE" "disease signature from 06_build_signature.py"
need "$LIBRARY" "compound library with moa and target"
need "assets/evidence_panel.csv" "fixed agent evaluation panel"
need "$RESULTS/benchmark_vs_tahoe.csv" "benchmark table, for step 3"
need "$RESULTS/majority_baseline.csv" "majority baseline, for step 3"
# make_validation_figure.py imports tests/test_pipeline.py so the figure cannot
# drift from what the test asserts. Checked here because it is step 5, and a
# freeze that dies at step 5 has already rewritten the result tables.
need "tests/test_pipeline.py" "source of the selectivity figure's numbers"
need "tests/test_score.py" "the scorer's own regression test, run below"
if [ "$MISSING" = "1" ]; then
  echo >&2
  echo "Refusing to start: fix the paths above or pass them as environment" >&2
  echo "variables (RUN_DIR, BENCH_DIR, SIGNATURE, LIBRARY, DISCOVERY_LIBRARY," >&2
  echo "RESULTS)." >&2
  exit 1
fi
mkdir -p "$RESULTS" docs

if [ -z "$LIBRARY_SIZE" ]; then
  if [ -e "$DISCOVERY_LIBRARY" ]; then
    LIBRARY_SIZE="$(library_rows "$DISCOVERY_LIBRARY")"
    echo "  ok  $DISCOVERY_LIBRARY ($LIBRARY_SIZE compounds: the screened-fraction denominator)"
  else
    echo >&2
    echo "WARNING: $DISCOVERY_LIBRARY not found and LIBRARY_SIZE not set, so the" >&2
    echo "         candidate table's screened fraction will be computed against" >&2
    echo "         $LIBRARY instead -- the ANNOTATION library, which the screen" >&2
    echo "         never ran. That understates how much of the screen finished." >&2
    echo "         Pass DISCOVERY_LIBRARY=<path> or LIBRARY_SIZE=<n>." >&2
  fi
fi


# Step 1 is 04_score.py and it is the step that rewrites everything downstream,
# so its own test runs BEFORE anything is written. Two defects in that script
# reached a freeze rehearsal: controls lost to a casing mismatch, which does
# not fail but silently goes missing, and a control with no score crashing the
# run at step 1 of 6. Both are regressed by this test and it takes seconds.
say "0/6  regression test on the scorer"
if ! python3 tests/test_score.py; then
  echo >&2
  echo "Refusing to start: the scorer's regression test fails, and step 1" >&2
  echo "rewrites every result table this freeze depends on." >&2
  exit 1
fi

if [ -n "$DRY" ]; then say "dry run: inputs are present, nothing was written"; exit 0; fi

# ------------------------------------------------------------------- score
# Rescoring is the only step that must precede the others: the candidate
# table and every figure read from it.
say "1/6  score the cached discovery rankings"
python3 scripts/04_score.py --run-dir "$RUN_DIR" --signature "$SIGNATURE" \
  $(for f in "$PANEL_DIR"/*_all_paired.csv; do [ -e "$f" ] && printf -- "--signature %s " "$f"; done) \
  --library "$LIBRARY" --out "$RESULTS/hits.csv"

say "2/6  build the diversified candidate set"
python3 scripts/22_select_candidates.py \
  --scored "$RESULTS/hits.csv" --run-dir "$RUN_DIR" --library "$LIBRARY" \
  ${LIBRARY_SIZE:+--library-size "$LIBRARY_SIZE"} \
  --n "$N_CANDIDATES" --out "$RESULTS/candidates.csv" \
  --rejected-out "$RESULTS/rejected.csv"

say "3/6  summarise the benchmark from its own tables"
eval "$(python3 scripts/25_summarise.py \
          --benchmark "$RESULTS/benchmark_vs_tahoe.csv" \
          --majority "$RESULTS/majority_baseline.csv")"
echo "  n=$N direction=$DIRECTION margin=$MEDIAN_MARGIN fails=$FAIL_COUNT"

say "4/6  regenerate the figures that take numbers"
python3 scripts/make_benchmark_figure.py \
  --n "$N" --n-available "$N" --direction "$DIRECTION" \
  --direction-chance "$CHANCE" --direction-majority "$MAJORITY" \
  --majority-n "$N" --median-margin "$MEDIAN_MARGIN" \
  --auroc "$AUROC" --spearman "$SPEARMAN" --top100 "$TOP100" \
  --beat-majority "$BEAT_MAJORITY" --fail-count "$FAIL_COUNT" --worst "$WORST" \
  --magnitude-quartiles "$MAG_QUARTILES" --magnitude-margins "$MAG_MARGINS" \
  --magnitude-r-direction "$MAG_R_DIRECTION" --magnitude-r-gene "$MAG_R_GENE" \
  --magnitude-n "$N" --as-of "$(date -u +'%d %b %Y %H:%M UTC')"

say "5/6  regenerate the figures that take no numbers"
python3 scripts/make_concept_figures.py
python3 scripts/make_validation_figure.py

say "6/6  rewrite RESULTS.md from the cache"
# Pass the same paths the rest of the freeze used. Without these the manifest
# scans its own defaults, so overriding RUN_DIR would produce a RESULTS.md
# reporting zero generations for an arm that had just been scored.
python3 scripts/08_manifest.py --write \
  --run-dir "$RUN_DIR" --bench-dir "$BENCH_DIR" \
  ${GENOTYPE_DIR:+--genotype-dir "$GENOTYPE_DIR"}

say "done"
echo "Frozen: $RESULTS/hits.csv, $RESULTS/candidates.csv, $RESULTS/rejected.csv,"
echo "RESULTS.md, and the five figures regenerated in steps 4 and 5, now"
echo "describe the cache as it stands. The other figures take values this"
echo "script does not compute and are regenerated by hand."
echo
echo "NOT run here, because it needs an API key and costs money:"
echo "  python3 scripts/05_evidence.py --candidates $RESULTS/candidates.csv \\"
echo "      --arm graph --out $RESULTS/evidence.json --dossier $RESULTS/dossier.md"
echo "Run that on the Mac with ~/.cellgemma.env loaded. It is the shortlist"
echo "evidence pass. Measured: 130-160 s per candidate, so roughly"
echo "$(( N_CANDIDATES * 145 / 60 )) minutes for $N_CANDIDATES. It journals each"
echo "candidate and resumes, so it is safe to stop."
