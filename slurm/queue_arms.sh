#!/usr/bin/env bash
# Queue the arms in the order the writeup needs them.
#
# The submission is written from what has finished by Wednesday morning; the
# broad sweep keeps running afterwards and later commits cover more. So the
# small, decisive arms go first and the big one goes last -- and the big one is
# the only one it is safe to leave unfinished, because a partial stage 1 is an
# unbiased sample of the library.
#
# Nothing here depends on a previous job FINISHING except stage 2, which needs a
# ranking to pick survivors from. Everything is checkpointed per compound, so
# scoring runs on whatever has landed:
#     python scripts/04_score.py --run-dir runs/stage1 ...
#     python scripts/08_manifest.py --write
# NSHARDS is passed explicitly on every submission and must match the array
# size. Never resubmit a repair job with a smaller array: that changes the
# stride and repartitions the library. Resubmit the SAME size and let
# per-compound checkpointing skip finished work.
set -euo pipefail
: "${SCRATCH:?set SCRATCH}"
mkdir -p logs runs

echo "1/3  benchmark  (~1.8 GPU-h) -- full length, never truncated"
ARM=benchmark CELLS=4 SAMPLES=2 NSHARDS=8 ONLY=data/tier_a_benchmark.txt \
  sbatch --array=0-7%8 --job-name=cg-benchmark slurm/run_arm.sbatch

echo "2/3  genotype   (~0.7 GPU-h) -- A549 and NCI-H2122"
for LINE in A549 NCIH2122; do
  ARM="genotype_${LINE}" LINE="$LINE" CELLS=4 SAMPLES=6 NSHARDS=4 \
    ONLY=data/genotype_panel.txt \
    sbatch --array=0-3%4 --job-name="cg-geno-${LINE}" slurm/run_arm.sbatch
done

echo "3/3  stage 1    (~10 GPU-h) -- safe to leave unfinished"
ARM=stage1 CELLS=4 SAMPLES=1 NSHARDS=60 \
  sbatch --array=0-59%8 --job-name=cg-stage1 slurm/run_arm.sbatch

cat <<'NOTE'

Once stage 1 has enough shards to rank:
  python scripts/04_score.py --run-dir runs/stage1 \
      --signature data/signatures/luad_all.csv \
      --signature data/signatures/panel_*.csv \
      --library data/library.parquet --out results/hits.csv
  head -201 results/hits.csv | cut -d, -f1 | tail -200 > data/stage2.txt
  ARM=stage2 CELLS=4 SAMPLES=3 NSHARDS=8 ONLY=data/stage2.txt \
      sbatch --array=0-7%8 --job-name=cg-stage2 slurm/run_arm.sbatch

Before committing results, record what actually landed:
  python scripts/08_manifest.py --write
NOTE
