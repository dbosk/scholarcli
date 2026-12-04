"""Blind Fable 5.2 review of two classifications per paper.

Input: JSONL, one paper per line, with at least
  id, title, abstract, context, vocabulary,
  sonnet: {verdict, tags, category, reason, ...},
  gemma:  {verdict, tags, category, reason, ...},
  part (optional), condition (optional, e.g. "gemma4-n10"), human (optional).
Each paper's two classifications are shown as A and B in an order fixed
by a hash of the paper id, so the judge does not know which model wrote
which. Output: one JSON line per paper and condition, with the verdicts, the
mapping and the judge's token usage. The run is resumable: (paper,
condition) pairs already in the output file are skipped.

Usage: python judge.py IN.jsonl OUT.jsonl [--limit N] [--model ID] [--effort E]

Reads build_export.py's export (IN.jsonl); sends one request per paper and
condition to the judge model; appends to OUT.jsonl.
"""

import argparse
import hashlib
import json
import pathlib
import sys
import time

import llm

SCHEMA = {
    "type": "object",
    "properties": {
        "own_verdict": {"type": "string", "enum": ["kept", "discarded"]},
        "own_category": {"type": "string"},
        "a_verdict_correct": {"type": "boolean"},
        "b_verdict_correct": {"type": "boolean"},
        "a_category_correct": {"type": "string", "enum": ["yes", "no", "n/a"]},
        "b_category_correct": {"type": "string", "enum": ["yes", "no", "n/a"]},
        "a_tags": {"type": "string", "enum": ["good", "partial", "poor"]},
        "b_tags": {"type": "string", "enum": ["good", "partial", "poor"]},
        "preferred": {"type": "string", "enum": ["A", "B", "tie"]},
        "reason": {"type": "string"},
    },
    "required": [
        "own_verdict", "own_category",
        "a_verdict_correct", "b_verdict_correct",
        "a_category_correct", "b_category_correct",
        "a_tags", "b_tags", "preferred", "reason",
    ],
    "additionalProperties": False,
}

# Taken verbatim from scholar's classification prompt (frozen build fa056c2,
# dry run of 2026-12-04), so the judge applies the screeners' own rules.
CATEGORY_SECTION = """\
## Category (exactly one per paper)

supports-claim, qualifies-claim, adjacent-subtopic, off-topic-false-hit

Every paper, kept or discarded, MUST carry exactly one of these category tags. The tags in the lists below are optional extras, never a replacement for the category. The category must fit the decision: a kept paper takes supports-claim, qualifies-claim, adjacent-subtopic; a discarded paper takes adjacent-subtopic, off-topic-false-hit. Keep a paper that bears on the claim even if something else counts against it: whether to exclude it is for a human to decide."""

VERDICTS = ("kept", "discarded")

INSTRUCTIONS = """\
You are reviewing two screeners' decisions for a systematic literature
review. Each screener classified the paper as 'kept' (relevant to the
review) or 'discarded' (not relevant), under the rules below. Decide for yourself whether the paper should be kept or discarded given
the research context, then judge each screener's decision. Judge the
verdict (kept/discarded) first; then the category, if categories are in
use (otherwise set own_category and the category fields to "n/a"); then whether the tags fit the paper, using only the
given vocabulary. Base your judgement on the title and abstract shown;
do not reward a screener for confident wording or a long reason.
Set "preferred" to the screener whose classification is better overall,
or "tie" when they are equally good or equally bad."""


def key(row):
    """A judgement is per paper and condition."""
    return (row["id"], row.get("condition"))


def order_for(paper_id):
    """Return True if Sonnet is shown as A, fixed per paper id."""
    digest = hashlib.sha256(str(paper_id).encode()).digest()
    return digest[0] % 2 == 0


def describe(c):
    lines = [f"Verdict: {c.get('verdict')}"]
    if c.get("category"):
        lines.append(f"Category: {c['category']}")
    lines.append(f"Tags: {', '.join(c.get('tags') or []) or '(none)'}")
    lines.append(f"Reason: {c.get('reason') or '(none given)'}")
    return "\n".join(lines)


def build_prompt(row, sonnet_is_a):
    a, b = (row["sonnet"], row["gemma"]) if sonnet_is_a else (row["gemma"], row["sonnet"])
    vocab = row.get("vocabulary") or []
    if isinstance(vocab, dict):
        vocab = "\n".join(f"{k}: {', '.join(v) if isinstance(v, list) else v}" for k, v in vocab.items())
    elif isinstance(vocab, list):
        vocab = ", ".join(vocab)
    categories = f"{CATEGORY_SECTION}\n\n" if row.get("categories_offered") else ""
    return (
        f"{INSTRUCTIONS}\n\n"
        f"## Research context\n{row.get('context', '')}\n\n"
        f"{categories}"
        f"## Tag vocabulary\n{vocab or '(none)'}\n\n"
        f"## Paper\nTitle: {row.get('title', '')}\n\n"
        f"Abstract: {row.get('abstract') or '(no abstract)'}\n\n"
        f"## Screener A\n{describe(a)}\n\n"
        f"## Screener B\n{describe(b)}\n"
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("infile")
    ap.add_argument("outfile")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--model", default="anthropic/claude-fable-5-2")
    ap.add_argument("--effort", default="high")
    args = ap.parse_args()

    out = pathlib.Path(args.outfile)
    done = set()
    if out.exists():
        done = {key(json.loads(l)) for l in out.read_text().splitlines() if l.strip()}

    model = llm.get_model(args.model)
    rows = [json.loads(l) for l in pathlib.Path(args.infile).read_text().splitlines() if l.strip()]
    def judgeable(r):
        return all((r.get(m) or {}).get("verdict") in VERDICTS for m in ("sonnet", "gemma"))
    skipped = sum(not judgeable(r) for r in rows)
    todo = [r for r in rows if judgeable(r) and key(r) not in done][: args.limit]
    print(f"{len(rows)} rows, {skipped} without two usable verdicts (not judged), "
          f"{len(done)} already judged, judging {len(todo)}", file=sys.stderr)

    with out.open("a") as f:
        for i, row in enumerate(todo, 1):
            sonnet_is_a = order_for(row["id"])
            start = time.monotonic()
            try:
                resp = model.prompt(
                    build_prompt(row, sonnet_is_a),
                    schema=SCHEMA,
                    thinking_effort=args.effort,
                )
                judgement = json.loads(resp.text())
                u = resp.usage()
                usage = {"input": u.input, "output": u.output, "details": u.details}
                error = None
            except Exception as e:  # record and go on; rerun retries it
                judgement, usage, error = None, None, f"{type(e).__name__}: {e}"
            rec = {
                "id": row["id"],
                "part": row.get("part"),
                "condition": row.get("condition"),
                "sonnet_is_a": sonnet_is_a,
                "judge_model": args.model,
                "seconds": round(time.monotonic() - start, 1),
                "judgement": judgement,
                "usage": usage,
                "error": error,
            }
            if error is None:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
            print(f"[{i}/{len(todo)}] {key(row)}: {error or judgement['preferred']}", file=sys.stderr)


if __name__ == "__main__":
    main()
