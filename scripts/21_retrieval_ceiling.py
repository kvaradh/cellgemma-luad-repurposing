#!/usr/bin/env python3
"""What retrieval score does a REAL EXPERIMENT get? CellGemma's 0.585 needs this.

A retrieval score of 0.585, where 0.5 means no drug-specific knowledge, reads
as a near-total failure only if 1.0 were attainable. It may not be. Drug
identity is recovered from a transcriptional response, and if two genuine
measurements of the same drug disagree about as much as they agree, then 0.585
sits inside the range real experiments occupy rather than near a floor, and the
claim "the model carries almost no drug-specific information" is wrong.

The comparison thread measured this with real L1000 data against Tahoe: 0.610 in
A549 and 0.540 in HT-29. This script checks the same thing WITHOUT L1000, using
only data already on disk, so the ceiling does not depend on their pipeline
being right. Tahoe measured the same 375 compounds in both A549 and HT-29, so
each drug has two genuine measurements in different cells. Asking whether a
drug's A549 response retrieves its own HT-29 response gives an experiment-versus-
experiment ceiling computed exactly the way the model was scored.

RESULT, AND THIS SCRIPT'S CEILING IS THE WRONG ONE -- read 22b_replicate_ceiling.py
instead. Cross-cell-line retrieval within Tahoe comes out at 0.992 to 0.996,
which would put the model 0.41 below the ceiling and make the failure look
severe. That number is INFLATED and must not be reported as a ceiling: Tahoe
pools many cell lines into shared wells, so a drug's A549 and HT-29
measurements can come from the same well and share dose, batch and handling.
They are technical siblings, not independent experiments.

The honest ceiling uses the 24 A549 compounds run on more than one PLATE, which
means separate wells and separate handling of the same drug in the same line.
Those genuine replicates retrieve each other at mean 0.611, median 0.658
(n=20 usable), against CellGemma's 0.585 -- indistinguishable, since with 20
compounds the score moves in steps of 1/19 = 0.053. The comparison thread's
independent L1000 measurement agrees: 0.610 in A549, 0.540 in HT-29.

So retrieval of drug identity from a single transcriptional contrast is
intrinsically limited, and the model is AT that limit. Two real repeats of the
same experiment correlate at only +0.032 across genes, while the model's
predictions correlate with the measurement at +0.145 -- MORE strongly than two
replicates correlate with each other. Do not report 0.585 as evidence that the
model carries almost no drug-specific information; that claim does not survive
the control.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def matrix(path: str) -> pd.DataFrame:
    gt = pd.read_parquet(path, columns=["drug", "gene", "lfc"])
    gt["gene"] = gt["gene"].str.upper()
    w = gt.pivot_table(index="gene", columns="drug", values="lfc")
    return w.dropna(axis=0, how="any")


def retrieval(A: pd.DataFrame, B: pd.DataFrame) -> tuple[float, float, int]:
    """Mean and median retrieval of each column of A against all of B."""
    genes = A.index.intersection(B.index)
    drugs = [d for d in A.columns if d in B.columns]
    if len(drugs) < 30 or len(genes) < 500:
        sys.exit(f"not comparable: {len(drugs)} shared drugs, {len(genes)} genes")
    A, B = A.loc[genes, drugs], B.loc[genes, drugs]

    def z(df):
        r = df.rank(axis=0)
        return (r - r.mean()) / r.std(ddof=0)

    C = (z(A).T.values @ z(B).values) / len(genes)
    own = np.diag(C)
    scores = [float(np.mean(own[i] > np.delete(C[i], i)))
              for i in range(len(drugs))]
    return float(np.mean(scores)), float(np.median(scores)), len(drugs)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="data/ground_truth_A549.parquet")
    ap.add_argument("--b", default="data/ground_truth_HT-29.parquet")
    ap.add_argument("--model-score", type=float, default=0.585,
                    help="CellGemma's retrieval score, for the comparison line")
    args = ap.parse_args()

    A, B = matrix(args.a), matrix(args.b)
    print(f"{Path(args.a).stem}: {A.shape[0]} genes x {A.shape[1]} drugs")
    print(f"{Path(args.b).stem}: {B.shape[0]} genes x {B.shape[1]} drugs\n")

    mean_ab, med_ab, n = retrieval(A, B)
    mean_ba, med_ba, _ = retrieval(B, A)
    ceiling = (mean_ab + mean_ba) / 2

    print(f"{'comparison':<46}{'mean':>8}{'median':>9}")
    print("-" * 63)
    print(f"{'real A549 response retrieving real HT-29':<46}{mean_ab:>8.3f}{med_ab:>9.3f}")
    print(f"{'real HT-29 response retrieving real A549':<46}{mean_ba:>8.3f}{med_ba:>9.3f}")
    print(f"{'CellGemma predicting A549, scored the same way':<46}"
          f"{args.model_score:>8.3f}{'':>9}")
    print(f"\n{n} compounds measured in both lines, "
          f"{len(A.index.intersection(B.index))} shared genes")

    print(f"\nexperiment-versus-experiment ceiling: {ceiling:.3f}")
    if args.model_score >= ceiling - 0.05:
        print("The model is AT that ceiling. Retrieving drug identity from a")
        print("transcriptional response is near the limit of what these")
        print("measurements support at all, so the model's score cannot be read")
        print("as carrying almost no drug-specific information. State the")
        print("ceiling beside it.")
    else:
        print(f"The model sits {ceiling - args.model_score:.3f} below the ceiling,")
        print("so there is headroom a real experiment reaches and it does not.")
        print("Still report both numbers; the gap is the claim, not the 0.585.")


if __name__ == "__main__":
    main()
