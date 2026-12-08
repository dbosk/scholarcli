# `llm classify` with and without tools (issue #580)

The evaluation behind `llm classify` reading each paper with tools by
default (issue #580; `src/scholar/llmtools.nw`,
`sec:llmtools-each-paper`). It ran on 2026-12-08, before #580, when the
tools were the opt-in `--tools` of #564. The results are in
`RESULTS.md`.

## Design

Three arms classify the same papers:

- **A**: the decision stored in the session. In samples 1 and 2 this is
  the old classifier's. In sample 3 it is also agent and human decisions.
- **B**: the classifier of the time without tools, one paper per run
  (`--ids FILE -n 1`).
- **C**: the classifier with tools (`--tools --paper-id ID`).

B and C used the model `anthropic/claude-sonnet-5-5` with
`--no-examples --no-enrich`. Each arm ran on its own copies of the
sessions and its own scratch cache (`run_arm.py`), so the two arms
never saw each other's decisions or lookups.

Three samples, all from the review sessions named in the scripts
(`insecure-code`, `insecure-code-recent`,
`insecure-code-recent-fulltext`, `insecure-code-newer`,
`insecure-code-newer-chain`):

1. 40 random unreviewed classifier decisions, kept and discarded
   (`sample.py`, seed 20261208).
2. 32 random unreviewed classifier decisions whose paper has a usable
   cached full text, leaving out sample 1
   (`fulltext/sample_fulltext.py`).
3. 23 hard papers (`hard/sample_hard.py`, then
   `hard/add_review_list.py`). They are the papers the user decided,
   the papers whose stored reason calls them borderline, and the
   user's list of papers to review again. That list is the user's own
   selection, so it is not shipped: the script reads it from a JSON
   file given as its last argument.

Each sample was graded by one blind judge, a Fable agent working to
`judge-brief.md`. The judge saw only the redacted input and the papers'
texts. The three classifications were shown as A/B/C in an order
shuffled per paper, and sentences that tell how a classification was
made were removed (`redact.py`). The judge decided each paper first and
then graded each classification's verdict, category and claims about
the paper.

## Which script made what

| Step | Script | Output (not in the repository) |
|---|---|---|
| draw sample 1 | `sample.py SESSIONS_DIR OUT.json` | `sample.json` |
| copy the cached texts into a scratch cache | `copy_fulltexts.py` | `fulltexts.json` |
| draw sample 2 (draws and copies) | `fulltext/sample_fulltext.py` | `fulltext/sample.json`, `fulltext/fulltexts.json` |
| draw sample 3 | `hard/sample_hard.py`, `hard/add_review_list.py` | `hard/sample.json`, `hard/fulltexts.json`, the references in `hard/key/` |
| run arms B and C | `run_arm.py ARM SAMPLE SCRATCH LOGDIR WHICH` | `logs/B/NN.log`, `logs/C/NN.log` |
| collect tokens, tool calls, cost and decisions | `parse_runs.py` | `runs.jsonl` |
| summarise one sample | `summarize.py` (sample 3 also `hard/summarize_hard.py`) | `summary.md` |
| blind the judge's input | `make_judge.py`, then `redact.py` | `judge/judge-input-redacted.jsonl`, `key/judge-key.json` |
| judge | a Fable agent with `judge-brief.md` (`$EVAL_DIR` is the directory of the working files, `<DIR>` the sample's `judge/`) | `judge-out/<sample>.jsonl` |
| unblind | `judge-out/unblind.py GRADES.jsonl KEY.json` | the counts in `RESULTS.md` |

The scripts that use scholar (`copy_fulltexts.py` and the three
`sample_*`/`add_review_list.py`) run with scholar's Python and with
`SCHOLAR_CACHE_DIR` set to a scratch cache. They read the real PDF
cache but never write to it. `run_arm.py` sets `SCHOLAR_DATA_DIR` and
`SCHOLAR_CACHE_DIR` to the arm's scratch copies.

## What is not here

The samples, the run logs, `runs.jsonl`, the per-sample `summary.md`,
the judges' input and grades, and the keys are not in this directory.
They hold paper texts, abstracts and the sessions' contents, which
stay out of the repository. `RESULTS.md` refers to them by these names.

## Running it again after #580

`run_arm.py` is kept as it ran. Since #580 the classifier reads with
tools by default, so arm B needs `--no-tools` added to its command, or
it becomes a second arm C. Arm C's `--tools` is now a no-op.
