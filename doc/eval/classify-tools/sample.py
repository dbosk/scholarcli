"""Draw the evaluation sample: unreviewed LLM decisions of two sessions.

Usage: python sample.py SESSIONS_DIR OUT.json

Reads copies of the session files (never the originals), keeps only
decisions whose source is "llm" and draws, with a fixed seed, the
numbers of kept and discarded decisions given in PLAN. The pilot is
the first PILOT_KEPT kept and PILOT_DISCARDED discarded papers of the
first session's draw, in draw order.
"""

import json
import random
import sys
from pathlib import Path

SEED = 20261208
PLAN = [
    ("insecure-code-newer-chain", 15, 15),
    ("insecure-code-recent", 4, 6),
]
PILOT_KEPT = 3
PILOT_DISCARDED = 3
OLD_FIELDS = (
    "status",
    "tags",
    "llm_reason",
    "llm_confidence",
    "llm_prompt_version",
    "llm_model",
    "llm_decided_at",
)


def draw(decisions, status, n, rng):
    pool = [
        d
        for d in decisions
        if d.get("source") == "llm" and d.get("status") == status
    ]
    pool.sort(key=lambda d: d["paper_id"])
    return rng.sample(pool, min(n, len(pool)))


def main(sessions_dir: Path, out: Path) -> None:
    rng = random.Random(SEED)
    sample = []
    for session, kept, discarded in PLAN:
        data = json.loads((sessions_dir / f"{session}.json").read_text())
        drawn = {
            "kept": draw(data["decisions"], "kept", kept, rng),
            "discarded": draw(data["decisions"], "discarded", discarded, rng),
        }
        for status, decisions in drawn.items():
            pilot_n = PILOT_KEPT if status == "kept" else PILOT_DISCARDED
            for i, d in enumerate(decisions):
                paper = d["paper"]
                sample.append(
                    {
                        "session": session,
                        "paper_id": d["paper_id"],
                        "title": paper.get("title"),
                        "doi": paper.get("doi"),
                        "has_abstract": bool(paper.get("abstract")),
                        "pilot": session == PLAN[0][0] and i < pilot_n,
                        "old": {k: d.get(k) for k in OLD_FIELDS},
                    }
                )
    out.write_text(json.dumps({"seed": SEED, "papers": sample}, indent=1))
    print(f"{len(sample)} papers, seed {SEED}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
