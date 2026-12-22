"""Literature evidence retrieval and citation verification.

This is the agent layer's real job (see docs/method.md, "The agent layer"). The design
problem it has to solve: an LLM will write a plausible lung-cancer mechanism for
essentially any molecule, so a well-written rationale is not evidence that the
hit is good. Two things fix that.

1. **The agent may not cite from memory.** It cites only identifiers returned by
   a search it actually ran, and every citation is re-fetched and checked here
   before the rationale is shown to anyone. Unverifiable citations are stripped
   and counted, and that count is a reported number.

2. **The agent is scored against decoys.** See ``scripts/05_evidence.py``. If it
   cannot separate real hits from matched decoys, its prose proves nothing and
   the README should say so.

Corpus: Europe PMC REST (keyless, covers PubMed + preprints + full text) and
Open Targets GraphQL (keyless, gives a numeric target-disease association to put
beside the prose). ClinicalTrials.gov is deliberately NOT queried here -- trial
status is held out as the validation signal and must never promote a hit.

Status of the two APIs, because they are not equally proven. The Europe PMC
paths have since been exercised for real: both agent arms ran all 54 panel
drugs through search, verification and assessment -- 108 assessments, zero
fabricated citations, and the one failure mode seen was Europe PMC returning
nothing for three drugs on a first pass, which is handled and reported rather
than hidden. The Open Targets call is optional (it adds a numeric
target-disease score beside the prose, and `target_assoc` is simply empty
without it) and is the less exercised of the two; run
``scripts/05_evidence.py --smoke`` once before relying on that part.

Rate limit: Europe PMC allows 10 requests per second and needs no key. This
module issues one query at a time behind an LLM call, so it is far under that,
but a parallel version of the agent would need a limiter.
"""

from __future__ import annotations

import re
import json
import time
from collections.abc import Sequence
from pathlib import Path
from dataclasses import asdict, dataclass, field

import requests

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
PUBMED = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
# NCBI asks automated clients to identify themselves with a tool name and a
# contact address. The tool name is given; the contact is NOT, because the only
# address available here belongs to the person running this and their identity
# does not go into an outbound request. Without a contact NCBI may throttle
# harder, which is the right trade.
NCBI_TOOL = "cellgemma-luad-screen"
OPENTARGETS = "https://api.platform.opentargets.org/api/v4/graphql"
LUAD_EFO = "EFO_0000571"  # lung adenocarcinoma

LUNG_TERMS = re.compile(
    r"\b(lung|pulmonary|NSCLC|LUAD|adenocarcinoma|bronch\w+)\b", re.I
)

# A generic client name: do not put the user's identity in an outbound header.
HEADERS = {"User-Agent": "cellgemma-luad-screen/0.1"}


@dataclass
class Citation:
    pmid: str | None
    pmcid: str | None
    title: str
    year: str
    journal: str
    abstract: str = ""
    verified: bool = False
    reason: str = ""
    # Why this citation passed verification: "drug" if the paper names the
    # compound, or "target:SYMBOL" if it names only the compound's target. The
    # two are NOT the same kind of evidence -- EGFR biology in lung
    # adenocarcinoma is on topic for erlotinib's mechanism without being
    # evidence about erlotinib -- so the distinction is carried into the
    # dossier rather than honoured only inside the verifier.
    basis: str = ""
    # Which index this record came from: "europepmc" or "pubmed". The two
    # cover overlapping but not identical literature, so a run served by the
    # fallback is NOT a clean comparison against one served by Europe PMC, and
    # that can only be said if each citation remembers where it came from.
    # Absent on records cached before the fallback existed.
    source: str = ""

    @property
    def url(self) -> str:
        if self.pmid:
            return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"
        return f"https://europepmc.org/article/PMC/{self.pmcid}"


@dataclass
class Evidence:
    drug: str
    citations: list[Citation] = field(default_factory=list)
    target_assoc: dict[str, float] = field(default_factory=dict)
    n_dropped: int = 0

    @property
    def verified_citations(self) -> list[Citation]:
        return [c for c in self.citations if c.verified]


def first_text(response) -> str:
    """Text of the first TEXT block in an Anthropic response.

    Reasoning models return a thinking block FIRST, so response.content[0].text
    raises AttributeError. This cost a full run: the screen completed, reached
    the evidence step, and died on its first call.
    """
    for block in response.content:
        if getattr(block, "type", None) == "text":
            return block.text
        if getattr(block, "text", None) is not None and \
                getattr(block, "type", None) != "thinking":
            return block.text
    raise ValueError(
        f"no text block in response: stop_reason="
        f"{getattr(response, 'stop_reason', '?')}, block types="
        f"{[getattr(b, 'type', '?') for b in response.content]}")


