"""Parse diag.py's answer with scholar's own parser, as scholar would.

Usage: python diag_parse.py WORK_DIR PART_B_SESSION

Reads WORK_DIR/b-gemma/data/review_sessions/PART_B_SESSION.json, the first
line of WORK_DIR/b-gemma/runs.jsonl (the batch) and
WORK_DIR/diag-b-answer.txt.  Rebuilds the vocabulary the batch was
offered (the session without the batch's works) and prints, per paper,
the parsed verdict, tags, problem and dropped tags.  Writes nothing.
Run with the frozen checkout's interpreter (it imports scholar).
"""
import json
import sys
from pathlib import Path
if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__)
from scholar.review import read_session_file
from scholar.notes import get_paper_id
from scholar.llm_review import parse_llm_response, NOTE_TAGS, _collect_available_tags, same_work_keys
from scholar.review import AUDIT_CATEGORIES
import copy
W, SESSION_B = sys.argv[1], sys.argv[2]
s = read_session_file(Path(f"{W}/b-gemma/data/review_sessions/{SESSION_B}.json"), use_registry=False, record_baseline=False)
run = json.loads(open(f"{W}/b-gemma/runs.jsonl").readline())
by = {get_paper_id(d.paper): d for d in s.decisions}
batch = [by[i] for i in run["held_ids"]]
screened = set().union(*(same_work_keys(d.paper) for d in batch))
visible = copy.copy(s); visible.decisions = [d for d in s.decisions if not same_work_keys(d.paper) & screened]
th, mo = _collect_available_tags(visible)
cats = set(AUDIT_CATEGORIES)
allowed = (th | mo | cats) - {t for t in th | mo if t.casefold() in NOTE_TAGS}
out = parse_llm_response(open(f"{W}/diag-b-answer.txt").read(), batch, allowed_tags=allowed, excluded_tags=NOTE_TAGS, category_tags=cats)
for i, d in enumerate(out):
    print(i, d.status, d.tags, "problem:", d.problem or "-", "dropped:", d.dropped_tags)
