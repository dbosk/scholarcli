"""Profile `scholar sessions grep` on the synthetic session (#521).

Usage: profile_grep.py OUT.prof ARGS...   (ARGS after `sessions grep`)
Prints wall time and call counts of the expensive functions to stderr.
Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set as for
make_session.py, and PYTHONPATH naming the version of scholar to profile.
"""
import os
import sys

if not (os.environ.get("SCHOLAR_CACHE_DIR") and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first: this script must not touch the real "
             "cache and sessions.")

import cProfile
import pstats
import time

from scholar.cli import app

out = sys.argv[1]
args = ["sessions", "grep", *sys.argv[2:]]
profiler = cProfile.Profile()
start = time.perf_counter()
profiler.enable()
try:
    app(args, standalone_mode=False)
except SystemExit:
    pass
except Exception as error:  # click's exit codes
    print(repr(error), file=sys.stderr)
profiler.disable()
wall = time.perf_counter() - start
profiler.dump_stats(out)
stats = pstats.Stats(out)
names = ("pdf_file_problem", "file_sha256", "remembered_sha256",
         "import_record_of", "normalise", "judge_full_text",
         "cached_pdf_for", "pdf_description", "read_text", "text_tokens",
         "load_session", "open_session_argument", "spans", "squashed",
         "may_contain", "tokens", "title_in_text", "content_characters",
         "record_passages", "grep_record", "cached_full_text", "read_bytes",
         "openssl_sha256", "file_digest", "term_ends_at", "term_candidates")
counts = {}
for (file, line, func), (cc, nc, tt, ct, callers) in stats.stats.items():
    if func in names:
        key = func
        prev = counts.get(key, (0, 0.0))
        counts[key] = (prev[0] + nc, prev[1] + ct)
print(f"wall {wall:.1f} s", file=sys.stderr)
for key, (n, ct) in sorted(counts.items(), key=lambda kv: -kv[1][1]):
    print(f"  {key:24} {n:8} calls {ct:8.2f} s cumulative", file=sys.stderr)
