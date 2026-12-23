"""What a verdict costs in `scholar mcp --decide` (#893), the save apart.

Makes a session of N papers (default 100000) in memory, of which 600 are in
scope and pending, and has one agent decide them through the recorder: the
checks, the journal on the disk, and the batch check over what the agent
recorded so far. Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to
scratch directories; nothing is saved in a session file.

    python decide_cost.py [N]
"""
import os
import statistics
import sys
import time
from datetime import datetime

if not (os.environ.get("SCHOLAR_CACHE_DIR")
        and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first.")

from scholar.mcpserver import SharedSession, VerdictRecorder
from scholar.review import ReviewDecision, ReviewSession
from scholar.scholar import Paper

count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
session = ReviewSession(query="q", providers=["p"], name="cost",
                        timestamp=datetime(2026, 12, 23))
for number in range(count):
    session.decisions.append(ReviewDecision(provider="p", paper=Paper(
        title=f"Study {number} of how novices trace {number * 7919}",
        authors=["A. Author"], year=2020, doi=f"10.5555/s{number}",
        abstract="Novices trace programs by hand. " * 30)))
scope = session.decisions[:600]
recorder = VerdictRecorder(session)
shared = SharedSession(session, scope, recorder=recorder)
seconds = []
for number, decision in enumerate(scope):
    started = time.monotonic()
    text, failed = shared.call("record_decision", {
        "paper": decision.paper.doi, "agent": "one",
        "verdict": "discarded" if number % 3 else "kept",
        "labels": ["off-topic-false-hit" if number % 3 else "supports-claim"],
        "reason": f"Course {number * 31} is about topic {number * 17} and "
                  f"its students read {number % 13} programs.",
        "confidence": (number % 40 + 50) / 100})
    seconds.append(time.monotonic() - started)
    if failed:
        sys.exit(text)
for first in (0, 100, 300, 500):
    part = seconds[first:first + 100]
    print(f"verdicts {first + 1} to {first + 100}: median "
          f"{statistics.median(part):.3f} s, longest {max(part):.3f} s")
journal = recorder.journal
print(f"journal: {journal.size / len(scope):.0f} bytes a verdict")
journal.clear()
journal.close()
shared.close()
