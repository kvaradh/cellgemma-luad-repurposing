#!/usr/bin/env python3
"""Build LUAD disease signatures from TCGA, optionally stratified by driver genotype.

Output: one CSV per signature, `gene,lfc`, consumed by 04_score.py.

Why genotype stratification matters (plan section 2): it gives a control that
cytotoxicity cannot fake. Osimertinib should reverse the EGFR-mutant signature
and NOT the KRAS-mutant one; sotorasib the reverse. A compound that merely kills
cells scores the same against both.

This is CPU work and runs on cached nothing -- it does not touch the screen, so
it can be built and rebuilt while the GPU job runs.

Data via UCSC Xena's GDC hub, which serves TCGA as plain TSVs:
  TCGA-LUAD.htseq_counts.tsv.gz    log2(count+1) per gene per sample
  TCGA-LUAD.GDC_phenotype.tsv.gz   sample type (tumour / normal)
  TCGA-LUAD.mutect2_snv.tsv.gz     somatic mutations, for the genotype split

NOTE: the URLs below could not be checked from the machine this was written on.
If a download 404s, browse https://xenabrowser.net/datapages/ and update XENA.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

# Xena renamed its GDC datasets when GDC moved from HTSeq to STAR counts, and
# the old keys now 403. Candidates are tried in order; the first that answers
# wins. If all fail, pass local paths with --counts / --pheno / --snv instead:
# the download is incidental, the pipeline only needs the tables.
# The gdc-hub S3 objects 403 because they need a SIGNED request -- it is not a
# permissions or network problem. Xena's own host issues a 302 to a presigned
# URL, so these work as long as redirects are followed.
CANDIDATES = {
    "counts": [
        "https://tcga.xenahubs.net/download/TCGA.LUAD.sampleMap/HiSeqV2.gz",
        "https://gdc.xenahubs.net/download/TCGA-LUAD.star_counts.tsv.gz",
    ],
    "pheno": [
        "https://tcga.xenahubs.net/download/TCGA.LUAD.sampleMap/LUAD_clinicalMatrix",
        "https://gdc.xenahubs.net/download/TCGA-LUAD.GDC_phenotype.tsv.gz",
    ],
    "snv": [
        "https://tcga.xenahubs.net/download/TCGA.LUAD.sampleMap/mutation_curated_broad.gz",
        "https://gdc.xenahubs.net/download/TCGA-LUAD.mutect2_snv.tsv.gz",
    ],
}

DRIVERS = ["EGFR", "KRAS", "ALK"]


def fetch(name: str, cache: Path, override: str | None = None) -> Path:
    """Local path wins; otherwise try each candidate URL in order."""
    if override:
        p = Path(override)
        if not p.exists():
            sys.exit(f"--{name} given but {p} does not exist")
        print(f"  using local {p}")
        return p

    cache.mkdir(parents=True, exist_ok=True)
    for url in CANDIDATES[name]:
        dest = cache / url.rsplit("/", 1)[-1]
        if dest.exists():
            print(f"  cached {dest.name}")
            return dest
        print(f"  trying {url.rsplit('/', 1)[-1]} ...")
        try:
            # Must follow redirects: Xena 302s to a presigned S3 URL.
            req = urllib.request.Request(
                url, headers={"User-Agent": "cellgemma-luad-screen/0.1"})
            with urllib.request.urlopen(req, timeout=300) as r, dest.open("wb") as fh:
                shutil.copyfileobj(r, fh)
            print(f"  got {dest.name}")
            return dest
        except Exception as e:
            print(f"    {type(e).__name__}: {e}")
            dest.unlink(missing_ok=True)

    sys.exit(
        f"\nEvery source for '{name}' failed.\n\n"
        "This step needs ordinary internet; run it on the cluster LOGIN node,\n"
        "or download the tables anywhere and pass them with --counts / --pheno\n"
        "/ --snv. The pipeline does not care where they came from -- it needs\n"
        "a counts matrix, a sample-type column, and (for --by-genotype) a\n"
        "mutation table.\n\n"
        "Current dataset names are listed at https://xenabrowser.net/datapages/\n"
        "(search TCGA-LUAD). The GDC API at api.gdc.cancer.gov is the most\n"
        "robust alternative if Xena has renamed things again.\n\n"
        "Any gene,lfc table works as a signature: if TCGA is unreachable, a\n"
        "published LUAD tumour-vs-normal DE table can be dropped straight into\n"
        "data/signatures/ and 04_score.py will consume it.")


def ensembl_to_symbol(idx: pd.Index, mapping: Path | None) -> pd.Index:
    """Xena ships Ensembl IDs; CellGemma's vocabulary is HGNC symbols."""
    if mapping is None:
        print("WARNING: no --gene-map given. Rows stay as Ensembl IDs and will\n"
              "         NOT match CellGemma's gene vocabulary, so every\n"
              "         connectivity score will be zero. Supply a mapping.")
        return idx
    m = pd.read_csv(mapping, sep=None, engine="python")
    cols = {c.lower(): c for c in m.columns}
    ens = cols.get("ensembl") or cols.get("id") or m.columns[0]
    sym = cols.get("symbol") or cols.get("gene") or m.columns[1]
    lut = dict(zip(m[ens].astype(str).str.split(".").str[0], m[sym].astype(str)))
    return pd.Index([lut.get(str(i).split(".")[0], str(i)) for i in idx])


