"""Compare a base and a branch dump of one session (#678).

Usage: python compare.py BASE.json BRANCH.json NAME [EXAMPLES]

Prints, per export ("plain", "themes"), how many rows changed, how many
of them in their status, order or criterion (what the row says of the
work) rather than in the reason text only, up to EXAMPLES (default 2)
rows before and after, and the caption's figures that differ.
"""
import json
import re
import sys

base, branch = (json.load(open(path)) for path in sys.argv[1:3])
name = sys.argv[3]
examples = int(sys.argv[4]) if len(sys.argv) > 4 else 2
FIGURE = re.compile(r"[^,;()]*\d[^,;()]*")

for mode in ("plain", "themes"):
    before, after = base[mode], branch[mode]
    changed = [key for key in before["rows"]
               if before["rows"][key] != after["rows"].get(key)]
    verdict = [key for key in changed
               if [before["rows"][key][i] for i in (0, 2, 3)]
               != [after["rows"].get(key, [None] * 5)[i] for i in (0, 2, 3)]]
    print(f"{name} [{mode}] rows {len(before['rows'])}: {len(changed)} "
          f"changed ({len(verdict)} in status/order/criterion, "
          f"{len(changed) - len(verdict)} in the reason text only)")
    for key in changed[:examples]:
        print("   before:", before["rows"][key][:4])
        print("   after: ", after["rows"].get(key, [None] * 5)[:4])
    if before["caption"] == after["caption"]:
        print("   caption unchanged")
    else:
        old = FIGURE.findall(before["caption"])
        new = FIGURE.findall(after["caption"])
        print("   caption figures before:",
              [f.strip() for f in old if f not in new])
        print("   caption figures after: ",
              [f.strip() for f in new if f not in old])
