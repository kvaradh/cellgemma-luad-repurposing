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
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cellgemma_screen.l1000 import (  # noqa: E402
    CLUE_BASE, LEVEL5_CP, L1000Cache, read_geneinfo, read_siginfo,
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


def open_gctx():
    """Open the remote GCTX for metadata, without downloading it."""
    try:
        import fsspec
        import h5py
    except ImportError:
        sys.exit("need h5py and fsspec: pip install h5py fsspec aiohttp")
    fh = fsspec.open(f"{CLUE_BASE}/{LEVEL5_CP}", "rb", block_size=1 << 20).open()
    return h5py.File(fh, "r")


def runs(sorted_rows: list[int], max_gap: int) -> list[tuple[int, int]]:
    """Group row indices into (start, end) spans worth fetching as one request.

    The wanted rows are not evenly spread: CMap builds the matrix plate by
    plate, so one cell line's signatures come in dense blocks. Fetching each row
    on its own costs a round trip per 49 KB, and the round trip dominates.
    Bridging a gap of a few rows reads some rows that are thrown away and is
    still far cheaper than the round trips it saves.
    """
    spans: list[tuple[int, int]] = []
    start = prev = sorted_rows[0]
    for r in sorted_rows[1:]:
        if r - prev <= max_gap:
            prev = r
            continue
        spans.append((start, prev))
        start = prev = r
    spans.append((start, prev))
    return spans


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta-dir", default="data/lincs")
    ap.add_argument("--out", default="data/l1000_a549")
    ap.add_argument("--cell", default="A549")
    ap.add_argument("--time", default="24 h", help='"" for every timepoint')
    ap.add_argument("--all-signatures", action="store_true",
                    help="keep every replicate, not only CMap's exemplar")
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
    if not sigs:
        sys.exit(f"no signatures for cell={args.cell} time={args.time!r}")
    if args.limit:
        sigs = sigs[: args.limit]
    print(f"\n{len(sigs)} signatures, {len({s.cmap_name for s in sigs})} compounds "
          f"in {args.cell}")

    gene_lut = read_geneinfo(meta / "geneinfo_beta.txt")

    h = open_gctx()
    mat = h["0/DATA/0/matrix"]
    # The Level 5 matrix is stored uncompressed and contiguous, one signature
    # per row. Once its byte offset is known, every read is plain arithmetic, so
    # the rows can be fetched with ordinary parallel HTTP range requests instead
    # of through the HDF5 layer -- which serialises them behind one file object
    # and fetches a whole block per 49 KB row.
    base_offset = mat.id.get_offset()
    row_bytes = mat.shape[1] * mat.dtype.itemsize
    if base_offset is None:
        sys.exit("matrix is not contiguous in this build -- fall back to h5py reads")
    col_ids = [b.decode() for b in h["0/META/COL/id"][:]]
    row_ids = [b.decode() for b in h["0/META/ROW/id"][:]]
    genes = [gene_lut.get(r, r) for r in row_ids]

    pos = {sid: i for i, sid in enumerate(col_ids)}
    missing = [s.sig_id for s in sigs if s.sig_id not in pos]
    if missing:
        print(f"  {len(missing)} signatures absent from the matrix, dropped")
        sigs = [s for s in sigs if s.sig_id in pos]

    out = np.empty((len(sigs), len(genes)), dtype=np.float16)
    want: dict[int, list[int]] = {}
    for k, s in enumerate(sigs):
        want.setdefault(pos[s.sig_id], []).append(k)
    spans = runs(sorted(want), args.max_gap)
    span_rows = sum(e - s + 1 for s, e in spans)
    print(f"{len(spans)} range requests covering {span_rows} rows "
          f"({span_rows / len(want):.1f}x read amplification)")

    import threading

    import requests

    url = f"{CLUE_BASE}/{LEVEL5_CP}"
    tls = threading.local()
    t0 = time.time()
    done = [0]
    lock = threading.Lock()

    def pull(span: tuple[int, int]) -> None:
        lo, hi = span
        sess = getattr(tls, "sess", None)
        if sess is None:
            sess = tls.sess = requests.Session()
        start = base_offset + lo * row_bytes
        end = base_offset + (hi + 1) * row_bytes - 1
        for attempt in range(4):
            try:
                r = sess.get(url, headers={"Range": f"bytes={start}-{end}"},
                             timeout=180)
                r.raise_for_status()
                buf = r.content
                if len(buf) != end - start + 1:
                    raise OSError(f"short read {len(buf)} != {end - start + 1}")
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                print(f"    retry {lo}-{hi}: {e}", flush=True)
        block = np.frombuffer(buf, dtype="<f4").reshape(hi - lo + 1, -1)
        for row, ks in ((r, want[r]) for r in range(lo, hi + 1) if r in want):
            for k in ks:
                out[k] = block[row - lo].astype(np.float16)
        with lock:
            done[0] += hi - lo + 1
            d = done[0]
        if d % 500 < (hi - lo + 1):
            el = time.time() - t0
            rate = d / el
            print(f"  {d}/{span_rows} rows  {rate:.0f} row/s  "
                  f"eta {(span_rows - d) / max(rate, 1e-9) / 60:.1f} min",
                  flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(pull, spans))
    print(f"  fetched in {(time.time() - t0) / 60:.1f} min")

    cache = L1000Cache(out, genes, sigs)
    cache.save(args.out)
    mb = out.nbytes / 1e6
    print(f"\nwrote {len(sigs)} x {len(genes)} ({mb:.0f} MB) -> {args.out}")
    print("Dose distribution (the comparison has to state this):")
    from collections import Counter
    for d, n in Counter(s.dose for s in sigs).most_common(6):
        print(f"  {d:<12} {n}")


if __name__ == "__main__":
    main()
