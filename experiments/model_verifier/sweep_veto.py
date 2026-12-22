"""What the veto removes from the existing 36, swept over its threshold."""
import csv, json, re
from pathlib import Path
from veto import Signal, load_signals, vetoed, assert_coherence_is_live

OUT = Path("out")
j = json.loads((OUT / "full_v2-strength.json").read_text()) \
    + json.loads((OUT / "stage2_new_records.json").read_text())
sig = load_signals(None, judgements=j)

import os
cands = list(csv.DictReader(open(os.environ.get("CANDIDATES",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                 "results", "full2201", "candidates.csv")))))
assert_coherence_is_live(cands)
print("coherence guard passed on the picks table\n")
prio = {r["drug"].upper(): float(re.search(r"priority ([0-9.]+)", r["why"]).group(1))
        for r in cands}

print("veto threshold sweep over the 36 picks")
print(f"{'floor':>6}  {'vetoed':>6}  compounds")
for floor in [0.0, 2.0, 4.0, 6.0, 8.0, 12.0]:   # ratio stays at its default here
    out = [d for d in prio if d in sig and vetoed(sig[d], floor)]
    mark = "  <- default" if floor == 4.0 else ""
    print(f"{floor:>6.0f}  {len(out):>6}  {', '.join(sorted(out)) or '(none)'}{mark}")

print("\nvetoed at the default (floor 4.0, ratio 1.5), in detail")
for d in sorted(prio):
    if d in sig and vetoed(sig[d], 4.0):
        s = sig[d]
        print(f"  {d:<15} priority {prio[d]:.3f}  oppose {s.opposition:.1f} "
              f"(compound {s.oppose_compound:.0f}, class {s.oppose_class:.0f}) "
              f"vs support {s.support:.1f}")

nolit = [d for d in prio if d in sig and not sig[d].has_literature]
print(f"\nno literature either way, never vetoed: {', '.join(sorted(nolit)) or 'none'}")
print("\nproperty check: no surviving priority was raised")
from veto import apply
kept, removed = apply(prio, sig)
assert all(kept[k] == prio[k] for k in kept), "a priority changed: not a veto"
print(f"  {len(kept)} kept, {len(removed)} removed, every kept priority identical")
