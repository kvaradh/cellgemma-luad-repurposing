"""Internal replicates nobody designed: the same drug entered twice as salts.

Tahoe's compound list carries several drugs in more than one salt form -- the
free base and the hydrochloride, say. Those differ in SMILES, so they ran as
separate compounds, on separate shards, with independently drawn control cells.
Chemically they are the same molecule once dissolved, so their scores should
agree. Nobody designed this as a control, which is what makes it a good one.

Crizotinib's two forms both landed in the top five. This asks whether that
agreement is general or a coincidence, by finding every such pair and measuring
how closely the members track each other against the spread of the whole set.
"""
import sys
from pathlib import Path

import pandas as pd
import numpy as np

# This script is committed as the version that produced the salt-pair table and
# is run from the repository root; Python puts scripts/ on the path, not the
# root, so the package needs saying explicitly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cellgemma_screen.selection import drug_key  # noqa: E402

lib = pd.read_parquet("data/library_benchmark.parquet")
hits = pd.read_csv("results/benchmark_hits.csv")


def base(smiles: str) -> str:
    """Largest fragment of a dot-separated SMILES: the parent, not the counterion."""
    return max(str(smiles).split("."), key=len)


lib["base"] = lib["smiles"].map(base)
groups = [g for _, g in lib.groupby("base") if len(g) > 1]
print(f"compounds sharing a parent structure: "
      f"{len(groups)} groups, {sum(len(g) for g in groups)} entries\n")

# Keyed on drug_key: `hits` comes from the scorer (names as the screen wrote
# them) and `lib` from the library (names as its source wrote them). A raw
# index lookup across those two reports "no salt pairs", which is
# indistinguishable from a library that has none.
hits = hits.assign(_k=[drug_key(d) for d in hits["drug"]])
sc = hits.set_index("_k")
rows = []
for g in groups:
    names = list(g["name"])
    present = [n for n in names
               if drug_key(n) in sc.index
               and bool(sc.loc[drug_key(n), "scorable"])]
    if len(present) < 2:
        continue
    vals = [float(sc.loc[drug_key(n), "selectivity"]) for n in present]
    rows.append({"group": " / ".join(present),
                 "n": len(present),
                 "spread": max(vals) - min(vals),
                 "mean": float(np.mean(vals))})

if not rows:
    print("no pair has both members scorable yet; too early in the run")
else:
    d = pd.DataFrame(rows).sort_values("spread")
    print(f"{'pair':<52}{'spread':>8}{'mean sel':>10}")
    print("-" * 70)
    for r in d.itertuples():
        print(f"{r.group[:50]:<52}{r.spread:>8.3f}{r.mean:>10.3f}")

    ok = hits[hits["scorable"]]["selectivity"]
    print(f"\nwithin-pair spread: median {d['spread'].median():.3f}")
    print(f"spread between two random scorable compounds: "
          f"median {float(np.median(np.abs(np.diff(np.random.default_rng(0).choice(ok, (2, 2000)), axis=0)))):.3f}")
    print(f"full range of selectivity across scorable compounds: "
          f"{ok.min():.3f} to {ok.max():.3f}")