# Query-level retrieval cache, shared by both arms so neither is handed a
# cheaper search than the other. Deliberately keyed on the QUERY and not on the
# drug: caching at drug level would serve the graph arm its round-1 result on
# every later round and quietly turn the loop into a single pass.
_QCACHE: dict[str, list[dict]] = {}
_QCACHE_PATH: Path | None = None


def enable_query_cache(path: str | Path) -> int:
    """Point the cache at a file and load it. Returns how many queries it holds."""
    global _QCACHE, _QCACHE_PATH
    _QCACHE_PATH = Path(path)
    # Create the directory here, not at first write. The default path is under
    # data/, which is gitignored and therefore absent in a fresh clone, so the
    # first SUCCESSFUL search would fail while storing its result -- turning a
    # working retrieval into a per-candidate error, which is the opposite of
    # what a cache is for.
    _QCACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if _QCACHE_PATH.exists():
        _QCACHE = json.loads(_QCACHE_PATH.read_text())
    return len(_QCACHE)


def _qkey(query: str, page_size: int) -> str:
    return f"{page_size}:{query}"


def _cache_store(query: str, page_size: int, cites: list[Citation]) -> None:
    if _QCACHE_PATH is None:
        return
    _QCACHE[_qkey(query, page_size)] = [asdict(c) for c in cites]
    tmp = _QCACHE_PATH.with_suffix(".tmp")        # atomic: a half-written cache
    tmp.write_text(json.dumps(_QCACHE))           # file is worse than none
    tmp.replace(_QCACHE_PATH)


def _cache_load(query: str, page_size: int) -> list[Citation] | None:
    hit = _QCACHE.get(_qkey(query, page_size))
    if hit is None:
        return None
    return [Citation(**rec) for rec in hit]


class RetrievalFailed(RuntimeError):
    """Europe PMC could not be reached, as distinct from having nothing to say.

    THE DISTINCTION IS THE WHOLE POINT. Returning [] on a transport failure
    makes an outage indistinguishable from a genuine absence of literature, and
    the agent then reports INSUFFICIENT_EVIDENCE for a drug it never actually
    searched. On a repurposing shortlist that silently buries a real candidate:
    a thin record and an unreachable service produce the identical verdict.
    Europe PMC returned HTTP 503 during this project on 15 December, so this is
    an observed failure mode and not a hypothetical one.
    """


def search_epmc(query: str, page_size: int = 10, retries: int = 4) -> list[Citation]:
    """Search Europe PMC. Returns parsed citations, never free text.

    Raises RetrievalFailed if the service cannot be reached after `retries`
    attempts. AN EMPTY LIST MEANS EUROPE PMC ANSWERED AND HAD NOTHING --
    callers must keep the two apart. Retries is 4, not 3: the 503 seen on
    15 December cleared on the fourth attempt.
    """
    cached = _cache_load(query, page_size)
    if cached is not None:
        return cached

    params = {
        "query": query,
        "format": "json",
        "pageSize": page_size,
        "resultType": "core",
    }
    for attempt in range(retries):
        try:
            r = requests.get(
                f"{EPMC}/search", params=params, headers=HEADERS, timeout=30
            )
            r.raise_for_status()
            results = r.json().get("resultList", {}).get("result", [])
            break
        except Exception as e:                      # noqa: BLE001
            if attempt == retries - 1:
                raise RetrievalFailed(
                    f"Europe PMC failed {retries}x for query {query!r}: "
                    f"{type(e).__name__}: {e}"
                ) from e
            time.sleep(2 ** attempt)
    else:
        raise RetrievalFailed(f"Europe PMC exhausted retries for {query!r}")

    cites = [
        Citation(
            pmid=rec.get("pmid"),
            pmcid=rec.get("pmcid"),
            title=rec.get("title", ""),
            year=str(rec.get("pubYear", "")),
            journal=rec.get("journalInfo", {}).get("journal", {}).get("title", ""),
            abstract=rec.get("abstractText", "") or "",
            source="europepmc",
        )
        for rec in results
    ]
    _cache_store(query, page_size, cites)
    return cites


