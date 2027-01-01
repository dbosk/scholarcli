# Second screeners, agreement and how documents state them

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

### Screenings: a second screener's verdicts (#253, part A)

`ReviewDecision.screenings` (review.nw `sec:screenings`, declared after
`abstract_set`) holds other screeners' verdicts beside the decision,
which stays the outcome; nothing reads the list to decide kept/cited.
Each record has every key of `review.SCREENING_KEYS` (`id` uuid4 hex,
`origin` screen|decision, `kind` llm|agent|human, `name`,
`confirmed_from`, `confirmed_name`, `status` kept|discarded, `tags`,
`confidence`, `reason` whole, `at`, `recorded_at`, `prompt_version`,
`abstract_truncated` (only screenings from before #857), `blind`, `blind_basis` prompt|tui|decide-i|declared,
`sample_id`, `batch` (#292), `via`), plus `confirmed` (#654, below)
and `evidence` only when set
(`SCREENING_KEYS_SAVED_WHEN_SET`; a `llm classify --grep
--second-screen` verdict's text search record, as `llm_evidence`, #549;
since #580 a second screen reads with tools by default: its evidence
is the conversation's record, `kind: tools`, each paper's screening
recorded and saved as it is answered, `blind_basis` still `prompt`
since neither the prompt nor `label_examples` shows the paper's own
records (llm-screening.md, "Tools by default");
`_screening_record` accepts it and omits it when None), built by
`new_screening` (validates) or `decision_snapshot`. `record_screening(decision, record)` first adds a
snapshot of a *decided* paper's current verdict (`origin: "decision"`,
`via: "snapshot"`, `decision_snapshot`) unless a counted snapshot
(`counted_screenings`) has the same `_snapshot_key` (status, tags,
kind, name, confirmed_*, at); pending papers get none. (PR #681's
first fix, `overridden_verdict`/`first_screen_snapshots`/
`is_later_override`/`OVERRIDE_MARK`, was replaced by the design below.)
**Every verdict a record has had (#665, maintainer's decision
2026-12-11: "compare all three ... the human takes precedence"; review.nw
"Every verdict a record has had").** `record_verdicts(decision)` (read,
never stored) lists, oldest first: each reset's cleared verdict
(`reset_verdict` = status/tags + `verdict_screener` of
`cleared_decision`, a stand-in `ReviewDecision` rebuilt from the
reset's status/tags/source/`llm_confidence`/trace, trace keys filtered
to `MACHINE_AUDIT_FIELDS`; channel `via: "reset"`, `recorded_at` = the
reset's `at`), every valid stored screening *including those recorded
before a reset* (no longer set aside for agreement), and the decision
itself when decided (`via: "decision"`). Order `verdict_order`: time =
`at` else `recorded_at` (`as_time`, naive = UTC), none last; ties
`VERDICT_TIE_ORDER` reset < snapshot < screen < decision (a decision in
the second of its reset is later; a snapshot before its screening). A
decision verdict held twice (same `_snapshot_key`: decision and its
snapshot, or snapshot and the reset that cleared it) is listed once,
the first; a listed snapshot without `confirmed` (stored before #654)
takes the decision's `confirmed` when the decision is its copy (on a
copy, `<<let the verdict listed say what its copy [[record]] says>>`).
No reset is classified as an override or a change of mind:
screeners are kind+name, latest verdict each (agreement.nw).
**Declared redo (#665 option B, maintainer 2026-12-11: "declared redo
is left out").** A redo = the criterion changed, so a verdict made
before it measures another standard; Scholar never guesses it from a
reset's note or author. Declared with `sessions reset --redo` (reset
record gets `"redo": true`, `REDO_MARK`, written only when true) or
afterwards with `sessions mark-redo` (below). `record_verdicts` drops
everything stored at or before the decision's latest declared redo,
before the dedupe of verdicts held twice (re-review S3: a timeless
decision made again with the same verdict has the cleared one's key)
(`last_redo`, `before_redo`: the cleared verdicts of that and earlier
resets, and snapshots/screenings with `recorded_at` <= the redo; same
second = before); they stay in `resets`/`screenings`. So
`counted_verdicts`, `informed_decision` (its screenings list comes from
`record_verdicts`), the pairs, `screened_twice` and the sheet's
`--undecided-by`/the screen refusal (`verdict_by`) all ignore them.
`redo_left_out(decision)` counts them; `ScreeningOverview.redone` sums
it. Deviation from the literal instruction (only the verdict the redo
cleared): earlier resets' verdicts and screenings before the redo are
dropped too, as made to the same earlier standard (reported to the
coordinator). `reset_key` = the reset record without the marker:
`add_reset` unites a marked and an unmarked copy as one reset, kept
marked; `ConcurrentHistory.of` compares resets by `reset_key`, so a
concurrent save of the unmarked version is no new reset (would set
aside screenings).
`verdict_by(decision, name, *, kind, screenings=True)` (`kind` required, so
that no caller forgets it): any verdict
of `record_verdicts` by that screener (`same_screener`: kind and name, the
first two of `screener_identity`; a person and an agent of one name are two,
#1019). Asked by the sheet's `--undecided-by` (its `--undecided-as`, or the
one kind that `kinds_named` finds for the name), `sessions screen`'s refusal (its `--as`; the refusal says "as a person|an agent|a
model"), an MCP agent's checks (kind agent),
and since #683 by the TUI's `made_by_reviewer` (`screenings=False`,
kind human) and `llm classify --second-screen`'s same-model check
(`screenings=False, kind="llm"`), which before read only the decision
as it stands (`verdict_screener`) and missed a first screener's
verdict cleared by an override. "Human takes precedence" = the decision
(review status, report, audit table) is the human's when a human
made/confirmed/changed it; nothing here writes a decision. A human's
review of a machine call (TUI s/T/d/C/`;`/`r`/`e`, `decide --source
human`, `decide -i`) wrote the human's status/tags over the call
(`mark_as_reviewed`) until #764; now it keeps both (see "A human's
review of a machine's call (#764)" below). Sessions reviewed before
#764 still lack the call: nothing can give it back (no migration). A
machine `decide` replacing another screener's unreviewed
decision without a reset keeps the earlier verdict as a reset since
#682 (review.nw "A machine decision over another's": `reset_record`,
`replaced_verdict` before the change, `keep_replaced_verdict` after it
when kind+name differ; note `REPLACED_NOTE`, `by` the new decider; a
screener's own re-decide keeps nothing; a `--force` over a human's
decision (source human/llm_reviewed/agent_reviewed) kept nothing until
#718 and now keeps the human's verdict the same way, plus the cleared
human record under `"human"` (set fields only, as relabel stores it;
`reset_record` adds it, so `sessions reset` records, which only take
unreviewed decisions, are unchanged); `cleared_decision` restores
those fields (filtered to `HUMAN_AUDIT_FIELDS`) and `is_example`, so
`reset_verdict` names it kind human, `human_by`, `human_decided_at`,
`confirmed_from`/`confirmed_name`/`confirmed` (False when the human
changed the call); a snapshot of the same verdict dedupes with it;
agreement pairs it only on a record with screenings
(`ScreeningOverview.of`), and a coordinator who forces *after* a
screening is an informed decision, left out, so then the human pairs
only with the screeners; the conflict with the machine stays
unresolved (`conflict_resolved` needs a human decision); `decide`
prints per paper, unwrapped (`soft_wrap`), "ID: replaced NAME's
decision (SOURCE); their verdict and review record stay in the
paper's history." (or "a human's decision (SOURCE, no name
recorded)", "(SOURCE, no review record); the verdict stays"; dry run
"would replace ... would stay"; `cli.replaced_human_line`), for the
records the run added (compared with the records before the run,
`resets_before`, not by time: one-second resolution re-announced an
earlier run's replacement, PR #725's review), plus, when the audit
read the human's decision as kept (`cli.audit_place` = `audit_reason`'s
order and `audit_keep_reading` == kept, no `--cited-from`, before and
after; a kept row as adjacent/off topic has order 3/4, #773), "The
audit table no longer counts it as kept by the review[, and
--bearing-only leaves it out (old order <= AUDIT_ORDER_BEARING < new
order)][; with
--cited-from it is still cited if the main prose cites it (a keep
only)]." (`no_longer_kept_note`; "cited" until #773; since #782 a
machine's keep is kept too, so the line comes only for a discard or a
keep of only notes; test
`test_the_line_says_what_the_audit_no_longer_counts` checks the
exported `-f table --bearing-only`); samples (PR #725's review MUST 1):
the earliest record since a sample's draw that keeps a human's review
made at/after the draw (`llm_review.drawn_review_kept`: `is_replaced`,
source in `REVIEWED_BY_A_HUMAN`, `human.human_decided_at` >= drawn_at)
is the review of the drawn call, counted reviewed (changed when its
status differs from the drawn one) by `sample_reports`, kept in the
agreement band (`drawn_decision_gone` false), by `sample_holding` and
the second screen's sample selection; `sampled_for_review` still uses
`reset_since_draw` (no re-queue); before, the force dropped the
reviewer's change from the estimate (census 4, changed 1 -> "changed
0 (0.0%)"); test `TestLLMSampleReportAfterAForce`,
`TestDrawnDecisionReplaced`; review.nw "A machine decision forced over a
human's" lists what show, audit, prov, mark-redo and samples see;
tests `TestReplacedHumanVerdict`,
`TestSessionsScreen.test_a_forced_decision_keeps_the_humans_verdict`,
`test_force_over_a_machine_call_is_as_without_it`,
`TestDecideKeepsTheHumanRecord.test_a_forced_machine_decision_moves_it_to_the_history`;
kept rather than refused: refusing loses the verdict under `--force`
and breaks scripts; `sessions decide` prints "N decision(s) keep the
verdict of the other screener they replace ..." on stderr; test
`TestSessionsScreen.test_an_override_without_a_reset_keeps_the_call`;
the record ends no sight and no reviewer screening (only a redo does,
above); it takes the paper out of a sample drawn before it
(`drawn_decision_gone`), as a reset does, counted also as
`replaced_since_draw` (a subset of `reset_since_draw` in
`SampleReport`/`StratifiedReport`, `SampleBand`,
`SecondScreenSelection`; JSON `replaced_since_draw` in `llm sample
--report` and `sessions agreement --sample` bands; text "N sampled
decisions were replaced by another screener's decision after the
draw", `gone_since_draw_text`; agreement/second-screen lines "N reset
to pending and M replaced by another screener's decision since the
draw", `cli.gone_since_draw_phrase`; unchanged when M = 0); `mark-redo` leaves it alone
unless `--include-replaced` (`is_replaced`); `sessions show` marks it
"(replaced a discarded decision by llm)", a human's with ", made by
NAME" from `kept_human_name`);
a human confirmation adds no machine
verdict. Existing sessions are read, not rewritten (resets are in the
file). help-answers-terminal before marking (read-only copy, 2026-12-11): of 129
screened records, 105 hold a "claims-bd-redo (appendix E)" reset of
2026-11-27 (101 with no later reset), 6 an appendix-e reset of
2026-12-10; the 111 cleared verdicts (mostly the November llm
classification, anthropic/claude-sonnet-5-5) become screeners: 34
screeners, 74 pairs, pooled 355 pairs of verdicts on 129 records, cells
((27,19),(5,304)), 331 agree, 93.2 %, kappa 0.656 (PI -0.78, BI 0.04),
vs 125/129, kappa 0.734 without cleared verdicts; 199 of the 355 pairs
are agent vs that llm, whose reset note says it was superseded by a
redo "to the tier standard" (so these pairs compared two versions of
the criteria; settled by option B: the maintainer marks that reset).
Recounted with a script that does not use Scholar's code: same cells.
After marking the copy with `sessions mark-redo --by "claims-bd-redo
(appendix E)"` (4278 resets marked, nothing else changed): 32 screeners,
39 pairs, 141 pairs on 129 records, cells ((13,6),(2,120)), 133 agree,
94.3 %, kappa 0.733 (PI -0.76, BI 0.03); not 125/129 because the 6
appendix-e resets (12-10, "the reading agent read the full text ...
and decides again") are no redo, so each keeps a third screener (+12
pairs, 8 agree). Same cells by the independent recount (agreement.nw "One
figure for many pairs"). Snapshot screener (`verdict_screener`):
unreviewed llm/agent → kind llm/agent named by `llm_model`/`agent_by`
with its confidence, reason, time; `human`/`llm_reviewed`/
`agent_reviewed` → kind `human`, `name` = `human_by`, `at` =
`human_decided_at`, `confirmed_from` llm/agent/None, `confirmed_name`
model/`agent_by`, `confirmed` = `decision_trace(...).confirmed` (#654:
True confirmed, False changed; saved only when set, so absent on every
other screening; not in `_snapshot_key`; `correct_relabelled_snapshots`
drops it when the new screener has none) (no machine confidence or
reason; since #349 the
human's own `human_reason` and `human_batch`, None when not given);
unknown source → all None. Read from `decision_trace` (#349), so an
llm snapshot also takes `llm_batch`. `counted_screenings` = valid entries (`is_valid_screening`:
dict with `id` and kept/discarded status), not marked `set_aside_at`,
recorded strictly after the last reset's `at` (the screen as it stands
now: TUI blind mode, `llm sample` re-screens, snapshot dedup;
agreement reads `record_verdicts` instead, #665); malformed entries are kept verbatim, skipped, one
WARNING per file (`warn_about_malformed_screenings`).
**Not in `decision_state` nor `decision_verdict`** (on purpose, unlike
`resets`): in the state a stale `screen` save would put an old decision
back over a human's (#258's finding); in the copy comparison a
screening would keep copies decided alike apart (#257's finding).
Instead: saved only when non-empty, loaded `[]`, copied by the append,
united by `unite_screenings` in `merge_concurrent_changes` and in the
fold (`<<fold [[absorbed]] into [[survivor]]>>`), which drops a second
snapshot of a verdict already held under another id. `add_screening`
dedups by `id`; two versions of one id become `merged_screening` (the
later `relabelled_at`'s, with the earliest `set_aside_at` of either,
and `reason`/`reason_at` from the later `reason_at`: PR #775's review
found that a stale save of another paper put a review screening back
without the reason `set_human_reason` had written).
`is_unscreened` requires no screenings. Not in `MACHINE_AUDIT_FIELDS`.
`relabel_source` (via `correct_relabelled_snapshots`) replaces the
screener fields of every counted snapshot of the old verdict with the
new `verdict_screener`, stamps `relabelled_at`, keeps the replaced
values under `before_relabel` (the first relabel's), and records the
old kind as `screenings_kind` in the relabel record (only when one was
corrected). The screening that recorded the person's review
(`screenings_of_the_review`) is no person's any more: it goes to the relabel
record's `screenings`, and `add_screening` refuses its id from then on, so a
stale save cannot put it back. `reset_decision` keeps the list and records
`"screenings": n` (the counted ones it saw) in the reset record when
n > 0. **Races** (`ConcurrentHistory.of(ours, theirs)` before the
union, `settle_concurrent_screenings` after the decision is merged, in
`merge_concurrent_changes`; the loop no longer `continue`s past it):
screenings one side added while the other side added a reset get
`set_aside_at` = that reset's `at`; snapshots one side added while the
other relabelled are corrected from `relabelled_verdict_keys` (undoes
the relabels: `from` source plus the record's `human`). The reset
record's count is not changed afterwards. Tested with real
subprocesses in both save orders (`TestScreeningRaces`). `screenings_summary`
gives `sessions show`'s line ("Screenings: N on P paper(s), S of them
snapshots of the decision; K recorded before a reset; C verdict(s)
cleared by a reset, compared as their screeners'; M malformed,
skipped."; until #665 "K set aside by a reset", C absent; with a
declared redo "; R verdict(s) before a declared redo, left out" before
the malformed part, and C counts only the cleared verdicts after the
redo); `show -f json` adds `screenings` per decision when
non-empty. Checked: the pre-change pipx build (1.29) loads such a file
and drops the list on save. Size in indented JSON: ~670 bytes per
screening, ~690 per snapshot, plus reasons.
**`scholar sessions screen S --as agent|human|llm --by NAME
(--verdicts-file F | (--doi D|--paper-id ID)... --keep|--discard
[--tag T]... [--reason TEXT]) [-c C] [--blind|--not-blind] [--sample
ID] [--all-copies] [--dry-run] [--strict-quotes] [--strict]`** (cli.nw
`sec:sessions-screen`): `--as` defaults to human at a terminal, else
exit 2; `--by` required for every kind (exit 2 before loading; the
model for llm); a screener who decided a selected paper
(`verdict_by(..., screenings=False)`: the decision or snapshot, or a
cleared decision of theirs; kind and name; since #665,
before only the decision's `verdict_screener`) is refused (exit 2,
unsaved, line "PAPER: NAME already gave a verdict on this record": a
change of mind is a `decide`; self-agreement is not computed and a
second record under one name would hide the first). A screener may
still record their own screening again (replaces it as latest): the
`--not-blind` correction that `sessions screen` itself advises after
an unnamed `llm ask` needs it (`TestLLMToolsCommands
.test_an_unnamed_question_is_warned_of`), so the review's "refuse any
verdict" was narrowed. `export -f screen-sheet --undecided-by NAME
[--undecided-as KIND]` asks `verdict_by` with screenings (leaves out every record NAME gave
any verdict on); a test checks both per screener.
`sessions reset --by` is stripped, empty -> exit 2 ("--by: empty name"),
and its help says a cleared verdict stays its screener's verdict in
agreement; `-c`
refused with `--as human` (also file confidences). Verdicts file lines
`ID<TAB>kept|discarded<TAB>TAGS<TAB>REASON[<TAB>CONFIDENCE]` (TAGS
comma-separated, may be empty for a keep): parsed by `parse_tab_file`
with `VERDICTS_LAYOUT`; `parse_reasons_file` is the same function with
`REASONS_LAYOUT` (`TabFileLayout`/`TabFileColumn`: a column spec, same
line rules, `read_reason_column` applies #256's placeholder and
column-shift refusals). A discard needs a tag; at most one category.
A category that does not fit `STATUS_CATEGORIES` is refused in every
session, human verdicts included (#403; exit 2, lines named, "A
human's screening that names a category names one that fits ...").
Session or batch uses categories (`batch_uses_categories`: a stored
decision or a verdict of the batch holds one of `AUDIT_CATEGORIES`) →
agent/llm verdicts also need one (or, a discard, a criterion); human
verdicts are not asked for one. The rule line printed after the
problems is `refused_category_rule` (cli.nw): named form ("An agent's
screening that names a category names one ...") when every problem is
a misfit, else "The session uses categories, so ..." when a decision
stores one, else "This batch names a category, so ..." (#403 fix
round).
Selection and refusals are decide's functions since #858
(`decisions_by_doi_and_id`, `select_decisions`, `select_lines` (the
lines of a reasons or verdicts file, `LineSelection`),
`refuse_unselected`, `copies_refusal(..., remedy)`, and after the load
`verdicts_refused`, which asks `decision_refusal` of each verdict; the
pre-load count of categories is `categories_held` +
`one_category_message(..., "--tag names")`, "A paper holds one
category, but --tag names ..."); a test runs both commands on the same
papers (`test_the_selection_and_refusals_are_decides`).
Unknown ids exit 1, two different verdicts for one paper exit 2,
copies decided apart need `--all-copies`, `--sample` must be a
`sample_id` or a banded sample's `criteria["stratum"]["group"]` (exit 2
listing the held ids; membership of papers is not checked here).
Every screening is recorded through `record_new_screening(session,
decision, sample_id=None, **fields)` (review.nw
`sec:record-new-screening`, #856): `sample_id` is the sample named
(`--sample`, a second screen's band from `sample_of`), else
`sample_holding(session, decision)`, else None; it returns
`(screening, snapshot)`. Its callers: `record_human_screening` (TUI,
decide -i, review screenings), `sessions screen`, `llm classify
--second-screen`'s `record_answers`. Before #856 a screen without
`--sample`, and a second screen over `--over`/ids, left sampled
papers' screenings unlinked. A screen naming a banded draw's group id
still records the group id, while the TUI and a second screen record
the band's id. The
quote check is decide's chunk (`<<check the quotes of the agent's
reasons>>`, `--strict-quotes`); its "Saved all the same" line prints
only when `saving` (set before the chunk: decide True, screen
`not dry_run`). One `utc_now_iso()` per run =
`recorded_at` = `at`; `keep_copy_before_run(session, "pre-screen")`;
`--dry-run` writes nothing. `--blind`/`--not-blind` → `blind`
True/False, `blind_basis: "declared"`; neither → None. The decision is
never changed (tested on the saved JSON). **Screener identity**
(#253 C): `review.screener_identity(record)` = `(kind, name, via ==
"classify")`; comparisons (agreement, conflicts) pair by it, not by
`(kind, name)`: a classifier second screen keeps `name` = the model id
(so "same model" = both kind llm with equal names) but must not share
the identity of the snapshot of a decision the same model made, else
the latest-record rule hides the first verdict. Only `llm classify
--second-screen` writes `via: "classify"`; a paper its provider refused
gets no screening but an entry in `screen_refusals` (#511,
llm-screening.md); snapshots are `"snapshot"`,
`sessions screen` `"screen"`. Report surfaces and the screen sheet:
see "Double screen in the documents" below.
**`sessions decide -i` blind screening (#561, PR #563 fix round 1;
the TUI's mode `DecisionApp` since #602).** decide -i hides an
unreviewed machine decision (no `--show-machine`, no counted human
screening under the `--by` name) and records the human's answer to it
as a screening before the reveal: `review.record_human_screening(
session, d, status, tags, name=by, at=, via="decide-i", blind=,
reason=, evidence=)` (blind, ground `decide-i`, unless the human asked
the model first; the sample that drew the paper, if any), then saves;
the decision itself is then recorded through `decide_answer_on` (the
steps of `sessions_decide`, channel
`human_decided_via="decide-i"`). `decide-i` was added to
`SCREENING_BLIND_BASES`, `SCREENING_VIAS` and
`HUMAN_DECISION_CHANNELS`, with wording in `REPORT_BLINDNESS`
(agreement.nw) and the caption's `blind_bases` (en "blind in Scholar's
decision dialogue", sv "blint i Scholars beslutsdialog"; kept
unchanged by #602, though the dialogue is now the TUI). Details:
review-sessions.md (`sessions decide -i`).

**TUI blind review (#253 part D, closes #254's last point; tui.nw
`sec:tui-blind-review`).** `scholar sessions resume S --blind [--by
NAME]` (`PaperReviewApp(..., blind=True)`) starts blind mode in
`on_mount` (`_start_blind_at_mount`) before the list is drawn:
`blind_unbroken` True; needs review mode and `session.llm_samples`
(else notice, off) and `app.reviewer` (`--by`, else
`ReviewerNameModal`; empty/Escape → off; empty `--by` exits 2 before
loading). Key `b` toggles during a run, only from the paper list
(`len(screen_stack) > 1` → refused); `b` asks the name first and starts
blind mode only once named (`switch_blind_on`; Escape changes nothing:
filter, limit, picks kept; PR #761 review); switching on mid-run (or off and
on) sets `blind_unbroken` False for the run: screenings then get
`blind: False, blind_basis: None` (still `via: "tui"`), status bar
"Blind (verdicts were shown earlier in this run): NAME" instead of
"Blind: NAME". On selects the `llm_sample` filter. `blind_state(d,
queue)`: None unless blind and `id(d)` in `blind_queue()` (= what
`sampled_for_review` lists: every sample, band, census; not reset since
draw); "own" if `made_by_reviewer` (`verdict_by(d, reviewer,
screenings=False)`: a verdict of the decision under the reviewer's
name, as it stands, snapshotted or cleared by a reset, kind human as
in `sessions screen --as human`, #683; before, `verdict_screener` kind human only;
test `TestBlindReviewHelpers.test_an_overridden_verdict_is_still_the_reviewers`); "revealed" if `reviewer_screening` (an
`origin: screen` human screening of that name since the last declared
redo, `screenings_since_redo`, one a reset set aside included, also one
from `sessions screen`; before #682's review `counted_screenings`, so a
reset or an override hid the call again and allowed a second blind
screening; test `TestBlindReview.test_an_override_hides_no_call_seen_again`,
`TestBlindReviewHelpers.test_only_a_redo_sets_the_reviewers_screening_aside`;
decide -i's `machine_hidden_from` reads the same, test
`test_decide_i_hides_again_only_after_a_redo`), or if `seen_by_reviewer` (the name in
`seen_by_names`: a model question or classification seen in decide -i
or the TUI, #565/#570) and `id(d)` not in `app.noted_seen` (noted this
run, a question or, since the review of PR #574, a classification of a
copy: stays hidden until the verdict); else "hidden". A sight is
noted (`seen_by`, here and in decide -i) only on the copies the session
is sure of (`surely_same_work`: same id, version-DOI link, or title +
surname + first initial, DOIs and years not asked), never on a
namesake that hiding merely groups with the paper (#589; see
versions-copies-renames.md). A revealed paper
without the reviewer's screening shows `seen_line` (how, via) in the
"Blind review" block, and s/T/d decide it as outside blind mode (no
screening). Hidden: row shows `BLIND_MARK`
("B"), no status/machine mark/confidence; detail screen omits tags +
the headings of the labels' kinds; `f` refused in blind mode
(`<<refuse the decision filters in blind mode>>`: every status/source/
example filter selects by decision; PR B's conflict filter `x` is in the
same dialog, so refused too, tested), `F` (year, venue, citations, OA,
pub type: `SearchFilters.matches` on the paper only) allowed; status
bar counts via `status_counts()` leave out every decision `label_hider()`
hides (since #748: the hidden papers and an unreviewed machine decision
on a copy of a hidden paper's work, its whole thread included; before,
a copy's machine discard showed as "Discarded: 1") and count them all in
"Hidden: N" (so Hidden may exceed the B rows; the counts still add up to
the total); every tag dialog (normal and blind, both screens) takes
`tag_choices(keep)`: outside blind mode the session's
`all_themes/theme_counts` or `all_motivations/motivation_counts` as
before, in blind mode the tags of that status of the decisions `label_hider()` does not hide (the hidden ones and an unreviewed machine decision on a copy of a hidden one's work, as the context screen withholds; PR #611 review);
the blind dialog preselects nothing. The discard dialog's ticked
carried tags (#746, `discard_dialog`: themes and a discarded paper's
motivations) come only from decisions `label_hider()` does not hide, so
a hidden keep's themes are neither offered nor ticked
(pinned by tui `TestThePicks.test_blind_review`). Its requirement
(a given tag, `DiscardTags.given`, #762) needs no paper in sight
(#763: before, `all()` over the papers in sight accepted an empty
dialog). Since #768 a batch of only hidden papers never reaches the
dialog: `;` refuses it at once (`refuses_a_hidden_batch`, notice
`BATCH_HIDDEN`, no choice, tag or reason dialog;
`TestBlindReview.test_an_all_hidden_batch_is_refused_at_once`, which
replaced #763's `test_an_all_hidden_batch_needs_a_motivation`). Picks outside the
sample made before `b` are dropped as blind mode starts (once named), with a notice
naming how many (`drop_picks_outside_the_sample`, #758; picks in the
sample stay, also those the limit hides), so `;` in blind mode never
decides a record outside the sample (review-sessions.md, "Picks"). `blind_verdict(d, status,
ask_tags, done)` runs first in s/T/d of both screens: hidden →
`record_blind_verdict` (`new_screening(kind="human", name=reviewer,
blind=blind_unbroken and not asked, blind_basis="tui" if blind else
None, via="tui", sample_id=sample_holding(session, d) (through
`record_new_screening`'s default since #856),
evidence=consulted(d) if asked)`, asked = `id(d)` in `app.unblinded`,
the reviewer asked the model first, llm-screening.md "In the review
TUI") via
`record_screening`, decision untouched, notification with
`revealed_verdict(d)`), the detail screen stays and shows a "Blind
review" block (both verdicts, the machine's reason); "own" → warning,
nothing recorded. `record_blind_verdict` first applies
`decision_refusal(status, tags, named_by="the chosen tags name")` (one
category, fit, the bears-on-claim mark; no completeness, as a human's
`sessions screen`; #403 fix round): refused → error notice with the
rule (`RULE_NOTICE_TIMEOUT`), nothing recorded, paper stays hidden,
returns False so `done()` is not called; True when stored. `blind_refuses_confirm`: C on a hidden paper refused, and so is the
reason key `r` (#349 part B: it would show the machine's reason). A
revealed paper's s/T/d/C go through `decide_as_human` /
`confirm_as_human` like any (category rule, changed category; the
reason prompt opens after a change); a blind verdict
(`record_blind_verdict`) is a screening, not a decision, but is held to
the fit as a human's `sessions screen` is (above; before #403's fix
round it was not checked at all).
After the reveal s/T/d/C are the normal paths (`mark_as_reviewed` +
`record_human_decision(..., by=reviewer)`): the adjudication. Leaving
between keeps the screening; the decision stays unreviewed and listed,
revealed. The start notice (`BLIND_MODE_NOTICE`) adds, after a
newline, `sample_giveaway(session, queued)` (review.nw, also used by the screen sheet): one line per queued sample
that tells something, "Sample <sample_id> (N listed paper(s)) holds
<describe_sample_criteria of statuses+sources> only: their status is
known." for a single-status sample, plus (or alone, "... was drawn by
confidence ...") "It was drawn by confidence: the range of confidence
of each of its papers is known." for a banded (`stratum`) or bounded
draw; mixed samples get no line. The id is the one `llm sample` prints
("Sample <id>"); the list does not show which sample drew a row.
Saved by `sessions resume`'s `save_session`; PR A's merge sets aside a
screening made while another process reset the paper
(`TestBlindReview`, real subprocess, through `sessions resume
--blind`). Not hidden: the session file, other commands, what the
sample's criteria tell, and that queued papers are unreviewed machine
decisions (prose, `sessions resume` help, notice).

**What the model with tools is told (#582).** A question about a paper
(`llm ask`, decide -i `a`, TUI `?`) is told its stored decision, but
never its screenings, and in decide -i and the TUI nothing a blind
reviewer may not see (`machine_shown`: decide -i's `told_shown`/
`is_hidden`, the TUI's `paper_hidden`): a second screener's question on
a paper they have not screened tells the model nothing of the first
screen (tested in `TestDecideInTheTUI` and `TestModelInTheTUI`).
`llm ask` hides the machine's verdict on a paper of a review sample,
or on a copy of its work such as its preprint (`sampled_for_review`,
the TUI's blind queue; `same_work_as_any`, #589) and otherwise tells the
decision like `sessions show`; `--by NAME` applies decide -i's rule
for NAME instead (`machine_shown_to`). `--without-decision` hides
everything (also in decide -i, `sessions resume`, `search --review`).
Details: llm-screening.md "A question about a decided paper".

**A question ends the asker's blind screening (#590).** Since #590 any
`llm ask` question about a decided paper is noted in `seen_by`
(llm-screening.md "A question noted"), whether or not the model was
told the decision (`told_decision` kept for the record), as decide -i
ends blindness on any question about a hidden paper. `sessions screen`
(`<<find the screenings made after a sight>>`): `seen_evidence(d, by, kind)`
= `{"kind": "seen", "seen_by": seen_entries(d, by, kind)}` (entries of that
screener, name and kind (`is_sight_of`, #1031), since the last declared redo, `counted_seen` via
`since_last_redo`; a plain reset or a replaced-verdict record
(`REPLACED_NOTE`) no longer ends a sight, since #665 compares the
cleared verdict seen; any via: llm-ask, decide-i, tui) or None. Test
`TestSessionsScreen.test_a_sight_outlives_an_override_and_a_reset`
(override and reset: `(False, None, "seen")`; redo: `(True,
"declared", None)`). The "awaits" readers (sheet, pending) keep
`counted_screenings` (since the last reset). With it the screening is `blind: False, blind_basis:
None, evidence: <that>` whatever `--blind/--not-blind`/nothing said
(declared ground only without a sight); yellow line "N of these
screening(s) are (would be, dry run) recorded as not blind: BY asked a
model about the paper (scholar llm ask) or saw its machine verdict in
the review screens, with no redo declared since." With `--blind` and
no own sight but an unnamed entry (`seen_entries(d, None, kind)`): yellow "N
of the papers screened was/were asked about with scholar llm ask
without --by, with no redo declared since: if that was BY, record the
screening(s)
again with --not-blind." and the screening stays declared blind (an
unnamed author's old question must not end every screener's
blindness). Names compared as given, no kind (an agent and a human of
one name are one sight). `--read-only` questions are not noted; the
`--blind` help says to declare `--not-blind` after one. The agreement
module and the report read only `blind`/`blind_basis` (`blind_basis()`
→ `NOT_BLIND`, "made without blinding"), so they count it with no
change (tested through `double_screening_sentences`). The old test
pinning the help's advice (`--by NAME (or --without-decision)`) was
replaced by `test_the_blind_help_says_a_question_ends_blindness`.

### Several human verdicts (#726)

Maintainer's decision on #726 (2026-12-13): keep several human
verdicts. review.nw "A human's decision over another human's":
`record_verdicts` (cli) takes `replaced = (replaced_verdict if machine
else replaced_human_verdict)(decision, at, by)` before anything changes
(`<<take the verdict the decision replaces>>`); for a human,
`keep_replaced_verdict` runs after `record_human_decision`
(`<<keep the verdict of another human's decision>>`), so the kind+name
test (`verdict_screener`) sees the new `human_by`. TUI
`decide_as_human` does the same with one `utc_now_iso()` for record
and review (`<<take the verdict of a human's decision the TUI
replaces>>`); `sessions decide -i` goes through `record_verdicts`.
`replaced_human_verdict` = `replaced_verdict` + `BY_HUMAN_MARK`
(`"by_human": true`, written only when true), None unless
`decided_by_hand` (so a review of an unreviewed machine call and a
pending paper take nothing). `replaced_by_human(reset)` =
`is_replaced` and the mark; machine replacements (#682/#718) are not
marked. Same human = same `human_by` (None = the unnamed human, one
screener): alice→bob kept, alice→alice not, alice→unnamed and
unnamed→bob asked (below), unnamed→unnamed not; with or without
`--force`.
`sessions decide` prints once per run, before recording, when
`--source human` without `--by` meets a decision `decided_by_hand`:
"N decision(s) a human made are decided again without --by, so
Scholar cannot tell who decides: ... Pass --by NAME to say who
decides." (also dry run; TUI and decide -i do not). Readers:
agreement gate `agreement.in_double_screen` (screenings or a
`replaced_by_human` record; used by `ScreeningOverview.of`,
`unknown_origin_count`, `sessions agreement`), so show, report,
synthesis summary, audit caption include the record; caption limit
text `screening_limits` (en/sv) now names these records (test strings
updated); conflicts: `opens_the_conflict` (above) makes the second
human's decision no resolution, any later human decision (B again, A
over B, C) resolves (earliest marked record, strict `_iso_after`); B
after a screening is informed, so resolves as before; `sessions show`
"(replaced a kept decision by human, made by alice)"; `mark-redo`
leaves it unless `--include-replaced`; samples: `drawn_review_kept`
finds the first human's review (earliest record since the draw), so
the paper counts reviewed with the first human's status (before #726
the second's); decide line `replaced_human_line` as for #718. Tests:
`TestHumanOverHuman` (review), `TestTwoHumansDecide` (agreement),
`TestDecideKeepsTheHumanRecord.test_another_human_keeps_the_first_verdict`
and siblings (cli), `TestHumanDecisionInTheTUI
.test_another_reviewers_decision_keeps_the_first` (tui),
`TestLLMSampleReportAfterAnotherHuman` (cli, the sample). Data
(read-only copies, 2026-12-13): 201 sessions, 1 with named human
records (5 decisions, one name), no human snapshot: no human decision
over another human's can be detected in the existing files.

Fixes from the review of PR #733 (2026-12-13):

- **End of the double screen** (agreement.nw "The end of the double
  screen"): `review.double_screen_opened(d)` = earliest `at` of
  `opening_marks(d)` (by_human records, not withdrawn, not holding a
  withdrawn verdict, not at/before the last redo). `informed_decision`
  leaves out every `origin == "decision"` verdict strictly after it
  (B's own verdict, at the mark, stays), so later decisions by A, B or
  C resolve conflicts and are not compared; `in_double_screen` uses
  `opening_marks`; `opens_the_conflict` uses `double_screen_opened`.
  A third screener to be compared uses `sessions screen`. Repro test:
  `TestTwoHumansDecideAgain` (agreement) and
  `TestAdjudicationsAreNotCompared` (cli): six papers, alice/bob 50.0
  %, kappa 0.00, 3 conflicts; after carol on two and alice on one: the
  one pair, same table, 3 of 3 resolved (before the fix: 66.7 %, kappa
  0.40, pairs with carol).
- **Own correction after the mark**: `keep_replaced_verdict` keeps a
  `by_human` record whoever decides once a double screen is open
  (bob's correction keeps bob's first call, the compared one).
- **A name after none** (maintainer's decision; a read-only scan of
  copies, 2026-12-13, found 2,614 decided `source: human` records
  without a name in 34 sessions: agents' decisions stored as human
  because `sessions decide` defaulted to human until 5499805,
  2026-11-18; the maintainer's own are 5, named; relabelling them is a
  separate step, not done): `asks_who_decides(d,
  by)` = `by` given, `decided_by_hand`, no `human_by`, no open double
  screen. `sessions decide` refuses the whole run (exit 2, nothing
  written, also dry run; `who_decides_refusal` names the count and
  both options) unless `--same-person` (keep nothing) or
  `--other-person` (keep it); both: exit 2, and so is either without
  `--by` or with a machine `--source`. `record_verdicts(...,
  same_person=)` → `keep_replaced_verdict(..., same_person=)`.
  `decide_answer_on(..., same_person=None)` refuses such an answer
  without one. TUI: `PaperReviewApp.same_person` (None until
  answered), `who_decided_unanswered`/`ask_who_decided` (ChoiceModal,
  keys `s`/`o`, `WHO_DECIDED_KEYS`, once per session; `decide_as_human`
  returns None and the answer calls the caller's `retry`; the reason
  key asks too); `DecisionApp.settle_who_decided` asks in
  `answer_paper` after the confirmation. Unnamed over named: kept,
  with the warning, as before.
- **Report and caption** (S2): `screener_verdicts` marks the human
  decision verdicts of a record with an open double screen
  (`PEOPLE_MARK`, `marked_people`); the profile counts them as
  `people` with `PEOPLE_PHRASE` ("decided in Scholar where another
  person also decided the record, with no record of whether the
  screener was blind"), not `SNAPSHOT_PHRASE`;
  `second_screen_groups` counts the one that opened the screen
  (`opened_the_screen`) as `(human, UNKNOWN_BLINDNESS)` ("blindness
  not recorded" in the caption).
- **Taking back a mistake** (S3): `WITHDRAWN_MARK` (`"withdrawn":
  true`) on a by_human record, `withdraw_human_decision(d, by, at)`,
  `is_withdrawn`, `withdrawn_verdict` (kind human, the record's `by`
  and `at`; since #739 also a verdict its decider took back with
  `sessions reset --batch ID --by NAME`: `taken_back`,
  `taken_back_verdict`, kind human, the kept `human_by` and
  `human_decided_at`), left out by `counted_verdicts`; `opening_marks`
  also leaves out a by_human record whose decider's decision was taken
  back; CLI `sessions
  withdraw-decision NAME --by B [--at T] [--doi D | --paper-id P]...
  [--dry-run]` (copy label `pre-withdraw`, exit 1 on no match or a
  selector not in the session; `--at` is a whole `decide` run, `--doi`/
  `--paper-id` narrow it to papers via `select_decisions`). Each listed
  paper whose decision is still B's (`decided_by_hand`, `human_by ==
  B`) gets "the decision still stands as B's; decide the paper again
  to replace it" (`still_stands_note`): the withdrawal changes the
  comparison, not the decision. `reset_key` ignores both marks,
  `add_reset` unites them; the save's merge compares a decision
  without them (`unmarked_state`, session-integrity.md), so a
  withdrawal or redo mark saved after another process decided the
  paper takes that decision instead of the stale one. `sessions show`
  adds ", withdrawn".
- **One's own decision again**: bob deciding their own paper again after
  the double screen opened keeps bob's first verdict (the `opened` rule of
  `keep_replaced_verdict`), so `sessions agreement`/`conflicts` still
  compare alice's keep with bob's discard (CLI test
  `test_ones_own_decision_again_keeps_the_conflict`).
- **Conflict sentence**: the report's "resolved by a human who decided
  after ..." names the bar of the records in a status conflict
  (`resolution_bar`): "the latest screening", "the second person's
  decision" (two people's records only), or both.
  `mark-redo` does not help here: a redo leaves out the verdict the
  record holds (alice's), not the decision that made it.
- **Whose words** (S4): TUI `decided_by_another` is true for a hand
  decision whose `human_by` differs from the reviewer, None included,
  except an unnamed decision the reviewer said was theirs.
- Names are compared as written: "Alice" and "alice" are two screeners.

### Agreement and conflicts (#253, part B)

`agreement.nw` (new module, chapter after llm_review; reads, never
writes). **Screener** = `review.screener_identity(record)` =
`(kind, name, via == "classify")` (defined in `sec:screenings`,
shared with PR C #277 so a model's second screen is apart from the
snapshot of its own decision; `screener_of` returns None for a kind
not in `SCREENING_KINDS`, counted by `unknown_origin_count`, never
paired); unnamed = `(kind, None, ...)`, one screener per kind,
labelled "unnamed agent"; second screen labelled "llm (m), second
screen". `--pair` form `kind[+second]:name` or bare `kind[+second]`
(`screener_spec`/`parse_screener_spec`, first colon splits;
`parse_screener_pair` splits `A,B` at the one comma followed by a kind
[+second] and `:` or the end, so names may hold commas; none or
several such commas, or one screener twice → ValueError, exit 2).
`pair_header` prints `Pair --pair <shlex-quoted A,B>`, copyable. `same_model(a, b)` (kind llm, one
name): header line "same model: m" plus both sides' prompt versions
("none recorded"), show line "(same model)". `screener_verdicts(decision)`: latest counted
record per screener by `at` else `recorded_at` (ties: later in list);
reads `counted_verdicts(decision)` = `record_verdicts` minus
`informed_decision`s (never for `made_blind`: kind llm,
`prompt_version` set, not `proposal_snapshot`, not
`asked_in_conversation` (#719: the call, live or cleared, whose
`llm_evidence` has `questions`, review.nw `questions_in_evidence`; the
TUI's `m` after a question; questions carry no times, so "asked after
a screening" cannot be told, and made_blind matters only for a call
after a screening; test
`TestModelInTheTUI.test_a_classification_after_a_question_is_not_blind`):
a classification run's own call
(only llm_review's apply step writes a new `llm_prompt_version`; a
`decide --source llm` by hand stores none, a ctrl+t proposal is a
proposal snapshot; both stay informed, last re-review), which cannot see the
paper's screenings: `label_examples` hides the paper's own work, read in
llmtools; re-review S2 of 981594b): a verdict of a decision (origin decision:
cleared, snapshot or live) whose own `at` is strictly after any
screening's `recorded_at`, the screener's own included (an
adjudication, a redo, the TUI blind review's confirmation after the
human's blind verdict; same second -> kept unless the screening is the
decider's own; no `at` -> kept. Since #1008 only old verdicts have no `at`: a
bare `sessions decide --source agent|llm` after a screening has its time and is
informed, so `sessions agreement` and `sessions conflicts` leave it out where
they counted one before;
test `test_a_verdict_without_a_reason_is_placed_by_its_time`). The
screener's earlier
verdicts still count, so a settled conflict stays a conflict, counted
as resolved (`TestBlindReview.test_a_blind_verdict_is_a_conflict_until_confirmed`). Latest per screener =
last in that list. `pair_verdicts(verdicts, a, b)` = the two latest
verdicts, with the #635 proposal rule; `pair_compares` =
`pair_verdicts(...) is not None`; `conflicts` takes the two verdicts
without the rule. (PR #681's first fix paired a screening only with
the snapshot it met, `PAIRED_SNAPSHOT`/`compared_verdicts`; removed.)
`ScreenerProfile.label` (#654): `confirmed`/`changed` count origin-decision
records with `confirmed_from`, `changed` when `confirmed is False`
(None = pre-#654 snapshot not the decision's: read as confirmed; none
in the maintainer's 7 sessions with screenings, checked 2026-12-12),
counted, for a pair's text (show line, JSON `a`/`b`, report pair
sentence and outcome line, caption), over the records the pair
compares (`ScreeningOverview.pair_profiles`, `pair_verdicts`' rule;
#682's review: global counts labelled an agent pair that compared one
confirmed call with a human's 3 records); the screener sentence keeps
`overview.profiles` (every record, proposals included; before #654
only `unproposed`). `_caption_screener` needs `reviewed > 0` for the
all-confirmed/all-changed wording. Test
`test_the_caption_names_a_pair_by_what_it_compares`. All confirmed → "the
human-confirmed decision (by NAME; proposed by llm MODEL)" (parts only
when known/unique); all changed → "the human's decision (by NAME;
changed from llm MODEL's)" ("a machine's" when several); partly or
both → "human (X) (k of n records the human-confirmed decision, c the
human's decision changed from a machine's)" (`reviewed_parts`); JSON
`human_changed` beside `human_confirmed`; profiles also list prompt
versions. **`AgreementTable`** (frozen; `cells[i][j]`
= A's label i, B's label j, positive first; everything computed from
cells): `n`, `agreeing`, `observed`, `positive_agreement` =
2x11/(2x11+x12+x21), `negative_agreement`, `prevalence_index` =
(x11-x22)/N, `bias_index` = (x12-x21)/N (signed), `chance_agreement`,
`kappa` None with `kappa_undefined_reason` when either screener used
one verdict ("one screener gave only one verdict" / "both ...", never
0), "no records screened by both", "not computed for more than two
categories". Sources in the prose: ShankarBangdiwala2014 (Po, kappa,
PI/BI, scenarios 1-3 as test vectors; Byrt and Cicchetti-Feinstein
cited through it), Tan2024 (Ppos/Pneg; lepidic/acinar vectors),
VachGerke2023, Wongpakaran2013 (zero marginal; Table 7 scales differ),
Vembye2025 p. 9, Reichenheim2004 (why no kappa interval). Not
computed: AC1, PABAK, B, kappa interval, multi-category kappa, verbal
labels. **Questions** (`QUESTIONS`, `verdict_value`): `status`,
`bearing` (category `<= AUDIT_ORDER_BEARING` of `audit_category(tags)`;
the mark `bears-on-claim` of #399 is deliberately not read: a
criterion without it does not mean "does not bear", above all on
records decided before the mark, so it cannot be compared between
screeners; a discard without a category has no value, marked or not,
`test_the_bearing_mark_is_not_compared`),
`category` (4x4, observed only); a verdict without category →
`without_category`. `screening_agreement(records, a, b, question)`
takes `screener_verdicts` maps (computed once); a record = a decision
(copies counted each). `screener_pairs` (fixed order by
`SCREENING_KINDS` then name). **Samples**: `sample_bands(sessions, id)`
(id or stratified group id; one `SampleBand` per stored band, papers
by id as `sample_reports`: `drawn_decision_gone` left out and counted
as `reset_since_draw` (of them `replaced_since_draw`), a forced-over
review of the drawn call kept,
missing papers and sessions not given → `not_found`); `band_agreement`
adds `modified_wilson_interval(agreeing, n)` unless
`interval_withheld`: census, or any counted sampled paper lacks a
verdict/category of either screener (reset/not found do not withhold).
No interval over all records. **Conflicts**: `conflicts(decision,
verdicts=None)` per screener pair: `status` if statuses differ, else
`category` if both categories present and different. `conflict_resolved`:
decided, source not `is_unreviewed`, `human_decided_at` not older
than the latest counted screening's `recorded_at`, and not
`opens_the_conflict` (#726: the decision that first kept another
human's verdict, at or before the earliest `by_human` record, and
not `informed_decision`).
`conflict_outcome` → `a`/`b`/`neither` (status: decision status;
category: `audit_category(decision.tags)`). **Text**:
`agreement_block` (table, measures, then two sentences, always: "X of
N records were discarded by both, so observed agreement is at least
X/N (P %) whatever the screeners did with the rest; positive agreement
counts only records at least one screener kept." and "For the same
observed agreement, kappa is lower the more one verdict dominates. No
verbal label is given for kappa."; bearing worded "judged (not)
bearing"), `agreement_data`
(JSON, `interval` only for samples, category without kappa keys),
`pair_header`, `ScreeningOverview.of(decisions)` (None without any
decision `in_double_screen`: screenings, or since #726 a
`replaced_by_human` reset record; `sessions agreement` uses the
same gate; `lines()`, `data()`, `conflict_counts()`).
`conflict_counts(entries)`/`conflict_counts_line`: one definition for
show and `sessions conflicts` (a paper with any status conflict counts
as status, else "category only").
**CLI** (cli.nw `sec:sessions-agreement`, `sec:sessions-conflicts`):
`scholar sessions agreement S [S...] [--sample ID] [--pair A,B] [-f
table|json]` (sessions deduped by file; `--sample` reads
`pooled_sample_sessions`; one block per band; bad `--pair` or unknown
sample exit 2, missing session exit 1); `scholar sessions conflicts S
[--pair A,B] [--status-only|--category-only] [--unresolved] [-f
table|json]` (both kind flags exit 2; outcome counts per pair and kind
over resolved conflicts; one print). `sessions show` adds the
overview's lines after the "Screenings:" line (one per pair: records,
kept/discarded agreement, kappa with "(prevalence index …, bias index
…)" or undefined with its reason, status conflicts (resolved); then
"Screening conflicts: N status (R resolved by a human), C category
only"; unknown-origin count) in one print, and JSON
`double_screening` (`pairs`, `conflicts`, `unknown_origin`); neither
without screenings (`TestSessionsConflicts.test_show_unchanged_without_screenings`).
**Verdicts made in a conversation (#635; agreement.nw
`sec:agreement-screeners` "A verdict proposed in a conversation").**
`screener_verdicts` returns a snapshot of a proposal
(`proposal_snapshot`: origin decision, the decision
`proposed_in_conversation`, and kind llm with the decision's model and
time, or `confirmed_from == "llm"`: confirmed or changed with `e`;
since #665 also a kind-llm verdict whose name/at are those of a call
a reset cleared that was proposed, `_proposed_call` on
`cleared_decision`; the same check applies to the live decision and
cleared verdicts, all origin decision) as a
copy marked `PROPOSAL_MARK` (`is_proposal`); stored records unchanged.
Rule (maintainer's decision 2026-12-10, replacing "out of every
figure"): `pair_compares(verdicts, a, b)` leaves a marked verdict out
only of pairs with a machine screener (`MACHINE_KINDS` llm, agent; an
unreviewed proposal is kind llm, so it is in no figure) and keeps it in
pairs of humans (the reviewer's verdict, made with a tool; leaving the
papers taken to the conversation out could bias a human pair's
agreement upward). Used by `screening_agreement`, `screener_pairs`,
`records_in_common`, `pair_conflicts`. `AgreementTable.proposals`
counts a table's cell records holding one; said by
`pair_proposals_note` ("K of the N records with a verdict made in a
conversation in which the model proposed a classification") in the
`show`/synthesis pair line, the `sessions agreement` block, the
report's pair sentence, JSON `proposals` per table, caption
`screening_pair_proposals[_one]` (en/sv, `{proposals}` in
`screening_agreement`). `ScreenerProfile.proposals` (counted in
`records`, not in snapshots/bases; confirmed/changed are counted
before the proposals are set apart, #654). Conflicts still list them
(`conflicts`, `conflict_counts`, the TUI filter, `sessions conflicts`).
Totals: `ScreeningOverview.proposals` (`proposal_count`), line
`proposals_line` ("N verdict(s) made in a conversation in which the
model proposed a classification, left out of every pair with a model or
an agent") in `sessions show` and `sessions agreement` (+ JSON
`proposals`, also 0), report `PROPOSAL_PHRASE` (a participle, in the
screener's list), caption `screening_proposals[_one]` (en/sv) last.
Tests: `TestVerdictsMadeInAConversation` (`_proposal_screened`: agent
pair; `_humans_and_an_agent`: a confirmed and a changed proposal,
agent a-2 and human bob).
**A second screener's verdict on a proposal (#659).** `marked_proposal`
also marks a human's screening (origin screen, kind human, since an
agent's `--evidence` may name any tool) whose `evidence` shows a
proposal: `screened_on_proposal` → review.nw `proposal_in_evidence`
(kind `tools` and `proposed` set, or any call in `calls` with `tool ==
PROPOSAL_TOOL`, refused calls included, since the arguments shown in
the pane are the classification). `PROPOSAL_TOOL` now lives in
review.nw; llmtools imports it. Unreachable through today's UI (the
grant is refused on decided/hidden papers, and screenings are recorded
on hidden ones), so it is future-proofing. Tests:
`TestAScreeningOnAProposal` (evidence from a real `PaperConversation`
with the tools' `ScriptedModel`, as `consulted` keeps it; agent a-1,
human bob after the conversation, human carol blind: pairs
(agent,bob) n=1, (agent,carol) n=2, (bob,carol) n=2 with 1 proposal;
questions only → no mark; a refused proposal on a decided paper
counts).
TUI filter `x` (`conflicts`): decisions with an unresolved conflict;
a TUI confirm resolves (tested with a pilot). A blind TUI screening
that differs from the machine's is a status conflict, unresolved until
the step-two confirm (`test_a_blind_verdict_is_a_conflict_until_confirmed`).

### Double screen in the documents (#253, part E)

agreement.nw `sec:agreement-reports`; every number comes from
`ScreeningOverview` / `screening_agreement` (no second computation),
and every surface starts from `ScreeningOverview.of`, None without
screenings, so documents of sessions without screenings are byte for
byte as before (`TestDocumentsWithoutScreenings`: sha256 of report,
CSV, synthesis summary md+latex, audit table en+sv of
`_surface_session(False)`, pinned from b05c49e). Shared pieces:
`kappa_clause(table, minus="-")` (kappa always with PI/BI, else "kappa
undefined (reason)"; the report passes `MINUS` = U+2212),
`_records(n)` ("1 record", also in PR B's block, header, bound
sentence and show line), `ScreeningOverview.pair_summary(a, b)` →
(names, numbers) (the `show` line is `Double screening: names:
numbers`), `resolved_outcomes`, `sorted_outcomes`, `outcome_line`
(moved from `sessions conflicts`, which calls them; same text),
`blind_basis(record)` → `prompt`/`tui`/`decide-i`/`declared` (blind True with that
ground), `unstated` (blind True, unknown ground), `not blind`,
`unknown` (None); `ScreenerProfile` counts `snapshots` and `bases`
(latest verdict per record). **Screened twice** =
`screened_twice(decision)`: `counted_verdicts` of >= 2
`screener_identity`s (unknown-kind verdicts count as one); a pending
paper's lone screening is not. The overview is still made of the
records holding a screening (a session never screened a second time
gets no double-screen sentences, even with resets by other screeners).
This gate and the left-out adjudication (`informed_decision`) are
departures from "compare every verdict" that the maintainer accepted
(2026-12-11); the audit caption ends with them as its limits
(`screening_limits`, en/sv, always when there is an overview; it also
says that a classification run's own call is compared even after a
screening, and the asymmetry: a machine call a human changed in the TUI
without a reset leaves no machine verdict, reset-then-decide keeps
one), then
`screening_redone[_one]` ("N verdict(s) made before a declared redo, to
a criterion since changed, ... left out.") when `overview.redone`.
`ScreeningOverview.screened_again`,
`screened_without_decision` (pending papers with a counted screening
and not screened twice), `second_screen_groups()` → {(kind, ground): (decisions,
screeners)} over records screened twice, `screen_sample` (the one
`sample_id` of every second-screen verdict, else None).
- **Report** (`double_screening_sentences(decisions)`, English, called
  by `llm_review.build_llm_screening_latex`, escaped by `latex_text`:
  `escape_latex` between `MINUS` signs, each `$-$`): after the LLM
  sentence and the samples, `\paragraph{Double screening}`; with no
  LLM step and no sample `<heading_command>{Double screening}` instead.
  Sentences: "k of the N decisions were/was screened a second time."
  (decisions, as the summary counts papers); "p pending paper(s)
  has/have a screening but no decision to compare it with."; with
  `screen_sample` "Every second-screen verdict was made for review
  sample S; scholar sessions agreement --sample S gives the agreement
  over that sample."; per screener (`screener_sentence`,
  `REPORT_BLINDNESS`): "label: n records, all <phrase>." or "(c1
  phrase1; c2 phrase2)" (snapshots: "copied from the decision when a
  screening was recorded"); per pair (`pair_sentences`)
  "Kept/discarded, A = …, B = …[ (same model)]: n records screened by
  both; both kept x11, A kept and B discarded x12, A discarded and B
  kept x21, both discarded x22; observed agreement, positive/negative
  agreement, Cohen's kappa (PI, BI)." plus PR B's bound sentence; PR B's
  kappa sentence once after all pairs; conflict counts ("… resolved by
  a human who decided after the latest screening; … had conflicts on
  the category only."; one record: ", and it was resolved by a human
  …" / ", and it is unresolved"; none: no resolution clause) and one
  `outcome_line` per pair and kind;
  unknown-origin count. No interval.
- **`llm synthesize`** summary (`summary_rows`): after the "Decided"
  rows, md `- Double screening (names): numbers`, LaTeX
  `\item[{Double screening: names}] numbers` (braced: names are user
  text); the LaTeX row writes negatives as `$-$` (`summary_rows(...,
  minus=MINUS)` + `latex_text`), the Markdown row keeps the hyphen.
- **Audit caption** (`audit_screening_sentence(decisions, strings,
  rows)`, in `build_audit_table_latex`'s `databases` join after
  `cited_rule`, i.e. after the reason/confidence sentence and the cited
  rule, before "Databases searched"). Counts unique hits by the rows'
  `paper_ids` (a work is screened twice when any copy is;
  total = rows); without `rows` it counts records. en: "k of N hits
  were/was screened a second time (c by <a language model / an agent /
  a human / n agents>, <ground>; …)." (grounds: "blind by
  construction of the prompt", "blind in Scholar's review screens",
  "blind by the {agent's|model's|screener's; plural agents'|models'|
  screeners'} own declaration", "marked blind", "not blind",
  "blindness not recorded"; the report's declared phrase is "blind by
  the agent's own declaration, which Scholar cannot check"); per pair "Agreement on
  kept/discarded between <model m-1> and <agent a-2>[ (same model)]
  (a same-model second screen: "model m-1 (second screen, same
  model)", sv "(andra granskning, samma modell)"),
  over n records screened by both: P\,\% (Cohen's kappa K, prevalence
  index PI, bias index BI)." (or "undefined: reason"); "Status
  conflicts: s, of which r resolved by a human; category-only
  conflicts: c."; numbers via `audit_number`, negatives `$-$`; a
  screener all human-confirmed snapshots → "the human-confirmed
  decisions", all changed → "the decisions a human changed" (sv "de av
  en människa ändrade besluten"), partly → "human Hum (k of n records
  human-confirmed decisions)" / "(k of n records decisions a human
  changed)" / both "(k of n records human-confirmed decisions, c
  changed by a human)" (`screener_changed`, `screener_partly_changed`,
  `screener_partly_both`, en/sv in `AUDIT_STRINGS`). sv: "k av N träffar granskades en andra gång (c
  granskade/granskad av en agent, blint enligt agentens egen uppgift;
  …)." (grounds: "blint genom promptens utformning", "blint i Scholars
  granskningsvyer", "blint enligt {owner} egen uppgift", "markerat som
  blint", "inte blint", "utan uppgift om blindning"); "(samma
  modell)"; "Statuskonflikter: s, varav r löst/lösta av en människa;
  …". Pending papers with a lone screening are left out of the caption.
  Strings in `AUDIT_STRINGS` (review.nw `sec:audit-double-screen`).
  Rows, order and reasons unchanged (tested with/without screenings).
  `TestDoubleScreeningCompiles` (marker `latex`) compiles report
  fragment + sv table in the pdfLaTeX T1 host with a name full of
  specials.
  **Pooled figure (#662; agreement.nw "One figure for many pairs").**
  Order: groups sentence, pooled sentence (only from 2 pairs on, and
  only when it counts something), then the pair sentences when
  `len(pairs) <= CAPTION_PAIRS` (3), else `screening_pairs_elsewhere`
  ("The figures of each of the 81 pairs of screeners are given by
  \texttt{scholar sessions agreement}." / "Siffrorna för vart och ett av
  de 81 granskarparen ges av ..."), then conflicts and proposals as
  before. One pair: caption unchanged. `pooled_pairs(records,
  question)` -> `(AgreementTable(EARLIER_VERDICT, LATER_VERDICT, ...),
  records_counted)` (#665; was `first_against_second`, snapshot vs
  screening only): per record, every pair of distinct screeners that
  `pair_verdicts` compares adds one cell, the earlier verdict
  (`verdict_order`) as the row, so screen-vs-screen pairs count too.
  Orientation matters for kappa (margins), not for observed agreement;
  earlier-vs-later = first-vs-second for the usual record. Sentence en
  "Pooled agreement on kept/discarded between the screeners of each
  record, over n pairs of verdicts on m records{proposals}: P (kappa of
  the pooled table K, ...; each pair counted as a comparison of its own,
  also where several pairs share a record, although the pairs of one
  record are not independent of each other)." sv "Sammanräknad
  överensstämmelse om behållen/utesluten mellan granskarna av varje
  post, över n par av utlåtanden, på sammanlagt m poster...: P (kappa
  för den sammanräknade tabellen K, ...; varje par räknat som en egen
  jämförelse, även där flera par gäller samma post, trots att paren på en
  post inte är oberoende av varandra)." Always the pairs form
  (`screening_pooled_over` removed). Not "Cohen's kappa" since the
  re-review of 981594b: Hallgren 2012 (TQMP 8(1):23-34, p. 27, entry
  `Hallgren2012` in doc/bibliography.bib with provenance) says Cohen's is
  "only suitable for fully-crossed designs with exactly two coders", and
  Fleiss's (p. 28) assumes a constant m coders; the pooled table is
  neither, so it is named by what it is computed from, with the formula
  in agreement.nw. Pair sentences keep "Cohen's kappa".
  Non-independence (pairs of one record share the paper and verdicts; a
  4-screener record counts 6 times) is stated in the prose; no CI or
  test is given and no record-weighted statistic was offered, since none
  was checked against sources for this change. With table rows and
  fewer compared works than compared records, `over` gets
  `screening_pooled_copies` (" (each copy of a work counted apart)" /
  " (varje kopia av ett verk räknad för sig)"). An undefined pooled
  kappa takes `pooled_kappa_reasons` ("both sides of the pairs gave
  only one verdict" / "båda sidorna av paren gav bara ett slags
  utlåtande"), falling back to `kappa_reasons`. Real session: see the
  help-answers-terminal figures above (before #665: 36 pairs, kappa
  undefined for all; 125/129, kappa 0.734).
  `sessions agreement` has no pooled figure (none existed; the 0.734 of
  the lecture notes was a hand sum of the pair cells, 125/129, which the
  pooled figure reproduces). Tests: `_many_screeners_session` (27 agent
  deciders x 3 agent screeners, 129 records, cells [[6,3],[1,119]] as
  counted from that session), `TestAuditCaptionDoubleScreening`
  (`test_many_pairs_give_one_pooled_figure`,
  `test_the_pooled_table_is_the_sum_of_the_pairs`,
  `test_few_pairs_keep_their_sentences`,
  `test_a_decider_after_the_screen_is_not_compared` (a no-reset change
  after the screen is snapshotted but left out as informed),
  `test_a_record_whose_comparisons_are_left_out_is_not_counted`,
  `test_the_pooled_figure_says_when_copies_count_apart`,
  `test_many_screeners_build_in_latex`
  with the `caption` package, en+sv, marker `latex`).
  #665 tests: review.nw `TestRecordVerdicts` (every verdict listed
  oldest first in the reviewer's A/C/C/B case, a decision without a
  time is newest, a decision in the second of its reset is later, a
  snapshot before its screening, `verdict_by`), agreement.nw
  `TestEveryVerdictItsScreeners` (reviewer's case: three screeners, C's
  latest; an override before the screen is a third screener + show
  line; an adjudication after the screen is left out, also as a later
  snapshot; a screener's own decision after their screening is left out; a
  decision in the second of a screen is not after it; a record reset to
  pending after its screen is screened twice; a human's TUI change keeps
  no machine verdict; a redo after
  the screen is left out while the earlier screening counts; a proposal
  cleared by a reset stays out of machine pairs),
  `TestScreenerVerdicts.test_a_reset_keeps_the_earlier_verdicts`, cli.nw
  `TestSessionsScreen.test_a_coordinators_override_is_a_screener_of_its_own`
  (reset with --by stripped and an empty --by refused, decide, screen,
  show -f json with three pairs; the refusal and the sheet agree for
  each screener, through the CLI).

## A human's review of a machine's call (#764)

The maintainer: "When I review something that a model has already
reviewed, I want the model's kept as a separate decision from mine.
Whenever the reviewer differs, it should not overwrite any such data."
and "I want my such screening to be recorded in addition to the
model's previous one so that we can compare later." Built on
feat-human-d (review.nw `sec:reviewed-call` and "A human's review of a
machine's call as a screening"; agreement.nw "A review of a shown
call").

- **The call** (review.nw): every human writer takes
  `verdict_a_human_replaces(decision, at, by)` before the change and
  `keep_replaced_verdict` after it: `reviewed_call` (an unreviewed
  decided machine call) else `replaced_human_verdict` (#726). The
  record is a `reset_record` with `note = REVIEWED_NOTE` ("a machine's
  call that a human reviewed"), `is_reviewed_call`; kept on confirmation
  too. Writers: cli `record_verdicts` (decide, decide -i's
  `decide_answer_on`, so also decide -i's proposals), tui
  `decide_as_human` (s/T/d, edit, `;`, `edit_proposal`) and
  `confirm_as_human` (C, `;`, `r`).
- **Readers that mean "set back" skip it** via
  `resets_and_replacements(decision)`: `counted_screenings`,
  `ConcurrentHistory`, `mark_redo` (never marks one; the CLI's
  mark-redo count skips it), `relabel_after_reset`, decide's "kept N
  replaced verdict(s)" line, `screenings_summary` (says "N machine
  call(s) a human reviewed, compared as their screeners'"), and the
  samples (`set_back_records` in llm_review.nw, llm-screening.md).
  `record_verdicts` reads it as any cleared verdict (the call's kind,
  name, status, tags, confidence, reason, time, prompt version).
  `sessions show` marks the paper "(reviewed a kept decision by llm)".
- **The human's screening**: `record_review_screening(session,
  decision, status, tags, *, name, at, via, reason, evidence)` records
  the human's verdict as a screening at the decision's time, before the
  change, only on an unreviewed machine call and only when `name` has
  no screening of it since the call (`screened_since_the_call`:
  `counted_screenings`), so the TUI blind verdict and decide -i's blind
  answer stay the only screening. TUI/decide-i: `blind=False`, new key
  `shown="call"` (`SCREENING_SHOWN`, saved when set). `sessions decide`:
  `blind=None`, new via `"decide"`. Evidence: the TUI's `consulted`,
  else `asked_about(paper_id)` (a `PaperReviewApp` method, so the
  review list and decide -i share it; #769, the list since PR #775's
  review: the latest conversation about the paper holding a question
  the model was sent, `kind == "question" and model_calls`, so neither
  an `m` classification nor a question failing before any model call
  counts; found by the paper id of the decision the chat was opened
  on, so on a work's row only the asked copy gets it; tui
  `test_a_question_in_the_list_is_the_reviews_evidence`,
  `test_a_classification_is_no_question`,
  `test_a_failed_question_is_no_evidence`). In decide -i it is passed by
  `record_now` through `decide_answer_on(evidence=)` and cli
  `record_verdicts(evidence=)`; before, a question with the call shown,
  `--show-machine`, left no evidence; `shown` stays "call", the
  evidence's `questions` say the model was asked, and so does
  `answer_record_words`: "... the machine's verdict is shown, and you
  asked the model about the paper. Its call is kept.", the screen's
  paper part drawn again when a question turn ends, `redraw_asked` in
  DecisionApp's `finish_turn`; before, the line kept its words from
  when the paper was asked, also after a question ending a blind
  screening; tui
  `test_a_question_with_the_call_shown_is_the_reviews_evidence`;
  cli `record_verdicts` stores a `dict(evidence)` per copy).
  For a proposal's call (`proposed_in_conversation`) the decision's
  `llm_evidence` replaces any evidence that does not show the proposal
  (`proposal_in_evidence`), so a proposal stored in one run and
  reviewed after a new question in a later run keeps its mark (review
  `test_a_proposal_reviewed_after_a_new_question_keeps_its_mark`). A
  proposal answered in decide -i now takes
  the conversation (it holds the `PROPOSAL_TOOL` call), so
  `screened_on_proposal` still marks it and the machine pairs leave it
  out as they leave out the proposal (`TestModelInTheTUI.kept_call`
  checks `pair_verdicts` is None). A human over a human
  records no screening (#726 path). The reason the TUI asks after a
  change (`ReasonModal`) reaches the screening too (#769):
  `set_human_reason` also sets it on `review_screening_of(decision)`
  (review.nw: a review screening, `is_review_screening`, of the same
  `human_by`, `at == human_decided_at`, and the decision's status and
  tags, the last telling a re-decision in the same second apart; exactly
  one, else None and the words go to the decision only, as a relabel then
  leaves the screenings, #1019), and
  stamps `reason_at` (the merge takes the later stamp's reason, review
  `test_a_stale_save_keeps_the_screenings_reason`, both save orders),
  so a later re-decision by the same reviewer leaves the screening's
  reason (review.nw `test_words_added_afterwards_reach_the_screening`,
  each clause killed alone, tui
  `test_the_reason_after_a_change_is_the_reviews_too`,
  `test_a_batchs_reason_stays_on_the_review`). `r` later on the
  decision of the review updates both too.
- **Pairing (option B via the screening)**: `in_double_screen` is
  unchanged (screenings or `opening_marks`); the pair is the screening
  against the call. One verdict each: the call is held by the
  screening's snapshot and by the REVIEWED_NOTE record, which
  `record_verdicts` dedupes (`_snapshot_key`); the human's decision
  after it is `informed_decision` (same second and `same_screener`). A review
  screening informs only its own reviewer's decisions
  (`informing_screens`, read by `counted_verdicts` and by
  `opens_the_conflict`, PR #767 reviews): bob
  reviews, alice decides over bob, and alice is the second person of
  #726, so the record pairs (llm, bob), (llm, alice) and (alice, bob);
  before, bob's screening made alice's decision informed and two
  people never paired over a model's call; alice's decision opens the
  double screen and resolves neither conflict (it resolved both until
  the second review) (cli
  `test_a_second_person_after_a_review_is_compared`). Tests:
  agreement.nw `TestReviewedCallsCompared` (incl. blind screening plus
  review counted once), tui `test_every_key_keeps_the_machines_call`,
  `test_a_batch_keeps_the_machines_calls`, the proposal tests
  (`TestModelInTheTUI.kept_call` checks one verdict each). A
  REVIEWED_NOTE record without a screening (sessions of the
  pre-screening build, or a writer bypassing the helper) is not
  paired; `sessions show` and `record_verdicts` still list its call.
- **Texts**: `screener_verdicts` marks a review screening
  (`is_review_screening`: `shown == "call"` or via `decide`) with
  `REVIEW_MARK` = the reviewed machine's kind (`reviewed_kind`). The
  report's screener sentence: "a review of the model's call decided in
  Scholar, blindness not recorded" (via decide) or "a review of the
  model's call shown in Scholar, not blind" ("agent's" for agents).
  `AgreementTable.reviews`/`.blind` (`made_how`; a review counts only
  in a pair with a machine screener, so alice vs bob has no review
  note and JSON `reviews` 0), JSON
  `reviews`/`blind_screenings`; the pair note "K of the N records with a
  human's review of a machine's call, not an independent verdict; B
  with a blind screening" (`pair_reviews_note`, `pair_notes`), caption
  `screening_pair_reviews` en/sv; `screening_limits` en/sv: "Only
  records holding a screening (every review of a machine's call
  records one) or two people's decisions are compared"; only a change in an earlier
  version of Scholar leaves no machine verdict; a review screening
  leaves out only its reviewer's later decisions. Swedish keeps
  "granskning" for screening and says "bedömning" for a review.
  The resolution bar stays "the latest screening".
- **decide -i paper screen** ends with `answer_record_words`: a blind
  screening; a screening not blind (asked the model / machine's verdict
  shown, its call kept); "Your screening is recorded; ... the decision
  only"; or a decision only, "the earlier human verdict is kept in the
  paper's history" when the answer keeps it (`earlier_verdict_kept`,
  the rule of `keep_replaced_verdict`: open double screen or another
  person's verdict; "... unless you say it was yours" over an unnamed
  human's verdict until `same_person` is answered; nothing for the
  reviewer's own or unnamed over unnamed). The maintainer's 12
  `--show-machine` answers, 5 on human-decided papers, could not tell.
- **Hiding after a review** (cli.nw `screenings_ending_the_hiding`,
  read by `machine_hidden_from` and by the TUI blind mode's
  `reviewer_screening`): a review screening ends the hiding of the call
  it reviewed only (it must still be in `counted_screenings`); a new
  call after a reset or a forced machine decision is hidden from the
  reviewer again (PR #767 review SHOULD 1; cli
  `test_a_new_call_after_a_review_is_hidden_again`, tui
  `test_a_review_screening_ends_the_hiding_of_its_call_only`). A blind
  screening keeps the #682 rule (`screenings_since_redo`).
- **Tests of the skips** (PR #767 review SHOULD 2): review.nw
  `test_a_screening_saved_meanwhile_stays_counted` (`ConcurrentHistory`,
  both save orders), cli `test_a_relabel_before_the_review_is_shown`
  ("(relabelled from llm to agent, now agent_reviewed) (reviewed a kept
  decision by agent)"), cli `test_mark_redo_does_not_count_a_review`.
- **Side effect**: `verdict_by` finds the model on a reviewed call
  (review.nw `test_the_model_gave_a_verdict_of_a_reviewed_call`); see
  llm-screening.md.

