"""Build export.jsonl and runs.jsonl from the condition copies.

Usage: python build_export.py WORK_DIR PART_A_SESSION PART_B_SESSION

Reads only files under WORK_DIR: the session copies of the condition
directories (a-base, a-n1, a-n5, a-n10, a-n20, a-sonnet, a-sonnet50,
a-sonnet10b for Part A; b-sonnet, b-gemma for Part B), their runs.jsonl,
held.jsonl, removals.jsonl and runs/NNN.out/.err, and sample-kept.id and
sample-discarded.id.  Writes WORK_DIR/export.jsonl (one row per paper and
condition, the input of judge.py and score.py) and WORK_DIR/runs.jsonl
(every command and removal).  Pure JSON, no scholar import: paper ids are
the decisions' stored `paper_id`, which is what the runner recorded
(checked below).
"""

import json
import re
import sys
from pathlib import Path

if len(sys.argv) != 4 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__)
W = Path(sys.argv[1])
SESSION_A, SESSION_B = sys.argv[2], sys.argv[3]
CATS = ["supports-claim", "qualifies-claim", "adjacent-subtopic",
        "off-topic-false-hit"]
MAX_ABS, MARK = 4000, " [abstract truncated]"

A_CONDS = [("gemma4-n1", 1, "a-n1"), ("gemma4-n5", 5, "a-n5"),
           ("gemma4-n10", 10, "a-n10"), ("gemma4-n20", 20, "a-n20"),
           ("sonnet-n10", 10, "a-sonnet"), ("sonnet-n50", 50, "a-sonnet50"),
           ("sonnet-n10b", 10, "a-sonnet10b")]
B_CONDS = [("sonnet-n10", 10, "b-sonnet"), ("gemma4-n10", 10, "b-gemma")]
SONNET = "anthropic/claude-sonnet-5-5"


def category(tags):
    return next((t for t in reversed(tags or []) if t in CATS), None)


def carried(abstract):
    ab = abstract or ""
    if len(ab) > MAX_ABS:
        return ab[:MAX_ABS] + MARK, True
    return ab, False


def jl(path):
    return [json.loads(x) for x in path.open()] if path.exists() else []


def load_cond(d, session):
    cdir = W / d
    s = json.load(open(cdir / "data" / "review_sessions" / f"{session}.json"))
    runs = jl(cdir / "runs.jsonl")
    held = jl(cdir / "held.jsonl")
    outs = {r["cmd_no"]: (cdir / "runs" / f"{r['cmd_no']:03d}.out").read_text()
            + (cdir / "runs" / f"{r['cmd_no']:03d}.err").read_text()
            for r in runs}
    return s, runs, held, outs


def model_screening(dec, model_prefix):
    recs = [r for r in dec.get("screenings") or []
            if r.get("via") == "classify"
            and ((r.get("name") or "") == model_prefix if model_prefix
                 else (r.get("name") or "") != SONNET)]
    return recs[-1] if recs else None


def screening_fields(rec, outcome="screened"):
    return {
        "verdict": rec.get("status"), "tags": rec.get("tags"),
        "category": category(rec.get("tags")),
        "confidence": rec.get("confidence"), "reason": rec.get("reason"),
        "model": rec.get("name"), "prompt_version": rec.get("prompt_version"),
        "decided_at": rec.get("at"), "outcome": outcome,
    }


def empty(outcome, reason):
    return {"verdict": None, "tags": None, "category": None,
            "confidence": None, "reason": None, "model": None,
            "prompt_version": None, "decided_at": None,
            "outcome": outcome, "outcome_reason": reason}


def withheld_reason(pid, outs, cmd_no):
    for line in outs.get(cmd_no, "").splitlines():
        if f"({pid}: " in line:
            return line.split(f"({pid}: ", 1)[1].rstrip(")").strip()
    return None