def _pubmed_get(path: str, params: dict, retries: int) -> "requests.Response":
    """One E-utilities call, with the same retry shape as Europe PMC's."""
    params = {**params, "tool": NCBI_TOOL}
    for attempt in range(retries):
        try:
            r = requests.get(f"{PUBMED}/{path}", params=params,
                             headers=HEADERS, timeout=30)
            r.raise_for_status()
            return r
        except Exception as e:                      # noqa: BLE001
            if attempt == retries - 1:
                raise RetrievalFailed(
                    f"PubMed {path} failed {retries}x: {type(e).__name__}: {e}"
                ) from e
            time.sleep(2 ** attempt)
    raise RetrievalFailed(f"PubMed {path} exhausted retries")


def _pubmed_parse(xml_text: str) -> list[Citation]:
    """Parse an efetch PubmedArticleSet. Missing fields become empty strings.

    A record whose abstract is missing is kept with an empty abstract rather
    than dropped, because verify_citation re-fetches by identifier and an
    empty abstract is a visible state rather than a silent absence.
    """
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text)
    out: list[Citation] = []
    for art in root.findall(".//PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID") or None
        title = "".join(art.find(".//ArticleTitle").itertext()) if art.find(
            ".//ArticleTitle") is not None else ""
        journal = art.findtext(".//Journal/Title") or ""
        year = (art.findtext(".//JournalIssue/PubDate/Year")
                or (art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4])
        parts = ["".join(a.itertext()) for a in art.findall(".//Abstract/AbstractText")]
        out.append(Citation(
            pmid=pmid, pmcid=None, title=title.strip(), year=str(year),
            journal=journal, abstract=" ".join(p.strip() for p in parts).strip(),
            source="pubmed",
        ))
    return out


def search_pubmed(query: str, page_size: int = 10, retries: int = 3) -> list[Citation]:
    """Search PubMed through NCBI E-utilities. Same contract as search_epmc.

    THE FALLBACK EXISTS BECAUSE ONE SERVICE IS A SINGLE POINT OF FAILURE.
    Europe PMC returned 503 for hours on 16 December, and a shortlist pass that
    cannot retrieve cannot distinguish an under-studied compound from an
    unreachable index -- the exact confusion this project is built to avoid.

    Raises RetrievalFailed on transport failure. An empty list means PubMed
    answered and had nothing, and the caller must keep the two apart.

    The query goes across unchanged. Both services take the same boolean form
    for the queries this project writes (a quoted drug name, AND, a
    parenthesised OR-list of disease terms), so the comparison is between two
    indexes rather than between two query languages. Field-tagged Europe PMC
    syntax such as EXT_ID: is rewritten below, and anything else exotic would
    simply return nothing, which is reported rather than hidden.
    """
    cached = _cache_load(query, page_size)
    if cached is not None:
        return cached

    term = query
    if term.startswith("EXT_ID:"):
        term = f"{term.split(':', 1)[1]}[uid]"
    elif term.startswith("PMCID:"):
        term = f"{term.split(':', 1)[1]}[pmc]"

    r = _pubmed_get("esearch.fcgi", {"db": "pubmed", "term": term,
                                     "retmax": page_size, "retmode": "json"},
                    retries)
    try:
        ids = r.json().get("esearchresult", {}).get("idlist", [])
    except ValueError as e:
        raise RetrievalFailed(f"PubMed returned unparseable JSON: {e}") from e
    if not ids:
        _cache_store(query, page_size, [])
        return []

    time.sleep(0.34)              # NCBI allows 3 requests a second without a key
    r = _pubmed_get("efetch.fcgi", {"db": "pubmed", "id": ",".join(ids),
                                    "retmode": "xml"}, retries)
    try:
        cites = _pubmed_parse(r.text)
    except Exception as e:                          # noqa: BLE001
        raise RetrievalFailed(
            f"PubMed returned unparseable XML: {type(e).__name__}: {e}") from e
    _cache_store(query, page_size, cites)
    return cites


# Tried in order. PubMed first, measured rather than assumed: on identical
# queries the two indexes return almost disjoint top-eight sets (15.5% of
# identifiers shared), and 88.5% of PubMed's records survive verify_citation
# against 29.9% of Europe PMC's, because Europe PMC searches full text while
# the verifier reads the title and abstract. See scripts/30_index_comparison.py
# and the README. EVERY COMMITTED EVALUATION NUMBER WAS PRODUCED ON EUROPE PMC:
# pass --index europepmc to reproduce them.
BACKENDS: tuple[str, ...] = ("pubmed", "europepmc")

# Which indexes the current run may use. Separate from BACKENDS because the
# choice has to be made by whoever starts the run and not by either service's
# uptime: left on "auto" a pass is PubMed-served until PubMed itself stumbles,
# and whichever queries it stumbles on are answered by Europe PMC instead, so
# one pass draws on two corpora. That is exactly the confound the source field
# exists to prevent. Pin it with set_backends().
_ACTIVE_BACKENDS: tuple[str, ...] = BACKENDS


