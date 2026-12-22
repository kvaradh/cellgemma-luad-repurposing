"""Build the evidence signal table from stored judgements. No API calls."""
import csv, json
from pathlib import Path

from veto import STRENGTH_WEIGHT, Signal, vetoed

OUT = Path(__file__).resolve().parent / "out"
LADDER = ["none", "computational", "in_vitro", "in_vivo", "clinical"]
RUBRIC = "v2-strength"


def rows_for(judged):
    by = {}
    for r in judged:
        d = by.setdefault(r["drug"], {"n_records": 0, "sc": 0, "oc": 0,
                                      "sk": 0, "ok": 0, "best": "none",
                                      "w_sc": 0.0, "w_oc": 0.0,
                                      "w_sk": 0.0, "w_ok": 0.0})
        d["n_records"] += 1
        compound = r["basis"] == "compound"
        w = STRENGTH_WEIGHT.get(r.get("strength", "none"), 0.0)
        if r["stance"] == "supports":
            d["sc" if compound else "sk"] += 1
            d["w_sc" if compound else "w_sk"] += w
            if compound and LADDER.index(r["strength"]) > LADDER.index(d["best"]):
                d["best"] = r["strength"]
        elif r["stance"] == "opposes":
            d["oc" if compound else "ok"] += 1
            d["w_oc" if compound else "w_ok"] += w
    return by


def main():
    judged = json.loads((OUT / f"full_{RUBRIC}.json").read_text())
    extra = OUT / "stage2_new_records.json"
    if extra.exists():                 # stage 2 records share the same rubric
        judged = judged + json.loads(extra.read_text())
    by = rows_for(judged)
    with (OUT / "evidence_signal.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        # The weighted columns are the ones the veto floor is expressed in.
        # Shipping counts alone let the two sides apply the same threshold to
        # different units and reach different answers: from counts only
        # methacholine is vetoed, from weights halcinonide and travoprost are
        # too. The veto decision is computed here and sent as a column, so the
        # cluster never has to reconstruct it.
        w.writerow(["drug", "n_records", "n_support_compound", "n_oppose_compound",
                    "n_support_class", "n_oppose_class", "strongest_support",
                    "w_support_compound", "w_oppose_compound",
                    "w_support_class", "w_oppose_class",
                    "opposition", "support", "vetoed", "rubric"])
        for d in sorted(by):
            v = by[d]
            sig = Signal(d, v["w_sc"], v["w_oc"], v["w_sk"], v["w_ok"])
            w.writerow([d, v["n_records"], v["sc"], v["oc"], v["sk"], v["ok"],
                        v["best"], v["w_sc"], v["w_oc"], v["w_sk"], v["w_ok"],
                        round(sig.opposition, 2), round(sig.support, 2),
                        int(vetoed(sig)), RUBRIC])
    print(f"{len(by)} compounds -> out/evidence_signal.csv")
    # Report the SAME rule the csv's `vetoed` column carries. An earlier
    # version printed a raw count comparison here, which named a different set
    # from the column beside it.
    sigs = {d: Signal(d, v["w_sc"], v["w_oc"], v["w_sk"], v["w_ok"])
            for d, v in by.items()}
    veto = [d for d in sorted(sigs) if vetoed(sigs[d])]
    print(f"vetoed under the strength-weighted rule: {len(veto)}")
    for d in veto:
        s = sigs[d]
        print(f"  {d:<16} opposition {s.opposition:5.1f} vs support "
              f"{s.support:5.1f} = {s.opposition / max(s.support, 1e-9):.1f}x")
    nolit = [d for d, v in by.items() if v["sc"] + v["sk"] == 0 and v["oc"] + v["ok"] == 0]
    print(f"no literature either way (must score NEUTRAL, not zero): {len(nolit)} "
          f"-> {', '.join(nolit) if nolit else 'none'}")


if __name__ == "__main__":
    main()
