"""The cleanest retrieval ceiling: the SAME drug, same cell line, different plate.

The cross-cell-line ceiling of 0.99 may be inflated. Tahoe pools many cell lines
into shared wells, so a drug's A549 and HT-29 measurements can come from the
same well and share dose, batch and handling. That makes them technical
siblings, not independent experiments.

24 of the 375 A549 compounds were run on more than one PLATE, which means
separate wells and separate handling of the same drug in the same cell line.
That is a genuine technical replicate and the right upper bound: whatever score
two real repeats of the same experiment achieve is the most any predictor could.
"""
import numpy as np
import pandas as pd

d = pd.read_parquet("data/ground_truth_A549.parquet",
                    columns=["drug", "gene", "lfc", "plate"])
d["gene"] = d["gene"].str.upper()

multi = d.groupby("drug")["plate"].nunique()
drugs = sorted(multi[multi > 1].index)
print(f"compounds run on more than one plate: {len(drugs)}\n")

A, B = {}, {}
for g in drugs:
    s = d[d["drug"] == g]
    plates = sorted(s["plate"].unique())[:2]
    a = s[s["plate"] == plates[0]].set_index("gene")["lfc"]
    b = s[s["plate"] == plates[1]].set_index("gene")["lfc"]
    a, b = a[~a.index.duplicated()], b[~b.index.duplicated()]
    if len(a) > 5000 and len(b) > 5000:
        A[g], B[g] = a, b

names = sorted(set(A) & set(B))
dfa = pd.DataFrame({k: A[k] for k in names}).dropna(axis=0, how="any")
dfb = pd.DataFrame({k: B[k] for k in names}).dropna(axis=0, how="any")
genes = dfa.index.intersection(dfb.index)
dfa, dfb = dfa.loc[genes], dfb.loc[genes]
print(f"usable: {len(names)} compounds, {len(genes)} shared genes\n")


def z(df):
    r = df.rank(axis=0)
    return (r - r.mean()) / r.std(ddof=0)


C = (z(dfa).T.values @ z(dfb).values) / len(genes)
own = np.diag(C)
scores = [float(np.mean(own[i] > np.delete(C[i], i))) for i in range(len(names))]
off = C[~np.eye(len(names), dtype=bool)]

print(f"replicate retrieval (same drug, same line, different plate):")
print(f"  mean {np.mean(scores):.3f}   median {np.median(scores):.3f}")
print(f"  own measurement ranked first: {np.mean(own > off.max()) if len(off) else 0:.0%}"
      f"   (strictly, first among {len(names)-1} alternatives)")
print(f"  correlation with its own replicate:  median {np.median(own):+.3f}")
print(f"  correlation with another drug:       median {np.median(off):+.3f}")
print(f"\nCellGemma, scored the same way: 0.585, own +0.145, other +0.125")
print(f"\nNote the small n: with {len(names)} compounds a retrieval score moves")
print(f"in steps of 1/{len(names)-1} = {1/(len(names)-1):.3f}, so treat this as")
print(f"an order-of-magnitude bound, not a precise ceiling.")
