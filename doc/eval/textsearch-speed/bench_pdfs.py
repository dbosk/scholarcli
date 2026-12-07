"""Time reading and hashing PDFs against opening them with PDFium (#521).

For every `*.pdf` under DIR (recursively), times `file_sha256` (read and
hash the whole file) and `pdf_file_problem` (open with PDFium and count
the pages, as `usable_cached_pdf` does), each file once per round, and
prints the median per file of ROUNDS rounds (default 5) and the hashing
cost per megabyte.  The first round warms the page cache, so the
figures are for files already in memory, not for a cold disk.

Usage: bench_pdfs.py DIR [ROUNDS]

Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch dirs, as
for make_session.py; it only reads DIR.  textsearch.nw's figures used
the PDF manuals of a Linux system: a copy of every `*.pdf` under
/usr/share/doc in a scratch directory.
"""
import os
import sys

if not (os.environ.get("SCHOLAR_CACHE_DIR") and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first: this script must not touch the real "
             "cache and sessions.")

import statistics
import time
from pathlib import Path

from scholar.pdf import file_sha256, pdf_file_problem

directory = Path(sys.argv[1])
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 5
pdfs = sorted(path for path in directory.rglob("*.pdf") if path.is_file())
if not pdfs:
    sys.exit(f"No PDF under {directory}")
megabytes = sum(path.stat().st_size for path in pdfs) / 2**20


def per_file_ms(step):
    for path in pdfs:  # warm the page cache
        step(path)
    times = []
    for _ in range(rounds):
        start = time.perf_counter()
        for path in pdfs:
            step(path)
        times.append((time.perf_counter() - start) / len(pdfs))
    return statistics.median(times) * 1000


hash_ms = per_file_ms(file_sha256)
open_ms = per_file_ms(pdf_file_problem)
unreadable = sum(1 for path in pdfs if pdf_file_problem(path))
print(f"{len(pdfs)} PDFs, {megabytes / len(pdfs):.2f} MB on average"
      f" ({unreadable} that PDFium cannot use); median of {rounds} rounds")
print(f"  read and hash      {hash_ms:7.2f} ms per PDF, "
      f"{hash_ms * len(pdfs) / megabytes:.2f} ms per MB")
print(f"  PDFium open, pages {open_ms:7.2f} ms per PDF")
