"""Run `scholar llm classify --second-screen` repeatedly on one copy, timing
each command and recording which papers it held and which got a screening.

Run with the frozen checkout's interpreter, with SCHOLAR_DATA_DIR and
SCHOLAR_CACHE_DIR set to the condition's directories (the wrapper
run-cond does it).

Environment: EVAL_WORK_DIR, the evaluation's work directory (the
condition directory must lie under it); SCHOLAR_CHECKOUT, the scholar
checkout whose build is run.

Reads the session copy DIR/data/review_sessions/SESSION.json.  Writes, in
DIR: runs.jsonl (one line per command), held.jsonl (one line per paper
sent), removals.jsonl (papers taken out of the copy's sample after
--max-attempts withheld commands, which also edits the copy's sample),
and runs/NNN.prompt.txt, NNN.out, NNN.err per command.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__,
                            formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--dir", required=True, help="the condition directory")
p.add_argument("--session", required=True, help="the session name")
p.add_argument("--label", required=True)
p.add_argument("--model", required=True)
p.add_argument("-n", type=int, required=True)
p.add_argument("--sample")
p.add_argument("--over")
p.add_argument("--max-cmds", type=int, default=400)
p.add_argument("--plan-only", action="store_true")
p.add_argument("--max-attempts", type=int, default=2)
p.add_argument("--extra", default="")
p.add_argument("--max-total-seconds", type=float, default=0)
a = p.parse_args()
a.extra = a.extra.split()
for var in ("EVAL_WORK_DIR", "SCHOLAR_CHECKOUT"):
    if not os.environ.get(var):
        p.error(f"set {var} (see --help)")
WT = os.environ["SCHOLAR_CHECKOUT"]

cond = Path(a.dir)
# Compared as normalised paths, so that a condition directory given with a
# trailing slash (run-cond then sets ".../a-n10//data") still matches.
assert os.path.normpath(os.environ["SCHOLAR_DATA_DIR"]) == os.path.normpath(cond / "data")
assert os.path.normpath(os.environ["SCHOLAR_CACHE_DIR"]) == os.path.normpath(cond / "cache")
assert cond.resolve().is_relative_to(Path(os.environ["EVAL_WORK_DIR"]).resolve())
session_path = cond / "data" / "review_sessions" / f"{a.session}.json"
logdir = cond / "runs"
logdir.mkdir(exist_ok=True)
runs_file = cond / "runs.jsonl"
removals_file = cond / "removals.jsonl"
held_file = cond / "held.jsonl"

import llm  # noqa: E402
from scholar.llm_review import (  # noqa: E402
    MAX_ABSTRACT_CHARS,
    TRUNCATION_MARK,
    has_second_screen_by,
    second_screen_candidates,
    second_screen_with_llm,
    unread_paper_ids,
)
from scholar.notes import get_paper_id  # noqa: E402
from scholar.review import read_session_file  # noqa: E402
from scholar.utils import resolve_llm_model  # noqa: E402

name = resolve_llm_model(llm, a.model).model_id


def load():
    return read_session_file(
        session_path, use_registry=False, record_baseline=False
    )


def screened_by(session):
    out = {}
    for d in session.decisions:
        for r in d.screenings:
            if r.get("via") == "classify" and r.get("name") == name:
                out.setdefault(get_paper_id(d.paper), []).append(r.get("id"))
    return out


def plan(session):
    sel = second_screen_candidates(session, a.over, a.sample)
    todo = [d for d in sel.decisions if not has_second_screen_by(d, name)]
    unread = unread_paper_ids(session, todo)
    readable = [d for d in todo if get_paper_id(d.paper) not in unread]
    return sel, todo, readable


def carried(paper):
    ab = paper.abstract or ""
    if len(ab) > MAX_ABSTRACT_CHARS:
        return ab[:MAX_ABSTRACT_CHARS] + TRUNCATION_MARK, True
    return ab, False


def vocabulary(prompt):
    vocab = {}
    lines = prompt.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"## Available (\w+)", line)
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            vocab[m.group(1).lower()] = [
                t.strip() for t in lines[j].split(",") if t.strip()
            ]
    return vocab


def grab(pattern, text):
    m = re.search(pattern, text, re.M)
    return m.group(1).strip() if m else None


k = 0
if runs_file.exists():
    k = sum(1 for _ in runs_file.open())

if a.plan_only:
    s = load()
    sel, todo, readable = plan(s)
    print(
        json.dumps(
            {
                "label": a.label,
                "model": name,
                "selected": len(sel.decisions),
                "to_screen": len(todo),
                "readable": len(readable),
                "unreadable": len(todo) - len(readable),
                "commands_needed_if_no_withheld": -(-len(readable) // a.n),
            }
        )
    )
    sys.exit(0)

cmds = 0
def failed_attempts():
    out = {}
    if held_file.exists():
        for line in held_file.open():
            h = json.loads(line)
            if h["condition"] == a.label:
                out.setdefault(h["id"], []).append((h["cmd_no"], h["screened"]))
    return out


def remove_exhausted(readable):
    """Take papers withheld in max_attempts commands out of the sample."""
    if not a.sample:
        return []
    tries = failed_attempts()
    gone = []
    for d in readable:
        pid = get_paper_id(d.paper)
        failed = [c for c, ok in tries.get(pid, []) if not ok]
        if len(failed) >= a.max_attempts and not any(
            ok for _, ok in tries.get(pid, [])
        ):
            gone.append((pid, failed))
    if not gone:
        return []
    data = json.loads(session_path.read_text())
    ids = {pid for pid, _ in gone}
    for smp in data["llm_samples"]:
        if smp["sample_id"] == a.sample:
            before = len(smp["papers"])
            smp["papers"] = [e for e in smp["papers"]
                             if e.get("paper_id") not in ids]
            assert before - len(smp["papers"]) == len(ids)
    session_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with removals_file.open("a") as f:
        for pid, failed in gone:
            f.write(json.dumps({
                "type": "removal", "condition": a.label, "id": pid,
                "sample_id": a.sample, "commands": failed, "at": stamp,
            }) + "\n")
            print(f"[{a.label}] removed {pid} from the copy's sample after "
                  f"commands {failed}", flush=True)
    return gone


total_wall = 0.0
while cmds < a.max_cmds:
    if a.max_total_seconds and total_wall >= a.max_total_seconds:
        print(f"[{a.label}] wall time {total_wall:.0f} s passed the cap; stop")
        break
    s = load()
    sel, todo, readable = plan(s)
    if remove_exhausted(readable):
        s = load()
        sel, todo, readable = plan(s)
    if not readable:
        print(f"[{a.label}] nothing readable left to screen; stop")
        break
    held = readable[: a.n]
    prompt = second_screen_with_llm(
        s,
        a.n,
        model_id=a.model,
        over=a.over,
        sample=a.sample,
        dry_run=True,
        enrich_missing=False,
        require_examples="--no-examples" not in a.extra,
        vocabulary={a.extra[i + 1] for i, x in enumerate(a.extra)
                    if x == "-t"} or None,
    )
    k += 1
    tag = f"{k:03d}"
    (logdir / f"{tag}.prompt.txt").write_text(prompt)
    shown = re.findall(r"^\[Paper \d+\]\nTitle: (.*)$", prompt, re.M)
    if shown != [d.paper.title for d in held]:
        print(f"[{a.label}] predicted batch differs from the prompt; stop")
        print(shown, [d.paper.title for d in held])
        sys.exit(3)
    vocab = vocabulary(prompt)
    cats = "## Category (exactly one per paper)" in prompt
    before = screened_by(s)
    argv = [
        "uv", "run", "--project", WT, "scholar", "llm", "classify",
        a.session, "--second-screen",
    ]
    argv += ["--sample", a.sample] if a.sample else ["--over", a.over]
    argv += ["-m", a.model, "-n", str(a.n), "--no-enrich"] + a.extra
    env = dict(os.environ, COLUMNS="400")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    t0 = time.monotonic()
    with open(logdir / f"{tag}.out", "w") as out, open(
        logdir / f"{tag}.err", "w"
    ) as err:
        rc = subprocess.run(argv, stdout=out, stderr=err, env=env).returncode
    wall = round(time.monotonic() - t0, 2)
    total_wall += wall
    cmds += 1
    text = (logdir / f"{tag}.out").read_text() + (
        logdir / f"{tag}.err"
    ).read_text()
    after = screened_by(load())
    new = [
        pid for pid in after
        if len(after[pid]) > len(before.get(pid, []))
    ]
    held_ids = [get_paper_id(d.paper) for d in held]
    run = {
        "condition": a.label,
        "cmd_no": k,
        "command": " ".join(
            ["scholar"] + argv[5:]
        ),
        "start": started,
        "wall_seconds": wall,
        "exit_status": rc,
        "papers_held": len(held_ids),
        "papers_screened": len(new),
        "held_ids": held_ids,
        "screened_ids": new,
        "unexpected_screened": [x for x in new if x not in held_ids],
        "tally_line": grab(r"^\s*(Requests: .*)$", text),
        "prompt_version": grab(r"Prompt version: (\S+)", text),
        "left_to_screen": grab(r"Left to screen: (.*)$", text),
        "prompt_file": str(logdir / f"{tag}.prompt.txt"),
    }
    with runs_file.open("a") as f:
        f.write(json.dumps(run, ensure_ascii=False) + "\n")
    with held_file.open("a") as f:
        for d in held:
            ab, cut = carried(d.paper)
            f.write(
                json.dumps(
                    {
                        "condition": a.label,
                        "cmd_no": k,
                        "id": get_paper_id(d.paper),
                        "screened": get_paper_id(d.paper) in new,
                        "wall_seconds": wall,
                        "request_started": started,
                        "abstract": ab,
                        "abstract_truncated": cut,
                        "abstract_in_prompt": ab in prompt,
                        "vocabulary": vocab,
                        "categories_offered": cats,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    print(
        f"[{a.label}] cmd {k} start {started} wall {wall}s exit {rc} "
        f"held {len(held_ids)} screened {len(new)} | {run['tally_line']} | "
        f"left {run['left_to_screen']}",
        flush=True,
    )
    if rc != 0 or (not new and not a.sample):
        print(f"[{a.label}] exit {rc}, {len(new)} screened; stop")
        break
