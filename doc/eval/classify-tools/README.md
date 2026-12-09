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

`--no-examples` made B zero-shot, but not quite C. Until issue #605 a
run with tools still let the model call `label_examples`, which showed
decided papers of the session that carry a label, with their verdicts
and reasons, whatever `--no-examples` said. Arm C called it in 2 of the
40 papers of sample 1 (one call each; the tool returned 188 and 142
characters), and in none of the 23 papers of sample 3 or the 32 of
sample 2 (counted by the orchestrator from the runs' records). So the
other 93 of C's 95 readings were zero-shot as intended. No other arm
can call tools. Since #605, `label_examples` in a `--no-examples` run
gives a label's meaning only, so a rerun would make C strictly
zero-shot.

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
| price the runs with the prompt cache (#581) | `cache_cost.py RUNS.jsonl ... [--read X]` | the table below; offline |
| record calls with the prompt cache (run once, 2026-12-09) | `record_cache_usage.py OUT.json [MODEL]` | `OUT.json`: what llm reports for each real request: a question answered after one call of a trivial tool (a read inside the chain), then a follow-up; the run's output is `tests/data/anthropic/cache_usage-2026-12-09.json` |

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

## The prompt cache (issue #581)

`cache_cost.py` prices every paper of the three samples twice, as it
ran and as it would have cost with llm-anthropic's `cache` option (call
1 writes its input at 1.25 times the input price, call k reads the
input of call k-1 and writes the rest). It reads the per-call tokens of
`runs.jsonl` and sends nothing. Its output on the three samples, with
Sonnet 5.5's prices (reads at 0.05 times the input price):

| runs | arm | papers | one call | input, no cache | input, cache | change | per paper, no cache | per paper, cache | smallest first call | longest paper (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| runs.jsonl | B | 40 | 40 | $0.1957 | $0.2446 | +25.0% | $0.0076 | $0.0088 | 2186 | 10.5 |
| runs.jsonl | C | 40 | 28 | $0.4548 | $0.4069 | -10.5% | $0.0150 | $0.0138 | 3655 | 14.4 |
| fulltext/runs.jsonl | B | 32 | 32 | $0.1521 | $0.1901 | +25.0% | $0.0071 | $0.0083 | 1882 | 17.4 |
| fulltext/runs.jsonl | C | 32 | 20 | $0.4687 | $0.3744 | -20.1% | $0.0180 | $0.0150 | 3351 | 21.8 |
| hard/runs.jsonl | B | 23 | 23 | $0.1202 | $0.1503 | +25.0% | $0.0088 | $0.0101 | 2060 | 55.6 |
| hard/runs.jsonl | C | 23 | 7 | $0.6123 | $0.3486 | -43.1% | $0.0325 | $0.0211 | 3529 | 65.8 |

So `llm classify` with tools uses the cache (arm C saves on every
sample) and `--no-tools` does not (arm B, one request a paper, only
writes). With `--read 0.1`, the price on most other models, arm C saves
9.1, 18.2 and 40.2 percent. The numbers are computed, not measured.

`record_cache_usage.py` was run once, on 2026-12-09, with Claude Sonnet
5.5 through llm 0.38 and llm-anthropic 0.31 (about a cent: $0.010 at
`cache_cost.py`'s prices). Its output is kept as recorded in
`tests/data/anthropic/cache_usage-2026-12-09.json`; the prompt was
invented and the answers were not kept. It holds three model calls:

| call | llm's input | read | written | whole input | output |
|---|---|---|---|---|---|
| question, with the tool call | 4 | 0 | 2735 | 2739 | 48 |
| question, the answer | 2 | 2735 | 107 | 2844 | 43 |
| follow-up | 4 | 2842 | 67 | 2913 | 155 |

llm's `usage().input` is only the tokens after the cache breakpoint;
the cache's counts are in the usage's details. The chain's second call
read what the first wrote (a read inside the turn, as in a
classification with tools), and the follow-up read 2842 = 2735 + 107,
all the previous call had cached. The few tokens after a breakpoint are
not read by the next call, so `cache_cost.py`'s rule (call k reads the
whole input of call k-1) is off by a few tokens: applied to the three
calls' whole inputs, its `paper_cost` prices their input at $0.0078408
against $0.0078502 from the recorded counts, 0.12 percent low. This is
one question, not a classification run; the table above is still
computed. The tests of the counting (`src/scholar/llmtools.nw`,
`sec:llmtools-prompt-cache`, and `test_the_cache_share_is_part_of_the_input`
in `src/scholar/llm_review.nw`) replay the recorded usages through
llm-anthropic's own `set_usage`.
`parse_runs.py`'s `cost_usd_cached_estimate` priced reads at 0.1 times;
Sonnet 5.5's are 0.05. The argument is in `src/scholar/llmtools.nw`,
`sec:llmtools-prompt-cache`.
