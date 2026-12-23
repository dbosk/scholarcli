"""How many texts of a PDF cache have lost the signs before their numbers.

    python doc/eval/lost-signs/measure.py PDFS [--files N] [--pdftotext]
                                          [--list]

PDFS is the `pdfs` directory of a cache (`scholar pdf path`). It is only
read: every PDF with a text beside it is asked by
`scholar.pdf.look_for_lost_signs`, which keeps no answer, and the text searched for a control character before a number, the rule that
was planned first. `--files N` takes N of them, drawn with a fixed seed.
`--pdftotext` compares each text with Poppler's: numbers that have a sign
there and none here. Prints counts, and with `--list` the names of the files
warned of (hashes, as the cache names them); never a word of a text.
"""

import argparse
import random
import re
import statistics
import subprocess
import time
from pathlib import Path

from scholar.pdf import look_for_lost_signs

CONTROL = re.compile(r"[\x01-\x08\x0b\x0e-\x1f\x7f]+\s?\.?\d")
MINUS = "−‐‑–\\-⫺"
SIGNED = re.compile(rf"(?<![\w.)\]%/{MINUS}])[{MINUS}](\d*\.\d+)")
RELATED = re.compile(
    rf"[=<>⫽⬍⬎≤≥][ \xa0 ]?[{MINUS}]?[ \xa0]?"
    r"(\d*\.\d+)")


def only_in(other: str, text: str) -> bool:
    """Whether `other` has a sign before a decimal number that `text` has
    only without one (a minus), or two numbers after an =, < or >."""

    def bare(pattern, before: str) -> int:
        return sum(
            re.search(rf"(?<![\d.]){re.escape(number)}(?!\d)", text)
            is not None
            and not re.search(before + re.escape(number) + r"(?!\d)", text)
            for number in set(pattern.findall(other)))

    return (
        bare(SIGNED, rf"(?<![\w.)\]%/])[{MINUS}][ \xa0 ]?") >= 1
        or bare(RELATED, "[=<>⫽⬍⬎≤≥][ \xa0 \n]"
                         rf"{{0,2}}[{MINUS}]?[ \xa0]?") >= 2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("pdfs", type=Path)
    parser.add_argument("--files", type=int)
    parser.add_argument("--pdftotext", action="store_true")
    parser.add_argument("--list", action="store_true")
    options = parser.parse_args()
    files = sorted(path for path in options.pdfs.glob("*.pdf")
                   if path.with_suffix(".txt").exists())
    if options.files:
        files = random.Random(904).sample(files, min(options.files,
                                                     len(files)))
    warned, unchecked, naive, compared, seconds = [], [], 0, [], []
    for path in files:
        text = path.with_suffix(".txt").read_text(encoding="utf-8",
                                                  errors="replace")
        started = time.monotonic()
        lost = look_for_lost_signs(path, text)
        seconds.append(time.monotonic() - started)
        naive += bool(CONTROL.search(text))
        if lost is not None:
            (warned if lost.checked else unchecked).append(
                (path.stem, lost.places))
        if options.pdftotext:
            other = subprocess.run(
                ["pdftotext", str(path), "-"], capture_output=True,
            ).stdout.decode("utf-8", "replace")
            if only_in(other, text) and lost is None:
                compared.append(path.stem)
    print(f"PDFs with a text: {len(files)}")
    print(f"warned of: {len(warned)}")
    print(f"could not be checked: {len(unchecked)}")
    print(f"a control character before a number: {naive}")
    if seconds:
        print(f"seconds a PDF: median {statistics.median(seconds):.2f}")
    if options.pdftotext:
        print(f"pointed to by pdftotext alone: {len(compared)}")
    if options.list:
        for name, places in warned:
            print(f"  {name}: {places}")
        for name, places in unchecked:
            print(f"  {name}: {places}, not checked")
        for name in compared:
            print(f"  {name}: pdftotext")


if __name__ == "__main__":
    main()
