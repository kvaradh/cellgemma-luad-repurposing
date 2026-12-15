"""The classical baseline: signature reversal over *measured* L1000 profiles.

This module is the control arm of the project. Everything CellGemma does here is
done instead by looking the compound up in a catalogue somebody physically ran
on a plate. If the predictive model cannot beat or usefully extend this, the
project is a reimplementation of 2006.

Data source: CMap / LINCS 2020 beta release (Expanded CMap LINCS Resource,
Level 5 MODZ-consolidated z-scores), served as GCTX from

    https://s3.amazonaws.com/macchiato.clue.io/builds/LINCS2020/

A Level 5 signature is already a differential quantity -- a moderated z-score of
treatment against the plate's population control -- so it plays exactly the role
CellGemma's ranked gene list plays, and both go through the same connectivity
statistic in ``scoring.py``. That shared statistic is the point: any difference
in the hit lists comes from the *source of the expression estimate*, not from
two different scoring conventions.

Three things about this baseline are not negotiable if the comparison is to be
honest, and each is enforced below rather than written in a caption:

1. **Same gene space.** L1000 measures 978 landmark genes and infers the rest.
   CellGemma emits ~2,000 symbols from its own vocabulary. Connectivity is
   computed on the intersection, and the intersection size is reported.
2. **Same signature.** Both arms read the identical ``gene,lfc`` CSV that
   ``04_score.py`` uses. No separate signature for the baseline.
3. **Dose and time are recorded, not matched.** A549 L1000 is overwhelmingly
   10 uM / 24 h; the CellGemma screen runs at 0.5 uM because that is a dose
   Tahoe profiled. These do not match and cannot be made to match. The mismatch
   is a limitation of the comparison and is printed with every result.
"""

from __future__ import annotations

import csv
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CLUE_BASE = "https://s3.amazonaws.com/macchiato.clue.io/builds/LINCS2020"
LEVEL5_CP = "level5/level5_beta_trt_cp_n720216x12328.gctx"

# ---------------------------------------------------------------------------
# metadata


@dataclass(frozen=True)
class SigRecord:
    """One Level 5 signature's metadata."""

    sig_id: str
    pert_id: str
    cmap_name: str
    cell_iname: str
    dose: str
    time: str
    tas: float
    is_exemplar: bool
    qc_pass: bool


def read_siginfo(
    path: str | Path,
    cell: str | None = "A549",
    pert_type: str = "trt_cp",
    time: str | None = "24 h",
    exemplar_only: bool = True,
) -> list[SigRecord]:
    """Filter ``siginfo_beta.txt`` down to the signatures worth pulling.

    ``exemplar_only`` keeps CMap's own per-compound representative signature,
    which is how CLUE intends the catalogue to be queried; dropping it would
    weight well-profiled compounds more heavily purely because they were run
    more often.
    """
    out: list[SigRecord] = []
    with open(path, newline="") as fh:
        for d in csv.DictReader(fh, delimiter="\t"):
            if pert_type and d["pert_type"] != pert_type:
                continue
            if cell and d["cell_iname"] != cell:
                continue
            if time and d["pert_itime"] != time:
                continue
            if exemplar_only and d["is_exemplar_sig"] != "1":
                continue
            try:
                tas = float(d["tas"]) if d["tas"] else float("nan")
            except ValueError:
                tas = float("nan")
            out.append(SigRecord(
                sig_id=d["sig_id"],
                pert_id=d["pert_id"],
                cmap_name=d["cmap_name"],
                cell_iname=d["cell_iname"],
                dose=d["pert_idose"],
                time=d["pert_itime"],
                tas=tas,
                is_exemplar=d["is_exemplar_sig"] == "1",
                qc_pass=d["qc_pass"] == "1",
            ))
    return out


