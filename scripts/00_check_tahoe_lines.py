#!/usr/bin/env python3
"""Gate check: are NSCLC lines actually in Tahoe-100M's panel?

The whole design rests on A549 (or another LUAD line) being in Tahoe, because
that is what makes the `tahoe` decoder in-distribution AND what gives us
measured ground truth to benchmark CellGemma against. Run this FIRST. If no
LUAD line is present, stop and re-read plan section 2 before spending GPU time.
"""
import argparse, sys
from datasets import load_dataset

NSCLC = ["A549", "NCIH1975", "NCI-H1975", "PC9", "PC-9", "NCIH358", "NCI-H358",
         "NCIH1299", "NCI-H1299", "HCC827", "NCIH23", "NCI-H23", "CALU3", "CALU1"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="tahoebio/Tahoe-100M")
    args = ap.parse_args()

    # The cell-line metadata ships as its own small config; no need to stream 100M cells.
    meta = load_dataset(args.dataset, "cell_line_metadata", split="train")
    names = sorted({str(r) for r in meta["cell_name"]})
    print(f"{len(names)} cell lines in {args.dataset}\n")

    norm = {n.upper().replace("-", "").replace(" ", ""): n for n in names}
    found = {norm[k.upper().replace('-','')] for k in NSCLC
             if k.upper().replace("-", "") in norm}

    if found:
        print("NSCLC lines present:", ", ".join(sorted(found)))
        print("\nGATE PASSED. Pick one as the screen context and record it.")
    else:
        print("No NSCLC line matched. Full panel:\n  " + "\n  ".join(names))
        print("\nGATE FAILED -- see plan section 2 before continuing.")
        sys.exit(1)

if __name__ == "__main__":
    main()
