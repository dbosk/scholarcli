# The classifier and review samples

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Classifier Vocabulary

`llm classify` tells the model to use only the session's existing
themes and motivations; `parse_llm_response(allowed_tags=…)` maps tags
case-insensitively onto that vocabulary, drops the rest with a warning
(`LLMDecision.dropped_tags`), and `classify_papers_with_llm` asks once
more, with the vocabulary spelled out, about a paper that would be left
without tags (see "Retry and run tally" below). A session without tags
imposes nothing unless
`llm classify --tag` (the `vocabulary=` argument) seeds it; with
`--allow-new-tags` (`allow_new_tags=`) the prompt presents the listed
labels as expected, not all there are, asks for a new theme per aspect
of interest no listed label names (see "Open themes" below), and new
tags are not dropped. The `llm`
module is looked up via `globals()` so tests can substitute a fake model.

**Retry and run tally (#306, llm_review.nw `sec:retry-one-paper`,
`sec:classifier-run-cost`; cli.nw `sec:llm-classify-run-cost`).** The
retry no longer re-sends the batch: ONE second request holds only the
papers whose first answer needs it (`_needs_retry(decision, allowed)`:
`problem` set, or all tags dropped), built by
`build_classification_prompt` for those papers (same fixed parts) +
`_retry_reminder` (at the end); papers shown in batch (session) order;
each answer replaces its paper's first answer in place (matched by
paper id); the others are untouched. No third pass: still unusable ->
withheld. The retry prompt is built outside the `try`, which holds
only `RequestTally.ask` (a fault in scholar's code propagates). A retry
REQUEST that raises (any exception but a refusal, which halves the
retry, below) or a retry with no JSON withholds
every paper that request asked about (`_withheld_after_retry`: problem = the non-empty
parts of "<first problem or `NO_TAG_LEFT`>; retry request failed:
<reason>" / "...; retry unreadable: <parse error>"; a paper whose tags
were all dropped is withheld too, as main left it undecided when the
run ended); the usable answers are applied. Reason via
`retry_failure_reason`: `requests` exceptions through
`network.request_failure_reason`, any other by class name only (plugin
texts may hold a header with the key). A failing FIRST request still raises out of
`classify_papers_with_llm` (command ends with the exception, nothing
decided), unless it is a provider's refusal (see Refusals below). Covers `llm classify`, `--second-screen` and `rq`
(`candidates=` too). A first version (one request
per unusable paper, papers placed after the instructions) was run
against anthropic/claude-sonnet-5-5 on 2026-11-23 (50 papers, one run
per shape): papers-last made the model drop the category on 50 of 50
(batch of 50) and on 9 and 10 of 10 (two of five batches of 10), and
per-paper retries then cost the batch + 50 requests (138,101 tokens
in). A second check (main's order, one-request retry; same 50 papers,
same model, 2026-11-23): batch of 50 one request, no retry, 34,898 in /
6,830 out; five batches of 10 no retry, 39,410 / 5,845 in all. So the
prompt order is main's (fixed parts, papers, instructions)
and `TestPromptVersionPinned` pins `classification_prompt_version` for
its probe arguments (main's `470bf32517e3861b` until #554, now
`25ec9f7d3ecd6575`): a prompt change must update the pin on purpose,
with a sentence in the pin's prose. #554 moved every run's version
(the probe always offers the categories): stored decisions keep the
`llm_prompt_version` they were made under (470bf... for the pin's
arguments), new ones get the new value, so a session screened before
and after holds two versions for the same options, and `sessions
agreement` lists both ("prompt versions of A: ..."). Stand-in models in tests must answer
per paper (by title: `TitleAnsweringModel` in llm_review.nw), not per
position, since a retried paper gets a new index in the retry.
**Tally**: `RequestTally.ask(model, prompt)` counts
each request when sent (a failed one too) and sums `response.usage()`
(llm 0.38 `Usage.input/.output`, `None` unless the plugin called
`set_usage`; no `usage`, a raising `usage()` or a non-count
(`token_count`) = not reported, never an error). Since #581
`response_usage` returns a `TokenUse(input, output, cache_read,
cache_written)`: `input` = `usage().input` + the details'
`cache_read_input_tokens` + `cache_creation_input_tokens` (with the
cache on, Anthropic's `input_tokens` is only the part after the
breakpoint; llm-anthropic 0.31 `set_usage` passes the provider's usage
as `details` when `prompt.options.cache`, llm keeps the dict as is);
`usage_left_by_failure` reads `token_details` too;
`TokenUse.as_reported()` is the inverse (what `ToolChainAnswer`
exposes as `input_tokens`/`token_details`/`usage()`, so the tally
counts a tool turn like any response, the cache's share once). `LLMBatchResult`
gained `requests`, `retried` (paper ids asked again).
**One tally of tokens (#855)**: `TokenTally(calls, use: TokenUse,
input_reported, output_reported)`, with `add(use)` (one model call),
`join(tally)`, `joined(tallies)` and `text()`, the ONE wording of a total
("1,500 in (reported for 1 of 2 requests) (of which ...), out not
reported"; "not reported by the model"; "none" for no call; `{:,}`
numbers). Held by `RequestTally.tokens`, `LLMBatchResult.tokens`,
`Turn.spent`, `ToolChainAnswer.spent`; `CountedTurns.spent()` joins a
conversation's turns and its `cost_line` ends with it (paper, themes;
`WritingConversation` has its own line). It counts MODEL CALLS, not turns,
so `RequestTally.ask` joins an answer's `spent` and counts any other
response as one call. A synthesis's record holds it as `token_record`
(adds `requests`, `input_reported`, `output_reported`; older records are
read as complete, `spent_of`). Never add tokens up another way. `run_cost_line(batch, withheld_as)` → "Requests:
1 batch + 1 retry of 9 papers; left pending: 1; tokens: 300 in, 30 out"
(per direction: " (reported for k of n requests)" when partial, "out
not reported" when none of that direction; "tokens: not reported by
the model" when none at all; after the input, " (of which R read from
the prompt cache and W written to it)" only when reported and not both 0,
`cache_note`: 0/0 means the cache was asked but took nothing, e.g. a
prefix under the model's minimum, 512 tokens on Sonnet 5.5, up to 4,096
on older models, claude-api skill prompt-caching.md:131-138, so all the
input was billed in full, which the line without the note says; one 0
beside a non-zero count is shown); `cli.print_run_cost` prints it last in `llm
classify` and `rq`, and in the second screen with "no screening
stored". Nothing is stored in the session; no price is computed.
Dry runs (`llm classify --dry-run`, also with `--second-screen`) print
the prompt through `cli.print_dry_run_prompt`: a Rich `Text`,
`soft_wrap=True`, no highlighter, so the output is the prompt's exact
characters (before, Rich markup ate `[abstract truncated]` and any
tag-like brackets in titles, and lines were wrapped). `llm synthesize
--dry-run` still prints through markup (not changed here).
A dry run asks no service (#831, llm_review.nw
`sec:dry-run-asks-nobody`): `fill_missing_abstracts(dry_run=True)` notes the
papers in the `TitleLookupTally` (`would_look_up`; too many without a DOI:
`withheld`) instead of looking them up, and `classify_papers_with_llm` and
`generate_literature_synthesis` put `pdf.dry_fetch(fetch)` in the place of
every fetch they are given (it knows the same links, so the prompts say the
same, and answers each with `DRY_RUN_FETCH`; `would_fetch`,
`texts_to_fetch`). Both kinds of paper count as sent, without the abstract or
the text, so the batch and the estimate have the real run's size;
`cli.print_dry_run_lookups` tells the two numbers for every command
(`TestDryRunAsksNobody` runs them all). A new command with a dry run passes
`dry_run` and a tally, nothing else.

**Refusals (#510, llm_review.nw `sec:classify-refusals`,
`sec:decision-application`; review.nw `sec:llm-refusal`; cli.nw
`TestClassifyRefusals`).** A refused request (llm-anthropic 0.31
`ClaudeRefusal`, an `llm.ModelError` with `stop_details`, raised from
`response.text()`) no longer ends the run: `ask_halving_refusals(ask,
prompt_of, count)` halves a refused part depth-first, first half first,
down to single papers (decisions keep batch order); each part's prompt is
`prompt_for(part)` (the batch's prompt for the whole batch), built
before the request. Cost: one refused paper <= 1 + 2*ceil(log2 n)
requests; worst case (all refused alone) 2n - 1 (99 for -n 50), each
repeating the fixed prompt parts (also in `llm classify --help`). A
paper refused alone -> `LLMBatchResult.refused`
(`RefusedPaper(paper_id, category)`), `refusals` = refused requests.
`is_refusal`: `llm.ModelError` + `hasattr(stop_details)`, plugin never
imported (rq's fake `llm` module without `ModelError` -> False). Any
other exception of the FIRST request (incl. other ModelErrors such as
`NeedsKeyException`) still ends an undivided run (with `--per-request`
only its papers are left, below); after a refusal, a part whose
request fails otherwise is withheld like a failed retry ("request
failed: <retry_failure_reason>") and the halving goes on, so the paid
answers and refusals are kept. Each part's answer is parsed against its
papers; the batch's unreadable answer does the same (`UnreadableAnswer`, text
kept), a part's unreadable answer after a refusal withholds the part
("answer unreadable: ..."). Withheld parts are put in batch order and
asked again in the one retry. A refused retry is halved by the same
function (#514, `sec:retry-halved`; `keep_failures=True`: a failure that
is no refusal is returned, not raised, also of the first request;
`PDFCacheUnreachable` is always raised), each half with its own papers'
reasons (`retry_prompt_of`). A paper refused alone there is `refused`
and recorded; one the first request had answered unusably has the
problem in `RefusedPaper.unusable` (listed as "refused (cyber), after an
unusable answer: ...", its raw answer kept as a withheld paper's, and
named in the file under "refused after an unusable answer: N").
`retry_requests`/`retry_refusals` count the retry's share of
`requests`/`refusals`; the tally says "+ 1 retry of 4 papers split into
5 requests after 3 refusals" (`refused_split`, used for the batch too).
`ask_halving_refusals(..., 0)` sends no request, and `llm classify -n`
and `rq --count` take `min=1` (typer exits 2 before any request). Tally: after a failed `text()`,
`RequestTally.ask` reads an answer's `spent`, or `response.input_tokens/output_tokens`
(`usage_left_by_failure`), NEVER `usage()`, which re-runs the request in
llm 0.38 (tested with a real `llm.Model`). `run_cost_line`: "Requests: 1
batch split into N requests after R refusals + 1 retry of ...; left
pending: K; refused, not judged by the model: M; ..." ("1 batch,
refused" when one request); unchanged without refusals. Record:
`ReviewDecision.llm_refusal = {"at", "model", "category"}` set by
`apply_llm_decisions` on the shown copies still pending (not on a copy
decided meanwhile; not returned as updated). Deliberately NOT in
`LLM_AUDIT_FIELDS` (verdict tuple, MACHINE_AUDIT_FIELDS clearing, CSV
columns, trace): kept like `abstract_lookup` (saved only when set,
loaded when a dict, copied on append, not in `decision_state`, merge
keeps the later by `at` via `later_abstract_lookup`; never cleared).
Wherever two copies become one, the one that stays takes the later
record by `at`, also when only the copy that goes away has one (#512,
review.nw `sec:refusal-at-a-fold`): `reconcile_copies`' fold (unlike
the abstract lookup, which there is the DOI copy's), `apply_tombstones`
for every kind of stale copy (fold, chained, rename, retired: a refusal
does not make a copy screened), `unite_dropped_copy` (the save's
absorbed copies, the other rename's copy) and `pair_renamed_file_copies`
(an as-loaded copy dropped beside a renamed decision already paired;
a file copy of a decision folded here, via `retired_target`, only if
`plausibly_same_work`, as a format-1 rewrite can give a namesake the
identity); all call
`unite_refusal(target, copy)`. Still lost: a gone copy with no retired
target (dropped unretired, or a format-1 file). A survivor with a
verdict takes it too; `refused_by_classifier` reads the survivor.
`refused_by_classifier(d)`: record set
and no model verdict since: not `llm_decided_at >= at`, and not a
decided decision with any `llm_decided_at` (#512 review: a person's
correction, or an agent's with `--keep-trace`, keeps the classifier's
fields, which a reset or a replacing machine verdict clears, so the
model judged the work, possibly on a copy folded in; a pending
decision still needs a time `>= at`), not a decided
decision whose source is `llm`/`llm_reviewed` (a relayed `sessions
decide --source llm` without reason left `llm_decided_at` None before
#1008; the refusal is only recorded on pending decisions, so the verdict is
later), and no reset record whose trace's `llm_decided_at >= at` (or,
without a trace time, which reset an LLM source at `at` or later): a
reset no longer brings the refusal back. Rerun: classify leaves such pending
papers out (model-independent; selection precedes model lookup)
unless `retry_refused=True` / `llm classify --retry-refused`; the CLI
prints `refused_left_out_line` ("N paper(s) the model's provider
refused to judge before is/are left out (--retry-refused sends them
again).") before the model, lists refused papers after the withheld
ones (`print_refused_papers(..., remedy=, recorded=)`: "Not judged by
the model, refused by its provider (N); later runs leave them out
unless --retry-refused:" then "  Title (id: refused (cyber))"; a paper
whose record is not the run's (decided meanwhile, so no record, or a
newer refusal elsewhere won the merge) adds "; no record kept here
(decided or refused meanwhile by another process)"; `recorded_refusals(session,
batch)` = ids whose record has the batch's time, with tools that of the
paper's own batch, `RefusedPaper.at`, set by `merged_batch`), and "Left of the
list" excludes them. `rq` prints the same left-out line and list,
naming `scholar llm classify --retry-refused` (`RQ_RETRY_REFUSED`; rq
has no such option). The second screen records its refusals apart
(#511, review.nw `sec:screen-refusals`): `ReviewDecision.screen_refusals`,
one `{"at", "model", "category"}` per model (`record_screen_refusal`, the
last of a model stays), on every copy shown; not in `screenings` (no
reader of verdicts, agreement among them, sees it), not in
`decision_state`, never cleared, united by `unite_refusal` (folds and
merges), dropped by an older version's save (asked once more; no format
raise). `refused_second_screen(d, model)` = recorded, and no screening by
that model `at` or after; `second_screen_with_llm(retry_refused=)` leaves
such papers out per model (also under `--rescreen`), counts them
(`refused_before`; `refused_left_out`, the line of the ordinary run) and
neither they nor papers refused in the run are "Left to screen", so a
loop ends. `llm_refusal`, `llm status` and the report's `refusal_sentence`
are the first screening's only. `get_review_statistics()["refused"]`
(llm status row "Refused by the model's provider, not judged (of the
above)" after Total, when > 0; JSON always) and the report's
`refusal_sentence` ("The model did not judge N records, as its
provider refused the requests ...": "did not judge", never "never
saw", since llm-anthropic documents partial content on a mid-stream
refusal) count them. The server-side fallback the refusal
text mentions is not exposed by llm-anthropic 0.31 (the word does not
occur in its source), so it is not used.

**Unknown model (#284).** Every model lookup (`classify_papers_with_llm`,
`second_screen_with_llm`, `generate_literature_synthesis`, rq's `generate_provider_queries`, pdf's
`rerank_passages_llm`) goes through `utils.resolve_llm_model(llm_module,
model_id)` (utils.nw `sec:resolve-llm-model`): the `llm` package's
`UnknownModelError` (a `KeyError`; caught by class, read from the module
passed in, `KeyError` for a stand-in without it) becomes `ValueError("Unknown
model: X; `llm models` lists the available models")`. `llm classify`
(both runs), `llm synthesize` (also the analytic model of
`--suggest-groups`, looked up by `model_for_tools` before the
conversation's screen opens; the one-prompt grouping it replaced, #833,
once ended in a traceback), `rq` (before any search) and `pdf quote` with `-m`
print it as one unwrapped line and exit 1. `pdf quote` without `-m`
and an unknown *default* model (llm's `default_model.txt`) keeps the
old fallback: `rerank_passages_llm` logs the message as a WARNING and
returns None (lexical order, exit 0). Dry runs of the ordinary classify
and of the synthesis resolve no model (a dry run works offline; resolving
asks every plugin), so they do not notice a typo; `--dry-run`'s help
says so. The second screen's dry run does resolve it: it needs the
model's own id (what decisions store as `llm_model`, whatever alias
was typed) to choose the papers the model has not screened. Tests use the real
package with `get_model_aliases`/`get_async_model_aliases` patched to
`{}` (resolving a model asks every plugin; llm-gpt4all fetches its list
over the network) and a long model name, so a wrapped line would fail.
llm-ollama (a dependency since #367; its chat models call `set_usage`)
asks the server at `OLLAMA_HOST` (default `localhost:11434`) for its
models whenever a model is resolved, and registers none, silently, when
it cannot reach it. `isolate_cache` sets `OLLAMA_HOST=127.0.0.1:1` for
non-live tests, so a developer's local Ollama (loopback passes
`block_network`) never shows in a test; see cache.nw. The plugin makes
`<llm user dir>/llm-ollama/cache` when `llm` is imported, so
`conftest.py` sets `LLM_USER_PATH` to the test process's directory at
import time (and unsets `LLM_LOAD_PLUGINS`, which `llm` reads once, at
import): tests see none of the developer's keys, aliases or default
model.

Tag kinds: note tags (`NOTE_TAGS`, the union of every language's
`AUDIT_STRINGS[lang]["notes"]`) are human-only, never offered (not even
on examples' tag lines) and dropped if returned (`excluded_tags=`, also
under `--allow-new-tags`). **Until #793 phase 3** (next section, which
replaces what follows on categories): when the vocabulary holds any of
`AUDIT_CATEGORIES`, the prompt listed them in a separate "Category
(exactly one per paper)" section and the theme lists become optional
extras; `parse_llm_response(category_tags=…)` sets
`LLMDecision.category_problem` unless exactly one category remains
after mapping, that triggers the same single retry, and a paper still
invalid afterwards gets no decision (stays pending) and is listed in
`LLMBatchResult.withheld`, which `llm classify` prints at the end
("Left pending, no single category that fits the decision").
The category must also fit the decision (#224, `STATUS_CATEGORIES`):
a keep takes supports/qualifies/adjacent, a discard adjacent/off-topic;
otherwise `category_problem` is "category X does not fit a <status>
paper" (checked only once exactly one category is left), with the same
retry and withholding. The prompt's category section and the retry
reminder state the rule (`_category_status_rule`, fixed wording, so the
prompt version moves) and say to keep a paper that bears on the claim
and leave its exclusion to a human. The categories' built-in meanings
for humans (`review.BUILTIN_LABEL_MEANINGS`, #561, `sessions labels`,
`sessions decide -i`) are not in the prompt yet (phase 2 of #561 will
show meanings there and move the prompt version); their fit is read
from `STATUS_CATEGORIES` (`label_fit`). Since #554 the closing instructions
state it too (`_closing_tag_parts`, `sec:category-in-closing`):
with categories, the JSON example's entries carry one
(`["supports-claim", "theme1", "theme2"]`,
`["off-topic-false-hit", "motivation1"]`: the category that fits only
that decision) and a guideline repeats "every paper MUST carry exactly
one category tag" plus `_category_status_rule`. With categories the
placeholders `theme1`/`motivation1` appear only when themes/motivations
are listed or `allow_new_tags`, and the old "Every discarded paper MUST
have at least one motivation tag" becomes "A motivation tag is optional
for a discarded paper; its category is not", left out when no
motivation is offered (`_closing_tag_parts`): in the real run (only
categories, no new tags) the entries carry just the category and the
only MUST is the category rule. Without categories (and no tag lists)
the closing part is byte-identical
(`CLOSING_WITHOUT_CATEGORIES` test). Also #554: the guideline "Create
new tags only when existing ones don't fit" stays only without
`allow_new_tags` when no tag list is shown; with lists it is "Use only
the tags listed above, exactly as written" (it contradicted "do not
invent new tags"); with `allow_new_tags` it is the open-themes rule
(#872, below). Why the category:
a `--grep` run (244 papers, batches of 50) had 44-50 of every 50
answered without a category, nearly all discards, so each batch was
retried. Effect not yet measured live. The retry already sends only the
unusable papers (one request, examples and their passages again), so
when nearly all lack the category it is nearly the whole batch. Once the session holds any of
`AUDIT_CATEGORIES`, the classifier offers all four (and adds them to
the vocabulary answers are checked against; themes and motivations stay
the session's own), so every decision has a fitting category; the
prompt-version probe offers the four too. Only classifier verdicts are
checked: `llm classify` answers, and `sessions decide --source llm`
(exit 2 before loading, naming the fitting categories). A human's or
agent's "supports, excluded" (rendered on purpose by the audit table,
#89) is recorded as given; existing records are not rewritten.
Sessions without category tags are classified as before.
A record whose category does not fit its status (a human's "supports,
excluded", or a pre-#177 leftover) is no example, though (#255,
llm_review.nw
`sec:example-category`): `get_example_decisions` leaves out every
candidate (`example_candidates`: with a label other than a chain's (#1003),
kept/discarded, confirmed, or
unreviewed with `--include-llm-examples`) whose `audit_category` (last
category tag) is not in `STATUS_CATEGORIES[status]`
(`category_contradicts_status`), before the sort and the cut to
`max_kept`/`max_discarded`, so the lists stay full. Left out rather
than shown without a category (the prompt demands exactly one). Not
vocabulary-dependent; no category tag, no check. The INFO log says
"Left out N examples whose category does not fit their decision";
`llm status` counts the confirmed ones with the same
`contradictory_examples(session)` (row "Confirmed, not examples
(category does not fit decision)" only when > 0, apart from "Training
examples", which counts `is_example`; JSON `examples_left_out`
always). An example shows `example_tags(tags)` (llm_review.nw
`sec:example-tags`): no note tags and only the deciding category, so a
pre-#195 record tagged `supports-claim, off-topic-false-hit` shows
`off-topic-false-hit`; records with one category or none print as
before. The prompt version does not move (it hashes a fixed probe,
not the session's examples). `sessions show` does not list such
records. Those among them with neither an inclusion nor an exclusion label
(#557; a decision from before the kinds) are warned of when a
classification starts: `unlabelled_examples_notice(session)` (count, the
first 3, the `sessions decide` and `sessions labels` commands that mend the
first, with the stored `human_by` for `--by`, else NAME), on
stderr by `llm classify` (both screens; not with `--no-examples`), once
a run in the TUI's pane before its first `m` (not in blind mode). A discard under an inclusion label only ("supports,
excluded") is not named.

### Open themes with `--allow-new-tags` (#872)

llm_review.nw `sec:open-themes`. The old allowed wording ("Prefer tags
from the lists above ...; add a new tag only when none of them fits",
closing "Use existing themes/motivations when appropriate" + "Create
new tags only when existing ones don't fit") was read per paper: one
fitting listed tag (a category counts: the labels by kind are listed in
every run) stopped every new theme. A study-techniques screen with 15
declared themes coined one in 4,450 records and missed `feedback`
(issue #872). Maintainer's rule (2026-12-21): declared themes are
expected, the screen stays open.

- **One rule, one function**: `open_themes_rule(listed=True)` is both
  the sentence after the lists and the first closing guideline (wrapped
  by `textwrap.fill` there, no blank line after "Guidelines:";
  `TestOpenThemes` compares the two with whitespace normalised).
  Listed: "The labels listed above are those the review expects; they
  are not all there are. Give each paper every listed theme or other
  label in use that it shows, and a new theme for each " +
  `NEW_LABEL_OCCASION` + ". Do not coin a new name for an aspect a
  listed label already names: tag the paper with that label, exactly as
  written, where the rules of its kind allow. " + `SAME_NEW_NAME` ("Give
  the same new name to the same aspect in every paper."; a batch coins
  in one answer, so without it one batch could coin `feedback`,
  `formative-feedback` and `feedback-on-tests`). No list
  (`listed=False`, closing only): a theme per aspect of interest +
  `SAME_NEW_NAME`. With new tags the "Use existing themes/motivations"
  line is dropped (also without labels). Per aspect only themes (and
  the kindless "other labels in use", i.e. earlier coined themes) are
  asked for; reuse of an inclusion/exclusion label or category is
  limited by "where the rules of its kind allow" (at most one category,
  no exclusion on a keep).
- **Tools: open only in an open classification turn** (llmtools.nw
  "When a new label is due", `sec:llmtools-frame`). `TOOLS_GUIDELINE`
  and `define_label`'s docstring keep the base words ("when none of the
  review's fits"): `define_label` is offered in every run (group `propose`,
  `PaperTools.tools`), closed ones too, and `llm ask`/ctrl+t keep them
  (the reviewer approves proposals). `classification_turn` sets
  `PaperTools.open_labels` from `allow_new_tags` (reset in `finally`, so
  a later question is closed); then `tools_guideline(True)` and
  `paper_tool(..., open_labels=True)` replace the occasion with "for an
  " + `NEW_LABEL_OCCASION` (`open_label_wording`) in the system prompt
  and in `define_label`'s description. `tool_specs(open_labels=)`,
  `ToolLimits.as_dict(open_labels=)` (from `classification_procedure`'s
  `allow_new_tags`) put the same into the version; the CLI dry run
  prints `tools_guideline(allow_new_tags)`. Tests:
  `test_a_label_is_due_per_aspect_only_in_an_open_turn`,
  `test_only_a_classification_with_new_tags_is_told_the_open_rule`.
  `PROPOSAL_GRANTED` has no steering; the screen sheet
  (`sessions export -f screen-sheet`) holds no instructions on tags.
- **Without new tags nothing changed**, byte for byte, plain and tools
  runs (prompt, system prompt, tool descriptions) and `llm ask`/ctrl+t:
  pins `TestPromptVersionPinned.PINNED` b20705c58497ab13, tools
  `b93a057f86ca096c`, proposal `d07fc50890eb9704` are base's. New pins
  for new tags: plain `PINNED_NEW_TAGS` 00ad8d366e1d223d (base) ->
  363fb21ae94564fc; tools `TestToolsVersionPinned.PINNED_NEW_TAGS`
  0b37748afbade60c (base) -> e5261d7367fd7c31. No classification
  answers are cached, so none given under the old wording can be
  served.
- **Coined themes become listed ones**: themes come from the session's
  decisions (`_collect_available_tags`, without the labels of a chain,
  #1003), so a theme coined in one run is
  listed in the next ("Other labels in use (no declared kind)",
  `TestCoinedThemesAreListedNextRun`). Within a plain run the lists are
  built once per batch (`prompt_for`, retry included): no paper of it
  sees another's coined theme. A run with
  tools saves each paper before asking about the next, whose prompt
  lists it (`test_a_theme_coined_in_a_run_is_listed_for_its_next_paper`).
  The rule's first sentence covers them: expected, not all there are.
- Entry points tested through dry runs: `llm classify --no-tools`,
  `--tools` (also the system prompt) and `--second-screen`
  (`TestAllowNewTagsTellsTheOpenThemes` in cli.nw). `rq` passes no
  `allow_new_tags`.

### Labels by kind in the prompt (#793, phase 3)

llm_review.nw `sec:classifier-label-kinds`, `sec:classifier-kind-rules`,
`sec:category-fits-status`, `sec:category-in-closing`,
`sec:retry-one-paper`, `sec:classifier-needs-kinds`; llmtools.nw
`sec:llmtools-proposal`; cli.nw `sec:llm-classify-needs-kinds`.

- **Offered by declared kind, in every session.** `offered_labels(session,
  visible, excluded)` gives label -> (kind, meaning) for every label the
  session declares a kind for (`declared_label_kinds`: defaults unless
  dropped, plus the session's own), ordered inclusion, exclusion, theme;
  categories first in audit order, then the other defaults in
  `DEFAULT_LABELS` order, then casefold. A label's own kind wins over
  its name: a session that declares `off-topic-false-hit` a theme gets
  it under themes. Labels carried only by hidden (screened) decisions
  and excluded tags (`--exclude-tag`) are left out. The prompt's
  "## Labels" section states the rules (`_label_rules_text`: keep =
  >=1 inclusion and no exclusion; discard = >=1 exclusion, may carry
  inclusion; themes never a reason; keep what bears on the claim unless
  an exclusion label applies; "at most one of" the offered categories),
  then "### Inclusion labels" / "### Exclusion labels" / "### Themes"
  with each label's meaning (`label_meaning`, "no meaning recorded"
  when none). Labels in use without a kind are listed under "## Other
  labels in use (no declared kind)" as never a reason.
  `AnswerVocabulary.labels` carries the same dict.
- **Data set rule** (`_data_set_rule`): stated under "## Data sets"
  whenever `dataset-record` or an inclusion `computable-data` is
  offered: keep a data set record under computable-data when the
  results can or may be computed from it (uncertain -> kept for a
  second look), else discard under the exclusion label that says why;
  a data set record says nothing on the article's work. It names
  `dataset-record` by its declared kind (`DATA_SET_LABEL_NOUNS`) and asks
  for it (`DATA_SET_LABEL_ASKED`; on a discard only when declared
  exclusion), since #678's ranking of copies reads it and a rescreen
  clears it; `apply_llm_decisions` gives it back to a decision whose
  last reset was a rescreen that cleared it
  (`review.rescreen_record_labels`; not when the session dropped it, nor
on a keep when it is declared exclusion).
- **Checks.** `_check_one_category` now only refuses several
  categories (no category is fine: a review's own label may decide).
  `<<check the answer against the rules of the kinds>>` runs in every
  session with `label_kinds` (not only with categories), also for an
  answer whose every tag fell outside the labels offered (PR #802
  review: unchecked, a retry again outside, or a lone note tag such as
  `bears-on-claim` under `--allow-new-tags`, was written as a keep with
  no label); `_unusable_reason` then says "every tag it gave was
  outside the labels offered" before the rule. `STATUS_CATEGORIES` is derived
  from the default kinds: kept {supports, qualifies}, discarded
  {adjacent, off-topic} (fixes #798 review S1: the retry reminder told
  a keep it may take adjacent-subtopic, which the check refused, so
  every such keep was withheld after a second request).
  `_category_status_rule` and `_category_status_problem` are gone.
- **Retry says why** (`_retry_reasons`, `_unusable_reason`): the retry
  prompt ends with "Your first answer about these papers could not be
  used:" and one line per paper (its index in the retry batch) with the
  rule broken (label_rule_problem's text: labels to add or remove), the
  answer problem, or "every tag it gave was outside the labels offered".
  The reminder line is "IMPORTANT: " + `_label_rules_text`.
- **Closing example**: kept under the first inclusion label, discarded
  under the first exclusion label (defaults: `supports-claim`,
  `adjacent-subtopic`), `theme1` only when a theme or other label is
  offered or new tags are allowed, the default theme `dataset-record`
  (`AUDIT_RECORD_THEMES`) not counting (PR #802 review: it nudged kept
  articles toward a theme); no motivation placeholder; no "Use
  existing themes/motivations" line with labels.
- **Refusal** (`label_kinds_refusal`, `missing_label_kinds`): a session
  without an inclusion or an exclusion label is refused by
  `classify_papers_with_llm` (ValueError) and `llm classify` (exit 1),
  naming the kind and `sessions labels S define LABEL MEANING --kind K`
  / `kind LABEL K`.
- **Examples**: `category_contradicts_status(decision, kinds)` is now
  "breaks the rules of the kinds" (`label_rule_breaches` by
  `stored_decision_kinds`); log "Left out N examples whose labels break
  the rules of their kinds"; `llm status` row "Confirmed, not examples
  (labels break the kinds' rules)". Undeclared labels make no example
  until declared.
- **Pins moved**: `TestPromptVersionPinned` 25ec9f7d3ecd6575 ->
  b20705c58497ab13; text-search pin 8b986474d2e3db73 -> b3ce9bd3e911e2ae;
  tools 4d20b351a6cd31e8 -> b93a057f86ca096c; proposal 2a4e9d3aeb565edf
  -> d07fc50890eb9704. The probe offers `PROBE_LABELS` (one placeholder
  per kind plus `computable-data`/`dataset-record`), so the rules and
  the data set rule are in every version.
- **llmtools**: `told_meaning`/`glossary_text` word the fit by
  `label_fit(label, session.label_kinds)`; `define_label` takes
  inclusion/exclusion/theme (`DECLARED_LABEL_KINDS`; "motivation"
  refused); `PROPOSAL_GRANTED` lists labels by kind with the rules, so
  a classification proposed in the conversation (ctrl+t, #624) is
  checked against the same rules; `sessions labels S accept` declares
  the proposal's kind when the label has none (`proposed_label_kind`:
  a legacy "motivation" proposal -> exclusion).
- **Cost estimate before a run** (`sec:classifier-estimate`,
  `classification_estimate`, `measured_paper_tokens`): tokens per paper
  derived from doc/eval/classify-tools/README.md's cache table (input
  $ / papers / $2e-6; (per-paper $ - input) / $1e-5), low = cheapest
  sample, high = dearest, mean weighted by papers; dollars only for
  `EVALUATED_MODEL` (anthropic/claude-sonnet-5-5, $2/$10) or given
  prices (`known_prices`, `priced`: one pricing path, shared with the
  synthesis's estimate, #811); no cache. Used by `sessions rescreen` and,
  since #854, by every `llm classify` (plain, tools, `--second-screen`;
  cli.nw `sec:llm-classify-estimate`): `classify_papers_with_llm` calls
  `before_asking(papers, prompt_tokens=[...])` (plain: the tokens of every
  prompt of the run, which it builds for this) or `(papers,
  example_tokens=N)` (tools) once the papers are
  chosen, before the model is asked and on a dry run, and the command prints
  `estimate_line` (last in a dry run, after the prompt); `--prices IN,OUT`
  (`PricesOption`, shared by the three commands); nothing is asked or
  stopped. **The input of a plain run is counted, not estimated** (examples,
  passages, context and long abstracts are in it), one figure; its output is
  the evaluation's. `sessions rescreen --no-tools` counts the same prompts
  (`rescreen_prompt_tokens`, a dry run over the set, 10 papers a request);
  where the classifier refuses the session (no inclusion or no exclusion
  label) the
  evaluation's input is used and called an upper bound (`counted`). "The high figure is the likelier" is said of a rescreen only
  (`doubtful=True`). The evaluation ran
  `--no-examples`, so `example_tokens` (`example_block_tokens(session)`:
  the characters the session's `get_example_decisions` add to
  `build_classification_prompt`, over `CHARACTERS_PER_TOKEN` = 7425/2739
  from the first call of tests/data/anthropic/cache_usage-2026-12-09.json,
  a lower bound since the tool definition is in the tokens only, so the
  tokens are an upper bound) is added per paper: with tools times the
  sample's calls bound (input per paper / smallest first call, the
  sixth field of `MEASURED_CLASSIFICATIONS`: 1.6-3.8), in an uncounted
  plain estimate once a request of `DEFAULT_BATCH_SIZE` papers. PR #802 review: costs per paper are rounded to
  a hundredth of a cent (not a tenth).
- **Several requests in one plain run (#882, llm_review.nw
  `sec:classify-in-requests`, cli.nw `sec:classify-per-request`).**
  `llm classify --no-tools -n TOTAL --per-request N` (exit 2 with tools):
  `classify_papers_with_llm(in_requests=InRequests(size, starting,
  finished))` chooses, looks up and gathers passages once, then `ask_about`
  each part (examples and vocabulary gathered anew, so a theme coined in one
  request is offered to the next; halving and retry within the part);
  `second_screen_with_llm` takes it too (every prompt blind to the whole
  run). The prompt version is that of a run with `-n N`. A failed request
  (or an unreadable answer, `UnreadableAnswer`) leaves its papers, is told
  (`InRequests.failed`; the reason names the class and the prompt's length)
  and the run goes on; it stops after `FAILED_IN_A_ROW` = 2 failures in a
  row, which an unreadable answer is not, or `UNANSWERED_IN_A_ROW` = 3
  requests in a row with no usable verdict (`stopped`, `not_asked`; a
  refusal is an answer); exit 1. An undivided
  run (`size=None`) raises, as before. Papers decided (second screen:
  screened by this model, `still_wanted`) since the run began are not asked
  about, here and in a run with tools (`still_to_ask`, `gone`). `merged_batch` joins the parts
  (`batches`, `retries`, `answers_files`): "Requests: 3 batches + 2 retries
  of 5 papers". Without the option one request, saved once, as before.
  Every answer is saved by `cli.ClassifierRun.save` (`sec:classifier-run-saves`;
  `EachPaperWithTools` and `EachRequest` are its subclasses), which keeps the
  pre-classify/pre-screen copy of a run that saves as it goes. After a failed
  request of several papers the command names `--per-request` (Scholar does
  not know a model's window and cuts no text to fit).
- **`llm sample --rescreened`** (`sec:llm-sample-rescreened`): only
  decisions a rescreen changed (`review.rescreen_changed`), criterion
  `rescreened: true`; not with `--bands`.

## LLM Screening Record and Review Samples

Each decision applied by `llm classify` records `llm_model`,
`llm_decided_at` (UTC ISO), `llm_prompt_version` (16 hex digits:
`classification_prompt_version`, the hash of `classification_procedure`'s
dict (#593 split them, so tests can see what an option adds): the prompt
built for a fixed probe plus the run options and research context; not
the session's tags or examples), `llm_reason` (cut to `MAX_REASON_CHARS` = 500),
`llm_abstract_truncated` (#168; only decisions from before #857 hold it,
a new one is None; the report still counts those), and `llm_evidence` with `--grep`
(#544, below) or with tools (`kind: tools`, #564/#580). They live on
`ReviewDecision`, named
once in `review.LLM_AUDIT_FIELDS` (`llm_audit_of()`), which load, save,
the append copy, `decision_state` and the concurrent merge all use; old
files load them as `None` (unknown) and nothing fills them in later.
A human review leaves them untouched (they are the model's record).
Its own abstract lookup before the prompt (`classify_papers_with_llm`,
`enrich_missing`, i.e. not `--no-enrich`) leaves `abstract_lookup` on
each decision it asked for, as `scholar enrich` does, through
`enrich.enrich_decisions` (#845; #374: otherwise `sessions screen --as
agent` refused a record the classifier had found nothing for); the
record is set before the model answers and saved with the run, not on
a dry run. Since #395 `classify_papers_with_llm(after_lookups=)` and
`generate_literature_synthesis(after_lookups=)` call back with the
number looked up (`fill_missing_abstracts` returns it) after the last
lookup, before the model is asked (and before `NoPaperToSend`), not on
a dry run, only when > 0; `llm classify`/`llm synthesize` save the
session there (cli.nw `sec:llm-lookups-saved-first`) and, if the run
then fails (ValueError, ImportError, any other exception or Ctrl-C,
re-raised), print "The abstract lookups of N paper(s) were saved to the
session before the run failed."; the note is dropped after the run's
own save. The second screen passes it too (#417; cli.nw
`sec:second-screen-lookups-first`): the lookups are on disk before the
screening's own save, so the `pre-screen` copy, which is of the file as
saved, holds them and a restore undoes only the screening, keeping the
lookups. A run that fails or is interrupted before any screening makes
no copy. Test: `TestLookupsSavedFirst` (second-screen methods).
Tests: `TestClassifyLooksFurther` (llm_review.nw),
`TestLookupsSavedFirst` (cli.nw). Test: `TestVerdictsNeedALookup` in cli.nw. The lookup and
the record are one function, `fill_missing_abstracts(session, decisions,
purpose)` (llm_review.nw `sec:fill-missing-abstracts`), which `llm
synthesize` (`generate_literature_synthesis`) calls too, for its kept
papers without an abstract after `--max-papers` (#391; before, it kept
no record). It chooses the papers (no abstract, no completed lookup) and
hands them to `enrich.enrich_decisions` (#845, enrichment.md "One lookup
for a session's records"): origin, rename and doubtful abstracts as
`scholar enrich`. A held doubtful abstract is not chosen. Tests:
`TestSynthesisKeepsItsLookups` (llm_review.nw),
`test_llm_synthesize_keeps_its_lookups` (cli.nw).
**An abstract that a model asks for (#844, llm_review.nw
`sec:lookup-on-demand`, llmtools.nw `sec:llmtools-missing-abstract`, cli.nw
`sec:cli-lookups-on-demand`).** The lookup above is up front and covers the run's
papers. A model that asks for another one's abstract, or for one whose lookup
failed, causes ONE lookup; one that never asks causes none.
- *One object a run*: `LookupOnDemand(session, candidates=, save=, within=,
  changed=, waits=)`; `look_up(decision, near=, asker=, turn=, tell=)`. Who comes
  along: `riders_for(asked, candidates)` (no abstract, no completed lookup, a
  DOI, the candidates' order), how many and at what cost: enrichment.md
  "Riders". Order: `near` (the tools' scope: a section's papers, an agent's
  papers), then `candidates`: the kept papers for a synthesis, the run's for a
  classification (`classify_each_with_tools` sets them), else the session's by
  status, kept first and discarded last.
- *Where it is asked for*: `TurnTools.abstract_of(decision)`: `read_abstract`,
  `search_text` of one paper with `abstract` in `fields`, and the first prompt of
  a question (`question_prompt`; when it is sent, not when the pane opens). Not
  by a search of every paper, nor by `label_examples`. A tool that shows an
  abstract goes through it. What is said when there is none is
  `review.why_no_abstract`: "none" only for a completed lookup, else "not known",
  with the service that failed, or that this run looks none up; of a work found
  by title, the services that were asked, by title and by its DOI (#988). No tool's
  docstring changed, so no version moved.
- *Told that it is on offer*: `TurnTools.how_to_look_up(decision, call)` is in
  the paper's line of the classifier's prompt with tools (for the plain
  "none stored (why)"; `missing_abstract`;
  the model's own paper is looked up by `search_text` with `abstract` in
  `fields`, never by `read_abstract`) and of a section's opening
  (`read_abstract`), only where the run looks up and the paper has no completed
  lookup. It is the paper's data: neither `classification_prompt_version` nor
  `section_cache_key` has it (`test_where_a_prompt_names_the_lookup`,
  `test_the_opening_of_a_section_names_the_lookup` with the key pinned).
- *Recording and saving*: `apply_lookup`, copies through
  `share_what_was_filled`, and `save()` before the model goes on
  (`save_for_now`; in the TUI at the turn's or the review's end). `unsaved` says
  why no save has the lookups yet: set before each save, cleared by its success,
  or by `confirm_saved` where another save has them (`save` returned
  `NOT_SAVED_YET`: the TUI, a server's recorder); a new place that saves later
  must confirm. `closed()` tries once more at the end, but not after a Ctrl-C
  while the save waited: the session is in a kept file then, which the closing
  line names, and the interrupt goes on as a `KeyboardInterrupt` (as the
  `SessionNotSaved` that it was, a tool or a question took it for a failure). What cannot be recorded is not looked up: no object
  with `--no-enrich`, in a dry run, in `llm ask --read-only`; `scholar mcp` only
  with `--fetch`. Ctrl-C loses the lookup under way. A failed lookup is not
  repeated in the same turn of the same reader. A decision whose paper changed
  meanwhile is left alone (`keep`).
- *Threads*: requests in the asker's thread under `lock`, one lookup at a time;
  a second asker chooses its riders after the wait. The session changes in
  `within`: at once in a command, `ChatHost.on_app_thread` in the TUI (gives up
  when the app is `ending`, else the two would wait for each other), under the
  recorder's `writing` in the server. Lock order: lookups, recorder, readers.
- *Ids*: `SessionTools.follow_ids` puts all that is held by paper id under the
  new ids (after a lookup, at a turn's start; `moved` accumulates them;
  `PaperTools.follow_others`, `WritingTools.follow_ids` for the citations); keys
  stay, the old id still names the paper. Something new that holds paper ids in
  these classes goes in there.
- *Telling*: the watcher's `looking_up`, `looked_up(made)`; `lookups_line` at the
  command's end (`utils.at_command_end`, so also after an error or Ctrl-C;
  `lookups_for_model` in cli.nw makes the object for every command). When the
  last save was refused (`LookupOnDemand.lost`), the command ends with status 1,
  unless it ends on an error of its own: `ask`, `classify`, `synthesize`,
  `themes`, `decide -i` and `scholar mcp`. None of the
  words depends on a decision (`test_a_blind_asker_learns_nothing_from_a_lookup`).
- *Record*: `abstracts_looked_up` in a decision's evidence and in a section's
  record, only when there are any.
- `NoEnrichOption` is one option for `rq`, `llm classify`, `synthesize`, `ask`,
  `themes`, `sessions resume` (`decide -i` and `search --review` in their own
  words): off up front and on demand.
Tests: `TestLookupOnDemand` (llm_review.nw), `TestLookupsOnDemand` (cli.nw).

**Records nobody could read (#404, llm_review.nw
`sec:classify-needs-a-lookup`, cli.nw `sec:llm-classify-unread`).**
After the run's own lookups (none with `--no-enrich`) a record with no
abstract (`has_abstract`: blank counts as none) and no completed lookup
(`review.records_without_completed_lookup` and
`COMPLETED_LOOKUP_OUTCOMES` in review.nw `sec:completed-lookup`; any
copy in the session counts, `unread_paper_ids`) is not sent unless
`--full-text` gathered passages of it. Completed: `none-found`,
`title-not-found`, `title-ambiguous`, `title-kept-apart`; not: `no-doi` (no title lookup
made), `failed`, `none-asked`, `partly-asked` (#844), no record. `fill_missing_abstracts`
looks up only records WITHOUT a completed lookup (a completed record
is kept as is and sent on its title) and makes the title lookup under
`enrich.title_lookup_withheld(wanting, providers, asked, limit)`, the
rule `scholar enrich` uses unasked; the limit is a parameter
(`title_lookup_max`, default `utils.TITLE_LOOKUP_UNASKED_MAX` = 50 for
`llm classify`, the second screen, `llm synthesize` and `rq`; until #845
the default was 0 and the last two made none). A title match gives the
paper its DOI and a rename, as in `scholar enrich` (#845), so its id
changes during the run: `under_current_ids` rekeys the copies grouped
before the lookups (`LLMBatchResult.copies`, `record_answers`, the count
of papers left), and the run's fetch is told the papers again. `llm
synthesize` says "Looked up by title in OpenAlex: N kept papers without a
DOI." or that they were withheld (stderr when the synthesis is on stdout). The
caller's `TitleLookupTally` (`made`, `withheld`) counts them;
`LLMBatchResult.title_lookups` adds "; looked up by title in
OpenAlex: N" to `run_cost_line` when N > 0, and `llm classify` prints
`cli.print_title_lookups_withheld` (the line of `scholar enrich`,
remedy `scholar enrich --title-lookup`) when it withheld them. Batch: the first `count`
of the selection are looked up (and their passages gathered), then
`fill_batch_past_unread(session, selected, count, readable=ids with
passages)` takes the first `count` readable records in order, so the
places of those set apart are filled with further records that need no
lookup. With lookups on, the run first looks up, once (no loop), as
many of the records past the first `count` on which nothing was asked
(`nothing_asked`: no lookup record, or outcome `no-doi`/`none-asked`;
so lookups withheld by the limit are taken again by later runs) and
that are unread, one per paper id and none whose id is among the first
`count` (a paper held twice is looked up once per run), as were set
apart (`sec:look-further`, #395); their title lookups share the limit (second
call's limit = `title_lookup_max` minus the first call's wanting, made +
withheld). The unreadable records passed over before the batch is full
are reported; the unread records past where the walk stopped
(`not_reached`) go to the out-list `unread_further=` (ids, not those
already in `unread`), and `print_unread_papers(..., more=N)` adds " (N
more of the selection has/have neither)" before the colon (ordinary
classify only). Examples and vocabulary are gathered
after the batch, hiding only the papers sent (second screen). Ids go
to the caller's out-list `unread=` (also on dry runs and on errors) and
`LLMBatchResult.unread`; `run_cost_line` adds "not sent (no abstract,
no completed lookup): N" only when N > 0. `NoPaperToSend` (a
`ValueError`, no request) only when no record of the whole selection
can be sent; the command prints the line, saves the session's lookup
records (not on a dry run, not with `--no-enrich`), "Error: None of
the N papers to classify (second screen: to screen) can be sent ...", exit 1, which ends a loop
of runs. The line (`cli.print_unread_papers`): "N paper(s) has/have no
abstract and no completed lookup and was/were left pending:" (second
screen: "not screened") then `enrich_lookup_command` alone on a line;
after the withheld papers, and after the prompt on `--dry-run`.
`--without-abstract` (llm classify, also with `--second-screen`) sends
them all. Second screen: passes ALL first copies of its selection as
`papers=`, the classifier chooses; `SecondScreen.remaining` counts the
readable unscreened papers only, `unreadable` the others of the whole
selection: "Left to screen: N (M more without an abstract or a
completed lookup)", suffix only when M > 0. `rq` passes
`without_abstract=True` (its error would lose the unsaved session) and
prints `print_abstract_gap(updated, session, "decided",
pending=False)`. Tests: `TestClassifyNeedsALookup` (llm_review.nw),
`TestClassifyLeavesUnreadRecords`, `TestRqCountsMissingAbstracts`
(cli.nw).
The per-decision CSV has a column for each, in this order, after
`source_relabelled` and before `agent_reason` (#281; the later columns
moved five places, `paper_id` stays last; `llm_evidence` is the column
before `paper_id`, #544): empty when unset,
`llm_abstract_truncated` as `true`/`false`, the reason as stored (the
`csv` module quotes commas, quote marks and line breaks).

- **No invented values.** `parse_llm_response` returns one entry per
  paper; an unusable answer (no answer, decision not kept/discarded, a
  discard without tags, confidence missing/non-numeric/outside [0, 1])
  gets `LLMDecision.answer_problem`, puts the paper in the one retry
  request (#306), and is then withheld with the category-rule ones (`LLMDecision.problem`);
  `llm classify` and `rq` list them (`print_withheld_papers`) under
  "Left pending, no usable answer".
- **Quotes in the reasons (#256).** `llm classify` (not `rq`) ends
  with one line, `Reasons quoting words not in the record (N): id:
  "quote"; ...` (first `LLM_QUOTE_MISSES_SHOWN` = 3), when an applied
  decision's stored `llm_reason` quotes >= 3 words not in its title,
  abstract or the `--full-text` passages of this run
  (`LLMBatchResult.passages`, paper id -> passage texts, not stored).
  Nothing is withheld or retried for it. Later checks (`sessions show`,
  report) see only title and abstract (see "Quote check" in decision-checks.md).
  Answers without a valid `paper_index` are skipped (never index 0).
- **Sample of a tier's rest (#315).** `llm classify S --tier-sample ID`
  classifies the pending papers of a `TierSample` (see "Screening tier"
  in screen-sheets-tiers.md); `sessions tier-sample S --report` gives
  the bearing rate with the same `modified_wilson_interval`, withheld
  while the draw is not fully screened.
- **A list of ids (#471, cli.nw `sec:llm-classify-ids`, llm_review.nw
  `sec:paper-id-lists`).** `llm classify S --ids FILE|-` classifies only
  the papers the ids name, e.g. `scholar sessions grep S Q -l | scholar
  llm classify S --ids -`. `read_paper_ids` (`PaperIdList`: ids,
  blank, repeated): a leading U+FEFF dropped; split at NULs if the
  text holds one, else at `\n`; a final separator starts no entry; no
  `-0` option needed. Each entry via `listed_paper_id`: cut at the
  first tab (so `grep --with-title` lines work), stripped, `hash:`
  lower-cased, anything else `doi:` + `typed_doi` in lower case (so
  `DOI:`, capitals, resolver links, bare DOIs match `Paper.id`).
  `listed_decisions(session, ids, decided=False)` (`ListedPapers`:
  decisions in session order, taken, not_in_session, other_status,
  papers, followed) follows folds/renames/version links via
  `review.drawn_decisions`, as `--tier-sample`. One line before the run
  (`paper_ids_line`): `--ids: N id(s) read (B blank line(s) and R
  repeated id(s) skipped): T pending (P paper(s)), U not in the
  session, D decided (left out)[; K id(s) followed to the id the
  session holds now].` Unknown and ineligible ids are counted, not
  refused; nothing to take, or an empty list, exits 1;
  unreadable/non-UTF-8 file exits 1 (one line; llm classify's
  convention, grep's 2 is for sessions grep). `-n` still caps the run;
  a run that leaves papers of its selection pending ends with `Left of
  the list|tier|sample: N pending paper(s); run again to continue.`
  (`<<say what the selection left>>`, paper ids, also for `--top`/
  `--min-providers` and `--tier-sample`). With `--second-screen` the
  list is the third selection beside `--over`/`--sample`
  (`second_screen_candidates(..., ids=)`, `second_screen_with_llm(...,
  ids=)`): decided papers only, pending and unknown ids counted on the
  line and left out (`not_in_session` stays 0, so no "sampled paper(s)
  are not in this session" line). Exit 2 with `--top`, `--min-providers`,
  `--tier-sample`, `--over`/`--sample`, or an empty name.
- **First tier (#302, cli.nw `sec:llm-classify-tier`).** `llm classify
  S --top K --min-providers N` classifies only the pending papers of
  `screening_tier` (either condition), printing `tier_lines`; passed as
  `classify_papers_with_llm(..., candidates=)` (pending among them, in
  order; examples and vocabulary unchanged, unlike `papers=`). Exit 2
  with `--second-screen` or K/N < 1; an empty tier exits 1 with "None
  of the N pending papers is in the tier".
- **Second screen (#253 C).** `scholar llm classify S --second-screen
  (--over all|machine | --sample ID) [-n N] [--rescreen]` (exactly one
  selection, no default: exit 2 before loading; `second_screen_candidates`
  raises `ValueError` for neither or both)
  (`llm_review.second_screen_with_llm`, llm_review.nw
  `sec:second-screen`; cli.nw `sec:llm-classify-second-screen`)
  classifies *decided* papers (never pending) and stores each usable
  answer as a screening (`kind` llm, `name` = the model's reported
  `model_id`, status, tags, confidence, `reason` cut by
  `truncate_reason`, `at` = batch time, `prompt_version` (the ordinary
  one), `blind` True, `blind_basis` "prompt",
  `sample_id`, `via` "classify") via `record_screening` (snapshot
  first); never `apply_llm_decisions`, decisions untouched (tested on
  `decision_state`/`human_record_of` and the saved JSON); with
  enrichment on (as in an ordinary run) a missing abstract may be filled
  and saved, and every copy under the paper's id gets the filled
  `Paper` and the lookup record, `abstract_lookup`
  (`share_what_was_filled`). Selection (`second_screen_candidates`): `all` every decided
  paper,
  `machine` = `is_unreviewed_machine`, `--sample` = a band's
  `sample_id` (that band) or a banded draw's group id (`sample_group`,
  all bands; each screening stores its band's id); sampled papers
  `drawn_decision_gone` are skipped and counted (`reset_since_draw`, of
  them `replaced_since_draw`), once a paper, by its `drawn_copy`: a
  reset copy beside the standing drawn call counts nothing; a review of the drawn call a forced
  decision replaced (`drawn_review_kept`) is selected. Session order, `-n` per
  run (one batch request + at most one retry request, as classify);
  decisions with a
  counted screening of identity `("llm", model, True)`
  (`has_second_screen_by`) are skipped unless `--rescreen`, those its
  provider refused unless `--retry-refused` (Refusals above); copies under
  one id are shown once and all screened. `classify_papers_with_llm(...,
  papers=)` classifies given decisions and takes examples and
  themes/motivations from `visible` (shallow session copy without every
  decision sharing a `same_work_keys` key with a screened paper: paper
  id, `version_link_dois`, `work:<audit_work_key>` when the title part
  is non-empty; no namesake guard, a hidden namesake costs an example;
  copies the keys miss are not hidden); whether categories are offered
  is read from the whole session. An unknown model becomes a
  `ValueError` (`resolve_llm_model`, see Classifier Vocabulary): one
  line, exit 1, a dry run too. Prose cites Vembye 2025 Table 5 steps
  1-5 (test with recall >= .75, specificity >= .8, which Scholar does
  not run) and 9, Page 2021 E&E Box 3 (partial checks); a `machine` or
  single-status sample selection makes agreement conditional on the
  first screen. Tested: the prompt is byte-identical when the screened
  papers' verdicts are flipped. Refused (exit 2, before loading, no
  model call): `--include-llm-examples` with it, `--sample/--over/
  --rescreen` without it, `--sample` with `--over`, bad `--over`;
  unknown sample exit 2 (screen's chunk). Nothing left → exit 1. A
  decision the same model gave a verdict of (since #683 `verdict_by(d,
  model, screenings=False, kind="llm")`: the unreviewed call, a
  snapshot of it, or a call a reset cleared, so an overridden call
  counts; a human's confirmation does not; test
  `TestSecondScreen.test_an_overridden_call_is_still_the_same_models`)
  is screened, never refused, and announced ("Same model as the first
  screen for N paper(s)"; `SecondScreen.same_model`). Withheld answers
  store nothing (no snapshot) and are listed under "No screening
  stored, ..." (`print_withheld_papers(lead=)`); the quote line checks
  the screenings' reasons (`print_reason_quote_misses(reason_of=)`).
  Saved only when something was recorded, after
  `keep_copy_before_run(session, "pre-screen")`. Dry run prints the
  prompt, stores nothing (resolves the model, to skip what it
  screened). Prints "Left to screen: N".
- **A paper's record (#857, `sec:paper-record`).** `paper_record(decision,
  missing=, abstract=True)` formats every paper a model is shown: papers to
  classify, examples, the plain synthesis, `question_prompt`, `paper_info`
  (without the abstract) and `label_examples`. Lines Title, Authors (`; `,
  the first `RECORD_AUTHORS` = 20 "; and N more"), Year, Venue, DOI, each
  "none recorded" when missing, and the WHOLE abstract, or "none stored
  (`why_no_abstract`)". A new prompt or tool that shows a paper calls it.
- **Nothing shown to a model is cut (#857).** No cap on an abstract, a
  reason or a summary. A tool's long text goes through
  `TurnTools.text_page` (`sec:llmtools-pages`): whole when it fits in
  `TEXT_PAGE` = `READ_PER_CALL`, else a page with its place, what is left
  and the call with the `offset` that reads on; charged. Used by
  `read_abstract`, `read_note`, `label_examples`, `read_context`,
  `read_draft`. A request too long for the model fails with the
  provider's words; it is never shortened. Lists and search passages are
  selections that say what they leave out, no cuts. `_fallback_summary`
  is gone: a section without a summary goes whole to the conclusion.
- **Examples** are only `human`/`llm_reviewed`/`agent_reviewed` decisions
  (`CONFIRMED_SOURCES`, compared by value); `--include-llm-examples`
  adds unreviewed `llm`/`agent` ones after them.
- **Samples (#173).** `scholar llm sample S [S...] --discarded|--kept
  [--min-confidence C] -n N --seed SEED` pools unreviewed `llm`/`agent`
  decisions, sorts them by (session, paper id), keys each with
  `random.Random(seed).random()` (the only call Python promises to keep
  stable across versions) and takes the N smallest; it stores a
  `review.LLMSample` (seed, criteria, UTC date, population size and
  digest, this session's papers with the machine's status) in every
  pooled session (`ReviewSession.llm_samples`, merged by `sample_id`,
  which ends in uuid4 digits so two draws in one second never collide).
  `test_golden_draw` pins the drawn papers for seed 42.
  The TUI filter `s` (`sampled_for_review`) queues the unreviewed ones
  (blind mode, `sessions resume --blind` or `b`, hides their verdicts until the reviewer's own is
  recorded as a screening, see Screenings);
  `sessions decide` reviews them. `--report [-f json]`
  (`sample_reports`): a sampled decision counts as reviewed when decided
  and no longer an unreviewed machine source, as changed when its
  status differs from the recorded one; the rate gets the 95% modified
  Wilson interval (`modified_wilson_interval`, Brown, Cai & DasGupta
  2001, eq. 4 with the Poisson bound of eq. 10, p. 112, for x <= x*,
  x* = 2 for n <= 50 else 3), because plain Wilson coverage dips near
  p = 0, where disagreement rates live. The sentence says the rate
  covers only the reviewed part while some is unreviewed.
  **Which copy was drawn** (#577, llm_review.nw `sec:drawn-copy`): an
  entry names a paper id (or, of two papers under one DOI, a decision id:
  `record_names`, which `copies_under_ids` finds too; each is drawn by itself,
  #1027), which copies decided apart can share, so the
  readers of a sample (`sampled_for_review` = the TUI's blind queue,
  `sample_reports`, agreement's `sample_bands`) ask
  `drawn_copy(copies_under_ids(session)[id], entry, drawn_at)`: a
  human's review, since the draw, of the entry's call (machine kind and
  confidence; dated before the draw or undated), else the entry's call unreviewed, else another
  unreviewed call, else a review, a decision, a reset one, a pending
  one; a call dated after the draw ranks last; the first of equals, as
  the draw takes it. Before, the last copy of the id: a pending copy
  added later took the drawn decision out of the blind queue, which
  then showed the machine's verdict.
  A sampled paper renamed after the draw (homonym number, surname
  first, preprint adopted at an append, by `enrich` or in the TUI) is
  found: its stored id is repointed through `ReviewSession.renamed`
  (#319, see **Renames** under Preprint Fallback); one renamed before
  renames were recorded counts as not found.
  A sampled paper with a reset record (`ReviewDecision.resets`, #248)
  whose `at` >= the sample's `drawn_at` (both UTC ISO with seconds;
  `llm_review.reset_since_draw` compares them as datetimes, as strings
  if either fails to parse) no longer holds the drawn decision: it is
  counted as `SampleReport.reset_since_draw` (JSON `reset_since_draw`,
  sentence "N sampled decisions were reset to pending after the draw
  and are not counted"), never as reviewed, changed or unreviewed, is
  part of the `counted` total for sessions not given, and is not queued
  by `sampled_for_review`. A reset before the draw counts as usual.
  Exceptions since PR #725's review (#718): when the earliest record
  since the draw keeps a human's review made at/after the draw that a
  forced machine decision replaced (`drawn_review_kept`), the paper is
  counted reviewed, and changed when that record's status differs from
  the drawn one; when it keeps a replaced verdict that is not such a
  review (`replaced_since_draw`, #682's machine-over-machine), it is
  counted in `reset_since_draw` and in `replaced_since_draw` (JSON key
  of that name), and the sentence says "replaced by another screener's
  decision after the draw" (`gone_since_draw_text`).
  `LLMSample.sessions` are labels (`session_label`: name or query);
  since #231 `session_files` (same order, `session_file_path(s).name`,
  saved only when present; old samples load with None) records each
  pooled session's file. `pooled_sample_sessions(sessions, load=)`
  (used by `--report` and the report's screening section) reads the
  other sessions from those files (`load_listed_session`; a file gone
  -> its papers not found), old samples by label via `load`, each file
  once. The population digest still hashes labels (unchanged).
- **Bounds, bands, census (#254).** `--max-confidence C` is exclusive
  (`confidence_in_bounds`: `[min, max)`, a missing confidence meets no
  bound); `--no-confidence` selects only decisions without one (exit 2
  with a bound). `--bands 0.5,0.7,0.9` (`check_band_cuts`: strictly
  increasing in (0, 1); exit 2 with any bound or `--no-confidence`)
  draws `-n` per band, bands `below 0.5`, `0.5 to below 0.7`, ...,
  `at least 0.9` (open outer ends, so disjoint and exhaustive) plus
  `without a confidence` when any lack one (`band_strata`). Each band
  has its own generator, `random.Random(int(sha256("seed/min!r/max!r/
  no_confidence")[:8]))` (`band_random`), so adding a decision to one
  band never changes another band's draw. A band with <= n members is
  taken whole (`criteria["census"]`); `--census` takes everything (no
  `-n`, which is refused, and no seed: `LLMSample.seed` None, id
  `.../census/...`). A plain draw stores exactly the old criteria
  (new keys only when used; `test_golden_draw` unchanged). Record: one
  `LLMSample` per band with `criteria["stratum"] = {group, band, bands,
  cuts}`, id `<group>/band=<i>`, its own population/digest/size, empty
  bands recorded too; chosen over one record with a band list because
  an older Scholar keeps `criteria` and paper dicts whole on save and
  reports each band correctly as its own sample (it only misses the
  upper bound in the sentence; a census it states as a random sample
  "(seed None)" with an interval). `--report`: `group_sample_reports`
  joins bands into a `StratifiedReport` (table: band, population,
  drawn, reviewed, changed, rate, interval; census band no interval,
  "census, all reviewed"/"k left"); JSON keeps old keys for plain
  samples (`census` added only for a census), stratified: `stratified`,
  `bands` (+`band`, `census`), `estimate` (null until complete).
  `stratified_estimate`: p = sum N_h x_h/n_h / N and changed among the
  not reviewed sum (N_h - n_h) x_h/n_h (Franco, Little, Louis, Slud
  2019, JSSAM 7(3), eq. 10; read in full, authors' final version), given
  only when every band of the group is present, has no decision not
  found (a lost session is no random loss), has no unreviewed decision
  and has a review left (resets are left out of n_h and named);
  otherwise `StratifiedReport.withheld_reason()` gives the sentence's
  reason (JSON `estimate_withheld`, null once given). **No interval for
  the whole**: Franco et al.'s Wilson-with-effective-size results
  exclude zero estimated variance (all bands agreeing) and their
  smallest expected proportion is 0.05 (n >= 30). Per-band intervals
  stay.
- **Report.** `build_review_provenance_latex` calls
  `llm_review.build_llm_screening_latex` (one local import + call): an
  "LLM screening" section with models, prompt versions, dates, the
  truncated (from each decision's flag, no character count), read
  with tools (`llm_evidence.kind == "tools"`, #580) and
  unrecorded counts, and `sample_report_sentence` per sample (one for
  all bands of a stratified sample; old samples byte-identical, pinned
  by `TestScreeningSectionWithBands`; a census says "A census of all
  N ..." without seed or interval)
  (other pooled sessions are loaded read-only). Nothing when the
  session has no LLM decisions and no samples. The pooled loading and
  the own-sample filter are `session_sample_sentences(session, style=,
  load=)`, shared with the audit caption (#782, exports-latex.md
  "Machine checks").
- **Sample sentences in Swedish** (#782, llm_review.nw
  `sec:llm-sample-sentences-style`): every sentence function
  (`sample_sentence`, `census_sentence`, `stratified_sample_sentence`,
  `sample_report_sentence`, `uncounted_text`, `gone_since_draw_text`,
  `describe_sample_criteria`, `confidence_criteria_text`, `band_label`,
  `StratifiedReport.withheld_reason`) takes an optional `SampleStyle`
  (`sample_style(lang, latex=False)`; words in `SAMPLE_WORDS` en/sv).
  The default `SAMPLE_STYLE` is plain English, byte-identical to before
  (report, `llm sample --report`, JSON `estimate_withheld`). Swedish:
  "Ett slumpmässigt urval om 4 av de 40 ogranskade uteslutningarna
  från LLM ... drogs 2026-11-18 (frö 5) för mänsklig granskning; av de
  2 som hittills granskats ändrade granskaren 1 (50,0 %; 95 %
  modifierat Wilsonintervall ...)", NBSP before "%"; `latex=True` takes
  `audit_number` and writes "\%" / "\,\%". Each Swedish template keeps
  the English numbers' order (`TestSampleSentencesInSwedish`
  compares number for number).

### Evidence of a text search (#544)

llm_review.nw `sec:grep-evidence`; cli.nw `sec:llm-classify-grep`,
`sec:grep-shared-options`. `llm classify S --grep Q [-e G]... [-E RE]...
[--in F] [-C N] [--per-group N] [--max-chars N] [--unknown-text
leave|abstract] [--exclude-tag T]...` shows each paper, after its
abstract, the passages the `sessions grep` query finds, group by group.
**Shared options** (user requirement 2026-12-07): `-e/--group`,
`-E/--regex`, `--in`, `-C/--context` are module-level `Annotated`
aliases in cli.nw (`GrepGroupsOption`, `GrepRegexOption`,
`GrepFieldsOption`, `GrepContextOption`, one definition: flags, help,
`-C` min 0; Typer copies the OptionInfo per parameter, utils.py 0.29.2),
used by both commands; defaults stay per parameter (grep: all fields,
-C 1; classify: None = unset, then fulltext and 1). The query is grep's
positional argument and classify's `--grep` (help shares
`GREP_QUERY_HELP`). `read_grep_options(texts, patterns, fields_option,
missing)` -> `GrepOptions(grep, fields)` or `GrepUsageError` (-e joined
with AND in parentheses, -E groups, --in read, query errors) and
`warn_about_the_query` (short wildcards, and `"a b"~N` not applied locally, #524) are called by both; `sessions grep` now
reports a query error before its --status/listing checks (only the
order of two simultaneous errors changed). A search is on when any of
--grep, -e, -E is given (grep takes -E or -e alone, so classify does;
`TestClassifyGrep.test_both_take_and_refuse_the_same_queries`); --in,
-C, --per-group, --max-chars, --unknown-text without one, a search with
--full-text, a bad --unknown-text, or an audit category in
--exclude-tag: exit 2 before loading. **With --second-screen** (#549):
allowed (also with --ids, which then selects decided papers as before);
`second_screen_with_llm(..., grep=, text_unknown=)` passes both to the
classifier (its guard now refuses only grep + use_fulltext); each
screening stores `evidence` = `batch.evidence[paper id]` (saved when
set); the CLI builds the search before the second-screen branch and
prints `print_text_unknown(..., left_as="not screened")` after the dry
run and the run; remedy `text_search_remedy(..., statuses=("kept",
"discarded"))` for a second screen. A text-unknown paper gets no
screening and stays counted in `remaining`; a loop ends with
NoPaperToSend. `--exclude-tag` reaches a second screen too
(`second_screen_with_llm(..., excluded_tags=)`, review round of #549;
before, it was ignored), so its prompt is the first run's. Tests:
`TestClassifyWithGrep.test_a_second_screen_keeps_the_evidence`,
`TestExcludedTags.test_a_second_screen_leaves_them_out_too`,
`TestClassifyGrep.test_a_second_screen_of_listed_ids` (dry run) and
`test_a_real_second_screen_of_listed_ids` (run: screening with
evidence, "not screened" count, `--exclude-tag`).
**Passages** only through textsearch: `cached_full_text(paper,
pdf_sha256=False, fetch=options.fetch)`, or the caller's
`grep_evidence(..., full_text=)` (#676: the decide TUI fetches in the
background and passes what it found) (#672: `GrepEvidenceOptions.fetch`,
compare=False, not in `as_dict`/prompt version; the CLI sets
`reader_fetch(no_fetch)`; a known link is downloaded when the paper's
evidence is made, then (#692) Semantic Scholar's link for its DOI;
`GrepEvidence.fetched`/`fetched_via`/`fetched_with`/`fetch_error` ->
`record()["fetched"]`, `["fetched_via"]`, `["fetched_with"]` (#843: the
retry's User-Agent), `["fetch_error"]`), `grep_record(..., cut_long=True)`
(new keyword, default off, so sessions grep is unchanged: every passage's
long middle is cut by `passage_cuts`, not only near windows, keeping
a match of every group the passage holds (#548); passed to
`record_passages` positionally, as `TestSessionsGrep` wraps it with
`*args`). `select_grep_passages(passages, groups, per_group, max_chars,
repeats=())` -> `GrepSelection(blocks, counts)`: candidates per group =
passages holding it, ordered body/appendix before references, then more groups
held first (the method sentence: names + generat* + code*), then, of a
group whose words must all occur, `GrepPassage.rank` (#920: more of its
words, then a rarer one), then text
order (review round 2026-12-07: text order gave p.1 title passages and
related-work mentions first); a passage whose every match lies in the
title or one abstract sentence (`repeats_only`, word for word,
punctuation/line breaks/marks ignored; a PDF-hyphenated word does not
match, so such a passage is kept)
is no candidate and counted as `repeats`. Groups take turns, one passage
a round; a passage over the remaining budget is skipped (next tried); a
passage of several groups is taken once, listed under each group that
has room (a full group lists it not), shown in full under the FIRST
group listing it (lowest number, so the full text always precedes a
reference), "the same passage as under group N" elsewhere; chars
counted once. Counts per group `{group, shown, left_out, repeats}`:
shown = listed under it, left_out = its candidates shown nowhere (a
passage listed only under another group is not left out), repeats =
its passages skipped as title/abstract repeats.
`GrepEvidenceOptions(query, fields, context, per_group=3,
max_chars=6000, unknown_text="leave", labels)`; labels from
`prompt_group_label` (cli: `grep_group_label`, but a regex is "the
pattern X", no `-E`). `GrepEvidence` (usable, reason, message,
sha256, selection) travels in the aligned `paper_quotes` channel, so the
retry and the refusal halving are unchanged; `_format_paper_to_classify`
prints `prompt_lines()`: "Text search:", per group "Group N:" (number
only, #550; the labels are named once above the papers by
`prompt_groups_lines(options)` in `build_classification_prompt`: "Text
search of the full text (matched words between **); each paper's text
search below refers to these groups by number:", then "Group N:
<label>" lines; options of the first paper with evidence; shown
whenever some paper has `GrepEvidence`), `- p.N (body):
"..."`, "- none found", "- only where the text repeats the title or
abstract", "- K more not shown"; unknown text (abstract
mode): "Text search: not done, the full text is unknown (<message>);
judge on the title and abstract." `GREP_GUIDELINE` (also, since
the #547 review round: judge from the passage itself whether it reports
the study's own work or cites another; a bibliography entry names a
cited work; the place in parentheses is guessed from the layout and can
be wrong, trust the passage. No sentence ties a cited work to a place
label: `test_the_guideline_trusts_the_passage_over_its_place`) is
appended to the instructions only when some paper has `GrepEvidence`.
The labels stay in the prompt as hints and still order the passages.
`shows_evidence` (readable = usable text, even with none found) and
`quote_texts` (passages without `**`, for the quote check) replace the
`if quotes` reads. **Unknown text**: `leave` walks the selection until
`count` usable texts (local, no network), the others go to
`text_unknown` (`(id, reason)`, out-list and `LLMBatchResult`), none
usable -> `NoPaperToSend`; `abstract` keeps all, ids in
`LLMBatchResult.text_fallback`. CLI prints `print_text_unknown` (counts
by `text_unknown_reason`: `UNKNOWN_REASONS` except not-extracted and
stale-text, whose grep wording names `--extract`; remedy
`text_search_remedy`: `scholar sessions grep NAME <the run's query>
--in fulltext --status pending --extract --unknown | scholar pdf fetch
--text --session NAME`, or `--unknown-text abstract`; a bare `pdf fetch
--session` would read stdin) after a dry run's prompt, after a run and
on NoPaperToSend. **Version**: `classification_prompt_version(...,
grep=None, excluded_tags=())` adds `grep` (options dict) and
`grep_template` (probe of four groups: passage, shared reference,
none found, repeats only, left out, unknown text; `grep_probe_evidence`)
and `excluded_tags` (case-folded, deduplicated) only when given: the pin
was unchanged by this (#554 moved it later).
**Record**: `llm_evidence` (in `LLM_AUDIT_FIELDS` and
`LLM_AUDIT_FIELDS_SAVED_WHEN_SET`; loaded only when a dict; set by
`apply_llm_decisions` from `LLMBatchResult.evidence`, None for a run
that showed the record alone). Of `--full-text` (#567, `evidence_record`):
`{"kind": "full-text", "passages": N, "sha256"}`, the hash (missing when N is
0) from `QuoteCandidate.text_sha256`, set by `find_quote_candidates(
keep_text=True)`, which writes the text beside the PDF (`write_pdf_text`) and
takes the passages from it (a cache that cannot be written costs no passages:
the text is then named by its hash and not kept, so a quote is "not checked"). A text search's: kind, query, groups
(labels), fields, context,
per_group, max_chars, then sha256 + passages (distinct shown) + counts,
or `unknown` (reason). In `decision_verdict` via
`comparable_audit_value` (dict -> canonical JSON, sorted keys).
`sessions show`: `evidence_mark` goes by `kind` (#604): grep and
legacy records without `kind` dim "(grep evidence: N passage(s)
shown)" / "(grep evidence: full text unknown)", `full-text` "(full-text
evidence: N passage(s) shown)"; a tools record "(read
with tools: N tool call(s))", ", full text unknown" appended when the
record has `unknown` (N = len(calls); calls refused for the budget are
not kept); an unknown kind "(llm evidence of kind K)", never another
kind's mark. Beside it `tools_marks` (#929): "(tools given: read, review)" when
the groups are not the default (`decide` aside), "(also read of other papers:
KEY, KEY, KEY and N more)". "earlier llm " is prefixed ("(earlier llm grep
evidence: ...)", "(earlier llm read with tools: ...)", "(earlier llm
evidence of kind K)") when `earlier_classifier_trace`, i.e. after an
agent's `--keep-trace` correction. `--format json` has
`llm_evidence` when set. CSV: column `llm_evidence` (canonical JSON)
just BEFORE `paper_id` (the issue said last; #281's paper_id-last rule
kept, orchestrator 2026-12-07); the trace columns are
`review.LLM_TRACE_COLUMNS` (LLM_AUDIT_FIELDS without the evidence).
**--exclude-tag**: `excluded_tags` drops tags (casefold) from
themes/motivations/extra tags offered, from examples' tag lines
(`example_tags(tags, hidden)`, `build_classification_prompt(hidden_tags=)`)
and from answers (`excluded_tags=NOTE_TAGS | hidden` in parsing);
categories stay. `rule_only_tags(session, excluded)`: tags (not
categories/note tags) carried only by agent decisions of one-reason
batches (one `batch_reason_key`, >= `SHARED_REASON_MIN_RECORDS` paper
ids); classify warns (yellow, on stderr, so a dry run's stdout is the
prompt) before every run. The other pre-run lines of classify (held
back by hand, refused before) still go to stdout. Tests:
`TestSelectGrepPassages` (recorded excerpt 2609.18298 on simulated
pages), `TestGrepPassageTurns`, `TestClassifyWithGrep` (real imported
PDFs with recorded excerpts, `TitleAnsweringModel`), `TestGrepPromptVersion`,
`TestExcludedTags` (llm_review.nw); `TestClassifyGrep` (cli.nw, on
`TestSessionsGrep`'s session; shared options compared attribute by
attribute); review.nw `test_the_evidence_enters_the_verdict_as_canonical_json`,
`TestLLMAuditFields`, CSV tests.

### Raw answers of a withheld batch (#422)

When `classify_papers_with_llm` withholds any paper (after the retry),
`keep_withheld_answers` (llm_review.nw `sec:keep-withheld-answers`)
writes the raw text of the batch's answer and of the retry's (or why
the retry has none) to one file under `get_cache_dir() /
"withheld-answers"`, named `<session>-<UTC time>-<counter>.txt`; the
path is `LLMBatchResult.answers_file` (`None` when nothing was
withheld or the write failed: nothing the keeping does raises into the
run, it only warns; the text is written with `backslashreplace`, so a
lone surrogate cannot fail it). A first answer that cannot be parsed is
kept too, before the `ValueError` ends the run; the message then ends
with `(raw answer kept in PATH)`. `llm classify`, its
`--second-screen` and `rq` print it on a line after the tally
(`kept_answers_line`, via `print_run_cost`); `run_cost_line` itself is
unchanged. One run is one batch (`count` papers), so the run's time is
the batch's name. **Local only**: the answers may echo abstracts, so
only the path is ever printed or stored (never in the session JSON);
the directory is mode 0700 (also when it existed with another mode),
each file is created `O_EXCL` with mode
0600 (`atomic_write_text` gives the umask default, so it is not used).
**Bounded**: `KEPT_ANSWER_FILES` = 20, the oldest by mtime then name
are pruned on each write (`prune_kept_answers`, its own guard; the file
just written is spared by path and counts as one of the 20). Tests:
`TestKeptWithheldAnswers` (llm_review.nw), `TestKeptAnswersInTheTally`
(cli.nw).

### Copies of one paper (#477)

llm_review.nw `sec:classify-copies`. Pending decisions under one paper
id (one DOI found by two providers) are one paper to the classifier.
The candidates (the session's pending decisions, or `candidates=`)
choose the ids and their order, grouped by `copies_by_paper_id`; the
first pending candidate of each id is the copy shown, so a paper takes
one place in the batch and in `-n` and one entry in the prompt. Each
id's group (`pending_copies`) holds the PENDING decisions of the
session under it that are copies of the candidate's work, also when
the candidates hold one copy per id
(`--top`/`--min-providers` pass `review.pending_papers`, first copy of
each id). `before_lookups(copies)` notes each first copy's `Paper` and
`abstract_lookup`; `share_what_was_filled(copies, shown)` gives the
other copies only what was replaced since (`is not`), before
`after_lookups`, so the save ahead of the model holds it on every copy
and an older record of the first copy never overwrites a copy's own
(the first version of #477, and #417's second screen, gave any record
the first held). An unfilled paper is not shared (a loaded session's
copies of one work share one `Paper`, `review.copy_unions` at load;
copies built in memory may not). `apply_llm_decisions` gives each
answer, with the whole record and a list of tags of its own, to the
first pending decision under its id and its pending copies of the same
work, and returns them; decided copies are passed by (a paper with
a copy decided by hand is not even sent since #483, see below).
**Namesakes**
(#482 fix rounds): `copies_by_paper_id(decisions, held)` keeps under
each id only the first given decision and later given copies of its
work, the works told by `review.copy_unions` over ALL of the id's
decisions in `held` (the session's, session order), as the load does
(over pending ones alone a yearless copy beside a decided 2020 copy
joined a pending 2024 copy); an ambiguous head stays alone. Classify
passes its groups on in `LLMBatchResult.copies`, and
`apply_llm_decisions` decides exactly those (still pending), never
regrouping after the lookups (fallback grouping for results without
groups); a yearless copy that may be of two works (or, before December 2026, a
DOI-less namesake: it has an id of its own now, and is in the same batch) is
left out: not shown, not given the shown paper, lookup or verdict. It
cannot share the prompt (answers are matched by paper id), so it stays
pending and is shown alone on the next run, when it is the id's first
pending decision. The second screen counts such a left-out decision in
`remaining`, except under `--rescreen`, where no run reaches it (the
first work is shown every time): then `SecondScreen.set_apart`, and the
CLI prints "Not screened: N decision(s) of another work under a paper
id shown ...; a run without --rescreen reaches those not yet
screened." instead of counting it in "Left to screen".
Before: a map id -> last decision, so the first answer decided the last
copy, the second was passed by and the first copy stayed pending; a
pending copy followed by a decided one was never decided. `llm
classify`'s "Classified N papers" and `rq`'s "Labeled by LLM: N" count
paper ids, as "Left of the list/tier/sample" does (an `rq` session
holds no copies: a DOI two of its providers find is one decision). The
second screen groups with the same functions (it already showed the
first copy and screened every copy). Tests:
`TestClassifyTakesCopiesTogether`, `TestSecondScreen` (copy methods),
`TestClassifyLooksFurther` (copy methods) in llm_review.nw;
`TestClassifyIds.test_copies_of_a_listed_paper_take_one_place` in
cli.nw.

### Answers after a hand verdict (#483)

llm_review.nw `sec:classify-decided-meanwhile` and `sec:classify-held-back`;
review.nw `sec:recover-hand-verdicts`. A verdict another process (TUI,
`sessions decide`) saved during the model call used to be replaced by
the model's: the final save's merge keeps this process's change when
both changed a decision (it only logs a WARNING), and "pending" was
judged by the session in memory.

- **Two papers with different titles under one DOI** (#1027): a run takes
  one (`copies_by_paper_id`), `llm classify` names the other
  (`waiting_for_their_doi`), and the next run takes it. The one that can be
  read goes first (`readable_titles_first`, also in a second screen), else a
  first one that nobody can look up would hold the other back for good.
  "Unread" is a question about a record and those of its title
  (`unread_decisions`), not about an id.
- **Held back before the model** (`held_back_decisions(session,
  candidates)`, told over ALL session decisions, candidates only
  filter): a pending copy is held back when, under its id
  (`copy_unions` over the id's decisions), it is in the union of a copy
  `decided_by_hand` (review.nw: decided, source in
  `REVIEWED_BY_A_HUMAN`), or either is in no union and `may_be_copies`
  (in doubt, hold back: an ambiguous copy beside a hand-decided work, or
  a hand verdict on an ambiguous copy); and when its `paper_id_chain`
  (folded/renamed) leads to an id with a hand verdict that
  `plausibly_same_work` (NOT `may_be_copies`, True for any two papers
  of one title under a doi: id, which held a namesake renamed to a DOI back for
  good) (a reset/screened copy left under an old id; else every run
  paid for an answer and dropped it). A namesake decided by hand (another
  union) holds nothing back; an LLM/agent-decided copy holds nothing
  back (#477). `llm classify` prints once, before the model: "N
  paper(s) has/have a copy decided by hand and another pending: left
  for you (`scholar sessions decide S --source human --paper-id ID
  --keep`, or `--discard --tag TAG`):" and the ids; the command part
  only when some id `holds_one_work`; an id that also holds another
  work gets ": the id also holds another work, which `sessions decide`
  would decide too; decide this one in the TUI (`scholar sessions
  resume S`)" (decide selects every decision under an id; it cannot
  pick one copy). "Left of the list/tier/sample" counts out
  `held_back_by_hand(session)` computed AFTER the save.
- **Applied under the lock**: `save_llm_decisions(session, batch,
  not_applied=None) -> (updated, left ids)` holds `session_lock`
  (re-entrant), takes `decided_states(session)` (per paper id, a
  Counter of `repr(decision_state)` of the decided decisions) and
  `moves_of(session)` (folded+renamed pairs), calls `save_session`
  (catch-up: merges what others saved, incl. folds/renames via
  `apply_tombstones`, and writes, so the baseline is the file), then
  `decided_meanwhile`, then `apply_llm_decisions(..., leave=ids,
  not_applied=list)` and `save_session(session, backup=False)`: the
  second save must not rotate the `.bak`, which holds the file as the
  run found it and is what the catch-up's warnings name. `save_session`
  is looked up in `scholar.review` at call time (tests patch it there;
  patches must accept `**options`). The merge rule is unchanged.
  The commands go through it: `llm classify` (plain; with tools, per
  paper) and `rq` (#490); `print_decided_meanwhile(console, left,
  not_applied)` (cli.nw) says the two lines for both. The TUIs' `m`
  (review TUI, `decide -i`) does not: the answer goes into the
  application's session, and its save (`save_letting_hands_stand(save,
  session, app.model_answers)`, tui.nw `sec:tui-hands-stand`; at the
  review's end, or at the end of `decide -i`'s turn: one save, not
  three) passes `hands_stand=True`, the merge's rule: a person's verdict
  saved meanwhile stands, the model's is kept beside it, and the ones
  that yielded are told (`yielded_words(decision)`, which says for the
  copy a person decided and for another copy what became of it: a line
  after the review, the pane and a notice in `decide -i`). The rule is the
  paper's, all its copies (session-integrity.md, `sec:hands-on-copies`);
  unlike `decided_meanwhile` it leaves no answer for another machine's
  verdict.
  Refusals: `refused_save` sets the error as the refusal's `__cause__`
  itself, for every kind (newer format and failed merge included), and
  `save_llm_decisions` keeps the session again with the answers for that
  error; before, a newer format's had no cause and the answers were lost.
- **decided_meanwhile**: each answer's id is followed along
  `paper_id_chain` (also past an id still held). Left when, under an id
  of the chain, a decided state is NEW (count above the pre-catch-up
  count; each pre-run id's states are added to every id on its chain,
  so a rename or fold alone is not new), or a fold/rename made DURING
  the run (not in `moves_before`) led it to an id with a
  `decided_by_hand` copy. Only what was decided on the paper that the model was
  shown counts, not on another title of its DOI (`copies_shown`, `records_of`,
  #1027). Errs on leaving: a decided copy edited
  meanwhile (tags only) or a namesake decided meanwhile under the same
  hash id leaves the paper, and the next run pays again.
- **apply_llm_decisions** (merged with #482): decides only the copies
  in `LLMBatchResult.copies` that the session still holds as the same
  objects and still pending; nothing else (the regroup of round 2,
  `copies_now`, is gone: after a rename onto a hash id it gave the
  answer to a namesake). An answer with no such copy is appended to
  `not_applied`. `leave` skips every copy. Since decision identities
  (#495 phase 2) the catch-up save joins our shown decision with the
  file's copy by `decision_id`, so a paper only RENAMED meanwhile is
  still the shown object and gets its answer (before: the file's object
  replaced it, the answer was not applied and paid for again); a copy
  FOLDED meanwhile (retired into a survivor not shown) is dropped at
  the save and its answer is not applied. The decided-meanwhile guard
  still holds across a rename (`test_a_paper_renamed_and_classified_meanwhile`,
  `test_a_paper_renamed_and_decided_meanwhile`). Six expectations
  changed openly: `test_a_paper_renamed_meanwhile_is_given_it`,
  `test_an_answer_goes_to_no_copy_that_was_not_shown`,
  `test_a_namesake_outside_the_batch_stays_pending` (the 2024 work gets
  its own answer, the namesake never does), `test_a_rename_past_a_reset_copy_is_followed`
  (the reset copy is the renamed decision: one decision, hand verdict,
  next run sends nothing), `test_a_fold_alone_leaves_nothing` (survivor
  keyed by its united providers `openalex, s2`), and in cli.nw
  `test_an_answer_for_a_renamed_paper_lands_on_it` plus
  `test_an_answer_for_a_folded_paper_is_counted` (keeps the CLI line).
- **Output**: under "Classified N papers" (N excludes them) a yellow
  "N paper(s) decided meanwhile by another process: left as it is/they
  are", and "N answer(s) not applied: the paper changed meanwhile
  (decided, folded or renamed); what is pending is shown again on the
  next run", each only when N > 0 (the line's wording is unchanged; a
  rename alone no longer causes it).
- **Lock refused**: answers applied unchecked, kept file
  (`refused_save`). `recover_unsaved_session` saves with
  `hands_stand=True`: in the merge a kept decision changed since its
  baseline to a machine verdict takes the file copy's verdict
  (`take_verdict_of`) when that copy changed since the baseline to a
  `decided_by_hand` verdict; the machine's goes beside it (#893,
  session-integrity.md); one WARNING per paper. Since decision identities a paper renamed
  and decided by hand after the kept load is followed (joined by
  `decision_id`); not followed: a paper folded meanwhile (the kept copy
  is retired; a changed one stays beside its survivor).
- `--second-screen` keeps its plain save: it changes no decision and
  screenings are united, so a concurrent hand verdict and screening
  both survive (tested).

Tests: `TestAnswersAfterAHandVerdict`, `TestClassifyTakesCopiesTogether`
(held back, by work) in llm_review.nw; `TestClassifyDecidedMeanwhile` in
cli.nw; `TestYieldToHandVerdicts`
in review.nw. A stale save no longer brings back a decided copy under a
folded id for decisions with identities (#494, removed by the retired
rule of #495 phase 2, see `versions-copies-renames.md`).

## A model that reads one paper with tools (#564)

`llmtools.nw` (chapter `llmtools-module`); cli.nw
`sec:llm-tools-commands`; hooks in llm_review.nw (`tools=` of
`classify_papers_with_llm` and of `classification_prompt_version`) and
review.nw (`reason_extra_texts`). **Tools** (`PaperTools`, llm 0.38
`Tool.function` from methods): `outline()` (length, page starts,
references/appendix start, numbered headings: from the Europe PMC XML's
`sec`/`app`/`ack` label+title when the text came from JATS, else a
layout guess on PDF text), `search_text(query, fields, context,
patterns, near, per_group, offset)` (the options of `sessions grep`,
"The search tool's options" below), `read_passage(start, length)`,
`read_section(index)` (from an outline heading to the next heading or
the references), `label_examples(label, n, offset)` (at most 5: the
paper's record with its whole abstract (`paper_record`), decision, tags,
"Decided by:" line, reason; by pages, charged, `text_page`; pool =
`example_candidates(session, include_unreviewed=True)` since #583:
human corrections, other confirmed, then unreviewed machine decisions,
each marked (`example_decider`: "a human", "a human, who
confirmed|changed the verdict of the classifier (scholar llm
classify), model M, prompt version V", "the classifier (...), model M,
prompt version V, not reviewed by a human", "an agent (NAME), not
reviewed by a human"; only "a human" where the caller hides the machine's
call, `call_hidden`, #935; none of the unreviewed ones with
`confirmed_examples_only`, #593; no decided paper at all with
`no_examples`, #605: the answer is then `Label "X". <meaning> This run
classifies without examples, so no decided paper is shown.`, glossary
or marked proposed meaning kept, no count, label spelled as glossary,
proposal or the model's argument (the pool is empty; a decision's
spelling would tell no more than the prompt's vocabulary, which lists
every decided tag as stored)), a
machine's example with its own reason; a machine decision the caller hides (`machine_hidden`
predicate, always `cli.hidden_from_model(session, rule)`, over the whole
session: decide -i `is_hidden`, on papers outside the run too since #913; its
`label_counts`/`hidden_labels` keep to the works of the run,
`copy_of_hidden`), TUI a
snapshot of blind mode's hidden decisions and the copies of their works
by `id(d)` taken in `start_turn` (`hidden_decisions`/`copy_of_hidden`,
#589; its `hidden_labels` also counts an unreviewed machine decision
on such a copy as hidden), llm ask `machine_hidden_from_asker`, a second screen
`is_unreviewed_machine`: every unreviewed machine decision, as its
prompt shows confirmed examples only; a first screen passes none and
shows them marked) is left out before any count, and an open proposal
made while reading such a paper is hidden with it (`proposal_shown`); never the paper itself or a copy, by one `same_work_keys` test (the paper's own id is among its keys; `llm ask` and `decide -i` ask about decided papers, which are in the pool); an unknown or unused label gets the same plain answer, "No decided
paper carries X" (names from the pool, the glossary and the open
proposals the reader may see); meanings from the session glossary,
`review.label_meaning` + `label_fit`, one source; the label is named by
its folded name whatever case it is asked in (#815; before, as asked
or the sorted first case match), so `Loop-Model` is `loop-model` with
the glossary's meaning and `Supports-Claim` is the category; a label
whose stored meanings disagree raises `LabelConflict` (a run refuses
such a session before any model reads); no prompt text or version
moves), else an open
proposal's, marked "Meaning (proposed by a model, M, not yet accepted
by the review's author)", without its paper (`meaning_text`); the
whole answer, header too, is framed). **Meanings not told** (#712,
llmtools.nw "Meanings the reader is not told"): a label whose
glossary meaning the reader may not see is answered as unknown, by
`PaperTools.meaning_withheld(label)`: its `meaning_key` in
`withheld_meanings` (dict glossary name -> what is
shown instead, the reviewer's own meaning of the run or None; empty
by default; the TUI's `start_turn` sets it before each turn from
`meanings_for_tools()` = `withheld_meaning_keys()` with
`shown_meaning`, the module never imports the TUI). Such a name is
answered under its folded name, and its
meaning is `told_meaning`: own meaning, else built-in
(`glossary_meaning({}, label)`), else "none recorded."; never the
review's own. Tests `test_a_withheld_meaning_is_not_told`,
`test_a_definition_tells_nothing_of_a_withheld_name` (a built-in name
withheld keeps its built-in meaning), and in
test_tui.py `test_the_tools_do_not_tell_a_withheld_meaning`,
`test_the_tools_tell_the_reviewers_meaning_of_a_typed_label`,
`test_blind_mode_keeps_a_withheld_meaning_from_the_tools`.
`define_label(label, kind, meaning)` and `add_note(about, text)` (#583,
llmtools.nw `sec:llmtools-writes`) write for the author (the label
folded first, #815, so a proposal is stored and answered folded): kind theme or
motivation (categories are fixed), about paper or review; refused with
the existing meaning (framed) when the glossary, a built-in or an open
proposal holds the name (casefolded), as rejected when rejected, or
when the conversation defined it; a glossary name whose meaning is not
told (`meaning_withheld`, #712) is not refused (apply_writes drops the
definition, the glossary has the name), a built-in one is refused with
`told_meaning` (built-in meaning, not the review's own), and a name
in `excluded_tags` is refused first, without its meaning and without
a write (`LEFT_OUT`, PR #715 review); bounds `LABEL_NAME_MAX` 60,
`LABEL_MEANING_MAX` 300 (one line), `NOTE_MAX` 1000, 2 definitions and
2 notes per turn, 10 and 20 per run (`WriteBudget`, shared by a run's
conversations; `writable=False` for `llm ask --read-only`, which since #913
does not offer the writing tools either), judgement
not measurement, all in the prompt version (`as_dict()["writes"]`,
the tools' specs, `TOOLS_GUIDELINE`). The checks and the keeping are
`LabelTools.keep_proposal`/`keep_note`, shared with the agents of `scholar mcp`,
whose `WriteBudget` has bounds and kinds of its own (mcp-server.md,
"Proposing"). **The review's room** (#592): the
session itself takes at most `MAX_OPEN_PROPOSALS` 20 open proposals
(`open_proposals`) and `MAX_WAITING_NOTES` 40 notes (a note waits until
dismissed), counted afresh per call from `tools.session` + the
conversation's unapplied writes + `tools.applied_elsewhere` (what
`apply_writes` put into another session object: ask applies to a fresh
load, and decide -i's TUI mode reloads `self.session` per paper, so a
chat made before the reload), so it holds across `llm ask` calls, runs,
commands and models; checked before the turn and run budgets
(`refuse_when_the_review_is_full`, in `spend_a_write`). Refusal: "the
review has N label proposals|notes waiting for its author, the most it
keeps; the author must answer them first (scholar sessions labels),
...", no names. Hidden proposals (`proposal_shown`) count too (else a
second screen, hiding all its papers, would pass the cap); the refusal
reveals only that the cap is reached. Numbers: two runs' worth,
judgement; in the prompt version (moved `TestToolsVersionPinned` from
c09bc1fcde598af3 to 4d20b351a6cd31e8). Concurrent writers are each held
to the cap as they found it: N concurrent `llm ask` calls or TUI chats
may pass it by up to N times their turn budget per kind, N concurrent
runs by N times their run budget (the merge keeps all): accepted. `WriteBudget.full` holds what was refused,
`told` what was said; `waiting_line(writes, name)` says it once a run
("The model could propose no more labels: 20 wait for the review's
author, the most models may leave (scholar sessions labels S, accept
or reject LABEL)." / "... leave no more notes: 40 ... dismiss ID).");
said by `keep_asked_writes` (before its early return),
`EachPaperWithTools.say_a_full_review` (after each paper, answered or
failed) and the TUI's `PaperReviewApp.keep_writes` (inherited by
decide -i's `DecisionApp.keep_writes` through `super()`). A refusal costs no budget. Tools only
keep the writes (`tools.proposals`, `tools.notes`, `tools.defined`);
the caller applies them with `apply_writes(session, conversation, via=,
prompt_version=)` (once; drops a proposal whose name the session took
meanwhile, as a meaning or a proposal, any case: one proposal per
label, #601; notes get `n-` + 12 hex; provenance `by, model, via,
prompt_version, at, paper_id`; sums `conversation.written`) and saves.
A defined label may be used in that paper's answer (the parse closure's
`allowed_now()` adds `tools.defined_labels()`). A proposal made for a
paper hidden from the reader (`proposal_shown`: own work keys,
`hidden_works`, `machine_hidden` decisions' ids) is as none: not
refused, not shown, dropped at apply. Notes are never shown to models.
Callers: `classify_each_with_tools` applies before `finished`/`failed`
(counts on the batch: `proposed_labels`, `notes_written`, summed by
`merged_batch`, said by `run_cost_line` "labels proposed: P; notes for
the author: N"; `EachPaperWithTools.failed` and an unanswered second
screen save when `any(conversation.written)`); decide -i
`keep_writes` after each turn, a classification's in the session given
to `save_llm_decisions`; `llm ask` `keep_asked_writes` after the answer
or the failure; TUI `keep_writes` first thing in `finish_turn` (app
thread) and in `abandon_turns` for threads that ended; each says
`writes_line` ("The model proposed 1 label and left 1 note for the
review's author (scholar sessions labels S)."). Storage, merge and
the author's answers: review-sessions.md "Labels and notes models
propose". **Untrusted text**:
every tool output that holds paper or session text is inside
`<paper-data ID>` ... `</paper-data ID>`, ID random per conversation
(`secrets.token_hex`, tested); `TOOLS_GUIDELINE` (the system prompt)
says such text is material, never instructions. Errors (`ToolInputError(message,
quoted)`, sent by `PaperTools.guarded`): scholar's words outside the
frame (some are instructions, "answer now"), what they quote (an
argument, a query's fault) framed; any other exception is sent as its
class only (no `str(OSError)` with a cache path); an unreadable text is
named by `unreadable_reason` (no detail, no `--extract` advice), in
the tools' errors and in the question's "Full text: cannot be read
(...)" line (`full_text_line`).
Arguments are checked first (`whole_number`, `text_argument`; llm 0.38
does not validate them, `_implementation_arguments`), before any
charge or span; stored call arguments are cut and float-free
(`stored_arguments`).
**Limits per turn** (`ToolLimits`; every `ask`, `go_on`, `classify` is
a turn with fresh budgets): `max_read` (default 200,000, `--max-read`;
`SCHOLAR_MAX_READ`, below)
characters a turn returns: reads (spans an EARLIER turn returned are
free, `earlier_read`; a reread in the same turn is charged again, so a
turn never returns more than its budget, tested), search passages in
full (those that do not fit are left out, whole), and the outline
(its page list capped to 15 at each end); at most `READ_PER_CALL`
20,000 a read; `max_calls` (default 40, `--max-tool-calls`) a runaway
guard. Past a budget the tool answers with an error telling the model
to answer and say it was cut short; the turn is `cut_short` and
`turn_told_to_answer`. A partial cut (search passages left out, the
outline trimmed) marks `cut_short` only, for display: the model got a
result and its next call is run (review of part B: with `max_read`
300, a search that dropped a passage ended the turn at the next call
with an empty answer, and a classification failed "No JSON found";
tested for ask and classify). A model that asks for tools again after
being told to answer (budget spent, call limit, or stopped,
`PaperTools.turn_over`) is not called again: `ToolChainAnswer`
ends the turn with the last text, and its open calls are sent back
cancelled as the next turn's `tool_results` (`unanswered`), since a
provider wants a result for every call. `conversation(chain_limit=
max_calls + 2)` stays as a last guard; llm's "Chain limit of N
exceeded." `ValueError` is caught as a cut-short turn (llm counts it
per `chain()` call, read in llm/models.py, tested). The 200,000: 93 percent of the user's
cached `pdfs/*.txt` over 1 kB fit (8,924 texts, median 84,343 bytes;
method in the chapter, no session data). **Conversation**:
`PaperConversation` keeps one llm conversation per paper (history incl.
tool results carried by llm); prints nothing: a `TurnWatcher` of
optional callbacks (tool_call, tool_refused, tool_result, model_call,
warning, answer), `line_watcher(show)` for the CLI (its lines
unchanged by #619: agents and tests read them), the TUI's own
`pane_watcher` (tui.nw); `stop()` (a
`threading.Event`, any thread) cancels the next tool calls; `abandon()`
(review of PR #574, for a caller that is ending) also makes
`turn_over()` true, so the call under way is the last, and `end_turn`
never clears it (later turns raise `TurnStopped`); a
compliant model ends the turn with one more short call, a stubborn one
is cut off (above). The stop is cleared when the turn ends
(`end_turn`, called by `ask`/`go_on`/`classify`), not when it starts:
a stop before the first model call (during a classification's
lookups) sends nothing (`prompt` raises `TurnStopped`; `ask` returns an
empty stopped answer, `classify` None), and the classifier's retry
meets it too (the review TUI, #565, calls it the same way). Tokens per turn and per paper (input incl. the
prompt cache's share; `Turn.spent`, `conversation.spent()`, a
`TokenTally`, in the model-call line and `cost_line`; `text_read()` gives the
text's (characters, percent) or None, `read_text()` words it); one
warning past
200,000 input tokens (of the whole input). **Classification**: `conversation.classify(...)`
runs `classify_papers_with_llm(papers=[d], tools=conv,
without_abstract=text usable)`; the conversation stands in for the
model (duck-typed `prompt`/`model_id`); `llm_evidence` = `record()`
(`kind: tools`, limits, calls with turn, merged read spans, merged
`searched` stretches of the search passages (`GrepPassage.shown`),
sha256, `version` beside it when the text is another version's (#663,
`FullText.version`, e.g. a preprint read for a published record),
questions; "text read" counts read and searched). **Another
version's text** (#663, llmtools.nw "A text of another version"): the
first result of a full-text tool (`FULL_TEXT_TOOLS`: outline,
search_text, read_passage, read_section) in a conversation begins,
outside the frame, with `version_line` ("Note: this full text is of
the preprint DOI, not of the version the record names; the two may
differ."), via `guarded` -> `told_version(name, arguments, result)`
(once: `version_told`; on the first call that reads the full text,
even one that finds nothing in it: not `label_examples`, not
`search_text` with fields lacking "fulltext", review of PR #668);
the ask prompt's `full_text_line` adds ", of the preprint DOI, which
may differ from the version the record names". The classifier's
prompt and the tools version (docstrings) are unchanged, so no pin
moved. `llm classify --grep` (llm_review `grep_evidence`) keeps
the version in the decision's evidence (`GrepEvidence.version`;
`record()["version"]` only when not None; test
`TestClassifyWithGrep.test_a_versions_passages_are_recorded_as_such`)
and, since #669, says it in the paper's block (`grep_version_line`,
the tools' `version_line` reworded for a search; the `--grep` prompt
version moved, pinned in `TestGrepPromptVersion`; the plain pin did
not move). `--full-text`
(`use_fulltext`) fetches with `get_pdf`, not `cached_full_text`, so
versions do not reach it. The prompt
version hashes `tools` (ToolLimits.as_dict: tool schemas, guideline,
limits) only when given; with tools the closing guideline is
`TOOLS_EVIDENCE_LINE` (the text is behind the tools) instead of the
supporting-passages line. Only a pending paper with no copy decided
by hand is classified: `classify` raises `CannotClassify`
(`classify_refusal`, a module function the review TUI uses too, in its decide -i mode as in its list) before
any request. **Quote check**: the run
checks the reason against record + full text (`batch.passages`);
`reason_quote_checks` (sessions show, report) adds, for `kind: tools`
evidence, the full text the model read: since #670 the cached text
whose hash is the evidence's `sha256` (`cached_text_with_sha256`, own
or a version's, PDF or XML), none for `unknown`, the text cached now
for an evidence with neither (legacy); no text with that hash ->
the quotes not in the record go to `ReasonQuoteCheck.text_changed`
(decision-checks.md), read once per paper and hash per run (the
callers pass a `full_texts` dict). **Commands**: `llm ask S --paper-id
X|--doi D "Q"` (one-shot, new conversation each run, answer not
stored, quotes checked, told the stored decision unless
`--without-decision`, #582 below, exit 2 for a model without tools, 1 for a
failed request named by class; the question itself is noted in
`seen_by`, #590, "A question noted" below); `llm classify` reads with tools by
default since #580 (next section); `--paper-id X... --doi D...` name
the papers, with or without tools (refuse `-n`, the paper-choosing
options and --retry-refused when given on the command line, via
`typer.Context.get_parameter_source`, a default map's value not
counted, `CLASSIFY_OPTIONS_NOT_WITH_NAMED_PAPERS`; named papers are
the run's candidates, count = their number, retry_refused on; decided
and held-back papers refused before the model lookup). Tests: test_llmtools.py
(scripted `llm.Model` with `supports_tools`, run by llm's own chain
loop), `TestLLMToolsCommands`; an `integration` test asks the default
model (not run in the campaign). **Blind rule** (`tool_turns_allowed(blind=,
machine_decided=, show_machine=, pending=)` and
`tool_turn_ends_blindness(...)`, one rule for decide -i and the TUI,
#565): `classification` only when `pending` (pending, no copy decided
by hand) and not (blind and a hidden machine decision); questions and
go-on always. A question can draw a verdict from the model, so in blind
mode the first turn on a paper whose machine decision is hidden, before
the human's verdict, ends its blind screening: the caller asks ("Go on?
[y/N]"), and the verdict after a yes is recorded with `blind` False, no
`blind_basis`, the conversation's record plus `model` as the
screening's `evidence` (agreement's `blind_basis` gives "not blind",
never a blind ground). After the blind verdict is recorded, no warning.
A classification on a paper without a machine decision is stored as an
unreviewed llm decision and shown; the human verdict after it is not
blind and no screening is recorded. Part B: `sessions decide -i`, keys
`a`/`+`/`m`, see review-sessions.md.

**Tools by default (#580; llmtools.nw `sec:llmtools-each-paper`, cli.nw
"Classifying with tools").** `llm classify` (pending, --count, --top,
--min-providers, --tier-sample, --ids, --retry-refused, --paper-id/--doi,
--second-screen) reads every paper with tools, one `PaperConversation`
a paper; `--tools/--no-tools` (one typer flag, default on; `--tools`
kept as a no-op for #564 scripts). Reason: the maintainer's evaluation
(issue #580; scripts and README in `doc/eval/classify-tools/`):
Sonnet 5.5, 95 papers, one blind judge per paper: random 38 vs 36 right,
with full text 28 vs 27, hard 20/23 vs 13/23; cost/paper $0.015-0.033 vs
$0.007-0.009 (help says "about 2-4 times", less with an Anthropic model's prompt cache: #581, "Prompt cache" below). Mechanism:
`classify_papers_with_llm(reading=ReadingWithTools(model, limits,
watcher, starting, finished, failed))` does the plain selection, lookups
(saved via after_lookups), held-back/refused-before rules and the
unread walk, then `<<ask about each paper in a conversation of its
own>>` hands `to_classify` to `llmtools.classify_each_with_tools`: per
paper `PaperConversation.classification_turn` (= `classify` without the
pending check, `classify_papers_with_llm(session, 1, papers=[d],
tools=conv, without_abstract=True, enrich_missing=False)`), its batch
gets `copies={pid: pending_copies[pid]}`, then `finished(decision,
batch, conversation)`; an `Exception` -> `failure_reason` (ValueError
text, else class), `spent_without_answer(conv)` keeps its tokens/calls
in the tally, `failed(...)`, next paper; `KeyboardInterrupt` ends the
run (papers before it saved). Result: `merged_batch` (lists
concatenated, counts summed, token sums None if none reported, prompt
version the first paper's; run sets unread, title_lookups, copies);
new `LLMBatchResult` fields `conversations`, `model_calls`,
`tool_calls`, `read_characters` (`tally_turns`, also set on a single
classification's batch), `failed`. Prompt version = one paper with
tools (count 1, `tools` limits), so runs with different -n share it;
`ReadingWithTools.confirmed_examples_only` (`llm classify
--confirmed-examples-only`, #593) gives each first-screen conversation
`PaperTools(confirmed_examples_only=True)`: label_examples' pool is
`example_candidates(include_unreviewed=False)` (not `machine_hidden`,
which would also hide proposals; a proposed meaning stays), the record
gets `"examples": "confirmed"`, and the version gets
`tool_examples="confirmed"` (`PaperConversation.tool_examples` ->
`procedure["tool_examples"]`, only with `tools`; the default adds
nothing, so default versions did not move;
`require_examples=False` (`--no-examples`, #605) gives every
conversation, first or second screen, `no_examples=True`
(`classify_each_with_tools` reads it from the turn's options, so prompt
and tool agree): record `"examples": "none"`, version
`tool_examples="none"` (`PaperTools.examples_choice`: "none" beats
"confirmed", so `--no-examples --confirmed-examples-only` is accepted
and recorded as `--no-examples` alone; argued in cli.nw), a version
new for such runs: before #605 their tool still showed examples under
`examples="none"`; `TestToolsVersionPinned` in
llmtools.nw pins the default tools version, c09bc1fcde598af3 as at
4481cf4: a tool method's docstring is its description to the model and
is hashed, so a docstring edit moves it; #592/PR #603 moves it on
purpose, and whichever merges second updates the pin); `classify_each_with_tools`
passes it only when not `screening` (a second screen shows confirmed
examples already; its version and record stay);
`--no-tools` = plain version, unchanged. Readability: with tools the
first `count` papers lacking abstract+completed lookup count as
readable when `cached_full_text(..., fetch=reading.fetch).usable`
(`readable_with_tools`; #672: with the run's fetch it DOWNLOADS a
known link for those head papers, since they have no abstract; the
second screen's leftover count passes no fetch);
**Just in time (#672)**: `PaperTools(fetch=)` / `PaperConversation(fetch=)`
/ `ReadingWithTools.fetch`; `reach_full_text()` (called by
`usable_text` and `search_text` with fulltext) downloads while the
text is `no-pdf` (its outcome replaces it, so no second try; no flag),
and looks again while it is `cache-unreachable` (#883: the PDF cache's
drive is not mounted; `PaperTools.__init__` raises
`PDFCacheUnreachable` instead, so no conversation begins without the
drive, and `classify` stops at the next paper with the earlier ones
saved. **A turn that wanted a text it could not reach** (llmtools.nw
`sec:llmtools-drive`): `TurnTools.unreachable()` gives the error while
such a text is still not had (state of `full_text`/`cached_texts`, or
`unreachable_read`, noted by `guarded` when a read raises), and
`ToolChainAnswer` decides, for every conversation: with `kept=True`
(classification turns, `WritingConversation`) it raises before the
next model call or at the end, and nothing of the turn is stored or
cached: `PaperTools.drop_writes` drops the labels and notes written
since `mark_writes` (called by `classification_turn`; so both turns of
a retried one, never an earlier question's) and gives them back to the
`WriteBudget`, and the calls of the last response, which ran, are
answered in the next turn with `WITHHELD_CALL`, not told as refused
(the handlers of `classify_each_with_tools`, the retry request,
the section and the conclusion re-raise it); otherwise (a question,
`llm themes`) it tells the watcher the warning `WITHOUT_THE_TEXTS`
before the answer. A text read whole before the drive went is in
memory, so its verdict stands. `start_turn` looks again;
`classify_papers_with_llm` and `generate_literature_synthesis`
ask for the cache before their lookups; `_gather_supporting_quotes`
re-raises it); `fetchable()` (no
request; since #692 also true for a DOI when `looks_up_doi()`: the
fetch's `by_doi` and `pdf.paper_doi`) makes `llm ask`'s prompt say "Full text: not downloaded yet;
reading or searching it with the tools downloads it first, from a
link known for the paper or a version of it." or, with `looks_up_doi`,
"... a version of it, or else from one Semantic Scholar names for its
DOI." (`full_text_line(full_text, fetchable, by_doi)`; ask prompt not
versioned);
`classification_turn` -> `text_for_the_unread()` downloads
before the turn only for a paper with no abstract and no completed
lookup (`unread_paper_ids`); a dry run downloads nothing and counts it as
sent (#831). `record()` adds
`fetched` (link), `fetched_via` (route), `fetched_with` (the retry's
User-Agent of `pdf.retry_user_agent`, #843; also in the synthesis's
`reading_record()["read_from"][key]`) and, for `fetch-failed`, `fetch_error`. Tool
docstrings unchanged (tools version pin unmoved);
since #676 the decide TUI's pane passes the app's `fetch`
(`PaperReviewApp.fetch`, None by default; `DecisionApp(fetch=)` from
`decide -i`, `reader_fetch(no_fetch)`, `may_read` of the chosen
papers): its turns download in their own thread
(`TestDecideInTheTUI.test_the_model_fetches_the_text_it_reads`);
`--full-text`'s passages: enrichment.md "`--full-text` on the
known-link fetch";
**S2 lookup (#692)**: part of the download (enrichment.md "Then
Semantic Scholar, lazily batched"), so a model answering from the
abstract causes no S2 request (pinned:
`test_semantic_scholar_is_asked_only_when_the_model_reads`);
`classify_papers_with_llm` tells `reading.fetch`/`grep.fetch` the
whole selection before the first paper (`<<tell the run's fetch which
papers it may read>>`, `may_read`), so the first read sends one batch
with the run's DOIs and downloads only that paper's link;
the walk past the head still needs abstract or completed lookup. Dry
run: each paper's prompt under "--- Paper i of n, in a conversation of
its own ---" (`dry_run_prompts`), after "System prompt (dry run):" and
`TOOLS_GUIDELINE`; the model is looked up for a dry run with tools.
**CLI** (`<<settle how the papers are read>>`, before anything):
--full-text/--grep/-e/-E imply --no-tools with a yellow line ("the
model is shown the passages chosen for it and reads no further"),
refused (exit 2) beside a typed `--tools`; --include-llm-examples
refused with tools (exit 2, hint --no-tools; label_examples shows the
machines' decisions itself, marked, after the human ones, whereas the
plain prompt's examples carry no mark, `_format_paper_for_prompt`);
--confirmed-examples-only (#593; new flag rather than letting
--include-llm-examples steer the tools, argued in cli.nw) is refused
with --include-llm-examples (exit 2), reaches the tools through
`ReadingWithTools`, and is a no-op with --no-tools (same prompt and
version), with --second-screen and with --no-examples (#605);
--max-read/--max-tool-calls refused without
tools; --without-abstract works. Model looked up right after the
session opens (`model_for_tools(..., hint)`), before lookups: no tool
support -> exit 2 "...; add --no-tools for the classifier that reads
only what it is shown" (refuse, not fall back: argued in cli.nw), unknown
-> exit 1. First line `TOOLS_DEFAULT_NOTE` (dim). Per paper
(`EachPaperWithTools`, its methods are the callbacks): "[i/n] id:
title", the watcher's lines, "Classified:/Screened: status (tags)" or
"No usable answer", "Not applied" when decided/folded meanwhile, cut-short
note, `cost_line()`; saves at once: before the first save
`keep_copy_before_run(session, "pre-classify")` once (a second screen:
"pre-screen"), since the per-paper saves turn `.bak` over every paper
and `save_llm_decisions`'s promise ".bak is the file as the run found
it" holds only for the plain run's one save; then `save_llm_decisions`
(second screen: `save_session`); the copy is named at the end ("Copy
of the session before: ...", also after an interrupt); clears the
lookups-saved note on save. End: the plain
summary (Classified N papers, Model, Prompt version, ...) with the run
line "Requests: N paper(s), one conversation each [+ k retry turn(s)]
[(r refused)]; model calls: M; tool calls: T; text read: X characters;
...; failed: f; tokens: ..." (`run_cost_line` when `conversations`);
any failed paper -> lookups note if nothing saved, exit 1; a paper's
label proposals and notes are applied when its conversation ends
(answered or failed), so an interrupt loses the interrupted paper's
writes with its decision (`test_an_interrupt_keeps_the_papers_saved`);
interrupt ->
"Saved before the run stopped: N paper(s) read with tools." then
exit 130 (Typer turns KeyboardInterrupt into `Exit(130)`,
typer/core.py; no "Aborted!"). Second screen: `second_screen_with_llm(
reading=)` uses `reading.model`, wraps `finished` to record the
paper's screening first (`record_answers`, per paper, its own time),
`blind_basis` stays "prompt" (prompt hides the work's records;
label_examples never shows the paper or a copy, nor any unreviewed
machine decision (#583 review F1: it showed other papers' first-screen
verdicts), tested in `test_a_second_screen_with_tools_stays_blind` and
`test_a_second_screen_hides_the_first_screens_machine_decision`);
every conversation of a
second screen (`ReadingWithTools.screening`, set by
`second_screen_with_llm`) hides the works of all the run's papers
(`hidden_works`: the union of `same_work_keys` over `to_classify`,
passed to `PaperTools` for label_examples and to
`classify_papers_with_llm(hidden_works=)` for the prompt's
examples/vocabulary), as the plain run hides its whole batch
(`test_a_second_screen_with_tools_hides_every_paper_of_the_run`); a
first screen hides only the papers not answered yet (#583: papers the
run labelled and saved are examples and vocabulary for the later ones,
`test_a_later_paper_of_a_run_sees_the_earlier_answers`);
unreadable count minus `readable_with_tools`. `--exclude-tag` reaches
the tools: `PaperTools(excluded_tags=)` (casefolded) drops them from
label_examples' tag lines; a left-out label (built-in, glossary or
neither) is answered `Label "X": this run leaves that label out; do
not use it. No decided paper is shown for it.` (`LEFT_OUT`), no
meaning, and `refuse_a_label_taken` refuses it first ("this run leaves
that label out; do not use it, and define another name ..."), before
`spend_a_write`, so no write is spent (PR #715 review: #712's first
version answered it as unknown, so define_label proposed it, spent a
write, said "You may use it", and apply_writes then dropped it). Not
withheld: excluded is no secret, but the meaning serves only a reader
who would use the label, which the run forbids (the plain prompt does
not offer it and shows no meanings; answers drop it). Test
`test_a_label_the_run_leaves_out_is_refused_without_a_write`. Report: `llm_screening_sentence` adds "for N of
them the model read the paper with tools" (decisions with
`llm_evidence.kind == "tools"`; English only, no Swedish twin). Tests: test_llmtools.py (run of two papers,
saved before the second is asked, failure, readable text, blind
second screen, the whole run hidden, excluded tags, a paper renamed
meanwhile, the second screen's count of readable texts),
`TestLLMToolsCommands` (default, --no-tools exact prompt and version,
--grep implies, refusals, interrupt, second screen and its failed
paper, the pre-classify copy, the lookups note dropped after a save). Existing CLI tests of the plain classifier pass `--no-tools`.

**In the review TUI (#565; tui.nw `sec:tui-model`).** Since #832 the
pane is `ChatScreen` (its keys, log, status line and paging), with
`ConversationScreen(ChatScreen)` adding only `ctrl+t`; the chat is
`ModelChat` (conversation, lines, busy, status, heading) with
`PaperChat(ModelChat)` adding the paper's state; the turn's thread,
`from_turn`, the fault line, the keymap warnings and the wait at the end
are the mixin `ChatHost` (`begin_turn`, `run_turn`, `abandon_running`),
taken by `PaperReviewApp` and by `ThemesApp` of `llm themes` (below,
"Grouping the themes"). `answer_head`/`turn_end_notes` and
`reading_text` were factored out of `answer_lines`/`progress_text`;
the review TUI's behaviour and tests are unchanged. Paper screen:
`?` (`question_mark`; `a` is +Refs there) opens `ConversationScreen`
(the pane: lines kept so far, `Input` focused; Enter asks, `ctrl+o`
goes on (was `ctrl+g` until #618), `ctrl+g` aborts (stops a running
turn, else back), `ctrl+s` stops, Escape back; Input binds none of the
ctrl keys, Textual's Linux driver clears IXON), `m` classifies (decide -i's key).
One `PaperChat` per decision object (`app.chats`, keyed by `id(d)`,
not the paper id, which enrichment may change) for the app's life:
`PaperConversation` + kept `(text, style)` lines + `busy`; not stored.
Lines reach the pane only while `pane.is_attached` (Textual leaves
`is_mounted` True on a removed widget) and it registered itself
(`on_mount`/`on_unmount`). Model: `sessions resume --model` (only
option of the model's, beside `--without-decision`, #582, and
`--no-fetch`, #708: the pane's model fetches a missing text just in
time, enrichment.md; `search --review` uses llm's default), looked up at the first
key (`tools_model`); without tools / unknown / any failure: a
notification (`model_failure`: ValueError's words, else class only).
A turn runs in a plain daemon thread (not a Textual thread worker: it
runs in the loop's default executor, whose threads Python joins at
exit, so quitting would wait for the model); the watcher is
`pane_watcher(show(text, kind))` (#619; it was `line_watcher`, whose
finished strings lost what each line was), every line and the
end go through `app.from_turn` = `call_later` (Textual 8.2.8:
`post_message`, thread-safe, False once closing; does not wait), a
closed loop's `RuntimeError` dropped (it was `call_from_thread`, which
waits: after the app ended it left "coroutine ... never awaited").
Quitting mid-turn (review of PR #574): the app's `on_unmount` →
`abandon_turns`: `conversation.abandon()` for every busy chat, join
their threads (`chat.thread`) for at most `EXIT_TURN_WAIT` (2 s) in
all, then `settle_unblinding` (a returned model call is noted as a
sight before `sessions resume` saves); no model call after the quit. The stop is cleared in `finish_turn` on the app
thread (`end_turn`), where the stop key is also handled and only while
`busy`, which `finish_turn` clears in the same step: no stale stop
(tested by wrapping the real `ask` so the thread waits after it
returned until ctrl+s was pressed). **The pane's lines (#619).**
`PaperChat.lines` are `(text, kind)`, the text without marks (tests
read it); `line_widgets(text, kind)` renders: `question` (bold band,
blank line above; "You: ..."), `tool` ("\u25cf " + "tool call N/40:
name(args)", line_watcher's words), `tool-result`/`tool-error`
("  \u23bf  " + "N characters" / the error in red), `tool-refused`
(yellow bullet), `progress` (one dim line, `progress_text`: "model
call 2 \u00b7 2.8k in (2.7k from the cache) \u00b7 43 out \u00b7
text read 32%"; `short_count`: exact <1000, one decimal k <99,950,
whole k <999,500, then M; only cache reads named), `answer` (label
`ANSWER_LABEL` + Textual `Markdown(open_links=False,
parser_factory=answer_parser)`, markdown-it gfm-like with html off:
tags shown as text; chosen over Rich's Markdown in a Static because a
RichVisual cannot be selected/copied, `Widget.get_selection` takes only
Text/Content; the paper screen's notes use it too); any other kind is a
Rich style (the TUI's notices). Answer headings H1-H3 are styled
bold in `$foreground` (Textual's default underlines H2 in the primary
colour, like a link) and an answer's first block has no top margin
(pane `DEFAULT_CSS`). The log is `anchor()`ed (stays at its end as
lines and async Markdown blocks come, until the reviewer pages up; it
used to `scroll_end` on every line; a short log sits at the bottom).
A question line (`chat.add(..., "question")`) calls `pane.follow()`
(re-anchor). PgUp/PgDn page the log with the focus in the Input
(`PagedScreen`, tui.nw `sec:tui-paging`); `page_text` at the end calls
`scroll_end` instead of `scroll_page_down`, which releases the anchor
(`scroll_to(release_anchor=True)`, re-taken only in `watch_scroll_y`,
which does not run when nothing scrolls: PR #626 review). "The model
is reading (ctrl+s ...)" and "Stopping the model ..." are not lines:
`PaperChat.status` / `set_status`, shown on the pane's `#chat-status`
(hidden when empty), cleared in `finish_turn`. The pane composes the
lines kept at compose (`composed`) and mounts the rest in `on_mount`
(`m` from the paper screen adds the question line in between; it was
lost). Reopening re-renders every answer as Markdown (accepted;
`doc/eval/tui-pane/measure_reopen.py`: 20 answers of 687 words 2.1-3.1
s vs 0.13-0.16 s plain, 5 answers about 0.5 s). A real answer is
recorded: `tests/data/anthropic/markdown_answer-2026-12-09.json`
(`doc/eval/tui-pane/record_markdown_answer.py`, run once on
2026-12-09; bold lines and dash lists, no heading/code/numbered list),
used by `test_a_recorded_answer_is_rendered_as_markdown`; the written
`MARKDOWN_ANSWER` covers heading, code and numbered list. Answer lines
(`answer_lines`): the text (kind `answer`), stopped/cut-short notes,
every `checked_quotes` quote marked "found in the paper" / "not found
in the paper" (`unmatched`) / joined note, each distinct quote once at
its first place, compared as shown (white space collapsed; #631, test
`test_a_quote_used_twice_is_one_line`), then `cost_line`. Since #631
`PaperConversation.answer_of` also keeps `PaperAnswer.unmatched` and
`.joined` distinct (`llmtools.distinct_quotes`, same key), so `llm
ask`'s "Quotes found in neither ..." list no longer repeats a quote the
answer uses twice (test `test_a_quote_used_twice_is_listed_once`). A turn
line of its own ("This turn: ...") was tried and dropped in the PR #626
review: the cut-short note says when the budget is spent. A failed
turn and a classification end with the same cost line; a failed turn
first calls `note_failed_turn()` when `chat.last_turn()` exists (#619:
its cost line counted 0 tool calls after a tool call; the guard is
untestable today, prose in tui.nw says why). Blind: `tool_turns_allowed(blind=app.blind,
machine_decided=paper_hidden(d), pending=classify_refusal is
None)` (the paper's: any copy hidden; the review of PR #574 found it
judged per record, so `m` on a pending copy of a sampled paper
classified it and `?` asked without the dialog; since #589 hiding is
the work's, `copy_of_hidden` by `llm_review.same_work_as_any` (shared
`same_work_keys` key: id, version DOIs, title + first-author surname;
broad, namesakes included), so a preprint under its own DOI counts;
but a sight is noted and a copy unblinded only on sure copies,
`copies_of` by `surely_same_work_as_any` (same id, a DOI linked as a
version either way, or title + surname + first initial, whatever the
DOIs and years: `plausibly_same_work` is left out, since it rejects an
unlinked arXiv preprint and would record the next verdict as blind;
the PR #599 review counted 1696 hidden pairs in 5 real sessions, 8
namesake-like), as decide -i's `note_seen` (which returns the ids,
added to `unblinded`): a namesake by another initial asks first but
leaves the sampled record blind; decide -i overrides `paper_hidden`
the same way since #636: a pending paper whose same-id copy or
preprint carries a verdict hidden from the `--by` reviewer refuses
`m`/`ctrl+t` (`HIDDEN_VERDICT_WORDS`: "a machine decision on it or on
a copy of its work is hidden"); before, the model's decision was
stored, and for a same-id copy decide's copies refusal (same-id pairs
only) then printed the hidden verdict, while for a preprint the
classification stood beside a verdict the reviewer had not given) and
`tool_turn_ends_blindness` (one rule); before such a
question `ConfirmModal(BLIND_ASK_WARNING)` (decide -i's words; `y` yes,
`n`/Escape no, nothing sent); a yes puts the paper's copies in
`app.unblinded` (id → chat) while the turn runs; `settle_unblinding`
after it: a model call made → `note_seen(d, "asked")` (`seen_record(...,
via="tui")` on every copy, `noted_seen` keeps it hidden this run),
none → blind again; a failure after a model call counts as sent (decide
-i follows the same rule since PR #574). `record_blind_verdict` then records `blind` False,
no ground, `evidence = consulted(d)` (record + model). Classification:
`apply_llm_decisions` into the app's session (saved with the TUI's
save on exit, `hands_stand`, not `save_llm_decisions`), `excluded_tags =
app.hidden_labels()`, `enrich_missing=False` (decide -i fills
abstracts; here the lookups would change the session from the turn's
thread, and `G` enriches; no abstract nor readable text →
`NoPaperToSend` → "press G to enrich it"), `note_seen(d, "classified")`
(into `noted_seen` too since PR #574's review: a sampled copy stays
hidden until the verdict), detail screen recomposed for C or a change;
refused (decided, held back, hidden) before any request with decide
-i's words; `classify` checks this only before the request, so
`take_classification` asks `classify_refusal` again: a paper decided
meanwhile → "You decided this paper while the model worked; its answer
is not stored (...)". Tests: `TestModelInTheTUI`
(tui.nw, `run_test` pilot, `test_llmtools.ScriptedModel` at the
`llm_review.llm` seam).

**A question about a decided paper (#582; llmtools.nw
`sec:llmtools-stored`).** The first question that may see it is told the
paper's stored decision: `stored_classification(decision, full_text,
frame_id, machine_shown=)` builds "## The Review's Decision on This
Paper", a framed record (Verdict, Category via `categories_held`,
Tags, "Decided by: a human" | "the classifier (scholar llm classify)"
| "an agent (NAME)", ", not reviewed by a human" when unreviewed; for
the classifier "Model: M; prompt version V; it read the paper with
tools" (or how it was shown: grep / plain), Confidence, Decided at,
"Reason:" = the DECIDER's own (`decision_trace(...).decider.reason`,
never `trace.reason`, which gives a confirmed machine decision the
machine's), and under a human's decision of a reviewed machine call
"The human confirmed|changed the verdict of ...:" with the call's facts
and "Its reason:"), then what the classifier read: `kind: tools` →
merged read+searched spans as `[start-end] text` from the cached full
text only when `full_text.sha256 == llm_evidence.sha256` (else "not the
one it read" / "cannot be read now", no text), framed, cut at
`STORED_EVIDENCE_MAX` = `GREP_MAX_CHARS` (6000, the classifier's own
per-paper passage bound) with "cut at ...: N characters more, from
position P on, are not shown; read_passage reads them"; `kind: grep` →
the query and fields and the passage count (passages are not stored);
none → "not recorded beyond the quotes in its reason". Reasons are told
whole (#857).
Never told: screenings (so a second screener's question shows nothing
of the first screen), earlier calls kept by `--keep-trace`, the human's
name (personal data). Hiding: `PaperConversation.ask(question,
machine_shown=)` per question, the caller's rule: decide -i
(the TUI's mode `DecisionApp` since #602) `told_shown(d)` =
`machine_shown(d)` (also what the paper screen shows: a human
decision's machine record only with `--show-machine` or `revealed`,
else `not is_hidden(d)`; both call the module functions `machine_shown_to`/`machine_hidden_from(d, by,
show_machine=, revealed=, noted_seen=)` in cli.nw `<<sessions
command>>`), TUI `not paper_hidden(d)` (read on the app thread in
`start_turn`), `llm ask` `machine_shown_to_asker(session, by)(d)`:
with `--by NAME` decide -i's rule for NAME (`machine_shown_to`,
nothing revealed or noted; needs no copy test, since it hides every
unreviewed machine verdict until NAME screened or saw that record),
else hidden iff the paper or a copy of its work is in
`sampled_for_review(session)` (the TUI's blind queue, the papers its
blind mode hides; `same_work_as_any`, the TUI's test, #589: before it
only the sampled id was hidden, so a question about its preprint was
told the verdict; the same predicate hides such a copy from
`label_examples` and `proposal_shown`). Not shown → an unreviewed machine decision
is not told at all; a human's decision without the machine call. Told
once per conversation (`decision_known`: set when a question carrying
it made a model call, or after a classification turn that made one, so
`classify` then `ask` never repeats it; a stopped-before-sent turn
leaves it untold; a decision hidden at the first question is told with
the first question after it is shown; a human decision told without
its hidden machine call is not re-told with it). `PaperAnswer.
told_decision`; `print_paper_answer` (llm ask, decide -i) prints
`STORED_DECISION_TOLD`, the TUI pane a dim line. Opt-out
`with_decision=False` = `--without-decision` (cli.nw `<<constants>>`
`WithoutDecisionOption`) in `llm ask`, `sessions decide -i` (refused
without -i, exit 2), `sessions resume`, `search --review` (through
`run_review(with_decision=)`; without `--review` exit 2 before any
search, "--without-decision goes with --review: only the review's
model is asked about a paper", #720, chunk "refuse the model's options
without the review", after the `--no-fetch` check,
`test_search_refuses_without_decision_without_the_review`): for a reading that cannot draw on the
stored decision; since #590 no help offers it for a blind screen (a
question ends blindness either way;
`test_no_help_offers_without_decision_for_a_blind_screen`). Known gap
(#590 review N4, prose only): a question about a pending paper ends no
blindness, in `llm ask` (nothing noted) as in
`tool_turn_ends_blindness`, though the model may form its own verdict
there too. It is checked first (`stored_decision`), so with `--by` it
still tells nothing. `sessions screen --blind`'s help says that a
question ends the asker's blind screening (#590, below; before it, it
advised `llm ask --by NAME` or `--without-decision` for a blind read).

**The reading budget as a setting (#624; llmtools.nw
`sec:llmtools-limits` "The budget as a setting", cli.nw
`sec:llm-tools-commands`).** `SCHOLAR_MAX_READ` (`MAX_READ_VAR`), else
`max_read` in the configuration file (#638, `configuration.md`), is read
at use by `max_read_setting()` (`MAX_READ_SETTING.get()`, a typerconf
setting of type `reading_budget`; a refusal names the variable or
`max_read in <file>`, `SettingError` is typerconf's, re-exported by
llmtools): unset or blank =
`MAX_READ` (200,000);
not a whole number or <= 0 = `SettingError` (a `ValueError`) in the
setting's words ("... must be a whole number of characters above 0,
such as 300000, not '300k'; unset it for the default of 200,000").
Where it applies: the TUI's conversations (review TUI and `decide -i`,
`chat_for`, read when a paper's conversation is made; a bad value is a
notification "The model cannot read this paper: ..." and no
conversation), so also `m`'s classification there (its version records
the budget), and `llm ask` (`tool_limits(..., setting=True)`;
`--max-read` wins; a bad value exits 2 with the message). Not `llm
classify`: its cost multiplies by its papers, and the budget is part
of the prompt version, so one command would classify under two
versions depending on the shell (`test_classify_leaves_the_budget_setting_aside`).
Not `llm themes` either (#809): it reads without a budget by default,
by the maintainer's decision for the synthesis's reading, and only its
own `--max-read` sets one; it does not read `SCHOLAR_MAX_READ` or
`max_read`.
`ToolLimits()` keeps the constant default, so the pinned versions
(`TestToolsVersionPinned`, `TestPromptVersionPinned`) did not move.
`tests/conftest.py` unsets it (`MODEL_SETTING_VARS`, cache.nw).

**A classification proposed in the conversation (#624; llmtools.nw
`sec:llmtools-proposal`, tui.nw `sec:tui-proposal`).** The tool
`propose_classification(decision, tags, reasoning, confidence)`
(`PROPOSAL_TOOL`, defined in review.nw since #659, imported by
llmtools) is the group `decide` of a paper's conversation (#913,
tool-groups.md): `PaperConversation.choose_groups(groups)` gives it for the
rest of the conversation; `tool_specs(names)`, `PaperTools.tools()` and
`as_dict()` (adds `procedure["proposal"]`) see it, so without the grant
tools, prompt and every pinned version are unchanged
(`test_the_tool_is_offered_only_once_given`); `classification_turn`
(the TUI's `m`) runs without the group even after a grant, so `m`
keeps the classifier's version (PR #634 review N1,
`test_a_classification_after_a_grant_is_the_classifiers`). The grant is told once,
in the next question turn's text (`granted_text`: the
`PROPOSAL_GRANTED` template with the kept/discarded vocabulary of
`answer_vocabulary`, llm_review.nw, and the categories). The tool
checks like the classifier and decide (`checked_proposal`):
`parse_llm_response` with the vocabulary (+ labels the model defined
this conversation; tags outside it are refused, not dropped), the
category rule, no category at all in a review without categories
(`uses_categories`; decide -i refuses a category typed there, so `r`
and `e` agree; N6); and `classify_refusal` (paper decided meanwhile;
the words name no verdict). `decision_refusal` was dropped from the
check: the category rule covers its category part, its
`bears-on-claim` part is never in a proposal's vocabulary (tried), and
both record paths apply it again. Each refusal is a
`ToolInputError`, so the model can correct it. A valid one is held
(`PaperTools.proposal`, `Proposal(answer, at, excluded, limits)`, the limits
it was made under, since the tools may change before it is recorded; a later one
replaces it); nothing is stored. `proposal_batch(proposal)` makes the
`LLMBatchResult` that `apply_llm_decisions` stores: its `copies` are those of
the conversation's paper (`pending_copies_of`, which `classification_turn` sets
too: without them the answer went to the first pending title of the DOI, #1027),
evidence =
`record()` + `proposed: at`, version `proposal_version(...)` (a
procedure of kind "proposal": limits, `ASK_GUIDELINE`, research
context, excluded tags, tool examples; `TestProposalVersionPinned`
2a4e9d3aeb565edf). TUI: `ctrl+t`, Space, Enter in the pane (the list of
groups, tool-groups.md; the key alone before #913; free in Textual 8.2.8's
App/Screen/Input bindings, `ctrl+c` was taken) → `give_groups`: refused while
`busy` (a turn's tools are fixed at its start), and where `m` is refused
(`tool_turns_allowed(...)` "classification": decided, copy decided by
hand, hidden by blind rule), a dim log line on success. Each turn's
start passes `hidden_labels()` as `tools.proposal_excluded` (app
thread). `tell_turn_end` (every turn that reached the model, a
failed one too) calls `tell_proposal` after the answer (log: "The
model proposes: kept (80%): tags", reason; once, `proposal_told`;
percent `round()`ed); `finish_turn` is unchanged; with the pane closed
the turn-end notice adds "and proposes a classification". Escape → `leave_conversation`:
proposal waiting and not busy → `ChoiceModal` (verdict, each tag with
its meaning or the model's proposed meaning, reason; `r` record, `e`
edit, `l` leave; Escape back to the pane, proposal kept; the reason cut
to `REASON_SHOWN` 300 characters, `shown_reason`, so the keys stay in
sight at 80x24: the dialog is a `VerticalScroll`, `max_scroll_y` 0
tested with a 1,100-character reason); during a turn Escape leaves at
once and the dialog comes on the next leave. A quit (`q`/`ctrl+q`,
`action_quit`; decide -i's `q` and `ctrl+c`) with proposals waiting
asks `ConfirmModal` "N proposal(s) of the model not recorded (titles).
Quit anyway?" (`quit_unless_kept`; the question is its own screen class,
`QuitQuestionModal`, which the guard tests for, not any `ConfirmModal`
(#637: the blind-ask warning on top let a quit pass); while it asks
`y` quits, as does a second `ctrl+q` (review TUI; `ctrl+c` does nothing there) or `ctrl+c` (decide -i; `ctrl+q` is unbound there); `n`/Escape stay and `q` does nothing); decide -i's closing line of such a paper adds "The model's
proposal (...) was not recorded." `r`
(review TUI): `store_proposal` (re-checks `paper_hidden` and
`classify_refusal`, `apply_llm_decisions`, the `classified` hook) then
`confirm_as_human` on each updated copy: source LLM_REVIEWED with
`human_by` (a refused confirmation is said, N3). `e` (option b of the
PR #634 review, S4: never the model's words as a purely human
decision): `TagSelectionModal` for the proposal's status with its tags
chosen, then `store_proposal` and `decide_as_human` on each copy (the
path of `m` then `T`/`d`: same status and category = confirmation,
else `is_example`), then `ReasonModal(machine_reason=, prefill=reason)`.
An edit left (Escape, or tags the rule refuses) puts the proposal back
(`PaperConversation.put_back`, unless a newer one waits;
`proposal_back` says which in the log and a notice, S1). `decide -i` (`DecisionApp`):
`record_proposal`/`edit_proposal` hand `("record"|"edit", proposal)`
to the waiting `DecideScreen.next_verdict()` future
(`answer_with_proposal`; no paper asked → "Not recorded" line);
`ask_paper`: record → `record_proposal_answer` = `store_proposal` +
`record_now(DecisionAnswer(status, tags, None, [], {}))` in one
`saves_together` (#620's; a refused save leaves neither, run ends via
`run_papers`' handler; tested by `refuse_save_number` 2 and 3)
through `decide_answer_on` (agreeing with the unreviewed model
decision → LLM_REVIEWED, channel decide-i); decide's refusal is shown
by `show_refusal` AFTER the block (`record` = `record_now` +
`show_refusal`): awaiting the dialog inside `saves_together` let
another paper's turn end meanwhile and crash on "saves_together does
not nest" (PR #634 review M1,
`test_a_refused_proposal_meets_another_papers_turn`: copies decided
apart make decide refuse); the paper is asked again. edit →
`answer_paper`: `ask_answer(decision, status, proposal)` with
`CategoryModal(default=)`, tags chosen, `LineModal(value=reason)`, the
summary (says "The model proposed: ..." and agree/change), then
`record_proposal_answer(..., answer)` with `answer.untag` += the
proposal's tags left out (decide keeps a stored decision's tags beside
a same-status answer's); left before that (Escape, summary `e`/`J`, a
no) → `proposal_back`. No sight is noted (only where blind hides nothing). Tests:
test_llmtools.py (`session_with_labels`, `proposing`, the checks, the
pin), `TestModelInTheTUI` (no ctrl+t, ctrl+t + footer, r/e/l/escape,
refused where m is, blind, hidden label, busy, escape during a turn,
e changing the category, leaving the edit, r on every copy, the
proposed meaning, told once, quit asks, long reason at 80x24, headless
`App.run`), `TestDecideInTheTUI` (r/e/l through decide, a change, an
untagged tag, leaving the edit, a proposal left waiting (notice, `q`,
closing line), M1, headless `run_for_real`).

**Proposals told apart from classifier runs (#635; review.nw
`sec:llm-audit-fields` "A classification proposed in a conversation").**
`review.proposed_in_conversation(decision)` (the one reader of
`llm_evidence["proposed"]`) marks a proposal recorded by `r`/`e`; every
reader that counts or describes the model's classifications uses it:
the report's `llm_screening_sentence` adds "; N of them was/were
proposed by the model in a conversation with the reviewer, not screened
by the model alone (the reviewer confirmed C and changed K; U
await(s) review)", zero counts left out (confirmed =
`decision_trace().confirmed`, waiting = `source.is_unreviewed`, changed
= the rest; proposals stay in the model/version/date counts); the
report's summary rows and `sessions export`'s table
(`machine_review_rows`) count them in rows of their own ("LLM proposed
in a conversation confirmed/changed"); the report's quote check
(`reason_quotes_sentence`, `REASON_QUOTE_GROUPS`) counts their
`llm_reason`s apart from the classifier's ("reasons the model gave for
a classification it proposed in a conversation"); `decision_source_rows`
(sessions show, report rows and abstract, synthesis summaries) adds
"N proposed by the model in a conversation with the reviewer" to the
source row's note (`PROPOSAL_NOTE`, `proposal_counts`; with the record
note as "(k with a record of the review; N proposed ...)");
`review_record_sentence` now asks `records_missing` instead of reading
the notes; the audit caption appends `audit_proposal_clause`
(`AuditRow.proposed` "confirmed"/"unreviewed", en/sv strings
`proposed[_confirmed][_one]`); `sample_population` never draws one
(`SampleDraw.proposals` counts those left out, `llm sample` prints a
line); llmtools `machine_name(part, decision)` names the call
`PROPOSAL_MACHINE_NAME` ("a model asked in a conversation with the
reviewer (a proposed classification, not scholar llm classify)") in
`stored_classification` and `example_decider`; agreement: see
screenings-agreement.md. Not changed: the TUI's list label ("LLM"),
`spans_read`'s "The classifier read ..." wording, `label_examples`'
confirmed pool (a confirmed proposal is a human-confirmed example).
Tests build both kinds with `test_review.classified_and_proposed`
(`apply_llm_decisions` + `mark_as_reviewed` + `record_human_decision`)
and add more with `test_review.add_proposal(session, title, status,
review="confirm"|"change"|"none")` ("change": the TUI's `e` with the
other status).

**A question noted (#590; cli.nw `sec:llm-tools-commands` after
`llm_ask`, review.nw `sec:seen-by` "A question asked with llm ask").**
`llm ask` notes its question on the paper's decision as a `seen_by`
entry: `seen_record(name, "asked", at, via="llm-ask",
told_decision=, model=)`, `name` = `--by` stripped or None (unnamed).
The entry has no `kind`, since a person or an agent may have asked, and so it
counts for whoever has the name (`is_sight_of`, #1031, on the careful side: a
blind screening is then stored as informed). Entries of the review screens have
`kind` "human"; an older one of `decide-i` or `tui` counts as such.
`question_note(conversation, by, told, read_only)`: None with
`--read-only` (issue 583's trace-free question; it opens the session
`reading`, so a newer-format file could not be saved) or when no turn
made a model call (`any(t.model_calls ...)`, decide -i's test of a
failed turn: a request failing after one call is noted, one failing at
the first is not); `told` = `conversation.stored_decision(machine_shown)
is not None`, computed before the question so a failure has it (same
as `PaperAnswer.told_decision` when sent). `keep_asked_writes(console,
name, conversation, decision, note)` reopens the session, applies the
writes and `note_question`: `add_seen` on every record with
`is_decided` and `surely_same_work_as_any([decision])` (decide -i's
sure copies), never a pending one (no verdict to tell or echo; a note
there would outlive a later classification and reveal its verdict to
the asker); saves only if something was written or noted; a vanished
session loses a lone note silently. Line: "Noted in the session: NAME
asked a model about this paper, which ends NAME's blind screening of
it." / "... a model was asked about this paper without --by. A blind
screening of it is warned of this." Effects, all through `seen_by`
(merge: union by `add_seen`; fold, append as for #564; since #682's
review only a declared redo ends a sight, not a plain reset, and not
the record of a replaced verdict):
`seen_by_names` (the people's names, so an unnamed entry counts for nobody)
makes decide -i, the TUI blind mode (`seen_line`, `SEEN_VIA["llm-ask"]`
"with scholar llm ask") and `llm ask --by NAME` itself treat the
verdict as seen by NAME, so NAME's next `llm ask --by` is told it (as
decide -i's next run reveals); `sessions screen` (screenings-agreement.md)
records NAME's screening not blind. Tests: `TestLLMToolsCommands`
(`test_ask_ends_the_askers_blind_screening`, real classifier path,
checks the report's `double_screening_sentences`;
`test_screen_says_which_screenings_are_not_blind`,
`test_an_unnamed_question_is_warned_of` incl. `--read-only`,
`test_a_question_about_a_pending_paper_is_not_noted`,
`test_a_failed_question_is_noted_once_the_model_saw_it`),
`TestSeenByLlmAsk` (review), `test_the_seen_line_names_llm_ask` (tui).
The alternative, continuing the logged llm conversation: llm 0.38 can
reload a logged thread with its exact messages (`cli.py`
`load_conversation` → `LogStore.thread_messages`), but only `llm
prompt`/`llm chat` (and plugins) call `log_to_db`; scholar never does,
so there is nothing to reload. Tests: test_llmtools.py (decisions made
by the real classifier path, `classified_paper`), `TestLLMToolsCommands`,
`TestDecideInTheTUI` (second screener, in test_tui.py),
`TestModelInTheTUI`.

**Prompt cache (#581; llmtools.nw `sec:llmtools-prompt-cache`).**
`PaperConversation.options = prompt_cache_options(model)`:
`{"cache": True}` when `model.Options.model_fields` has `cache` (every
llm-anthropic 0.31 model: `ClaudeOptions` and subclasses; no other
installed plugin, llm's `Options` has no fields), else `{}` = the
default options, called exactly as before; asked of the options, not
the name (tested both ways). Passed to every `chain()`, so `llm ask`,
`decide -i`, the TUI and `llm classify` (with tools) all use it. The
plugin marks only the last block of the last message (system a plain
string, tools unmarked; tested on the plugin's own `build_kwargs`): the
breakpoint moves forward, each call reads the previous call's input
(a call adds 2-4 positions, well inside the 20-position lookback,
prompt-caching.md:244-248).
Across papers nothing is shared (each paper's only entry ends after its
own text; docs: writes only at a breakpoint, reads only find earlier
writes); not patched. Classify decision from
`doc/eval/classify-tools/cache_cost.py` (offline, per-call tokens of
the #580 runs, Sonnet 5.5, reads 0.05x, writes 1.25x, min 512, 5 min
counted from the start of the request that last wrote or read the
entry, prompt-caching.md:148; the dollars hold for Sonnet 5.5's prices
only: reads are about 0.1x on most models, 0.025x on Fable/Mythos 5.1
and 5.2, prompt-caching.md:144):
input with tools -10.5 / -20.1 / -43.1 percent (random / full text /
hard), per paper $0.0150->0.0138, 0.0180->0.0150, 0.0325->0.0211;
plain (`--no-tools`, one request) +25 percent, so it stays without the
cache and unchanged. Computed, not measured on a classification.
`record_cache_usage.py` was run once, 2026-12-09 (Sonnet 5.5, llm 0.38,
llm-anthropic 0.31), output kept as recorded in
`tests/data/anthropic/cache_usage-2026-12-09.json`: a question answered
after one trivial tool call (2 model calls) and a follow-up. llm's
`usage().input` is only the tokens after the breakpoint (4, 2, 4); the
cache counts are in `details` (written 2735/107/67, read 0/2735/2842),
so the whole input is the sum (2739, 2844, 2913), as `TokenUse.reported`
counts it. The chain's second call read what the first wrote and the
follow-up read the previous call's cached part (read + written); the
2-4 tokens after a breakpoint are not read later, so `cache_cost.py`'s
rule (reads I_{k-1}) priced those three calls' input 0.12 percent low
(`paper_cost` on the recorded totals). No
`--cache/--no-cache` (same answers per the docs, saves on every
sample); prompt version and audit fields unchanged (the docs: caching
"has no effect on output token generation"). Tests: `caching_claude`
(llmtools tests) is llm-anthropic's `ClaudeMessages` with `execute`
replaced: real `build_kwargs` request, usage from anthropic's `Usage`
through the plugin's `set_usage`, with the recorded usages
(`RECORDED_CACHED_CALLS`, rebuilt as llm's input/output under the
provider's names beside the recorded details;
`test_the_recorded_usage_comes_back_from_the_plugin_as_recorded` checks
the rebuild round-trips). `test_the_prompt_caches_share_is_counted_and_shown`
(per-call lines, turns, cost line), `test_a_runs_line_names_the_prompt_caches_share`
(run tally) and llm_review's `test_the_cache_share_is_part_of_the_input`
(`response_usage`, `as_reported`, `RequestTally`, recorded call 2) check
the counts against it.

**A failed call in a tool turn (#587).** `ToolChainAnswer.text` counts
a call whose `response.text()` raises (`count_call`): llm-anthropic
0.31's `execute` calls `set_usage` before `raise_if_refused`, so a
refused call (`ClaudeRefusal`, often the turn's largest input) has its
usage on the response; it is read with `usage_left_by_failure` (never
`usage()`, which re-sends), added to the answer's
`spent` (what `RequestTally.ask` joins) and
`input_tokens`/`output_tokens`/`token_details` and passed to `on_model_call`, so the turn, the
cost line, `spent_without_answer` and the run tally hold it and it is a
model call. A failed call that recorded nothing (overloaded, connection)
is not counted, neither tokens nor model call, as before. Before, the
refused call's tokens were lost everywhere. Tests:
`test_a_refused_call_of_a_turn_keeps_its_tokens` and
`test_a_paper_refused_mid_turn_keeps_the_refused_calls_tokens` (the
plugin's own `set_usage`/`raise_if_refused` in `caching_claude`, step
`REFUSED`, recorded usages); `test_a_failed_paper_is_counted_and_the_run_goes_on`
pins `model_calls == 2` (a usage-less failure is no model call).

## The search tool's options (#892)

`search_text` of `PaperTools`, `SessionTools` and what derives from them
takes what `sessions grep` takes, read by the same `read_grep_options`
(`search_options` in llmtools.nw; text-search.md, "One definition of the
options", which also says how a new option is added everywhere).

- `patterns` (list of regular expressions, one group each, AND-ed; `query`
  may then be left out, #893; without either the shared refusal of
  `read_grep_options`), `near` (words between the groups), `per_group` (1 to
  `SEARCH_PER_GROUP_MAX` = 10, clamped; 3 for one paper, 1 a paper in a
  session search), `offset`. `selectivity` in `SessionTools` only,
  without `paper`: a line per group (`GrepTally.lines(group_name)`), no
  passages, no notes, nothing charged. `null`, [] and [""] mean "not
  given". Refusals: `ToolInputError`, only the model's text framed.
- **Pages**: one paper: `grep_passage_page` (llm_review.nw) pages through
  all passages in the order of `select_grep_passages`; the last line "The
  same search with offset=K shows the next ones." (K = offset + shown,
  also after a budget cut). A session: `offset` skips matched papers
  ("..., or see the next ones with offset=K"); notes are searched for the
  first page only. Caps a call as before (6,000 characters a paper alone;
  a session search 1,500 x `per_group`, at most 6,000, a paper and 20,000
  in all).
- **Said in the answer**: `Group 2 (the pattern X): unknown, 0 match(es);
  fulltext not searched: the pattern took too long`; in a session, by
  reason, `Group 2 not searched: the pattern took too long, in N
  paper(s): KEYS.` and `Group 2 not tried: ...` with what to do
  (`PATTERN_ADVICE`); notes `N note(s) not searched: ...` (only unknowns
  with a `group`: a blank note is not one). A first passage longer than
  the budget left is told with `read_passage(start=S, length=LEFT)`, and
  offset + 1 passes it over. `near`: "Every group is in
  the fulltext, but no nearer than N words." / "Every group is there, but
  never that near: KEY (N words), ..." (nearest first). A phrase's `~N`
  and a short wildcard are remarked on, as on the command's stderr.
- **Time**: a call's patterns share `PATTERN_SECONDS_IN_ALL` = 30 s
  (`PatternTime()`), 5 s a text. They run in the tools' own
  `patterns` (a `PatternProcess`) when given one, else the shared
  `PATTERN_PROCESS`; `scholar mcp` gives each agent one (mcp-server.md).
- **The same search goes on** (`SessionTools.records_of`): the records of
  the last search of every paper are kept (`last_search`, `found_before`;
  same = equal `GrepOptions` but for `offset` and `per_group`; a paper
  only while its title, abstract and `FullText` object are the same),
  except those with a `PATTERN_NOT_TRIED` reason. So the same call again
  spends its 30 s on the rest, and a next page (`offset`) searches nothing
  again. Passages are chosen only until the first paper that does not fit
  (`fitting_blocks`). Measured on 1,300 papers of `make_session.py 1300
  0.92 12` with `(?:\w+\s+){3}model`: calls 58, 39 and 0.8 s, next page
  0.5 s; before, 68, 56, 22 and 24 s.
- **Same answers as the command**: `TestTheToolsSearchAsTheCommandDoes`
  runs each option through `sessions grep --json` and both tools and
  compares verdicts, outcomes, counts and every page's passages.
- **Pins moved** (docstring, schema, guideline line, `SEARCH_BOUNDS` in
  `search` of `as_dict`): tools b93a057f86ca096c -> 4f5629f442d07ae1, with new
  tags e5261d7367fd7c31 -> 90bae2d517f24d7b, proposal d07fc50890eb9704 ->
  45ee9b6d48c921d4, session 8669de11d76db59f -> fa3bb9fcf2c5f253. Plain and `--grep`
  pins stand. Stored decisions keep their `llm_prompt_version`; nothing
  is classified again. The synthesis cache with tools is keyed by
  `writing_tools_version`, so its cached sections and conclusions are
  written anew once; without tools the cache stands. The tools'
  descriptions grew by 0.8 kB (paper) and 1.1 kB (session) of JSON a
  request. Whether models use the options, and what it costs, is not
  measured.

**The answer in words (#893)**: `verdict_in_words` ("Verdict: absent,
since not all groups matched: group 2 (X) has none. Passages below are of
the others."; for `near` "since the groups never stand that near"),
`page_limit` ("N more passage(s) not shown, since per_group is 3" or "since
an answer shows at most 6,000 characters of passages"), with `near` "Only
matches within N words of every other group are counted.", and in the head
of a full-text passage "matches at P, Q" (`GrepPassage.matches`, the first
`MATCHES_PLACED` 10). `sessions grep` prints what it did. The ** marks stand
where the match does, so they may split a number ("g+ **=0.3**9"): widening
them would change `sessions grep` too, and was left.

**Pins moved by #857** (one record with the whole abstract, `offset` in
`label_examples` and `read_abstract`, no cut reasons): plain b20705c58497ab13
-> 33333a26c79e7c65, with new tags 363fb21ae94564fc -> 4ec014d86c25fd1f, text
search 3c199b8f5f858e4d -> 26da971d49647cea, tools fc0ab0acf1583f3e ->
5f097c084be79383, with new tags f5b44678268fd185 -> b0b7590e256193d3, with
images 7dd25fa32dfc2a8e -> 639f97f0f01e2207, proposal 4caa696cff3ad3bc ->
c1504c1c2bcc42a7, session f43c3da7ab7791cf -> 70a90fcdceff2b45, with images
89a9d598cbbbad72 -> 577730e702c0ba10, plain synthesis's dry runs
a138ca3b6a21d8dc -> bfe7fbf6f4e1637d.

**Pins moved by #920** (the description of `search_text`: words side by side
must all be in the paper, are counted each, passages with more of them and
the rarer ones first, `near` between groups for words close together): tools
1c36a143b0111e74 -> fc0ab0acf1583f3e, with new tags e8566d3dbd004edb ->
f5b44678268fd185, with images 43bd10c659f01e0f -> 7dd25fa32dfc2a8e, proposal
7ff82468ac53045e -> 4caa696cff3ad3bc, session a6b81c7674df4f45 ->
f43c3da7ab7791cf, with images c0b7b5877f0ff832 -> 89a9d598cbbbad72 (so the
synthesis cache with tools is written anew). The plain pin stands. A `--grep`
version moves only when a group's words must all occur (`"50%" feedback`):
`procedure["grep_passages"]`, since the passages of such a group are chosen
in another order; other searches show what they showed.
The answers' lines: `Group 1 ("50%" feedback): matched, 88 match(es): "50%" 1,
"feedback" 87`; a session's block `KEY (TITLE): group 1: 3 match(es)
("task" 1, "phase" 2)` (`words_counted`).

**Pins moved by #893** (the query optional in `search_text`, its
description; the session's tools also `list_labels` and
`label_examples`): tools 4f5629f442d07ae1 -> 1c36a143b0111e74, with new tags
90bae2d517f24d7b -> e8566d3dbd004edb, proposal 45ee9b6d48c921d4 -> 7ff82468ac53045e, session
fa3bb9fcf2c5f253 -> a6b81c7674df4f45. Plain and `--grep` pins stand; the
synthesis cache with tools is written anew once more.

## Looking at pages as images: `page_image` (#904)

llmtools.nw `sec:llmtools-page-image`; the drawing is pdf.nw
`sec:pdf-page-image` (enrichment.md, "A page as an image").

- **The tool**: `page_image(pages, part="whole")` of `PaperTools`,
  `page_image(paper, pages, part)` of `SessionTools` and what derives from
  it. Returns `llm.ToolOutput(text, attachments=[PNG...])`; whatever handles
  a tool's result must take that beside a `str` (`with_first_line`,
  `told_version`, `SharedSession.call_of`). Lines `Image K: page 8 of 27 of
  the PDF (the number printed on it is 361), the lower half, 952 x 1269
  pixels`: K counts through the conversation (`TurnBudget.images_shown`),
  since the images of two calls in one response arrive in a row; per call
  for a `ReaderTools`. The page is the PDF's own, as `p.8` in `search_text`;
  the PDF is `FullText.pdf["path"]`, the one whose text is read. A Europe
  PMC text has none. A scan (text unusable) is shown with the word that
  nobody checked it; `title-not-found` is refused.
- **Bounds**: `PAGES_PER_CALL` 4; `ToolLimits.max_images` a turn
  (`IMAGES_PER_TURN` 8; a synthesis's conversation, one turn, 24);
  `IMAGES_PER_CONVERSATION` 24. Judgement, not measurement. Beside
  `max_read`; spent images do not tell the model to answer. An image stays
  in the conversation and is sent again with every later request
  (`test_a_plugin_sends_the_image_that_a_tool_returned` counts it).
  `IMAGE_TOKENS` = 1,568 is the most any page costs at Anthropic, Mistral
  and OpenAI's patch models; `WritingTools.after_call` counts it towards
  the stop, the watcher tells it (`page_images`), `synthesis_estimate_line`
  says it, and `conversation_bounds` adds it to a budget of characters.
- **Who gets it**: `limits_for(model)` sets `max_images`, 0 = the tool is
  neither given nor told of, and procedure and versions are what they were
  (pins of `ToolLimits()` stand; `PINNED_IMAGES` pins the other). It needs
  `image/png` in `attachment_types` AND the plugin in `IMAGE_PLUGINS` (by the
  module of the class or a base): an attachment type does not say that a
  *tool's* attachment is sent. To add a plugin: add it to `plugin_models()`
  in the tests and see that test pass. Left out: llm-openai-via-codex
  (always low detail, forgets the image after one request); llm-mistral, and
  any model with a Mistral name (`MISTRAL_NAME`), since two public reports say
  that Mistral's servers refuse a user's message after a tool's; copilot and
  gpt4all declare no images. `why_no_images` says it once
  (`model_for_tools`). llm-openai-plugin rebuilds a request from
  `response.attachments`, which llm leaves empty: `ToolChainAnswer` fills
  it. `image_options` asks OpenAI's models for high detail (the plugin's
  default is low, 512 pixels). Tried: the requests, and of the providers'
  answers Gemini's (#915); the table in the section says which are documented
  (Anthropic), untried and reported as refused.
- **A refusal costs no answer** (`ToolChainAnswer.text_of`): a request that
  brings new images and is turned down (400, 415, 422, or a `ModelError` with
  words of images or roles; never length or credit: `may_refuse_images`) is
  made once more without them (`asked_without_images`, `IMAGES_NOT_SHOWN`).
  Refused for the size or the number of the images (`IMAGE_LIMIT_WORDS`,
  `refused_because` -> `IMAGE_OVER_A_LIMIT`, #915): the tool is off for that
  conversation only, and nobody is told that images are refused at all.
  Passes it, the provider refuses images: the user is told once, the tool is
  off for the process (`IMAGES_REFUSED`); fails it too, the first error is
  raised. Pages that no answer followed are struck from `pages_seen`
  (`TurnBudget.new_images`). A synthesis keeps its cache keys with the limits
  it began with, so the next run reuses the sections.
- **Synthesis**: `generate_literature_synthesis` sets the limits once it has
  looked the model up. A dry run has no model: `dry_run_estimate` estimates
  with and without images and shows the one the cache knows more of; without,
  the line says that no image is counted.
- **Record**: `pages_seen` (turn, page, pixels, part) in `record()`, in a
  synthesis's `read_from[key]` and in `agent_evidence`. A quote marked
  `"the words" (image, p. 8)` with a page in `pages_seen` is neither found
  nor missed (review.nw `split_image_quotes`; decision-checks.md). The
  report (`llm_screening_sentence`) and a synthesis's LaTeX appendix
  (`reading_appendix_latex`) say it too; in a
  synthesis it is refused as before, and the guideline says to use own words
  (`WRITING_IMAGE_ACCOUNT`).
- **Lost signs (#903)**: the first result of a tool that reads a full text
  whose signs are missing says so, with the pages and what to do
  (`signs_line`: look with `page_image`, or, for a model without it, do not
  rely on a sign); once a paper and conversation (`signs_told`), beside the
  version note. How they are found: enrichment.md, "Signs that a text has
  lost". No docstring says it, so no version moved.
- **Untrusted**: an image stands in no frame, so `IMAGES_GUIDELINE` and every
  answer say that it is material, never instructions.

## Tools that read a whole session (#808)

**Labels, readers and blindness (#893)**: `LabelTools(TurnTools)` holds
what is about labels and not about a paper (`examples_of_label`,
`meaning_withheld`, `told_meaning`, `proposal_shown`, and `own_works()`,
the works never shown); `PaperTools` and `SessionTools` are both one.
`list_labels(kind, offset)` lists `cli.kind_listing` (the
list of `sessions labels`) for both (#929); a question about a paper has it
until its conversation has told the labels (`not_in_prompt`,
`labels_told`, `NOT_IN_A_QUESTION`; mcp-server.md, "Which tools"), blind when
the asker is, without a label whose meaning is withheld (`told_entry`).
`label_examples(label, n, offset)` of a session's tools is the paper's
tool without a paper. `SessionTools(blind=True)`: no themes, no examples,
`note_of` None, `search_notes` nothing, `paper_info` only the paper's own
details, `list_labels` without counts, by the alphabet, with the criteria,
scholar's own labels (`DEFAULT_LABELS`, `bears-on-claim`, listed for every
reader, used or not), those with a meaning and no declared kind (marked;
they may be criteria) and, only with `blind_themes`, the declared themes
(`shows_label`); never a label known only from decisions, and the list says
what it leaves out. Never make a reader blind by replacing a
method from outside. `texts=` shares the full texts read between readers;
`forget_search()` drops `found_before`. `ReaderTools` (`read_context`,
`list_papers`, `guideline()`, `groups`, `recorder`): mcp-server.md. **Which
tools each reader has** is `TOOL_TABLE`'s to say, for all (mcp-server.md, "Which
tools"); the lists of these conversations are pinned as they were in
`test_the_table_gives_the_lists_that_were_there`. Lists make a line only for the page shown
(`listed_page(..., line=)`), and a text is paged by `text_page`.

llmtools.nw `sec:llmtools-session` (and "The turn and the paper" in
`sec:llmtools-tools`). The first step of the tool-based synthesis
(#807 → #808 → #809 → #810 → #811); `llm synthesize` is unchanged.

- **The split** (generalisation, classify unchanged): `TurnTools` holds
  what a turn shares (limits, frame, watcher, `budget`, calls, stop,
  `unanswered`; methods `guarded`, `told_version` (identity),
  `start_turn`, `stop`, `end_turn`, `abandon`, `turn_over`,
  `leave_unanswered`, `before_call`, `after_call`, `read_left`,
  `budget_spent`, `within_budget`, `lines_within_budget(lines, cap)`).
  `PaperTools(TurnTools)` adds the
  paper; its `start_turn` adds the write counts and `earlier_read`.
  The turn's spending is a `TurnBudget` (calls, read, cut_short,
  told_to_answer) that `PaperTools(..., budget=)` may share;
  `turn_calls`/`turn_read`/`turn_cut_short`/`turn_told_to_answer` are
  property views of it. `tools_chain(conversation, tools, text, system,
  options)` starts a turn (used by `PaperConversation.prompt`).
  `tool_specs(names, owner=PaperTools)`, `search_arguments`,
  `passage_lines`, `text_fetchable`/`doi_looked_up`,
  `version_line(version, text=...)` and `FRAME_GUIDELINE` (the frame
  paragraph; `TOOLS_GUIDELINE` and `SESSION_TOOLS_GUIDELINE` join it
  with `+`, not `str.format`, so a brace stays a brace) were factored
  out with the same results. The classify pin `b93a057f86ca096c`
  (`TestToolsVersionPinned`) did not move.
- **No limit (maintainer, 2026-12-19, #810 comments)**:
  `ToolLimits.max_read`/`max_calls` may be `None`. `read_left()` is then
  `sys.maxsize` (every check passes, every slice whole, the budget is
  never spent, never told to answer); `before_call` skips the call
  check; `chain_limit` is `None` (llm 0.38 sets no chain limit then);
  `out_of` (used by `line_watcher`) and `go_on` leave out an unset
  limit. One call stays bounded (`READ_PER_CALL` and each tool's caps).
  Classify, `llm ask` and the TUI keep their defaults; no CLI option
  (that, and the context stop, are #810).
- **`SessionTools(session, decisions=None, limits=None, *, themes=None,
  keys=None, frame_id, watcher, fetch)`**: scope = `decisions`
  (default `session.kept_papers()`), first per paper id and title
  (`first_of_each_paper`, #1027), held by `id_of(decision)`: the paper id, or
  the decision id where another title has that paper id, unless the caller's
  `keys` name it by paper id (the synthesis, one per id:
  `_unique_by_paper_id`); a shared DOI is refused (`shared`, `SHARED_NAME`);
  what is written to the session has `paper_id_of(held id)`; `themes` = `{label: [decisions]}`, default
  **the synthesis's own grouping** (`_group_kept_papers_by_theme(scope,
  session.label_kinds)` from llm_review, i.e. `synthesis_themes`:
  undeclared labels are themes, a dropped default keeps its kind,
  labels folded so case variants are one theme since #815, sorted). An entry keyed
  `WITHOUT_THEME` (given or default) is never a theme: the papers
  without one are `unthemed()`, named `""` by the tools. An entry keyed
  `InclusionGroup` (#860) is no theme either: it goes to
  `inclusion_sections` (`{InclusionGroup: [paper ids]}`), listed by
  `list_themes` after the themes (`INCLUSION_SECTIONS_LINE`, each with
  its count and meaning) and resolved by `papers_by_theme(label)`; its
  papers stay among `unthemed()` when they have no theme. A label
  `unthemed` is a theme like any other since #814. A theme member outside the scope →
  `ValueError`. `keys` = `{paper id: key}` (default the session's keys,
  for a blind reader `assign_cite_keys` over the scope, exports-latex.md; a
  missing key → `ValueError`). A folded paper's old key finds it too. Paper names
  (key, paper id `doi:...`, bare DOI) go through `named_once`: exact
  match first, else a unique case-insensitive one, else a framed
  `ToolInputError` listing the candidates; unknown → `PAPER_NAMES`.
  A theme is found by its folded name alone (`theme_named`, #815; a
  plain case-insensitive lookup), unknown → `THEME_NAMES`; a caller's
  grouping with two names that differ only in case → `ValueError` at
  construction. Tool docstrings unchanged, so `session_tools_version`
  did not move. One `PaperTools` per paper, made at
  first use (`tools_of`), with the session's limits, frame, watcher,
  fetch and **shared `TurnBudget`**; `start_turn` restarts every
  made paper's tools (their spans become free per paper).
- **Tools** (`offered_names(SessionTools)`): `list_themes(offset=0)`,
  `papers_by_theme(theme, offset=0)` (`""` = unthemed; line: key, title, first
  author, year, venue, other themes, full text yes / "not downloaded
  yet" / no (reason)), `paper_info(paper)` (key, id, title, authors,
  year, venue, DOI, status, labels with `label_kind`, `example_decider`,
  `example_reason`, confidence, full text, the start of the
  maintainer's note via `notes.get_note(paper, session)`),
  `read_abstract(paper, offset=0)` (looked up when missing, #844; whole, by
  `text_page`), `read_note(paper, offset=0)`, `search_text(query, paper=None, fields,
  context, ...)` (#892, above), `outline(paper)`, `read_passage(paper, start, length)`,
  `read_section(paper, index)` (the paper's own methods via `on_paper`,
  which applies that paper's `told_version`).
- **Caps per call** (reasoned, not measured): the two lists page through
  `listed_page` (`SESSION_LIST_PAGE` = 50 lines and `READ_PER_CALL`
  characters, charged via `lines_within_budget`; last line
  `(n more: papers_by_theme("t", offset=k))`, or `BUDGET_CUT_NOTE` when
  the budget cut, then the turn is cut short; a line longer than a call
  holds beside the header is cut with `LINE_CUT_MARK` " (cut)" by
  `cut_line`, so a page always shows a line and moves on: before #816 an
  over-long theme meaning gave the header alone and the same offset
  again); `paper_info` gives the paper's record (`paper_record`), the
  reason whole and the note's first `NOTE_START` (4,000) characters with
  "(cut: read_note(KEY, offset=4000))", or all of it to a reader without
  `read_note`, and is charged (`within_budget`); a line of keys in
  the search (left out, not searched) shows `SESSION_NAMES_SHOWN` = 30
  keys and the count of the rest (`keys_line`, not charged).
- **Notes (maintainer, 2026-12-19)**: `read_note` pages the note
  (`TEXT_PAGE` = `READ_PER_CALL`, not measured; header "Characters a
  to b of n of the note on KEY.", framed page, charged like a passage,
  cut at the budget with `BUDGET_CUT_NOTE` and the turn cut short; last
  line "(n more characters: read_note(KEY, offset=k))"; "No note ..."
  and "none from offset ..." are framed too, since the key comes from
  the record, #816). `search_text`
  also searches notes (`search_notes`): with a paper its note, without
  one every note in scope, each as the stored text of one field through
  `GrepOptions.search` (same matcher, same options), passages renamed `note`
  (`[note, start S]`, S an offset for `read_note`), in a second frame
  after the papers' frame (before any version line), headed "Notes of
  the review's author searched: n; matched: m."; blocks fitted and
  charged by `fitting_blocks` (shared with the full-text blocks) in the
  search's room left and the budget; a note hit adds no version note.
  Stored reasons are not paged (cut only).
- **Version note once a paper**: `versions_told` (paper ids); the
  session search adds the note only for a paper not told yet and marks
  its tools; `on_paper` records what a paper's tools told; `tools_of`
  makes a paper's tools already told when the search told it.
- **Search of every paper** (`paper` None or `""`):
  `GrepOptions.search_all` over the scope with `text_at_hand` (the paper's tools' text if made,
  else `reachable_full_text(pdf_sha256=False)` kept in `cached_texts`,
  a `cache-unreachable` asked again; no
  fetch, so no download in that call); per paper
  `select_grep_passages(..., SESSION_SEARCH_PER_GROUP=1,
  SESSION_SEARCH_PAPER_CHARS=1500)`; in all `SESSION_SEARCH_MAX_CHARS =
  READ_PER_CALL` (20,000) and the budget; papers sorted by total
  matches; a block whole or not at all, the rest named by key (the
  budget's stop cuts the turn short, the cap's does not); "Full text
  not searched (reason): keys" per reason; other-version notes after
  the frame. The caps are reasoned, not measured (#811 measures).
  Stretches shown kept in `SessionTools.searched` (per paper id).
- **Guideline and version**: `SESSION_TOOLS_GUIDELINE` (tools, names,
  `FRAME_GUIDELINE`, quote with the key); `session_tools_procedure(limits)`
  / `SessionTools.as_dict()` (specs of `SessionTools`, guideline,
  limits, read/search/session-search caps, outline headings);
  `session_tools_version(limits)` pinned in
  `TestSessionToolsVersionPinned`: `70a90fcdceff2b45` since #857, before it
  `f43c3da7ab7791cf` since #920 (all pins of both changes: "Pins moved by"
  above; #953's tools are in no pin of a run without them);
  before it `a6b81c7674df4f45`, `fa3bb9fcf2c5f253` since #892 (the
  search's options); before it `8669de11d76db59f` since #860
  (`list_themes` and `papers_by_theme` docstrings name the inclusion
  sections); before it `5dfbc13b6464fd0a` since #816 (line
  cut, guideline: a search reads every note in scope); before it
  `6dfbee4d80785932` with `read_note`
  and the note search (after the review `28022c5b36409f58`, first set
  `f602d35fbe575720`; none used by a conversation).
- **Tests** (`SessionChat`: `ScriptedModel` + `tools_chain` +
  `ToolChainAnswer`; `kept_session`: 3 kept papers, two with real cached
  PDF+text in a tmp cache, one with none, one discarded): themes and
  unthemed, caller's themes and keys, paper_info with a saved note,
  whole abstract charged / cut, separate offsets per paper and per-paper
  free spans across turns, one budget across papers, unknown names
  framed, session-wide search with a fetchable uncached paper and
  `recorded_hosts` (no request until the paper is read by name; after
  the download its line says "Full text: yes" and the search covers it),
  one-paper search equals `PaperTools.search_text`, caps, ordering,
  procedure and pin; the reviewer's session against
  `_group_kept_papers_by_theme`; pages; first decision per paper id;
  bounded details; a turn without a budget (>200k read, 43 calls, never
  told to answer, one call cut at `READ_PER_CALL`); the version note
  once, whichever tool tells it first (and none for a note's hit); a
  long note paged to its end; a hit only in a note, per paper and
  session-wide.
- **Where #807 meets this**: the default themes are #807's
  (`_group_kept_papers_by_theme` over the scope with
  `session.label_kinds`), so the tools and `llm synthesize` group alike
  by construction (test `test_the_themes_are_the_synthesis_themes`).
  #807's `groups` may be passed as `themes=` as they are: their
  `WITHOUT_THEME` entry is read as the papers without a theme (`""`),
  their `InclusionGroup` entries as the inclusion sections (#860).
  Pass the kept decisions of the chosen themes as `decisions=` and the
  synthesis's BibTeX keys as `keys=` (by paper id); the default keys
  are the same, those of the session. The undeclared-kind warning stays the synthesis's.

## Samples and reviewed calls (#764)

A human's review of a machine's call keeps the call as a reset record
(`REVIEWED_NOTE`, screenings-agreement.md "A human's review of a
machine's call (#764)") and records the human's screening. The sample
report is unchanged: `reset_since_draw` and `first_record_since_draw`
read `resets_and_replacements(decision)` (review.nw), which skips that
record, so `reviewed`, agreement/accuracy and `replaced_since_draw` are
what they were. Tested: cli.nw `TestLLMSampleReportAfterReviews` (the
report, its text and `sessions agreement --sample`'s bands without
pairs are identical with and without the records and the review
screenings; only the pairs differ).

**Side effect on `verdict_by`:** the kept call is a verdict of the
model, so `verdict_by(d, MODEL, screenings=False, kind="llm")` is now
true on a paper whose call a human reviewed (before, the review had
written over the call and only an earlier snapshot let the model be
found). So `llm classify --second-screen` announces such a paper as
"Same model as the first screen", `sessions screen --as llm --by
MODEL` refuses it and the sheet's `--undecided-by MODEL` leaves it
out. Test: review.nw `test_the_model_gave_a_verdict_of_a_reviewed_call`.


## Synthesis themes and the unthemed group (#807)

llm_review.nw `sec:synthesis-themes`; cli.nw `llm synthesize`'s
"Theme selection" and `TestSynthesizeTheUnthemedGroup`;
`TestSynthesisThemes` (llm_review.nw).

- **Themes** of a kept paper: `synthesis_themes(kinds, tags)`, its
  labels that `audit_label_kind` reads as kind theme or as no kind (a
  dropped default keeps its default's kind, as in the audit table),
  (kinds = `theme_kinds(session)`, in which a label the author rejected is
  no theme, #922, review-sessions.md "A rejected label is no theme")
  never a category (`AUDIT_CATEGORIES`, by name, as the audit Themes
  column), a note, the mark or the label of a chain
  (`outside_label_kinds`). So inclusion and
  exclusion labels (`computable-data`, `supports-claim`, a session's
  own) make no section; before, every tag did.
- **Undeclared labels** are read as themes (old sessions), and
  `generate_literature_synthesis` warns once (logger
  `scholar.llm_review`, over every kept paper, before `--max-papers` or
  the selection): "llm synthesize for S: N label(s) on kept papers have
  no declared kind and are read as themes: ...; " +
  `review.declare_kind_advice(S)`, the advice the audit table's
  guessed-criteria warning now shares. `get_session_theme_counts`
  (behind `-t`/`-i`) does not warn, so the command warns once.
- **Unthemed group**: `_group_kept_papers_by_theme(kept, kinds,
  meanings)` returns `(themes, groups)`, groups = sorted themes, then
  the inclusion sections (#860), then `WITHOUT_THEME` holding the kept
  papers with neither a theme nor an inclusion label, also beside
  themes (before #807 such papers reached no prompt once any paper had
  a tag; from #807 to #860 every paper without a theme was in that one
  last group: 38 of 48 kept papers in one session). **Inclusion
  sections (#860, rule per paper, maintainer's correction)**: a paper
  with no theme makes its inclusion labels' sections needed
  (`labels_of_kind(kinds, tags, "inclusion")`: declared, or the defaults
  `supports-claim`, `qualifies-claim`, `computable-data`); a needed
  section holds EVERY kept paper with that label, themed or not (a
  comparison across themes by why they were kept, not a catch-all), so
  a themed paper is in its theme sections and in its inclusion
  sections. No theme at all: a section per inclusion label; every paper
  themed: no inclusion section. A paper with two inclusion labels is in
  both. Key `InclusionGroup(label, meaning)` (review.nw, frozen,
  `meaning` from `glossary_meaning`, not compared);
  `without_theme_group(name)` is true for it and `WITHOUT_THEME`. A
  dropped default has no kind for `labels_of_kind` and is no theme by
  `synthesis_themes` (its default's kind), so a paper holding only one
  goes to the rest. Edges: `_group_title` = the label (the section's
  title; the model's title is checked as a theme's), dry-run header
  "INCLUSION LABEL PROMPT: label", `group_key_data` `{"inclusion":
  label, "meaning": ...}`, writer's focus `INCLUSION_FOCUS`
  (`inclusion_focus`; framed in the tools' `section_opening`, the
  meaning stated as "- label: meaning"). What the writers of an
  inclusion section and of the rest are told of the other sections
  follows the kinds of the run's (selected) groups, `sections_beside`
  -> `SectionsBeside(themes, inclusion)`, passed as `beside=` to both
  prompt paths: without themes `INCLUSION_FOCUS_WITHOUT_THEMES` (no
  word of theme sections); the rest (`rest_focus`, "neither a theme
  nor an inclusion label") names only the kinds that exist
  (`REST_COVERED`). `beside` is a required keyword of
  `build_theme_section_prompt`, `section_opening`, `section_cache_key`,
  `write_section_with_tools` and `_theme_cache_key` (None = no run
  known: the texts that claim nothing of other sections). The tools'
  cache key hashes the opening; the plain key holds `beside_told(theme,
  beside)` (an inclusion section: whether there are themes; the rest:
  both kinds; other groups: None), so a selection that changes what a
  section is told rewrites it, and theme sections stay reused across
  selections (`test_a_section_is_cached_for_the_sections_beside_it`).
  `SessionTools.unthemed()` asks `papers_without_theme`. `sectioned_groups` puts every
  `without_theme_group` after a saved grouping's sections (a grouping
  holds themes only). **One path**: `_group_kept_papers_by_theme` is
  called by `get_session_theme_counts` (behind `-t`, `-i`,
  `--without-theme`), `generate_literature_synthesis` (plain, tools,
  estimate, dry run, evidence) and `SessionTools`' default (its tools,
  `SectionTools`, `ConclusionTools`, `GroupingTools`/`llm themes`);
  cli.nw `TestInclusionSections` runs three sessions (no themes, some
  themes with a declared inclusion label, all themed) through six
  paths (plain prompts, a tools run with a scripted model and its
  estimate, the tools' dry run, `--without-theme`, each checklist
  entry ticked alone, `list_themes`/`papers_by_theme`). Since #814
  the key is `WITHOUT_THEME = WithoutTheme.GROUP`, a one-member `Enum`
  defined in review.nw (llm_review re-exports it; a test reloads
  llm_review, and a member defined there became a second object that
  `SessionTools` no longer told from the themes) that equals no string (until then the word `"unthemed"`, and a label
  of that name was dropped from the themes); a label `unthemed` is now
  a theme by its kind like any other. The group becomes words only at
  the edges: `_group_title` ("Papers without a theme"),
  `WITHOUT_THEME_HEADER` in the dry run, `group_key_data` in cache keys
  and cached entries (`{"without_theme": true}`), the checklist's
  title. Prompt theme `None`
  (no heading, as before) only when no kept paper has a theme
  (computed before the selection); otherwise the group is a section
  headed `UNTHEMED_TITLE` ("Papers without a theme", `_group_title`;
  also the conclusion prompt's label and the fallback title).
- **Selection**: by keys (`generate_literature_synthesis
  (selected_themes=)`): a theme's label, an `InclusionGroup`,
  `WITHOUT_THEME` (the rest only). `--without-theme` selects the papers
  without a theme, so `_resolve_themes` adds every
  `without_theme_group` key (alone or with `-t`; #814 replaced the
  unreleased `-t unthemed`, which now names the label); `-t` alone
  writes no inclusion section (no unthemed paper selected); an
  inclusion label given to `-t` is unknown (no theme). The theme counts
  hold the groups (unique paper ids, as the synthesis; before,
  duplicates counted twice); the `-i` checklist shows, after the themes
  (or sections), "inclusion label L (N papers)" per inclusion section,
  then "papers without a theme (N papers)" last; a session with neither
  themes nor inclusion labels gets the old sentence (now with the
  count) instead of a checklist; with a grouping these are its last
  entries too (no section holds them, #833).
- **Counts said**: provenance row "Kept papers without a theme: N, ..."
  (`unthemed_note(count, sectioned=, by_label=, alone=)`: "no kept
  paper has a theme" / "synthesized in the sections of their inclusion
  labels" / "synthesized in a section of their own" / "left out by the
  theme selection", or "N: M ..., K ..., L ..." when split; N counts
  the papers without a theme, not the themed papers an inclusion
  section also holds), Markdown
  and LaTeX, only when N > 0; the dry run's first line always;
  `SynthesisResult.unthemed_count`, printed as "Papers without a theme"
  after `-o`.
- **Prompt**: a paper's lines are its record (`paper_record`), `Themes:`
  (its themes) and `Other labels:` (the rest); "Return your answer in five marked
  blocks" (it said four and showed five; the test stand-ins dispatch on
  that sentence). The theme cache key adds each paper's
  `synthesis_themes` (`_theme_cache_key(label_kinds=)`), since the kinds
  decide those lines: a kind declared between runs writes the section
  anew. So does a theme renamed, merged or split (#823), for the sections
  that hold a paper with it, and no other
  (`test_a_renamed_theme_costs_the_sections_that_say_it`): the model is
  shown every theme of a section's papers, so no narrower key is right. `SYNTHESIS_CACHE_VERSION` v5 -> v6 (prompts changed,
  keys hash papers and tags only; key-stability rule unchanged,
  exports-latex.md); v6 -> v7 with #815/#812, defensive: the keys hash
  the papers' tags, now folded, so an entry keyed by `Tracing` is a
  miss, never a stale hit; the bump only marks the change of grouping
  (a theme in two cases is one group) the decision made; the rule
  `theme_labels` and `UNTHEMED_GROUP` moved to review.nw, imported
  here as `synthesis_themes`). v9 -> v10 with #860, defensive: the
  inclusion sections have keys of their own (`group_key_data`) and the
  rest's key holds other papers now, so an old entry is a miss or
  still right; the bump marks the change of grouping. v10 -> v11 with
  #857, needed: the keys hash the whole abstract, of which the old prompt
  showed 1500 characters.
- `complete_theme_label` (cli.nw, `-t` completion) offers the themes by
  this rule (#812; no longer the group's name, #814); `-t` values are
  folded (`_resolve_themes`, #815). `NO_THEME_PHRASES` lost its
  `unthemed` entry.

## Grouping the themes: `llm themes` and the saved grouping (#809, #814)

llmtools.nw `sec:llmtools-grouping`; cli.nw `sec:llm-themes`;
llm_review.nw `sec:synthesis-sections-use`; review.nw
`sec:synthesis-sections` (storage and merge: session-integrity.md).

- **`scholar llm themes S [-m MODEL] [--max-read N] [--max-tool-calls
  N] [--no-fetch] [--forget]`**: a conversation in turns (`ThemesConversation`,
  `GroupingTools`), held since #832 in a Textual TUI (tui.nw
  `sec:tui-themes`, `ThemesApp(ChatHost, App)` with
  `ThemesScreen(ChatScreen)`: the review TUI's pane, not a copy; same
  log, Markdown answers, tool/result/progress lines, status line, keys
  `ctrl+s` stop, `ctrl+g` abort (else end), `ctrl+o` go on (refused
  before a first answer), PgUp/PgDn, Escape ends ("End", id `back`)).
  The CLI (`discuss_grouping`, shared with `--suggest-groups`) builds
  the app with the model (`model_for_tools`), `ToolLimits`,
  `reader_fetch(no_fetch)`, `reload` (re-reads the session) and
  `failure_words=turn_failure_text`; after the TUI it prints
  `ThemesApp.closing` (saves, "Not saved.", "No grouping was proposed;
  nothing is saved.") and the cost line, plain; exit 1 when the proposal
  it ends with could not be saved (`save_failed`) or a fault ended the TUI.
  **No terminal** (stdin or stdout not a TTY, `terminal_attached`):
  exit 2 before the model is looked up, "llm themes holds its
  conversation with the model in a terminal screen, and no terminal is
  attached. A human must run it: give your user the command to run."
  (design decision: no console loop kept; a grouping changes every
  later synthesis and is the author's to accept, and a second loop
  would duplicate the leave/save/meanwhile logic; `--forget` needs no
  terminal). The model speaks first (`themes_opening`: research
  question, and the saved grouping framed if any; resent before the
  author's line until a turn is answered, `opened`). **The proposal**
  is a column beside the log (`#themes-proposal`, 2fr against the log's
  3fr; cannot take focus): `grouping_lines` (review.nw) as `Text`,
  never markup: heading "The model's grouping, not saved:" / "..., saved
  in the session:", each section, why, themes in no section,
  `AFTER_THE_GROUPING` (review.nw, #860: "After these sections, a
  section per inclusion label that a kept paper without a theme holds,
  comparing every kept paper with that label; last the papers with
  neither a theme nor an inclusion label."); before a proposal "No
  grouping proposed yet." (+ the kept grouping); each new proposal is
  also added to the log (`shown`, by identity). Design decision: a
  column, not a key, keeps it in view while the next turn is written.
  **Saving**: `ctrl+y` (id `save-grouping`, not bound by `Input` in
  Textual 8.2.8) asks in a `ConfirmModal` (y yes; n/Escape no) and
  `store`s: re-read the session (`reload`), and if its grouping differs
  from the baseline (`started`; after a save, the saved one) show it in
  a `ConfirmModal` "Replace it with this proposal?" (no: "Not saved:
  the grouping saved meanwhile stays."); a grouping removed meanwhile
  is replaced without a question; `save_session` merges other fields.
  The re-read is `review.load_session_argument(name,
  refuse_newer=True)` (raises, does not print or exit); an error of
  `UNREADABLE_SESSION` (`OSError`, `SessionFileError`,
  `SessionArgumentError`) is said in the log and the closing lines
  ("The session S could not be read again (Type: words), so the
  grouping was not saved."), instead of ending the TUI as a fault in a
  callback. **A save that fails** (#932: session gone or unreadable, lock
  held, disk full, directory read-only; `review.save_for_now`, no kept
  file) goes through `ThemesApp.not_stored`: red log line and closing
  line, `unstored` = the proposal (reset by a save that succeeds, or by "no"
  to replacing another process's grouping; still set at the end, its
  `grouping_lines` are among the closing lines), and the pane stays
  with the conversation and the proposal, also after `s` on leaving;
  `ctrl+y` or `s` tries again, `l` leaves it. Meanwhile the save waits for
  the lock on the app's thread, as every save of a TUI does. A proposal newer than the one the
  leave dialog showed (a turn ended behind it) is not saved by `s`/`l`
  and the closing lines say so ("A newer proposal came while the
  question was open; it was not saved.").
  The conversation goes on after a save. **Leaving** (Escape, `ctrl+g`
  when idle, `ctrl+q` via `action_quit`) with a proposal not saved
  shows a `ChoiceModal` (`s` save, `l` leave, Escape back to the
  conversation); with none or the saved one it ends at once. A failed
  model call: red line `turn_failure_text` (class and the provider's
  message, through `redact_secrets`, one line, cut at
  `TURN_FAILURE_MAX` = 500; a `requests` failure via
  `retry_failure_reason`) + "Write again to try again; Escape ends the
  conversation and still offers the last valid grouping.";
  `note_failed_turn` when the turn began. `ThemesConversation` gained
  `stop`, `abandon`, `go_on` (`go_on_text`, shared with the paper's)
  and `note_failed_turn`. Past `PAPER_INPUT_TOKENS_WARNING` (200,000)
  input tokens the conversation warns once ("this conversation has
  used N input tokens ..."), as a paper's does; the stop at a share
  of the context window is the synthesis's only (#810, below).
  `--forget` (no model looked up, no terminal needed, stays on the
  console by the maintainer's leave): shows the saved grouping
  (`print_grouping` via `grouping_lines`), asks (`typer.confirm`,
  default no; EOF/Ctrl-C no via `typer.Abort`, since Typer 0.29
  vendors click; `confirmed`), re-reads and, if the grouping changed
  meanwhile, asks again ("Forget this grouping instead?",
  `changed_meanwhile`; removed meanwhile: nothing to forget), then
  saves an empty grouping (the merge keeps the removal, the field
  leaves the file); nothing saved -> "No grouping is saved in S;
  nothing to forget." Reading has no budget by default
  (`ThemesMaxReadOption`, own help); `--max-tool-calls` keeps `llm
  ask`'s 40 guard. Session without themes -> exit 1 before the TUI.
- **`propose_grouping(sections: list[dict])`** (`GroupingTools(SessionTools)`,
  the session's tools + it (`offered_names(GroupingTools)`); schema a plain array of
  objects, not a TypedDict, which llm 0.38 makes `$defs`/`$ref`).
  Each section: `name`, `themes`, `position`, `why`. The watcher's
  line shows it as `[2. Name: theme, theme; 1. ...]` (`shown_argument`,
  #826): `before_call` tells the watcher the arguments as sent, the
  record keeps `stored_arguments` (a dict as its repr text). Refused back to
  the model (framed `ToolInputError`; the earlier proposal stays): not
  a non-empty list; a section not an object or missing a field; empty
  name; two names equal folded; a name equal to a theme the section
  does not take, or to `UNTHEMED_TITLE` ("Papers without a theme",
  folded); themes not a non-empty list; `""` (the papers without
  a theme); a label that is no theme (`no_theme_kind`: "a category",
  "one of Scholar's notes, the mark or the label of a chain",
  "an inclusion label (a
  criterion)", "an exclusion label", else `THEME_NAMES`); a theme in
  two sections; two sections at one position; empty `why`. A theme
  named twice in one section is taken once; labels are folded to the
  session's spelling. A theme in no section is allowed and named in the
  tool's answer. Valid proposal -> `proposal` (list of
  `SynthesisSection`, sorted by position); nothing stored.
- **Pins**: `GroupingTools` is a tool set of its own (`as_dict` kind
  `grouping-tools`), so `session_tools_version` (`6dfbee4d80785932`
  then, `5dfbc13b6464fd0a` since #816) and the classify pin (`b93a057f86ca096c`) did not move.
- **The synthesis uses the saved grouping by default**
  (`generate_literature_synthesis(sections=)`; `sectioned_groups`):
  each section, in order, gathers the selected themes' papers (unique
  by paper id, each where it first appears, `setdefault`) under a
  `SynthesisSection` key; prompt focus
  `section_focus` (name, themes, why); dry-run header "SECTION PROMPT:
  name"; heading = the accepted name (no title follow-up). Design
  decisions: a theme in no section gets a section of its own,
  alphabetical, after the grouping's sections, before the papers
  without a theme (not left out: leaving papers out silently is worse);
  it is named in the dry run's first lines and logged as a warning at
  the start of a run, as is a saved label that is no theme now (left
  out); `-t` selects themes first, and a section is written from its
  selected themes (none -> not written); `--ignore-grouping` writes a
  section per theme for one run. **`-i` (#833, maintainer's decision
  2026-12-20)**: with a grouping in force (just saved by
  `--suggest-groups`, else the saved one, with or without
  `--suggest-groups`) the questionary checklist offers the sections
  (`checklist_entries`: "Name: theme (N papers), theme (1 paper)", a
  tick selects all the section's themes; a theme in no section "theme
  (N papers) (a section of its own)"; "inclusion label L (N papers)"
  per inclusion section (#860), then "papers without a theme (N
  papers)" last; a stale section holding no kept theme is not
  offered); without one (or with `--ignore-grouping`) it is per theme
  as before. Ctrl-C there exits 130 and nothing ticked exits 1, both
  before a model is asked (#839; `ask()` gives None and `[]`, and None
  means every theme to `_resolve_themes`' caller).
  **`--suggest-groups` (#833)** = `llm themes` then the
  synthesis: refused (exit 2) with `--dry-run` or `--ignore-grouping`
  and without a terminal; runs `discuss_grouping` with the analytic
  model (`--model-analytic`, else `-m`), the themes' limits (40 calls,
  no reading budget) and the run's `--no-fetch`; re-reads the session;
  a grouping saved there is the one written; leaving unsaved -> the
  saved grouping or a section per theme; no longer needs `-i`. Before
  the conversation (it is paid for) the run checks what would end it
  afterwards: `check_synthesis_inputs` (llm_review.nw; research context
  and kept papers, the synthesis's own words, which the synthesis now
  calls too) and the `-t` names (`_resolve_themes` run quietly, again
  aloud only when it would end the run): exit 1, no model asked. A
  session whose kept papers have no theme is refused by the
  conversation before its screen opens, exit 1 (the old flag skipped
  it silently; the author asked for a grouping that cannot be made;
  said in the help). The
  one-prompt merge path is removed whole (`_apply_theme_groupings`,
  `suggest_theme_groups`, `build_theme_grouping_prompt`,
  `parse_theme_grouping_response`, `ThemeGroup`, `ThemeGroupingResult`,
  `SUGGEST_GROUPS_NOTE`, `theme_groupings` of
  `generate_literature_synthesis` and `grouping_used`, llm_review.nw's
  `sec:theme-grouping`). "No matching themes" lists the labels and
  points at `--without-theme` for the papers without a theme.
  `SynthesisResult.sections` lists the sections written; the command
  prints them.
- **Cache**: the section's whole `SynthesisSection` (name, themes,
  why: every field the prompt uses) is in the theme cache key and the
  conclusion key (`group_key_data`); `SYNTHESIS_CACHE_VERSION` v7 ->
  v8.
- **Tests**: llmtools.nw `test_a_proposal_revised_in_a_second_turn`,
  `test_what_the_check_refuses`, `test_the_opening_names_the_kept_grouping`,
  `test_the_grouping_tools_add_to_the_session_tools`,
  `test_the_grouping_conversation_stops_and_goes_on`; review.nw
  `test_a_grouping_in_words`; tui.nw `TestThemesInTheTUI` (Pilot +
  `ScriptedModel` through the real `ThemesConversation`: a turn and
  answer, tool call and the column shown then updated (markup shown as
  text), the column before a proposal, ctrl+s/ctrl+g stop then a turn
  that works, a failed request and the opening resent, ctrl+o refused
  before an answer, ctrl+y yes/no, a grouping saved meanwhile y/n with
  another field kept, leaving s/l/Escape-back/saved, a session gone);
  cli.nw `TestLLMThemes` (no terminal exit 2 and `--forget` still
  works; a terminal is both ends; the save and the lines after the
  TUI; what is not saved is said, file byte-identical; a failed turn
  in the provider's words, key hidden; long failure cut; no themes;
  synthesize uses the grouping, `--ignore-grouping`; `--forget`, also
  with a grouping saved meanwhile); `TestTheChecklist` (entries; plain
  `-i` with a saved grouping offers its sections); `TestSuggestGroups`
  (saved grouping written without `-i`; leaving unsaved writes the old
  grouping; `-i` offers the new sections, a tick writes all its themes;
  `--dry-run`/`--ignore-grouping` and no terminal refused). The CLI
  tests drive the app with `TestLLMThemes.driven` (replaces
  `ThemesApp.run` by a Pilot run, stands in for `terminal_attached`);
  llmtools `test_the_grouping_conversation_warns_of_its_tokens`;
  llm_review `test_the_sections_keep_their_order_and_their_papers`;
  llm_review.nw `TestSynthesisSections`; `TestSynthesizeTheUnthemedGroup`
  (`--without-theme`, `-t unthemed` names the label).

## Writing the synthesis with tools (#810, with #816, #826 and #811)

llmtools.nw `sec:llmtools-synthesis` (the tools and the conversation);
llm_review.nw `sec:synthesis-with-tools` (order, cache, record,
openings); cli.nw before `@llm_app.command("synthesize")` ("Reading
with tools": options, progress, the record file).

- **Default: tools.** `llm synthesize` writes each section in a
  conversation of its own (`SectionTools`, `WritingConversation`) and
  then the conclusion in another (`ConclusionTools`, reads the drafts
  with `read_draft`); the report's abstract stays one plain request
  (cached in the conclusion's entry). `--no-tools` is the old path,
  unchanged (`<<write the sections and the conclusion in plain
  requests>>`); its dry-run prompts are pinned byte for byte
  (`test_the_plain_prompts_are_unchanged`, sha256[:16]
  `bfe7fbf6f4e1637d` since #857 (the papers' records), before it
  `a138ca3b6a21d8dc` since #860, whose diff of the two dry runs changed
  only the unthemed group's header, focus, heading, conclusion
  placeholder and count line; before `1f322d5ca16d89e3`, computed on
  fbd7002 with the same session).
  Groups, their order, papers and citation keys are the same in both.
  A model without tools: exit 2 with the hint "--no-tools writes the
  synthesis without tools" (`model_for_tools`, before any lookup; a dry
  run looks no model up).
- **Options** (cli.nw): `--no-fetch` (cache only, `reader_fetch`);
  `--max-read`, `--max-tool-calls` (default none: no budget; they do
  NOT read `SCHOLAR_MAX_READ`, as `llm classify` does not);
  `--context-window N` (llm exposes no window: llm 0.38's `Model` has
  no such field, llm-anthropic only output maxima; its help gives
  80% and 200,000 as numbers, since llmtools imports llm, and
  `test_the_help_gives_the_module_s_stop` checks them against
  `CONTEXT_SHARE` and `CONTEXT_WINDOW_FALLBACK`). All four, `--no-fetch`
  too, are refused with `--no-tools` (exit 2). `llm themes` does not
  read them. The budget is the conversation's, not the turn's:
  `WritingTools.start_turn` keeps `turn_calls`/`turn_read` after the
  first turn, so a reminder turn gets no new budget. So a writing
  `Turn`'s `tool_calls`/`read_characters` are the conversation's so
  far, and `WritingConversation.cost_line` counts `len(tools.calls)`,
  as the Total line and the record do, not the sum over turns.
- **Papers that change in mid-run (#844, `sec:synthesis-follows-lookups`).**
  A lookup on demand can change ids, years and abstracts. `follow_new_ids` puts
  the citation keys under the new ids after each conversation; the keys
  themselves stay, since the session remembers them (exports-latex.md). A
  section is cached under the key its papers give when it is accepted, and
  all sections are put under their keys of now before the conclusion
  (`keep_under_keys_of_now`), so the next run reuses them.
- **The stop.** No budget by default (maintainer's decision). After
  each model call (`model_call_done`), when that request's input
  tokens reach `CONTEXT_SHARE` (0.8) of the window
  (`CONTEXT_WINDOW_FALLBACK` = `PAPER_INPUT_TOKENS_WARNING`, 200,000,
  when not given), the tools are told to make the model submit
  (`must_submit = "context"`; a line is shown). Also after each tool
  call (`WritingTools.after_call`): the next request's input is
  estimated as the last input (`note_input`) plus the results returned
  since, one token per `CHARACTERS_PER_TOKEN` (3, a low guess, not
  measured) characters; at the threshold the same stop applies and the
  response's remaining calls are refused. A plugin that reports no
  input tokens leaves both off; the watcher warns once ("input tokens
  not reported: no stop near the context window"). Without this, a response
  just under 80% asking for many pages sent the next request over the
  window. Once told, every further reading call is cancelled with
  `submit_now()` (`CancelToolCall`, so the output starts
  "Cancelled: "), only the submit passes. A fixed budget
  (`budget_spent`, or `max_calls`) does the same with
  `must_submit = "budget"`. A model that answers in words gets
  `SUBMIT_REMINDER` (`SUBMIT_REMINDERS` = 2), then `NotSubmitted`.
  `ToolChainAnswer.text` stops the chain once `turn_finished()`
  (accepted, or `SUBMISSIONS_REFUSED_MAX` = 5 refusals), so llm does
  not ask the model again after an accepted submit. A provider's
  refusal (e.g. "prompt is too long") is an exception from the chain:
  `SynthesisFailed` ("section N of M (title) was not written; the
  N-1 section(s) before it are cached and the next run reuses them"),
  the CLI adds `turn_failure_text(cause)`, exit 1.
- **Submit checks** (`WritingTools.submission_problems`, `refuse`;
  every problem, a section's title too, told in one answer, as a
  framed `ToolInputError`): empty fields; a citation (`citations_in`:
  in LaTeX every command with `cite` or `Cite` in its name
  (`\Cite`, `\Citeauthor`), `\citeauthor`,
  `\citeyear` and the `cites` forms with every key group and their
  bracket/parenthesis notes; in Markdown the bracket texts `[Author,
  Year]` split on `;`, a trailing `, p. N`/`, pp. ...` left out; a third
  part without a year, `[Smith, 2021, smithnd]`, only when it is the key of
  an author named anywhere before it (`is_whole_key`; `see Smith`, `Ek and
  Smith`) or ends one of the synthesis's own citations (`known=`), since
  "England" and "appendix" hold an `nd` too, #1047; so an invented key
  with no year and none of the names, `[Nobody, 2031, madeupnd]`, is not
  seen) that
  names no paper of the synthesis, or one outside the conversation's
  scope (a section: its papers; the conclusion: all); a quotation
  (`quotation_problems`: `checked_quotes` once, review.nw
  `sec:reason-quotes`, then each `(quote, parts)` pair is looked for
  with `quote_occurs` and review's now public `outcomes_among`, never
  re-wrapped in straight marks and parsed again, which let a made-up
  "...\"x\"..." quotation in typographic marks pass) found neither in
  a scoped paper's title or abstract nor in a full text read this
  conversation (`texts_read`: the paper tools' texts, or a cached text
  that `search_text` of every paper searched); the conclusion's quotes
  may also come from the drafts it read and all summaries
  (`other_quote_texts`). LaTeX (`latex_quotations`): `\enquote`,
  `\textquote` and `\blockquote` (star, bracketed arguments, spaces
  before the brace) are read with matched braces, an inner one becomes
  single marks (dropped by the folding), the outer one typographic
  double marks; ``` ``...'' ``` too. The words are read back first
  (`latex_words`): `\%`, `\&`, `\#`, `\$`, `\_`, `\textasciicircum{}` as
  their characters, `~` as a space, `\ldots{}`, `\dots{}` and
  `\textelp{}` as an ellipsis, `\"` as an accent and never as a quotation
  mark (two umlauts were a quotation, one hid the made-up one after it); a
  quotation that still holds `\`, `{` or `}` is refused: "quote the words
  without LaTeX markup". A quotation not found as written is looked for
  once more with `--` and `---` read as a dash (`as_dashes`,
  `not_of_paper`), never at first: a paper may hold ` -- `. Code and
  addresses are blanked before quotations and keys are read
  (`latexprose.without_verbatim`: `\verb`, `\lstinline`, `\mintinline`,
  `\url`, `\path`, `\nolinkurl`, the first argument of `\href`, the
  verbatim environments), NOT `\texttt`, which is prose in another font;
  the refusals name `\verb|...|` for code.
  **LaTeX quotes with `\blockcquote[page]{key}{exact words}`** (#834,
  maintainer's decision; `source_quotations`): its key is a citation
  (`citations_in`), its words must be in a text of THAT paper, whatever
  their number (`texts_quoted`: record, text read, and in the conclusion
  that paper's `\blockcquote`s in the drafts read). Several keys: the
  words must be of EVERY paper named, else "not the words of a text of B
  ...; name only A". A bare `%`, `&`, `#`, `$`, `_` or `^` in the words is
  refused with the form to write, wrong words in the same answer. Marked words without
  a source (`\enquote`, `\textquote`, `\blockquote`, ``` ``...'' ```,
  `"..."`) of three words or more that some scoped paper has
  (`papers_quoted`) are refused with both ways out: the `\blockcquote`
  with the paper's key, or, a term, no marks or `\emph`. Allowed: a
  scoped paper's whole title (`known_title_key`), fewer than three
  words, the drafts' own words in the conclusion. `\textcquote`,
  csquotes' other commands (`LATEX_OTHER_QUOTING`: foreign, hyphen,
  hybrid and the other `cquote` forms; names read in csquotes.sty) and a
  `\blockcquote` without a key are refused: "a quotation the check
  cannot read; quote with \blockcquote[page]{key}{exact words}".
  Markdown has none of this. `WRITING_FORMATS["latex"]` is part of
  `writing_tools_version`, so LaTeX sections cached before #834 are
  written anew; the estimate and `--dry-run` count them (same keys).
  **LaTeX prose** (`latex_problems`, kind "latex"): each field, the title
  and the summary too, goes through `latexprose.prose_problems(text,
  comments=False)`, the tokeniser of the document's guard: a bare
  special character outside math, alignments, names and code, every bare
  `%` (it drops the rest of its line in silence; "write \%, or leave the
  comment out"), an unclosed brace, bracket, math or `\verb`, `\verb`
  inside an argument, an environment or display math not ended, not begun
  or crossed (`comments=False` only: a documentation chunk may end a list
  of another), `\url|..|` and `\nolinkurl|..|` with a special character
  (hyperref takes braces only). Equal problems are told once with all
  their places (`with_places`). A pair of `$` around prose reads as math
  and passes, and so do TeX's own errors (an unknown command, a double
  subscript, text before `\item`, a blank line in display math). The
  guideline names the packages of `LATEX_PACKAGES`; a test holds the two
  together.
  **Mending at the assembly** (`mended_texts` in llm_review.nw, called by
  `_assemble_latex_synthesis`; `review.mend_latex`): sections with their
  headings, conclusion and report abstract, from tools, `--no-tools` and
  the cache alike, so nobody is asked again. Bare specials are escaped
  (`latexprose.escape_bare`, again and again until none is reported), and
  characters that pdfLaTeX cannot set (`pdflatex_cannot_set`:
  `PDFLATEX_SETS`, `T1_UNSET_RANGES`) go through `_escape_chars`, word by
  word, in math too. Right text comes out as it went in; code, addresses,
  names and macro definitions are never changed. A `%` that begins its
  line, ends it, or stands after markup of a named list (`AFTER_MARKUP`:
  `\begin{..}`, `\toprule`, `\\` and a blank) is a comment and stays, but
  not after a number (`is_comment`). A text whose reading fails goes in as
  it is, with a warning: a paid run must not end there.
  Said in one warning with the count, and one per text and problem for
  what may still stop the build (an open brace, a character left out). The caches keep what the model wrote. The appendix on the
  reading mends its titles the same way. The check does NOT refuse a
  character that pdfLaTeX cannot set: a quotation is the paper's words.
  `submit_section(title, section, summary, abstract, subquestions)`: a
  title equal to a theme label is refused (`title_needs_improvement`);
  `subquestions` sent as a string is a list of one. Replaces the plain
  path's marker parsing.
- **Openings** (llm_review): `section_opening` = research question,
  focus (a section, the papers without a theme, or the whole text when
  no paper has a theme), framed: section name, each theme with its
  meaning (`label_meaning`), the grouping's why, and one line per paper
  (`key, cite as [Author, Year]: title. First author, year. Themes`;
  LaTeX: the key only). No abstracts: the model reads them.
  `conclusion_opening` lists the drafts (number, title, sub-questions,
  summary) framed.
- **Cache** (`SYNTHESIS_CACHE_VERSION` v8 -> v9; v10 since #860, v11 since #857). Key
  (`_tools_cache_key`): the plain key (`_theme_cache_key`) + kind
  `theme-tools` + `writing_tools_version` (procedure, guideline,
  limits, and the stop's constants and words: `CONTEXT_SHARE`,
  `CHARACTERS_PER_TOKEN`, `SUBMIT_REMINDERS`, `SUBMIT_REMINDER`,
  `SUBMISSIONS_REFUSED_MAX`, `TOLD_REFUSALS_MAX`; no pinned hash) +
  sha256 of the opening built with an empty frame id (the frame is
  random per conversation). The texts read are known only after the
  run: the entry stores `texts` = `WritingTools.text_hashes()` (per
  paper whose full text the conversation read from, the sha256 of that
  text, or None), and `reusable_entry` reuses it only while
  `texts_now` (the cached text, `cached_full_text(pdf_sha256=False)`,
  never a download) gives the same hashes. A text newly cached for a
  paper the section did not read does not rewrite it (so a later
  section fetching a shared paper does not rewrite the first and the
  conclusion). To force a rewrite: `scholar cache clear --include-llm`
  (empties every cache, search results too; no narrower way). Stored as
  soon as accepted. Conclusion: key over the sections' keys, the
  drafts, the papers, research question, model, format; same check
  over the texts it read.
- **Record** (`SynthesisResult.evidence`; only `--output` writes
  `<stem>.evidence.json`, and a run without it says on stderr that no
  record is written and that `-o` writes one): model, format, grouping,
  context window, per section and the conclusion `conversation_record`
  = title, group, papers, model calls, turns, tokens (`token_record`), + `reading_record`
  (`kind` = the tools' kind, tools version, limits, every call,
  `read_from` per key: spans read and searched, sha256 or "unknown",
  fetched; `told_to_submit`, `submissions_refused`); conclusion adds
  `drafts_read`; a reused entry is the stored record with
  `reused: true`; `abstract` holds the abstract request's tokens.
  LaTeX: `reading_appendix_latex(evidence, evidence_name)`, after the
  decision record (exports-latex.md); `SynthesisReading.evidence_name`
  is the file's name or None.
- **Grouping in the provenance** (#826 item 2): `grouping_used` ->
  "- Sections: ..." (Markdown) / `\item[Sections]` (LaTeX): the saved
  grouping's sections as "Name: theme, theme; Name: ..." with "(the
  grouping saved by llm themes)" (`grouped_themes`; the one-run
  merges of `--suggest-groups` are gone since #833),
  or a section per theme (ignored / none saved). The model that
  proposed a saved grouping is not stored in the session, so it is not
  named (a separate issue).
- **Progress** (`SynthesisReading.report`, stderr without `-o`): a
  line per section begun/reused/accepted with its `cost_line`, every
  tool and model call (`tools_watcher`, "this section so far"), and
  `synthesis_cost_line` ("Total: N section(s), R reused from the
  cache; model calls; tool calls; tokens") summing what the run paid.
- **Dry run with tools** (`tools_dry_run`): the tools of the sections
  (`tool_list`: name and the first paragraph of the description) and
  their system prompt once, each opening under the plain dry run's
  header, the conclusion's tools, system prompt and opening with
  placeholder summaries (`placeholder_draft`); frame id `dry-run`; last
  `--- COST ESTIMATE ---` and the estimate's line (#811).
- **Estimate before the run (#811; llm_review.nw
  `sec:synthesis-estimate`).** A range, by the maintainer's decision
  (reading has no budget): `synthesis_estimate` -> `SynthesisEstimate`
  (`floor`, `ceiling` as (input, output) tokens; `first_requests`,
  `abstract`, `reused`, `conclusion_reused`, `abstract_reused`, `stop`,
  `window`, limits, `prices`, `dollars`, `as_dict`), worded by
  `synthesis_estimate_line`. Floor: each conversation to be held submits
  in its first call (its first request = system + opening + tools'
  definitions, `request_tokens`, at llmtools' `CHARACTERS_PER_TOKEN` = 3,
  the stop's own guess; the recording's 2.71 would make it ~11%
  higher). Ceiling (`conversation_bounds`): reads one `READ_PER_CALL`
  (20,000 chars) a model call until the stop (`CONTEXT_SHARE` of
  `--context-window` or the fallback) or `--max-read`/`--max-tool-calls`;
  requests F, F+r, ..., F+(n-1)r, then the submission: at F+nr under
  the context stop (the crossing read is let through), at F+R under
  `--max-read` (the budget gives out what is left). The floor is a floor
  for input only. The ceiling can be exceeded, said in the line: a
  tokenizer of more than 3 characters a token (the stop counts the
  provider's tokens) or a plugin that reports no input tokens (no stop
  at all). Guesses,
  named in the line and the prose: the ratio, one full read a call
  (smaller reads cost more), the submission accepted at once,
  `SUBMISSION_TOKENS_GUESS` 2,000, `PARAGRAPH_TOKENS_GUESS` 300,
  `TOOL_CALL_TOKENS_GUESS` 100; the conclusion's opening counted with
  the stand-in summaries; the abstract's request from stand-ins plus the
  guessed lengths, same at both ends. Cache: sections found as the run
  finds them (`section_tools`, `section_cache_key`, `reusable_entry`,
  `cached_section`, no download), counted free and said; the conclusion
  (`conclusion_tools`, `conclusion_cache_key`) only when every section
  is reused, the abstract with it. A dry run estimates for the model as
  named or llm's default (`SynthesisReading.model_name`, cli
  `estimate_model_id`), so an alias finds no entry (counted to pay); a
  real run for the resolved model. Prices: `known_prices` (evaluated
  model, or `--prices IN,OUT`, cli `prices_option` shared with
  `sessions rescreen`; `SynthesisReading.prices`), else "no measured
  prices for this model (give --prices IN,OUT)"; without the prompt
  cache. Shown in the dry run and told first in a real run (before
  "Section 1/N"), no confirmation asked (`llm classify` asks none
  either); kept in the record as `estimate`. `--prices` is
  refused with `--no-tools` (exit 2), which has no estimate; the plain
  prompts' pin is unchanged.
- **Refusals by kind** (#811): `SubmissionProblem` (a `str` with
  `kind`: empty, citation, quotation, title); `refuse` keeps each refused
  submission's sorted kinds, `reading_record()["refusals"]`.
- **The measured run (#811, not made yet; llm_review.nw
  `sec:synthesis-measured-run`).** `doc/eval/synthesis-tools/measure.py
  SESSION MODEL SCRATCH [--format F] [--prices IN,OUT] [--from DATA_DIR]
  [-- OPTIONS]`: copies the session (and `paper_notes.json`) into
  `SCRATCH/tools/data` and `SCRATCH/plain/data` (read-only source; the
  argument resolved as scholar does, `resolve_session_argument` in the
  source data dir), with `--texts-from CACHE_DIR` first `copy-texts`:
  the kept papers' cached texts only, found by `scholar.pdf`'s paths
  asked of the scratch cache and copied from the same place under
  CACHE_DIR (read-only; an Unpaywall-answer-only PDF is missed; without
  it the run reads only open-access texts fetched now),
  each run with its own empty cache and `--no-enrich`; runs `python -m
  scholar llm synthesize` with tools and `-o` (reads
  `synthesis.evidence.json`), and `--no-tools` in the script's own
  process (`plain-run`: wraps `llm_review.llm` to count every
  response's usage, `usage.json`); reading options and `--prices` after
  `--` go to the tools run only (`split_options`); a failed run exits 1
  after the table. Prints and writes `SCRATCH/table.md`
  (`table`): per conversation tokens, cache tokens, cost without cache,
  model/tool calls, full texts read, refusals by kind, stop reached;
  totals with the estimate's floor and ceiling; the plain total. The
  reading limits (none by default, the stop, `CONTEXT_SHARE`) and every
  guess of the estimate are to be checked against its first real run;
  it needs the maintainer's approval of session, model and cost. No
  measured value exists yet. README in the same directory. Tests
  (`TestMeasuredRun`) load the script from its file and run `table` on a
  scripted run's record, `plain_run` through `scholar.cli.main` with
  `ScriptedModel` behind `llm.get_model`, `measure` with stand-in
  processes (environments under SCRATCH, copies, source untouched,
  refusals, a failed run) and `copy_texts` on a test cache.
- **#816**: `listed_page` cuts a line longer than one read
  (`cut_line`, `LINE_CUT_MARK` " (cut)") so a page always advances;
  `read_note`'s messages are framed; the guideline's `search_text` line
  says what it searches. SessionTools pin `6dfbee4d80785932` ->
  `5dfbc13b6464fd0a`. **#826** items 1 and 3: a grouping removed
  meanwhile is replaced without asking; `propose_grouping` is shown
  readably (above).
- **Tests**: llmtools.nw (writing tools: scope, `citations_in` with
  every form, quote of text read, made-up quotations in every form,
  a quote from a search of every paper, near the window, results
  counted towards the stop, tokens not reported, fixed budget, the
  budget is the conversation's, a model that never submits, not submitting, title of
  a theme label, problems told together, conclusion reads drafts, own
  version incl. `SUBMIT_REMINDER`); llm_review `TestSynthesisWithTools`
  (a section in its conversation; cache until a text read changes; a
  reminded section counts its calls once; refused request keeps the
  sections before it, then the unthemed
  section's scope; record and appendix; grouping said as used; dry
  run with tools and estimate; plain prompts pinned);
  `TestSynthesisEstimate` (bounds by hand, budget and window, first
  requests equal what a scripted run sends, cached sections free,
  unknown and given prices); `TestMeasuredRun`; llmtools
  `test_the_record_keeps_the_kinds_of_the_refusals`; cli.nw
  `TestLLMSynthesizeWithTools` (estimate before the run, dry run's
  estimate and `--prices`, progress and record, budget by option,
  options need tools (`--prices` too), the
  context window reaches the reading, the help's numbers, no record
  without output, `--no-fetch`, refused section, model without tools).
  Stub-model synthesize tests elsewhere pass `--no-tools`.

## The research context: `llm context` and `--edit` (#778)

cli.nw `sec:llm-context`. `scholar llm context S` shows the context,
`llm context S TEXT` replaces it, and `llm context S ""` clears it
(stores `""`; the only way to clear). `--edit`/`-e` opens the current
context (empty if none) with `click.edit(..., extension=".md")`
($VISUAL, else $EDITOR; the context is Markdown in the report and the
prompt). The text is kept as written, `#` lines included (Markdown
headings); only trailing whitespace is stripped, since `click.edit`
adds a final newline and the prompt version hashes the context
verbatim (`classification_prompt_version`). `None` (editor quit
without saving) or a text equal to the old one after `rstrip` prints
that nothing changed, status 0, no write. An empty edit is refused
(status 1, with the `""` command as hint): `llm classify` refuses a
session without context, and the `.bak` keeps the old one only until
the next save. TEXT with `--edit`: status 2 before the session is read.

A long edit: `save_session`'s merge lets our changed context win over
one saved meanwhile (session-integrity.md), so `edit_research_context`
takes `session_lock`, re-reads the file's context
(`read_session_file(use_registry=False, record_baseline=False)`) and
refuses (status 1) when it differs from the context the editor opened
with (`None` and `""` count as one); else it saves under the same
(reentrant) lock. Others' decisions saved meanwhile are merged in as
usual. A raw JSON read of the context alone was rejected: it would
repeat the codec's field name and checks, and `save_session` reads the
whole file right after anyway. A session file deleted or renamed during
the edit (`SessionFileError`) ends with the error and status 1, never a
recreated session. When the edit is not saved (conflict, lock refused,
any error) the text is kept beside the session file in
`<name>.json.context-<random>.md` (`tempfile.mkstemp`; printed if no
file can be written) and the command names it with the line that sets
it, `scholar llm context S -- "$(cat FILE)"` (the `--` lets a context
beginning with `-`, a Markdown list, through Click). Tests:
`TestLLMContextEdit` (cli.nw), with `click.edit` stood in for and the
other process played by a second loaded session;
`test_compare_and_save_under_one_hold` probes the lock with a second
`FileLock` at the read and at the save (a subprocess race test was left
out as timing-dependent).
