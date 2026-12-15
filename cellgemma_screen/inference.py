"""Batched CellGemma generation, checkpointed per compound.

Design notes that matter on a shared cluster:

* One output file per compound. The driver skips any compound whose file already
  exists, so a preemption or requeue resumes for free instead of restarting.
* Weights are loaded once per task and reused across the whole shard.
* Run metadata (model revision, library versions, seed) is written into every
  output file so the README can state exactly what produced the numbers.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from .prompts import SmallMolecule, build_prompt, parse_generation, wrap_turns

MODEL_ID = "google/cellgemma-e4b"


def load_model(model_id: str = MODEL_ID, revision: str | None = None):
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        revision=revision,
        dtype=torch.bfloat16,          # torch_dtype is deprecated in transformers 5
        device_map="auto",
        # transformers 5 calls kernelize() during from_pretrained and tries to
        # fetch kernels-community/activation from the Hub. Under HF_HUB_OFFLINE
        # on a compute node that is a hard ValueError -- raised AFTER all 15 GB
        # of weights have loaded, so every task in the array dies late and
        # expensively. Disabling it costs a little speed and nothing else.
        use_kernels=False,
    )
    model.eval()
    return tok, model


@torch.inference_mode()
def generate_batch(
    tok,
    model,
    prompts: list[str],
    max_new_tokens: int = 8192,
    temperature: float = 0.7,
) -> list[str]:
    texts = [wrap_turns(p) for p in prompts]
    enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False)
    enc = {k: v.to(model.device) for k, v in enc.items()}
    out = model.generate(
        **enc,
        do_sample=True,
        temperature=temperature,
        max_new_tokens=max_new_tokens,
        pad_token_id=tok.pad_token_id or tok.eos_token_id,
    )
    gen = out[:, enc["input_ids"].shape[1]:]
    return tok.batch_decode(gen, skip_special_tokens=True)


def run_compound(
    tok,
    model,
    drug: SmallMolecule,
    control_cells: list[dict],
    n_samples: int,
    out_dir: Path,
    batch_size: int = 8,
    run_meta: dict | None = None,
    max_new_tokens: int = 8192,
) -> Path:
    """Generate n_samples predictions per control cell. Returns the output path.

    Skips entirely if the output file already exists -- this is what makes the
    job requeue-safe.
    """
    out_path = out_dir / f"{drug.name.replace('/', '_')}.jsonl"
    if out_path.exists():
        return out_path

    prompts, keys = [], []
    for cell in control_cells:
        p = build_prompt(drug, cell["source_genes"], cell["mean_global_genes"])
        for s in range(n_samples):
            prompts.append(p)
            keys.append((cell["cell_id"], s))

    tmp = out_path.with_suffix(".jsonl.partial")
    t0 = time.time()
    n_tokens = 0
    with tmp.open("w") as fh:
        for i in range(0, len(prompts), batch_size):
            chunk = prompts[i: i + batch_size]
            texts = generate_batch(tok, model, chunk,
                                   max_new_tokens=max_new_tokens)
            for (cell_id, sample_idx), text in zip(keys[i: i + batch_size], texts):
                ranked = parse_generation(text)
                n_tokens += len(text.split())
                fh.write(json.dumps({
                    "drug": asdict(drug),
                    "cell_id": cell_id,
                    "sample": sample_idx,
                    "ranked": ranked,
                    "n_genes": len(ranked),
                    "max_new_tokens": max_new_tokens,
                    "meta": run_meta or {},
                }) + "\n")

    # Atomic rename: a half-written file never looks complete to a resumed job.
    tmp.rename(out_path)

    elapsed = time.time() - t0
    print(
        f"[{drug.name}] {len(prompts)} generations in {elapsed:.1f}s "
        f"({n_tokens / max(elapsed, 1e-9):.0f} tok/s)",
        flush=True,
    )
    return out_path


def shard(items: list, shard_id: int, n_shards: int) -> list:
    """Contiguous-stride sharding for a Slurm array task."""
    return items[shard_id::n_shards]


def env_shard() -> tuple[int, int]:
    """Read SLURM_ARRAY_TASK_ID / SLURM_ARRAY_TASK_COUNT, defaulting to 0/1."""
    return (
        int(os.environ.get("SLURM_ARRAY_TASK_ID", 0)),
        int(os.environ.get("SLURM_ARRAY_TASK_COUNT", 1)),
    )


SHARD_STAMP = "shard_config.json"


def check_shard_config(out_root: Path, n_shards: int) -> None:
    """Refuse to continue a run with a different shard count than it started.

    A shard's compounds are `items[shard_id::n_shards]`, so n_shards determines
    the partition. Resubmitting only the FAILED tasks of an array changes
    SLURM_ARRAY_TASK_COUNT, which silently repartitions every compound against
    a new stride: some are redone, some are never run, nothing errors, and the
    final count simply never reaches the expected total.

    The first run stamps its shard count; later runs must match or be told to
    start a new output directory. To rerun failed tasks, resubmit the SAME
    array size and let per-compound checkpointing skip the finished work.
    """
    out_root.mkdir(parents=True, exist_ok=True)
    stamp = out_root / SHARD_STAMP
    if not stamp.exists():
        stamp.write_text(json.dumps({"n_shards": n_shards}))
        return
    prev = json.loads(stamp.read_text())["n_shards"]
    if prev != n_shards:
        raise SystemExit(
            f"\nSHARD COUNT MISMATCH in {out_root}\n"
            f"  this run : {n_shards}\n"
            f"  started  : {prev}\n\n"
            "Compounds are assigned by items[shard::n_shards], so continuing\n"
            "with a different count would repartition everything: some\n"
            "compounds redone, others never run, no error, and a final count\n"
            "that never reaches the expected total.\n\n"
            "To rerun failed tasks, resubmit the SAME array size --\n"
            f"  sbatch --array=0-{prev - 1}%8 ...\n"
            "-- and per-compound checkpointing will skip finished work.\n"
            "To change the shard count, use a fresh --out directory.\n")
