"""Compare ways of parsing a large session file with the standard library.

    parse.py FILE [RUNS]        compares the ways on FILE (default 3 runs,
                                the fastest is printed)
    parse.py --cyrillic IN OUT  writes the session file IN to OUT with the
                                titles and abstracts in Cyrillic letters

Run from a checkout (PYTHONPATH=src) on Linux; make FILE with
`measure.py make`. Each parse runs in a process of its own.
"""
import json
import os
import re
import subprocess
import sys
import time

WAYS = ["text", "escaped", "one at a time", "one at a time, interned"]


def one_at_a_time(path, intern):
    """Parse the members of the outermost object, and the elements of its
    lists, one at a time from a window of the text. For measuring only: it
    does not refuse every malformed file."""
    def shared(pairs):
        return {sys.intern(key): value for key, value in pairs}

    decoder = json.JSONDecoder(object_pairs_hook=shared if intern else None)
    space = re.compile(r"[ \t\n\r]*")
    window, at = "", 0
    with open(path, encoding="utf-8") as stored:
        def more():
            nonlocal window, at
            piece = stored.read(1 << 20)
            if not piece:
                raise ValueError("the file ends early")
            window, at = window[at:] + piece, 0

        def peek():
            nonlocal at
            while (at := space.match(window, at).end()) == len(window):
                more()
            return window[at]

        def value():
            nonlocal at
            peek()
            while True:
                try:
                    found, end = decoder.raw_decode(window, at)
                    if end < len(window):
                        at = end
                        return found
                except json.JSONDecodeError:
                    pass
                more()

        data = {}
        peek()
        at += 1
        while peek() != "}":
            key = value()
            peek()
            at += 1
            if peek() == "[":
                at += 1
                data[key] = []
                while peek() != "]":
                    data[key].append(value())
                    at += peek() == ","
                at += 1
            else:
                data[key] = value()
            at += peek() == ","
    return data


def status(field):
    with open("/proc/self/status") as lines:
        return next(int(line.split()[1]) / 1024
                    for line in lines if line.startswith(field))


def parse(path, way):
    from scholar.utils import load_json_file
    start, began = status("VmRSS"), time.time()
    if way == "text":
        with open(path, encoding="utf-8") as stored:
            data = json.loads(stored.read())
    elif way == "escaped":
        data = load_json_file(path)
    else:
        data = one_at_a_time(path, "interned" in way)
    took = time.time() - began
    size = os.path.getsize(path) / 2**20
    print(took, (status("VmHWM") - start) / size, len(data["decisions"]))


if sys.argv[1] == "--cyrillic":
    letters = {ord(a): chr(0x430 + i)
               for i, a in enumerate("abcdefghijklmnopqrstuvwxyz")}
    with open(sys.argv[2], encoding="utf-8") as stored:
        session = json.load(stored)
    for decision in session["decisions"]:
        for name in ("title", "abstract"):
            decision["paper"][name] = decision["paper"][name].translate(
                letters)
    with open(sys.argv[3], "w", encoding="utf-8") as out:
        json.dump(session, out, indent=2, ensure_ascii=False)
elif len(sys.argv) > 3:
    parse(sys.argv[1], sys.argv[3])
else:
    runs = sys.argv[2] if len(sys.argv) > 2 else "3"
    for way in WAYS:
        results = [
            subprocess.run([sys.executable, __file__, sys.argv[1], runs, way],
                           check=True, capture_output=True, text=True)
            .stdout.split() for _ in range(int(runs))]
        took, peak, n = min(results, key=lambda r: float(r[0]))
        print(f"{way:26}{float(took):5.2f} s  peak {float(peak):4.1f} x file"
              f"  {n} decisions")
