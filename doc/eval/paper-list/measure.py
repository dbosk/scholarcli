"""Time what the review TUI's list of papers costs in a session of N records.

Usage: PYTHONPATH=src python doc/eval/paper-list/measure.py [--repeat R]
       [--until PHASE] N ...

Issue #837: until January 2027 the list was one Textual widget per row, all
made anew whenever the list was drawn. This script runs the application
without a terminal (160 by 50) on an invented session of N records and
times, from the key until the list is drawn and nothing is left to do:

  start      the application's start
  back       Escape on a paper's screen
  decision   C on a paper that a machine kept
  limit on   Enter on the pattern "~t loops", which one in ten titles has
  limit off  Enter on "~A"
  sort       t in the dialog of o

With --repeat it does so R times, each in a new application, and prints
the medians; with --until it stops after that phase. It uses only what both lists have, so the same script measures
an old version of scholar's sources given as PYTHONPATH.

The session is invented: one record in twenty is a second copy of a work,
one in four has a machine's decision, one title in thirty is Chinese and one
has brackets; 20 papers have notes. Everything scholar stores goes to a
temporary directory, and every connection is refused.
"""
import argparse
import asyncio
import os
import random
import socket
import statistics
import tempfile
import time
from datetime import datetime

SCRATCH = tempfile.TemporaryDirectory()
for name in ("SCHOLAR_CACHE_DIR", "SCHOLAR_DATA_DIR", "SCHOLAR_CONFIG_DIR",
             "LLM_USER_PATH", "HOME"):
    os.environ[name] = os.path.join(SCRATCH.name, name.lower())
    os.makedirs(os.environ[name])


def refuse(*args, **kwargs):
    raise RuntimeError("this script makes no connection")


socket.socket.connect = socket.getaddrinfo = refuse

from textual.pilot import Pilot  # noqa: E402
from textual.widgets import Input  # noqa: E402

from scholar import tui  # noqa: E402
from scholar.notes import save_note  # noqa: E402
from scholar.review import (  # noqa: E402
    DecisionStatus, ReviewDecision, ReviewSession, ReviewSource,
)
from scholar.scholar import Paper  # noqa: E402

WORDS = ("students novices code reading tracing recursion errors feedback "
         "courses tests teaching examples practice variables").split()
PHASES = ("start", "back", "decision", "limit on", "limit off", "sort")


def invented(count: int) -> ReviewSession:
    """A session of `count` invented records, the same for each `count`."""
    draw = random.Random(837)
    decisions = []
    for number in range(count):
        if number % 20 == 19:
            first = decisions[-1].paper
            paper = Paper(title=first.title, authors=first.authors,
                          year=first.year, venue="Invented")
            provider = "dblp"
        else:
            words = " ".join(draw.choices(WORDS, k=draw.randint(4, 12)))
            title = f"{number:05d} {words}"
            if number % 10 == 3:
                title += " loops"
            if number % 30 == 7:
                title = f"{number:05d} " + "\u5b66\u751f" * 20
            if number % 30 == 11:
                title += " [Column]"
            paper = Paper(
                title=title, year=draw.randint(1990, 2026),
                authors=[f"Ada Author{draw.randint(1, 900)}"
                         for _ in range(draw.randint(1, 5))],
                doi=f"10.5555/list-{number}", abstract=words * 12)
            provider = "openalex"
        machine = number % 4 == 2
        decisions.append(ReviewDecision(
            paper=paper, provider=provider,
            status=DecisionStatus.KEPT if machine
            else DecisionStatus.PENDING,
            source=ReviewSource.LLM_UNREVIEWED if machine
            else ReviewSource.HUMAN,
            llm_confidence=0.8 if machine else None,
            tags=["recursion"] if machine else []))
    return ReviewSession(query="q", providers=["openalex"], name="invented",
                         timestamp=datetime(2027, 1, 1), decisions=decisions,
                         label_kinds={"recursion": "inclusion"})


async def times(session: ReviewSession, until: str) -> dict[str, float]:
    """The seconds of each phase, up to `until`, in one run."""
    app = tui.PaperReviewApp(session, reviewer="nobody")
    took = {}

    async def timed(name, pilot, key, cursor):
        """Press `key` (None for the start) and wait until the list shows
        its rows, its cursor on row `cursor`."""
        since = time.perf_counter() if key else started
        if key:
            await pilot.press(key)
        while True:
            await pilot.pause()
            rows = app.query_one("#paper-list")
            if len(app.screen_stack) == 1 and rows.index == cursor \
                    and len(rows) == len(app.list_rows()):
                break
        await pilot.pause()
        took[name] = time.perf_counter() - since

    async def press(pilot, *keys):
        for key in keys:
            await pilot.press(key)
            await pilot.pause()

    async def limit(pilot, pattern):
        await press(pilot, "l")
        app.screen.query_one(Input).value = pattern

    steps = {
        "start": (lambda pilot: press(pilot), None, 0),
        "back": (lambda pilot: press(pilot, "j", "j", "enter"), "escape", 2),
        "decision": (lambda pilot: press(pilot), "C", 2),
        "limit on": (lambda pilot: limit(pilot, "~t loops"), "enter", 0),
        "limit off": (lambda pilot: limit(pilot, "~A"), "enter", 0),
        "sort": (lambda pilot: press(pilot, "o"), "t", 0),
    }
    started = time.perf_counter()
    async with app.run_test(size=(160, 50)) as pilot:
        for name, (prepare, key, cursor) in steps.items():
            await prepare(pilot)
            await timed(name, pilot, key, cursor)
            if name == until:
                break
    assert "decision" not in took \
        or not session.decisions[2].source.is_unreviewed
    return took


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("counts", type=int, nargs="+", metavar="N")
    parser.add_argument("--repeat", type=int, default=1, metavar="R")
    parser.add_argument("--until", choices=PHASES, default=PHASES[-1])
    options = parser.parse_args()
    phases = PHASES[:PHASES.index(options.until) + 1]
    # Pilot gives up on a screen after 30 seconds; the old list took longer.
    Pilot._wait_for_screen.__defaults__ = (3600.0,)
    print(tui.__file__)
    print("records ", *(f"{name:>9}" for name in phases), "  seconds")
    for count in options.counts:
        for decision in invented(count).decisions[:400:20]:
            save_note(decision.paper, "A note.")
        runs = [asyncio.run(times(invented(count), options.until))
                for _ in range(options.repeat)]
        print(f"{count:8d}", *(
            f"{statistics.median(run[name] for run in runs):9.2f}"
            for name in phases), flush=True)


if __name__ == "__main__":
    main()
