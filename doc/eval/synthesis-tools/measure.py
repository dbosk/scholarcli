"""Measure `llm synthesize` with tools against `--no-tools` (issue #811).

Usage, with the Python of scholar's environment (the checkout's modules
tangled, or an installed scholar):

    python doc/eval/synthesis-tools/measure.py SESSION MODEL SCRATCH \
        [--format markdown|latex] [--prices IN,OUT] [--from DATA_DIR] \
        [--texts-from CACHE_DIR] [-- SYNTHESIZE_OPTION ...]

SESSION names a session as `scholar` takes it (a name, a query, or a
file name in the sessions directory), resolved in DATA_DIR (scholar's
data directory, SCHOLAR_DATA_DIR or the default, or --from). Its file
and the author's notes beside it, DATA_DIR/paper_notes.json, are copied
into SCRATCH, once for each arm, and only read where they are. SCRATCH
must be new or empty. Each arm runs on its own copy with its own cache
(SCHOLAR_DATA_DIR and SCHOLAR_CACHE_DIR under SCRATCH/tools and
SCRATCH/plain), so neither sees the other's sections, and both run with
--no-enrich, so that the only requests are the model's and, with tools,
the open-access full texts the model reads.

The cache of the run with tools starts empty, so without --texts-from it
reads only the texts it can fetch open-access now, and with --no-fetch
after -- none. --texts-from CACHE_DIR (scholar's cache directory, as
SCHOLAR_CACHE_DIR names it) first copies into it the cached full texts
of the session's kept papers, and only theirs, found as scholar finds
them (`copy-texts`, below); CACHE_DIR is only read. A PDF that scholar
finds only through a cached Unpaywall answer is not copied, since that
answer is in a database of the cache, not a file of the paper's;
SCRATCH/tools/texts.json says how many kept papers have a usable text
in the copy.

The run with tools writes its synthesis with -o, and so its record,
SCRATCH/tools/synthesis.evidence.json (#810), which holds every
conversation's model and tool calls, tokens, texts read, refused
submissions by kind, whether it was told to submit, and the estimate
made before the run (#811). The run without tools keeps no record, so
it runs in a process of this script that counts the tokens of every
model call the synthesis makes (`plain-run`, below) and writes them to
SCRATCH/plain/usage.json; nothing else of the run is changed.

The options after -- go to both runs, except the reading's own
(--max-read, --max-tool-calls, --context-window, --no-fetch) and
--prices, which go to the run with tools only, since --no-tools refuses
them. A run that fails fails the script, after the table of what was
measured is written.

The table is printed and written to SCRATCH/table.md: a row per
conversation of the run with tools, the abstract's request, the run's
total with the estimate's floor and ceiling beside it, and the run
without tools. The cost is the tokens at the estimate's prices (the
measured model's, or --prices), all input at the input price, without
the prompt cache, as the estimate is; the cache's tokens are shown
apart. The logs of the runs are SCRATCH/tools/run.log and
SCRATCH/plain/run.log.

The downloads of the run with tools are scholar's own (#843): a link a
publisher refuses with a plain HTTP 403 is tried once more with the
User-Agent of the setting pdf.retry_user_agent (or the variable
SCHOLAR_PDF_RETRY_USER_AGENT), if one is set, and never after a bot
protection. Both runs inherit this process's environment and read the
configuration file as scholar does, so the script needs no option for
it. The column "fetched by the retry" counts the texts read whose
download needed that agent (the record's `fetched_with`).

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
              "--context-window": 1, "--no-fetch": 0, "--prices": 1}
REFUSAL_KINDS = ("citation", "quotation", "latex", "title", "empty")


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


def session_file(argument: str, source: Path) -> Path:
    """The session file that `argument` names in the data directory
    `source`, as scholar resolves it (`resolve_session_argument`)."""
    from scholar.review import SESSIONS_DIR, resolve_session_argument

    if not (source / SESSIONS_DIR).is_dir():
        raise SystemExit(f"{source} has no {SESSIONS_DIR} directory")
    saved = os.environ.get("SCHOLAR_DATA_DIR")
    os.environ["SCHOLAR_DATA_DIR"] = str(source)
    try:
        found = resolve_session_argument(argument)
    finally:
        if saved is None:
            del os.environ["SCHOLAR_DATA_DIR"]
        else:
            os.environ["SCHOLAR_DATA_DIR"] = saved
    if found is None:
        raise SystemExit(f"no session {argument!r} in {source}")
    return found


def copy_session(session: Path, source: Path, data_dir: Path) -> None:
    """Copy the session file `session` and the author's notes of the
    data directory `source` into `data_dir`."""
    from scholar.notes import NOTES_FILE
    from scholar.review import SESSIONS_DIR

    sessions = data_dir / SESSIONS_DIR
    sessions.mkdir(parents=True)
    shutil.copy2(session, sessions / session.name)
    notes = source / NOTES_FILE
    if notes.exists():
        shutil.copy2(notes, data_dir / NOTES_FILE)


def copy_texts(session_name: str, source: Path) -> dict:
    """Copy from the cache directory `source` into this process's cache
    (SCHOLAR_CACHE_DIR) the cached full texts of the kept papers of the
    session `session_name`; how many papers, files copied, and kept
    papers with a usable text after the copy.

    The places are scholar's own (`scholar.pdf`): those of a PDF
    imported for a DOI, of the PDF a recorded download for the DOI
    names, of Europe PMC's XML, and of a PDF downloaded from the
    record's links, for the record and the versions it links to; with
    each PDF or XML its text and its import record. Each is asked of
    this cache and the file at the same place under `source` copied, so
    that `source` is only read. A PDF found only through a cached
    Unpaywall answer is not found so. The file a download record names
    is taken only when it is a bare file name, so that a record cannot
    send a read or a write outside the two caches' PDF directories."""
    from scholar.cache import get_cache_dir
    from scholar.pdf import (
        doi_download_record_path, doi_pdf_paths, europepmc_xml_path,
        get_cached_pdf_path, get_pdf_cache_dir, import_record_path,
        pdf_text_path,
    )
    from scholar.review import DecisionStatus, load_session
    from scholar.textsearch import cached_full_text, known_versions

    target = get_cache_dir()
    session = load_session(session_name, strict=True)
    kept = [decision.paper for decision in session.decisions
            if decision.status == DecisionStatus.KEPT]
    copied = []

    def bring(path: Path) -> bool:
        origin = source / path.relative_to(target)
        if not path.exists() and origin.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, path)
            copied.append(path)
        return path.exists()

    def text(value):
        return value.strip() if isinstance(value, str) and value.strip() \
            else None

    for paper in kept:
        works = [(text(paper.doi), text(paper.pdf_url), text(paper.url))]
        works += [(text(version["doi"]), text(version["pdf_url"]), None)
                  for version in known_versions(paper)]
        for doi, *links in works:
            files = [get_cached_pdf_path(link) for link in links if link]
            if doi:
                files += doi_pdf_paths(doi)
                files.append(europepmc_xml_path(doi))
                record = doi_download_record_path(doi)
                if bring(record):
                    try:
                        name = json.loads(record.read_text())["file"]
                    except (OSError, ValueError, KeyError, TypeError):
                        name = None
                    if (isinstance(name, str) and name
                            and Path(name).name == name):
                        files.append(get_pdf_cache_dir() / name)
            for path in files:
                if bring(path):
                    bring(pdf_text_path(path))
                    bring(import_record_path(path))
    usable = sum(cached_full_text(paper, pdf_sha256=False).usable
                 for paper in kept)
    return {"kept": len(kept), "files": len(copied), "usable": usable}


