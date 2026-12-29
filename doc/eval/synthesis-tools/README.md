# `llm synthesize` with and without tools (issue #811)

The measured run behind the synthesis's reading limits and its cost
estimate (issue #811; `src/scholar/llm_review.nw`,
`sec:synthesis-estimate` and `sec:synthesis-measured-run`).

**It has not been run yet.** It needs the maintainer's approval of the
session, the model and the cost. Nothing in this directory is a
measurement until its results are added here.

## What it checks

`llm synthesize` reads with tools by default, without a reading budget:
a conversation ends when the model submits, or near the model's context
window, where it is told to submit (#810). Before the run it estimates
the cost as a range (#811):

- the **floor**: every conversation submits in its first model call;
- the **ceiling**: every conversation reads until it is told to submit,
  at 80% of the context window (or until `--max-read` /
  `--max-tool-calls` are spent).

The floor is a floor for the input only; the output at both ends is a
guess. The ceiling is not a bound either: a tokenizer that makes more
characters of a token than the estimate's 3 fits more reads before the
stop, and a model whose plugin reports no input tokens has no stop at
all, so either can carry a run past it.

The estimate rests on guesses, which this run is to check:

| guess | where | value |
|---|---|---|
| characters a token | `llmtools.CHARACTERS_PER_TOKEN` (also the stop's) | 3 |
| reading a model call at the ceiling | `llmtools.READ_PER_CALL` | 20,000 characters |
| tokens written a section or conclusion | `llm_review.SUBMISSION_TOKENS_GUESS` | 2,000 |
| tokens of an abstract | `llm_review.PARAGRAPH_TOKENS_GUESS` | 300 |
| tokens of a response that calls a tool | `llm_review.TOOL_CALL_TOKENS_GUESS` | 100 |
| the stop's share of the window | `llmtools.CONTEXT_SHARE` | 0.8 |
| the window when not given | `llmtools.CONTEXT_WINDOW_FALLBACK` | 200,000 tokens |

The run also says whether the default, no budget, is right: how much
each section read, and whether any section was stopped near the window.

## How to run it

With the Python of scholar's environment, from the checkout (its
modules tangled) or with an installed scholar:

    python doc/eval/synthesis-tools/measure.py SESSION MODEL SCRATCH \
        [--format markdown|latex] [--prices IN,OUT] \
        [--from DATA_DIR] [--texts-from CACHE_DIR] [-- OPTION ...]

`SESSION` names the session as `scholar` takes it (a name, a query or a
file name in the sessions directory), resolved in scholar's data
directory or in `--from DATA_DIR`. Its file and the author's notes are
copied into `SCRATCH`, once for each run, and only read where they are.
`SCRATCH` must be new or empty, on a disk with room for two copies of
the session (and, with `--texts-from`, the copied texts). Each run has
its own cache. `--prices` is needed for a cost in dollars of a model
other than `anthropic/claude-sonnet-5-5`. Options after `--` go to both
runs (`-t`, `--ignore-grouping`, ...); the reading's own (`--max-read`,
`--max-tool-calls`, `--context-window`, `--no-fetch`) and `--prices` go
to the run with tools only, since `--no-tools` refuses them. A run that
fails makes the script exit with status 1, after the table of what was
measured is written.

**Which full texts the run with tools reads.** Its cache starts empty.
Without `--texts-from` it reads only the texts it can fetch open-access
at the time of the run (with `-- --no-fetch`, none), not the
maintainer's imported or cached ones, and the measurement reflects
that. `--texts-from CACHE_DIR` (scholar's cache directory, as
`SCHOLAR_CACHE_DIR` names it) first copies the cached full texts of the
session's kept papers, and no others, into the run's cache: the places
are scholar's own (`scholar.pdf`: an imported PDF of a DOI, the PDF a
recorded download names, Europe PMC's XML, PDFs downloaded from the
record's links, for the record and the versions it links to), each with
its text and import record; `CACHE_DIR` is only read. A PDF that
scholar finds only through a cached Unpaywall answer is not copied, as
that answer is a row of a database, not a file of the paper's. A
download record whose file is not a bare file name is skipped.
`SCRATCH/tools/texts.json` and the table's first line say how many kept
papers have a usable text in the copy.

**A User-Agent for refused downloads.** The model's downloads go
through scholar's one download run (#843): a link that a publisher
refuses with a plain HTTP 403 is tried once more with the User-Agent of
the setting `pdf.retry_user_agent` (or `SCHOLAR_PDF_RETRY_USER_AGENT`),
when one is set; never as the first try and never after a bot
protection or a login form. The runs inherit the script's environment
and read scholar's configuration file, so the script has no option for
it: set the setting, or the variable on the script's command, before
the run.

It writes:

| file | what |
|---|---|
| `SCRATCH/table.md` | the table, also printed |
| `SCRATCH/tools/synthesis.md` (`.tex`), `synthesis.evidence.json` | the synthesis with tools and its record |
| `SCRATCH/plain/synthesis.md` (`.tex`), `usage.json` | the synthesis without tools and its counted tokens |
| `SCRATCH/tools/texts.json`, `texts.log` | with `--texts-from`: the texts copied |
| `SCRATCH/*/run.log` | each run's output |

The table has a row per conversation of the run with tools (its tokens,
cost, model and tool calls, full texts read and how many of them only
the retry's User-Agent could download, refused submissions by
kind: citation, quotation, latex (what LaTeX would read wrongly), title, empty, where "quotation" also counts
LaTeX markup inside a quotation and a quoting command the check cannot
read; whether it was told to submit, and why),
the abstract's request, the run's total with the estimate's floor and
ceiling, and the total of the run without tools. The cost is without
the prompt cache, as the estimate is; the cache's tokens are in their
own columns.

The sessions' contents, the syntheses and the records hold the review's
papers and texts and stay out of the repository. The table, the
session's name, the model and the command go here when the run is made.
