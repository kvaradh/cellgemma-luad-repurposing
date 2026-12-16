"""The obvious attack on a direction-agreement number: if the measured changes
are mostly one direction, a model that always guesses that direction scores
well without knowing anything.

The shuffled baseline in 12_score_vs_tahoe.py does not catch this, because
shuffling preserves the model's own sign mix and only randomises which gene
each sign lands on. Compute the majority-class score explicitly.
"""
import glob, json
import numpy as np, pandas as pd

gt = pd.read_parquet("data/ground_truth_A549.parquet")
gt["k"] = gt["drug"].str.upper().str.strip()

rows = []
for f in sorted(glob.glob("runs/benchmark_A549/shard_*/*.jsonl")):
    recs = [json.loads(l) for l in open(f)]
    if not recs:
        continue
    d0 = recs[0]["drug"]
    name = d0["name"] if isinstance(d0, dict) else d0
    g = gt[(gt["k"] == name.upper().strip()) & (gt["padj"] < 0.05)]
    if len(g) < 50:
        continue
    measured = dict(zip(g["gene"].str.upper(), g["lfc"]))

    per = []
    for r in recs:
        ranked = r["ranked"]
        pred = {str(x[0]).upper(): x[1] for x in ranked}
        shared = [x for x in pred if x in measured]
        if len(shared) < 20:
            continue
        m = np.array([measured[x] for x in shared])
        p = np.array([pred[x] for x in shared])
        up = float((m > 0).mean())
        per.append((float((np.sign(p) == np.sign(m)).mean()),
                    max(up, 1 - up),            # always-guess-majority
                    float((p > 0).mean()), up))
    if per:
        a = np.array(per)
        rows.append({"drug": name, "model": np.median(a[:, 0]),
                     "majority": np.median(a[:, 1]),
                     "model_frac_up": np.median(a[:, 2]),
                     "measured_frac_up": np.median(a[:, 3])})

df = pd.DataFrame(rows)
print(f"compounds: {len(df)}\n")
print(f"{'':<26}{'median':>9}{'p25':>9}{'p75':>9}")
for c, lab in (("model", "model direction"),
               ("majority", "always-guess-majority"),
               ("model_frac_up", "model fraction up"),
               ("measured_frac_up", "measured fraction up")):
    v = df[c]
    print(f"{lab:<26}{v.median():>9.3f}{v.quantile(.25):>9.3f}{v.quantile(.75):>9.3f}")

beat = (df["model"] > df["majority"]).mean()
print(f"\ncompounds where the model beats always-guess-majority: {100*beat:.0f}%")
print(f"median margin over it: {(df['model'] - df['majority']).median():+.3f}")
df.to_csv("results/majority_baseline.csv", index=False)
print("\nwrote results/majority_baseline.csv")