def is_already_normalised(counts: pd.DataFrame) -> bool:
    """True for a log2(RSEM+1)-style matrix, False for raw integer counts.

    Decided from the data rather than a flag, so the right path is taken
    whichever source answered.
    """
    sample = counts.iloc[:, : min(20, counts.shape[1])].to_numpy(dtype=float)
    looks_log = float(np.nanmax(sample)) < 40.0
    non_integer = bool(np.any(np.abs(sample - np.round(sample)) > 1e-6))
    return looks_log or non_integer


def differential(counts: pd.DataFrame, tumour: list[str], normal: list[str],
                 paired: bool = False) -> pd.Series:
    """Tumour vs normal log fold change.

    DO NOT "FIX" THIS BY ALWAYS CALLING pydeseq2.
    ---------------------------------------------
    The working Xena route serves HiSeqV2, which is **log2(RSEM+1) indexed by
    gene symbol** -- not HTSeq counts by Ensembl ID. Recovering "counts" with
    2**x - 1 does not produce counts: RSEM output is already normalised and
    non-integer, so a negative-binomial dispersion model would be fitted on a
    fiction and its p-values would be meaningless.

    For an already-normalised log2 matrix the mean difference between groups
    *is* the log fold change, which is all a ranked signature needs. pydeseq2
    is used only when the input really is raw counts.
    """
    sub = counts[tumour + normal]

    if is_already_normalised(sub):
        print("  input is already log2-normalised (RSEM-style): using the mean\n"
              "  difference, which IS the log fold change. pydeseq2 skipped by\n"
              "  design -- see the docstring before changing this.")
        if paired:
            pairs = [(t, n) for t, n in zip(tumour, normal)]
            print(f"  paired design over {len(pairs)} matched samples")
            return pd.concat([sub[t] - sub[n] for t, n in pairs],
                             axis=1).mean(axis=1).dropna()
        return (sub[tumour].mean(axis=1) - sub[normal].mean(axis=1)).dropna()

    try:
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats

        raw = sub.round().clip(lower=0).astype(int)
        meta = pd.DataFrame(
            {"condition": ["tumour"] * len(tumour) + ["normal"] * len(normal)},
            index=sub.columns)
        dds = DeseqDataSet(counts=raw.T, metadata=meta, design="~condition",
                           refit_cooks=True, quiet=True)
        dds.deseq2()
        st = DeseqStats(dds, contrast=["condition", "tumour", "normal"], quiet=True)
        st.summary()
        return st.results_df["log2FoldChange"].dropna()
    except ImportError:
        print("  pydeseq2 not installed -- mean difference instead. Fine for a\n"
              "  ranked signature; no p-values.")
        return (sub[tumour].mean(axis=1) - sub[normal].mean(axis=1)).dropna()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/tcga")
    ap.add_argument("--out-dir", default="data/signatures")
    ap.add_argument("--gene-map", help="tsv/csv mapping ensembl id -> hgnc symbol")
    ap.add_argument("--by-genotype", action="store_true",
                    help="also emit EGFR / KRAS / ALK / wild-type signatures")
    ap.add_argument("--min-samples", type=int, default=10)
    ap.add_argument("--counts", help="local counts table, skips the download")
    ap.add_argument("--pheno", help="local phenotype table")
    ap.add_argument("--snv", help="local mutation table")
    ap.add_argument("--paired", action="store_true",
                    help="use only patients with BOTH tumour and adjacent "
                         "normal (~60 in LUAD). Removes between-patient "
                         "variation; the stronger design.")
    ap.add_argument("--cohort-prefix", default="luad",
                    help="prefix for every output file, so a five-cohort panel "
                         "does not need renaming afterwards")
    ap.add_argument("--primary-only", action="store_true",
                    help="exclude recurrent (-02) tumour samples")
    args = ap.parse_args()

    cache = Path(args.cache)
    counts = pd.read_csv(fetch("counts", cache, args.counts), sep="\t", index_col=0)
    pheno = pd.read_csv(fetch("pheno", cache, args.pheno), sep="\t",
                        index_col=0, low_memory=False)
    if counts.index.astype(str).str.startswith("ENSG").mean() > 0.5:
        counts.index = ensembl_to_symbol(
            counts.index, Path(args.gene_map) if args.gene_map else None)
    else:
        print("  index is already gene symbols; no mapping needed")
    counts = counts[~counts.index.duplicated(keep="first")]

    col = next((c for c in pheno.columns if "sample_type" in c.lower()), None)
    if col is None:
        sys.exit(f"no sample_type column in phenotype file; saw {list(pheno.columns)[:12]}")
    st = pheno[col].astype(str)
    tumour = [c for c in counts.columns if c in st.index and "Tumor" in st[c]]
    normal = [c for c in counts.columns if c in st.index and "Normal" in st[c]]

    # TCGA barcode: TCGA-XX-XXXX-01 primary, -02 recurrent, -11 solid normal.
    # A "Tumor" substring test picks up recurrent tumours alongside primary.
    # Flagged rather than dropped -- it is a handful of samples and removing
    # them silently would be a worse surprise than reporting them.
    recurrent = [c for c in tumour if c.split("-")[3:4] == ["02"]]
    if recurrent:
        print(f"  NOTE: {len(recurrent)} of {len(tumour)} tumour samples are "
              f"RECURRENT, not primary: {recurrent[:4]}{' ...' if len(recurrent) > 4 else ''}")
        print("  Kept, and stated in the writeup. Pass --primary-only to exclude.")
        if args.primary_only:
            tumour = [c for c in tumour if c not in recurrent]
            print(f"  --primary-only: dropped, {len(tumour)} tumours remain")

    print(f"\n{len(tumour)} tumour, {len(normal)} normal samples")

    if args.paired:
        # 60-odd patients have both tumour and adjacent normal. Pairing removes
        # between-patient variation and is the stronger design.
        pid = lambda c: "-".join(c.split("-")[:3])  # noqa: E731
        t_by, n_by = {pid(c): c for c in tumour}, {pid(c): c for c in normal}
        both = sorted(set(t_by) & set(n_by))
        if len(both) < args.min_samples:
            sys.exit(f"only {len(both)} patients have both -- too few to pair")
        tumour = [t_by[p] for p in both]
        normal = [n_by[p] for p in both]
        print(f"  --paired: {len(both)} patients with both tumour and adjacent "
              f"normal; between-patient variation removed")

    if len(normal) < args.min_samples:
        sys.exit(f"only {len(normal)} normals -- too few for a stable signature")

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    def write(lfc: pd.Series, name: str) -> None:
        df = pd.DataFrame({"gene": lfc.index, "lfc": lfc.values})
        df = df[df["gene"].astype(str).str.len() > 0]
        path = out / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"  wrote {path} ({len(df)} genes)")

    print("\nall-tumour signature ...")
    write(differential(counts, tumour, normal, args.paired),
          f"{args.cohort_prefix}_all" + ("_paired" if args.paired else ""))

    if args.by_genotype:
        snv = pd.read_csv(fetch("snv", cache, args.snv), sep="\t", low_memory=False)
        sample_col = next(c for c in snv.columns if "sample" in c.lower())
        gene_col = next(c for c in snv.columns if c.lower() in ("gene", "hugo_symbol"))

        mutated = {
            d: set(snv.loc[snv[gene_col] == d, sample_col].astype(str))
            for d in DRIVERS
        }
        assigned: set[str] = set()
        for d in DRIVERS:
            grp = [s for s in tumour if s in mutated[d]]
            assigned.update(grp)
            if len(grp) < args.min_samples:
                print(f"  skipping {d}: only {len(grp)} samples")
                continue
            print(f"\n{d}-mutant signature ({len(grp)} samples) ...")
            write(differential(counts, grp, normal, args.paired),
                  f"{args.cohort_prefix}_{d.lower()}_mut")

        wt = [s for s in tumour if s not in assigned]
        if len(wt) >= args.min_samples:
            print(f"\ndriver-wild-type signature ({len(wt)} samples) ...")
            write(differential(counts, wt, normal, args.paired),
                  f"{args.cohort_prefix}_wt")

    print("\nPass the target signature FIRST to 04_score.py, then the rest as\n"
          "the selectivity panel. Without a panel the ranking is led by generic\n"
          "cytotoxics and is not interpretable.")


if __name__ == "__main__":
    main()
