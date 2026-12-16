#!/usr/bin/env bash
# Queue the arms in the order the writeup needs them.
#
# PROVENANCE, so nobody reads this as a record of what ran: this is the
# intended submission order, written here and never synced to the cluster. The
# runs that produced the committed results were submitted from the cluster
# checkout's own sbatch files. Treat this as the design, and the results'
# own config copies as the record.
#
# The submission is written from what has finished by Wednesday morning; the
# broad sweep keeps running afterwards and later commits cover more. So the
# small, decisive arms go first and the big one goes last -- and the big one is
# the only one it is safe to leave unfinished, because a partial stage 1 is an
# unbiased sample of the library.
#
# Every compound is predicted at the SAME depth as the benchmark arm, 10 control
# cells x 3 samples. That is what lets the benchmark's error bars apply to the
# reported hits directly. An earlier version screened shallow and re-ran the top
# few hundred deep; measured throughput made that unnecessary.
#
# Nothing here depends on a previous job finishing. Everything is checkpointed
# per compound, so scoring runs on whatever has landed:
#     python scripts/04_score.py --run-dir runs/discovery ...
#     python scripts/08_manifest.py --write
# NSHARDS is passed explicitly on every submission and must match the array
# size. Never resubmit a repair job with a smaller array: that changes the
# stride and repartitions the library. Resubmit the SAME size and let
# per-compound checkpointing skip finished work.
set -euo pipefail
: "${SCRATCH:?set SCRATCH}"
mkdir -p logs runs

echo "1/3  benchmark  (~5.0 wall-h) -- full length, never truncated"
ARM=benchmark CELLS=10 SAMPLES=3 NSHARDS=8 ONLY=data/tier_a_benchmark.txt \
  sbatch --array=0-7%8 --job-name=cg-benchmark slurm/run_arm.sbatch

echo "2/3  genotype   (~1.6 wall-h) -- A549 and NCI-H2030, one task per line"
for LINE in A549 NCIH2030; do
  ARM="genotype_${LINE}" LINE="$LINE" CELLS=10 SAMPLES=3 NSHARDS=4 \
    ONLY=data/genotype_panel.txt \
    sbatch --array=0-3%4 --job-name="cg-geno-${LINE}" slurm/run_arm.sbatch
done

echo "3/3  discovery  (~29 wall-h) -- the only arm safe to leave unfinished"
ARM=discovery CELLS=10 SAMPLES=3 NSHARDS=60 \
  sbatch --array=0-59%8 --job-name=cg-discovery slurm/run_arm.sbatch

cat <<'NOTE'

Once the discovery arm has enough shards to rank:
  python scripts/04_score.py --run-dir runs/discovery \
      --signature data/signatures/luad_all.csv \
      --signature data/signatures/panel_*.csv \
      --library data/library.parquet --out results/hits.csv

Benchmark the predictions against Tahoe's own pseudobulk DESeq2 contrasts:
  python scripts/16_benchmark_tahoe.py --run-dir runs/benchmark \
      --de-table data/tahoe_de.parquet --cell-line A549 --concentration 0.5

Optional, and only once everything above has landed: extra depth on the final
top hits, BEYOND benchmark depth. It is not needed to license any claim -- the
screen already runs at benchmark depth -- but it tightens the IQR on the few
compounds that get written up, and makes the benchmark a conservative bound on
them rather than an exact match.
  head -51 results/hits.csv | cut -d, -f1 | tail -50 > data/deep.txt
  ARM=deep CELLS=10 SAMPLES=9 NSHARDS=8 ONLY=data/deep.txt \
      sbatch --array=0-7%8 --job-name=cg-deep slurm/run_arm.sbatch

Before committing results, record what actually landed:
  python scripts/08_manifest.py --write
NOTE
