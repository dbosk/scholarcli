"""Does a line "References" in a table of contents cut a text's body (#987)?

    python doc/eval/contents-heading/measure.py PDFS

PDFS is the `pdfs` directory of scholar's cache; it is only read. Every text
in it is judged by the rule of today (`textsearch.begins_a_list`: one of the
next 8 lines looks like a reference) and by rules that ask for more, NEEDED
of the next WINDOW lines that are not blank. The last one asks it only of a
heading in the first fifth of a text. Printed for each rule are

- the texts whose reference list begins elsewhere than by the rule of today,
  or nowhere;
- how often the rule takes the beginning of a page of the body, pages 1 to 3,
  for a list, as it would after a contents line before that page.
"""

import sys
from pathlib import Path

from scholar.textsearch import (
    REFERENCE_ENTRY, REFERENCES_HEADING, YEAR, begins_a_list)

RULES = [(8, 1), (8, 2), (16, 2), (16, 3), (16, 4), (24, 4), (24, 6), (40, 10)]


def marks_after(text, at):
    """Which of the next 40 written lines look like a reference."""
    lines = [line for line in text[at:at + 60_000].splitlines()
             if line.strip()][:40]
    return [bool(REFERENCE_ENTRY.search(line) or YEAR.search(line))
            for line in lines]


def holds(marks, window, needed):
    """Whether enough of the first `window` lines are marked, or any where
    the text ends before."""
    shown = marks[:window]
    return sum(shown) >= (needed if len(shown) == window else 1)


def main(pdfs):
    texts = 0
    changed = dict.fromkeys([*RULES, "early"], 0)
    taken = {rule: [0, 0, 0] for rule in RULES}
    seen = [0, 0, 0]
    for path in sorted(Path(pdfs).glob("*.txt")):
        text = path.read_text(encoding="utf-8", errors="replace")
        texts += 1
        headings = [(heading, marks_after(text, heading.end()))
                    for heading in REFERENCES_HEADING.finditer(text)]
        today = [h.start() for h, _ in headings if begins_a_list(text, h)][-1:]
        for rule in RULES:
            found = [h.start() for h, m in headings if holds(m, *rule)][-1:]
            changed[rule] += found != today
        found = [h.start() for h, m in headings if begins_a_list(text, h)
                 and (h.start() > len(text) / 5 or holds(m, 40, 10))][-1:]
        changed["early"] += found != today
        at = 0
        for number, page in enumerate(text.split("\f")[:3]):
            if today and at + len(page) < today[0]:
                seen[number] += 1
                marks = marks_after(text, at)
                for rule in RULES:
                    taken[rule][number] += holds(marks, *rule)
            at += len(page) + 1
    print(f"{texts} texts")
    for rule in RULES:
        print("{1} of {0} lines".format(*rule), "| other list:", changed[rule],
              "| page 1 to 3 taken for a list:", *(
                  f"{100 * n / max(of, 1):.1f}%"
                  for n, of in zip(taken[rule], seen)))
    print("10 of 40 lines, in the first fifth only | other list:",
          changed["early"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