def per_paper(dec, pid, held, runs, outs, model_prefix):
    """The condition's screening of the paper and the request that held it."""
    mine = [h for h in held if h["id"] == pid]
    rec = model_screening(dec, model_prefix)
    run_by = {r["cmd_no"]: r for r in runs}
    if rec is not None:
        hit = [h for h in mine if h["screened"]]
        h = hit[-1] if hit else None
        g = screening_fields(rec)
        g["attempts"] = len(mine)
    elif mine:
        h = mine[-1]
        r = run_by[h["cmd_no"]]
        if r["exit_status"] != 0:
            g = empty("failed", f"command {h['cmd_no']} exited "
                      f"{r['exit_status']}")
        else:
            g = empty("withheld", withheld_reason(pid, outs, h["cmd_no"]))
        g["attempts"] = len(mine)
    elif (dec["paper"].get("abstract") or "").strip():
        h = None
        g = empty("not attempted", "the condition's runs stopped before "
                  "this paper was sent")
    else:
        h = None
        g = empty("not sent", "no abstract and no completed lookup; "
                  "run with --no-enrich and without --without-abstract")
        g["attempts"] = 0
    return g, h


def base_row(dec, s, h):
    ab, cut = carried(dec["paper"].get("abstract"))
    return {
        "title": dec["paper"].get("title"),
        "abstract": ab if h is not None else "",
        "abstract_truncated": cut,
        "context": s.get("research_context"),
        "vocabulary": h["vocabulary"] if h else None,
        "categories_offered": h["categories_offered"] if h else None,
        "wall_seconds": h["wall_seconds"] if h else None,
        "request_started": h["request_started"] if h else None,
    }


rows, allruns, removals = [], [], []
BASE = json.load(open(W / "a-base" / "data" / "review_sessions"
                      / f"{SESSION_A}.json"))
DROP = re.compile(r"WARNING: Paper (\d+): dropped tags outside the "
                  r"vocabulary: (.*)$")
PROB = re.compile(r"WARNING: Paper (\d+): (.*)$")


def dropped_tags(d, runs):
    """Per paper, the tags scholar reported dropping, by command and pass.

    The first pass numbers the command's held papers; the retry numbers
    the retried ones in held order. A paper is taken as retried when its
    first-pass warnings name a problem other than dropped tags; the count
    is checked against the tally line's retry count.
    """
    out = {}
    for r in runs:
        err = (W / d / "runs" / f"{r['cmd_no']:03d}.err").read_text()
        held_ids = r["held_ids"]
        phase, first_prob, lines2 = 1, [], []
        for line in err.splitlines():
            if "asking again about them" in line:
                phase = 2
                continue
            if phase == 1:
                m = DROP.search(line)
                if m:
                    out.setdefault(held_ids[int(m[1])], []).append(
                        {"cmd_no": r["cmd_no"], "pass": "batch",
                         "tags": [x.strip() for x in m[2].split(",")]})
                    continue
                m = PROB.search(line)
                if m and int(m[1]) not in first_prob:
                    first_prob.append(int(m[1]))
            else:
                lines2.append(line)
        m = re.search(r"retry of (\d+) paper", r["tally_line"] or "")
        retried = [held_ids[i] for i in sorted(first_prob)]
        ok = m is None or int(m[1]) == len(retried)
        for line in lines2:
            mm = DROP.search(line)
            if not mm:
                continue
            j = int(mm[1])
            pid = retried[j] if ok and j < len(retried) else None
            entry = {"cmd_no": r["cmd_no"], "pass": "retry",
                     "tags": [x.strip() for x in mm[2].split(",")]}
            if pid is None:
                entry["unmapped_retry_index"] = j
                out.setdefault("_unmapped", []).append(entry)
            else:
                out.setdefault(pid, []).append(entry)
    return out


# Part A
samples = {"kept": (W / "sample-kept.id").read_text().strip(),
           "discarded": (W / "sample-discarded.id").read_text().strip()}
