"""Print the audit rows and caption of one session file as JSON (#678).

Usage: python dump.py COPY_OF_SESSION_FILE > out.json

Pass a copy of the session, since the file given is read.

Run it once with the base checkout's `src` and once with the branch's on
PYTHONPATH, with SCHOLAR_DATA_DIR and SCHOLAR_CACHE_DIR set to scratch
directories (measure.sh does all of that), then compare the two outputs
with compare.py.  The session file is read, never saved.

Two exports are dumped: "plain", without --theme, and "themes", with
every tag of a kept decision that is neither a category nor one of
Scholar's notes named as a theme (an emulation of --theme: a real
export names the review's own themes, which only the review knows).
"""
import json
import sys
from pathlib import Path

from scholar.review import (
    AUDIT_CATEGORIES, AUDIT_STRINGS, DecisionStatus, build_audit_table_latex,
    collect_audit_rows, read_session_file,
)

session = read_session_file(Path(sys.argv[1]), record_baseline=False)
notes = AUDIT_STRINGS["en"]["notes"]
themes = {
    tag: tag for decision in session.decisions
    if decision.status == DecisionStatus.KEPT
    for tag in decision.tags
    if tag not in AUDIT_CATEGORIES and tag not in notes
    and tag != "bears-on-claim"
}
out = {}
for mode, names in (("plain", {}), ("themes", themes)):
    rows = collect_audit_rows(session, theme_names=names,
                              strings=AUDIT_STRINGS["en"])
    lines = build_audit_table_latex(session, label="x", theme_names=names)
    out[mode] = {
        "rows": {
            "|".join(row.work or ("", row.title)): [
                row.status.value, row.reason, row.order, row.criterion,
                row.excluded,
            ]
            for row in rows
        },
        "caption": " ".join(line for line in lines if "caption" in line),
    }
json.dump(out, sys.stdout)
