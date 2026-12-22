#!/usr/bin/env bash
#SBATCH --job-name=cg-arm
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --requeue
#SBATCH --output=logs/%x_%A_%a.out
#
# One parameterised arm. The array size and %throttle are set at submit time
# with sbatch --array=0-N%8, since the QOS caps concurrent GPUs at 8.
#
# Required env: ARM, CELLS, SAMPLES, NSHARDS
#
# NSHARDS must equal the array size and must NOT change between a run and any
# repair resubmission: compounds are assigned items[task_id::n_shards], so a
# different count repartitions everything silently. 03_run_screen.py stamps the
# count in the output directory and refuses a mismatch.
# Optional env: ONLY (file of compound names), MAXTOK, LIBRARY
set -euo pipefail
export HF_HOME="${SCRATCH}/hf"
export HF_HUB_OFFLINE=1

ARGS=(
  --library "${LIBRARY:-data/library.parquet}"
  --control-cells "data/control_cells_${LINE:-A549}.json"
  --n-control-cells "${CELLS}" --n-samples "${SAMPLES}"
  --concentration "${CONC:-0.5}"
  --out "runs/${ARM}"
  --batch-size "${BATCH:-16}"
  --n-shards "${NSHARDS:?set NSHARDS to the array size}"
)
[[ -n "${ONLY:-}" ]]   && ARGS+=(--only "${ONLY}")
[[ -n "${MAXTOK:-}" ]] && ARGS+=(--max-new-tokens "${MAXTOK}")

python3 scripts/03_run_screen.py "${ARGS[@]}"