def arm_environment(arm: Path) -> dict:
    """The environment of a run on the copies under `arm`."""
    return dict(os.environ, SCHOLAR_DATA_DIR=str(arm / "data"),
                SCHOLAR_CACHE_DIR=str(arm / "cache"), COLUMNS="300",
                NO_COLOR="1")


def run(command: list[str], arm: Path, log_name: str = "run.log") -> int:
    """Run `command` in the environment of `arm`, its output in
    arm/`log_name`; its exit status."""
    with open(arm / log_name, "w") as log:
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
        total = llm_review.TokenTally()
        for response in responses:
            total.add(llm_review.response_usage(response))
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


def token_cells(spent) -> list[str]:
    """The table's four token counts of `spent` (a `TokenTally`), input and
    output with how many requests reported them when some did not."""
    def partial(reported):
        return "" if reported in (0, spent.calls) else (
            f" (reported for {reported} of {spent.calls} requests)")

    use = spent.use
    return [number(use.input) + partial(spent.input_reported),
            number(use.output) + partial(spent.output_reported),
            number(use.cache_read), number(use.cache_written)]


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
          "full texts read", "fetched by the retry",
          *(f"refused: {kind}" for kind in REFUSAL_KINDS),
          "stop reached", "estimate floor", "estimate ceiling"]


def retried(read_from: dict) -> set:
    """The papers of `read_from` (a conversation's texts read) whose
    text the retry's User-Agent (pdf.retry_user_agent) downloaded."""
    return {key for key, entry in read_from.items()
            if entry.get("fetched_with")}


