#!/usr/bin/env bash
#SBATCH --job-name=cg-screen
# %8 throttles to 8 concurrent tasks (the QOS cap) while keeping 60
# shards, so checkpoint granularity and resumability are unchanged.
#SBATCH --array=0-59%8
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --requeue
#SBATCH --output=logs/screen_%A_%a.out

# Embarrassingly parallel: every (compound, cell, sample) is independent.
# Checkpointed per compound, so --requeue costs you only the compound in flight.
# Re-running this script after a partial run resumes where it stopped.
set -euo pipefail
export HF_HOME="${SCRATCH}/hf"
export HF_HUB_OFFLINE=1

python3 scripts/03_run_screen.py \
  --library data/library.parquet \
  --signature data/signature.csv \
  --control-cells data/control_cells.json \
  --n-control-cells 4 --n-samples 1 \
  --concentration 0.5 \
  --out runs/screen