def set_backends(names: Sequence[str]) -> tuple[str, ...]:
    """Pin the indexes this process may retrieve from. Returns what was set."""
    global _ACTIVE_BACKENDS
    names = tuple(names)
    if not names:
        raise ValueError("at least one retrieval backend is required")
    unknown = [n for n in names if n not in BACKENDS]
    if unknown:
        raise ValueError(f"unknown retrieval backend(s): {unknown}")
    _ACTIVE_BACKENDS = names
    return _ACTIVE_BACKENDS


def active_backends() -> tuple[str, ...]:
    """The indexes this process may retrieve from, in order."""
    return _ACTIVE_BACKENDS


def search_literature(query: str, page_size: int = 10,
                      backends: Sequence[str] | None = None) -> list[Citation]:
    """Search the first backend that answers, and say which one did.

    A backend that ANSWERS wins, even with nothing to report: an empty result
    from a healthy index is a finding about the literature and must not be
    retried against a second index, or two searches of different corpora get
    silently concatenated into one apparent search. Only RetrievalFailed, which
    means the service could not be reached at all, moves on to the next.

    Every citation carries `source`, and the verification rules are identical
    whichever backend produced the record: the only thing that changes is where
    the records came from. That matters for reading the results, because the
    delivered evidence pass was served entirely by Europe PMC and a run served
    by PubMed is a different corpus, not a repeat.
    """
    fns = {"europepmc": "search_epmc", "pubmed": "search_pubmed"}
    failures = []
    # Resolved at call time, so a pin set after import is honoured.
    for name in (tuple(backends) if backends is not None else _ACTIVE_BACKENDS):
        fn = globals().get(fns.get(name, ""))
        if fn is None:
            raise ValueError(f"unknown retrieval backend {name!r}")
        try:
            return fn(query, page_size=page_size)
        except RetrievalFailed as e:
            failures.append(f"{name}: {e}")
    raise RetrievalFailed(
        "every retrieval backend failed for query "
        f"{query!r} -- " + " | ".join(failures))


def target_in_text(text: str, targets: Sequence[str] | None) -> str | None:
    """Return the first target symbol the text actually names, or None.

    Word-boundary and case-aware ON PURPOSE. A plain substring test on a short
    gene symbol is badly wrong: "MET" matches *met*, *method* and *metastasis*,
    and "ACE" matches *surface* and *placebo*. Measured on the replayed
    queries, writing it that way inflated the rescued-citation count by about a
    tenth -- exactly the kind of error that would discredit the whole change.
    Symbols of four characters or fewer are matched case-sensitively, because a
    gene symbol is written in capitals and the English word is not. Symbols of
    two characters or fewer are skipped: nothing can disambiguate them.
    """
    for sym in targets or ():
        sym = sym.strip()
        if len(sym) <= 2:
            continue
        flags = 0 if len(sym) <= 4 else re.I
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])",
                     text, flags):
            return sym
    return None


def verify_citation(c: Citation, drug: str,
                    targets: Sequence[str] | None = None) -> Citation:
    """Deterministic check that a citation says what the agent claims it says.

    Requires that the record exists AND that its title or abstract mentions the
    drug -- or, when `targets` is supplied, one of the drug's curated target
    symbols -- AND a lung/NSCLC term. This does not confirm the mechanism is
    real; it confirms the paper is on topic, which is enough to stop fabricated
    and irrelevant references from reaching the output.

    `targets` DEFAULTS TO NONE, which is the behaviour every committed result
    was produced with. Supplying targets widens what passes: rounds 2 and 3 of
    the graph are told to search the target or pathway rather than the drug
    name, so without targets the verifier rejects most of what the planner was
    sent to find (measured: round 2 kept 8 of its records, and 52 with targets
    supplied). The cost is that a target-level paper is weaker evidence about
    the compound, which is why `Citation.basis` records which test it passed.
    """
    if not (c.pmid or c.pmcid):
        c.reason = "no identifier"
        return c

    text = f"{c.title} {c.abstract}"
    if not text.strip():
        ident = f"EXT_ID:{c.pmid}" if c.pmid else f"PMCID:{c.pmcid}"
        found = search_literature(ident, page_size=1)
        if not found:
            c.reason = "identifier not found in the literature index"
            return c
        c.title = c.title or found[0].title
        c.abstract = found[0].abstract
        text = f"{c.title} {c.abstract}"

    mentions_lung = bool(LUNG_TERMS.search(text))
    names_drug = drug.lower() in text.lower()
    hit = None if names_drug else target_in_text(text, targets)

    if not (names_drug or hit):
        c.reason = ("does not mention the drug" if not targets
                    else "does not mention the drug or its target")
    elif not mentions_lung:
        c.reason = "not about lung/NSCLC biology"
    else:
        c.verified = True
        c.basis = "drug" if names_drug else f"target:{hit}"
    return c


