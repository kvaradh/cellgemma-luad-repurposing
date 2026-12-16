#!/usr/bin/env python3
"""Emit the benchmark summary as shell variables, so freeze.sh needs no typing.

The figure scripts take their numbers as arguments on purpose -- it is what
stops a figure drifting from the run. The cost is that someone has to supply
them, and at a deadline that is exactly when a wrong number gets pasted in. So
this computes them from the result tables and prints `KEY=value` lines for
`freeze.sh` to source. The numbers still come from the run; nobody types them.

    eval "$(python scripts/25_summarise.py --benchmark results/benchmark_vs_tahoe.csv \
                                           --majority results/majority_baseline.csv)"

Every value printed is derived here and nothing is hardcoded, so a later
complete run produces different numbers through the same path.
"""
from __future__ import annotations

import argparse
import math
import statistics as st
import sys
from pathlib import Path


def read_csv(path: str) -> list[dict]:
    import csv
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def pearson(a: list[float], b: list[float]) -> float:
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", required=True)
    ap.add_argument("--majority", required=True)
    ap.add_argument("--arm-size", type=int, default=376,
                    help="compounds in the benchmark arm by design")
    a = ap.parse_args()

    for f in (a.benchmark, a.majority):
        if not Path(f).exists():
            sys.exit(f"missing {f}")

    rows = read_csv(a.benchmark)
    maj = {r["drug"]: float(r["majority"]) for r in read_csv(a.majority)}
    rows = [r for r in rows if r["drug"] in maj]
    if not rows:
        sys.exit("no compound appears in both tables -- check the inputs")

    d = [float(r["direction_agreement"]) for r in rows]
    ch = [float(r["chance_agreement"]) for r in rows]
    au = [float(r["auroc"]) for r in rows]
    sp = [float(r["spearman"]) for r in rows]
    t1 = [float(r["top100_agreement"]) for r in rows]
    ns = [int(r["n_sig_genes"]) for r in rows]
    margin = [float(r["direction_agreement"]) - maj[r["drug"]] for r in rows]

    n = len(rows)
    fails = [m for m in margin if m <= 0]
    order = sorted(range(n), key=lambda i: ns[i])
    quart = [[order[i] for i in range(k * n // 4, (k + 1) * n // 4)]
             for k in range(4)]

    def q(idx, vals):
        return st.median([vals[i] for i in idx])

    out = {
        "N": n,
        "ARM": a.arm_size,
        "DIRECTION": f"{st.median(d):.3f}",
        # No interval is emitted on purpose: the reported range comes from the
        # analysis thread and its convention (IQR vs percentile) is not
        # recorded here, so computing one would silently disagree with the
        # figure quoted in the README.
        "CHANCE": f"{st.median(ch):.3f}",
        "MAJORITY": f"{st.median(list(maj.values())):.3f}",
        "AUROC": f"{st.median(au):.3f}",
        "SPEARMAN": f"{st.median(sp):.3f}",
        "TOP100": f"{st.median(t1):.3f}",
        "BEAT_MAJORITY": f"{sum(1 for m in margin if m > 0) / n:.2f}",
        "MEDIAN_MARGIN": f"{st.median(margin):.3f}",
        "FAIL_COUNT": len(fails),
        "WORST": f"{min(margin):.3f}",
        "MAG_QUARTILES": ",".join(f"{q(idx, d):.3f}" for idx in quart),
        "MAG_MARGINS": ",".join(f"{q(idx, margin):.3f}" for idx in quart),
        "MAG_R_DIRECTION": f"{pearson([float(x) for x in ns], d):.3f}",
        "MAG_R_GENE": f"{pearson([float(x) for x in ns], sp):.3f}",
    }
    for k, v in out.items():
        print(f"{k}={v}")


if __name__ == "__main__":
    main()
