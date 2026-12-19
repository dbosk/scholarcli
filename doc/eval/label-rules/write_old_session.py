"""Write a session as a Scholar from before the kinds of labels saves it.

Usage: SCHOLAR_DATA_DIR=SCRATCH python write_old_session.py

Not run by the tests. It was run on 2026-12-18 (before the refusal
below was added; checked again with it), with the Python
of scholarcli 1.30 (the pipx installation, built from main on
2026-12-17 (version 1.30, before #798's kinds),
whose session files have no `label_kinds`) and SCHOLAR_DATA_DIR and
SCHOLAR_CACHE_DIR pointing at scratch directories; the file it wrote,
SCRATCH/review_sessions/old-rules.json, is
tests/data/sessions/old-rules-scholarcli-1.30.json, which
TestSessionsCheckRules (cli.nw) loads and saves byte for byte. A
second run writes the same file but for the decision ids, which are
drawn anew.

The decisions are those of that test's own session, two meanings
added; they are invented and hold no personal data. It refuses to run
without SCHOLAR_DATA_DIR, since it would otherwise write the session
into the user's real data directory.
"""

import os
import sys
from datetime import datetime

if not os.environ.get("SCHOLAR_DATA_DIR"):
    sys.exit("Set SCHOLAR_DATA_DIR to a scratch directory first: this "
             "script writes a session there.")

from scholar.scholar import Paper  # noqa: E402
from scholar.review import (  # noqa: E402
    DecisionStatus, ReviewDecision, ReviewSession, save_session,
    session_file_path,
)


def decided(n, status, tags):
    return ReviewDecision(
        paper=Paper(title=f"Old {n}", authors=["A"],
                    doi=f"10.5555/rules-{n}"),
        provider="openalex", status=DecisionStatus(status), tags=tags)


session = ReviewSession(
    query="q", providers=["openalex"], timestamp=datetime(2026, 12, 18),
    name="old-rules", decisions=[
        decided(0, "kept", ["adjacent-subtopic"]),
        decided(1, "discarded", ["dataset-record"]),
        decided(2, "discarded", ["ec-pop", "loops"]),
        decided(3, "kept", ["supports-claim", "loops"]),
        decided(4, "discarded", ["supports-claim", "no-fulltext"]),
        decided(5, "pending", []),
    ])
session.label_meanings = {"ec-pop": "Outside the population.",
                          "loops": "Iteration in programs."}
save_session(session)
print(session_file_path(session))
