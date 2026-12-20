"""Measure `llm synthesize` with tools against `--no-tools` (issue #811).

Usage, with the Python of scholar's environment (the checkout's modules
tangled, or an installed scholar):

    python doc/eval/synthesis-tools/measure.py SESSION MODEL SCRATCH \
        [--format markdown|latex] [--prices IN,OUT] [--from DATA_DIR] \
        [-- SYNTHESIZE_OPTION ...]

SESSION is a session's name: the file DATA_DIR/review_sessions/SESSION.json
(DATA_DIR is scholar's data directory, SCHOLAR_DATA_DIR or the default)
and the author's notes beside it, DATA_DIR/paper_notes.json, are copied
into SCRATCH, once for each arm, and only read where they are. SCRATCH
must be new or empty. Each arm runs on its own copy with its own empty
cache (SCHOLAR_DATA_DIR and SCHOLAR_CACHE_DIR under SCRATCH/tools and
SCRATCH/plain), so neither sees the other's sections, and both run with
--no-enrich, so that the only requests are the model's and, with tools,
the open-access full texts the model reads (fetched as on a first run;
--no-fetch after -- keeps the tools to the empty cache).

The run with tools writes its synthesis with -o, and so its record,
SCRATCH/tools/synthesis.evidence.json (#810), which holds every
conversation's model and tool calls, tokens, texts read, refused
submissions by kind, whether it was told to submit, and the estimate
made before the run (#811). The run without tools keeps no record, so
it runs in a process of this script that counts the tokens of every
model call the synthesis makes (`plain-run`, below) and writes them to
SCRATCH/plain/usage.json; nothing else of the run is changed.

The options after -- go to both runs, except the reading's own
(--max-read, --max-tool-calls, --context-window, --no-fetch), which go
to the run with tools only, since --no-tools refuses them.

The table is printed and written to SCRATCH/table.md: a row per
conversation of the run with tools, the abstract's request, the run's
total with the estimate's floor and ceiling beside it, and the run
without tools. The cost is the tokens at the estimate's prices (the
measured model's, or --prices), all input at the input price, without
the prompt cache, as the estimate is; the cache's tokens are shown
apart. The logs of the runs are SCRATCH/tools/run.log and
SCRATCH/plain/run.log.

Offline it sends nothing; the runs send what the synthesis sends, to
the model and for the full texts. The tests run `table` and `plain-run`
on scripted runs (scholar's llm_review.nw, sec:synthesis-measured-run).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS_ONLY = {"--max-read": 1, "--max-tool-calls": 1,
              "--context-window": 1, "--no-fetch": 0}
REFUSAL_KINDS = ("citation", "quotation", "title", "empty")


def split_options(options: list[str]) -> tuple[list[str], list[str]]:
    """The options of both runs and those of the run with tools only."""
    both, tools = [], []
    position = 0
    while position < len(options):
        option = options[position]
        name = option.split("=", 1)[0]
        if name in TOOLS_ONLY:
            width = 0 if "=" in option else TOOLS_ONLY[name]
            tools.extend(options[position:position + 1 + width])
            position += 1 + width
        else:
            both.append(option)
            position += 1
    return both, tools


def copy_session(name: str, source: Path, data_dir: Path) -> None:
    """Copy the session `name` and the author's notes from `source`."""
    sessions = data_dir / "review_sessions"
    sessions.mkdir(parents=True)
    shutil.copy2(source / "review_sessions" / f"{name}.json",
                 sessions / f"{name}.json")
    notes = source / "paper_notes.json"
    if notes.exists():
        shutil.copy2(notes, data_dir / "paper_notes.json")


def arm_environment(arm: Path) -> dict:
    """The environment of a run on the copies under `arm`."""
    return dict(os.environ, SCHOLAR_DATA_DIR=str(arm / "data"),
                SCHOLAR_CACHE_DIR=str(arm / "cache"), COLUMNS="300",
                NO_COLOR="1")


def run(command: list[str], arm: Path) -> int:
    """Run `command` in the environment of `arm`, its output in
    arm/run.log; its exit status."""
    with open(arm / "run.log", "w") as log:
        log.write(json.dumps({"command": command}) + "\n")
        log.flush()
        return subprocess.run(command, env=arm_environment(arm), stdout=log,
                              stderr=subprocess.STDOUT).returncode


