"""Time what a label completion would cost on a large synthetic session.

Run from a checkout (PYTHONPATH=src) with SCHOLAR_DATA_DIR and
SCHOLAR_CACHE_DIR set to scratch directories; it saves a session "large".
Argument: number of decisions (default 5000).
"""
import json
import sys
import time
from datetime import datetime

from scholar.scholar import Paper
from scholar.review import (
    DecisionStatus, ReviewDecision, ReviewSession, load_session_argument,
    resolve_session_argument, save_session,
)

n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
themes = [f"theme-{i}" for i in range(30)]
motivations = [f"motivation-{i}" for i in range(20)]
decisions = []
for i in range(n):
    status = [DecisionStatus.KEPT, DecisionStatus.DISCARDED,
              DecisionStatus.PENDING][i % 3]
    tags = []
    if status == DecisionStatus.KEPT:
        tags = ["supports-claim", themes[i % 30], themes[(i * 7) % 30]]
    elif status == DecisionStatus.DISCARDED:
        tags = ["off-topic-false-hit", motivations[i % 20]]
    decisions.append(ReviewDecision(
        paper=Paper(title=f"Invented paper number {i} on a subject",
                    authors=[f"Author {i}", f"Other {i}"],
                    doi=f"10.5555/large-{i}", year=2000 + i % 25,
                    abstract="An invented abstract. " * 60),
        provider="openalex", status=status, tags=tags))
session = ReviewSession(query="q", providers=["openalex"],
                        timestamp=datetime(2026, 12, 7), name="large",
                        decisions=decisions)
session.label_meanings = {t: f"Meaning of {t}." for t in themes}
path = save_session(session)
print(f"{n} decisions, file {path.stat().st_size / 1e6:.1f} MB")

start = time.perf_counter()
load_session_argument("large")
print(f"load_session_argument: {time.perf_counter() - start:.3f} s")

start = time.perf_counter()
data = json.loads(resolve_session_argument("large").read_text())
labels = {}
for d in data["decisions"]:
    for t in d.get("tags") or []:
        labels.setdefault(t, d.get("status"))
meanings = data.get("label_meanings") or {}
print(f"json read only: {time.perf_counter() - start:.3f} s, "
      f"{len(labels)} labels")
