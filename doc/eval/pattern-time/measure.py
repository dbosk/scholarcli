"""Measure how a regular expression that does not end can be stopped (#892).

The figures of textsearch.nw's "An expression that does not end": how `re`
grows, what the `regex` package finds that `re` does not, and what the
process that runs expressions costs.  Reads only the recorded excerpts in
tests/data/textsearch, writes nothing and makes no request.  The `regex`
part is left out where the package is not installed.

Usage (from the repository, with scholar's modules on PYTHONPATH):
    python doc/eval/pattern-time/measure.py
"""
import re
import statistics
import time
import unicodedata
import warnings
from pathlib import Path

from scholar.textsearch import (
    PATTERN_PROCESS,
    PatternStopped,
    PatternTime,
    normalise,
    run_pattern,
)

RECORDED = Path(__file__).parents[3] / "tests" / "data" / "textsearch"
SENTENCE = r"[^.]*\bcode\b[^.]*\."
NAMES = (
    r"\b(?:gpt|claude|gemini|llama|opus|sonnet|qwen|mistral)"
    r"[ -]?\d+(?:\.\d+)?"
)
ORDINARY = [
    r"opus[ _.-]?5(?![._-]?\d)",
    r"d\s*=\s*-?0?\.\d+",
    NAMES,
    r"\w+",
    r"(?:\w+\s+){3}model",
    r"we .{0,80} code",
    SENTENCE,
]
ENDLESS = {
    "(a+)+$": "a" * 40 + "!",
    "(a|a)*$": "a" * 40 + "!",
    "(a|aa)+$": "a" * 45 + "!",
}
UNLIKE = [
    (r"\w+", "नमस्ते"),
    ("model{e}", "model{e} mode"),
    ("(?:gpt){e<=1}", "gpx gpt{e<=1}"),
    ("ı", "I i ı"),
    (r"\s", "\x1c \x85 \x1d"),
    (r"(?<=a+)b", "aab"),
    (r"\p{L}", "a"),
]


def timed(function, *args):
    """The seconds `function` takes, and what it returns or raises."""
    started = time.perf_counter()
    try:
        result = function(*args)
    except Exception as error:
        result = type(error).__name__
    return time.perf_counter() - started, result


def spans(module, pattern, text):
    """The matches of `pattern` as `module` (`re` or `regex`) finds them."""
    try:
        return [
            m.span()
            for m in module.compile(pattern, module.I).finditer(text)
        ]
    except module.error as error:
        return f"refused: {error}"


def growth():
    print("re, (a+)+$ on n letters and an exclamation mark")
    for n in (20, 22, 24):
        seconds, _ = timed(re.search, "(a+)+$", "a" * n + "!")
        print(f"  {n}: {seconds:.2f} s")


def the_regex_package():
    try:
        import regex
    except ImportError:
        print("regex is not installed")
        return
    print(f"regex {regex.__version__}, a timeout of 2 s")
    for pattern, text in ENDLESS.items():
        seconds, result = timed(
            lambda: regex.search(pattern, text, timeout=2)
        )
        print(f"  {pattern}: {seconds:.2f} s, {result}")
    for pattern, text in UNLIKE:
        print(
            f"  {ascii(pattern)} in {ascii(text)}: re "
            f"{spans(re, pattern, text)}, regex {spans(regex, pattern, text)}"
        )
    for kind in (r"\w", r"\d", r"\s"):
        unlike = [
            c
            for c in map(chr, range(0x110000))
            if bool(re.fullmatch(kind, c)) != bool(regex.fullmatch(kind, c))
        ]
        kept = sum(unicodedata.normalize("NFKC", c) == c for c in unlike)
        print(
            f"  {kind} differs on {len(unlike):,} characters "
            f"({kept:,} of them as they are under NFKC)"
        )


def the_process():
    texts = [
        p.read_text(encoding="utf-8") for p in sorted(RECORDED.glob("*.*"))
    ]
    whole = normalise("".join(texts) * 20).text
    print("the process, median of 5")
    starts = []
    for _ in range(5):
        PATTERN_PROCESS.close()
        starts.append(timed(PATTERN_PROCESS.run, re.compile("a"), "a", 5)[0])
    print(f"  start and first answer: {statistics.median(starts):.3f} s")
    title = "Large language models for vulnerability repair in the wild"
    for text in (title, whole[:80_000], whole):
        for pattern in ["vulnerab"] if text == title else ORDINARY:
            compiled = re.compile(pattern, re.IGNORECASE)
            there = statistics.median(
                timed(PATTERN_PROCESS.run, compiled, text, 60)[0]
                for _ in range(5)
            )
            here = statistics.median(
                timed(spans, re, pattern, text)[0] for _ in range(5)
            )
            print(
                f"  {len(text):7,} characters, {pattern[:36]:36}: "
                f"{there * 1e3:7.2f} ms, in this process "
                f"{here * 1e3:7.2f} ms"
            )


def a_stopped_one():
    clock = PatternTime(None)
    print("stopped by scholar")
    for pattern, text in ENDLESS.items():
        started = time.perf_counter()
        try:
            run_pattern(re.compile(pattern), text, clock)
        except PatternStopped as stopped:
            print(
                f"  {pattern}: {stopped}, after "
                f"{time.perf_counter() - started:.2f} s"
            )


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    growth()
    the_regex_package()
    the_process()
    a_stopped_one()
