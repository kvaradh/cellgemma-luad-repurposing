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
import gzip
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

XENA = "https://gdc-hub.s3.us-east-1.amazonaws.com/download/"
FILES = {
    "counts": "TCGA-LUAD.htseq_counts.tsv.gz",
    "pheno": "TCGA-LUAD.GDC_phenotype.tsv.gz",
    "snv": "TCGA-LUAD.mutect2_snv.tsv.gz",
}
DRIVERS = ["EGFR", "KRAS", "ALK"]


def fetch(name: str, cache: Path) -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / FILES[name]
    if dest.exists():
        print(f"  cached {dest.name}")
        return dest
    url = XENA + FILES[name]
    print(f"  downloading {FILES[name]} ...")
    try:
        urllib.request.urlretrieve(url, dest)
    except Exception as e:
        sys.exit(f"download failed: {url}\n{e}\n"
                 "Check the URL at https://xenabrowser.net/datapages/")
    return dest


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


def differential(counts: pd.DataFrame, tumour: list[str], normal: list[str]
                 ) -> pd.Series:
    """Tumour vs normal log fold change.

    Xena htseq_counts are log2(count+1). pydeseq2 wants raw counts, so undo the
    transform when it is available; otherwise fall back to a mean difference,
    which is adequate for a RANKED signature even though it has no p-values.
    """
    sub = counts[tumour + normal]
    try:
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats

        raw = (2 ** sub - 1).round().clip(lower=0).astype(int)
        meta = pd.DataFrame(
            {"condition": ["tumour"] * len(tumour) + ["normal"] * len(normal)},
            index=sub.columns,
        )
        dds = DeseqDataSet(counts=raw.T, metadata=meta, design="~condition",
                           refit_cooks=True, quiet=True)
        dds.deseq2()
        st = DeseqStats(dds, contrast=["condition", "tumour", "normal"], quiet=True)
        st.summary()
        return st.results_df["log2FoldChange"].dropna()
    except ImportError:
        print("  pydeseq2 not installed -- falling back to a mean difference.\n"
              "  Fine for a ranked signature; no p-values.")
        return (sub[tumour].mean(axis=1) - sub[normal].mean(axis=1)).dropna()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/tcga")
    ap.add_argument("--out-dir", default="data/signatures")
    ap.add_argument("--gene-map", help="tsv/csv mapping ensembl id -> hgnc symbol")
    ap.add_argument("--by-genotype", action="store_true",
                    help="also emit EGFR / KRAS / ALK / wild-type signatures")
    ap.add_argument("--min-samples", type=int, default=10)
    args = ap.parse_args()

    cache = Path(args.cache)
    counts = pd.read_csv(fetch("counts", cache), sep="\t", index_col=0)
    pheno = pd.read_csv(fetch("pheno", cache), sep="\t", index_col=0, low_memory=False)
    counts.index = ensembl_to_symbol(counts.index, Path(args.gene_map) if args.gene_map else None)
    counts = counts[~counts.index.duplicated(keep="first")]

    col = next((c for c in pheno.columns if "sample_type" in c.lower()), None)
    if col is None:
        sys.exit(f"no sample_type column in phenotype file; saw {list(pheno.columns)[:12]}")
    st = pheno[col].astype(str)
    tumour = [s for s in counts.columns if s in st.index and "Tumor" in st[s]]
    normal = [s for s in counts.columns if s in st.index and "Normal" in st[s]]
    print(f"\n{len(tumour)} tumour, {len(normal)} normal samples")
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
    write(differential(counts, tumour, normal), "luad_all")

    if args.by_genotype:
        snv = pd.read_csv(fetch("snv", cache), sep="\t", low_memory=False)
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
            write(differential(counts, grp, normal), f"luad_{d.lower()}_mut")

        wt = [s for s in tumour if s not in assigned]
        if len(wt) >= args.min_samples:
            print(f"\ndriver-wild-type signature ({len(wt)} samples) ...")
            write(differential(counts, wt, normal), "luad_wt")

    print("\nPass the target signature FIRST to 04_score.py, then the rest as\n"
          "the selectivity panel. Without a panel the ranking is led by generic\n"
          "cytotoxics and is not interpretable.")


if __name__ == "__main__":
    main()
