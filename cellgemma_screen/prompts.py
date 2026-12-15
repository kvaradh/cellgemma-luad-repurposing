"""Prompt construction for CellGemma (google/cellgemma-e4b).

The prompt schema is fixed and order-sensitive. From the model card:

    <preamble>
    <preamble>
    <blank>
    Drug name: <name>
    Drug SMILES: <smiles>
    Concentration: <value> <unit>
    <blank>
    Source: <top-1000 expressed genes of the control cell, rank ordered>
    <blank>
    Mean Global prediction: <top-1000 genes of max(0, control + mean_delta_global)>
    <blank>
    Target: 

wrapped in Gemma turn tokens and tokenized with ``add_special_tokens=False``.

The docs warn that rewording the preamble or adding a system prompt degrades
predictions, so it is loaded verbatim from ``assets/preamble.txt`` rather than
reproduced here from memory. See ``REQUIRED_SETUP`` below.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PREAMBLE_PATH = ASSETS / "preamble.txt"

_PLACEHOLDER = "<<<REPLACE WITH THE VERBATIM PREAMBLE FROM THE MODEL CARD>>>"

# --- Separators -------------------------------------------------------------
# Kept as named constants because none of them is checked at run time: a wrong
# separator does not raise, it silently degrades every generation. When the
# exact bytes are confirmed against the README.md inside the model snapshot,
# this is the only block that changes.
#
# RESOLVED 15 Dec 2026 against the README.md that ships inside the model
# snapshot (the primary source), diffed programmatically:
#   SEP                 "\n\n"      blank line between sections
#   SEP_BEFORE_TARGET   "\n"        SINGLE newline -- not a blank line
#   TARGET              "Target: "  trailing space
#
# Run `python scripts/dump_prompt.py --hash` to compare two checkouts.
SEP = "\n\n"
SEP_BEFORE_TARGET = "\n"
TARGET = "Target: "
_UNVERIFIED_MARKER = "# UNVERIFIED:"

REQUIRED_SETUP = f"""
{PREAMBLE_PATH} still contains the placeholder.

Copy the instruction preamble *verbatim* from the CellGemma model card
(https://huggingface.co/google/cellgemma-e4b) or from the prompt helper in the
official inference notebook, and write it to that file exactly, with no
rewording and no added system prompt.

This is deliberately a hard failure. An approximated preamble does not raise an
error at run time -- it silently degrades every prediction in the screen, and
you would not discover it until the controls came back flat after a night of
GPU time.
"""


def preamble_is_verified() -> bool:
    """False while the file still carries the unverified-provenance banner."""
    if not PREAMBLE_PATH.exists():
        return False
    return _UNVERIFIED_MARKER not in PREAMBLE_PATH.read_text()


def load_preamble() -> str:
    """Load the preamble, stripping comment lines.

    Hard-fails on the placeholder. An unverified preamble is allowed through so
    that calibration runs work, but ``require_verified_preamble()`` blocks a
    full screen until its provenance is confirmed -- the cost of a silently
    wrong preamble is the whole run, not one generation.
    """
    if not PREAMBLE_PATH.exists():
        raise FileNotFoundError(REQUIRED_SETUP)
    raw = PREAMBLE_PATH.read_text()
    if _PLACEHOLDER in raw:
        raise ValueError(REQUIRED_SETUP)
    body = "\n".join(
        ln for ln in raw.splitlines() if not ln.lstrip().startswith("#")
    ).strip()
    if not body:
        raise ValueError(REQUIRED_SETUP)
    return body


def require_verified_preamble() -> None:
    """Call before a full-library run."""
    if not preamble_is_verified():
        raise SystemExit(
            f"\nThe preamble in {PREAMBLE_PATH} is marked UNVERIFIED.\n\n"
            "It was relayed from a cached copy of the model card, not read from\n"
            "the card itself. Check it word for word against\n"
            "  https://huggingface.co/google/cellgemma-e4b\n"
            "then delete the comment block at the top of that file.\n\n"
            "Refusing a full run: a wrong preamble does not raise at run time,\n"
            "it silently degrades every generation in the screen.\n"
            "Use --limit N to calibrate in the meantime.\n"
        )


def format_gene_block(genes: list[str]) -> str:
    """Genes are emitted space separated in rank order, highest expression first."""
    return " ".join(genes)


@dataclass(frozen=True)
class SmallMolecule:
    name: str
    smiles: str
    # Tahoe profiled exactly three doses: 0.05, 0.5, 5 uM. Anything else
    # puts the prompt off-distribution and breaks the ground-truth
    # comparison, so 0.5 (the mid dose, and the model card's own example)
    # is the default.
    concentration: float = 0.5
    unit: str = "uM"

    def block(self) -> str:
        return (
            f"Drug name: {self.name}\n"
            f"Drug SMILES: {self.smiles}\n"
            f"Concentration: {self.concentration} {self.unit}"
        )


def build_prompt(
    perturbation: SmallMolecule,
    source_genes: list[str],
    mean_global_genes: list[str],
) -> str:
    """Assemble one CellGemma prompt. Section order is load bearing."""
    if len(source_genes) != 1000:
        raise ValueError(f"Source: expects 1000 genes, got {len(source_genes)}")
    if len(mean_global_genes) != 1000:
        raise ValueError(
            f"Mean Global prediction: expects 1000 genes, got {len(mean_global_genes)}"
        )
    return SEP.join([
        load_preamble(),
        perturbation.block(),
        f"Source: {format_gene_block(source_genes)}",
        f"Mean Global prediction: {format_gene_block(mean_global_genes)}",
    ]) + SEP_BEFORE_TARGET + TARGET


def wrap_turns(prompt: str) -> str:
    """Gemma turn wrapping. Tokenize the result with add_special_tokens=False."""
    return f"<bos><|turn>user\n{prompt}<turn|>\n<|turn>model\n"


def parse_generation(text: str) -> list[tuple[str, int]]:
    """Parse ``+GENE`` / ``-GENE`` output into [(gene, +1|-1), ...] in rank order.

    Rank is positional: the model emits most-changed first. Unparseable tokens
    are skipped rather than raising, because a truncated generation is common
    and still usable -- but the caller should record how many were dropped.
    """
    out: list[tuple[str, int]] = []
    seen: set[str] = set()
    for tok in text.split():
        if len(tok) < 2 or tok[0] not in "+-":
            continue
        gene = tok[1:]
        if gene in seen:
            continue
        seen.add(gene)
        out.append((gene, 1 if tok[0] == "+" else -1))
    return out
