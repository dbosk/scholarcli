"""Time the steps of `sessions grep` on one synthetic full text (#521).

The text is made by make_session.py's generator (seeded): a paper of
twelve pages and a reference list.  The same text is used for every
step, so the figures of textsearch.nw's normalisation, tokens,
passages and remaining costs come from one text.  Each step is run
REPEAT times (default 30) and the median is printed, in milliseconds.

Usage: bench_text.py [REPEAT]

Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch dirs, as
for make_session.py, and PYTHONPATH naming the version of scholar to
time; it reads and writes nothing there and makes no request.  The
first versions of the run scan and of the tokens are kept below, so
both sides are timed by the same version.
"""
import os
import sys

if not (os.environ.get("SCHOLAR_CACHE_DIR") and os.environ.get("SCHOLAR_DATA_DIR")):
    sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
             "directories first: this script must not touch the real "
             "cache and sessions.")

import re
import statistics
import time

import make_session
from scholar import textsearch as ts

REPEAT = int(sys.argv[1]) if len(sys.argv) > 1 else 30

make_session.rng.seed(521)
TITLE = "Large language models in the teaching of programming"
TEXT = make_session.full_text(TITLE, 12, "Opus 4.8")
NORMAL = ts.normalise(TEXT).text


def median_ms(step):
    times = []
    for _ in range(REPEAT):
        start = time.perf_counter()
        step()
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000


# The first version's scan for runs of other characters: one pattern
# that takes the ASCII character before a run itself.
OLD_RUN = re.compile(r"[\x00-\x7f]?[^\x00-\x7f]+")


def new_runs():
    return [(max(run.start() - 1, 0), run.end())
            for run in ts.NON_ASCII_RUN.finditer(TEXT)]


# The first version's tokens: words, gaps and symbols piece by piece.
D = ts.DASHES
OLD_PIECE = re.compile(
    rf"(?P<word>[^\W_]+)"
    rf"|(?P<gap>(?:[\s{D}._/￾]|{ts.LINE_END_NOT_SIGN})+)"
    rf"|(?P<symbol>.)",
    re.DOTALL,
)
OLD_PART = re.compile(r"\d+|\D+")


def old_tokens(text):
    texts, words, starts, ends, gaps = [], [], [], [], []

    def add(token, word, start, gap):
        texts.append(token)
        words.append(word)
        starts.append(start)
        ends.append(start + len(token))
        gaps.append(gap)

    gap = ts.OPEN
    for piece in OLD_PIECE.finditer(text):
        kind = piece.lastgroup
        if kind == "gap":
            gap = ts.gap_kind(piece.group())
            continue
        if kind == "word":
            for part in OLD_PART.finditer(piece.group()):
                add(part.group(), True, piece.start() + part.start(), gap)
                gap = ts.GLUE
        else:
            add(piece.group(), False, piece.start(), gap)
        gap = ts.GLUE
    return texts, words, starts, ends, gaps


tokens = ts.text_tokens(NORMAL)
assert old_tokens(NORMAL) == (tokens.texts, tokens.words, tokens.starts,
                              tokens.ends, tokens.gaps)
MARKS = [(m.start(), m.end(), 1)
         for m in re.finditer(r"\bmodel\b", TEXT, re.IGNORECASE)]


def old_passages():
    for begin, finish, inside in ts.passage_spans(TEXT, MARKS):
        ts.passage_text(TEXT, begin, finish, inside)


def new_passages():
    starts = ts.sentence_starts(TEXT)
    boundaries = set(starts)
    for begin, finish, inside in ts.passage_spans(TEXT, MARKS, 1, starts):
        ts.passage_text(TEXT, begin, finish, inside, boundaries)


def offsets():
    normal = ts.normalise(TEXT)
    return lambda: (normal.__dict__.pop("offsets", None), normal.offsets)


passages = len(ts.passage_spans(TEXT, MARKS))
print(f"text: {len(TEXT)} characters, {len(OLD_RUN.findall(TEXT))} runs "
      f"of other characters, {len(tokens.texts)} tokens, {len(MARKS)} "
      f"times 'model' in {passages} passages; median of {REPEAT} runs")
assert [m.span() for m in OLD_RUN.finditer(TEXT)] == new_runs()
steps = {
    "runs, first version (one pattern)": lambda: OLD_RUN.findall(TEXT),
    "runs, scan and index": new_runs,
    "normalise (no map)": lambda: ts.normalise(TEXT),
    "map of offsets, built on use": offsets(),
    "tokens, first version": lambda: old_tokens(NORMAL),
    "tokens, one pass": lambda: ts.text_tokens(NORMAL),
    "squash for the prefilter": lambda: ts.NOT_A_WORD_CHARACTER.sub("", NORMAL),
    "judge the text": lambda: ts.judge_full_text(TEXT, TITLE),
    "passages, sentences per passage": old_passages,
    "passages, sentences once": new_passages,
}
for name, step in steps.items():
    print(f"  {name:36} {median_ms(step):7.2f} ms")
