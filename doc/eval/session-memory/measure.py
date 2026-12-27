"""Time and peak memory of a load and a save of a large invented session.

Run from a checkout (PYTHONPATH=src) on Linux, with SCHOLAR_DATA_DIR and
SCHOLAR_CACHE_DIR set to scratch directories:

    measure.py make N [--emoji]   saves the session "syn" of N decisions
    measure.py run                loads it, saves it unchanged and saves it
                                  with one decision changed
    measure.py add                loads it, then adds a search with 2,000 new
                                  papers to its file, as an agent of `scholar
                                  mcp` does while the session is in memory
    measure.py again              loads it, loads it twice more while the first
                                  is held, the second time after a change in
                                  each paper, and saves the last (#958)
    measure.py held               what Python's objects take (tracemalloc)
                                  while one reading is held and another is
                                  made, dropped, made again and saved (#958)

`run`, `add` and `again` print, for each step, its time, the highest resident memory of the
process during the step (VmHWM, reset before it), that memory's growth
since the start in multiples of the file's size, and the memory held after
it. To compare two versions, run both on the same data directory.
"""
import gc
import os
import random
import sys
import time
from datetime import datetime

import scholar.review as review
from scholar.scholar import Paper

WORDS_IN_ABSTRACT = 185


def make(n, emoji):
    rnd = random.Random(1)
    letters = "abcdefghijklmnoprstuvwy"
    words = ["".join(rnd.choices(letters, k=rnd.randint(3, 11)))
             for _ in range(4000)]

    def text(k):
        return " ".join(rnd.choices(words, k=k))

    session = review.ReviewSession(
        query="q", providers=["openalex"], name="syn",
        timestamp=datetime(2026, 12, 22), research_context=text(200))
    session.search_records = [
        review.SearchRecord(text(12), "openalex", None, 1000, hits=1000)
        for _ in range(20)]
    statuses = [review.DecisionStatus.KEPT, review.DecisionStatus.DISCARDED,
                review.DecisionStatus.PENDING]
    for k in range(n):
        abstract = text(WORDS_IN_ABSTRACT)
        if emoji and k == n // 2:
            abstract += " \U0001f9ee"
        decision = review.ReviewDecision(
            paper=Paper(
                title=text(10).capitalize(), year=2000 + k % 26,
                authors=[text(2).title() for _ in range(4)],
                doi=f"10.5555/syn-{k}", abstract=abstract, venue=text(5),
                url=f"https://example.org/{k}", sources=["openalex"]),
            provider="openalex", status=statuses[k % 3],
            tags=["theme"] if k % 3 < 2 else [])
        for j in range(5):
            decision.record_link(session.search_records[(k + j) % 20].key)
        session.decisions.append(decision)
    path = review.save_session(session)
    print(path, f"{path.stat().st_size / 2**20:.1f} MB")


def status(field):
    with open("/proc/self/status") as lines:
        return next(int(line.split()[1]) / 1024
                    for line in lines if line.startswith(field))


def run(add=False, again=False):
    path = review._get_sessions_dir() / "syn.json"
    size = os.path.getsize(path) / 2**20
    start = status("VmRSS")
    print(f"file {size:.1f} MB, process {start:.0f} MB before the load")

    def step(name, action):
        with open("/proc/self/clear_refs", "w") as refs:
            refs.write("5")  # resets VmHWM
        began = time.time()
        result = action()
        took = time.time() - began
        peak = status("VmHWM")
        print(f"{name:28}{took:6.1f} s  peak {peak:5.0f} MB "
              f"({(peak - start) / size:4.1f} x file)  "
              f"held {status('VmRSS'):5.0f} MB")
        return result

    session = step("load", lambda: review.load_session("syn"))
    if add:
        from scholar.scholar import SearchResult
        from scholar.searching import save_search
        found = SearchResult(
            query="added", provider="openalex", timestamp="t", limit=0,
            papers=[Paper(title=f"Added {n}", authors=["A"], year=2026,
                          doi=f"10.5555/added-{n}", abstract="word " * 185,
                          sources=["openalex"]) for n in range(2_000)])
        before = status("VmRSS")
        print(f"held before the search: {before:.0f} MB")
        saved = step("add a search",
                     lambda: save_search([found], "added", "syn"))
        print(f"it takes {(status('VmHWM') - before) / size:.1f} x file more; "
              f"{len(saved.new)} new")
        return
    if again:
        other = step("load again", lambda: review.load_session("syn"))
        for decision in other.decisions:
            decision.paper.oa_status = "gold"
        last = step("load after changes", lambda: review.load_session("syn"))
        del other
        step("save the last", lambda: review.save_session(last))
        return
    step("save, nothing changed", lambda: review.save_session(session))
    session.decisions[7].status = review.DecisionStatus.KEPT
    session.decisions[7].tags = ["changed"]
    step("save, one decision changed", lambda: review.save_session(session))


def held():
    import tracemalloc

    def say(what):
        gc.collect()
        print(f"{what:28}"
              f"{tracemalloc.get_traced_memory()[0] / 2**20:5.0f} MB")

    tracemalloc.start()
    first = review.load_session("syn")
    say("one reading")
    other = review.load_session("syn")
    say("two readings")
    del other
    say("the second dropped")
    other = review.load_session("syn")
    review.save_session(other)
    say("a third made and saved")
    del other
    say("the third dropped")
    assert first.decisions


if sys.argv[1] == "held":
    held()
elif sys.argv[1] == "make":
    make(int(sys.argv[2]), "--emoji" in sys.argv)
else:
    run(add=sys.argv[1] == "add", again=sys.argv[1] == "again")
