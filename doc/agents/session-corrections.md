# Correcting a session's record

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Correcting a session's record

**Correcting a source** (#216): `scholar sessions relabel S --from SRC
[--from ...|a,b] --to agent|llm (--doi D ...|--paper-id ID ...|--all)
[--dry-run] [--note TEXT] [--by TEXT]` changes the source of decided
papers whose stored source is a `--from` value (pending papers never),
via `review.relabel_source`: status, tags, `found_by`, provider stay; no
`clear_machine_audit`. **What was said goes along** (#1019, #1020, review.nw
`sec:relabel-words`): name, reason, time, batch and confidence belong to the
decision, not to the source. `move_words` takes those given with the standing
verdict (`words_given(d, giver_of(d.source))`; the field names per giver are
`WORDS_OF`) to the new source's fields, a person's too; a person and a machine
of one name stay two screeners. Under a person's decision the machine's fields
are an earlier call's: cleared, except a classifier's under an agent's decision
(as `--keep-trace`; its number goes to `classifier_confidence`). But a
confidence alone under a plain `human` was given with the decision (an agent's,
from before `--source`; all 934 relabelled decisions of 14 real sessions) and
goes along (`confidence_given`). The call
itself is in `resets` (#764); a call from before #764 is only in the relabel
record, named by `calls_without_verdict`, and `sessions show` says so
(`calls_only_in_relabels`, `cli.lost_call_mark`). `correct_what_it_replaced`
turns the history record "a human reviewed it" into a plain replaced verdict
(old values under `first_recorded`), and the person's own screening of that
review goes to the relabel record (`screenings`), when exactly one fits by
name, time and verdict (`marks_of_the_review`); two alike, none with a time,
or one without a label that the decision got since (#1032) stay, and so does a
snapshot that alone has the call's verdict. The command
says how many stay and why (`screenings_left`), lists the names that go along,
and counts the reasons that go to a model, which `sessions show` does not
print; all with `--dry-run` too. A window of an older scholar that was open
since before the relabel and saves last can bring the screening back.
A relabel of a relabelled decision starts from `first_given`: the decision as
it was before the relabels that, made again (`fields_under`), give the fields
there are now. So a detour over the wrong machine is the direct relabel, and
back at the first source the fields are as they were; words changed in between
count from then on.
**Relabelled by an older version** (`sec:older-relabels`): such a relabel
record has no `before`, and the words are still under the old source. Never
migrated: readers ask `as_relabelled(d)`, which gives a copy read as the
relabel was meant, but only while the file shows that no decision came after
it (`older_relabels`): the fields of the machine that the old source names
still hold words, no later time or history record, and under an agent a
number equal to the noted `llm_confidence` with none in
`classifier_confidence` (a later `--keep-trace` leaves the classifier's words).
In every doubtful case it is read as stored, so an old `human` -> machine
relabel stays unnamed: a later decision without a name left no trace, and got
the first one's reason, which `sessions reset` then stored. Read a machine's
words through it (or `decision_trace`, `verdict_screener`, `reset_record`,
which do), not from the fields.
`is_example` ("a human changed the machine's verdict") is cleared and
its old value stored in the record: left set, it counted as a training
example (`llm status`, `example_papers`, TUI filter), sorted first
under `--include-llm-examples`, and made a later unchanged human
confirmation read as "changed" (`machine_review_rows`, CSV).
`mark_as_reviewed` now sets `is_example = not user_agrees`, so no
stale flag survives a confirmation.
Targets are `review.RELABEL_TARGETS` (the `is_unreviewed` members):
`human`, `llm_reviewed`, `agent_reviewed` claim a human's confirmation
and exit 2 (a human confirms in the TUI or with `decide --source
human`). An LLM call an agent (not a human) confirmed becomes `agent`,
not `agent_reviewed` (that means agent proposed, human confirmed); its
LLM trace stays as provenance, and the report's LLM screening
sentence still counts it (`llm_review.first_made_by_llm`: an LLM
source, `llm_model` set, or a relabel record from `llm_reviewed`; one from
`llm` says that no classifier decided). Usage
errors exit 2 before loading (`--to` in `--from`, neither or both of
`--all` and selectors, an unknown `--from` no decision holds); an
unmatched selector exits 1 unsaved; a selected paper that is pending
or has another source is named and skipped. A selector takes every
decision of the paper. Prints `from -> to: N` counts; `--dry-run`
writes nothing (no copy). Otherwise `keep_copy_before_run(session,
"pre-relabel")`, one `_utcnow()` time for all records, `save_session`.
Each decision records `ReviewDecision.relabelled`
(`[{"from", "to", "at", "note", "by", "is_example"}]`, plus `before` (every
machine field that changed, by its old name), `human` (the review's record),
`calls_without_verdict`, `screenings`, `screenings_kind`, and
`llm_confidence` from an LLM source to `agent`, #579; `by` only as
given, never guessed; `add_relabel` once each, kept sorted by `at`,
ties in insertion order): saved
only when non-empty, old files load `[]`, kept by the append copy,
united by `merge_concurrent_changes` (after `mine =
decision_state(...)` is taken, since the list is part of
`decision_state`: otherwise the union would read as a local change and
a stale process would keep its old source). Shown by `sessions show`
(`cli.relabel_mark` on the last record: "(relabelled from human)", or
"(relabelled from llm to agent, now llm)" when the source differs from
its `to`; JSON `relabelled` when set) and the CSV column
`source_relabelled` (`from->to time [by NAME]; ...`, before
`paper_id`).
A Scholar from before this loads such files but drops the list on its
next save (checked under 528d933).
A verdict that another process gives at the same time stands, and the
correction goes to the replaced verdict in `resets` (#1014,
session-integrity.md).
**A label taken off without a decision** (#919, review.nw
`sec:label-taken-off`, cli.nw `sec:labels-proposals-answered`):
`scholar sessions labels S reject LABEL --untag [--by NAME]`, `drop LABEL
--untag`, also for a label rejected or dropped before. Two steps: the
answer (as without `--untag`), then `take_label_off(session, label, at,
because=, by=)` under `locked_session`, with a copy `pre-untag`. Only the
tag goes; status, source, reason, confidence, times, `human_*` stay, so no
count of reviews changes (`test_no_review_and_no_count_changes`). Trace per
decision: `labels_removed` = `[{"label", "at", "because":
"rejected"|"dropped", "by"?}]`: stored when any, united by merge and fold,
NOT in `decision_state` (the tags are, so a process that had the session open
takes the untagged file; one that decided the paper itself keeps its verdict
and its other tags in either save order, the record stays; a label that
verdict rests on stays too, with a WARNING: `carry_labels`, #1000). Shown by
`sessions show` ("(X taken off DATE by NAME)", JSON `labels_removed`), not in the CSV. Left alone and listed
(`label_is_needed`): a discard with no exclusion label left by the declared
kinds (also when it had none before), a keep losing its only inclusion label,
and a decision whose deciding category it is (`changes_the_verdict`); the
advice after the list goes by the reason. Screenings keep the label, as what
one person said then; `review_screening_of` does not compare it.
Pending papers lose it. A scholar from before drops the record on its save,
not the untagging. `sessions decide --untag` stays a decision.
**A label renamed, merged or split** (#823, review.nw `sec:label-changes`
and `sec:change-label`, cli.nw `sec:labels-renamed`): `scholar sessions
labels S rename OLD NEW`, `merge OLD NEW`, `split OLD NEW --doi|--paper-id|
--ids FILE`, each `[--by NAME] [--dry-run]`; copy `pre-labels` before.
The papers of a split go through `decisions_chosen` (a DOI of two papers is
refused, exit 2) and `read_paper_ids` (`--ids`, as `llm classify`).
`change_label(session, what, old, new, at=, by=, decisions=, undoes=)` is
the one function. Changed: the tags of every decision (pending too, in
place), `label_meanings`, `label_kinds`, `synthesis_sections`, an open or
rejected proposal of OLD (a merge closes it). Kept as said: screenings,
snapshots, `resets`, notes, reasons, kept copies. Only told, with the
command that edits it: research context, other labels' meanings. The
verdict is not touched (status, source, `human_*`, times), so agreement
and conflicts give the same numbers
(`test_agreement_is_the_same_after_a_label_changed`); the two comparisons
that ask "did this decision change since" read the record
(`labels_removed`: `{"label", "to", "at", "because": "renamed"|"merged"|
"split"|"unmerged", "by"?, "both"?, "beside"?}`: `both` when the paper
had NEW too, `beside` when OLD stays on it), through `labels_as_changed`. The session's list is
`label_changes`: `[{"what", "from", "to", "at", "by"?, "meaning"?, "kind"?,
"undoes"?}]`, where `meaning` and `kind` are OLD's. Refused: NEW in use
(rename: says the merge command), Scholar's own labels, a category on
either side, two kinds, a merge that would make a stored verdict read
otherwise (`read_otherwise_if_merged`), a split to a label without a
meaning, a merge or split into a dropped default. A split into a FORMER name
(`former_label`: renamed or merged away) takes the name back into use with its
old meaning and OLD's kind, and says so ("loops is in use again: MEANING");
from then on the name means itself (`names_of_now`), while a version that
lacks the rename still goes through it first. A split names the other copies
of the work that keep OLD (`copies_left_with`). Way back of a merge: `split NEW OLD --as-before`
(`merge_to_undo`, `papers_of_merge`): the papers the merge changed that
still have NEW; refused when OLD is in use again; after a merge on no paper it
gives back meaning and kind alone. **When is a change "since"** (`labels_as_changed`):
later than the verdict, or earlier and not contradicted by the decision's own
labels, since a TUI that was open decides without having heard of it
(`test_a_label_changed_elsewhere_keeps_the_review_s_screening`); so the merge
also keeps the place of a label that was replaced (`carry_labels`). `sessions
show` lists two changes of a paper, of more the last "and N earlier"; the
report leaves out a rename that led back. Not done: the TUI, a
tool for models, `~Y OLD` in the limit.
**`scholar sessions reset S (--doi D|--paper-id ID|--source SRC|--all)
[--dry-run] [--note TEXT] [--by NAME] [--all-copies] [--redo]`** (#248, cli.nw
`sec:sessions-reset`, review.nw `sec:reset-decision`) sets decided
papers back to pending so a flawed screen can be redone in place
(`llm classify` takes pending papers only) without re-running the
searches. `--redo` (#665) declares that the criterion changed: each
reset record gets `"redo": true` and agreement leaves out what was
stored before it (screenings-agreement.md, "Declared redo"); never
inferred from `--note`. A rescreen (#793, `sessions rescreen --mark`, review-sessions.md "The
rescreen") resets with `--redo` semantics and adds `"rescreen":
[reasons]` to each reset record (`reset_decision(..., marks=)`).
**`scholar sessions mark-redo S (--by NAME
| --at TIME | both) [--dry-run]`** (cli.nw `sec:sessions-reset`,
"Marking a reset already made") marks resets already made: selects
reset records by `by` (exact, both sides stripped) and `at` (as a time, so `Z` =
`+00:00`), both narrowing, at least one (else exit 2; `--at` not a
time exit 2); no exact range (`--before`) on purpose: one reset run
gives one time to all its records. Prints "Would mark/Marked N
reset(s) ... as redos (K already marked):" and per (by, at) counts;
no match at all exit 1; `--dry-run` writes nothing; else
`keep_copy_before_run(session, "pre-mark-redo")` (tested: the `.bak.gz`
equals the file before) and `save_session`.
`review.mark_redo(decision, by, at, include_replaced=False)` changes
only the marker, skips marked ones and the records of a replaced
verdict (`is_replaced`: note `REPLACED_NOTE`, written by a machine
`sessions decide` over another screener's call under the deciding
coordinator's `by`, #682; marking it would leave the first screener's
verdict out by `before_redo`); the CLI's `--include-replaced` marks
them too, the run lists them as "(replaced verdicts)" and otherwise
prints "Left alone: N record(s) of a verdict that another screener's
sessions decide replaced ..." (dry run too; test
`TestSessionsReset.test_mark_redo_leaves_a_replaced_verdict_alone`);
returns the count; clears nothing (a separate command, not
a reset option, because reset selects decisions and clears them).
`review.reset_decision(decision, at, note, by, redo=False, by_the_decider=False)`: status →
pending, tags → [] but a chain's labels (`snowball-cites`, `snowball-refs`:
they say how the paper came and are no part of a verdict; `clear_verdict`, so
undo and redo keep them too), `llm_confidence` → None, `clear_machine_audit`, `clear_human_record` (#739),
`is_example` → False, source → `human` (the default of an undecided
paper; a pending `llm` would still get "(LLM, unreviewed)" from
`unreviewed_mark`); paper, provider, `found_by`, `same_id_copies`,
`relabelled`, records, rounds, samples, context untouched. Only
unreviewed sources (`agent`, `llm`, unknown stored values) can be
reset, and with `by_the_decider` a human's decision whose `human_by`
is `by` (#739); `ValueError` otherwise. History in `ReviewDecision.resets`
(`[{"at", "status", "tags", "source", "llm_confidence", "is_example",
"trace", "note", "by"}]`; `trace` = the non-None fields of
`MACHINE_AUDIT_FIELDS` read at call time, so newly registered audit
fields are kept, omitted when empty; `add_reset` once each, sorted by
`at`; the record is built by `reset_record`, which a machine
`sessions decide` over another screener's unreviewed decision also
uses to keep the replaced verdict without a reset, #682 (a kept
call's `classifier_confidence` is in `trace`, #579), note
`REPLACED_NOTE`, see screenings-agreement.md), persisted exactly like
`relabelled` (saved when non-empty, old
files `[]`, append copy, merge union after `mine`, in
`decision_state`); checked: bc8ec8c loads such a file (as pending) and
drops the list on save. A reset paper is not `is_unscreened`, so
reconcile never folds it away. CLI: `--source` is repeatable/comma
list, alone it selects every decision with that source, with
`--doi/--paper-id/--all` it narrows; one form required, `--all` with
explicit selectors refused (exit 2), unknown `--source` nobody holds
exit 2; unmatched `--doi/--paper-id` exit 1 unsaved; a `--source`
that matches nothing is not an error (a second run finds 0). Excluded
and pending papers selected by id are named and skipped. Any selected
`human`/`llm_reviewed`/`agent_reviewed` decision refuses the batch
(exit 2, unsaved, first `RESET_REFUSAL_NAMES` = 20 named, the rest
counted by source; no `--force`, leave them out with `--source`).
Exception (#739, maintainer 2026-12-13): `--batch ID --by NAME` resets
the batch's human/reviewed decisions whose `human_batch` is ID and
whose `human_by` is NAME (`decided_by_the_human`, both stripped, as
mark-redo matches `by`; `reset_decision(..., by_the_decider=True)`,
which also clears the human record, kept under `"human"` in the reset
record). A confirmation of a machine's call from ID made outside the
batch is not the human's batch: refused, named ", by NAME, outside the
batch" (the rule's sentence says so too; without the suffix the line
contradicted the rule, PR #745 review). Every other human decision
still refuses the whole run, named with ", by NAME" / ", without a
name" (unnamed: nobody can say whose, #726; ", outside the batch"
added when its `human_batch` is not ID) plus the rule's sentence.
Without `--by` or `--batch` nothing changed. The verdict taken back
is out of agreement: `taken_back(reset)` (not `is_replaced`, `by` ==
the kept `human_by`; no mark stored) makes `withdrawn_verdict` true
for it (`taken_back_verdict`: kind human, that name, its
`human_decided_at`), and a by_human record it made no longer opens a
double screen (`opening_marks`). Tests: review `TestResetDecision`
(`test_the_decider_takes_a_decision_back`, `..._only_the_named_...`,
`test_a_verdict_taken_back_is_no_screen`,
`test_only_the_verdict_taken_back_is_withdrawn`: the decider's earlier
verdict, which opened the double screen, and another human's of the
same second stay counted; pins the time and name checks), cli
`TestResetByBatch`
(`test_the_decider_takes_back_a_human_batch` with `--dry-run`,
`test_another_person_or_no_name_is_refused`,
`test_a_confirmation_of_a_machines_batch_is_not_the_humans`), tui
`test_the_batch_is_stored_once`.
Copies decided apart (`same_id_pairs`) need `--all-copies`. Prints
`status by source: N`; `--dry-run` writes nothing (refusals still
apply); else `keep_copy_before_run(session, "pre-reset")`, one
`_utcnow()` time, `save_session`. Shown by `sessions show`
("(reset from discarded by llm)", `cli.reset_mark`; for a replaced
verdict's record "(replaced a discarded decision by llm)"; the relabel mark
is hidden on a still-pending reset paper and when the last relabel is
older than the last reset or corrected a verdict in the history
(`relabelled_at` of its record), `relabel_after_reset`; JSON `resets`) and
the CSV column `reset_from` (`status by source time [by NAME]; ...`,
after the agent-trace and human-record columns, before
`abstract_from`). Effects: audit table and
report show pending; a sampled decision reset at or after the draw
is gone from the sample (see "Samples" in llm-screening.md: `reset_since_draw`);
`first_made_by_llm` is False for any pending
paper; after a full reset the classifier vocabulary (tags of decided
papers) is empty, so pass `llm classify --tag`.
**Human review record (#257, review.nw `sec:human-review-record`).**
`human` is the dataclass default and needed no evidence, so scripts
writing through the API gave >1000 decisions a human source nobody
gave. `ReviewDecision` now has `human_decided_at` (UTC ISO),
`human_decided_via` (`tui` | `decide`, `HUMAN_DECISION_CHANNELS`) and
`human_by` (as given, never guessed), named once in
`review.HUMAN_AUDIT_FIELDS` (`human_record_of`; load, save only when
set via `human_record_data`, `decision_state`, concurrent merge,
`is_unscreened`; the append keeps the decision whole). NOT in
`MACHINE_AUDIT_FIELDS` (so not cleared by `clear_machine_audit`, not
in a reset's `trace`). Set only by `review.record_human_decision(d,
via, by=None, at=None)` (raises unless decided with a source in
`REVIEWED_BY_A_HUMAN` = human/llm_reviewed/agent_reviewed; `at`
defaults to `_utcnow`), called by the TUI's keep/themes/discard/confirm
in both screens, all through `PaperReviewApp.decide_as_human` /
`confirm_as_human` since #349 part B (after `mark_as_reviewed`;
`by=app.reviewer`, set by
`sessions resume --by` or the blind-mode name dialog, else None) and by `sessions decide`
with a human source (`--source human` or the terminal default; one
`utc_now_iso()` per run; `--by NAME` now accepted with human). The
API (`ReviewDecision(source=HUMAN)`, `mark_as_reviewed` alone) sets
nothing. A machine `decide` (with `--force` over a human/reviewed
decision) calls `clear_human_record`, after `replaced_verdict` has
kept the human's verdict with the set fields under `"human"` in a
`REPLACED_NOTE` reset record (#718, see screenings-agreement.md);
`relabel_source` moves the record's name, reason, batch and time to the new
source's fields (above), clears the human
record and keeps the set fields as `"human"` in its relabel record (key absent
without a record); a reset takes unreviewed decisions, which have
none, and since #739 a human's batch taken back by its decider, whose
record it clears and keeps under `"human"`; a later human decision overwrites it (time included), and
since #726 the overwritten record is kept under `"human"` in a
`REPLACED_NOTE` record marked `by_human` when the later human is
another screener (screenings-agreement.md, "Several human
verdicts"); a mistaken one is taken out of the comparison with
`sessions withdraw-decision NAME --by B` (`withdraw_human_decision`,
the `withdrawn` mark; `--at`, `--doi`, `--paper-id` narrow it), which
keeps the history and says where B's decision still stands. Counted by
`human_record_counts(decisions)` (decided papers with
`human_decided_at` per `REVIEWED_BY_A_HUMAN` source) and
`decision_source_rows(decisions, always_note=False)` → `(label, count,
note)`, note "(k with a record of the review)" on those sources' rows
with a count, when `always_note` or any such decision lacks a record
(`records_missing`; `source_row_text(count, note)`); since #635 the
note also counts a source's proposals ("N proposed by the model in a
conversation with the reviewer", always, joined with "; "). `sessions show` "Decided by:" always
notes (`human: 1200 (0 with a record of the review)`), JSON adds the
three fields per decision (`null` when unset) and `review_records`
(counts by stored value); the report's "Decided:" rows, its abstract
sentence (`decision_sources_sentence`) and `llm synthesize`'s summary
note only when a record is missing, so a fully recorded session reads
as before; with the note they also give `REVIEW_RECORD_EXPLANATION`
once (`review_record_sentence`: after the report's summary, in its
abstract, after both synthesis summaries; no version or date in it).
The CSV adds `human_decided_at, human_decided_via,
human_by` after `agent_decided_at`. The audit table and its caption
are deliberately unchanged: they neither count nor mention the
records (tested byte-identical). Copies are compared by
`copy_verdict` (`decision_verdict`, i.e. `decision_state` without
`HUMAN_AUDIT_FIELDS`; LLM/agent fields stay in, but not the time of a
verdict without reason and name, nor such a time in the history's traces,
#1008) in `_fold_direction`,
`same_id_pairs` and `_decided_pairs` (alike/conflicting), so two copies
a human decided alike at two moments still fold, are no alike pair and need no
`--all-copies`; a fold keeps the newer record (`newer_human_record`:
by `human_decided_at`, a record beats none; the fold also carries both copies' `abstract_set` records). `decision_state` (merge,
baseline, `pair_with_file`, `apply_tombstones`) keeps the record: those
compare one decision with itself across file versions. Wording: "without a record of the
review", never "not human" (old decisions have none). The default
source stays `human` (an undecided paper's). Checked 2026-11-20: the
pipx build of 4ba7a23 loads such a file and drops the fields on save.
**Human reason (#347, review.nw `sec:human-reason`).** 4th field
`human_reason`, the last of `HUMAN_AUDIT_FIELDS`, so every rule above
applies (saved only when set; in `decision_state`, so a concurrent
change is merged; not in `decision_verdict`, so copies decided alike
with two reasons still fold and the fold keeps the newer record's
reason; cleared by `clear_human_record`; kept in a relabel record's
`"human"`; CSV column `human_reason` right after `human_by`; `show -f
json` per decision, `null` when unset). Set by
`record_human_decision(..., reason=None)` and, for words added to a
decision that is already a human's, by `set_human_reason(decision,
reason)` (changes nothing else of the record; a blank `reason` keeps
the stored words through `human_reason_to_record` and changes
nothing, since #846's last round), both through
`checked_human_reason` (stripped, blank -> None, over
`MAX_AGENT_REASON_CHARS` -> ValueError before anything is written).
**Reason of a decision decided again (#846, review.nw
`sec:reason-decided-again`).** One rule, `human_reason_to_record(
decision, status, tags, reason, by=, same_person=)`, read before the
decision changes, called by the TUI's `decide_as_human` (a batch's
reason is the reason given) and by `record_verdicts` (`sessions decide`
and `decide -i`): a reason given (not blank; a lone `-` too, stored as
`-`) wins; none given (None or blank) keeps the
stored `human_reason` only when the decision is already a human's
(`decided_by_hand`), the verdict is unchanged (`changes_the_verdict`:
same status and category, tags read folded) and the decider is not
another human (`decided_by_another_human(decision, by, same_person)`:
another name, or a name over none unless `same_person`; the TUI's
`decided_by_another` calls it); otherwise None. Until #846 the two
commands cleared the reason (decide -i's prompt started empty) while the
TUI kept it; the TUI's rule was taken. `decide -i` says what Enter
keeps, from the same rule (`kept_reasons` in tui.nw, "The reason Enter
keeps"): the prompt reads "Reason, one line (Enter keeps: WORDS; -
replaces it with -):", with conditions in a fixed order, each named once over
all copies (`KeptReason`, `kept_conditions`):
", if you keep the stored category" when the answer leaves a stored
category carried and dropping it in the checklist that follows would
change the verdict (the prompt must come before that checklist, which
names hidden decisions' tags that a blind verdict, reason included,
is recorded before), and ", if the decision without a name was yours"
while that question is open (asked after the summary). Copies keeping
different words: "Enter keeps each copy's own reason; - replaces them
with -", and one summary line per copy with its provider. The summary,
after the checklist, shows "Reason (kept): WORDS" (a given reason, `-`
included, as "Reason: ..."); otherwise "(Enter for none)". A model's
proposal prefills the prompt and names nothing as kept: it is stored
only for a pending paper with no copy decided by hand
(`classify_refusal`), so there are no human's words.
**A blank reason and a dash (maintainer, 2026-12-21: "Let an empty
reason keep the old one. And a "-" replaces it."; then: ""-" clears it
by overwriting it with "-".").** A blank reason is none given and keeps
the words by the rule; a lone `-` is a reason given, stored literally
as `-` (not None), replacing them. The same on every path:
`sessions decide --source human --reason` (blank or `-`; a human's
`--reason` is read by `read_human_reason` (the same rule without the
column-shift check, so `--reason 42` is a reason), an agent's still by
`checked_agent_reason`, which refuses both), a human's verdicts-file
REASON (`read_human_reason_column`: empty -> None, `-` -> `-`; until
this change it read `-` as None, so `-` kept the words), decide -i's
prompt (Enter keeps, `-` stored; already so at e7fc9ea) and the TUI's
`r` (Enter or Escape leave it, and `set_human_reason` itself keeps the
words on a blank; `-` stored;
already so; `ReasonModal` shows "Your reason now: WORDS (Enter keeps
it; - replaces it with -)"). The `-`-as-none mapping was only in
`read_human_reason_column` (human verdicts files); agents',
classifiers' and `sessions screen`'s files read reasons with
`read_reason_column` (`VERDICTS_LAYOUT`), which refuses `-`, so no
agent or model reason depended on it. Tested per entry point: tui.nw
`test_a_blank_reason_keeps_and_a_dash_replaces` (`tui-r`, `decide`,
`verdicts-file`, `reasons-file`, `decide-i`). A human's
`--reasons-file` reads its REASON column with the same reader
(`human_reasons_layout()`): the column must be there, after the tab
(`ID` alone is still refused), but may be empty, which keeps the
words; `-` stores `-`. A line names its paper by its id, so an empty
column cannot shift the pairing. Agents' reasons files keep
`REASONS_LAYOUT` (`checked_agent_reason`); cli.nw
`test_a_machines_row_needs_a_reason` checks that an agent's or a
classifier's verdicts file and `sessions screen`'s refuse an empty,
blank or `-` REASON (exit 2, nothing saved). Before
#846 three paths cleared the words, each recording the decision anew
without a reason: `sessions decide` without `--reason`, a verdicts-file
line whose REASON was empty or `-`, and Enter at `decide -i`'s reason
prompt; the TUI's `r` never did. The TUI passes a reason
since #349 part B: key `r` and the prompt that opens after a human
changes a decided record's status or category (`ReasonModal`, see
review-sessions.md "One procedure for a human").
`sessions decide --source human` takes `--reason`, `--reasons-file`
and a verdicts file's REASON (in all three: empty keeps, `-`
is stored as the reason, as above); a
confidence in a human's file is read, then dropped with one note
counting the lines. A human's confirmation of an unreviewed machine
call keeps the machine's trace: without a reason `human_reason` stays
None, with one both are stored. `reason_quote_checks` reads it as kind
`human` (`REASON_FIELDS`), so the decide quote check, `--strict-quotes`,
`sessions show`'s "Reasons:" line and marks and the JSON
`reason_quotes` (now with a `human` key) count it; the report's
sentence reads only the machine kinds (unchanged). `sessions show`
prints "reason (human, NAME): ..." under the agent's line
(`human_reason_line`). Report and audit table unchanged. **Batch and
fold (#349).** 5th field `human_batch` (see decision-checks.md "Batch
ids"). A fold keeps the newer record whole; when it has no reason and
the other copy's record has one, `warn_about_a_dropped_reason` logs one
WARNING "<old id>: the reason the human gave on this copy was not kept;
it was folded with <id>, whose newer record of the review has no
reason. The reason was: <text>" (the tombstone is an id map, so the
text goes into the warning; `sessions reconcile` prints it, also on
`--dry-run`; tested with the real command). The build of
main 18eda86 loads only its three fields by name
(`dec_data.get(name)`), so it ignores the field and drops it on save
(read, not run).
**`scholar sessions set-abstract S (--paper-id ID | --doi D) --file F
--from TEXT [--by NAME] [--replace] [--all-copies] [--dry-run]`**, or `--abstracts-file
F` (lines `ID<TAB>FROM<TAB>ABSTRACT`, split at the first two tabs, so
tabs inside the abstract become spaces; fewer than three columns
refused; the `--reasons-file` conventions: `utf-8-sig`, lines end at
`\n`, blank/`#` skipped, ID = paper id, decision id or DOI bare/`doi:`;
an id of two titles is refused, see "The name of a paper whose id another
has" in `versions-copies-renames.md`;
`cli.parse_abstracts_file`, every bad line named, exit 2 before
loading) (#258, cli.nw `sec:sessions-set-abstract`, review.nw
`sec:set-abstract`) stores an abstract found by hand. `--file -` reads
stdin (a BOM is dropped, as `utf-8-sig` drops it from a file); `--from`
is required. `review.set_abstract(decisions, text, origin, at, by,
replace)` cleans the text (`clean_abstract_text` = `clean_metadata_text`
+ white space collapsed; empty → exit 2; above `LONG_ABSTRACT_CHARS` =
10,000 only a stderr warning), sets `paper.abstract` on every decision
holding the paper (one registry `Paper`) and records on each decision
`ReviewDecision.abstract_set` = `[{"at", "from", "by", "chars", "text",
"previous"}]` (`text` = the stored text, kept so that a replaced hand
text survives somewhere; `previous` only when an abstract was replaced;
`by` None unless given). A paper with an abstract is refused (exit 2,
each named, unsaved) unless `--replace`; an unmatched selector exits 1
unsaved; two batch lines giving one paper different texts/origins exit
2. A possible or foldable copy (`cli.possible_twins` over
`possible_copies` / `foldable_copies`, both directions) gets a stderr
note naming it and `sessions reconcile`, plus a second note when the
paper has no DOI and the copy is a DOI record with an abstract (a fold
keeps that one); the abstract is still set. `--dry-run` writes
nothing; else `keep_copy_before_run(session, "pre-set-abstract")`, one
`_utcnow()` time, `save_session`. The record is on the decision, not
on `Paper` (no new paper-merge rule): saved only when non-empty, old
files `[]`, kept by the append copy (stored abstract wins via
`stored_paper_with`), united in `merge_concurrent_changes`, but **not**
in `decision_state` (it changes no decision: in the state, a
`set-abstract` save would put a stale pending decision back over a
decision another process saved meanwhile; tested). An older Scholar
(checked with the pipx build, which has no `abstract_set`, on a file
whose records hold `text`) keeps the abstract and drops the list on
its next save. Not part of `is_unscreened` either, so a pending copy
with a hand abstract still folds; the fold (`reconcile_copies` and
`apply_tombstones`) always carries a copy's records, texts included,
to the survivor (`abstract_records_after_fold`), with a WARNING when
the survivor kept its own abstract. The abstract itself follows the
#206 paper merge, plus two rules in `<<settle the abstract against the
file's hand records>>` (records apart, `mine_new`/`their_new`, taken
before the union): the file holds a hand record we lack whose `text`
is the file's abstract and we added none → the file's abstract wins
over ours (a stale enrichment never erases a hand text); we added a
hand record and the file's abstract (not None) differs from the loaded
one and ours → our text stays, and our newest record gets the file's
abstract as `previous` (what `--replace` would have kept). Both races
tested in real subprocesses, both save orders (`TestHandAbstractRaces`).
`enrich` never replaces a hand abstract (`needs_enrichment`,
`merge_with` keep stored values; tested), but a **preprint adoption**
takes the preprint's own abstract (`preprint._adopt`).
`hand_abstract_replaced(d)` (last record's `text` != the paper's
abstract; a record without `text` compared by `chars`) then makes
`sessions show` add ", since replaced" and the report not count it. The
DOI-less hash id does not move (title and author only; tested). Shown
by `sessions show` ("(abstract added by hand, from <from>)",
`cli.abstract_mark`; JSON `abstract_set` when set, the records whole,
`text` included: it is the record, and hand abstracts are few), the
report (`hand_abstracts_sentence`, one English sentence counting
papers, nothing when zero) and the CSV column `abstract_from` (`from
time [by NAME]; ...`, no text, `review.abstract_from_cell`, after
`reset_from`, before `paper_id`). The audit table is unchanged.
**`scholar sessions retire-search S (--query Q [-p P] [--filters-like
T] | --record ID ... | --all-failed-outright) [--undo] [--dry-run]
[--note T] [--by N]`** (#275, cli.nw `sec:sessions-retire-search`)
marks search records retired (record and links stay). `--record`
takes the ids `sessions show` prints ("  [3fa9c1e] s2: q", escaped
for Rich; JSON `id`), each a unique prefix of at least 4 characters
(`RECORD_ID_MIN_PREFIX`; shorter exit 2, ambiguous exit 2 naming the
records, unknown exit 1, all checked before exiting; the functions
`exit_on_short_record_ids`, `records_by_ids`,
`print_record_id_problems` are shared with `sessions explain-miss
--record`, #392); `--query` is
exact and never matches a merged record (`q | q`), a match with
different filters keys exits 2 naming them unless `--filters-like`
(substring of the flags as `show` prints them, limit included) or
`--record`; same filters on several providers are retired together;
`--provider`/`--filters-like` need `--query` (exit 2); unmatched
`--query` exits 1 unsaved; a blank `--note` exits 2;
`--all-failed-outright` (`failed_outright`) matching nothing is not
an error. Already retired (or, with `--undo`, current) records are
named and left alone. `--undo` refuses `--note`/`--by` (exit 2).
Otherwise like reset: `open_session_argument`, `--dry-run` writes
nothing, `keep_copy_before_run(session, "pre-retire-search")`, one
`_utcnow()` per run. `sessions show` heading "Queries by provider: N
current, M retired" (only when any is retired), line suffix
"(retired <date>: note)", JSON `retired` when set.

**`scholar sessions retry S [-p P]... [--incomplete] [--zeros]
[--doubtful-zeros] [--stopped-short] [--record ID]... [--dry-run]`**
(#376, cli.nw `sec:sessions-retry`) runs again the current searches
that `failed_outright` (failed without a paper, or skipped for a spent
quota; retired ones never), with `--incomplete` also those with papers
and an error, with `--zeros` (#453) also those that answered with no
paper (`answered_zero`: `hits == 0` and no error); `-p` takes providers or groups (`expand_provider_names`,
which logs a WARNING for an unknown name, as `search -p` does). An
empty selection prints `nothing_to_retry_line`: with `-p` and failures
of other providers "K current searches of the session failed, none on
P; nothing to run again." ("1 current search ..., not on P"), an
unknown name added as "(X is not a registered provider or group)".
Each is run by calling the `search` command function itself
(`run_search_again`: stored query, `provider=[p]`, `-f json`, `-n
session.name`, filters and limit from `search_options_of`; stdout
caught with `redirect_stdout`, its JSON is the run's outcome), so
appending, cache, limiters, outcome and refusals are `search -n`'s; no
refactoring of `search`. Not run, with a "not run again: reason" line,
all decided BEFORE `search` is called (`search -n` saves the session
whenever it is called with a registered provider, even when it ran
nothing, and sets the session's query to the record's; tests check the
file's bytes): merged records (`is_merged`), a query without words (#956,
from before `search` refused one; the line names `sessions retire-search`),
ranked providers, a
provider not registered (`get_provider` None), a record without a limit
(legacy or built outside Scholar: unknown, and `search` without
`--limit` fetches everything; remedy: run its line by hand with a
limit, retire the record), filters whose `filters_key` does not
survive the round trip through the options, a provider whose limiter
says no (`check_available`: reason and reset time; asked right before
each run), a session without a name or not in its own file
(`retry_session_problem`); after the call, a refusal of `search`
(`typer.Exit` != 0, `ClickException`) and an empty JSON (kept as a
guard). Outcome per record on stdout (`_record_line: 12` / `failed
again (reason)` / the `skipped: ...` reason; "; the record stays ..."
when the run did not replace it, told by `after != before`, since
`searched_at` has second resolution), last line
(`retry_summary_line`) "K of N searches now have a result; M failed
again." plus " S kept the record it had/they had." when S > 0, plus
" J could not be run again." when J > 0. A kept incomplete record
after a failed re-run is `RETRY_FAILED_PART`: under "failed again",
which then reads "M failed again (P kept part of a result)" (#395). A
`skipped:` answer (the quota spent by another process after the
check) is `RETRY_SKIPPED`, counted under "could not be run again"
(#395; before: "failed again"). A smaller answer
replaces the record like any later run (#396, review.nw
`sec:short-rerun`); its line is the new record's label with the linked
count after the run (`search_outcome_label(after, linked)`: "1,
incomplete (throttled); 5 papers of this session are linked to this
search"), and `--dry-run` lists each record's label with the linked
count too. A re-run that answered but did not replace the record (the
same second, where the count decides) is `RETRY_KEPT`: "the re-run
returned N, incomplete (r)[, fewer than the M papers linked to this
search]; the record stays <label>", the clause only when true (M from
`linked_paper_counts` of the session as loaded, once per retry). A `SessionNotSaved` from
`search` (lock held) stops the loop: `print_session_not_saved` on
stderr, the record's line "the search ran but the session could not
be saved; its result is only in <kept file>" (or "its result was not
kept"), the summary line plus " Stopped at a refused save: R not
run.", exit 1 (130 when the wait was interrupted). Exit codes (run):
0 otherwise, also when searches fail again; 1 for a session not found,
an unreadable file or a refused save; 2 for an ambiguous argument
(`open_session_argument(strict=True)`). `search -n`'s "Saved session"
line is collected while `cli.SEARCH_SAVES_SAID_LATER` (a ContextVar,
unset for a typed search) holds a list; retry sets it around its loop
and prints the last line once on stderr at the end, but none after a
refused save (the collected lines are dropped there, #395). The searches' logged warnings stay per run.
`--dry-run`: per record `[id] <stored outcome>` and the `prov
found-via` line (`_search_command`, no `-n`), "would not be run:
reason", nothing requested or written; it works for a session retry
cannot write. The warning (`unretried_failures_warning(session)` ->
line or None; `warn_of_unretried_failures` prints it yellow on
stderr) states only the count and the remedies: "K of the N current
searches of this session failed and have no result: scholar sessions
retry ARG runs them again, scholar sessions retire-search retires
them." (singular "has", "it"; "1 of the 1 current search"); when
`retry_session_problem(session)` is set the first remedy is "scholar
sessions retry ARG --dry-run prints their search lines to run by
hand". K = current `failed_outright`, N = current records, ARG =
`shlex.quote(session_argument(session))`. Called on one line each from
`sessions export -f screen-sheet`, `llm classify` (every mode, right
after the session is opened) and `sessions decide` with a source other
than human. A merged record counts as failed in the warning but is
never retried: retire it.

An answer that an older scholar cut (`stopped_short`, search-records.md; #430)
is selected by none of these, not by `--incomplete` either: a user may have
completed it with split searches, and the unsplit one brings its whole answer
beside theirs. A retry, its dry run and an empty selection list such searches
last (`cut_searches_note`) with that warning. `--stopped-short` adds them and
asks first (`confirmed`: no by default, no at end of input, so a script names
them); `--record ID` (alone, exit 2 with another selection) runs exactly the
named current searches, whatever is wrong with them, a zero included, and
refuses one that answered in full (exit 2). Both run a cut answer past the
cache, which still holds it.

`--zeros` runs each selected zero inside `providers.refreshing_cache()`
(`run_search_again(..., refresh=True)`), so the service is asked past
the cache and the record gets `from_cache` false and a new
`searched_at`; failures run in the same retry still read the cache. A
cell with hits is never selected, nor a zero of a ranked provider or
a merged record (never run anyway). The last line, also the one after
a refused save, then ends with
`zeros_tally`: " Zero-hit searches: S stayed zero, F now have hits."
("has" for 1), counted from the re-runs' answers (outcome answered or
kept); a zero whose re-run failed counts under "failed again". The
empty-selection line says "failed or found nothing" with `--zeros`.
The dry run's label and `sessions show`'s hits carry
`marked_outcome_label` (cli.nw): `zero_hits_mark` (review.nw) appends
"(from cache, 2026-12-04)" / "(from cache, fetch date unknown)" to a zero
without error (not merged; the reason of one that was not cached is in the
label already, `answer_note`); for a
fresh zero of a registered daily-quota provider `zero_quota_doubt`
asks `limiter.quota_doubt(fetched_at or searched_at)` and the mark is
"(quota refused that day: <reason>)" (the issue's case: zero at 14:05,
refusal at 15:05);
`sessions show -f json` adds `not_cached` when set.

`--doubtful-zeros` (#921, review.nw `sec:unproven-zeros`) selects of the
zeros only those `unproven_zero(record)` names, and runs and counts them
as `--zeros` does: hits 0, no error, no total, no `not_cached`, with
`searched_at` (dates were stored just after totals, so a record without
it has no total by right), not from an undated cache entry, of arXiv, S2
or Scopus (`UNPROVEN_ZERO_PROVIDERS`). They may be searches that failed
before #921; it cannot be told. arXiv with a year filter, which never stored a
total, is among them in words of its own. `search_outcome_label` puts it
in the label, "0? (no total was recorded: Scopus may not have
answered)", so `sessions show`, the report's table, `retry` and
`explain-miss` say it; show adds one line naming the option, its JSON
`doubtful_zero`; the audit caption counts "0 hits without proof of an
answer for n of m queries" (`search_unproven`, tally index 7 of
`audit_search_shortfalls`). DBLP's zeros are marked by another
rule (#94): every one whose `order` is not `date`, with or without a
total or a date, is of its old search, which had no hit in 417 searches
("DBLP's search refused programs then" from 2026-09 on, else "from
DBLP's old search, which cannot be vouched for"); the retry asks the
SPARQL service, says that this is another question
(`dblp_asked_anew_line`), and may end as "failed (not sent: ...)".
Not findable: old false zeros of HAL
(and arXiv's unreadable answers), whose record says total 0, and those of
IEEE and WoS, whose TRUE zeros had no total either until 54d00c5
(2026-12-05: the loop left on an empty page before reading it). For them
`--zeros`; in the cache, `scholar cache clear --provider hal`.
OpenAlex had no way to such a zero. With `--zeros` or
`--doubtful-zeros` the last line begins "K of N searches were answered"
instead of "now have a result".

**Taking back one's own decision** (#642; review.nw `sec:undo-decision`,
tui.nw `sec:tui-undo` and `sec:decide-undo`, cli.nw `sec:sessions-undo`).
`undo_decision(decision, before, at, by, note, screens)` is the one function:
it puts the whole earlier state back (status, tags, reason, source, machine
audit fields, human record, example mark) and appends a reset record with note
`UNDONE_NOTE`, `by`, `why` (the person's note), `screens` (ids of the
screenings the decision recorded) and `call_too` (a model's call stored by the
same act, a recorded proposal). An older scholar reads it as a reset. Nothing
is erased, and readers skip what was taken back:
`records_taken_back` (the undo's record and those the act made of what it
replaced), `standing_screenings`, `record_verdicts`; `as_it_stands` is the
decision with both left out. `judged_papers` and the stored batches of
`check-batches` read `standing_screenings` too. What a person has seen stays
seen
(`counted_screenings(d, taken_back=True)` in `screenings_ending_the_hiding`).

- **The state from before comes from one function**, `state_before(decision,
  held=None)`, for `u` (which gives its memory, `held`) and for `sessions undo`:
  first what the act's own record in the history holds, then `held`, else
  pending. The history comes first because the memory may be old: somebody may
  decide the paper while it is on the person's screen, and the merge keeps
  that verdict as one the answer went over. A record that `held` has already is
  another act's of the same second. A recorded proposal's own call never stood:
  pending. `call_too` is for a reviewed call only, never a person's verdict.
  When the history has nothing, `u` still gives back what it remembers (a
  decision of the same person that they changed), and the command cannot.
- An undo leaves the session's `cite_keys` as they are: the paper keeps its key
  while it is pending and has the same one when it is kept again
  (`test_the_paper_keeps_its_citation_key`, both ways).
- A verdict given later than the decision but saved before it is in the history
  and does not stand after the undo; `standing_words` then says whose it is
  (`history_keeps_verdict_of`), not what, and nothing on a hidden paper.
- TUI, `u`: `one_act(decisions)` wraps every place that records a person's
  decision (`decide_as_human`, `confirm_as_human`, `apply_batch`,
  `record_proposal`, `edit_proposal`, decide -i's `record_now` and
  `record_proposal_answer`); the outermost wins, and it finds what was decided
  by comparing states, so a batch, a work's copies or a proposal is one act. A
  new way to decide must be wrapped too. `take_back` refuses an act on a paper
  that somebody changed since (the act is then forgotten, and the notice names
  the paper of the act that the next `u` takes back, unless that is a blind
  verdict or there is none) or that blind review hides
  (kept). On a paper's screen `u` leaves the screen only when something was
  taken back. A recorded proposal is not open again: the notice says that it is
  in
  the history. A blind verdict of `sessions resume` is not taken back: the
  person has seen the machine's verdict, and no command takes it back either
  (`withdraw-decision` selects replaced human verdicts only).
- decide -i loads the session again before the undo and saves after it. The
  blind verdict recorded in the same visit goes with its answer
  (`screens_at_visit`); one of an earlier visit stays. The closing line says
  "Your answer (kept) was taken back.", or, when an earlier answer of the run
  stands again, that one and "Your later answer (kept) was taken back."; the
  paper then counts as decided (`earlier_answer`). Papers are called what they
  were called when they were asked about, since another process may have renamed
  one. The answer on the last paper ends the
  run, so that one is for the command.
- (`screener.name` is the default of `--by` where the decision has
  somebody's name, #821: review-sessions.md, "The person's name".)
- `scholar sessions undo S --doi D|--paper-id ID [--by NAME] [--note TEXT]
  [--dry-run]`: exactly one paper, only the decider's own decision, only at a
  terminal (exit 2; agents and models have no such tool), y/N, copy `pre-undo`.
  Copies decided at the same time are one act; where a DOI names copies of
  which the person decided some, the refusal names those. The state before is
  read from
  the history (`state_before`); where it was not kept, the y/N question says
  "No earlier state of the decision is kept, so the paper becomes pending."
  (not that nothing is kept: a reset verdict or a screening may be). Labels'
  meanings and kinds given with the decision stay in both.
- Save's merge: an undo saved beside a process that still holds the decision
  stands (`undone_since`, weight `RESET`); another person's verdict on the
  paper stands over the undo, even an older one (session-integrity.md).

Together these let scripted/agent-driven systematic reviews produce the same
session record and `sessions export` audit trail as TUI reviews.