class RemoteLevel5:
    """Random access into the 35.5 GB Level 5 GCTX without downloading it.

    The matrix is stored uncompressed and contiguous, one signature per row, so
    once its byte offset is known every read is arithmetic and can go out as an
    ordinary HTTP range request. Reading through h5py instead works but is ~50x
    slower here: it serialises every read behind one remote file object and
    fetches a whole block per 49 KB row.
    """

    def __init__(self, workers: int = 32, max_gap: int = 64):
        try:
            import fsspec
            import h5py
        except ImportError:  # pragma: no cover - environment problem, not logic
            sys.exit("need h5py and fsspec: pip install h5py fsspec aiohttp")
        self.url = f"{CLUE_BASE}/{LEVEL5_CP}"
        fh = fsspec.open(self.url, "rb", block_size=1 << 20).open()
        h = h5py.File(fh, "r")
        mat = h["0/DATA/0/matrix"]
        self.offset = mat.id.get_offset()
        if self.offset is None:
            sys.exit("matrix is not contiguous in this build of the GCTX")
        self.row_bytes = mat.shape[1] * mat.dtype.itemsize
        self.sig_index = {b.decode(): i for i, b in enumerate(h["0/META/COL/id"][:])}
        self.row_ids = [b.decode() for b in h["0/META/ROW/id"][:]]
        self.workers = workers
        self.max_gap = max_gap

    @staticmethod
    def _spans(sorted_rows: list[int], max_gap: int) -> list[tuple[int, int]]:
        """Group row indices into spans worth fetching as one request.

        The wanted rows are not evenly spread: CMap builds the matrix plate by
        plate, so one cell line's signatures come in dense blocks. A round trip
        per 49 KB row is dominated by latency, and bridging a gap of a few rows
        reads some rows that are thrown away while saving far more in round
        trips than it wastes in bytes.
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

    def read(self, sig_ids: list[str], progress: bool = True) -> np.ndarray:
        """Fetch these signatures, in the order given, as a float16 matrix."""
        import requests

        want: dict[int, list[int]] = {}
        for k, sid in enumerate(sig_ids):
            want.setdefault(self.sig_index[sid], []).append(k)
        spans = self._spans(sorted(want), self.max_gap)
        span_rows = sum(e - s + 1 for s, e in spans)
        if progress:
            print(f"{len(spans)} range requests covering {span_rows} rows "
                  f"({span_rows / len(want):.1f}x read amplification)")

        out = np.empty((len(sig_ids), self.row_bytes // 4), dtype=np.float16)
        tls = threading.local()
        lock = threading.Lock()
        done = [0]
        t0 = time.time()

        def pull(span: tuple[int, int]) -> None:
            lo, hi = span
            sess = getattr(tls, "sess", None)
            if sess is None:
                sess = tls.sess = requests.Session()
            start = self.offset + lo * self.row_bytes
            end = self.offset + (hi + 1) * self.row_bytes - 1
            for attempt in range(4):
                try:
                    r = sess.get(self.url, headers={"Range": f"bytes={start}-{end}"},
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
                    print(f"    retry rows {lo}-{hi}: {e}", flush=True)
            block = np.frombuffer(buf, dtype="<f4").reshape(hi - lo + 1, -1)
            for row in range(lo, hi + 1):
                if row in want:
                    for k in want[row]:
                        out[k] = block[row - lo].astype(np.float16)
            with lock:
                done[0] += hi - lo + 1
                d = done[0]
            if progress and d % 2000 < (hi - lo + 1):
                rate = d / max(time.time() - t0, 1e-9)
                print(f"  {d}/{span_rows} rows  {rate:.0f} row/s", flush=True)

        with ThreadPoolExecutor(max_workers=self.workers) as ex:
            list(ex.map(pull, spans))
        if progress:
            print(f"  fetched {len(sig_ids)} signatures in "
                  f"{time.time() - t0:.1f} s")
        return out


def read_geneinfo(path: str | Path) -> dict[str, str]:
    """gene_id -> HGNC symbol, for mapping GCTX rows into CellGemma's space."""
    lut: dict[str, str] = {}
    with open(path, newline="") as fh:
        for d in csv.DictReader(fh, delimiter="\t"):
            lut[d["gene_id"]] = d["gene_symbol"]
    return lut


