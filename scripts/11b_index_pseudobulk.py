"""Index the pseudobulk table once: which files hold which cell lines.

Three separate searches have now been wasted on this table because its layout
resists guessing. The runs are contiguous but not lexicographic, so a binary
search is invalid; and a line with few contrasts occupies only PART of a file,
so checking each file's first row group misses it entirely. That is why MCF-7
came back "not the first cell line of any file" while being in Tahoe's panel.

Build the index properly, once, and write it to disk so no one searches again.
Reading a file's footer loads the statistics for all 3,987 row groups at once,
so checking every row group costs no extra I/O over checking one -- the cost is
the 1,026 footer reads, which parallelise cleanly since they are network-bound.
"""
import json
from concurrent.futures import ThreadPoolExecutor

import fsspec
import pyarrow.parquet as pq
from huggingface_hub import HfApi

REPO = "tahoebio/Tahoe-100M"
PREFIX = "metadata/pseudobulk_differential_expression/"

api = HfApi()
files = sorted(f for f in api.list_repo_files(REPO, repo_type="dataset")
               if f.startswith(PREFIX) and f.endswith(".parquet"))
fs = fsspec.filesystem("hf")


def cells_in(i_rel):
    i, rel = i_rel
    for attempt in range(3):
        try:
            with fs.open(f"datasets/{REPO}/{rel}", "rb") as fh:
                md = pq.ParquetFile(fh).metadata
                ci = next(j for j in range(md.num_columns)
                          if md.schema.column(j).name == "Cell_ID_Cellosaur")
                return i, sorted({str(md.row_group(g).column(ci).statistics.min)
                                  for g in range(md.num_row_groups)})
        except Exception as e:
            if attempt == 2:
                return i, [f"ERROR:{type(e).__name__}"]
    return i, []


index = {}
done = 0
with ThreadPoolExecutor(max_workers=12) as ex:
    for i, cells in ex.map(cells_in, enumerate(files)):
        index[i] = cells
        done += 1
        if done % 100 == 0:
            print(f"  {done}/{len(files)} files indexed", flush=True)

by_cell = {}
for i, cells in index.items():
    for c in cells:
        by_cell.setdefault(c, []).append(i)

out = "data/pseudobulk_file_index.json"
with open(out, "w") as fh:
    json.dump({"by_file": {str(k): v for k, v in sorted(index.items())},
               "by_cell_line": {k: sorted(v) for k, v in sorted(by_cell.items())}},
              fh, indent=1)

errs = [c for c in by_cell if c.startswith("ERROR")]
print(f"\nindexed {len(files)} files, {len(by_cell) - len(errs)} cell lines")
if errs:
    print(f"  {len(errs)} files failed to read: {errs}")

WANT = {"CVCL_0023": "A549", "CVCL_0031": "MCF-7", "CVCL_0320": "HT-29",
        "CVCL_1495": "NCI-H1792", "CVCL_1517": "NCI-H2030",
        "CVCL_1547": "NCI-H23", "CVCL_1531": "NCI-H2122"}
print(f"\n{'line':<12}{'accession':<13}{'files':<28}{'n files'}")
print("-" * 62)
for cid, name in WANT.items():
    f = by_cell.get(cid)
    if not f:
        print(f"{name:<12}{cid:<13}{'NOT IN THIS TABLE':<28}0")
    else:
        rng = f"{f[0]}-{f[-1]}" if len(f) > 1 else str(f[0])
        print(f"{name:<12}{cid:<13}{rng:<28}{len(f)}")
print(f"\nwrote {out}")