def plain_run(usage_path: Path, arguments: list[str]) -> int:
    """Run scholar with `arguments` in this process, counting the tokens
    of every model the synthesis looks up; write them to `usage_path`.

    The count wraps the `llm` package that `scholar.llm_review` asks for
    its model (the module's `llm`, as the tests set it): every response
    of the model's `prompt` is kept, and its usage read at the end
    (`scholar.llm_review.response_usage`)."""
    import llm

    import scholar.llm_review as llm_review
    from scholar.cli import main

    responses = []

    class Counted:
        """A model whose responses are kept."""

        def __init__(self, model):
            self._model = model

        def __getattr__(self, name):
            return getattr(self._model, name)

        def prompt(self, *args, **options):
            response = self._model.prompt(*args, **options)
            responses.append(response)
            return response

    class Counting:
        """The llm package, its models counted."""

        def __getattr__(self, name):
            return getattr(llm, name)

        def get_model(self, *args, **options):
            return Counted(llm.get_model(*args, **options))

    llm_review.llm = Counting()
    status = 0
    saved_argv = sys.argv
    sys.argv = ["scholar", *arguments]
    try:
        main()
    except SystemExit as end:
        status = end.code if isinstance(end.code, int) else (
            0 if end.code is None else 1)
    finally:
        sys.argv = saved_argv
        total = llm_review.TokenUse()
        for response in responses:
            total = total.plus(llm_review.response_usage(response))
        usage_path.write_text(json.dumps({
            "model_calls": len(responses),
            "tokens": llm_review.token_record(total),
            "exit": status,
        }, indent=2) + "\n")
    return status


def cost(tokens: dict, prices) -> float | None:
    """The US dollars of `tokens` at `prices`, all input at the input
    price; None without prices or tokens."""
    if prices is None or tokens.get("input") is None:
        return None
    from scholar.llm_review import priced

    return priced(tokens["input"], tokens.get("output") or 0, prices)


def number(value) -> str:
    """A count for the table; a dash when not reported."""
    return "-" if value is None else f"{value:,}"


def dollars(value) -> str:
    """Dollars for the table; "unknown" without prices."""
    return "unknown" if value is None else f"US${value:,.4f}"


def refusal_counts(record: dict) -> list[str]:
    """The refused submissions of `record` that had each kind of
    problem; "?" for a record made before the kinds were kept."""
    if "refusals" not in record:
        return ["?"] * len(REFUSAL_KINDS)
    return [str(sum(kind in kinds for kinds in record["refusals"]))
            for kind in REFUSAL_KINDS]


HEADER = ["arm", "part", "tokens in", "tokens out", "cache read",
          "cache written", "cost", "model calls", "tool calls",
          "full texts read", *(f"refused: {kind}" for kind in REFUSAL_KINDS),
          "stop reached", "estimate floor", "estimate ceiling"]


