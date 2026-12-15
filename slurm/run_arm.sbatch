#!/usr/bin/env bash
#SBATCH --job-name=cg-arm
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --requeue
#SBATCH --output=logs/%x_%A_%a.out
#
# One parameterised arm. The array size and %throttle are set at submit time by
# queue_arms.sh, since the QOS caps concurrent GPUs at 8.
#
# Required env: ARM, CELLS, SAMPLES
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
)
[[ -n "${ONLY:-}" ]]   && ARGS+=(--only "${ONLY}")
[[ -n "${MAXTOK:-}" ]] && ARGS+=(--max-new-tokens "${MAXTOK}")

python3 scripts/03_run_screen.py "${ARGS[@]}"
