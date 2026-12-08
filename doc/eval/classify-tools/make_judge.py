"""Write the blinded input for the judge and the key that unblinds it.

Usage: python make_judge.py SAMPLE.json RUNS.jsonl FULLTEXTS.json \
           SESSIONS_DIR LABELS_DIR TEXT_DIR JUDGE_INPUT.jsonl JUDGE_KEY.json

SESSIONS_DIR holds untouched copies of the sessions (for the research
context and the paper records); LABELS_DIR holds `<session>.json`, the
output of `scholar sessions labels COPY -f json`. The papers get neutral
ids P01.. in an order shuffled with the seed; each paper's three
classifications (arms A, B, C) are shown as A/B/C in an order shuffled
per paper with the same seed. Only verdict, tags, category, reason and
confidence are shown: no prompt version, model, time or tool record.
A cached full text is copied to TEXT_DIR/<neutral id>.txt.
"""

import json
import random
import shutil
import sys
from pathlib import Path

SEED = 20261208
CATEGORIES = ("supports-claim", "qualifies-claim", "adjacent-subtopic",
              "off-topic-false-hit")


def category(tags):
    found = [t for t in tags or [] if t in CATEGORIES]
    return found[-1] if found else None


def labels_of(path: Path) -> list[dict]:
    data = json.loads(path.read_text())["labels"]
    return [
        {"label": item["label"], "kind": kind, "meaning": item["meaning"],
         "fits": item.get("fits")}
        for kind, items in data.items()
        for item in items
    ]


def main(sample_path, runs_path, fulltexts_path, sessions_dir, labels_dir,
         text_dir, input_path, key_path):
    sample = json.loads(Path(sample_path).read_text())["papers"]
    runs = {}
    for line in Path(runs_path).read_text().splitlines():
        run = json.loads(line)
        runs[run["n"], run["arm"]] = run
    fulltexts = {
        (f["session"], f["paper_id"]): f
        for f in json.loads(Path(fulltexts_path).read_text())
    }
    sessions, labels = {}, {}
    rng = random.Random(SEED)
    order = list(range(1, len(sample) + 1))
    rng.shuffle(order)
    text_dir = Path(text_dir)
    text_dir.mkdir(parents=True, exist_ok=True)
    lines, key = [], {}
    for position, n in enumerate(order, 1):
        neutral = f"P{position:02d}"
        entry = sample[n - 1]
        name = entry["session"]
        if name not in sessions:
            data = json.loads((Path(sessions_dir) / f"{name}.json").read_text())
            sessions[name] = (
                data["research_context"],
                {d["paper_id"]: d["paper"] for d in data["decisions"]},
            )
            labels[name] = labels_of(Path(labels_dir) / f"{name}.json")
        context, papers = sessions[name]
        paper = papers[entry["paper_id"]]
        full = fulltexts[name, entry["paper_id"]]
        text_path = None
        if full["usable"] and full["text_files"]:
            text_path = text_dir / f"{neutral}.txt"
            shutil.copy2(full["text_files"][0], text_path)
        arms = ["A", "B", "C"]
        random.Random(f"{SEED}-{neutral}").shuffle(arms)
        shown = {}
        for letter, arm in zip("ABC", arms):
            run = runs[n, arm]
            shown[letter] = {
                "verdict": run["status"],
                "tags": run["tags"],
                "category": category(run["tags"]),
                "reason": run["reason"],
                "confidence": run["confidence"],
            }
        lines.append({
            "id": neutral,
            "research_context": context,
            "label_meanings": labels[name],
            "paper": {
                "title": paper.get("title"),
                "authors": paper.get("authors"),
                "year": paper.get("year"),
                "venue": paper.get("venue"),
                "abstract": paper.get("abstract"),
            },
            "has_full_text": text_path is not None,
            "full_text": str(text_path) if text_path else None,
            "classifications": shown,
        })
        key[neutral] = {
            "A": arms[0], "B": arms[1], "C": arms[2],
            "n": n, "paper_id": entry["paper_id"], "session": name,
        }
    Path(input_path).write_text(
        "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines)
    )
    Path(key_path).write_text(json.dumps(key, indent=1))
    print(f"{len(lines)} papers")


if __name__ == "__main__":
    main(*sys.argv[1:9])
