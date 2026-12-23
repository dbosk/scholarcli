"""Compare Python's `str.lower` with ICU's lowering, letter by letter (#94).

Usage: python doc/eval/dblp-index/lower.py

Scholar lowers a query's words with Python; DBLP's service lowers its
index with ICU. A letter that the two lower differently could not be
found, so this compares every letter and decimal digit that Python knows,
each alone, after a letter and before one, and a few words in which the
Greek sigma's form depends on its place. It needs ICU's `uconv`, sends
nothing, and exits with 1 when a text differs.
"""

import subprocess
import sys
import unicodedata

WORDS = [  # the last ones: marks beside a sigma, a loose dot
    "\u039b\u039f\u0393\u039f\u03a3", "\u03a3\u039f\u03a6\u039f\u03a3", "\u0391\u03a31",
    "\u0130STANBUL", "STRA\u1e9eE", "\u0391'\u03a3", "\u0391\u03a3\u0301", "V\u0307",
]


def icu_lower(texts: list[str]) -> list[str]:
    """`texts`, none with a line end, lowered by ICU's root rules."""
    done = subprocess.run(
        ["uconv", "-f", "utf-8", "-t", "utf-8", "-x", "Any-Lower"],
        input="\n".join(texts).encode(), stdout=subprocess.PIPE, check=True,
    )
    return done.stdout.decode().split("\n")


def main() -> int:
    """Print the versions and every text that the two lower differently."""
    letters = [
        c for c in map(chr, range(sys.maxunicode + 1))
        if c.isalpha() or c.isdecimal()
    ]
    texts = WORDS + [
        text for c in letters for text in (c, "a" + c, c + "a")
    ]
    lowered = icu_lower(texts)
    assert len(lowered) == len(texts)
    differing = [
        (text, icu) for text, icu in zip(texts, lowered)
        if text.lower() != icu
    ]
    version = subprocess.run(
        ["uconv", "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    print(f"Python {sys.version.split()[0]}, Unicode "
          f"{unicodedata.unidata_version}; {version}")
    print(f"{len(letters)} letters and digits, {len(texts)} texts, "
          f"{len(differing)} differ")
    for text, icu in differing:
        print(ascii(text), ascii(text.lower()), ascii(icu))
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main())
