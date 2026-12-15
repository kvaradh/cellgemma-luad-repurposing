#!/usr/bin/env bash
# Run this ON A LOGIN NODE. Compute nodes usually have no outbound internet,
# and discovering that at 2am is the classic way an overnight run dies.
set -euo pipefail

: "${SCRATCH:?set SCRATCH to your shared scratch path}"
export HF_HOME="${SCRATCH}/hf"
mkdir -p "${HF_HOME}"

echo "Staging CellGemma weights (~16GB) to ${HF_HOME} ..."
python3 - <<'PY'
from huggingface_hub import snapshot_download
p = snapshot_download("google/cellgemma-e4b")
print("weights at", p)
# Helper files the inference code needs.
for f in ("kg_sentences.json", "controls_sample.json"):
    try:
        print(f, "->", snapshot_download("google/cellgemma-e4b", allow_patterns=[f]))
    except Exception as e:
        print(f"WARN could not fetch {f}: {e}")
PY

echo
echo "Now add these to your sbatch scripts:"
echo "  export HF_HOME=${HF_HOME}"
echo "  export HF_HUB_OFFLINE=1"