def table(evidence: dict, plain: dict | None, prices=None) -> str:
    """The Markdown table of a measured run: the record `evidence` of the
    run with tools, the counts `plain` of the run without, at `prices`
    (the estimate's when None)."""
    from scholar.llm_review import TokenTally, spent_of

    estimate = evidence.get("estimate") or {}
    if prices is None and estimate.get("prices"):
        prices = (estimate["prices"]["input"], estimate["prices"]["output"])
    rows = []
    records = evidence["sections"] + [evidence["conclusion"]]
    paid = TokenTally()
    tools = 0
    texts, by_retry = set(), set()
    refused = [0] * len(REFUSAL_KINDS)
    stops = []
    for record in records:
        tokens = record["tokens"]
        reused = bool(record.get("reused"))
        counts = refusal_counts(record)
        rows.append([
            "tools",
            record["title"] + (" (reused, not paid)" if reused else ""),
            *token_cells(spent_of(record)),
            dollars(cost(tokens, prices)), str(record["model_calls"]),
            str(len(record["calls"])), str(len(record["read_from"])),
            str(len(retried(record["read_from"]))),
            *counts, record.get("told_to_submit") or "no", "", ""])
        if reused:
            continue
        paid.join(spent_of(record))
        tools += len(record["calls"])
        texts.update(record["read_from"])
        by_retry.update(retried(record["read_from"]))
        refused = [total + (int(count) if count != "?" else 0)
                   for total, count in zip(refused, counts)]
        if record.get("told_to_submit"):
            stops.append(record["told_to_submit"])
    if "abstract" in evidence:
        tokens = evidence["abstract"]["tokens"]
        rows.append(["tools", "report abstract",
                     *token_cells(spent_of(evidence["abstract"])),
                     dollars(cost(tokens, prices)),
                     str(evidence["abstract"]["model_calls"]), "0", "0", "0",
                     *["0"] * len(REFUSAL_KINDS), "no", "", ""])
        paid.join(spent_of(evidence["abstract"]))

    def bound(name):
        if not estimate:
            return "none"
        tokens = estimate[name]
        return (f"{tokens['input']:,} in, {tokens['output']:,} out, "
                f"{dollars(cost(tokens, prices))}")

    rows.append(["tools", "total paid", *token_cells(paid),
                 dollars(cost(paid.use._asdict(), prices)), str(paid.calls),
                 str(tools),
                 str(len(texts)), str(len(by_retry)),
                 *(str(n) for n in refused),
                 ", ".join(sorted(set(stops))) or "no",
                 bound("floor"), bound("ceiling")])
    if plain is not None:
        tokens = plain["tokens"]
        rows.append(["no tools", "total paid",
                     *token_cells(spent_of(plain)),
                     dollars(cost(tokens, prices)),
                     str(plain["model_calls"]), "0", "0", "0",
                     *["-"] * len(REFUSAL_KINDS), "no", "", ""])
    lines = ["| " + " | ".join(HEADER) + " |",
             "|" + "---|" * len(HEADER)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def measure(session: str, model: str, scratch: Path, *, source: Path,
            output_format: str, prices: str | None, options: list[str],
            texts_from: Path | None = None) -> tuple[str, list[str]]:
    """Run both arms on copies of `session` and return the table and
    what failed; the table is also written to SCRATCH/table.md."""
    if scratch.exists() and any(scratch.iterdir()):
        raise SystemExit(f"{scratch} is not empty")
    found = session_file(session, source)
    session = found.stem
    both, tools_only = split_options(options)
    suffix = ".tex" if output_format == "latex" else ".md"
    priced_by = ["--prices", prices] if prices else []
    common = ["llm", "synthesize", session, "-m", model, "-f",
              output_format, "--no-enrich"]
    tools_arm, plain_arm = scratch / "tools", scratch / "plain"
    for arm in (tools_arm, plain_arm):
        copy_session(found, source, arm / "data")
    failed = []
    texts = None
    if texts_from is not None:
        if run([sys.executable, __file__, "copy-texts", session,
                str(texts_from), str(tools_arm / "texts.json")], tools_arm,
               "texts.log") != 0:
            raise SystemExit("copying the texts failed; see "
                             f"{tools_arm / 'texts.log'}")
        texts = json.loads((tools_arm / "texts.json").read_text())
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
    usage = plain_arm / "usage.json"
    plain = json.loads(usage.read_text()) if usage.exists() else None
    if plain_status != 0 or plain is None:
        failed.append(f"the run without tools failed ({plain_status}); see "
                      f"{plain_arm / 'run.log'}")
        plain = None
    price_pair = (tuple(float(part) for part in prices.split(","))
                  if prices else None)
    head = f"Session {session}, model {model}, format {output_format}"
    head += ("; full texts from the cache copied: "
             f"{texts['usable']} of {texts['kept']} kept papers have a "
             "usable text" if texts is not None
             else "; full texts: only what the run could fetch")
    text = (head + ".\n\n"
            + table(json.loads(evidence_path.read_text()), plain,
                    price_pair))
    (scratch / "table.md").write_text(text)
    return text, failed


def main(argv: list[str]) -> int:
    if argv[:1] == ["plain-run"]:
        usage, separator, *arguments = argv[1:]
        assert separator == "--"
        return plain_run(Path(usage), arguments)
    if argv[:1] == ["copy-texts"]:
        session, source, written = argv[1:]
        Path(written).write_text(json.dumps(
            copy_texts(session, Path(source)), indent=2) + "\n")
        return 0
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
    parser.add_argument("--texts-from", type=Path)
    arguments = parser.parse_args(argv)
    if arguments.source is None:
        from scholar.notes import get_data_dir

        arguments.source = get_data_dir()
    text, failed = measure(
        arguments.session, arguments.model, arguments.scratch,
        source=arguments.source, output_format=arguments.format,
        prices=arguments.prices, options=options,
        texts_from=arguments.texts_from)
    print(text, end="")
    for failure in failed:
        print(failure, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
