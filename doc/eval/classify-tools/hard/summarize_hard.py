"""Append the hard sample's own sections to its summary.md.

Usage: python summarize_hard.py SAMPLE.json RUNS.jsonl KEY_DIR \
           JUDGE_KEY.json SUMMARY.md

Adds: the groups and sources of the papers, agreement of B and C with
the user's unchecked decisions and with the agents' full-text decisions
(agreement only: neither is a correct answer), the papers whose arm A
reason itself says "borderline" (a hint the judge may read), and the
per-paper table of verdicts.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = ("supports-claim", "qualifies-claim", "adjacent-subtopic",
              "off-topic-false-hit")
BORDERLINE = re.compile(
    r"borderline|close call|hard to (say|tell|decide)|unclear whether|"
    r"ask(ed)? the (author|user)|author decid|user decid",
    re.IGNORECASE,
)


def category(tags):
    found = [t for t in tags or [] if t in CATEGORIES]
    return found[-1] if found else None


def main(sample_path, runs_path, key_dir, judge_key_path, summary_path):
    sample = json.loads(Path(sample_path).read_text())["papers"]
    runs = {}
    for line in Path(runs_path).read_text().splitlines():
        r = json.loads(line)
        runs[r["n"], r["arm"]] = r
    key_dir = Path(key_dir)
    user = json.loads((key_dir / "user-decisions-unchecked.json")
                      .read_text())["decisions"]
    agent = json.loads((key_dir / "agent-fulltext-decisions.json")
                       .read_text())["decisions"]
    neutral = {v["paper_id"]: k for k, v in
               json.loads(Path(judge_key_path).read_text()).items()}
    out = ["", "## The hard sample", "",
           "Groups: " + ", ".join(f"{g} {n}" for g, n in sorted(Counter(
               g for p in sample for g in p["groups"]).items())),
           "", "Arm A's source: " + ", ".join(f"{s} {n}" for s, n in sorted(
               Counter(p["old"]["source"] for p in sample).items())), ""]

    def agreement(reference, label):
        lines = [f"### Agreement with {label}", "",
                 "| arm | verdict agrees | category agrees |", "|---|---|---|"]
        numbers = [n for n, p in enumerate(sample, 1)
                   if p["paper_id"] in reference]
        for arm in "ABC":
            v = sum(runs[n, arm]["status"] ==
                    reference[sample[n - 1]["paper_id"]]["status"]
                    for n in numbers)
            c = sum(category(runs[n, arm]["tags"]) ==
                    category(reference[sample[n - 1]["paper_id"]]["tags"])
                    for n in numbers)
            lines.append(f"| {arm} | {v}/{len(numbers)} | {c}/{len(numbers)} |")
        return lines + [""]

    out += agreement(user, "the user's unchecked decisions (not gold; "
                     "arm A is these decisions themselves)")
    out += agreement(agent, "the agents' full-text decisions (a second "
                     "reference, not gold)")
    hinted = [(n, p) for n, p in enumerate(sample, 1)
              if BORDERLINE.search(p["old"].get("reason") or "")]
    out += ["### Arm A reasons that say borderline (a hint to the judge)", ""]
    out += [f"- {neutral[p['paper_id']]} (paper {n}, {p['paper_id']})"
            for n, p in hinted] or ["- none"]
    out += ["", "### Verdicts per paper", "",
            "| n | judge id | session | groups | A source | text | A | B | C "
            "| C read, chars |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, p in enumerate(sample, 1):
        cells = []
        for arm in "ABC":
            r = runs[n, arm]
            cells.append(f"{r['status']}/{category(r['tags'])}")
        c = runs[n, "C"]
        out.append(
            f"| {n} | {neutral[p['paper_id']]} | {p['session'][14:] or 'insecure-code'} "
            f"| {', '.join(p['groups'])} | {p['old']['source']} "
            f"| {'yes' if c['full_text'] else 'no'} | " + " | ".join(cells)
            + f" | {c.get('text_read_chars_reported', 0):,} |")
    with open(summary_path, "a") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:6])
