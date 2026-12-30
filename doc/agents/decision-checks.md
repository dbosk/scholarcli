# Checks on a batch of decisions

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Checks on a batch of decisions

These paragraphs continue `sessions decide` (review-sessions.md) and
apply to `sessions screen` too.

**One function (#893, cli.nw `sec:check-verdicts`)**: `check_verdicts`
makes every check of a run's verdicts and returns `VerdictChecks`; it
changes and prints nothing. `sessions decide`, `sessions screen` and an
agent's verdict over MCP (`agent_verdict_problems`, mcp-server.md) read its
fields. A new check goes in there, as a field that all three say
(`test_an_agent_is_told_of_every_check`).

**Batch ids (#292, cli.nw `sec:batch-ids-in-files`,
`sec:batch-against-sheet`, `sec:sheet-batches`; review.nw
`sec:stored-batches`).** Since #349 every source stores it:
`human_batch` (5th of `HUMAN_AUDIT_FIELDS`, set by
`record_human_decision(batch=)`, cleared by a later human record
without one; the review TUI's `;` gives its batch of picked papers
`tui-YYYYMMDDTHHMMSSZ-N`, review-sessions.md "Picks and `;`", #639;
`reset --batch` selects such a batch and resets it only with `--by`
naming its reviewer, #739) and `llm_batch` (6th of `LLM_AUDIT_FIELDS`, the only one
of them saved only when set: `llm_audit_data`,
`LLM_AUDIT_FIELDS_SAVED_WHEN_SET`; in `MACHINE_AUDIT_FIELDS`, kept by
`--keep-trace`, in a reset's trace; `llm classify` leaves it None); CSV
columns `llm_batch` after `llm_abstract_truncated`, `human_batch` after
`human_reason`; `show -f json` per decision `human_batch` and
`llm_batch` (`null` when unset). The 18eda86 build reads its own
registries by name, so it ignores both and drops them on save (read).
`agent_batch` is the 4th field of
`AGENT_AUDIT_FIELDS` (so load, save-when-set, `decision_state`, merge,
`is_unscreened`, `clear_machine_audit`, the reset trace, `show -f
json`, and the CSV column right after `agent_decided_at` all handle it;
not in the text listing). A screening has key `batch` (in
`SCREENING_KEYS` after `sample_id`, `new_screening(batch=)`; a
snapshot takes the decider's batch via `SNAPSHOT_FIELDS`/
`verdict_screener`: agent, llm or human batch). `parse_tab_file` entries are 4-tuples `(line, id,
values, batch)`: a comment line `# batch: ID` (`BATCH_LINE`, `batch`
any case) gives the lines after it that id until the next one (several
batches concatenated; lines before the first: None); `ReasonLine`/
`VerdictLine.batch`. `read_batch_id`: white space collapsed, empty or >
`MAX_BATCH_ID_CHARS` = 100 → bad line (exit 2). Free text, never
checked against a manifest. `decide --batch ID` (needs `--reason`/
`--reasons-file`, exit 2) and `screen --batch ID` give the id to a
run without batch lines; with a file that has them exit 2
(`lines_with_batch`). The incoming batch check also runs per named
batch (`<<check each batch the file names>>`, `rows_by_batch`, "In batch
ID (n rows):" lines; skipped when one batch holds every row;
`without_repeated_reasons`: a shared reason (`BatchFinding.reason`)
is reported once, under the batch when its count equals the file's,
else in the file's line with ", k of them in batch B"); `--strict`
refuses on any. `--sheet FILE` (repeatable, both commands; decide needs
a reason option): `read_screen_sheets` (comment/blank lines and an `id`
header skipped, first column = id; no id, two batch lines, unreadable →
exit 2 before loading); `compare_with_sheets` matches the sheet's batch
rows (one sheet: all rows when it has no `# batch:` or the rows name
no batch; several sheets must each have a distinct batch id, else exit
2 before loading) by `decisions_named_by`; rows no sheet takes are
`SheetCheck.uncompared` ("N row(s) of batch X / with no batch id were
not compared with any sheet", refused under `--strict` as
`sheet_uncompared`);
stderr "NAME (batch B): returned R of N; M missing: …", "K id(s) not on
the sheet: …", "Missing rows are fine …" (a `decide --verdicts-file`
answers its whole sheet: missing rows are gaps, refused under `--strict`,
#347, review-sessions.md); ids not on the sheet set
`sheet_extras`, refused under `--strict` in `<<check the batch as a
whole>>`. `sessions reset --batch ID` (repeatable, `read_batch_id`;
alone or narrowing like `--source`) selects decisions by
`decision_trace(d).batches` (any source's batch, #349), never
screenings; a human or reviewed decision among them still refuses the
run (help says so), unless `--by NAME` names the human who decided it
in that batch (`human_batch` = ID, `human_by` = NAME; #739,
session-corrections.md); an id no decision carries is a stderr note (a
reset clears it). `stored_batch_check` → also
`StoredBatchCheck.batches` (`stored_batches`: rows with a batch id per
(what, kind, name, batch), what = agent decisions, human decisions,
screenings, or `classifier decisions` (llm parts with `llm_batch`;
relayed reasons are not in runs). Rows with a batch id that are in no
run are added by `_with_rows_outside_the_runs`: the llm parts, and an
agent's or a human's row without a reason in words (a human's file of
verdicts with tags only), so such a batch is listed too.
`batch_findings` whole, confidence included,
one-reason runs NOT pooled; `stored_batch_findings`: a batch whose rows
all share one reason over >= `SHARED_REASON_MIN_RECORDS` works gets one
`one-reason` note "one reason for all N records of batch X: a rule given
with --reason, or the same reason on every line", no flat finding;
fewer works: nothing); `check-batches` lists them ("Stored
batches …: N, …; k with findings", `BATCH_CONFIDENCE_NOTE` on a flat
one: a `-c` for a whole run looks the same), JSON `batches`. The
installed pre-#292 pipx build (no screenings) drops `agent_batch` and
the screenings on save (checked); a build from main before #292 keeps
a screening's `batch` (dicts kept verbatim, `list(dec_data.get(
"screenings"))`, read) and drops only `agent_batch`.
`sessions decide -i` (#561) records each answer through the steps
of `sessions_decide` (`decide_answer_on`, #602), so every check here
applies to it as to a human `--reason` (`--strict-quotes` is passed
on: a refused quote asks the paper again;
`TestDecideInTheTUI.test_a_refusal_by_decide_asks_again`). Without
it, decide's warnings (quote misses and joined quotes, the one-reason
label finding) come back from `decide_answer_on` (`answer_warnings`)
and the TUI shows them in a notification and under the paper's
closing line (`test_the_warnings_of_decide_are_shown`, PR #611).

**Quote check (#256, review.nw `sec:reason-quotes`, cli.nw
`sec:decide-quote-check`).** Pure functions: `quotes_in_reason`
(text between double marks `"…"`, `“…”`, `”…”`, `„…“`/`„…”`, `«…»`,
`»…«`; never single marks, apostrophes; a straight `"` right after a
letter or digit opens nothing: `5" disks`; read with
`plain_quote_marks`, below), `unmatched_quotes(reason,
paper, extra_texts=())` (quotes of >= `MIN_QUOTE_WORDS` = 3 words,
shorter = "not checked", never matched; compared with title, abstract
and the extras after `normalized_for_quotes`: `clean_metadata_text`,
then tag-like markup it leaves (`<jats:italic>`, `</jats:p>`:
`QUOTE_TAG`, a letter-initial name of letters, digits, `:`, `-`, only
`name="value"` attributes), NFKC, soft hyphens and quote marks of every
kind (single and apostrophes too) removed on both sides, dashes
unified, casefold, white space collapsed; `exam- ple` not repaired;
accents (`naive`/`naïve`) and LaTeX math not folded, so reported; an
ellipsis `…`, `...`, `. . .`, `[...]`, `(...)` splits into parts found
in order in one text; edge punctuation ignored; parts at word bounds;
nothing fuzzy; a quote found joined is not returned, see below),
**joined quotes (#348, review.nw `sec:joined-quotes`)**: a quote not
found at word bounds is JOINED when its parts occur in order with the
bound given up at the quote's first and last end only (inner words and
ellipsis-part ends keep bounds) and, at each end where the bound fails,
the record's word runs on >= `QUOTE_JOIN_MIN_RUN_ON` = 3 letters/digits
AND the quote's edge word has >= `QUOTE_JOIN_MIN_EDGE_WORD` = 3 (so
"irect access" for "direct access" and "es other" stay misses; a cut
3+ letters into a word reads as joined, reported as a note) AND the
run-on is not an affix cut (`is_cut_affix(run_on, side)`: the run-on
splits WHOLLY into affixes, at least one long: first end
`QUOTE_JOIN_PREFIXES` (not, non, dis, dys, mis, anti, under, with, ...)
plus `QUOTE_JOIN_SHORT_PREFIXES` (re, un, en, ...) anywhere; last end
`QUOTE_JOIN_SUFFIXES` (less, ness, ion, ary, ..., and "not": "can"
from "cannot") plus `QUOTE_JOIN_SHORT_SUFFIXES` (ly, s, es, ed, en, er,
al) only after a long one; so "help"/"helplessness",
"franchised"/"disenfranchised" are misses); a refused join is a miss.
Errs toward a miss: a real lost space next to with/over/under/out/
down/off/were/much/model ("withthe") is a miss and refuses under
`--strict` (#348's situation), kept because withdraw/downplay/
overestimate cuts change meaning; decide/screen then append `; quote
the record's text as stored: "withthe model daily"`
(`affix_cut_texts(reason, paper)` → {quote: folded completed text},
search rerun with `affixes=False`), which is found. Cannot catch a
compound seam in neither list ("form"/"platform", "use"/"because" read
as joined), hence every joined quote is shown and counted;
`quote_outcomes(reason, paper, extra_texts)` → (unmatched, list of
`JoinedQuote(quote, joins, where)`; `where` "title"/"abstract"/
"passage"), `QuoteJoin(end, joined_to, record_word)` (record word
folded, lower case), `quote_joins(parts, [(where, folded text)])` →
(where, joins), `joined_quote_note` ('found, its first word joined to
"provide" in the abstract: "providedirect"'; `QUOTE_TEXT_NAMES`);
`ReasonQuoteCheck.joined`, `joined_quotes_of`; the tally gives a kind
`joined` (reasons holding a joined quote) ONLY when non-zero, so pinned
JSON `reason_quotes` of sessions without one is unchanged; never in
`unmatched`. Not a miss anywhere: decide/screen list them after the
misses under "Quotes found with a word joined to its neighbour in the
record (N):" (first `QUOTE_PROBLEMS_SHOWN`, rest counted; also on
`--dry-run`) and never refuse (`--strict`, `--strict-quotes`); `llm
classify` prints a dimmed line of them; `sessions show`: the summary
line adds ", N with a quote found joined to a word of the record" when
N > 0, each paper a dimmed mark `joined_quotes_mark` ('(quote found,
its first word joined to "provide" in the abstract: "providedirect")',
more counted "; N more quote(s) found joined"), JSON `joined_quotes`
(`[{quote, text, joins: [{end, joined_to, record_word}]}]`, absent when
empty); the report's quote sentence adds ", N a quote found only with a
word joined to its neighbour in the record" per kind when N > 0.
**A mark escaped once too often (#917, review.nw
`sec:escaped-quote-marks`)**: `plain_quote_marks(reason)` writes `\"`
(one backslash or more) as `"` where the mark begins or ends a quote and
has a partner on its other side. Kept: LaTeX accents (between a letter
and a letter or backslash, or before `{`), code between backticks, a
mark without a partner. Applied before a machine's reason is checked and
stored: `checked_agent_reason` (`--reason`, both files, `--source llm`,
`sessions screen`, `scholar mcp` through `agent_verdict_line`) and
`parse_llm_response` (`llm classify`, second screens, tools); and by the
check itself (`quote_matches`), for reasons stored before. A human's
reason (`read_human_reason`) is left alone. Every way in is tested by
`test_a_mark_escaped_twice_is_read_by_every_way_in`.
**An agent's full text (#893)**: an agent that decided over MCP has
`agent_evidence` (`{"kind": "tools", "via": "mcp", "sha256" | "unknown"}`),
and its reason's quotes are looked for in that text by the same rule as a
classifier's below. Not in `AGENT_AUDIT_FIELDS` (so not in the comparison
of verdicts, the kept baselines or the CSV), but in `MACHINE_AUDIT_FIELDS`;
in `sessions show -f json` when set.
**The text a tools reason is checked against (#670, review.nw "The
checks of a decision and their counts", textsearch.nw "The text a
verdict was made on")**: `reason_extra_texts(decision, kind,
full_texts)` -> list or None. For a reason whose evidence is of the kind
`tools`, and since #567 `grep` (`llm classify --grep`; also without a
`kind`) and `full-text` (`--full-text`): the passages shown are not stored
(`passages` is their number), the hash names the text that holds them, so a
quote from a page not shown passes; without `sha256` (a search of title and
abstract, no passage shown) -> []. Each text comes in the forms its readers
show (`pdf.quotable_texts`: a word broken at a line end with a hyphen, and
joined), which `PaperTools.texts()` uses too, so the run and the later check
agree. `sessions check-batches` checks no quotes. A `--full-text` decision
made before #567 has no evidence and cannot be told from one made on the
abstract: its passage quotes still read as not found. `unknown` in the
evidence -> [] (the model read no full text;
before #670 the text cached now was used, a false pass); `sha256` ->
`textsearch.cached_text_with_sha256(paper, sha256, session)` (hashes the text
files at every `cached_pdf_candidates` path and Europe PMC XML of
`text_works(paper, session)`: own `(doi, pdf_url, url)`, then each
`known_versions` entry; nothing extracted, judged or fetched; current
or stale alike), None when none matches; neither key (no
classification writes that; old or hand-made records) -> the text
cached now, as before. Nothing new is stored (argued: the hash names
the text, own PDF, XML or version's; a path would break when the cache
dir moves). None -> the quotes not found in title/abstract go to
`ReasonQuoteCheck.text_changed` instead of `unmatched`
(`text_changed_quotes_of`); tally key `text_changed` (reasons) only
when > 0; `sessions show`: summary line adds ", N with a quote not
checked, since the full text the model read has changed since the
decision", a yellow mark `TEXT_CHANGED_MARK`, JSON
`text_changed_quotes` per decision (absent when empty); the report's
sentence a clause "N a quote not checked, since the full text the
model read has changed since the decision". `full_texts` keys are
`(paper id, sha256)`. Only a byte-identical text is found again (same
PDF, same extractor): a re-fetch may give another PDF, or the own one
where a preprint's was read (PR #716 review reworded the cli.nw prose). Tests: llmtools
`test_a_reason_is_checked_against_the_text_the_model_read` (classified
on a preprint's text, then the own PDF cached with other words, then
the preprint's text deleted), `test_a_model_that_read_no_full_text_quotes_the_record_alone`,
textsearch `test_a_text_is_found_by_its_hash_whoever_s_it_is`, cli
`TestShowTheQuoteCheck.test_a_quote_of_a_changed_text_is_neither`,
review `TestReportReasonQuotes.test_the_sentence_counts_quotes_of_a_changed_text_apart`.
A text that is cached, but is that of a version kept apart from the record since
(#952), has not changed: `ReasonQuoteCheck.text_apart` (`text_apart_quotes_of`,
tally key `text_apart`, `TEXT_APART_MARK`, JSON `text_apart_quotes`), "the model
read the text of a version you keep apart from this record; screen it again"
(`READ_APART`); told by looking for the hash once more with `session=None`
(`read_text_kept_apart`).
A text on a drive that is not mounted (`PDFCacheUnreachable`, #883) is
neither changed nor lacking the quote: `reason_quote_checks` raises, or
with a list `unreachable` (`sessions show`) appends `(decision, error)`
and puts the quotes in `ReasonQuoteCheck.text_unreachable`
(`text_unreachable_quotes_of`; tally key `text_unreachable`, only when
> 0), as `text_changed` does for its own: the summary line adds ", N
with a quote not checked, since the full text the model read cannot be
reached now", a yellow mark `TEXT_UNREACHABLE_MARK`, JSON
`text_unreachable_quotes` per decision; and stderr "Quotes of full
texts not checked for N papers: <the error>". The report raises, so
the export ends with exit 2 and writes nothing.
**Words read off an image (#904, review.nw `sec:image-quotes`)**: a quote
found in no text and marked `"the words" (image, p. 8)` with a page among
the evidence's `pages_seen` was not checked: `split_image_quotes(reason,
unmatched, pages)`, one function for every place: `ReasonQuoteCheck.from_image`
(`image_quotes_of`; tally key `from_image`, only when > 0; the summary line,
the dimmed mark `IMAGE_QUOTE_MARK`, JSON `image_quotes`, the report's
clause), `print_reason_quote_misses`, `PaperAnswer.from_image` (`llm ask`,
the TUI's pane), and `reason_quote_problems(image_pages=)`, which only
`scholar mcp` gives pages: an agent that decides with `sessions decide` has
no record of what it saw. The mark without such a page is a miss.
`reason_quote_checks(decision)` (one `ReasonQuoteCheck` per
`agent_reason`/`llm_reason`, with `short` = quotes too short to
check), `quote_check_tally` (per kind: reasons, checked, unmatched
counted in reasons; `short_quotes` in quotes), `unmatched_quotes_of`.
Nothing stored; computed when shown. Limits: an abstract replaced
since (enrich) no longer matches; the classifier saw only
`MAX_ABSTRACT_CHARS`; a found quote is the record's words, not a right
decision. `decide --reason/--reasons-file` checks each reason against
its own record after the ids resolve, before saving: stderr
`line N, ID: "quote"` (or `ID: "quote"` for `--reason`;
`reason_quote_problems` → misses, joined notes; `print_quote_problems`), first
`QUOTE_PROBLEMS_SHOWN` = 20, rest counted, saved anyway;
`--strict-quotes` refuses unsaved (exit 2), and without a reason
option exits 2 before loading. Bad file lines (exit 2 before loading):
a reason that is only a number or a paper id (starts with `doi:`,
`hash:` or `10.` and holds no white space; `reason_column_shift`), one
with no letter or digit (`-`, `...`), and a placeholder
(`is_placeholder_reason`: casefolded, letters/digits only, in
`REASON_PLACEHOLDERS` = placeholder, todo, tbd, xxx, reason, na), the
last two also for `--reason`. `sessions show`: a "Reasons: N recorded,
X with quotes checked, M with a quote not found in the record's title
or abstract" line when any machine reason exists, a mark `(quote not
in title or abstract)` on those papers, JSON `unmatched_quotes` per
decision (absent when empty) and top-level `reason_quotes` (per kind:
reasons, checked, unmatched, short_quotes; absent without machine
reasons, so such a session's JSON is as before). Report: `reason_quotes_sentence` after
`agent_reasons_sentence` (agent and classifier apart; none without
machine reasons). Audit table and CSV unchanged. Cost: one check per
decision per command (folding the abstract is most of it; ASCII and
single-space shortcuts in `normalized_for_quotes`, tested against the
plain definition; a review measured 30,000 decisions with two reasons
each at 3.0-4.4 s CPU under heavy load; the 10,000-decision test's 8 s
CPU limit guards against the ~10x slower `str.translate` folding, it
is no performance promise).
**Batch check (#291, review.nw `sec:batch-check`, `sec:stored-batches`,
`sec:batch-calibration`; cli.nw `sec:decide-batch-check`,
`sec:sessions-check-batches`).** `batch_findings(rows, one_reason=False,
confidence=True, runs=False, labels=False)` over `BatchRow(paper, title, reason,
confidence, status, tags, has_abstract)` (the confidence is the row's
own column, never `-c`; `has_abstract` None when unknown)
returns `BatchFinding`s (`kind`, `count`, `rows`, `papers`, `detail`,
`information`, `reason`): one `shared-reason` per reason key
(`batch_template_key`, #562, below: NFKC + casefold + white space
collapsed, the row's own id and a run of its own title's words taken
out; punctuation kept) given to >= `SHARED_REASON_MIN_RECORDS` =
10 records with different titles (titles folded to letters/digits, so
copies count once), whatever the batch size, most records first,
detail "shared by N records with different titles (M rows): \"…\""
(`shared_reason_findings`); then `flat-confidence` (every row with a
confidence has the same one, >= `FLAT_CONFIDENCE_MIN_ROWS` = 20; no
exception for high values, unlike the external ~100-row validator's
>= 0.9: a range is not flat, a default "off topic" at 0.95 would pass);
else (#595) `dominant-confidence`: the commonest confidence is <
`DOMINANT_CONFIDENCE_BELOW` = 0.9 and on > `DOMINANT_CONFIDENCE_SHARE`
= 0.6 of the rows with a confidence, >= `DOMINANT_CONFIDENCE_MIN_ROWS`
= 20 of them (`_dominant_confidence_finding`; detail "N of M rows with
a confidence have the same one, V: more than 60% on one value below
0.9[ (K no-abstract discard(s) of records without an abstract not
counted)]"; papers = the rows on V; a flat batch is reported as flat
only). Not counted (PR #597 review N3): `no_abstract_discard(row)` =
discarded + `has_abstract is False` + `no-abstract` tag,
unconditionally (no condition on varied confidences or batch share,
unlike the templated-group rule, which is about rows sharing a reason
and so never applies to these rows with reasons of their own; they are
discarded as not judged anyway; the review found an honest stored run
of 23/34 at 0.4, all such discards); `has_abstract` None or True, or a
keep, is counted. Only the dominant count leaves them out: the flat
check (`_flat_confidence_finding`) still counts every rated row, so
>= 20 such discards all on one value give `flat-confidence`
(`test_the_flat_check_counts_no_abstract_discards`). Assumes one file per screened batch: a file
holding one tag group of a batch (a reasons file is one verdict and
tag set by construction) may trip it (the review found honest 16/21 at
0.85 and 13/21 at 0.8 whose whole batches pass). Deliberately not
special-cased: scholar cannot tell a tag group from a whole batch
(#291's reported shape was a whole batch in one reasons file), and a
batch id does not show the whole batch either; the prose, the
`--strict` help of decide and screen and the check-batches help say so
and advise checking the whole batch as one verdicts file
(`--dry-run --strict`) first; once it passes, the parts may be
recorded without `--strict`, or the batch as that one file (review.nw
prose, #594).
The numbers are the retired validate_screen.py's as the backing-claims
skill recorded them (defaulted batches at 0.6-0.7 on most rows, honest
off-topic ones at 0.9-0.95), not scholar's measurement; here the >= 0.9
exception is kept because the rule is about most rows, not all. It runs
wherever flat does (file, each named batch, each stored batch), and the
`-c` note `BATCH_CONFIDENCE_NOTE` of check-batches covers it too.
With `labels=True` (#595), `exclusion-label-on-keep`
(`keep_label_finding(rows, kinds)`): the kept rows whose tags hold one
of `keep_excluding_labels(kinds)` = the exclusion labels by
`declared_label_kinds(kinds)` (since #793 phase 2; decide and screen
pass `kinds=session.label_kinds`) + the former default `no-abstract` +
`bears-on-claim`; one finding, detail "N kept row(s) (lines a, b)
carry a label that says why a record is not kept (label: n, ...); the
verdict and the label contradict each other" (first
`BATCH_LINES_SHOWN` = 5 lines). Before #793 phase 2 it read
`STATUS_CATEGORIES` and the record criteria (adjacent-subtopic allowed
on a keep, dataset-record flagged). In practice only `no-abstract`
reaches it from decide/screen: an exclusion label or the mark on a
keep is refused earlier by `decision_refusal` (the rules of the kinds,
exit 2, every decider, `--dry-run` included, review-sessions.md "Rules
of the kinds"). `<<check the batch as a
whole>>` passes `labels=True` for the file only (not per named batch:
a fact about rows, not a pattern; it would repeat) and for a single
`--reason` (`one_reason_rows(decisions, reason, status, tags)` now
carry the command's verdict and tags; `command_status`), where it is
the one refusable finding beside the one-reason note. Its advice is
its own ("Correct the verdict or the label of the kept rows named …");
the "Re-screen the rows named …" line prints only when another
refusable finding is there. Stored decisions
are never label-checked (check-batches calls without `labels`).
`--strict` refuses on both new findings (they are not information).
`one_reason=True` (one `--reason` for many records) gives
`one-reason`, `information=True`, never refused, plus the label
finding when `labels=True`. No share-of-batch
condition on plain reasons and no run check of equal reasons
(2026-11-20 calibration on copies
of nine sessions of one project, in the prose as a table, anonymised
A–I: honest reasons shared by <= 7 records, defaulted >= 13; stored
runs merge many screeners' batches, 275 rows were 9 % of a 3,007-row
run; a run of 10 identical rows is a shared reason of 10, so the old
run check only duplicated it).
**Templated reasons (#562, review.nw `sec:templated-reasons`)**, ported
from the skill's `validate_screen.py` with its thresholds and
rationale: `batch_template_key(row)` replaces the row's own id
(`_id_spellings`: whole id and without `doi:`, >= `TEMPLATE_ID_MIN_CHARS`
= 6 chars, at word boundaries, so `doi:10.1/x2` stays when the id is
`doi:10.1/x`) by `<id>` and the longest run of its own title's words
(difflib `find_longest_match`, `autojunk=False`) of >=
`TEMPLATE_TITLE_WORD_SHARE` = 0.75 of the title's words by `<title>`
(a run cut mid-word is extended to the word; the span is widened over
the title's own punctuation before its first word, only when the run
starts there, and after its last word, only when the run ends there
whole, `<<widen the span over the title's own punctuation>>`, so
"Does feedback help novices?" or "(ROSS 2017)" titles give one key,
"<title>." not "<title>?."; a title-final `.`/`!`/`?` is taken in only
when the reason's sentence ends after it, so "subject is <title>." on
a title ending in "." keeps its stop; inner punctuation after a run
that stops short is the reason's). `is_templated_key`. A
templated group (>= 10 records) is `information` ("Noted: templated,
accepted as confident or no-abstract discards: …") only when every row
is `templated_row_accepted` (discarded, no `bears-on-claim`, no category
that bears on the claim; `no-abstract` on a record with `has_abstract
is False`, else a category and, unless `BatchRow.confidence_judged` is
False (a human's row: decide passes `machine_screen`, stored rows
`part.kind != "human"`), confidence >= `TEMPLATE_ACCEPT_CONFIDENCE`
= 0.9), `confidences_vary` (mode <= `TEMPLATE_MAX_MODE_SHARE` = 0.9 of
the judged confidences; applies only with 2+ judged confidences, so a
human's rows and an agent file without a confidence column are not
"one confidence"; PR #584 review F1) and `small_share_of_batch` (<=
`TEMPLATE_MAX_BATCH_SHARE` = 0.5 of a batch of >=
`TEMPLATE_SHARE_MIN_ROWS` = 20 rows; for everyone); otherwise
refusable "templated: … (confidence range | no confidence given);
causes" ("N row(s) are not confident off-topic or no-abstract discards
(K kept or bearing on the claim; confident: 0.9 or more | no
confidence given)", `_kept_or_bearing`, "mostly one template:
N of M rows[ of a run]"), papers = the unaccepted rows (or all). An
agent's templated category discard WITHOUT a confidence is refused
(the script required a confidence on every agent row; argued in
`sec:templated-groups`); its no-abstract discards of records without
one are accepted. Session-wide (`stored_batch_check`), the share is
judged per stored run (`shared_reason_findings(rows, batch_of=,
unit=" of a run")`, `_template_shares`): the session is no batch
(PR #584 F3: 113 of a 123-row run passed as a share of the session). The script's thresholds were kept; its
duplicate limit of 3 was not (scholar's 10 stands, calibrated above),
nor its flat-confidence exception for >= 0.9 (it is kept for the
dominant confidence, #595, above).
**Runs (#562, review.nw `sec:batch-runs`)**: `run_findings(rows)`, only
with `runs=True`, which `<<check the batch as a whole>>` passes for the
file (never per batch: a batch is a piece of the file, a run would be
reported twice): > `RUN_MAX_ROWS` = 5 consecutive rows with one
`_verdict_of` (status, first category) and keys `near_identical` to the
run's first (difflib ratio >= `RUN_SIMILARITY` = 0.9, `autojunk=False`:
the default drops characters occurring > n//100+1 times from a string
of 200+ chars (CPython `__chain_b`); `test_a_long_reason_still_makes_a_run`
shows a 200+-char pair differing in one early word at < 0.5 with it,
>= 0.9 without; `real_quick_ratio`/`quick_ratio` first for speed). A row without a reason breaks a run. A run whose keys are all
one is left to the shared-reason count (deliberate departure from the
script: 6 equal rows are honest by the calibration, and a run of 10
would be reported twice). A run mostly of templated keys goes through
`_templated_finding("run", …)`. Messages say the run's length, its file
lines ("6 consecutive rows (lines 41-46) …", `BatchRow.line`, set by
`batch_rows_of`), verdict,
category, first reason and ids, with the remedy line "Re-screen the
rows named, each record read on its own …" whenever a refusable
finding is printed.
Runs in `sessions decide`
(`--reasons-file`/`--reason`, agent only) and `sessions screen`
(`--verdicts-file`/`--reason`) after the quote check, before saving
(`<<check the batch as a whole>>`, reads `trace_of`, `reason`,
`selected`, `by_id`, `by_doi`, `quote_misses`, `strict`, `saving`):
stderr lines with the first `BATCH_PAPERS_SHOWN` = 5 ids and "…and k
more", saved anyway. `--strict` (both commands; needs a reason/file,
exit 2 before loading) refuses unsaved, exit 2, on any non-information
finding OR any quote miss OR (#562) any label outside the glossary,
an id not on its sheet, a row compared with no sheet, and for a
verdicts file missing rows, rows given twice and rows out of the
sheet's order; `--strict-quotes` unchanged (refuses on
quotes before the batch check prints).
**Glossary check (#562, cli.nw `sec:decide-glossary-check`)**: when an
agent or classifier decides (`decide --source agent|llm`, `screen --as
agent|llm`; `machine_screen`), every tag of every verdicts-file line
(`labelled_rows`, by file line) and `--tag` goes through
`review.labels_outside_glossary(session, tags)` (`glossary_labels`: the
session's `label_meanings` plus `BUILTIN_LABEL_MEANINGS`; a label is
folded first, so `Loops` is `loops` and `Supports-Claim` the built-in
label, #815, review-sessions.md "One spelling per label");
`print_glossary_problems` lists "verdicts-file line N, ID: labels" (first
`QUOTE_PROBLEMS_SHOWN`), "Known labels: …" and "Define a label before a
screener uses it: scholar sessions labels S define LABEL "MEANING"
(or --from FILE) …". Saved without `--strict` (refusing always would
break scripts that record agents under undefined labels); refused under
it ("N label(s) not in the session's glossary, on R row(s)"; N
distinct labels, `unknown_labels`; the listing header says the same).
A human is never
checked (`-i` asks for the meaning).
**Order against the sheet (#562)**: `first_row_out_of_order(rows,
listed, papers)` → `SheetComparison.out_of_order` (row, the earlier row
the sheet lists later; rows not on the sheet and repeats skipped);
`sheet_comparison_lines` prints "rows not in the sheet's order: X comes
after Y, which the sheet lists later; write one row per record in the
sheet's order" only for a verdicts file (`whole`); `--strict` refuses
("N sheet(s) answered out of order"). A reasons file is never held to
the order.
**Quote-miss classes (#562, review.nw `sec:quote-miss-classes`)**:
`quote_miss_class(quote, paper, others)` → `mixup` (the parts of the
quote, split at ellipses, that the own record lacks are all in another
record of the run, which is named; as the script did; all parts when
each is own but not in order), `paraphrase` (>=
`QUOTE_PARAPHRASE_WORD_SHARE` = 0.75 of the missing parts' words in
the record) or
`unsupported` (`extra_texts`, a full text the decider read, count as the
record since #917). **Where a quote parts from the text (#917,
`sec:quote-parts-from`)**: `quote_departure(quote, paper, extra_texts)` ->
(last 3 words found, what the quote goes on with, what the text goes on
with, share of the quote's words found) when >= `MIN_QUOTE_WORDS` words of
its beginning stand in a text; told in place of `paraphrase`, and of
`unsupported` when the share is >= 0.5: `(found up to "treated recursion
as": there the quote goes on "loops" and the text goes on "a loop.";
quote it as it stands)`; a mixup stays one. cli `quote_miss_advice` appends "(KIND[, found in ID];
what to do)" (`QUOTE_MISS_ADVICE`) to the first `QUOTE_PROBLEMS_SHOWN`
misses that have no affix advice (classing every miss of a large file
would search every record per miss).
**No JSONL**: the script's JSONL input with field aliases was not
ported; agents write the verdicts-file layout directly. The quote check's "Saved all
the same; --strict-quotes or --strict refuses" line prints only when
`saving and not strict`. **`sessions decide --dry-run`**: every check
and refusal with the real exit codes, records in memory only, prints
"Would mark N paper(s) kept|discarded by SRC in session 'x'; nothing
written." (`<<report or save the decisions>>`), never saves (decide
keeps no pre-run copy anyway). **`scholar sessions check-batches S
[-f table|json]`**: read-only, exit 0; `review.stored_batch_check` →
`StoredBatchCheck(shared, runs)`: runs group the trace parts with a
reason (`_stored_run_rows` over `decision_trace(d).parts`: agent parts
by (`agent_by`, `agent_decided_at`), since #349 human parts by
(`human_by`, `human_decided_at`) as "human decisions", row confidence
= the part's, so None for a human and for an agent part on a
human-source decision) and screenings with
`origin` "screen" (snapshots left out) by (kind, name, `recorded_at`);
a run of two or more works (title keys) whose rows all share one
reason gets a `one-reason` note and counts as ONE pooled record (a row
keyed by the run, "run of N (agent NAME, TIME)"), so a rule applied to
50 records counts once while the same reason across runs adds up; a
one-row run is an ordinary row (a per-record `decide --paper-id X
--reason R` loop adds up); the text adds `ONE_REASON_RUN_NOTE` (a file
with one reason on every line is a shared reason at decide/screen time
and `--strict` refuses it); shared reasons are looked for
session-wide over the pooled rows, agent, human and screening reasons
apart (`shared["agent decisions"]`, `shared["human decisions"]`,
`shared["screenings"]`), since a
stored run is neither a screener's batch nor a superset of one; flat
confidence is not judged from runs, only per stored batch id (#292,
above; a human's batch has no confidence, so never flat). The
incoming checks of `decide`/`screen` already read a human's file
(`TestHumanReasonsAreChecked`; a human's file confidences are dropped
before the check). Text:
counts line ("N agent reasons, H human reasons and M screenings in K
stored run(s)."), session-wide shared reasons, runs with one reason, stored
batches, then what a stored run is and that flat confidence is judged
per batch only. JSON:
`shared_reasons`, `runs`, `batches`, `flat_confidence`. The help states the
thresholds (a test ties them to the constants).
**Records decided without an abstract (#293, review.nw
`sec:abstract-lookup`, enrich.nw `sec:enrich-lookup-record`, cli.nw
`sec:decided-without-abstract`).** `ReviewDecision.abstract_lookup`
(dict or None): what `scholar enrich` found the last time it asked for
the paper's abstract, `{"at", "outcome", "asked", "failed"}` (last two
only when non-empty; outcome in `ABSTRACT_LOOKUP_OUTCOMES` = found,
none-found, failed, no-doi, none-asked, title-not-found, title-ambiguous, partly-asked, in-another-record, from
`enrich.abstract_lookup_outcome`, which `tally_lookups` now uses too).
Set by `scholar enrich` per chunk, when `abstract` is in
`--fields`, for papers that lacked an abstract before the chunk and
have an outcome, and by `llm classify` (also `--second-screen`) for the
papers it looked up before the prompt (not with `--no-enrich`; #374),
and by `llm synthesize` for the kept papers it looked up (#391): all
through `enrich.keep_abstract_lookups(decisions, outcomes,
lacked=, judged=)` over `abstract_lookup_record`; one time per call;
latest attempt only. Saved only when set, loaded None from old files (non-dict
→ None), copied on append, concurrent merge keeps the later `at`
(`later_abstract_lookup`); where two copies become one decision (a fold, a
stale copy dropped, a pair renamed on one side) `lookup_that_stands(kept_id,
(id, record), ...)` keeps the latest record made for the id that stays: under
a DOI only that DOI's, without one any made without a DOI (#534). What a record
was made for: `lookup_made_for` (#984): its `paper_id`, and the `doi` when
`doi_asked`, and one that is `found` also for the id its decision has (it says
where the text held came from), and its `paper_id_after`: the id with the DOI
that the lookup itself gave the paper (an adopted preprint, above all), with
`after_asked: true` when the services were asked about that DOI (#1015). A
completed record with a hash `paper_id`, a `paper_id_after` and neither
`after_asked` nor `doi_asked` is an older scholar's, which asked nobody about
the preprint: `nobody_asked_about_preprint`, read as `partly-asked` with no
service named (`services_asked_in_part` gives `()`); an older one is made without a DOI when it is `no-doi` or `title-*`,
else for the id its decision has. So a decision that got its DOI by an adoption
does not keep its `no-doi` in a merge; NOT in
`decision_state` or `is_unscreened` (as `abstract_set`). `abstract_gap(
decisions)` → `AbstractGap(papers, without, none_found, failed,
not_asked, no_record, doubtful, title_none_taken)`, one per paper id;
`title-not-found`/`title-ambiguous` → `title_none_taken` (#395; was
`not_asked`), part "looked up by title, none taken: N" second, after
"every source asked had none", only when non-zero; `sessions show`
JSON key `title_lookup_none_taken` only when non-zero; a `found` record on
a paper without an abstract, an unknown outcome, or no record →
`no_record` ("no record of a lookup", never "never looked up").
`in-another-record` (#1016): another record of the session has the DOI of the
title and the abstract, nobody was asked; part "N not asked (the abstract is in
another record)" (`in_another_record`, JSON key only when non-zero), no enrich
hint, not completed: a machine's verdict on the title is refused and the
refusal names the other record instead of an enrich command (enrichment.md).
`partly-asked` (#844): the paper only rode along in another's lookup
(enrichment.md "Riders"), `asked` names the services; part "N not every source
asked" (`partly_asked`, JSON key only when non-zero), the enrich hint is given,
and a verdict on the title alone is refused. So does an older `none-found` by
title whose DOI nobody was asked about (#988, `lookup_outcome`), and an older
record of an adopted preprint (#1015). In every merge it gives way to
`found` and to a completed record whatever the times (`later_abstract_lookup`),
and `llm_review.nothing_asked` counts it as not looked up, so a run takes it. A
scholar from before (43bc9b9, tried) keeps the record through load and save and
counts it as no record; its merge goes by time alone, so there a later
`partly-asked` can replace a completed one.
`doubtful` counts papers with an abstract that `abstract_doubt`
(#287; never a hand-given text) doubts; the warning line, the
`sessions show`/report sentence (", and d on a doubtful one") and the
JSON (`doubtful_abstract`) include it, and the enrich hint is given
for doubtful ones too. Beside `abstract_fetched` (#287: which source
supplied the stored text, digest-checked, one entry per abstract
stored), `abstract_lookup` says when enrich last asked and what came of
it: enrich judges `not hand_given_abstract(d)` papers, a judged
doubtful abstract counts as lacking (`needs_enrichment(..., judge)`),
and `abstract_lookup_record(..., judge_abstract=)` gives `found` when
a source replaced it, else the sources' outcome. One stderr line
(`cli.print_abstract_gap`/`abstract_gap_line`) after `sessions decide
--source agent|llm`, `sessions screen --as agent|llm` (both also on a
dry run, "selected"), `llm classify` and `--second-screen`: "k of the n
records decided have no abstract (parts); run `scholar enrich S
--pending-only --fields abstract` first if that has not been tried."
(hint only with failed, no-record or doubtful parts; `--pending-only`
only where the records stay pending: dry run and `sessions screen`,
not after a real decide, classify or second screen; has/have and
record/records agree with the counts; S via `session_argument`,
shell-quoted). `sessions show`: `decided_without_abstract_sentence`
line (also the report's sentence, after the hand-abstract count), JSON
`abstract_lookup` per decision and top-level
`decided_without_abstract` (both only when present).
**A verdict on the full text (#542, review.nw
`sec:verdict-on-full-text`, `sec:quote-shows-reading`; decided by the
maintainer 2026-12-27).** A cached full text counts as a text to decide on
when it was searched or read for the verdict, never because it is cached.
`reads_full_text(evidence)` asks the evidence: `pages_seen`; else a `sha256`
without `unknown` and, by `kind`, `grep`/`full-text` always, `tools` with
`read`, `searched`, `searches` (MCP: searches of this paper's own text, also
without a match; a search over every paper counts only by the passages of this
one that it showed, `searched`) or a `search_text`
call on the paper itself, `quote` and `tools` with `quoted_words` >=
`QUOTE_SHOWS_READING` = 5.
`standing_evidence(decision)` is the evidence of the decider (by the source);
None when a person changed the machine's verdict (reviewed + `is_example`), who
decides on a ground of their own, while a confirmation keeps the machine's.
- *What a quote shows* (`own_words_quoted`, every way in): the words with a
  letter that stand in a row in the paper's OWN text. A quote found anywhere in
  the text is no miss, but these count 0: what the record says (title, venue,
  authors, abstract, keywords; title/venue of 3+ words and author names, with
  initials too, are also cut out of a longer quote, and the words on both sides
  are added up), the reference list and
  running heads (`textsearch.own_text`; an appendix counts), pieces joined by an ellipsis (the
  longest part counts, not the sum), numbers. A line on one page only (a
  licence) counts: no list of licences (coordinator's ruling). Tests:
  `test_what_shows_that_the_text_was_read` (a case each),
  `test_a_quote_shows_the_reading_by_every_way_in` (record_decision, decide,
  screen).
- *Where a decide run's evidence comes from*: `check_verdicts` fills
  `VerdictChecks.grounds` (`id(decision)` -> evidence), which
  `record_verdicts(evidence_of=)` stores in `agent_evidence`/`llm_evidence`
  (with or without a reason) and `sessions screen` as the screening's
  `evidence`. `full_text_quoted(reason, paper, session, unreachable)`: when the
  record lacks a quote of a machine's reason, the cached text that
  `cached_full_text` trusts is looked at (no request); found -> no miss
  (3+ words) and `{"kind": "quote", "sha256", "quoted_words"}`.
  Only from 5 words on does it let the verdict through: "in this paper"
  stands in most texts. A PDF cache
  that cannot be reached: the misses are listed, and a line says that the
  full texts were not searched (`VerdictChecks.unreachable`). A human's
  reason is compared with the record alone, as before.
- *Over MCP*: `text_evidence(text, looked_at, tools.paper_record(id))` keeps
  `read`, `searched`, `searches` when non-empty, and the `quoted_words` of
  `full_text_quoted(full_text=)`; an agent that neither opened nor quoted
  the text is refused, hash or not, and told what helps.
- *Said by*: `AbstractGap.full_text_read`/`full_text_searched` (counted before
  the lookups' classes; `abstract_gap(decisions, evidence_of=)`): "1 judged on
  the full text; 2 judged on a search of the full text" in the warning line,
  `sessions show` and the report; JSON keys `full_text_read`,
  `full_text_searched` only when non-zero. No enrich hint for them.
- *A verdict by a search* (cli.nw `sec:searched-verdicts`): nothing of the
  text can be quoted when the point is that a word is not in it, so the
  screener names the search, its output as it is:

      scholar sessions grep S 'opus OR gpt*' --json --no-fetch > search.jsonl
      scholar sessions decide S --source agent --by screener-1 \
          --verdicts-file verdicts.tsv --searched search.jsonl

  (`--searched` also on `sessions screen`, with `--dry-run` and `--strict`.)
  `verdict_grounds` -> `read_searched(lines, session, decisions)` ->
  `SearchedTexts(query, grounds, unsearched, changed, absent)`. A record is a
  ground when its verdict is `matched`/`absent`, its `fulltext` was `usable`
  and a text with its `sha256` is cached for the paper now
  (`cached_text_with_sha256`); ids through `drawn_decisions` (folds, renames).
  `NotASearch` (exit 2): not the JSON lines, empty, `begin.session` another
  session's name, `fields` without `fulltext`. Kept for EVERY verdict the file
  covers, also with an abstract: `{"kind": "grep", "query", "sha256",
  "matched"}` + `patterns` (-E), `near`, `fields` (when not all three),
  `version`, only when there; groups and terms are left out (thousands of
  verdicts may share one query). `rests_on_search(evidence)` tells it from a
  classifier's text search (`ground_mark`, `searched_verdicts_sentence`,
  `text_search_line`). A second `--searched` is refused (exit 2). Told on
  stderr (`searched_lines`), never refused, also not by `--strict`: how many of
  the verdicts it is no ground of and why; discards that matched and keeps
  that did not (often another search's file). A human: a note, no effect.
  Report and `sessions show`: `searched_verdicts_sentence` names each query
  with its counts; per paper "(full text searched: matched|no match)", and for a
  quote "(full text quoted: N words of its own)".
  Rejected: a column in the verdicts file (a claim nothing can check), a
  search made again at decide time, grep writing to the session (it is
  read-only by design).
- `llm classify`'s own rule (`unread_paper_ids`) gives no evidence, so it is
  unchanged. Tests: `test_a_quote_of_the_full_text_shows_that_it_was_read`
  (every way of decide and screen),
  `test_an_agent_that_opened_the_text_needs_no_abstract`.

**Verdicts on records without a completed lookup (#374, cli.nw
`sec:verdicts-need-a-lookup`).** `sessions decide --source agent|llm`
(ids, `--reasons-file`, `--verdicts-file`, with or without `--sheet`)
and `sessions screen --as agent|llm` refuse the whole batch, exit 1,
unsaved, also on `--dry-run`, when a selected paper has no abstract
(`has_abstract`), no full text read or searched for the verdict (above) and
no completed lookup: no copy of it holds a
lookup record whose outcome is in `COMPLETED_LOOKUP_OUTCOMES`
(review.nw `sec:completed-lookup` since #404, = none-found, title-not-found, title-ambiguous, one or more
names per line; the one place to sort new outcomes; an outcome not
listed counts as not settled). Refused: no record, unknown outcome,
`found` on a record without an abstract, `failed`, `none-asked`, `partly-asked`, and
`no-doi` (since #373: no DOI and no lookup by title was made; the
remedy command makes it for named papers).
Own predicate `records_without_completed_lookup` (review.nw; paper count, ids in
order, one per paper id, any copy's completed lookup or abstract is
enough), wider than the warning line's "no record of a lookup"
(`abstract_gap`, first decision per paper, categories unchanged): it
adds "a lookup failed" and all of "not asked" (since #395 the title
lookups are their own class, which is accepted). One call per
command after the other refusals, before the quote check:
`refuse_verdicts_without_completed_lookup(console, decisions, session,
kind, without_abstract)`. Output on stdout like the other refusals:
"K of the N records given a verdict have no abstract and no completed
lookup: ids" (first `NO_COMPLETED_LOOKUP_SHOWN` = 10, then "…and k
more"), a line naming a quote, `--searched` and `--without-abstract`, then the
remedy alone on a
line, with every id: `enrich_lookup_command(session_argument(session),
ids)` → `scholar enrich S --fields abstract --paper-id ID1 --paper-id
ID2 ...` (one `--paper-id` per paper, shlex-joined; #373's form, the one
place to change if it changes),
"No changes saved.". A doubtful abstract is an abstract (accepted,
warned by the line). `--without-abstract` (both commands,
`WITHOUT_ABSTRACT_HELP`) accepts them; the warning line then counts
them in its categories. A human (decide `--source human`, screen `--as
human`) is never checked; the option then prints a yellow note (as
`--keep-trace`), exit 0. `llm classify` looks abstracts up itself and
keeps the lookup record (above), so a second screener's `sessions
screen --as agent` on a record it found nothing for is accepted. Since
#404 `llm classify` leaves such records pending itself (llm-screening.md,
"Records nobody could read"). Tests:
`TestVerdictsNeedALookup`.
