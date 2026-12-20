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
        [--format markdown|latex] [--prices IN,OUT] [-- OPTION ...]

`SESSION` is the session's name; its file and the author's notes are
copied from scholar's data directory (`--from DIR` names another) into
`SCRATCH`, once for each run, and only read where they are. `SCRATCH`
must be new or empty, on a disk with room for two copies of the
session. Each run has its own empty cache, so the run with tools
downloads the open-access texts it reads, as a first run would
(`-- --no-fetch` keeps it to the empty cache). `--prices` is needed for
a cost in dollars of a model other than `anthropic/claude-sonnet-5-5`.
Options after `--` go to both runs (`-t`, `--ignore-grouping`, ...),
the reading's own (`--max-read`, `--max-tool-calls`,
`--context-window`, `--no-fetch`) to the run with tools only.

It writes:

| file | what |
|---|---|
| `SCRATCH/table.md` | the table, also printed |
| `SCRATCH/tools/synthesis.md` (`.tex`), `synthesis.evidence.json` | the synthesis with tools and its record |
| `SCRATCH/plain/synthesis.md` (`.tex`), `usage.json` | the synthesis without tools and its counted tokens |
| `SCRATCH/*/run.log` | each run's output |

The table has a row per conversation of the run with tools (its tokens,
cost, model and tool calls, full texts read, refused submissions by
kind: citation, quotation, title, empty; whether it was told to submit),
the abstract's request, the run's total with the estimate's floor and
ceiling, and the total of the run without tools. The cost is without
the prompt cache, as the estimate is; the cache's tokens are in their
own columns.

The sessions' contents, the syntheses and the records hold the review's
papers and texts and stay out of the repository. The table, the
session's name, the model and the command go here when the run is made.
