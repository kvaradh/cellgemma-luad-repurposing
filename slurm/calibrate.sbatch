#!/usr/bin/env bash
#SBATCH --job-name=cg-calib
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=00:30:00
#SBATCH --output=logs/calib_%j.out

# THE MOST VALUABLE 15 MINUTES OF THE NIGHT.
# Measure real tokens/sec before sizing the array. The estimate in the plan
# (~0.5s per generation) could be off 3x in either direction and you would not
# find out until hour six of a full run.
set -euo pipefail
export HF_HOME="${SCRATCH}/hf"
export HF_HUB_OFFLINE=1

python3 scripts/03_run_screen.py \
  --library data/library.parquet --limit 10 \
  --control-cells data/control_cells.json \
  --n-control-cells 2 --n-samples 1 \
  --out runs/calibration

echo
echo "Take the tok/s figure above and size the array:"
echo "  gens = n_compounds * n_control_cells * n_samples"
echo "  gpu_hours = gens * (mean_output_tokens / tok_per_sec) / 3600"
