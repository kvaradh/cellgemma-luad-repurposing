#!/usr/bin/env python3
"""Render the explainer figures into docs/.

  docs/reversal_concept.svg   what a successful reversal looks like
  docs/agent_architecture.svg the LangGraph evidence agent
  docs/pipeline_overview.svg   the whole approach on one line

Both are written as plain SVG so the repo needs no plotting dependency and the
figures render inline on GitHub.

    python scripts/make_concept_figures.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

# Diverging pair: blue <-> red, neutral gray midpoint.
UP, DOWN, NEUTRAL = "#ec4647", "#257de0", "#efefef"
S1, S2 = "#257de0", "#f47230"
INK, MUTED, GRID, LINE = "#191919", "#666666", "#e6e6e6", "#c9c9c9"
FONT = 'system-ui,-apple-system,Segoe UI,sans-serif'

# One shared gene pattern; the drug panel is its exact mirror.
PATTERN = [0.95, 0.72, 0.88, 0.55, -0.80, -0.62, -0.92, -0.45]


def bars(x0: int, y0: int, w: int, h: int, vals: list[float], flip: bool) -> list[str]:
    """Diverging bars about a mid baseline. flip negates every value."""
    n, mid = len(vals), y0 + h / 2
    bw, gap = w / n * 0.62, w / n
    out = [f'<line x1="{x0 - 6}" y1="{mid}" x2="{x0 + w + 6}" y2="{mid}" '
           f'stroke="{LINE}" stroke-width="1.5"/>']
    for i, v in enumerate(vals):
        val = -v if flip else v
        bx = x0 + i * gap + (gap - bw) / 2
        bh = abs(val) * (h / 2 - 6)
        by = mid - bh if val > 0 else mid
        col = UP if val > 0 else DOWN
        out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" '
                   f'height="{max(bh, 2):.1f}" rx="3" fill="{col}"/>')
    return out


def reversal_concept() -> None:
    W, H = 880, 350
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="24" y="34" font-size="17" font-weight="600" fill="{INK}">'
         'What a repurposing candidate looks like</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">'
         'The disease shifts gene expression away from healthy. A candidate drug is '
         'predicted to shift it back.</text>']

    PW, PH, PY = 310, 150, 100
    for x0, title, sub, flip in [
        (40, "Lung tumour: wrong gene pattern",
         "TCGA-LUAD tumour vs normal lung", False),
        (W - 40 - PW, "A drug that pushes them back",
         "CellGemma's predicted effect in A549", True),
    ]:
        p += [f'<text x="{x0}" y="{PY - 26}" font-size="13.5" font-weight="600" '
              f'fill="{INK}">{title}</text>',
              f'<text x="{x0}" y="{PY - 9}" font-size="11.5" fill="{MUTED}">{sub}</text>']
        p += bars(x0, PY, PW, PH, PATTERN, flip)

    # Mirror arrow between the panels.
    ax0, ax1, ay = 40 + PW + 24, W - 40 - PW - 24, PY + PH / 2
    p += [f'<defs><marker id="a" markerWidth="9" markerHeight="7" refX="8" refY="3.5" '
          f'orient="auto"><path d="M0,0 L9,3.5 L0,7 z" fill="{MUTED}"/></marker></defs>',
          f'<text x="{(ax0 + ax1) / 2}" y="{ay - 26}" font-size="12" text-anchor="middle" '
          f'fill="{MUTED}">look for</text>',
          f'<text x="{(ax0 + ax1) / 2}" y="{ay - 8}" font-size="13" font-weight="600" '
          f'text-anchor="middle" fill="{INK}">the mirror image</text>',
          f'<line x1="{ax0 + 6}" y1="{ay + 6}" x2="{ax1 - 10}" y2="{ay + 6}" '
          f'stroke="{MUTED}" stroke-width="2" marker-end="url(#a)"/>']

    ly = PY + PH + 34
    for i, (lab, col) in enumerate([("Too high", UP), ("Too low", DOWN)]):
        lx = 40 + i * 110
        p += [f'<rect x="{lx}" y="{ly - 10}" width="11" height="11" rx="2.5" fill="{col}"/>',
              f'<text x="{lx + 17}" y="{ly}" font-size="12.5" fill="{MUTED}">{lab}</text>']

    p += [f'<text x="40" y="{ly + 30}" font-size="12.5" fill="{MUTED}">'
          'The better the mirror, the higher the connectivity score. No mechanism is '
          'assumed; this is pattern matching.</text>',
          f'<text x="40" y="{ly + 49}" font-size="11.5" fill="{MUTED}">'
          'Illustrative pattern, not measured data.</text>', '</svg>']
    (DOCS / "reversal_concept.svg").write_text("\n".join(p))
    print("wrote docs/reversal_concept.svg")


def agent_architecture() -> None:
    W, H = 900, 470
    NODES = [
        ("plan_query", "choose the next\nsearch query", True, 0),
        ("retrieve", "PubMed or\nEurope PMC\n(--index)", False, 1),
        ("verify", "re-fetch, check\ndrug + disease", False, 2),
        ("assess", "verdict from\nverified sources", True, 3),
        ("critique", "are claims backed\nby their citations?", True, 4),
        ("chair", "final cited\nrationale", False, 5),
    ]
    BW, BH, GAP, X0, Y0 = 124, 78, 20, 32, 150
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="24" y="34" font-size="17" font-weight="600" fill="{INK}">'
         'Evidence agent (LangGraph)</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">'
         'The loop is over retrieval, the one part of the problem that cannot be '
         'precomputed.</text>',
         f'<defs><marker id="ar" markerWidth="8" markerHeight="6" refX="7" refY="3" '
         f'orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="{LINE}"/></marker></defs>']

    for i, (lab, col) in enumerate([("LLM: judgment", S2),
                                    ("Deterministic: tools and checks", S1)]):
        lx = 24 + i * 180
        p += [f'<rect x="{lx}" y="72" width="11" height="11" rx="2.5" fill="{col}"/>',
              f'<text x="{lx + 17}" y="82" font-size="12.5" fill="{MUTED}">{lab}</text>']

    for name, sub, is_llm, i in NODES:
        x = X0 + i * (BW + GAP)
        col = S2 if is_llm else S1
        p += [f'<rect x="{x}" y="{Y0}" width="{BW}" height="{BH}" rx="7" '
              f'fill="#ffffff" stroke="{col}" stroke-width="2"/>',
              f'<rect x="{x}" y="{Y0}" width="{BW}" height="4" rx="2" fill="{col}"/>',
              f'<text x="{x + BW / 2}" y="{Y0 + 27}" font-size="13" font-weight="600" '
              f'text-anchor="middle" fill="{INK}">{name}</text>']
        for j, line in enumerate(sub.split("\n")):
            p.append(f'<text x="{x + BW / 2}" y="{Y0 + 45 + j * 14}" font-size="10.5" '
                     f'text-anchor="middle" fill="{MUTED}">{line}</text>')
        if i < len(NODES) - 1:
            p.append(f'<line x1="{x + BW + 2}" y1="{Y0 + BH / 2}" x2="{x + BW + GAP - 4}" '
                     f'y2="{Y0 + BH / 2}" stroke="{LINE}" stroke-width="2" '
                     f'marker-end="url(#ar)"/>')

    # Retry edge: critique -> plan_query.
    cx = X0 + 4 * (BW + GAP) + BW / 2
    px = X0 + BW / 2
    by = Y0 + BH + 42
    p += [f'<path d="M{cx},{Y0 + BH} L{cx},{by} L{px},{by} L{px},{Y0 + BH}" fill="none" '
          f'stroke="{LINE}" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#ar)"/>',
          f'<text x="{(cx + px) / 2}" y="{by + 17}" font-size="12" text-anchor="middle" '
          f'fill="{MUTED}">evidence thin or a claim unsupported → search differently '
          '(bounded at 3 rounds)</text>']

    ty = by + 56
    p += [f'<text x="32" y="{ty}" font-size="13.5" font-weight="600" fill="{INK}">'
          'Why a graph and not a for-loop</text>',
          f'<text x="32" y="{ty + 22}" font-size="12.5" fill="{MUTED}">'
          'Every CellGemma prediction is precomputed, so looping over the screen would save '
          'nothing. The query space is not</text>',
          f'<text x="32" y="{ty + 40}" font-size="12.5" fill="{MUTED}">'
          'enumerable, so choosing the next search given the last result is real adaptive '
          'sampling. That is the only loop here.</text>',
          f'<text x="32" y="{ty + 66}" font-size="12.5" fill="{MUTED}">'
          'Measured against decoys and a single-pass baseline: see the agent '
          'evaluation section of docs/method.md.</text>', '</svg>']
    (DOCS / "agent_architecture.svg").write_text("\n".join(p))
    print("wrote docs/agent_architecture.svg")


def _wrap(text: str, max_chars: int) -> list[str]:
    """Greedy wrap. max_chars is calibrated against the box width, not guessed
    per string, so editing the copy below cannot silently overflow the box."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def pipeline_overview() -> None:
    """The one figure the writeup leads with: the whole approach on one line,
    with the validation arms that license each claim underneath."""
    W = 1020
    X0, BW, GAP, BY, BH = 34, 142, 20, 164, 112
    STAGE_BODY_LINES = 4

    # (title, body, is_learned_model, is_terminal)
    STAGES = [
        # Each body must wrap to at most STAGE_BODY_LINES lines at width 21,
        # or it runs out of the box and over the stage number. The assertion
        # below enforces it, because overflow is invisible until the SVG is
        # rendered and nobody renders it before committing. Anything that does
        # not fit lives in the README caption or in the candidate table.
        ("Build prompt",
         "2,201 ChEMBL approved drugs x A549 vehicle cells from Tahoe, "
         "0.5 uM", False, False),
        ("CellGemma e4b",
         "predicts the ranked +/- gene response; 30 draws per compound",
         True, False),
        ("Connectivity",
         "weighted KS vs the TCGA-LUAD signature; one input of four, "
         "not the order", False, False),
        ("Diversified set",
         "round-robin over mechanism classes, best of each",
         False, False),
        ("Evidence agent",
         "LangGraph loop over PubMed or Europe PMC; citations re-checked",
         True, False),
        ("Candidates",
         "a mechanism-diverse panel, each with a cited rationale and "
         "stated confounders", False, True),
    ]

    # (kind, title, body, accent). Two baselines the method has to beat and
    # two controls that say whether the prediction means anything.
    CARDS = [
        ("Baseline", "Classical L1000 reversal",
         "The same screen run by looking up measured A549 profiles rather than "
         "predicting them. Made fair, with the configuration fixed in "
         "advance, known LUAD drugs land at a median 38th percentile of "
         "2,564, where chance is the 50th. Of launched drugs, 49% have an "
         "A549 profile and 19% one passing CMap's quality control.", S1),
        ("Baseline", "A predictor that ignores the drug",
         "For each gene, the majority direction across the other compounds, "
         "used for every compound. Five-fold, so nothing is scored against its "
         "own measurement. Over the same 372 drugs it reaches 0.837 where "
         "CellGemma reaches 0.887, the comparison that matters.", S2),
        ("Scope", "What can be measured, and what cannot",
         "The benchmark cannot be split seen against unseen: a measured Tahoe "
         "profile is what puts a compound in the fine-tuning mix. The library "
         "is split by chemistry instead, 1,171 in LINCS, 224 near and 806 "
         "absent, from the library table, which is not committed. 34 of the 36 "
         "candidates carry the unseen tier in full2201/candidates.csv.", S1),
        ("Control", "Is the effect the allele?",
         "Adagrasib binds the G12C cysteine covalently, so it should separate "
         "NCI-H1792 and NCI-H2030 (G12C) from A549 (G12S). Trametinib acts "
         "downstream at MEK and should hit both, which also controls the TP53 "
         "difference.", S1),
    ]

    for _t, _b, _a, _f in STAGES:
        _n = len(_wrap(_b, 21))
        if _n > STAGE_BODY_LINES:
            raise SystemExit(
                f"stage box {_t!r} needs {_n} lines and the box holds "
                f"{STAGE_BODY_LINES}; shorten it or the text runs over the "
                f"stage number: {_b!r}")

    CW, CGAP, CX0 = 480, 22, 34
    CY, CH, CROW = 422, 136, 18
    H = CY + 2 * CH + CROW + 74

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="24" y="36" font-size="18" font-weight="600" fill="{INK}">'
         'Predicting a drug screen instead of running one</text>',
         *[f'<text x="24" y="{59 + k * 19}" font-size="13" fill="{MUTED}">{ln}</text>'
           for k, ln in enumerate(_wrap(
               'Every approved small molecule is asked of CellGemma in silico, '
               'scored for reversing the lung adenocarcinoma signature, then '
               'argued for against the literature.', 118))],
         f'<defs><marker id="pa" markerWidth="8" markerHeight="6" refX="7" refY="3" '
         f'orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="{LINE}"/></marker></defs>']

    for i, (lab, col) in enumerate([("Deterministic arithmetic", S1),
                                    ("Learned model", S2)]):
        lx = 24 + i * 200
        p += [f'<rect x="{lx}" y="104" width="11" height="11" rx="2.5" fill="{col}"/>',
              f'<text x="{lx + 17}" y="114" font-size="12.5" fill="{MUTED}">{lab}</text>']

    for i, (title, body, learned, terminal) in enumerate(STAGES):
        x = X0 + i * (BW + GAP)
        col = S2 if learned else S1
        fill = "#f4f8fd" if terminal else "#ffffff"
        p += [f'<rect x="{x}" y="{BY}" width="{BW}" height="{BH}" rx="7" '
              f'fill="{fill}" stroke="{col}" stroke-width="2"/>',
              f'<rect x="{x}" y="{BY}" width="{BW}" height="4" rx="2" fill="{col}"/>',
              f'<text x="{x + BW / 2}" y="{BY + 28}" font-size="12.5" font-weight="600" '
              f'text-anchor="middle" fill="{INK}">{title}</text>']
        for j, line in enumerate(_wrap(body, 21)):
            p.append(f'<text x="{x + BW / 2}" y="{BY + 48 + j * 14}" font-size="10.5" '
                     f'text-anchor="middle" fill="{MUTED}">{line}</text>')
        p.append(f'<text x="{x + 9}" y="{BY + BH - 9}" font-size="10" '
                 f'font-weight="600" fill="{col}">{i + 1}</text>')
        if i < len(STAGES) - 1:
            p.append(f'<line x1="{x + BW + 2}" y1="{BY + BH / 2}" '
                     f'x2="{x + BW + GAP - 4}" y2="{BY + BH / 2}" stroke="{LINE}" '
                     f'stroke-width="2" marker-end="url(#pa)"/>')

    dy = BY + BH + 34
    note = ('Stage 2 runs on GPU: 66,030 generations for the screen, 80,910 '
            'with the benchmark and genotype arms, ~35 wall-hours on 8 '
            'concurrent GPUs. All 2,201 compounds are done at the depth the '
            'benchmark was validated at, so its error bars apply to the hits '
            'directly. Stages 3 to 5 are CPU-only and re-run freely, and the '
            'signature enters at scoring time, never at prompting time, so one '
            'cache serves any signature.')
    p += [*[f'<text x="{X0}" y="{dy + k * 18}" font-size="12.5" fill="{MUTED}">'
            f'{ln}</text>' for k, ln in enumerate(_wrap(note, 112))],
          f'<line x1="{X0}" y1="{CY - 44}" x2="{W - 34}" y2="{CY - 44}" '
          f'stroke="{GRID}" stroke-width="1.5"/>',
          f'<text x="{X0}" y="{CY - 18}" font-size="14" font-weight="600" fill="{INK}">'
          'What licenses the claim: two baselines, one control, and the limit on what can be checked</text>']

    for i, (kind, title, body, col) in enumerate(CARDS):
        x = CX0 + (i % 2) * (CW + CGAP)
        y = CY + (i // 2) * (CH + CROW)
        p += [f'<rect x="{x}" y="{y}" width="{CW}" height="{CH}" rx="7" '
              f'fill="#ffffff" stroke="{GRID}" stroke-width="1.5"/>',
              f'<rect x="{x}" y="{y}" width="4" height="{CH}" rx="2" fill="{col}"/>',
              f'<text x="{x + 18}" y="{y + 22}" font-size="9.5" font-weight="700" '
              f'letter-spacing="0.8" fill="{col}">{kind.upper()}</text>',
              f'<text x="{x + 18}" y="{y + 42}" font-size="13" font-weight="600" '
              f'fill="{INK}">{title}</text>']
        for j, line in enumerate(_wrap(body, 72)):
            p.append(f'<text x="{x + 18}" y="{y + 62 + j * 17}" font-size="11.5" '
                     f'fill="{MUTED}">{line}</text>')

    foot = ("Counts are computed by the repository, not quoted: the committed "
            "tables in results/ carry every headline number, and "
            "scripts/08_manifest.py reports what the run cache holds.")
    flines = _wrap(foot, 108)
    p += [*[f'<text x="{X0}" y="{H - 38 + k * 17}" font-size="11.5" '
            f'fill="{MUTED}">{ln}</text>' for k, ln in enumerate(flines)], '</svg>']
    (DOCS / "pipeline_overview.svg").write_text("\n".join(p))
    print("wrote docs/pipeline_overview.svg")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    reversal_concept()
    agent_architecture()
    pipeline_overview()