# ---------------------------------------------------------------------------
# the signature cache


class L1000Cache:
    """A pulled slice of Level 5, on disk as a float16 matrix plus an index.

    Stored float16 deliberately: these are z-scores in roughly [-10, 10] and the
    statistic that consumes them only uses their *order*, so three decimal
    places of precision are already more than the assay supports, and halving
    the file keeps a whole cell line in memory.
    """

    def __init__(self, matrix: np.ndarray, genes: list[str], sigs: list[SigRecord]):
        if matrix.shape != (len(sigs), len(genes)):
            raise ValueError(
                f"matrix {matrix.shape} does not match {len(sigs)} sigs x {len(genes)} genes"
            )
        self.matrix = matrix
        self.genes = genes
        self.sigs = sigs
        self._by_name: dict[str, list[int]] = {}
        for i, s in enumerate(sigs):
            self._by_name.setdefault(s.cmap_name.lower(), []).append(i)

    # -- persistence --------------------------------------------------------

    def save(self, directory: str | Path) -> None:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "matrix.npy", self.matrix)
        (d / "genes.txt").write_text("\n".join(self.genes))
        with open(d / "sigs.tsv", "w", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["sig_id", "pert_id", "cmap_name", "cell_iname",
                        "dose", "time", "tas", "is_exemplar", "qc_pass"])
            for s in self.sigs:
                w.writerow([s.sig_id, s.pert_id, s.cmap_name, s.cell_iname,
                            s.dose, s.time, s.tas, int(s.is_exemplar),
                            int(s.qc_pass)])

    @classmethod
    def load(cls, directory: str | Path) -> "L1000Cache":
        d = Path(directory)
        if not (d / "matrix.npy").exists():
            raise FileNotFoundError(
                f"no L1000 cache at {d} -- run scripts/10_fetch_l1000.py first"
            )
        matrix = np.load(d / "matrix.npy")
        genes = (d / "genes.txt").read_text().split("\n")
        sigs = []
        with open(d / "sigs.tsv", newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                sigs.append(SigRecord(
                    sig_id=r["sig_id"], pert_id=r["pert_id"],
                    cmap_name=r["cmap_name"], cell_iname=r["cell_iname"],
                    dose=r["dose"], time=r["time"],
                    tas=float(r["tas"]) if r["tas"] not in ("", "nan") else float("nan"),
                    is_exemplar=r["is_exemplar"] == "1",
                    qc_pass=r["qc_pass"] == "1",
                ))
        return cls(matrix, genes, sigs)

    # -- access -------------------------------------------------------------

    @property
    def compounds(self) -> list[str]:
        return sorted({s.cmap_name for s in self.sigs})

    def indices_for(self, name: str) -> list[int]:
        return self._by_name.get(name.lower(), [])

    def ranking(self, index: int, restrict_to: set[str] | None = None) -> list[str]:
        """Signed ranking for one signature: most up-regulated first.

        This is the same layout ``scoring.signed_ranking`` produces for
        CellGemma, so the two arms hand the connectivity statistic objects of
        the same kind. Restricting to a gene set is how the shared gene space of
        point 1 above is enforced -- pass the intersection, not None, whenever
        the result will be compared against a predicted ranking.
        """
        row = self.matrix[index].astype(np.float32)
        if restrict_to is None:
            keep = np.arange(len(self.genes))
        else:
            keep = np.fromiter(
                (i for i, g in enumerate(self.genes) if g in restrict_to),
                dtype=np.int64,
            )
            if keep.size == 0:
                return []
        order = keep[np.argsort(-row[keep], kind="stable")]
        return [self.genes[i] for i in order]
