# Review sessions without the TUI: appends and `sessions decide`

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Headless Review Sessions

`scholar search -n <name>` persists the search to the named review session
even without `--review`: it creates or appends (same
`create_review_session()` merge the TUI uses — search records accumulate,
prior decisions are preserved, new papers land pending). Every CLI
append is named: `--review` without `-n` names the session after its
query (`cli.nw`, `session_name = name if name else query`), so
`search q --review` appends to `q.json`, or, when that does not exist,
continues an unnamed session of query `q` in its hash file (#213, see
Session Integrity). A paper the
re-run returns again keeps its stored paper, gaps filled from the new
copy (`stored_paper_with` → `Paper.merge_with`, stored values win,
sources united; a DOI-less stored paper met by a DOI copy, found under
its legacy hash id, goes `merge_version_of(returned, stored)`: the DOI
copy keeps identity and venue/year/url, the stored one fills abstract,
keywords, sources), and the decision is kept whole
(`dataclasses.replace`, lists copied) with `united_providers(old, new)`
as provider; the duplicate, folded, renamed and adopted branches unite
the provider too (#192; before, the decision was rebuilt around the
returned copy, losing abstracts, sources and providers). Without a
session file, a decision from the old per-query decision store does
the same with the record's paper (`paper_from_decision_record`, shared
with the restore of papers not returned; it drops DBLP homonym numbers
only from a paper with a DOI, so a DOI-less record keeps the id it is
stored under and the append's renaming moves its note, #215; provider
`united_providers(record, search)`; decision fields via
`decision_from_record`), filling only when
`stored_paper_fills`: `plausibly_same_work` (left for a record under
the paper's own DOI, years apart) and ids `stored_paper_with` can
merge (equal, or a DOI-less record vs a DOI copy; a hash-keyed record
can rebuild with a DOI or a derived arXiv DOI, and then the returned
copy stands) (#194). A namesake never takes the record's decision
(#203, as `sec:session-copies` does for session files). The lookup is
`store_record_of` (own id, else for a DOI paper the legacy hash id):
a legacy-id record counts only when `plausibly_same_work` with its
rebuilt paper *without* a DOI (a hash-keyed record was decided
DOI-less; a derived arXiv DOI must not make a preprint's record
another work than its published version). One that does not is
skipped (the DOI paper is new and pending, with the links; the
restore brings the record back under its own id, no links); one that
does is taken over and not restored again (#211): the restore defers
the keys the returned papers seek (`store_keys_sought`, papers
normalised as in the conversion), the store branch notes the keys it
uses (`used_store_keys`), and after the loop every deferred key not
used is restored, so a record whose paper an earlier branch caught
(`existing`, `replaced`, ...) stands beside as its own copy for
`sessions reconcile`, never lost. A DOI-less paper whose own-id record is
not plausibly its work (`is_record_namesake`; no id comparison, since
a record can rebuild with a DOI) leaves the record's decision as the
restore makes it (`restored_decision`, added by that branch since the
restore skips returned ids) and is noted in its `same_id_copies`, no
search link. A DOI paper under its own DOI is never a namesake.
Record fields → decision: `decision_from_record` (restore too; an
unknown source string stays an `is_unknown` pseudo-member); a record
without a provider gets provider `previous`, like its paper's sources
(the restore gave `""` before).
Tests of this
path need `isolated_registry()` between runs, else `Paper.from_dict`
returns the held object and hides the loss. The save
confirmation goes to stderr so `-f json`/`-f bibtex` stdout stays pure.
`scholar sessions decide <name> --keep|--discard --doi ...|--paper-id ...
--tag ...` records decisions non-interactively; discarding requires a tag
(motivation), and if any selector matches nothing the batch aborts unsaved.
`sessions show` prints each paper's id (`doi:…`/`hash:…`, the value
`--paper-id` takes) under its title, and `show -f json` carries `doi` and
`paper_id`, so a decision never needs a CSV detour.
Each paper line is a `rich.text.Text` (`session_paper_line`; own
pieces styled, stored strings appended as plain text: no markup, no
emoji codes, no highlighter), printed `PAPER_LINES_PER_PRINT` (200)
papers per call (`print_paper_lines`, #273; 10,000 decisions: ~24 s
→ ~7 s piped). Piped text is pinned by
`TestShowPinnedOutput` (80 and 200 columns) and equals the old
per-line output except where that was wrong: stored brackets
(`open[alex]` printed `(open)`; tags `x[bold`, `a]b[c` formed Rich
tags), emoji codes (`a:b:c`) and trailing backslashes (doubled). On a
terminal numbers and URLs in titles and ids are no longer coloured.
Every other line of `print_session_details` is a `Text` too
(`print_show_line(con, *parts)`, parts as for `Text.assemble`, with
the highlighter applied as `Console.print` applies it to a string, so
terminal colours stay); no stored string goes through markup.
`--source human|agent|llm` says who decided (#162). It defaults to
`human` only when stdin is a terminal; otherwise (scripts, agents) a
missing `--source` exits 2 before loading the session. `agent` (an AI
agent's own verdict) and `llm` (a classifier's verdict relayed) store
unreviewed decisions (`ReviewSource.AGENT_UNREVIEWED`/`LLM_UNREVIEWED`,
values `agent`/`llm`) that the TUI queues for confirmation, with
`--confidence/-c 0..1` in `llm_confidence` like `llm classify`
(validated; ignored with a note for human decisions; a machine decision
without `-c` gets None, never an earlier run's number); a human `decide`
(or TUI confirm) on such a row marks it `agent_reviewed`/`llm_reviewed`
(`ReviewSource.reviewed`), with `is_example` set when the status
changed. Ask a source `is_unreviewed` / `is_machine` instead of
listing members. A machine `decide` also calls
`review.clear_machine_audit(decision)`, which sets every field named in
`review.MACHINE_AUDIT_FIELDS` to None (empty here; classifier audit
fields register there so a replaced decision does not keep the old
run's model/prompt/reason). `--keep-trace` (#245) skips that call for
`--source agent`, so an agent's correction of a (relabelled) classifier
call keeps `LLM_AUDIT_FIELDS` and the report's LLM screening section
(`first_made_by_llm`) still counts it with its model and prompt; all
other decide rules are unchanged. It needs `-c` (exit 2 before loading
otherwise: the confidence column is the current decider's, never a
kept classifier number); with `--source llm` it is refused (exit 2
before loading: a relayed verdict is a new run, and the kept trace
would be read as its); with `--source human` it is only noted (a
human never clears the trace). Nothing new is stored: `sessions show`
marks a decision whose `llm_model` is set but whose source is not
`llm`/`llm_reviewed` (`cli.earlier_classifier_trace`;
`CLASSIFIER_SOURCES` duplicates `llm_review.LLM_SOURCES` so `show`
does not import llm_review and its caches, a test keeps them equal)
with "(llm trace: earlier classifier call)" and JSON `"llm_trace":
"earlier classifier call"` (key absent otherwise). The
per-decision CSV shows the kept trace in its classifier columns (#281,
see LLM Screening Record).

A machine
`decide` never replaces a decided
paper whose source is `human`, `llm_reviewed` or `agent_reviewed`:
the batch is refused unsaved (exit 2, each conflict named) unless
`--force`. When `decide` changes a record's status, only its old
category tags (`AUDIT_CATEGORIES`) are dropped before the new `--tag`s
are added (`review.tags_after_status_change`, #177); themes,
motivations and notes stay (dropping motivations lost themes on
keep→discard→keep). Same status: tags append as before, except that a
`--tag` in `AUDIT_CATEGORIES` also drops the old category tags (#195,
`review.tags_after_decision`: a record holds one category).
`--untag TAG` (repeatable) removes tags first, from every selected
record (machine sources too; the `--force` guard is unchanged); a tag
no selected record had is named once on stderr, not an error. A discard
still needs a `--tag` on the command line. More than one category among
the `--tag`s is refused (exit 2, before the session loads). `--untag` is
part of a decision (needs `--keep`/`--discard`): a machine untag without
`-c` clears `llm_confidence` and the audit fields (pass `-c` again), and
a human untag of an unreviewed agent/LLM decision marks it `*_reviewed`.
**Unknown stored sources** (e.g. `manual`, which no Scholar version
wrote, or a hand-edited `Agent`) load as `ReviewSource` pseudo-members
via `_missing_` (`is_unknown`; value kept verbatim on save), count as
unreviewed (never cited, not in `example_papers`, queued in the TUI;
a human review makes them `human`), are shown as "unknown source
'<value>'", and are warned about once per file and process
(`warn_about_unknown_sources`).
**Old installs:** a Scholar older than this change reads `agent`,
`agent_reviewed` (and any unknown source) as `human` and writes that
back on its next save. Reinstall every scholar installation (pipx,
other venvs) before anyone uses `--source agent`.
Who decided is shown everywhere decisions are counted (#163): the
LaTeX report (summary "Decided: <source>" rows, abstract sentence,
"(agent, unreviewed)" marks in the paper lists and overview table),
`llm synthesize` (both formats' summary), `sessions show` ("Decided
by:", marks after titles; JSON `source` per decision and
`decision_sources`), `llm status` (Agent rows) and the export's
confirmed/changed table (`machine_review_rows`, LLM and agent apart).
Labels come from `review.DECISION_SOURCE_LABELS` /
`decision_source_items` (decided papers only).

**Agent reasons (#249).** `ReviewDecision` has an agent trace,
`agent_reason`, `agent_by`, `agent_decided_at` (UTC ISO), named once in
`review.AGENT_AUDIT_FIELDS` (`agent_audit_of`; load, `decision_state`,
concurrent merge and `is_unscreened` use it; the append keeps the
decision whole; saved only when set, `agent_audit_data`) and
registered in `MACHINE_AUDIT_FIELDS`, so every later machine `decide`
clears it; `--keep-trace` keeps only the LLM fields and clears the
agent's. A human decide and `sessions relabel` keep it; `sessions
reset` clears it and keeps it in `resets[-1]["trace"]`. `decide
--source agent --reason TEXT [--by NAME]` gives every selected record
that reason, `--by` (None if not given, never guessed) and one
`utc_now_iso()` per run. `--reasons-file F` (lines
`ID<TAB>REASON[<TAB>CONFIDENCE]`; ID = session paper id, else a DOI
bare or `doi:`, `cli.decisions_named_by`, no `https://doi.org/`
links, as for `--doi`; blank/`#` lines skipped; an empty third column
= none; no tabs in a reason, a 4th column is refused naming each extra
column; not quoted, not CSV: quote marks are stored as written; read
as `utf-8-sig`, so a BOM is dropped; lines end only at `\n` (a `\r`
before it is dropped), so U+2028, NEL, form feed stay in the reason
and error line numbers match an editor) is the selection (exit 2 with `--doi`/`--paper-id` or
`--reason`); its confidence overrides `-c` per line, and with
`--keep-trace` and no `-c` every line needs one. Usage errors (exit 2,
before loading): `--reason`/`--reasons-file`/`--by` with `--source
llm` (the classifier's reason is `llm classify`'s), `--reason`/
(`--reason`/`--reasons-file` with `human` are accepted since #347 and
stored as `human_reason`, see "Human reason" in
session-corrections.md; `--by` alone is accepted for a human since
#257), `--by` alone for an agent, any bad file line (all named:
`cli.parse_reasons_file`), empty or > `review.MAX_AGENT_REASON_CHARS`
(2000, stripped, never truncated) reason. After loading: an unknown id
exits 1 (like `--doi`), one paper given two different reasons or
confidences exits 2, both unsaved. `--source agent` without a reason
warns on stderr and records the decision. Shown in `sessions show`
(a `reason (by): …` line, cut at `SHOW_REASON_CHARS` = 160; JSON:
the three fields, `null` when unset), the per-decision CSV (three
columns after the classifier's, before the human record's;
`paper_id` stays last) and the report (one English sentence after
the summary: since #349 `decision_reasons_sentence`, see "One trace"
below). An older Scholar loads such files
and drops the fields on its next save (checked with the installed
pre-#249 pipx build).

**Verdicts file (#347, cli.nw `sec:decide-verdicts-file`).** `decide
S --verdicts-file F [--source agent|human|llm] [--by N] [-c C]
[--sheet ...] [--batch ID] [--strict] [--strict-quotes] [--dry-run]
[--force] [--all-copies] [--keep-trace]`: lines as `sessions screen
--verdicts-file` reads them (`parse_verdicts_file`, `VERDICTS_LAYOUT`;
`ID<TAB>kept|discarded<TAB>TAGS<TAB>REASON[<TAB>CONFIDENCE]`, `# batch:`
lines). No second code path: the file is read into `reason_lines`
where a reasons file is read (a `VerdictLine` has every `ReasonLine`
field plus `status`, `tags`), selected by the same chunk (`trace_of`;
messages say "verdicts-file line N"; two lines clash when
`line_verdict` differs: every field but line, paper, batch), and the
recording loop takes status and tags per decision from its line
(`<<take the verdict for this decision>>`; `<<replace the tags of a
changed decision>>` reads `given_tags`). Usage errors (exit 2, before
loading): `--keep/--discard/--doi/--paper-id/--tag/--untag/--reason/
--reasons-file` beside it (all named), agent or llm without `--by`, a
bad line (discard without tag, two categories, bad verdict), an llm
line whose category does not fit (`verdicts_without_a_fitting_category`,
shared with `screen`), `--keep-trace` without `-c` and a line without
confidence. After loading: unknown id exit 1, clash exit 2, an agent's
or llm verdict on a record with no abstract and no lookup record exit
1 unless `--without-abstract` (#374, as for every selection, see
"Verdicts on records never looked up" in decision-checks.md); when
`batch_uses_categories(session.decisions, given)` (a stored decision OR
a line of the file holds a category, #403: before, stored only, so a
fresh session's first file went unchecked), every line of every
source, a human's included, is complete
(`verdicts_without_a_fitting_category`, shared with `sessions screen`):
a keep names exactly one fitting category ("no category" otherwise); a
discard names one, or no category and an exclusion criterion (a
`reason_tags` tag; "no category and no exclusion criterion" otherwise:
note tags only). Since #349 (author,
2026-11-27) a bearing record excluded under a rule is a discard with
its criterion and no category, by every source; before, every row
needed a category. Then the fit rule for every way (below, "One
procedure for a human").
Per source: agent as `--reasons-file` (agent_reason/by/time/batch);
human: `record_human_decision(via="decide", by=..., reason=row)`, the
reason optional (`human_verdicts_layout()`: empty or `-` is none), a
confidence dropped with one note; llm: `llm_model` =
`--by`, `llm_reason` = `truncate_reason(row)`, `llm_decided_at` = run
time, prompt version and truncation left None (the report's sentence
now says "for k of them the prompt was not recorded" for decisions with
a model and no version; `sessions show` shows no model for any
classifier decision, as before); since #349 each source stores the
row's batch (`agent_batch`, `human_batch` via `record_human_decision(
batch=)`, `llm_batch`) and the old "batch ids given here are not
stored" note is gone. With `--sheet`, `whole_sheet` makes a missing sheet row a
gap: "A verdicts file answers its whole sheet ..." instead of "Missing
rows are fine", counted in `unanswered` (shared with `screen`, which
sets `whole_sheet = False`) and refused by `--strict`; rows given twice
with the same verdict (`twice`, per paper) are listed and refused by
`--strict` with or without a sheet (reasons files unchanged). Summary
"Marked 6 kept, 4 discarded by agent N in session 'x'" (dry run "Would
mark ...; nothing written.").
**Confirming by a file row (#349, cli.nw `TestConfirmingByAFileRow`).**
A human's row on an unreviewed agent/llm decision goes through
`mark_as_reviewed` like a human `--keep/--discard`: same status →
source `agent_reviewed`/`llm_reviewed`, the machine's trace (reason,
by, time, `llm_confidence`, batch) kept, `is_example` False, human
record written (row reason as `human_reason` if given, row batch as
`human_batch`); other status → `is_example` True. Tags follow
`tags_after_decision`: the row's tags are appended, the old category
dropped only when the row names one (so a same-category row moves the
category behind the old themes: `[supports-claim, loops]` + row
`supports-claim,recursion` → `[loops, supports-claim, recursion]`).
Since #349 part B a row (or `--keep/--discard`) that changes the
category is a change (`is_example` True; it was a confirmation from
#347 until then), see below. Stated in the `--verdicts-file` help and
docstring.

**One trace (#349, review.nw `sec:decision-trace`).**
`review.decision_trace(d)` → `DecisionTrace(source, decider, machine,
confirmed, parts)` of `TracePart(kind, name, reason, at, confidence,
batch)` (kinds agent/llm/human; stored field names unchanged). Decider
by source alone (not status): `REVIEWED_BY_A_HUMAN` → human part,
unreviewed known → the machine part (`MACHINE_OF_SOURCE`), unknown
source → None; `machine` = the source's machine also when reviewed;
`llm_confidence` only on that machine's part (a human part never has a
confidence); `confirmed` = reviewed source, decided, `is_example`
False; `parts` = every kind with any field set plus decider/machine
(an earlier classifier call under an agent's `--keep-trace` is a part,
not the machine). `.reason` = decider's words, else (confirmed) the
machine's; `.batches` = distinct part batches. Used by
`verdict_screener`, `stored_batch_check`, `sessions reset --batch`
and the reason count. **Decided without a reason** (author's rule):
reason = `reason_tags(tags)` (not `AUDIT_CATEGORIES`, not a key of
`AUDIT_STRINGS["en"]["notes"]`) or words. `decision_reason_counts` →
per source (order of `decision_source_counts`, decided only)
`ReasonCount(decided, in_words, tags_only, neither)`. `sessions show`
line "Reasons of the decisions: human (13): 0 in words, 11 tags only, 2
without a reason; ..." (before the quote "Reasons:" line) and JSON
`decision_reasons` {source: {decided, in_words, tags_only,
without_reason}}; both left out (`shows_decision_reasons`) when no
decision has words and none lacks a reason (all tags only). Report:
`decision_reasons_sentence` ("Of the N decisions, a give a reason in
words, b give only tags (themes or motivations) and c were decided
without a reason (by source, in that order: human 0, 1 and 0 of 1;
..."); with no words anywhere it returns the old
`agent_reasons_sentence` (or ""), so such reports are unchanged.

**One procedure for a human (#349 part B, review.nw
`sec:decision-rules`, tui.nw `sec:tui-human-decision`).** The three
ways a human decides (verdicts-file row, one-record `decide`, TUI key)
call the same functions of review.nw: `decision_tags(tags,
status_changed, new_tags, removed_tags)` (= `tags_after_decision` +
the new tags each once; decide computes it before recording and stores
it, so checks see the stored tags); `unfitting_category(status, tags)`
(the last category, `audit_category`, not in `STATUS_CATEGORIES`;
None for pending or no category; `category_misfit`, which skipped a
session without stored categories, is gone since #403);
`category_misfit_message(category, status)` (one line: what
fits, then `BEARING_EXCLUSION_ADVICE`); `categories_held(tags)`,
`one_category_message(categories, named_by)` ("A paper holds one
category, but <named_by> a, b."; decide's pre-load `--tag` check passes
"--tag names", the TUI "the chosen tags name") and
`decision_refusal(status, tags, named_by=...)` (the message
or None: more than one category first, then the misfit, then the mark,
each in ANY session, so no session argument since #403;
used by decide's after-check and by the TUI's decide, confirm and `r`);
`changes_the_verdict(decision, status, tags)` (status or deciding
category differs). **Category rule:** a decision leaves at most one
category and that one fits; checked on the record AFTER the decision,
every source, no category never a misfit. `decide`: chunk `<<refuse a
decision whose category would not fit>>`, after the file's completeness check and
after the ids are looked up (needs the session), every selected record
(file rows and `--keep/--discard`), exit 2, "No changes saved.", plus
" A stored category stays unless --untag removes it." only when a
refused record holds a category stored before AND left by the decision
(a same-status decision without a category keeps a stored misfit, or a
stored pair of categories, and is refused; not in a fresh session, not
when a named category replaces the stored one; #403 fix round). The llm
pre-load check of a named `--tag`/row category stays. Before, a human's
or agent's one-record decide could store a bearing category on a
discard (pinned by `TestRelayedVerdictFitsItsDecision`, now refused).
Stored pairs are not rewritten; the audit table renders them as before.
**Stored misfit (one rule, both places):** deciding it again must leave
a fitting record (decide exit 2 until a fitting category or `--untag`;
a TUI key refused); `r` on one's own decision is not deciding again and
is allowed (changes only the reason); confirming an unreviewed machine
pair (C, `r`) is refused. A record with two categories: displayed as
stored, re-deciding must leave one, confirming refused.
**Changed category (D3):** `mark_as_reviewed(user_agrees=not
changes_the_verdict(...))` in decide and TUI; a decision without a
category keeps the stored one (confirmation if same status); removing
it (`--untag`, unticking it in a TUI dialog) is a change; the TUI's K
leaves a kept record's tags (`quick_keep_tags`; pending/discarded get
none), so K on an unreviewed machine keep is a confirmation with the
same stored fields as C (pinned; before, K cleared the tags and every
agreeing K counted as changed); other tags or the human's own reason with status and category
as stored stay a confirmation (the author was asked about the category
only). A change: `is_example` True, so `decision_trace(...).confirmed`
False, the machine's reason no longer stands for it (counts as tags
only without the human's words in `decision_reasons`), the report's
confirmed/changed counts follow. **TUI:** the eight handlers (K, T, d,
C on list and detail screen) call `PaperReviewApp.decide_as_human(d,
status, tags)` (None = refused: notification, timeout
`RULE_NOTICE_TIMEOUT` 15 s, nothing stored, detail screen stays; else
whether a decided record's status or category changed, machine's or
human's, which opens the prompt; a human's decision decided again with
the same status and category keeps `human_reason` unless
`decided_by_another`) or `confirm_as_human(d, reason=None)` (refused on
a stored misfit pair or two categories: it would become the human's;
otherwise exactly as before, pinned field by field). Key `r`
(both screens) → `ask_reason` → `ReasonModal`: the machine's reason
(trace machine part), the human's present one, `earlier_reasons`
(humans' `human_reason`, most used first, `REASON_CHOICES` = 5; Tab
then Enter picks), an input (Enter; empty or Escape leaves the reason).
Pending → "Decide first ..."; human/reviewed → `set_human_reason(d,
words)` (review.nw: only `human_reason` changes; who, when, via, batch,
source, tags, `is_example` as stored), refused with "Decided by <name>:
to give your own reason, decide it again (K, T or d)" when the TUI has
a reviewer and `human_by` is another name (`decided_by_another`);
unreviewed machine → `confirm_as_human(reason=)`, the modal saying
first "Giving a reason confirms the <machine>'s decision (<status>) as
yours."; hidden blind paper → refused like C (tested). Opens by itself after a human changes a decided record's
status or category (Escape dismisses). Detail screen (outside blind
review): "─── Decision ───", "Decided by: <source_label>[, confirmed|,
changed]", "Reason (<kind> [name]): <decision_trace(d).reason>"
(`decision_lines`); the blind review section reads its reason by
`decision_trace` too. **Still different for a human:** the TUI keeps
the stored source of an already reviewed decision when a human decides
it again (decide sets `human`); the TUI's tag dialogs replace the tags
whole, so a set with two categories is refused, without guessing which
was meant (decide drops the old one when a new one is given, #195); a
confidence is the machine's only; `sessions screen`'s
human verdicts are not held to the completeness rule (machines only),
only to the fit.
**Which way checks which half (#403, decided 2026-12-02).**
MISFIT (a category against its status) is refused in every session,
the first decision of a fresh one included, every source: decide by
ids with `--tag`, `--reasons-file`, `--verdicts-file` (with or without
`--sheet`) through `decision_refusal` (a file also through the
completeness check below when it applies); `sessions screen` (file or
ids, human included) through `verdicts_without_a_fitting_category(given,
complete=...)`; the TUI through `decision_refusal`. MISSING (keep
without a category; discard with neither a category nor a criterion)
is checked only where it was: decide `--verdicts-file` (every source)
and `sessions screen` (agent/llm), when `batch_uses_categories` (cli.nw:
stored decisions OR the batch's verdicts; screen's command-line verdict
is its own batch). NOT checked for decide by ids or `--reasons-file`
(would be a new rule nobody decided). Holes pinned before and changed on
purpose: `TestOneRecordCategoryRule.test_a_session_without_categories_is_bound`,
`TestDecideVerdictsFile.test_categories_must_fit` (plain session),
`TestSessionsScreen.test_machine_screenings_carry_a_fitting_category`
(human part), `TestHumanDecisionInTheTUI.test_a_session_without_categories_is_bound`,
`TestDecisionRules.test_a_fresh_session_is_bound`; new
`TestFirstBatchCategories` (cli.nw). The TUI's BLIND verdict
(`record_blind_verdict`) is checked too: `decision_refusal(status, tags,
named_by="the chosen tags name")`, fit only (no completeness, as a
human's screen); refused → error notice, nothing recorded, the paper
stays hidden, `done()` not called (`TestBlindReview.test_a_blind_misfit_is_refused`).
**Rule line after the problems** (`refused_category_rule(whose,
decisions, given, unfit)`, cli.nw, used by decide `--verdicts-file` and
`sessions screen`): every problem a misfit → `fitting_category_rule(whose,
named=True)` ("An agent's verdict that names a category names one that
fits its verdict: ..."), whatever the session stores; a missing category
among them and stored categories → "The session uses categories, so
...", none stored → `batch=True`, "This batch names a category, so
<whose> carries one ...". Misfits told apart by rerunning
`verdicts_without_a_fitting_category(given, complete=False)`, not by text.
Audit table: a discard with a criterion and no category is labelled by
its criterion (`audit_exclusion_criterion`), sorted with the other
rows (`AUDIT_ORDER_OTHER`) and counted per criterion in the caption.
**The mark `bears-on-claim` (#399, author 2026-12-02: a tag by
convention, no new field).** `BEARS_ON_CLAIM_TAG` in review.nw
(`sec:decision-rules`, "A discard that bears on the claim"): put
beside the criterion of a discard without a category to say the work
bears on the claim. `bears_tag_problem(status, tags)` refuses a tag
equal to the mark but for letter case (any status: "the mark is
written bears-on-claim, not X"), and the mark on a keep, beside a
category, beside a tag that says the work was not judged
(`AUDIT_RECORD_CRITERIA` no-abstract/insufficient-information or an
`AUDIT_VERSION_NOTES` note, anywhere among the tags: "...cannot go
beside X: the work was not judged, so it cannot be marked as
bearing"; otherwise the caption counted it as bearing while the tier
sample called it unjudged), or without a criterion (`reason_tags`,
which leaves the mark out, so the mark alone or with note tags is
refused); pending not checked. Checked: `decision_refusal` (last, every session,
categories or not; so decide's after-decision check and the TUI);
decide/screen `--keep/--discard --tag` before loading (exit 2,
"--tag: <problem>."), except that decide passes
`criterion_may_be_stored=True` (#395): a lone mark (or mark with note
tags) is left to the after-decision check, so `--discard -t
bears-on-claim` adds the mark to a stored discard holding a criterion
and is refused there ("<id>: ... not given as a tag") otherwise; where
the STORED status is not discarded, the command's own tags are checked
strictly, so a keep or pending record with a theme tag (`recursion`)
cannot become a discard with that tag as its criterion;
screen still refuses it early; every verdicts-file line by the layout check
`verdict_line_problems` (cli.nw `sec:decide-bears-on-claim`, exit 2,
"<file>: line N: <problem>", nothing saved). decide's after-decision
refusal ends "A stored category stays unless --untag removes it." only
when a refused record keeps a category it held before the decision
(a stored tag that is also among the tags after the decision). `BEARING_EXCLUSION_ADVICE`
(the category misfit's advice, also appended to cli's
`fitting_category_rule`) names the mark; so do the help of `decide`,
`screen` and both `--verdicts-file` options (pinned in
`TestBearsOnClaimMark`). A status change or a new
category drops it with the categories (`tags_after_status_change`);
`--untag bears-on-claim` as any tag. Not a reason or criterion:
`reason_tags`, `audit_exclusion_criterion` skip it; kept from the
classifier through `NOTE_TAGS` (not offered, not on example lines,
dropped from answers even with `--allow-new-tags`; prompt version
unchanged). Counted by `excluded_although_bearing` with the earlier
pairs: audit row/caption, `--bearing-only`, tier samples
(`discarded_bearing`) and `sessions show`
("Excluded although bearing on the claim: N", JSON
`excluded_although_bearing`, both only when N > 0, counting
decisions). The agreement's `bearing` question does NOT read the mark
(agreement.nw `sec:agreement-questions`): a criterion without it does
not say "does not bear" (older records, rules that settle the case),
so comparing marks would count two marks as agreement and drop or
miscount the mixed pairs, inflating the agreement. The report's lists of discarded papers by motivation
(`all_motivations`) still list the mark as a heading.

## Deciding a paper yourself: `sessions decide -i` and the glossary (#561)

**Agents: do not ask the user to decide a paper in the chat.** Give the
user `scholar sessions decide S --doi X -i` (several `--doi`/`--paper-id`
allowed; add `--grep ... [-e ...] [-E ...] [--in ...] [-C N]` when the
question is about the full text) to run in a terminal. Run by an agent
(no terminal) it exits 2 at once with "A human must run it", so it never
hangs. When you create a label (theme, motivation, criterion), define it:
`scholar sessions labels S define TAG "meaning"`, so the user sees what
you meant; `scholar sessions labels S --undefined` exits 1 while a label
in use has no meaning, `-f json` gives the vocabulary with meanings.

**Glossary** (review.nw `sec:label-meanings`): `ReviewSession.label_meanings`
(label → meaning). Built-in meanings for the four categories and the
record criteria `no-abstract`, `insufficient-information`, and the mark
`bears-on-claim` ("Mark: the paper bears on the claim, but the
exclusion criterion beside it keeps it out."; `label_fit`: a discard
without a category, beside a criterion that judges the work, per
`bears_tag_problem`; completed with the criteria) are in ONE
place, `review.BUILTIN_LABEL_MEANINGS` (never stored; a session's own
meaning overrides; `label_meaning(session, label)`). An empty meaning
is refused by `sessions labels`/the dialogue and dropped on load and
by `read_label_vocabulary`; `glossary_meaning` reads the glossary
first (no `or` fallback). An agent's or classifier's labels given to
`decide`/`screen` are checked against it (`labels_outside_glossary`,
#562, decision-checks.md "Glossary check"). The fit of a
category is not in its text: `label_fit(label)` words it from
`STATUS_CATEGORIES` ("Fits a kept or discarded paper."). Wherever a
built-in meaning is shown (`labels` listing, the `-i` glossary and
category list) it is marked "(built-in; define this review's own with
`scholar sessions labels S define TAG "..."`)", JSON `"builtin": true`;
`--undefined` still counts a built-in meaning as a meaning.
`label_uses(session)` counts decided decisions per kind: a category
anywhere; any other tag a theme on a keep, a motivation on a discard
(pending left out). Storage and merge: session-integrity.md.

**`sessions labels S`** (cli.nw `sec:sessions-labels`): listing by kind
(categories, themes, motivations, then "Defined, not in use"), each
`label (N): meaning fit (built-in; ...)` or "no meaning recorded";
`define LABEL MEANING`, `undefine LABEL` (positional words after S;
refused, exit 1, when the session has no own meaning; a built-in one
cannot be removed; reopens a model's proposal the meaning closed, see
below), `--from FILE` (`LABEL<TAB>MEANING`, blank/# lines
skipped, utf-8-sig; any bad line exit 2, nothing saved), one save per
run (`store_label_meanings`, shared with `-i`). A label holds no comma,
tab or line break (a verdicts file could not name it); a meaning is one
non-empty line. JSON: `{"session", "labels": {kind: [{label, uses,
meaning, meaning_from, builtin, fits}]}, "undefined": [...],
"proposals": [{label, kind, meaning, status, by, model, via,
prompt_version, at, paper_id}], "notes": [{id, about, text, by, model,
via, prompt_version, at, paper_id}]}`.

**Labels and notes models propose** (#583; review.nw
`sec:label-proposals`, cli.nw `sec:labels-proposals-answered`):
`ReviewSession.label_proposals` (label -> record, `status` "proposed"
or "rejected", `kind` theme or motivation) and `model_notes` (id `n-`
+ 12 hex -> record, `about` "paper" or "review"), written by the tools
`define_label`/`add_note` (llm-screening.md, "A model that reads one
paper with tools") and kept apart from `label_meanings`:
`label_meaning` never reads a proposal, so reports, glossary exports,
`decide -i`'s glossary, completion, the glossary check and
`--undefined` treat a proposed label as undefined. Paper notes from
models live here, not in notes.nw's `paper_notes.json` (global across
sessions and shown by the TUI in blind mode). Malformed entries are
dropped on load. **One proposal per label** (#601; review.nw
`sec:one-proposal-per-label`): `one_proposal_per_label` keeps one of
the records whose names casefold alike, a rejected one before an open
one, then the earliest `at` (none counts as latest), then the first
name in sorted order (so every process keeps the same); the other is
dropped, not marked. It runs at the end of the merge (two concurrent
runs proposing `agent-harm` and `AGENT-HARM`) and on every read
(`stored_proposals`, used by the load and by `read_model_writing`), so
a file written before #601 that holds both is read as one and saved as
one; folding the file's side of the save's merge too (same
`read_session_file`) keeps the dropped record from coming back once
the kept one is answered (a probe showed both halves are needed;
`test_two_runs_propose_one_label_in_two_cases`,
`test_an_answer_outweighs_an_open_case_variant`,
`test_a_file_holding_both_cases_is_read_as_one`,
`test_one_label_in_two_cases_is_answered_once`). `apply_writes` already
dropped a case variant of a stored proposal
(`test_a_label_proposed_meanwhile_in_another_case_is_not_proposed`).
A proposal whose label the glossary defines (any
case, built-ins too, `review.defined_label`) is not open
(`open_proposals`): a run that loaded the session before the author
defined the label can merge its proposal in, and the author's meaning
stands (not listed, not in the JSON, accept/reject refuse it: "The
glossary defines X already"). Closed is not settled (#594, kept on
purpose): nothing marks the proposal closed, so `undefine LABEL` opens
it again (listed, in the JSON, answerable), and the command prints "A
model's proposal of X is open again: MEANING (accept or reject it)."
for the open proposal whose label casefolds to the removed one (at
most one, see One proposal per label); a rejected one is not named
(`<<say which proposals the removals opened again>>`; marking it
rejected instead would refuse the name to later models for an answer
the author never gave; `test_undefine_opens_a_closed_proposal_again`,
`test_one_label_in_two_cases_is_answered_once`).
A plain `define` drops a proposal of the label at once, so only a
proposal merged in after the definition (or closed by a meaning set
otherwise) can reopen. `sessions labels S` lists open proposals ("Proposed by
models": `label (kind; model via command, reading PAPER): meaning`)
and notes ("Notes from models": `id (about the paper|review; ...):
text`) after the glossary; rejected ones only in the JSON. Answers:
`accept LABEL` (meaning into `label_meanings`, proposal dropped; any
case), `reject LABEL` (status rejected: models are then refused the
name), `define LABEL MEANING` (author's wording; drops a proposal of
the label, `store_label_meanings`), `dismiss NOTE_ID`; no open
proposal or no such note: exit 1, "No changes saved."; wrong word
count: exit 2; refused on a newer-format file.

**Label completion** (cli.nw `sec:label-completion`): `sessions labels
S accept|reject` completes the open proposals ("proposed: MEANING"),
`dismiss` the note ids (with the note's text), read from the file by
`review.read_model_writing` (no load, the rule of `open_proposals`);
otherwise Tab completes
labels from the session on the line, value plus meaning as help (zsh,
fish, PowerShell show it; bash values only), cut to 60 characters
(`COMPLETION_HELP_WIDTH`; Typer wraps help at 80 columns and fish would
take the tail as a choice), "(built-in)" marked; the help is rich
markup to Typer, so the cut meaning is `rich.markup.escape`d after the
cut ("Loops [/i]" made every Tab exit 1, "[rq1]" vanished). Elsewhere
meanings are printed as `Text` (`label_line`, the dialogue), never
parsed. Options: `sessions
decide --tag` and `sessions screen --tag` (only labels fitting
`--keep`/`--discard` when on the line: `STATUS_CATEGORIES`, themes for
keep, motivations, criteria and `bears-on-claim` for discard; glossary-only labels in
either), `--untag` and `llm classify --tag` (all), `llm classify
--exclude-tag` (no categories), `llm synthesize --themes` (themes),
`sessions labels S define|undefine` (undefine: own meanings only).
Read-only and offline: `read_label_vocabulary(path)` (review.nw) reads
statuses, tags and glossary from the JSON without building the session
(0.06 s vs 0.28 s on 5,000 decisions; a Tab press 0.5 s, 0.27 s of it
program start; `doc/eval/label-completion/`); any error gives no
choices. Click's resilient parse loses every parameter when the line
ends in an option awaiting its value, so `completion_params` re-reads
the shell's words via Typer's registered completion class and re-parses
the command without the open option.

**`sessions decide -i`** (cli.nw `sec:decide-interactive`,
`DecisionDialogue`): one path. Every answer is recorded by calling the
command's own function `sessions_decide(..., source="human",
paper_id=[id], tag=..., untag=..., reason=..., by=...)`, once per paper,
so every rule above applies unchanged; a refusal (non-zero
`typer.Exit`) prints decide's message and the paper is asked again
(`TestDecideInteractively.test_the_answer_is_stored_as_decide_stores_it`
compares the stored JSON of both ways). Saved after each paper; `q`
ends (exit 0), Ctrl-C or end of input exits 130 with the papers done
saved. Refused with `-i` (exit 2, all named): `--keep/--discard/--tag/
--untag/--reason/--reasons-file/--verdicts-file/-c/--keep-trace/
--batch/--sheet/--strict/--dry-run/--force/--without-abstract`,
`--source` other than human, empty `--by`; then no selection exit 1,
then no terminal exit 2 (seam `cli.stdin_is_terminal`), all before the
session loads. `--show-machine`, `--pdf`, `--model`,
`--without-decision` and the grep options without `-i` exit 2. Grep options are the shared aliases (`GrepGroupsOption` etc., now in
`<<constants>>` so decide's earlier signature can use them),
`read_grep_options` (fields default fulltext) and
`llm_review.grep_evidence` (→ `select_grep_passages`) with
`prompt_lines()`; no new search code. Flow: name asked once if no
`--by` (empty = none); session name, research context, glossary; per
paper ("Paper i of n"): title, authors, year, venue, DOI, id, abstract,
"PDF: cached|not cached; text: cached|none (reason)" (`cached_pdf_for`,
`cached_full_text`, no request), passages; a human/reviewed decision
shown ("Decided by a human: ...", with the human's OWN reason only:
`verdict_words` reads `decision_trace(...).decider`, since the trace's
`reason` gives a confirmed machine decision the machine's reason, which
leaked before the verdict), then the machine's record kept on it
(`machine_record_lines`: each non-human `TracePart` of `decision_trace`,
"The llm's call (m-1, confidence 0.9, batch b-1, at ...): a human
confirmed/changed its verdict" from `trace.confirmed` (= stored
`is_example`), or "kept from an earlier call" for a kept trace, "Its
reason: ..."; then "Screenings, the latest of each screener:" from
agreement's `screener_verdicts`, named by `screener_spec`, which shows
the snapshot of the machine's verdict before a change when one was
taken; only stored fields; `sessions show` has no text form of the
whole record to share, its text prints only `agent_reason_line` and
`human_reason_line`). The record comes with the paper under
`--show-machine`; blind, after the answer (`show_machine_record`,
`decided_by_hand` only), and with the paper again after an edit
(`revealed`); no screening is recorded for it. An unreviewed machine one only with
`--show-machine` (blind by default; a paper the human screened before
is shown with the machine's verdict). Verdict `k/d/s/q` (`o` opens the
PDF, `c` context, `g` glossary; the model with tools, #564 part B: `a`
asks a question, `+` goes on, `m` classifies, `--model` names it, else
llm's default; cli.nw "Asking the model"). One `PaperConversation` per
paper per run (`DecisionDialogue.conversations`), printed through
`tools_watcher`; a question is told the paper's stored decision as the
human may see it (`ask(..., machine_shown=self.machine_shown(d))`; the
method is also what `show_paper` asks: nothing of a hidden machine
verdict, a human decision without its machine record until that is
shown; screenings never; the rule is the module functions
`machine_hidden_from`/`machine_shown_to`, which `llm ask --by` applies
too; #582, llm-screening.md "A question about a
decided paper"), and not with `--without-decision`; with an Anthropic model every turn asks for the
prompt cache and the token lines name its share (#581, llm-screening.md
"Prompt cache"); each turn runs in a daemon thread (`during_turn`),
Ctrl-C there calls `stop()` (next tool calls cancelled, one short model
call, the dialogue goes on; a second Ctrl-C ends it, 130); the thread is
started inside the try so an early Ctrl-C is a stop. No key stops a
turn: reading a line would steal the next answer, a key press needs raw
mode. Allowed turns: `tool_turns_allowed(blind=not show_machine,
machine_decided=is_hidden(d), show_machine=..., pending=
classify_refusal(session, d) is None)`: under a hidden decision
questions only ("The model does not classify this paper here: its
machine decision is hidden"); a decided or held-back paper is not
classified either (the refusal's words, nothing sent). The first
question on a hidden paper before the blind verdict
(`tool_turn_ends_blindness`) asks "Asking the model ends the blind
screening of this paper; your verdict will be recorded as not blind.
Go on? [y/N]" (default n, nothing sent); the paper joins `unblinded`
only once a turn was sent (one model call made, even if the request
then failed: since the review of PR #574 a turn that failed after a
model call ends the blind screening too, the TUI's rule, tested; an
empty question, a turn failed at its first call or one stopped before
it was sent keeps it blind, tested); then the
verdict is confirmed as "Record your verdict?" and recorded with
`blind` False, no ground, `evidence = conversation.record() +
{"model": id}` (`consulted`); `leave` and the closing line count such
screenings apart. A question after the blind verdict (revealed) needs
no warning. `m` on a pending paper: `conversation.classify(
excluded_tags=hidden_labels(session), after_lookups=save)` (the
session's vocabulary and the classifier's defaults, none of `llm
classify`'s options; labels only the chosen papers' hidden decisions
hold are excluded, as `--exclude-tag` would), `save_llm_decisions`,
the paper added to `revealed` and asked again (`ask_verdict` returns
"again"), so the human's answer is a review (`mark_as_reviewed`), not
blind, no screening; a classification stopped (before the model was
asked, or after it, `classify` returning None instead of the JSON
error) says so and stores nothing. **Seen without a screening**
(`note_seen`): a question sent on a hidden paper (`how` "asked") and a
classification shown ("classified") are noted at once on the paper's
decisions as `seen_by` entries `{name, at, via: "decide-i", how}`
(review.nw `sec:seen-by`, `seen_record`, `seen_by_names`: entries since
the last reset; the review TUI notes the same two with `via: "tui"`,
tui.nw `sec:tui-model`, and its `blind_state` reads them, #565/#570), saved; a later run's `is_hidden` treats the decision
as revealed for that name (not in the run that noted it, `noted_seen`,
so that run still records the non-blind screening). Before, a skip
after either left nothing, and the next run hid the decision and took
the next verdict as blind. Without a name nothing is noted
(`seen_unnamed`): `leave` says "You consulted the model on this paper
without a name, which cannot be recorded ..." and the closing line
counts "N paper(s) skipped after you consulted the model without a
name". Blind mode hides the machine's verdict, tags and reason, not
that a machine decision exists ("its machine decision is hidden until
you give your verdict" is said; the user picks the papers, often
because an agent decided them; coordinator's ruling on #564). The
stop is cleared again in `during_turn` once the thread has ended
(`end_turn`), so a Ctrl-C after the turn's own clear does not stop
the next question. An answer with no text prints "No answer
(stopped)." / "No answer (cut short)." (`print_paper_answer`, also
`llm ask`). A model without tools (or unknown): a line, the dialogue
goes on. Tests:
`TestDecideAsksTheModel` (scripted model via the `llm_review.llm` seam;
stop via `_thread.interrupt_main` from the turn's thread; yes/no/after
the verdict for the blind warning). PDF (`open_paper_pdf`; `--pdf` opens
it as each paper is shown, once per paper, `o` on demand): cached first
(`cached_pdf_for` of DOI/pdf_url/url, then of the session's `oa_url`),
else "Fetching PDF..." and `pdf.fetch_pdf` (= `get_pdf`, error in one
line, so a `PDFRefusedError` is named with its import hint); failures
(no link or DOI, fetch error, viewer not started) are lines, the paper
is still decided; a DOI download record with `other_version` is said
("another version ... (via SOURCE: URL)"). Viewer: `pdf.open_pdf` in a
daemon thread, joined for `DecisionDialogue.viewer_wait` (2 s), then
"Opening ..." and the dialogue goes on (xdg-open returned in 0.05 s on
GNOME/xdg-utils 1.2.1 with a viewer still running, and in generic mode;
another system's handler might block). Tests stub `scholar.pdf.get_pdf`
and `scholar.pdf.open_pdf`. Category asked only when
`uses_categories(session.decisions)`: only `STATUS_CATEGORIES` that fit
(a misfit typed by name gets `category_misfit_message`), a discard also
offered the record criteria or Enter for none (then a motivation is
required). Tags: themes (keep) / motivations (discard) with meaning and
count; numbers, labels, `n` or an unknown label = new label whose
meaning is required (checked with `label_meaning_problem`) and stored
(`store_label_meanings`) BEFORE decide is called (a refused call or
Ctrl-C leaves no label without its meaning). Reason (optional).

Blind review (fix round 1 of PR #563, follows the TUI's rule): a
decision is hidden (`DecisionDialogue.is_hidden`) when it is decided,
unreviewed agent/LLM, no `--show-machine`, and no counted human
screening under the `--by` name (`counted_screenings`, the TUI's
`reviewer_screening` test). Hidden decisions of the chosen papers are
left out of every label count and list (`label_counts` via
`label_uses_of`; `label_listing(..., uses=)` for the glossary at the
start and on `g`; `ask_tags`), so a label only the hidden decision
holds is never named before the verdict; nor is it listed as
"Defined, not in use" when the glossary defines it (`hidden_labels` →
`label_listing(..., withheld=)`; round 2 of PR #563); `ask_tags` offers
only counted labels. Without a name (`by` None) no screening counts as
the user's (another unnamed human's would have revealed the verdict);
a reveal in this run is remembered in `revealed`, which `is_hidden`
reads, so an edit after it does not hide again. After the reason, the
blind answer is shown and confirmed ("Record your blind verdict? [y]es
/ [e]dit", `confirm_blind`; `e` asks again, still blind, so a slip is
never recorded), then recorded as a screening BEFORE the reveal
(`record_blind`: `decision_refusal` check, then `record_screening(d,
new_screening(kind="human", name=by, status, tags, reason,
blind=True, blind_basis="decide-i", via="decide-i",
sample_id=sample_holding))`, saved with the answer's new meanings via
`store_label_meanings`), so `sessions agreement` counts it
and an `e`dit cannot erase it; then the machine's verdict is printed.
A skip/quit after that (`leave`) says "Your blind verdict stays
recorded as a screening; the decision is left as it was." and the
closing line adds "N blind screening(s) recorded without a decision
(skipped after the reveal)."
Carried tags (`decision_tags(old, changed, answer)` minus the answer's):
for a hidden decision ALL are dropped by default, category included,
whatever the status ("Tags of the agent's decision, which you did not
see (dropped unless you keep them)", "Keep which?", numbers keep);
otherwise (seen: `--show-machine`, a human decision, a pending one)
only the other kind is dropped by default when the status changes,
Enter = default, `-` keeps all, numbers drop. Passed as `--untag`.
Summary: stored tags and, for a machine decision, "You agree with it."
/ "You change it." (`changes_the_verdict` on the tags as stored, what
`mark_as_reviewed` records). A human's decision changed (with the
`--untag`ged tags, so a dropped category counts) asks "Change it?
[y/N]". The record's `human_decided_via` is `decide-i` (new in
`HUMAN_DECISION_CHANNELS`), set by the dialogue through the context
variable `cli.HUMAN_CHANNEL` around its `sessions_decide` call (no
option can claim it). `--strict-quotes` is passed on only with a
reason. Copies of the paper decided apart (`same_id_pairs`) without
`--all-copies`: named, "rerun with --all-copies", paper skipped. A
paper folded/renamed meanwhile: said and skipped (`find`). Options
count as given unless None/False/empty (`option_given`: `-c 0`, `-C 0`
count). Parity tests (`_parity`) compare the dialogue's stored
decision with decide's but for `human_decided_via` and the screenings.
Phase 2 (meanings in the classifier prompt) and phase 3 (TUI) are not
done.