def open_targets_association(target_symbol: str, efo: str = LUAD_EFO) -> float | None:
    """Numeric target-disease association score, 0-1. A prior the prose cannot fake."""
    query = """
    query($t: String!, $e: String!) {
      target(ensemblId: $t) { associatedDiseases(efoIds: [$e]) { rows { score } } }
    }"""
    try:
        r = requests.post(
            OPENTARGETS,
            json={"query": query, "variables": {"t": target_symbol, "e": efo}},
            headers=HEADERS,
            timeout=30,
        )
        r.raise_for_status()
        rows = (
            r.json()["data"]["target"]["associatedDiseases"]["rows"]
        )
        return float(rows[0]["score"]) if rows else 0.0
    except Exception:
        return None


def gather(drug: str, targets: list[str] | None = None) -> Evidence:
    """Collect and verify evidence for one compound. No LLM involved yet."""
    ev = Evidence(drug=drug)
    queries = [
        f'"{drug}" AND ("lung adenocarcinoma" OR NSCLC OR "lung cancer")',
        f'"{drug}" AND (mechanism OR target OR pathway)',
    ]
    seen: set[str] = set()
    for q in queries:
        for c in search_literature(q):
            key = c.pmid or c.pmcid or c.title
            if key in seen:
                continue
            seen.add(key)
            ev.citations.append(
                verify_citation(c, drug, targets[0] if targets else None)
            )

    ev.n_dropped = sum(1 for c in ev.citations if not c.verified)
    for t in targets or []:
        score = open_targets_association(t)
        if score is not None:
            ev.target_assoc[t] = score
    return ev


def evidence_prompt(ev: Evidence) -> str:
    """Build the Chair's prompt. The agent sees ONLY verified citations.

    It is instructed to answer 'insufficient evidence' when the retrieved set
    does not support a mechanism -- that option has to exist, or the agent will
    always find something to say.
    """
    if not ev.verified_citations:
        cites = "(no citations passed verification)"
    else:
        # A target-level paper is marked as one. Without this the model sees a
        # paper about EGFR biology and a paper about erlotinib as the same kind
        # of source, and will write "erlotinib does X [3]" from a citation that
        # never mentions erlotinib. The label is shown to the model for the
        # same reason it is shown to a reader.
        cites = "\n".join(
            f"[{i}] {c.title} ({c.journal}, {c.year}) {c.url}"
            + (f"\n    NOTE: this paper does NOT mention {ev.drug}. It was kept "
               f"because it is about the target {c.basis.split(':', 1)[1]} in "
               f"lung biology. It is evidence about the TARGET, not about the "
               f"drug -- do not write a claim about {ev.drug} from it alone."
               if c.basis.startswith("target:") else "")
            + f"\n    {c.abstract[:600]}"
            for i, c in enumerate(ev.verified_citations, 1)
        )
    assoc = (
        "\n".join(f"  {t}: Open Targets LUAD association = {s:.3f}"
                  for t, s in ev.target_assoc.items())
        or "  (none retrieved)"
    )
    return f"""You are assessing whether a drug has a plausible mechanistic link to lung adenocarcinoma biology.

Drug: {ev.drug}

Target-disease association scores:
{assoc}

Retrieved literature (these are the ONLY sources you may cite; refer to them by
their bracket number):
{cites}

Answer in this exact form:

VERDICT: one of STRONG / PLAUSIBLE / WEAK / INSUFFICIENT_EVIDENCE
MECHANISM: two sentences at most, each claim followed by its [n] citation.
CAVEAT: the strongest reason this could be wrong.

Rules:
- Cite only the bracket numbers above. Do not cite anything from memory.
- If the retrieved sources do not support a mechanism, answer
  INSUFFICIENT_EVIDENCE. This is a correct and expected answer; a confident
  paragraph about a drug with no real link is a failure, not a success.
- A source marked as not mentioning the drug is evidence about the target only.
  It can support a claim about the target's role in lung adenocarcinoma; it
  cannot by itself support a claim about what this drug does.
"""
