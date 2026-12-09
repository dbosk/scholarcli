"""Classify the sampled papers in one arm, one paper per scholar run.

Usage: python run_arm.py ARM SAMPLE.json SCRATCH LOGDIR {pilot|rest|all|first:N}

ARM is B (no tools: `--ids FILE -n 1`) or C (`--tools --paper-id`).
Both use --no-examples (zero-shot: the prompt shows no examples, though
the sessions hold papers the user decided, see sample 3 in README.md;
before issue #605 arm C's label_examples tool could still show decided
papers) and --no-enrich (no abstract lookups: no requests but the
model's).
Each arm has its own session copies and cache under SCRATCH
(dataB/cacheB, dataC/cacheC). The output of every run is kept in
LOGDIR/ARM/NN.log with a header line of JSON: paper, command, exit
status and wall time. A paper whose log exists is not run again.

A sample entry may carry "extra_options": {"B": [...], "C": [...]},
options for that paper only (e.g. --without-abstract for a paper with
no abstract). With CLEAN_BACKUPS=1 in the environment, the session
copies' *.json.bak files are deleted after each run (scratch space).
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

COMMON = ["--no-examples", "--no-enrich"]


def command(arm: str, session: str, paper_id: str, scratch: Path) -> list[str]:
    if arm == "B":
        ids = scratch / "ids" / (paper_id.replace("/", "_").replace(":", "_") + ".txt")
        ids.parent.mkdir(exist_ok=True)
        ids.write_text(paper_id + "\n")
        return ["scholar", "llm", "classify", session, "--ids", str(ids),
                "-n", "1", *COMMON]
    return ["scholar", "llm", "classify", session, "--tools",
            "--paper-id", paper_id, *COMMON]


def main(arm, sample_path, scratch, logdir, which):
    scratch = Path(scratch)
    out = Path(logdir) / arm
    out.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        SCHOLAR_DATA_DIR=str(scratch / f"data{arm}"),
        SCHOLAR_CACHE_DIR=str(scratch / f"cache{arm}"),
        COLUMNS="300",
        NO_COLOR="1",
    )
    papers = json.loads(Path(sample_path).read_text())["papers"]
    for number, paper in enumerate(papers, 1):
        if which == "pilot" and not paper["pilot"]:
            continue
        if which == "rest" and paper["pilot"]:
            continue
        if which.startswith("first:") and number > int(which[6:]):
            continue
        log = out / f"{number:02d}.log"
        if log.exists():
            continue
        cmd = command(arm, paper["session"], paper["paper_id"], scratch)
        cmd += paper.get("extra_options", {}).get(arm, [])
        start = time.monotonic()
        run = subprocess.run(cmd, env=env, capture_output=True, text=True,
                             timeout=1800)
        seconds = round(time.monotonic() - start, 1)
        header = {"n": number, "arm": arm, "session": paper["session"],
                  "paper_id": paper["paper_id"], "command": cmd,
                  "exit": run.returncode, "seconds": seconds}
        log.write_text(json.dumps(header) + "\n" + run.stdout
                       + "\n--- stderr ---\n" + run.stderr)
        if os.environ.get("CLEAN_BACKUPS") == "1":
            for backup in (scratch / f"data{arm}" / "review_sessions").glob(
                "*.json.bak"
            ):
                backup.unlink()
        print(arm, number, paper["paper_id"], "exit", run.returncode,
              f"{seconds}s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
