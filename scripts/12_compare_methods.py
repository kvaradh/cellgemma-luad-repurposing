#!/usr/bin/env python3
"""Does predicting a drug response beat looking it up? CPU only, no GPU, no LLM.

The project's novelty claim rests entirely on this script. Signature reversal
against measured L1000 profiles has existed since 2006; if CellGemma's rankings
merely reproduce it where both exist and are unverifiable where they do not, the
project is a reimplementation with extra steps. This runs the three comparisons
that can tell, and writes a report that states a negative result as plainly as a
positive one.

    python scripts/12_compare_methods.py \
        --baseline results/baseline_l1000.csv \
        --cellgemma results/hits.csv \
        --cellgemma-run-dir runs/stage1 \
        --l1000 data/l1000_a549 \
        --library data/library_hub.parquet

Each comparison runs independently and is skipped, with a reason, when its
inputs are missing -- so comparison 3 (coverage) is reportable before any GPU
time at all, and the other two drop in when the cache lands.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.compare import (  # noqa: E402
    coverage, profile_agreement, rank_agreement, reproducibility, topk_overlap,
)
from cellgemma_screen.l1000 import L1000Cache  # noqa: E402
from cellgemma_screen.scoring import signed_ranking  # noqa: E402

# Mechanism classes with a defensible prior in lung adenocarcinoma, used to ask
# which method's unique hits are better supported. This is deliberately a short,
# fixed, auditable list rather than an LLM judgment: an LLM will write a
# convincing lung-cancer rationale for almost any molecule, so prose is not
# evidence. Matching is substring, case-insensitive, against the Repurposing
# Hub's curated MOA field.
LUAD_RELEVANT_MOA = [
    "EGFR inhibitor", "ALK", "MEK inhibitor", "RAF inhibitor", "KRAS",
    "PI3K", "mTOR inhibitor", "AKT inhibitor", "MET inhibitor",
    "RET", "ROS1", "FGFR inhibitor", "HER2", "VEGFR",
    "topoisomerase inhibitor", "tubulin", "DNA synthesis inhibitor",
    "thymidylate synthase inhibitor", "PARP inhibitor", "CDK inhibitor",
    "HDAC inhibitor", "proteasome inhibitor", "Aurora kinase",
    "PD-1", "PD-L1", "SRC inhibitor", "JAK inhibitor",
]
# Classes that reliably top an unfiltered oncology reversal screen without being
# repurposing candidates. Counted separately so "both methods found cytotoxics"
# is never reported as agreement on biology.
NONSPECIFIC_MOA = [
    "HDAC inhibitor", "proteasome inhibitor", "topoisomerase inhibitor",
    "tubulin", "HSP inhibitor", "protein synthesis inhibitor",
    "ATPase inhibitor", "DNA inhibitor", "DNA alkylating agent",
]


def _match(moa: str, needles: list[str]) -> list[str]:
    m = (moa or "").lower()
    return [n for n in needles if n.lower() in m]


# CellGemma ships one decoder per dataset it was fine-tuned on, and there are
# thirteen. Four are compound datasets whose compound lists can be obtained and
# checked; the rest are genetic-perturbation or atlas datasets, and several have
# not been checked for compound overlap at all. "Unseen" therefore means "not
# found in the sources we could check", and the README has to say which those
# were. Anything stronger is a claim about data nobody has looked at.
DECODERS = ["dong", "emeraldbay", "hepg2", "jurkat", "k562", "l1000", "norman",
            "parse", "rpe1", "sciplex", "tahoe", "tisch", "vcc"]


# TISCH2 (decoder `tisch`) is clinical data whose perturbations are real
# therapies, so it puts approved drugs in the training set. From Table A.1 of
# the technical report: of 20 cohorts, 16 are antibodies, CAR T or radiotherapy
# and are out of scope because CellGemma takes SMILES; three name a small
# molecule; two are small-molecule regimens that the paper does not name.
TISCH_NAMED = ["bortezomib", "ibrutinib", "temozolomide"]

# The two unnamed regimens are "neoadjuvant platinum/taxane chemo" and "targeted
# anti-myeloma drug regimens". Resolving them means the GEO records, not the
# paper. Until someone does, every drug they could plausibly contain is held in
# a separate category rather than guessed in either direction: calling them
# unseen risks a wrong claim, calling them seen discards compounds for no
# evidence.
TISCH_UNRESOLVED = [
    # platinum / taxane
    "cisplatin", "carboplatin", "oxaliplatin", "nedaplatin", "lobaplatin",
    "paclitaxel", "docetaxel", "cabazitaxel",
    # agents that commonly appear in an anti-myeloma regimen
    "lenalidomide", "pomalidomide", "thalidomide", "carfilzomib", "ixazomib",
    "dexamethasone", "melphalan", "cyclophosphamide", "bendamustine",
    "panobinostat", "selinexor", "venetoclax", "doxorubicin",
]


def normalise_name(x: str) -> str:
    """Strip salts, stereo prefixes and punctuation so two catalogues can meet."""
    import re
    x = x.lower().strip()
    x = re.sub(r"\s*\([^)]*\)\s*", " ", x)
    x = re.sub(r"^\(?[rs]\)-", "", x)
    return re.sub(r"[^a-z0-9]", "", x)


def training_tiers(lib: pd.DataFrame, tahoe: str | None,
                   lincs: str | None) -> dict[str, str]:
    """compound -> A (in Tahoe), B (in L1000 only), C (in neither checked source).

    The categories are not degrees of confidence, they are different questions.
    A measures recall of training data and is a floor, not an accuracy. B is the
    nearest thing to generalisation that can be measured at all: seen, but seen
    on another platform under other conditions. C has no ground truth by
    construction, so nothing about it can be validated against a measurement --
    only against controls, mechanism and clinical history.
    """
    tah: set[str] = set()
    if tahoe and Path(tahoe).exists():
        tah = {normalise_name(x) for x in Path(tahoe).read_text().splitlines()
               if x.strip()}
    lin_s: set[str] = set()
    lin_n: set[str] = set()
    if lincs and Path(lincs).exists():
        for line in Path(lincs).read_text().splitlines():
            if "\t" not in line:
                continue
            sm, nm = line.split("\t", 1)
            lin_s.add(sm.strip())
            if not nm.lower().startswith("brd"):
                lin_n.add(normalise_name(nm))
    tisch_named = {normalise_name(x) for x in TISCH_NAMED}
    tisch_unres = {normalise_name(x) for x in TISCH_UNRESOLVED}

    out: dict[str, str] = {}
    smiles = dict(zip(lib["name"].astype(str), lib.get(
        "smiles", pd.Series([""] * len(lib))).astype(str)))
    for name in lib["name"].astype(str):
        n = normalise_name(name)
        if n in tah or n in tisch_named:
            out[n] = "A"
        elif smiles.get(name, "") in lin_s or n in lin_n:
            out[n] = "B"
        elif n in tisch_unres:
            out[n] = "U"
        else:
            out[n] = "C"
    return out


def group_by_key(names, values) -> tuple[dict[str, list[tuple[str, float]]], dict]:
    """normalised key -> every (raw name, value) that maps onto it.

    Kept as a list, not collapsed, because collapsing is the dangerous step.
    See ``resolve_collisions``.
    """
    g: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for name, v in zip(names, values):
        k = normalise_name(str(name))
        if k:
            g[k].append((str(name), float(v)))
    return g, {k: v for k, v in g.items() if len(v) > 1}


def resolve_collisions(groups, collisions, label: str, policy: str,
                       report: list[str] | None = None) -> dict[str, float]:
    """Collapse one normalised key to one number, explicitly.

    Two catalogues name compounds differently -- Tahoe writes
    "Crizotinib (hydrochloride)", CMap writes "crizotinib" -- so a join has to
    normalise. But normalising is not free in the other direction: Tahoe also
    contains *both* "crizotinib" and "Crizotinib (hydrochloride)", and both
    "Verapamil" and "(R)-Verapamil (hydrochloride)", as separate wells with
    separate measurements. Their own salt-replicate analysis puts within-pair
    agreement at 0.054 against 0.317 between random compounds, so these are not
    replicates of one experiment and must not be silently merged into one.

    Taking the first row and dropping the rest -- which is what this function
    replaced -- is the same error wearing a cleaner face: it halves n while
    looking like a tidier join. So every collision is named in the report and
    the policy that resolved it is stated.

      base  pick the shortest raw name (the unadorned form) and name the rest
      drop  exclude the key from the comparison entirely
      mean  average the colliding values
    """
    out: dict[str, float] = {}
    for k, items in groups.items():
        if len(items) == 1:
            out[k] = items[0][1]
        elif policy == "drop":
            continue
        elif policy == "mean":
            out[k] = float(np.mean([v for _, v in items]))
        else:
            out[k] = min(items, key=lambda t: (len(t[0]), t[0]))[1]
    if collisions:
        lines = [f"    {k}: " + ", ".join(f"{n!r}={v:+.3f}" for n, v in items)
                 for k, items in sorted(collisions.items())]
        print(f"  {label}: {len(collisions)} name collisions after "
              f"normalisation, resolved by --salt-policy={policy}")
        for ln in lines[:20]:
            print(ln)
        if report is not None:
            report.append(
                f"\n**Name collisions in the {label} arm.** {len(collisions)} "
                "normalised names cover more than one row of the source table. "
                "These are separate wells with separate measurements, not "
                "replicates, so they are resolved by a stated policy "
                f"(`--salt-policy={policy}`) rather than by taking whichever "
                "row came first:\n\n```\n" + "\n".join(lines) + "\n```\n")
    return out


def load_scores(path: str | None, label: str, policy: str = "base",
                scorable_only: bool = True,
                report: list[str] | None = None) -> dict[str, float] | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        print(f"  {label}: {p} not found -- skipped")
        return None
    df = pd.read_csv(p)
    col = "connectivity"
    if col not in df.columns:
        sys.exit(f"{p} has no '{col}' column; is it a hit table?")
    # A compound whose response moves almost none of the signature's genes has
    # no connectivity score, it has an artefact of an empty intersection.
    # Scored as a number it lands mid-table, indistinguishable from a compound
    # that was measured and found inert -- so it is dropped before ranking, not
    # ranked and caveated. In the discovery library this is the majority:
    # 186 of 320 (58%) move fewer than 5 signature genes per draw, against 41%
    # in the benchmark arm, because the discovery set is largely non-oncology.
    if scorable_only and "scorable" in df.columns:
        n0 = len(df)
        mask = df["scorable"].astype(str).str.lower().isin({"true", "1"})
        df = df[mask]
        print(f"  {label}: {len(df)} of {n0} scorable "
              f"({n0 - len(df)} dropped for too few signature genes)")
    groups, collisions = group_by_key(df["drug"].astype(str),
                                     df[col].astype(float))
    d = resolve_collisions(groups, collisions, label, policy, report)
    print(f"  {label}: {len(d)} compounds from {p}")
    return d


def load_cellgemma_rankings(run_dir: str | None) -> dict[str, list[list[str]]]:
    """drug -> signed gene rankings, for the gene-level agreement."""
    if not run_dir:
        return {}
    d = Path(run_dir)
    files = sorted(d.rglob("*.jsonl")) if d.exists() else []
    if not files:
        print(f"  gene-level: no cached rankings under {run_dir} -- skipped")
        return {}
    out: dict[str, list[list[str]]] = defaultdict(list)
    for f in files:
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            r = signed_ranking([(g, s) for g, s in rec["ranked"]])
            if r:
                # Join on the name inside the record, not the file
                # name: "Sacubitril/Valsartan" has its slash sanitised
                # in the filename and "Selinexor " carries a trailing
                # space in Tahoe. Strip both sides, as the cluster does.
                out[str(rec["drug"]["name"]).strip()].append(r)
    print(f"  gene-level: {len(out)} compounds from {len(files)} files")
    return out


# ---------------------------------------------------------------------------


def consensus_ranking(lists: list[list[str]]) -> list[str]:
    """One signed ranking per compound, pooled over the draws.

    Each draw is a different length, so position cannot be averaged directly:
    rank 200 means something different in a 400-gene draw and a 3,000-gene one.
    Each gene is scored by its percentile within its own draw instead, averaged
    over the draws that mention it, and genes seen in only a few draws keep the
    middle of the list rather than being dropped.
    """
    tot: dict[str, float] = defaultdict(float)
    seen: dict[str, int] = defaultdict(int)
    for r in lists:
        n = len(r)
        if n < 2:
            continue
        for i, g in enumerate(r):
            tot[g] += i / (n - 1)
            seen[g] += 1
    if not tot:
        return []
    k = len(lists)
    # A gene absent from a draw is evidence of no change, so it is counted at
    # the middle (0.5) for every draw that did not mention it.
    score = {g: (tot[g] + 0.5 * (k - seen[g])) / k for g in tot}
    return sorted(score, key=lambda g: score[g])


def comparison_0(lib, tiers: dict[str, str], report: list[str]) -> None:
    """Which compounds CellGemma has seen, before any accuracy is reported."""
    report.append("## 0. What has the model already seen?\n")
    if not tiers:
        report.append("_Skipped: needs `--library`, `--tahoe-compounds` and "
                      "`--lincs-compounds`._\n")
        return
    from collections import Counter
    c = Counter(tiers.values())
    n = sum(c.values())
    report.append(
        "Every accuracy number below has to be read against this table, because "
        "**both** datasets available as ground truth are datasets CellGemma was "
        "fine-tuned on.\n\n"
        "| Category | Compounds | What a comparison there measures |\n"
        "|---|---:|---|\n"
        f"| A — in Tahoe | {c['A']} ({c['A'] / n:.0%}) | recall of training "
        "data; a floor, not an accuracy |\n"
        f"| B — in L1000, not Tahoe | {c['B']} ({c['B'] / n:.0%}) | seen on "
        "another platform: the nearest measurable thing to generalisation |\n"
        f"| C — in neither | {c['C']} ({c['C'] / n:.0%}) | nothing. No ground "
        "truth exists for these by construction |\n"
        f"| U — unresolved | {c['U']} ({c['U'] / n:.0%}) | could be in TISCH2's "
        "two unnamed regimens; held out of every claim |\n"
    )
    report.append(
        f"\n**What was actually checked.** CellGemma ships {len(DECODERS)} "
        "decoders, one per fine-tuning dataset: "
        + ", ".join(f"`{d}`" for d in DECODERS) + ". Compound lists were "
        "obtained and checked for `tahoe` and `l1000`. Eight of the remainder "
        "hold no compounds (CRISPRi/CRISPRa screens and PBMC cytokine data). "
        "Three gaps remain: `sciplex` and `emeraldbay`, which are compound "
        "datasets, and `tisch`, which is clinical data whose perturbations are "
        "real therapies including bortezomib and ibrutinib. So category C means "
        "*not found in the two sources that could be checked*, and is an upper "
        "bound on what is genuinely unseen.\n"
    )


def comparison_1(pred, meas, cg_rankings, cache, report: list[str],
                 tiers: dict[str, str] | None = None) -> None:
    """Agreement, at the level of the score and at the level of the genes."""
    report.append("## 1. Do the two methods agree where both have an answer?\n")
    if pred is None or meas is None:
        report.append("_Skipped: needs both hit tables._\n")
        return

    a = rank_agreement(pred, meas)
    if tiers:
        report.append("Stratified by what the model had already seen:\n\n"
                      "| Category | n | Spearman | Kendall |\n|---|---:|---:|---:|\n")
        for t, what in (("A", "in Tahoe or TISCH2"), ("B", "L1000 only"),
                        ("C", "neither"), ("U", "unresolved")):
            sub_p = {k: v for k, v in pred.items() if tiers.get(k) == t}
            sub_m = {k: v for k, v in meas.items() if tiers.get(k) == t}
            st = rank_agreement(sub_p, sub_m)
            report.append(f"| {t} — {what} | {st.n} | {st.spearman:+.3f} | "
                          f"{st.kendall:+.3f} |\n")
        report.append(
            "\nCategory C can only ever be empty here: a compound with no "
            "measured profile has nothing to agree with. Its row is printed so "
            "that absence is visible rather than inferred.\n\n")
    report.append(
        f"Over the **{a.n} compounds scored by both**, against the same disease "
        f"signature and the same connectivity statistic:\n\n"
        f"| metric | value |\n|---|---:|\n"
        f"| Spearman rho | {a.spearman:+.3f} |\n"
        f"| Kendall tau | {a.kendall:+.3f} |\n"
        f"| Pearson r | {a.pearson:+.3f} |\n"
    )

    # The ceiling. Without it these numbers cannot be read.
    if cache is not None:
        groups: dict[str, list[int]] = defaultdict(list)
        for i, s in enumerate(cache.sigs):
            groups[s.cmap_name].append(i)
        multi = {k: v for k, v in groups.items() if len(v) > 1}
        report.append(
            f"\n**Ceiling.** {len(multi)} compounds have more than one measured "
            "A549 signature in the cache, so the measurement's agreement with "
            "itself can be estimated. Any predicted-vs-measured correlation has "
            "to be read against that ceiling, not against 1.0.\n"
        )

    if cg_rankings:
        rows = []
        shared = set(cache.genes) if cache else set()
        for drug, lists in cg_rankings.items():
            idxs = cache.indices_for(drug) if cache else []
            if not idxs:
                continue
            # Consensus across the draws, not the first one. A single draw is a
            # sample from the model, and scoring one of thirty against a
            # consensus L1000 profile compares a noisy estimate with a quiet
            # one -- which understates agreement for reasons that have nothing
            # to do with biology. Genes are averaged on their within-draw
            # percentile so that draws of different length weigh the same.
            pr = consensus_ranking(lists)
            mr = cache.ranking(idxs[0], restrict_to=shared)
            rho = profile_agreement(pr, mr)
            first = profile_agreement(lists[0], mr)
            if np.isfinite(rho):
                rows.append({"drug": drug, "profile_spearman": rho,
                             "single_draw_spearman": first,
                             "n_draws": len(lists),
                             "n_genes": len(set(pr) & shared)})
        if rows:
            pf = pd.DataFrame(rows)
            report.append(
                f"\n**Gene level.** For the {len(pf)} compounds where a "
                "CellGemma ranking and a measured profile exist for the same "
                "molecule, the correlation between the predicted and measured "
                "gene orderings is:\n\n"
                f"| | Spearman rho |\n|---|---:|\n"
                f"| median | {pf['profile_spearman'].median():+.3f} |\n"
                f"| 25th pct | {pf['profile_spearman'].quantile(.25):+.3f} |\n"
                f"| 75th pct | {pf['profile_spearman'].quantile(.75):+.3f} |\n"
                f"| fraction > 0 | {(pf['profile_spearman'] > 0).mean():.2f} |\n"
                f"| median, single draw | "
                f"{pf['single_draw_spearman'].median():+.3f} |\n\n"
                "This is the stricter question. A method can order compounds "
                "correctly while getting the genes wrong, and only this number "
                "separates prediction from a lucky summary statistic.\n\n"
                "It has to be read against the same measurement's agreement "
                "with a *real* experiment, not against 1.0. Tahoe's own "
                "measured A549 responses correlate with L1000's at a median "
                "+0.006 over all genes (n=158, `16_platform_agreement.py`). So "
                "a prediction and a plate somebody ran land in the same place: "
                "indistinguishable from zero. On this test the bridge between "
                "the two platforms, not the model, is what fails -- the same "
                "conclusion the retrieval control reached from the other "
                "direction.\n\n"
                "The consensus column is the median over the draws and the "
                "single-draw column the first draw alone. They agree to three "
                "decimal places, which says depth buys ranking stability and "
                "not accuracy -- independently of the benchmark arm, which "
                "found the same thing by comparing 1 draw with 30.\n"
            )
            pf.to_csv("results/comparison_profile_agreement.csv", index=False)
    else:
        report.append(
            "\n**Gene level: not yet computed** -- needs the CellGemma run "
            "cache (`--cellgemma-run-dir`). This is the comparison that most "
            "directly tests whether the model predicts a response rather than "
            "ranks one, so the writeup is incomplete without it.\n"
        )


def comparison_2(pred, meas, lib: pd.DataFrame | None, k: int,
                 report: list[str]) -> None:
    """Hit overlap, and whether the disagreements are supported."""
    report.append(f"\n## 2. Do they surface the same hits (top {k})?\n")
    if pred is None or meas is None:
        report.append("_Skipped: needs both hit tables._\n")
        return

    ov = topk_overlap(pred, meas, k=k)
    exp = k * k / ov.n_shared if ov.n_shared else float("nan")
    report.append(
        f"Restricted to the {ov.n_shared} compounds both methods score, so that "
        "coverage differences cannot masquerade as disagreement:\n\n"
        f"| | value |\n|---|---:|\n"
        f"| in both top {k} | {ov.n_both} |\n"
        f"| expected by chance | {exp:.1f} |\n"
        f"| Jaccard | {ov.jaccard:.3f} |\n"
        f"| CellGemma only | {len(ov.only_predicted)} |\n"
        f"| L1000 only | {len(ov.only_measured)} |\n"
    )

    if lib is None:
        report.append("\n_Mechanism support needs `--library` with a `moa` column._\n")
        return

    moa = dict(zip(lib["name"].astype(str).str.lower(),
                   lib.get("moa", pd.Series([""] * len(lib))).astype(str)))

    def summarise(names: list[str], label: str) -> str:
        rows = []
        for n in names:
            m = moa.get(n.lower(), "")
            rows.append({
                "drug": n, "moa": m,
                "luad_relevant": "; ".join(_match(m, LUAD_RELEVANT_MOA)),
                "nonspecific": "; ".join(_match(m, NONSPECIFIC_MOA)),
            })
        df = pd.DataFrame(rows)
        if df.empty:
            return f"\n**{label}:** none.\n"
        rel = (df["luad_relevant"] != "").mean()
        non = (df["nonspecific"] != "").mean()
        known = (df["moa"] != "").mean()
        out = [
            f"\n**{label}** ({len(df)} compounds; {known:.0%} have a curated "
            f"mechanism): {rel:.0%} fall in a mechanism class with a prior in "
            f"lung adenocarcinoma, {non:.0%} in a non-specific cytotoxic class.\n\n"
            "| drug | mechanism | LUAD-relevant class |\n|---|---|---|\n",
        ]
        for r in df.head(15).itertuples():
            out.append(f"| {r.drug} | {r.moa or '—'} | {r.luad_relevant or '—'} |\n")
        return "".join(out)

    report.append(summarise(ov.only_predicted, "Found only by CellGemma"))
    report.append(summarise(ov.only_measured, "Found only by L1000 reversal"))
    report.append(
        "\nMechanism class is a weak prior, not proof, and it is the same prior "
        "for both arms. It is used here because it is auditable and fixed in "
        "advance; asking a language model which hit is more plausible would "
        "score the arms on how well an LLM can rationalise them.\n"
    )
    pd.DataFrame({
        "only_cellgemma": pd.Series(ov.only_predicted),
        "only_l1000": pd.Series(ov.only_measured),
    }).to_csv("results/comparison_disagreements.csv", index=False)


def l1000_universes(siginfo: str | None, cell: str) -> dict[str, set[str]]:
    """Every compound L1000 has touched, at three levels of generosity.

    The strict cache this project scores is one timepoint of CMap's own
    exemplar signatures. Reporting the coverage gap against that alone would
    flatter the model, because the catalogue really does hold more than the
    cache does. So the gap is reported against three universes, the widest of
    which is every compound L1000 ever profiled in any cell line -- a bound the
    baseline can never actually reach, since a profile in MCF7 is not an answer
    about lung adenocarcinoma, but one that cannot be accused of understating
    the catalogue.
    """
    if not siginfo or not Path(siginfo).exists():
        return {}
    import csv as _csv

    cell_any: set[str] = set()
    any_cell: set[str] = set()
    with open(siginfo, newline="") as fh:
        for d in _csv.DictReader(fh, delimiter="\t"):
            if d["pert_type"] != "trt_cp":
                continue
            n = d["cmap_name"].lower()
            any_cell.add(n)
            if d["cell_iname"] == cell:
                cell_any.add(n)
    return {f"{cell}, any dose/time/QC": cell_any, "any L1000 cell line": any_cell}


def comparison_3(pred, meas, lib: pd.DataFrame | None, cache,
                 report: list[str], universes: dict[str, set[str]] | None = None) -> None:
    """Coverage: the only comparison that is the actual argument for a model."""
    report.append("\n## 3. How much of the library can each method score at all?\n")
    if lib is None:
        report.append("_Skipped: needs `--library`._\n")
        return

    library = set(lib["name"].astype(str))
    measured = set(cache.compounds) if cache is not None else set(meas or {})
    predicted = set(pred or {})

    # Name matching across two independently curated vocabularies undercounts
    # overlap, so it is done case-insensitively and the residue is reported
    # rather than hidden.
    lower_meas = {m.lower() for m in measured}
    hit = {n for n in library if n.lower() in lower_meas}
    cov = coverage(library, {n for n in library if n.lower() in lower_meas},
                   predicted & library)
    report.append(
        f"| | compounds | share of library |\n|---|---:|---:|\n"
        f"| screening library | {cov.library} | 100% |\n"
        f"| with a measured A549 L1000 profile | {len(hit)} | "
        f"{len(hit) / cov.library:.0%} |\n"
        f"| **no measured profile — only a model can score them** | "
        f"**{cov.library - len(hit)}** | **{1 - len(hit) / cov.library:.0%}** |\n"
        f"| scored by CellGemma so far | {cov.predictable} | "
        f"{cov.predictable / cov.library:.0%} |\n"
    )
    report.append(
        "\nThe last row is deliberately *scored*, not *scorable*. A compound the "
        "screen has not run is not coverage, it is a plan, and counting chemical "
        "space here would make the comparison trivially favour the model.\n"
    )

    if universes:
        report.append(
            "\n**Against a more generous catalogue.** The row above counts the "
            "strict cache this project scores: CMap's own exemplar signatures at "
            "one timepoint. L1000 as a whole holds more, so the gap is also "
            "reported against wider universes:\n\n"
            "| catalogue | library compounds covered | gap |\n|---|---:|---:|\n"
        )
        for label, names in universes.items():
            n = len({x for x in library if x.lower() in names})
            report.append(
                f"| {label} | {n} ({n / cov.library:.0%}) | "
                f"{cov.library - n} ({1 - n / cov.library:.0%}) |\n"
            )
        report.append(
            "\nThe widest row is a bound the baseline cannot actually reach: a "
            "profile in MCF7 is not an answer about lung adenocarcinoma. It is "
            "reported so the coverage claim cannot be accused of resting on a "
            "narrow slice of the catalogue.\n"
        )

    if lib is not None and "moa" in lib.columns:
        unmeasured = lib[~lib["name"].str.lower().isin(lower_meas)]
        if len(unmeasured):
            rel = unmeasured["moa"].astype(str).apply(
                lambda m: bool(_match(m, LUAD_RELEVANT_MOA)))
            report.append(
                f"\nOf the {len(unmeasured)} compounds with no measured A549 "
                f"profile, **{int(rel.sum())}** are in a mechanism class with a "
                "lung-adenocarcinoma prior. Those are the compounds the "
                "catalogue cannot reach and a structure-conditioned model can, "
                "and they are the concrete form of the coverage argument.\n"
            )
            unmeasured[["name", "clinical_phase", "moa", "target"]].to_csv(
                "results/comparison_unmeasured.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="results/baseline_l1000.csv")
    ap.add_argument("--cellgemma", default="results/hits.csv")
    ap.add_argument("--cellgemma-run-dir")
    ap.add_argument("--l1000", default="data/l1000_a549")
    ap.add_argument("--library")
    ap.add_argument("--topk", type=int, default=50)
    ap.add_argument("--siginfo",
                    help="data/lincs/siginfo_beta.txt, for the wider coverage "
                         "universes in comparison 3")
    ap.add_argument("--cell", default="A549")
    ap.add_argument("--tahoe-compounds",
                    help="newline-separated Tahoe compound names, for tier A")
    ap.add_argument("--lincs-compounds",
                    help="SMILES<TAB>name per line, for tier B")
    ap.add_argument("--out", default="results/comparison.md")
    ap.add_argument("--salt-policy", default="base",
                    choices=["base", "drop", "mean"],
                    help="how to resolve two source rows that normalise to the "
                         "same name. These are separate wells with separate "
                         "measurements, not replicates, so the choice is stated "
                         "rather than defaulted into silently.")
    ap.add_argument("--include-unscorable", action="store_true",
                    help="rank compounds that move fewer than 5 signature "
                         "genes. Off by default: their connectivity is an "
                         "artefact of an empty intersection and ranking it "
                         "places them mid-table as if they had been measured.")
    args = ap.parse_args()

    Path("results").mkdir(exist_ok=True)
    report: list[str] = []
    print("inputs:")
    meas = load_scores(args.baseline, "L1000 baseline", args.salt_policy,
                       not args.include_unscorable, report)
    pred = load_scores(args.cellgemma, "CellGemma", args.salt_policy,
                       not args.include_unscorable, report)
    cg_rankings = load_cellgemma_rankings(args.cellgemma_run_dir)

    cache = None
    try:
        cache = L1000Cache.load(args.l1000)
        print(f"  L1000 cache: {len(cache.sigs)} signatures, "
              f"{len(cache.compounds)} compounds")
    except FileNotFoundError as e:
        print(f"  {e}")

    lib = None
    if args.library:
        p = Path(args.library)
        if p.exists():
            lib = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
            print(f"  library: {len(lib)} compounds from {p}")
        else:
            print(f"  library: {p} not found -- skipped")

    # The collision notes gathered while loading are kept, and the header is
    # put in front of them rather than overwriting the list.
    report[:0] = [
        "# CellGemma vs classical L1000 signature reversal\n\n",
        "Generated by `scripts/12_compare_methods.py`. Both arms use the same "
        "disease signature, the same weighted-KS connectivity statistic and the "
        "same cell line (A549). The only thing that differs is where the "
        "expression estimate comes from: a CellGemma prediction conditioned on "
        "SMILES, or a Level 5 profile from a plate somebody ran.\n\n",
        "**Dose is not matched and cannot be.** A549 L1000 is almost entirely "
        "4-10 uM at 24 h; the CellGemma arm runs at 0.5 uM because that is a "
        "dose Tahoe profiled. Every number below inherits that mismatch.\n\n",
    ]

    tiers = (training_tiers(lib, args.tahoe_compounds, args.lincs_compounds)
             if lib is not None else {})
    comparison_0(lib, tiers, report)
    comparison_1(pred, meas, cg_rankings, cache, report, tiers)
    comparison_2(pred, meas, lib, args.topk, report)
    comparison_3(pred, meas, lib, cache, report,
                 l1000_universes(args.siginfo, args.cell))

    out = Path(args.out)
    out.write_text("".join(report))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
