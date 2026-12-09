"""Memory and time of adding one entry to a large cache, old and new (#612).

Builds a synthetic cache of ENTRIES answers of 200 papers each (titles,
two authors, a 400-character abstract, a DOI; every paper distinct), as
the pickle file of the old design (`<name>.pkl`, a pickled dict, as its
`save_cache` wrote it) and as the SQLite store of the new one.  Then, in
a fresh process for each design, it does what a process that adds one
answer does: load the cache, add one entry, run the exit save.  It
prints, per design, the peak of Python's allocations (tracemalloc) and
the wall time.  (Resident memory is not reported: Linux keeps a
process's maximum resident size across execve, so a child started by
the builder would report the builder's peak.)  A third process imports the pickle file into a new
store, the new design's one-time migration.

Usage: measure.py OLD_CACHE_PY [ENTRIES]

OLD_CACHE_PY is the old design's cache.py, tangled from cache.nw at the
commit before #612 (de70c6d):
    git show de70c6d:src/scholar/cache.nw > old_cache.nw
    notangle -R'[[cache.py]]' old_cache.nw > old_cache.py
ENTRIES defaults to 500 (about 60 MB of pickle).  Run with
SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch directories: the
script writes its synthetic caches there and nothing else.
"""
import os
import sys

if not (os.environ.get("SCHOLAR_CACHE_DIR")
        and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first: this script must not touch the real "
             "cache.")

import importlib.util
import pickle
import subprocess
import time
import tracemalloc
from pathlib import Path

PAPERS = 200


def synthetic_answer(entry):
    from scholar.scholar import Paper
    return [
        Paper(title=f"Synthetic paper {entry}.{i}",
              authors=["A. Author", "B. Author"], year=2020,
              abstract=f"Abstract {entry}.{i}: " + "x" * 400,
              venue="A venue", doi=f"10.5555/synthetic.{entry}.{i}")
        for i in range(PAPERS)
    ]


def load_old(path):
    spec = importlib.util.spec_from_file_location("old_cache", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(old_cache_py, entries, directory):
    """Write the old pickle file and the new store of one cache."""
    from scholar import cache as new
    old = load_old(old_cache_py)
    old_dir, new_dir = directory / "old", directory / "new"
    old_dir.mkdir(parents=True)
    new_dir.mkdir(parents=True)
    os.environ["SCHOLAR_CACHE_DIR"] = str(new_dir)
    store = new.load_cache("synthetic")
    for entry in range(entries):
        store[(f"query {entry}", PAPERS, "")] = synthetic_answer(entry)
    store.close()
    os.environ["SCHOLAR_CACHE_DIR"] = str(old_dir)
    old.save_cache("synthetic", {
        (f"query {entry}", PAPERS, ""): synthetic_answer(entry)
        for entry in range(entries)
    })


def add_one(design, old_cache_py, directory):
    """In this process: load, add one entry, save; print the costs."""
    os.environ["SCHOLAR_CACHE_DIR"] = str(directory / design)
    if design == "old":
        cache_module = load_old(old_cache_py)
    else:
        from scholar import cache as cache_module
    from scholar.scholar import Paper
    tracemalloc.start()
    started = time.perf_counter()
    cache = cache_module.load_cache("synthetic")
    cache_module.register_cache("synthetic", cache)
    cache[("a new query", 5, "")] = [Paper(title="New", authors=[])]
    cache_module.save_all_caches()
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{design}: peak allocations {peak / 2**10:,.0f} kB, "
          f"{elapsed * 1000:,.0f} ms")


def migrate(directory):
    """In this process: import the old pickle file into a new store."""
    target = directory / "migration"
    target.mkdir()
    (directory / "old" / "synthetic.pkl").rename(target / "synthetic.pkl")
    os.environ["SCHOLAR_CACHE_DIR"] = str(target)
    from scholar import cache as new
    tracemalloc.start()
    started = time.perf_counter()
    cache = new.load_cache("synthetic")
    found = ("query 0", PAPERS, "") in cache
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"migration: found={found}, peak allocations "
          f"{peak / 2**10:,.0f} kB, {elapsed * 1000:,.0f} ms")


if __name__ == "__main__":
    if sys.argv[1] in ("old", "new"):
        add_one(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1] == "migrate":
        migrate(Path(sys.argv[2]))
    else:
        old_cache_py = sys.argv[1]
        entries = int(sys.argv[2]) if len(sys.argv) > 2 else 500
        directory = Path(os.environ["SCHOLAR_CACHE_DIR"]) / "measure"
        build(old_cache_py, entries, directory)
        sizes = {
            "old": (directory / "old" / "synthetic.pkl").stat().st_size,
            "new": (directory / "new" / "synthetic.sqlite").stat().st_size,
        }
        print(f"{entries} entries: pickle {sizes['old'] / 2**20:.1f} MB, "
              f"store {sizes['new'] / 2**20:.1f} MB", flush=True)
        for design in ("old", "new"):
            subprocess.run([sys.executable, __file__, design, old_cache_py,
                            str(directory)], check=True)
        subprocess.run([sys.executable, __file__, "migrate",
                        str(directory)], check=True)
