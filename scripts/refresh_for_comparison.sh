#!/bin/bash
# Refresh the two artefacts the comparison thread reads, from whatever the
# discovery screen has finished by now.
#
#   discovery_hits.csv                      compound-level ranks, all compounds so far
#   discovery_jsonl_partN_<n>compounds.tar  raw per-compound gene lists, in <=19 MiB batches
#
# The 19 MiB ceiling is the project folder's 20 MiB per-file limit. Each batch
# is the NEXT slice of files in sorted order, so batches do not overlap and
# together they rebuild the whole run directory. The library is shuffled, so
# any prefix is a valid random sample.
set -euo pipefail
ROOT=/scratch/user/kvaradharajulu/cellgemma/luad-screen
VENV=/scratch/user/kvaradharajulu/cellgemma/venv/bin/python
START="${1:-1}"          # 1-based index of the first file for this batch
LIMIT=19922944

cd "$ROOT"
$VENV scripts/04_score.py \
  --run-dir runs/discovery_A549 \
  --signature data/signatures/luad_all_paired.csv \
  --signature data/signatures/panel/brca_all_paired.csv \
  --signature data/signatures/panel/kirc_all_paired.csv \
  --signature data/signatures/panel/lihc_all_paired.csv \
  --signature data/signatures/panel/prad_all_paired.csv \
  --signature data/signatures/panel/thca_all_paired.csv \
  --out results/discovery_hits.csv 2>&1 | tail -4

find runs/discovery_A549 -name '*.jsonl' | sort > /tmp/all_files.txt
total=$(wc -l < /tmp/all_files.txt)
tail -n +"$START" /tmp/all_files.txt > /tmp/rest.txt
avail=$(wc -l < /tmp/rest.txt)
[ "$avail" -eq 0 ] && { echo "nothing new past index $START of $total"; exit 0; }

lo=1; hi=$avail; best=0
while [ $lo -le $hi ]; do
  mid=$(( (lo+hi)/2 ))
  head -$mid /tmp/rest.txt > /tmp/subset.txt
  sz=$(tar -czf - -T /tmp/subset.txt 2>/dev/null | wc -c)
  if [ "$sz" -le "$LIMIT" ]; then best=$mid; lo=$((mid+1)); else hi=$((mid-1)); fi
done
head -$best /tmp/rest.txt > /tmp/subset.txt
tar -czf /tmp/discovery_batch.tar.gz -T /tmp/subset.txt
echo "BATCH: files $START..$((START+best-1)) of $total  ($best compounds)"
echo "NEXT_START=$((START+best))"
ls -l /tmp/discovery_batch.tar.gz | awk '{printf "size: %.1f MB\n", $5/1048576}'
