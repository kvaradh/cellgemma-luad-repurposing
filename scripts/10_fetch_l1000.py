#!/usr/bin/env python3
"""Pull measured L1000 Level 5 signatures for one cell line. CPU, network only.

The full Level 5 compound matrix is 35.5 GB, which is more than the project
needs and more than most scratch quotas want. It is stored uncompressed and
contiguous inside the GCTX, one signature per row, so an HTTP range request can
read exactly one signature (~49 KB) without downloading the file. This script
does that for the signatures a single cell line actually has, and writes a
float16 cache of a few hundred MB.

    python scripts/10_fetch_l1000.py --meta-dir data/lincs --cell A549

Run the metadata step first (it is three small files plus siginfo, ~100 MB):

    python scripts/10_fetch_l1000.py --meta-only --meta-dir data/lincs

Both steps need outbound HTTPS to s3.amazonaws.com and no GPU, so they belong
on a login node.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.l1000 import (  # noqa: E402
    CLUE_BASE, L1000Cache, RemoteLevel5, read_geneinfo, read_siginfo,
)

META_FILES = [
    "geneinfo_beta.txt",
    "compoundinfo_beta.txt",
    "cellinfo_beta.txt",
    "siginfo_beta.txt",
]


def fetch_meta(dest: Path) -> None:
    import requests

    dest.mkdir(parents=True, exist_ok=True)
    for name in META_FILES:
        out = dest / name
        if out.exists() and out.stat().st_size > 0:
            print(f"  cached {name}")
            continue
        url = f"{CLUE_BASE}/{name}"
        print(f"  downloading {name} ...", flush=True)
        with requests.get(url, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(out, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
        print(f"    {out.stat().st_size / 1e6:.0f} MB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta-dir", default="data/lincs")
    ap.add_argument("--out", default="data/l1000_a549")
    ap.add_argument("--cell", default="A549")
    ap.add_argument("--time", default="24 h", help='"" for every timepoint')
    ap.add_argument("--all-signatures", action="store_true",
                    help="keep every replicate, not only CMap's exemplar")
    ap.add_argument("--compounds", help="file of compound names, one per line; "
                                        "restricts the pull to those")
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--max-gap", type=int, default=64,
                    help="bridge gaps of up to this many rows into one range "
                         "request; higher reads more waste but costs fewer "
                         "round trips")
    ap.add_argument("--limit", type=int, help="first N signatures, for a smoke test")
    ap.add_argument("--meta-only", action="store_true")
    args = ap.parse_args()

    meta = Path(args.meta_dir)
    print("metadata:")
    fetch_meta(meta)
    if args.meta_only:
        return

    sigs = read_siginfo(
        meta / "siginfo_beta.txt",
        cell=args.cell,
        time=args.time or None,
        exemplar_only=not args.all_signatures,
    )
    if args.compounds:
        want = {ln.strip().lower()
                for ln in Path(args.compounds).read_text().splitlines() if ln.strip()}
        before = len(sigs)
        sigs = [s for s in sigs if s.cmap_name.lower() in want]
        print(f"  {len(sigs)} of {before} signatures match the "
              f"{len(want)} requested compounds")
    if not sigs:
        sys.exit(f"no signatures for cell={args.cell} time={args.time!r}")
    if args.limit:
        sigs = sigs[: args.limit]
    print(f"\n{len(sigs)} signatures, {len({s.cmap_name for s in sigs})} compounds "
          f"in {args.cell}")

    gene_lut = read_geneinfo(meta / "geneinfo_beta.txt")
    remote = RemoteLevel5(workers=args.workers, max_gap=args.max_gap)
    genes = [gene_lut.get(r, r) for r in remote.row_ids]

    missing = [s.sig_id for s in sigs if s.sig_id not in remote.sig_index]
    if missing:
        print(f"  {len(missing)} signatures absent from the matrix, dropped")
        sigs = [s for s in sigs if s.sig_id in remote.sig_index]

    matrix = remote.read([s.sig_id for s in sigs])

    cache = L1000Cache(matrix, genes, sigs)
    cache.save(args.out)
    print(f"\nwrote {len(sigs)} x {len(genes)} "
          f"({matrix.nbytes / 1e6:.0f} MB) -> {args.out}")
    print("Dose distribution (the comparison has to state this):")
    from collections import Counter
    for d, n in Counter(s.dose for s in sigs).most_common(6):
        print(f"  {d:<12} {n}")


if __name__ == "__main__":
    main()
