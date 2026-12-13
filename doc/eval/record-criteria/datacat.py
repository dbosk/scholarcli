"""Count what #678 leaves open: data set records discarded under a category.

Usage: python datacat.py COPY_OF_SESSION_FILE

Pass a copy of the session, since the file given is read.  Run with the
branch's `src` on PYTHONPATH and SCHOLAR_DATA_DIR and SCHOLAR_CACHE_DIR
set to scratch directories.  The file is never saved.  Prints the discards that hold dataset-record and a
category, by category; the audit rows (no --theme) such a copy
represents; and how many of the rows the caption counts as excluded
although judged to bear a dataset-record copy represents.  The copy
that represents a row is found as collect_audit_rows finds it: the first
copy of the lowest audit_copy_rank.
"""
import collections
import sys
from pathlib import Path

from scholar.review import (
    AUDIT_STRINGS, DecisionStatus, audit_category, audit_copy_rank,
    audit_reason, audit_work_key, collect_audit_rows, read_session_file,
)

session = read_session_file(Path(sys.argv[1]), record_baseline=False)
strings = AUDIT_STRINGS["en"]
both = collections.Counter(
    audit_category(d.tags) for d in session.decisions
    if d.status == DecisionStatus.DISCARDED and "dataset-record" in d.tags
    and audit_category(d.tags) is not None
)
print("discards with dataset-record and a category:", sum(both.values()),
      dict(both))
best, rank = {}, {}
for decision in session.decisions:
    key = audit_work_key(decision.paper)
    _, order = audit_reason(decision, theme_names={}, strings=strings)
    copy_rank = audit_copy_rank(decision, order, theme_names={},
                                notes=strings["notes"])
    if key not in rank or copy_rank < rank[key]:
        best[key], rank[key] = decision, copy_rank
rows = collect_audit_rows(session, theme_names={}, strings=strings)
shown = [r for r in rows if "dataset-record" in best[r.work].tags
         and audit_category(best[r.work].tags) is not None]
print("rows such a discard represents:", len(shown), dict(
    collections.Counter(audit_category(best[r.work].tags) for r in shown)))
excluded = [r for r in rows if r.excluded]
print("rows excluded although judged to bear:", len(excluded),
      "of which a dataset-record copy represents:",
      sum(1 for r in excluded if "dataset-record" in best[r.work].tags))
