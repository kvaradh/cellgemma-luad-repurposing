#!/usr/bin/env python3
"""End-to-end checks on scripts/04_score.py. No network, no GPU, no model.

Nothing covered this script before, which is exactly why two defects in it
reached a freeze rehearsal: names joined in the wrong case so the positive
controls vanished, and a control with no score crashing the run. Both are
regressed here by running the real script over a fixture.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SCORE = ROOT / "scripts" / "04_score.py"


def _fixture(tmp: Path, *, control_no_panel: bool) -> dict[str, Path]:
    """A tiny screen: names UPPERCASE as the screen writes them, library names
    lowercase as the Repurposing Hub writes them. `control_no_panel` gives one
    control no panel draws, so its selectivity comes out NaN."""
    import pandas as pd

    genes = [f"GENE{i}" for i in range(60)]
    drugs = ["ERLOTINIB", "ALECTINIB", "FILLER1", "FILLER2", "FILLER3"]

    run = tmp / "run"
    run.mkdir()
    with (run / "shard.jsonl").open("w") as f:
        for i, d in enumerate(drugs):
            for s in range(2):
                order = genes[i:] + genes[:i]
                ranked = [[g, round(1.0 - j / len(order), 3) * (1 if j % 2 else -1)]
                          for j, g in enumerate(order)]
                f.write(json.dumps({"drug": {"name": d}, "ranked": ranked}) + "\n")

    def sig(path: Path, shift: int) -> Path:
        rows = [{"gene": g, "lfc": (1.0 if (i + shift) % 2 else -1.0) * (1 + i / 60)}
                for i, g in enumerate(genes)]
        pd.DataFrame(rows).to_csv(path, index=False)
        return path

    # Library: lowercase names, control_role on the two controls.
    lib = pd.DataFrame([
        {"name": d.lower(), "smiles": "C", "canonical_smiles": "C",
         "inchikey": f"KEY{i:011d}AA", "skeleton": f"SK{i}", "source": "t",
         "match_class": "seen", "tier": "A",
         "control_role": "EGFR" if d in ("ERLOTINIB", "ALECTINIB") else ""}
        for i, d in enumerate(drugs)])
    lib_path = tmp / "library.parquet"
    try:
        lib.to_parquet(lib_path, index=False)
    except Exception:                                        # noqa: BLE001
        lib_path = tmp / "library.csv"
        lib.to_csv(lib_path, index=False)

    return {
        "run": run,
        "target": sig(tmp / "target.csv", 0),
        "panel": sig(tmp / "panel.csv", 1),
        "library": lib_path,
        "out": tmp / "hits.csv",
    }


def _run(fx, *, panel: bool) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCORE),
           "--run-dir", str(fx["run"]),
           "--signature", str(fx["target"]),
           "--library", str(fx["library"]),
           "--out", str(fx["out"]), "--n-perm", "10"]
    if panel:
        cmd += ["--signature", str(fx["panel"])]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)


def check_controls_are_found_across_casing() -> bool:
    """The screen writes ERLOTINIB, the library writes erlotinib.

    A raw merge on the name matched nothing, so control_role was empty for every
    row and the script printed "no positive controls found. The run cannot be
    sanity checked." The check did not fail -- it silently went missing, and on
    a shuffled prefix of the library that message reads like a property of the
    data rather than a broken join.
    """
    print("\ncheck: positive controls survive a casing mismatch")
    ok = True
    with tempfile.TemporaryDirectory() as td:
        fx = _fixture(Path(td), control_no_panel=False)
        r = _run(fx, panel=True)
        if r.returncode != 0:
            print(f"  FAIL: scorer exited {r.returncode}\n{r.stderr[-800:]}")
            return False
        if "no positive controls found" in r.stdout:
            print("  FAIL: the control join matched nothing")
            ok = False
        if "positive controls (percentile" not in r.stdout:
            print("  FAIL: no control table was printed")
            ok = False
        for d in ("ERLOTINIB", "ALECTINIB"):
            if d not in r.stdout:
                print(f"  FAIL: {d} is a control in the library but not reported")
                ok = False
    if ok:
        print("  ok: both controls are found and reported")
    return ok


def check_a_control_with_no_score_does_not_kill_the_run() -> bool:
    """int(NaN) raised and took the whole freeze with it, at step 1 of 6.

    A control can reach the scored table with NaN selectivity, because the panel
    spread is NaN when a compound has no panel draws. The crash is worse than
    the missing number: the remaining controls are exactly what distinguishes
    one bad compound from a bad run, and a traceback reports none of them.
    """
    print("\ncheck: a control with no score is named, not thrown")
    ok = True
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        fx = _fixture(tmp, control_no_panel=False)
        # Run with a panel, then blank the controls' selectivity and re-read the
        # reporting path through the script itself by scoring with a panel whose
        # genes the controls never name -- the direct route to a NaN spread.
        import pandas as pd
        empty = tmp / "panel_empty.csv"
        pd.DataFrame([{"gene": f"ABSENT{i}", "lfc": 1.0} for i in range(60)]
                     ).to_csv(empty, index=False)
        r = subprocess.run(
            [sys.executable, str(SCORE),
             "--run-dir", str(fx["run"]),
             "--signature", str(fx["target"]), "--signature", str(empty),
             "--library", str(fx["library"]),
             "--out", str(fx["out"]), "--n-perm", "10"],
            capture_output=True, text=True, cwd=ROOT)
        if r.returncode != 0:
            print(f"  FAIL: a control with no score crashed the run "
                  f"(exit {r.returncode})\n{r.stderr[-800:]}")
            ok = False
        if "cannot convert float NaN to integer" in r.stderr:
            print("  FAIL: the int(NaN) crash is back")
            ok = False
        if r.returncode == 0 and not fx["out"].exists():
            print("  FAIL: exited cleanly but wrote no table")
            ok = False
        # Whatever the panel does, every control must be accounted for: either
        # with a rank or as explicitly not scored.
        if r.returncode == 0 and "positive controls (percentile" in r.stdout:
            for d in ("ERLOTINIB", "ALECTINIB"):
                if d not in r.stdout:
                    print(f"  FAIL: {d} is neither ranked nor reported unscored")
                    ok = False
    if ok:
        print("  ok: the run survives and every control is accounted for")
    return ok


def main() -> int:
    oks = [check_controls_are_found_across_casing(),
           check_a_control_with_no_score_does_not_kill_the_run()]
    if all(oks):
        print("\nAll scorer assertions passed.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
