"""Import of a pickle whose entries share objects (#612, PR #615 review).

Builds an old-design pickle file of ENTRIES entries, each a list of 20
small dictionaries whose abstracts are one and the same string object,
so that pickle writes the string once and refers to it after.  Then, in
a fresh process, the first use of the cache imports the file into its
store.  It prints the pickle's and the store's sizes, the import's peak
of Python's allocations (tracemalloc), and the growth of the process's
peak resident size (VmHWM in /proc/self/status, Linux only).

Usage: shared_strings.py [ENTRIES]   (default 15000, about 6.5 MB)

Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch
directories: the script writes its synthetic cache there and nothing
else.
"""
import os
import pickle
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

if not (os.environ.get("SCHOLAR_CACHE_DIR")
        and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first: this script must not touch the real "
             "cache.")

ABSTRACT = "a" * 300  # one object, shared by every entry


def peak_resident_kb():
    with open("/proc/self/status") as status:
        for line in status:
            if line.startswith("VmHWM"):
                return int(line.split()[1])
    return 0


def build(path, entries):
    cache = {
        (f"q{i}", 100, ""): [
            {"title": f"t{i}-{j}", "abstract": ABSTRACT} for j in range(20)
        ]
        for i in range(entries)
    }
    with open(path, "wb") as f:
        pickle.dump(cache, f)


def import_it():
    before = peak_resident_kb()
    tracemalloc.start()
    started = time.perf_counter()
    from scholar.cache import load_cache, store_path
    found = ("q1", 100, "") in load_cache("shared")
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    grown = peak_resident_kb() - before
    size = store_path("shared").stat().st_size
    print(f"import: found={found}, peak allocations {peak / 2**20:.1f} MB, "
          f"peak resident grew {grown / 2**10:.0f} MB, {elapsed:.1f} s; "
          f"store {size / 2**20:.1f} MB")


if __name__ == "__main__":
    if sys.argv[1:] == ["import"]:
        import_it()
    else:
        entries = int(sys.argv[1]) if len(sys.argv) > 1 else 15000
        directory = Path(os.environ["SCHOLAR_CACHE_DIR"])
        directory.mkdir(parents=True, exist_ok=True)
        pickled = directory / "shared.pkl"
        build(pickled, entries)
        print(f"{entries} entries: pickle "
              f"{pickled.stat().st_size / 2**20:.1f} MB", flush=True)
        subprocess.run([sys.executable, __file__, "import"], check=True)
