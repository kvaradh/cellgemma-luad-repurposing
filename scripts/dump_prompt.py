#!/usr/bin/env python3
"""Print one assembled prompt with separators made visible, for byte-level diffing.

Use this to settle the prompt format against the README.md that ships inside the
model snapshot, without needing a GPU or the real data.

    python scripts/dump_prompt.py            # readable, separators marked
    python scripts/dump_prompt.py --repr     # exact bytes
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen import prompts as P  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repr", action="store_true")
    ap.add_argument("--hash", action="store_true",
                    help="print a stable digest of the assembled prompt format")
    ap.add_argument("--genes", type=int, default=3, help="shorten gene blocks")
    args = ap.parse_args()

    g = [f"GENE{i}" for i in range(1000)]
    drug = P.SmallMolecule("Panobinostat", "CC(C)NCC(O)...", 0.5, "uM")
    full = P.build_prompt(drug, g, g)

    # Shorten the two 1000-gene blocks so the structure is readable.
    short = full
    for label in ("Source: ", "Mean Global prediction: "):
        i = short.index(label) + len(label)
        j = short.index("\n", i)
        short = short[:i] + " ".join(g[: args.genes]) + " ..." + short[j:]

    if args.hash:
        import hashlib
        # Fixed inputs, so the digest depends only on the prompt FORMAT.
        # Two checkouts that print the same digest cannot have diverged.
        print("preamble sha256:", hashlib.sha256(
            P.load_preamble().encode()).hexdigest()[:16])
        print("preamble chars :", len(P.load_preamble()))
        print("prompt   sha256:", hashlib.sha256(full.encode()).hexdigest()[:16])
        print("verified       :", P.preamble_is_verified())
        return

    print("=== separator constants ===")
    for k in ("SEP", "SEP_BEFORE_TARGET", "TARGET"):
        print(f"  {k:<18} = {getattr(P, k)!r}")
    print("\n=== assembled prompt ===")
    print(repr(short) if args.repr else short.replace("\n", "\\n\n"))
    print("\n=== turn wrapping ===")
    print(repr(P.wrap_turns("<PROMPT>")))
    print(f"\nTotal length with full gene blocks: {len(full)} chars")


if __name__ == "__main__":
    main()
