"""Remove from the judge's input the sentences that reveal tool use.

Usage: python redact.py JUDGE_INPUT.jsonl OUT.jsonl REMOVED.json

The classifier with tools tends to say how it judged ("The full text
could not be read, so this rests on the abstract"), which tells the
judge which classification came from the tools. Every sentence of a
reason that matches REVEALING is removed, whichever arm wrote it;
the removed sentences are listed in REMOVED.json (keep it away from the
judge). The rest of each reason is kept word for word.
"""

import json
import re
import sys
from pathlib import Path

REVEALING = re.compile(
    r"full[ -]text|did not read|could not (be )?(read|search)|"
    r"not available|abstract (alone|only)|from the abstract|"
    r"rests on the abstract|I judged|I classified|I could only|"
    r"I searched|only check",
    re.IGNORECASE,
)
# A stored agent reason may open with "Full text read:"; only that
# opening is removed, so that the rest of the reason stays.
OPENING = re.compile(r"\b[Ff]ull text read[:;]\s*")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"(])")


def redacted(reason: str) -> tuple[str, list[str]]:
    removed = OPENING.findall(reason)
    sentences = SENTENCE_END.split(OPENING.sub("", reason).strip())
    kept = [s for s in sentences if not REVEALING.search(s)]
    removed += [s for s in sentences if REVEALING.search(s)]
    return " ".join(kept), removed


def main(input_path, out_path, removed_path):
    out, removed = [], {}
    for line in Path(input_path).read_text().splitlines():
        paper = json.loads(line)
        for letter, shown in paper["classifications"].items():
            if shown["reason"]:
                shown["reason"], gone = redacted(shown["reason"])
                if gone:
                    removed[f"{paper['id']}/{letter}"] = gone
        out.append(json.dumps(paper, ensure_ascii=False))
    Path(out_path).write_text("\n".join(out) + "\n")
    Path(removed_path).write_text(json.dumps(removed, indent=1,
                                             ensure_ascii=False))
    print(f"{len(removed)} reasons shortened")


if __name__ == "__main__":
    main(*sys.argv[1:4])