for label, n, d in A_CONDS:
    if not (W / d / "runs.jsonl").exists():
        continue
    s, runs, held, outs = load_cond(d, SESSION_A)
    allruns += runs
    drops = dropped_tags(d, runs)
    if "_unmapped" in drops:
        print("UNMAPPED retry warnings in", d, drops["_unmapped"])
    removals += jl(W / d / "removals.jsonl")
    by = {x["paper_id"]: x for x in s["decisions"]}
    smp = {x["sample_id"]: x for x in BASE["llm_samples"]}
    for stratum, sid in samples.items():
        for entry in smp[sid]["papers"]:
            pid = entry["paper_id"]
            dec = by[pid]
            g, h = per_paper(dec, pid, held, runs, outs,
                             SONNET if label.startswith("sonnet") else None)
            g["dropped_tags"] = drops.get(pid, [])
            row = {"id": pid, "part": "A", "condition": label,
                   "batch_size": n, "sample_id": sid, "stratum": stratum}
            row.update(base_row(dec, s, h))
            row["sonnet"] = {
                "verdict": dec["status"], "tags": dec["tags"],
                "category": category(dec["tags"]),
                "confidence": dec.get("llm_confidence"),
                "reason": dec.get("llm_reason"), "model": dec.get("llm_model"),
                "prompt_version": dec.get("llm_prompt_version"),
                "decided_at": dec.get("llm_decided_at"),
            }
            row["gemma"] = g
            row["human"] = None
            rows.append(row)

# Part B
bdata = {}
for label, n, d in B_CONDS:
    if (W / d / "runs.jsonl").exists():
        bdata[label] = load_cond(d, SESSION_B)
        allruns += bdata[label][1]
        removals += jl(W / d / "removals.jsonl")
bdrops = {}
for label, n, d in B_CONDS:
    if label in bdata:
        bdrops[label] = dropped_tags(d, bdata[label][1])
        if "_unmapped" in bdrops[label]:
            print("UNMAPPED retry warnings in", d, bdrops[label]["_unmapped"])
prefix = {"sonnet-n10": SONNET, "gemma4-n10": None}
if bdata:
    first = "gemma4-n10" if "gemma4-n10" in bdata else "sonnet-n10"
    s0 = bdata[first][0]
    for dec in s0["decisions"]:
        if dec["status"] not in ("kept", "discarded"):
            continue
        pid = dec["paper_id"]
        recs, helds = {}, {}
        for label in bdata:
            s, runs, held, outs = bdata[label]
            odec = next(x for x in s["decisions"] if x["paper_id"] == pid)
            assert (odec["status"], odec["tags"], odec["source"]) == (
                dec["status"], dec["tags"], dec["source"])
            g, h = per_paper(odec, pid, held, runs, outs, prefix[label])
            g["dropped_tags"] = bdrops[label].get(pid, [])
            g["wall_seconds"] = h["wall_seconds"] if h else None
            g["request_started"] = h["request_started"] if h else None
            recs[label], helds[label] = g, h
        h = helds.get("gemma4-n10") or helds.get("sonnet-n10")
        row = {"id": pid, "part": "B", "condition": "n10", "batch_size": 10,
               "sample_id": None, "stratum": None}
        row.update(base_row(dec, s0, h))
        row["wall_seconds"] = recs.get("gemma4-n10", {}).get("wall_seconds")
        row["request_started"] = recs.get("gemma4-n10", {}).get(
            "request_started")
        row["sonnet"] = recs.get("sonnet-n10")
        row["gemma"] = recs.get("gemma4-n10")
        assert dec["source"] in ("human", "llm_reviewed")
        row["human"] = {"verdict": dec["status"], "tags": dec["tags"],
                        "category": category(dec["tags"]),
                        "source": dec["source"],
                        "original_model": dec.get("llm_model") or None}
        rows.append(row)

with open(W / "export.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(W / "runs.jsonl", "w") as f:
    for r in allruns:
        f.write(json.dumps({k: r[k] for k in (
            "condition", "cmd_no", "command", "start", "wall_seconds",
            "exit_status", "papers_held", "papers_screened", "screened_ids",
            "held_ids", "tally_line", "prompt_version", "left_to_screen")},
            ensure_ascii=False) + "\n")
    for r in removals:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print("removals", Counter(r["condition"] for r in removals))
print("rows", len(rows), Counter((r["part"], r["condition"]) for r in rows))
print("outcomes", Counter((r["part"], r["condition"],
      (r["gemma"] or r["sonnet"])["outcome"]) for r in rows))
print("runs", len(allruns))