def table(evidence: dict, plain: dict | None, prices=None) -> str:
    """The Markdown table of a measured run: the record `evidence` of the
    run with tools, the counts `plain` of the run without, at `prices`
    (the estimate's when None)."""
    estimate = evidence.get("estimate") or {}
    if prices is None and estimate.get("prices"):
        prices = (estimate["prices"]["input"], estimate["prices"]["output"])
    rows = []
    records = evidence["sections"] + [evidence["conclusion"]]
    totals = {"input": None, "output": None, "cache_read": None,
              "cache_written": None}
    calls = tools = 0
    texts = set()
    refused = [0] * len(REFUSAL_KINDS)
    stops = []
    for record in records:
        tokens = record["tokens"]
        reused = bool(record.get("reused"))
        counts = refusal_counts(record)
        rows.append([
            "tools",
            record["title"] + (" (reused, not paid)" if reused else ""),
            *(number(tokens[name]) for name in totals),
            dollars(cost(tokens, prices)), str(record["model_calls"]),
            str(len(record["calls"])), str(len(record["read_from"])),
            *counts, record.get("told_to_submit") or "no", "", ""])
        if reused:
            continue
        for name in totals:
            if tokens[name] is not None:
                totals[name] = (totals[name] or 0) + tokens[name]
        calls += record["model_calls"]
        tools += len(record["calls"])
        texts.update(record["read_from"])
        refused = [total + (int(count) if count != "?" else 0)
                   for total, count in zip(refused, counts)]
        if record.get("told_to_submit"):
            stops.append(record["told_to_submit"])
    if "abstract" in evidence:
        tokens = evidence["abstract"]["tokens"]
        rows.append(["tools", "report abstract",
                     *(number(tokens[name]) for name in totals),
                     dollars(cost(tokens, prices)),
                     str(evidence["abstract"]["model_calls"]), "0", "0",
                     *["0"] * len(REFUSAL_KINDS), "no", "", ""])
        for name in totals:
            if tokens[name] is not None:
                totals[name] = (totals[name] or 0) + tokens[name]
        calls += evidence["abstract"]["model_calls"]

    def bound(name):
        if not estimate:
            return "none"
        tokens = estimate[name]
        return (f"{tokens['input']:,} in, {tokens['output']:,} out, "
                f"{dollars(cost(tokens, prices))}")

    rows.append(["tools", "total paid", *(number(totals[name])
                                          for name in totals),
                 dollars(cost(totals, prices)), str(calls), str(tools),
                 str(len(texts)), *(str(n) for n in refused),
                 ", ".join(sorted(set(stops))) or "no",
                 bound("floor"), bound("ceiling")])
    if plain is not None:
        tokens = plain["tokens"]
        rows.append(["no tools", "total paid",
                     *(number(tokens[name]) for name in totals),
                     dollars(cost(tokens, prices)),
                     str(plain["model_calls"]), "0", "0",
                     *["-"] * len(REFUSAL_KINDS), "no", "", ""])
    lines = ["| " + " | ".join(HEADER) + " |",
             "|" + "---|" * len(HEADER)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def measure(session: str, model: str, scratch: Path, *, source: Path,
            output_format: str, prices: str | None,
            options: list[str]) -> str:
    """Run both arms on copies of `session` and return the table."""
    if scratch.exists() and any(scratch.iterdir()):
        raise SystemExit(f"{scratch} is not empty")
    both, tools_only = split_options(options)
    suffix = ".tex" if output_format == "latex" else ".md"
    priced_by = ["--prices", prices] if prices else []
    common = ["llm", "synthesize", session, "-m", model, "-f",
              output_format, "--no-enrich"]
    tools_arm, plain_arm = scratch / "tools", scratch / "plain"
    for arm in (tools_arm, plain_arm):
        copy_session(session, source, arm / "data")
    tools_status = run([sys.executable, "-m", "scholar", *common, "-o",
                        str(tools_arm / f"synthesis{suffix}"), *priced_by,
                        *both, *tools_only], tools_arm)
    plain_status = run([sys.executable, __file__, "plain-run",
                        str(plain_arm / "usage.json"), "--", *common,
                        "--no-tools", "-o",
                        str(plain_arm / f"synthesis{suffix}"), *both],
                       plain_arm)
    evidence_path = tools_arm / "synthesis.evidence.json"
    if tools_status != 0 or not evidence_path.exists():
        raise SystemExit(f"the run with tools failed ({tools_status}); see "
                         f"{tools_arm / 'run.log'}")
    plain = json.loads((plain_arm / "usage.json").read_text())
    if plain_status != 0:
        print(f"the run without tools failed ({plain_status}); see "
              f"{plain_arm / 'run.log'}", file=sys.stderr)
    price_pair = (tuple(float(part) for part in prices.split(","))
                  if prices else None)
    text = (f"Session {session}, model {model}, format {output_format}.\n\n"
            + table(json.loads(evidence_path.read_text()),
                    plain if plain_status == 0 else None, price_pair))
    (scratch / "table.md").write_text(text)
    return text


def main(argv: list[str]) -> int:
    if argv[:1] == ["plain-run"]:
        usage, separator, *arguments = argv[1:]
        assert separator == "--"
        return plain_run(Path(usage), arguments)
    options = []
    if "--" in argv:
        options = argv[argv.index("--") + 1:]
        argv = argv[:argv.index("--")]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("session")
    parser.add_argument("model")
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--format", default="markdown",
                        choices=("markdown", "latex"))
    parser.add_argument("--prices")
    parser.add_argument("--from", dest="source", type=Path)
    arguments = parser.parse_args(argv)
    if arguments.source is None:
        from scholar.notes import get_data_dir

        arguments.source = get_data_dir()
    print(measure(arguments.session, arguments.model, arguments.scratch,
                  source=arguments.source,
                  output_format=arguments.format, prices=arguments.prices,
                  options=options), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
