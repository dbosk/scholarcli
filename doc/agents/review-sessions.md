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
sources united; a DOI-less stored paper met by its DOI copy is renamed,
its paper `one_entry_of(stored, returned)`: versions-copies-renames.md,
One decision per work), and the decision is kept whole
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
restore skips returned ids) and gets a pending decision of its own (no
search link on the record's). A DOI paper under its own DOI is never a namesake.
Record fields → decision: `decision_from_record` (restore too; an
unknown source string stays an `is_unknown` pseudo-member); a record
without a provider gets provider `previous`, like its paper's sources
(the restore gave `""` before).
Tests of this
path need `isolated_registry()` between runs, else what this process
changed and did not save hides the loss. The save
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
**The person's name (`screener.name`, #821).** `cli.screener_name(by,
person=True, otherwise=..., from_file=None)` is the one function that gives a
command the name of the configuration as the default of `--by` (cli.nw
`sec:screener-name`). It returns `by` when given; the setting only when
`person`, `terminal_attached()` (stdin AND stdout) and no variable of
`AGENT_SHELL_VARIABLES` (`CLAUDECODE`, `AI_AGENT`) is set (then one line on
stderr says so, without the value); and prints `as NAME (from your
configuration; ...)` on stderr. Verdicts `from_file` (`--verdicts-file` of
decide and screen) may be somebody else's and never get the name: one line on
stderr says so, decide records no name and screen refuses. `set-abstract
--abstracts-file` is treated alike (no name recorded). `--reasons-file` goes
with a typed verdict and keeps the name. An agent on a PTY without those
variables is taken for the person, also Claude Code's in a new window of a
tmux that the person runs (the window gets the server's environment), and so
is a script run at the terminal: nothing tells them apart.
`unused_name_words()` is the sentence that existing messages about a missing
name add without a terminal (decide's warning, the refusals of screen and
undo).
Callers: `sessions decide` (`person=source == "human"`, and `-i`), `screen`
(`person=as_kind == "human"`), both with `from_file`, `resume`, `search --review` (no `--by`),
`undo` (only when somebody's name is on the decision; one without a name is
taken back as before, and the question says "This is a decision without a
name"), `relabel`, `rescreen --mark`, `retire-search`, `known --add`,
`set-abstract`, `add`, `labels ... --untag`, `reconcile --keep-apart`,
`reset` without `--batch`. NOT: `llm ask` (the name decides what the model is
told), `reset --batch`, `mark-redo`, `withdraw-decision` (it selects), `mcp`
(an agent's), and `export --undecided-by` (a selector, no `--by`). The rule:
the default may say who, never change what is done. `NAME_TABLE` in
test_cli.py holds the list with the reasons; the README prints it
(`names_table`), and a test holds it to the command tree, the code and the
help (`NAME_DEFAULT`), so a new `--by` needs a row. The TUI is told
`name_configured` and says whose name it records and how to be somebody else
(tui.nw `sec:tui-configured-name`).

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
otherwise: the decider's confidence, never a
kept classifier number); with `--source llm` it is refused (exit 2
before loading: a relayed verdict is a new run, and the kept trace
would be read as its); with `--source human` it is only noted (a
human never clears the trace).
**Two confidences** (#579, review.nw `sec:two-confidences`):
`llm_confidence` is the number of whoever decided, an agent's too, in
every stored file; `classifier_confidence` is the classifier's own in the
earlier call an agent's decision keeps (`--keep-trace`), None otherwise.
Ask with the functions: `machine_confidence(d)` = the decider's (TUI
list, `~n`, `llm sample`, examples, audit table, `paper_info`, MCP,
`decision_trace`'s decider), `classifier_confidence(d)` = the
classifier's, None when the file cannot say (an agent's decision over a
kept trace with one number, stored before the field or saved since by an
older scholar: the agent's; a correction of it says so on stderr).
`relabel_source` from `llm_reviewed` puts the classifier's number there; from
`llm` the number is the decision's own and stays the decider's. It
notes `llm_confidence` in its record, by which a file that an older version
relabelled is read (`as_relabelled`). Not in `LLM_AUDIT_FIELDS` (in
`MACHINE_AUDIT_FIELDS`: cleared, in a reset's trace); in
`decision_verdict` it shares `llm_confidence`'s place, a pair when set
(kept baselines compare by place); `take_verdict_of` takes both. CSV:
`llm_confidence` as stored, `classifier_confidence` before `paper_id`. An
older scholar drops the field on its save: missing, never wrong, so
`SESSION_FORMAT` stays 2. `sessions show`
marks a decision whose `llm_model` is set but whose source is not
`llm`/`llm_reviewed` (`cli.earlier_classifier_trace`;
`CLASSIFIER_SOURCES` duplicates `llm_review.LLM_SOURCES` so `show`
does not import llm_review and its caches, a test keeps them equal)
with "(llm trace: earlier classifier call)" and JSON `"llm_trace":
"earlier classifier call"` (key absent otherwise); with two confidences
the mark adds ", of confidence 0.4; the agent's is 0.75" and the JSON
`agent_confidence` and `classifier_confidence`. The
per-decision CSV shows the kept trace in its classifier columns (#281,
see LLM Screening Record).

A machine
`decide` never replaces a decided
paper whose source is `human`, `llm_reviewed` or `agent_reviewed`:
the batch is refused unsaved (exit 2, each conflict named) unless
`--force`, which since #718 keeps the human's verdict and review record
in a replaced-verdict reset record and names each replaced human on
stderr (screenings-agreement.md, #682/#718). A human `decide` over
another human's decision needs no flag and since #726 keeps the
first verdict the same way when the names differ (`--by`; the
TUI's reviewer name); a decision without `--by` over a human's
prints one warning asking for `--by`, and one with `--by` over an
unnamed human's is refused (exit 2, nothing written) unless
`--same-person` or `--other-person` (either without `--by` or with a
machine `--source`: exit 2); the TUI and `decide -i` ask once
per session (screenings-agreement.md, "Several human verdicts"). When `decide` changes a record's status, only its old
category tags (`AUDIT_CATEGORIES`) are dropped before the new `--tag`s
are added (`review.tags_after_status_change`, #177); themes,
motivations and notes stay (dropping motivations lost themes on
keep→discard→keep). Same status: tags append as before, except that a
`--tag` in `AUDIT_CATEGORIES` also drops the old category tags (#195,
`review.tags_after_decision`: a record holds one category).
`--untag TAG` (repeatable) removes tags first, from every selected
record (machine sources too; the `--force` guard is unchanged); a tag
no selected record had is named once on stderr, not an error. A discard
still needs a `--tag` on the command line. The review TUI's discard
dialog does the same since #746 (maintainer 2026-12-14: both keep the
themes): every discard dialog (`d` in the list and on the paper screen,
a collapsed work's row, `;`) goes through `discard_dialog` (tui.nw
`sec:tui-discard-themes`), which ticks every carried tag
(`discard_carried(d)` = `decision_tags(d.tags, d.status != DISCARDED)`,
what decide keeps: a keep's themes, a discarded paper's motivations and
category; over the decisions `label_hider` does not hide). The kept
papers' labels (`discard_themes`/`own_themes`) come first, each marked
with its declared kind (`kind_words`: "(theme)", "(inclusion label)", "(no
declared kind)"; #957), and are no motivation (the converse of #195, as decide's own
`--tag` rule). The answer is a `DiscardTags(chosen, carried)`;
`.given` = the ticked tags no picked paper carries (decide's `--tag`);
`.of(d)` = `tags_after_decision(d's own ticked carried tags in d's
order, False, given)` + given (= decide's `decision_tags` with unticked
carried tags as `--untag`): a given category replaces d's carried one
and `bears-on-claim` (#762; before, the dialog kept both and
`decide_as_human` refused two categories). The dialog's requirement is
decide's: a given tag (`bool(given)`, one condition for all papers;
#762: a re-discard with only the paper's own motivations ticked was
accepted, now refused as `--discard` without `--tag` is; `C` confirms a
machine's discard as it stands) (`TagSelectionModal(accepts=...)`;
refusal `DISCARD_EACH_REQUIRED` for several, `DISCARD_AGAIN_REQUIRED`
for one discarded paper, `DISCARD_THEMES_REQUIRED` for a kept one with
themes; help line `DISCARD_NEW_NOTE` via the modal's `help_note` when
the ticked carried tags hold a motivation or a paper in sight is
discarded, PR #766 review). Gap, on purpose: the list TUI cannot record
"I agree with another human's discard as it stands" (`C` confirms only
unreviewed machine decisions, `source.is_unreviewed`); use
`sessions decide --discard --tag <held>` or `sessions decide -i`. A tag one picked
paper holds (theme or motivation) cannot be given to the others in the
same batch. Before the PR #761 review the batch ticked the tags every
picked paper shared and carried only themes, so a discarded paper's own
motivations were lost (the CLI keeps them) and a category every kept
paper shared was ticked; the `ticked=` argument and `own_motivations`
are gone. Exception: `ctrl+t` "edit" of a model's discard proposal
(`edit_proposal`) has its own dialog: `apply_llm_decisions` replaces the
tags with the model's first. The old category of a keep is not ticked
(decide drops it). `decide -i` too (PR #761 review): its carried-tags
checklist preselects to drop only a DISCARDED record's tags on a
changed status (`dropped_by_default`, cli.nw; #195), not a keep's
themes on a discard; hidden (`unseen`) tags stay preselected. More than one category among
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
confirmed/changed table (`machine_review_rows`, LLM and agent apart;
since #635 the classifications the model proposed in a conversation get
rows of their own, "LLM proposed in a conversation confirmed/changed",
and the LLM rows count the classifier's calls alone,
`review_outcome_rows`).
Labels come from `review.DECISION_SOURCE_LABELS` /
`decision_source_items` (decided papers only).

**Every verdict has its time (#1008, review.nw `sec:time-of-a-verdict`).**
`stamp_verdict(decision, at=None)` stores it in the field of the source's
owner (`human_decided_at`, `agent_decided_at`, `llm_decided_at`), with or
without a reason or a name. It is the only function that assigns these fields
(`test_only_stamp_verdict_stores_the_time_of_a_verdict`); its callers are
`record_verdicts`, `record_human_decision` and `apply_llm_decisions`. Before,
`sessions decide` gave a machine's verdict a time only with a reason. Older
verdicts stay without one; nothing fills it in. A time is no record of a
reason, a name or evidence: ask those fields. Copies are compared by
`copy_verdict`, which leaves out the time of a machine's verdict with neither
a reason nor a name (`without_bare_times`), of the verdict that stands and of
those in the `trace`s of its `resets`. So two copies that an agent kept in two
runs still fold, also after a person, another machine or a reset took both in
one run; two resets at two moments still tell copies apart. The fold keeps the
later one whole (`later_verdict`), its time with its `agent_evidence`, as a
repeat by `sessions decide` does; evidence that is dropped is one line of
information in the log. The survivor keeps its own history.

**Agent reasons (#249).** `ReviewDecision` has an agent trace,
`agent_reason`, `agent_by`, `agent_decided_at` (UTC ISO, for every
verdict since #1008, see below), named once in
`review.AGENT_AUDIT_FIELDS` (`agent_audit_of`; load, `decision_state`,
concurrent merge and `is_unscreened` use it; the append keeps the
decision whole; saved only when set, `agent_audit_data`) and
registered in `MACHINE_AUDIT_FIELDS`, so every later machine `decide`
clears it; `--keep-trace` keeps only the LLM fields and clears the
agent's. A human decide and `sessions relabel` keep it; `sessions
reset` clears it and keeps it in `resets[-1]["trace"]`; since #665
that cleared verdict stays its screener's verdict in agreement
(`review.record_verdicts`, screenings-agreement.md), whoever
`sessions reset --by` names (stripped; empty refused, exit 2), and a
screener who decided a paper, in a cleared decision too, may not
`sessions screen` it (`verdict_by`; their own screening may be
recorded again). A human's review of a machine
call (TUI, decide, decide -i, file row) still writes the human's
status and tags into the decision (`mark_as_reviewed`), but since #764
the call is kept in `resets` (`REVIEWED_NOTE`) and the human's verdict
is recorded as a screening too (`record_review_screening`), so
agreement pairs the two (screenings-agreement.md "A human's review of a
machine's call (#764)"); the decision (status, report, audit table)
stays the human's. `decide
--source agent --reason TEXT [--by NAME]` gives every selected record
that reason, `--by` (None if not given, never guessed) and one
`utc_now_iso()` per run. `--reasons-file F` (lines
`ID<TAB>REASON[<TAB>CONFIDENCE]`; ID = session paper id or decision id
(`d:...`), else a DOI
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
reason optional (`human_verdicts_layout()`, and `human_reasons_layout()` for a human's `--reasons-file`: empty is none given, which keeps a human's own reason on a verdict decided again, and `-` replaces it with `-`; session-corrections.md "A blank reason and a dash"), a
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
the confidence on that machine's part, on both machines' when stored
apart (#579; a human part never has a
confidence); `confirmed` = reviewed source, decided, `is_example`
False; `parts` = every kind with any field set plus decider/machine
(an earlier classifier call under an agent's `--keep-trace` is a part,
not the machine). `.reason` = decider's words, else (confirmed) the
machine's; `.batches` = distinct part batches. Used by
`verdict_screener`, `stored_batch_check`, `sessions reset --batch`
and the reason count. **Decided without a reason** (author's rule):
reason = `reason_tags(tags)` (not `AUDIT_CATEGORIES`, not a key of
`AUDIT_STRINGS["en"]["notes"]`, not the label of a chain, below) or words.
`decision_reason_counts` →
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
fits, then `BEARING_EXCLUSION_ADVICE`); `categories_held(tags)`
(reads the tags folded with `label_keys` since #847: the review TUI
gave typed labels unfolded and `Qualifies-Claim` beside
`supports-claim` passed; the tag dialog's `_add_and_select_tag` folds
a typed label too, so it selects the listed label instead of adding a
second entry; `changes_the_verdict` reads the given tags folded),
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
it (`--untag`, unticking it in a TUI dialog) is a change; the TUI's
quick keep (`s`; `K` before #618) leaves a kept record's tags
(`quick_keep_tags`; pending/discarded get none), so it is on an
unreviewed machine keep a confirmation with the same stored fields as C
(pinned; before, it cleared the tags and every agreeing quick keep
counted as changed); other tags or the human's own reason with status and category
as stored stay a confirmation (the author was asked about the category
only). A change: `is_example` True, so `decision_trace(...).confirmed`
False, the machine's reason no longer stands for it (counts as tags
only without the human's words in `decision_reasons`), the report's
confirmed/changed counts follow. **TUI:** the eight handlers (s, T, d,
C on list and detail screen) call `PaperReviewApp.decide_as_human(d,
status, tags)` (None = refused: notification, timeout
`RULE_NOTICE_TIMEOUT` 15 s, nothing stored, detail screen stays; else
whether a decided record's status or category changed, machine's or
human's, which opens the prompt; a human's decision decided again with
the same status and category keeps `human_reason` unless
`decided_by_another`; since #734 a decision a human made or reviewed
becomes the deciding human's own through `review.take_as_the_humans_own(d,
changed)`, called by the TUI (so also `;` batches) and by `sessions
decide`'s human branch alike: source → `human`, and a reviewed machine
decision whose verdict changes turns `is_example` over (a changed
confirmation now differs from the machine's call: True; a changed
correction: False, since the machine's own call is not stored); a
human's own: flag kept, so the flag freezes after the first take-over.
Maintainer's decision (PR #745 review): a decided `llm_reviewed` /
`agent_reviewed` decision decided again **unchanged** (same status and
category) keeps its reviewed source and flag: bob re-affirming alice's
confirmation of m-1 reads as bob confirming m-1 (the human record names
bob, it stays in the report's LLM confirmed / LLM changed rows); this
changed `sessions decide --source human`, which used to make every such
decision `human`; a pending one still becomes `human`; `is_confirmed` (#593) reads the source only, so the example pool
is the same either way, the flag only ranks corrections first;
pinned by tui `test_the_tui_and_the_cli_leave_the_same_decision`
(a change and an unchanged keep, flag clear and set; the reset records'
`human` compared without `human_decided_at`) and review
`test_a_human_takes_a_reviewed_decision_as_their_own`; the export's
rows (`machine_review_rows`) after such re-decisions on both ways (four
m-1 calls alice reviewed, confirmed 2 / changed 2, become 1 / 1) by tui
`test_the_export_counts_what_both_ways_leave` (#757); before,
bob's discard over alice's confirmation of m-1's keep stayed
`llm_reviewed`, flag clear, and read as a confirmation) or
`confirm_as_human(d, reason=None)` (refused on
a stored misfit pair or two categories: it would become the human's;
otherwise exactly as before, pinned field by field). Key `r`
(both screens) → `ask_reason` → `ReasonModal`: the machine's reason
(trace machine part), the human's present one, `earlier_reasons`
(humans' `human_reason`, most used first, `REASON_CHOICES` = 5; Tab
then Enter picks), an input (Enter; empty or Escape leaves the reason).
Pending → "Decide first ..."; human/reviewed → `set_human_reason(d,
words)` (review.nw: only `human_reason` changes; who, when, via, batch,
source, tags, `is_example` as stored), refused with "Decided by <name>:
to give your own reason, decide it again (s, T or d)" when the TUI has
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
bears on the claim. `bears_tag_problem(status, tags)` reads the tags
folded, so `Bears-On-Claim` is the mark (#815; before, another case was
refused: "the mark is written bears-on-claim, not X"); it refuses the
mark on a keep, beside a
category, beside a tag about the record
(`AUDIT_RECORD_CRITERIA` no-abstract/insufficient-information/
dataset-record/no-abstract-title-only (the last two since #678) or an
`AUDIT_VERSION_NOTES` note, anywhere among the tags: "...cannot go
beside X: it is about the record, not a judgement of the work, so it
cannot mark the work as bearing"; beside no-abstract-title-only (a
record criterion that is also a note) "...: it judges the record, not
the work, so ..." (#678 reworded both from "the work was not
judged"); otherwise the caption counted it as bearing while the tier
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

## A DOI that a person types (#867)

- `scholar.typed_doi(text)` is the one reader: bare, `doi:` (a blank after
  it too), `doi.org/...` with or without scheme, `dx.`/`www.`; an address's
  percent-escapes decoded once; case kept; no judgement (what is no DOI
  comes back stripped). `typed_paper_id(text)` = `doi:` + its lower case,
  else the text.
- Every `--doi` is made by `cli.doi_option(help)` (Typer `parser=`), so a
  command sees only the bare DOI. Never write `typer.Option("--doi")`:
  `TestTypedDoi.test_every_doi_option_uses_the_one_reader` walks the
  program and fails. The 14: enrich, pdf (import), llm classify, llm ask,
  sessions add, chain, decide, explain-miss, relabel, reset, screen,
  set-abstract, undo, withdraw-decision.
- Where a DOI or something else may stand: lines of files
  (`decisions_named_by`), `reconcile --keep-apart`, `notes show`, `prov
  found-via`, `sessions known`/`sessions check --known` (`_known_doi`), the
  sources of `pdf` (`extract_doi`), the ids of `llm classify --ids`
  (`listed_paper_id`) and of `pdf fetch --session` (`session_id_of`).
  Nothing (empty or blanks) given to `notes show` or `prov found-via`
  finds nothing. `decisions_by_doi_and_id` keys by
  `Paper._normalize_doi`.
- Not a person's: what models name (llmtools' own lookup).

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
(label → meaning). Built-in meanings, in ONE place
(`review.BUILTIN_LABEL_MEANINGS`, derived; never stored; a session's
own meaning overrides; `label_meaning(session, label)`), of three
sorts (#793, maintainer 2026-12-17):
- **Default labels** `review.DEFAULT_LABELS` (label → `DefaultLabel(kind,
  meaning)`): inclusion `supports-claim`, `qualifies-claim`,
  `computable-data` (maintainer 2026-12-18: a data set from which the
  review's results can, or may, be computed; kept for a second look,
  which adds supports-claim/qualifies-claim or turns it into a discard
  under the criterion that says why; no category, not in the audit's
  four; offered on a keep by `categories_offered`); exclusion
  `adjacent-subtopic`, `off-topic-false-hit` (kept two: the caption
  counts false hits = query noise apart from adjacent hits), `no-fulltext`
  and `no-abstract-nor-fulltext` (new), `insufficient-information`
  (redefined: the full text was at hand but is still too unclear to say
  whether the work bears on the claim); theme `dataset-record` (was an
  exclusion criterion, #678; a discarded data set needs a criterion of
  its own; its meaning states the data-set rule: kept when the results
  can be computed from it or when uncertain (computable-data), discarded
  with the criterion that says why when they cannot; no exclusion label
  of data sets). Each meaning says when it applies and which neighbour takes
  what it does not cover; all pinned word for word
  (`test_every_default_label_with_its_kind_and_meaning`).
- **Former defaults** `review.FORMER_DEFAULT_LABELS`: `no-abstract`,
  `no-abstract-title-only` (covered by the new exclusion labels; meanings
  kept so the decisions holding them still read, until a rescreen
  (`sessions rescreen`, phase 3, reason `former-default`) migrates
  them; no kind). `no-abstract` is listed under "No longer
  defaults"; `no-abstract-title-only` is one of Scholar's notes, so it
  is listed under "Notes and marks (no kind)", with the same "No longer
  a default" mark.
- The **mark** `bears-on-claim` ("Mark: the paper bears on the claim, but
  the exclusion criterion beside it keeps it out."; no kind).
**Phase 2 reads the kinds** (below, "Rules of the kinds");
`bears_tag_problem` still reads
`insufficient-information`/`dataset-record` as record criteria
(`AUDIT_RECORD_CRITERIA`); the audit table and its ranking read the
kinds since phase 4 (exports-latex.md), so there a stored discard
tagged only `dataset-record` has no criterion; `sessions check-rules`
lists it and `sessions rescreen` takes it up (reason
`dataset-record`, below). **What phase 1 changed
elsewhere** (every reader of a meaning reads the new built-ins; review.nw
`sec:label-meanings`): `labels_outside_glossary` (decide `--source
agent|llm`, `screen`, `--strict`) accepts
`no-fulltext`/`no-abstract-nor-fulltext` without a definition, and
`decide -i` asks no meaning for them; llmtools'
`label_examples`/`told_meaning` tell the model the new meanings;
`define_label` refuses a proposal of either name. `label_fit(label,
kinds=None)` (phase 2) words the fit from the declared kind
(`LABEL_KIND_FITS`: inclusion "An inclusion label: a kept paper needs
one, and a discarded paper may carry one beside its exclusion label.",
exclusion "An exclusion label: a discarded paper needs one, and a kept
paper cannot carry one."), "" for a theme, a former default or an
undeclared label, and the mark's own words (a discard without a
category beside a criterion that judges the work); `label_entry` passes
the session's kinds. Before phase 2 it read `STATUS_CATEGORIES` and the
record criteria. An empty meaning
is refused by `sessions labels`/`decide -i` and dropped on load and
by `read_label_vocabulary`; `glossary_meaning` reads the glossary
first (no `or` fallback). An agent's or classifier's labels given to
`decide`/`screen` are checked against it (`labels_outside_glossary`,
#562, decision-checks.md "Glossary check"; `no-fulltext` and
`no-abstract-nor-fulltext` are known since #793 as built-ins). Wherever a
built-in meaning is shown (`labels` listing, the `-i` glossary and
category list) it is marked "(built-in; define this review's own with
`scholar sessions labels S define TAG "..."`)", JSON `"builtin": true`;
`--undefined` still counts a built-in meaning as a meaning.
`label_uses(session)` counts decided decisions per kind of use
(`LABEL_KINDS`: category, theme, criterion, motivation; tags folded): a
category anywhere; on a keep a theme by the synthesis's rule
(`theme_labels`: declared theme or no declared kind, never a category,
note or mark; #812; a label `unthemed` is a label like any other since
#814), else a `criterion` (an
inclusion/exclusion label on a keep, before #812 counted as a theme);
any other tag on a discard a motivation (pending left out). The same
rule gives `ReviewSession.theme_counts` (so `sessions show` text and
JSON `themes`, `list_all_themes`, the sample's counts; a label whose
kinds are in conflict is read there as undeclared,
`without_label_conflicts`), `themes show` (`theme_papers_and_others`:
a session's papers only where the label is a theme there; for each
session whose kept papers hold it as a category, note or an
inclusion/exclusion label, one dim stderr line "In S, X is ..., not
a theme: its papers there are not listed."), the TUI keep
dialog's order (`tag_choices`: themes first, then the other labels on
keeps, so nothing offered before is lost) and `complete_theme_label`
(`llm synthesize -t`; the group without a theme is no label and is
not offered since #814: `--without-theme`); `decide -i`'s keep
checklist offers themes and criteria on keeps. `theme_labels` lives in
review.nw; llm_review imports it (`synthesis_themes` is
`theme_labels`). Storage and merge:
session-integrity.md.

**The label of a chain** (#1003; `snowball-cites`, `snowball-refs`, the
values of `SNOWBALL_TAGS`; versions 1.0 to 1.12 wrote `snowball-cite`,
which is read as the first and never written or rewritten: ask
`CHAIN_LABEL_DIRECTIONS`, all spellings with their direction, not
`SNOWBALL_TAGS`, which is what new records get) says how a paper was
found, nothing of the paper. Every reader that takes the labels for what
was said of the paper goes through `given_labels(tags)` (review.nw), the
labels without those of a chain: no theme, motivation, reason,
criterion, example or offered label (audit table, report's lists,
synthesis, `decision_reason_counts`, `example_candidates`,
`_collect_available_tags`, the TUI's `own_themes` and `tag_choices`,
`match_work`'s category). `chain_labels` is the other half. It is still
stored, shown (`sessions show`, TUI, CSV), searched (`~Y snowball`,
`papers_with_tag`), completed for `--untag`, counted under `chain` in
`label_uses` ("Given by a chain" in the listing by use). A
classification and the TUI's quick keep drop it (`sessions decide` keeps
it), so it does not answer "did a chain add this paper":
`chain_added(decision)` does (provider `snowball` among the
providers, or the label; a chain's origins alone are not enough, a held
paper that a chain found again gets them too), and
`chain_directions(decision)` says in which direction (the label, else
the origins of the first round, else `[]`: the TUI's keys record no
origins). Its one reader is the report's list "Papers Added via
Snowballing" (exports-latex.md). In the report a paper with that label
alone is under "Papers without a theme" or "Papers without a motivation"
(the second is new: before, a discard without a label was in no section
when another discard had one). A new reader of `tags` calls
`given_labels`, and joins `TestTheLabelOfAChain.readings`, which
compares two sessions that differ in that label alone.

**Kinds** (#793 phase 1 of 4; review.nw `sec:label-kinds`): every label
has one declared kind, `inclusion`, `exclusion` or `theme`
(`DECLARED_LABEL_KINDS`); a concept that is both a theme and a reason to
discard is two labels (`ml`, `ec-not-ml`). `label_kind(session, label)` /
`declared_kind(kinds, label)` → (kind, "session"|"default"): the
session's own (`ReviewSession.label_kinds`, label → kind or `"dropped"`,
`DROPPED_DEFAULT`), else the default's; found like a meaning
(`stored_label_name`, folded, #815); None for an undeclared
label, a dropped default, and Scholar's notes, the mark and the labels of
a chain (`outside_label_kinds`, casefolded, as `NOTE_TAGS`): they describe
the record or qualify a criterion, never a verdict, so no kind can be
declared for them. A kind equal to the default's is not stored
(`changed_label_kinds`), so a changed default reaches every session.
Kinds are stored under folded names (`folded_label_kinds` on load and
merge; agreeing spellings fold to one, disagreeing ones are a conflict
kept as written, #815, below). A
dropped default keeps its meaning (decisions still read) but leaves
`declared_label_kinds`; giving it a kind restores it. At least one
inclusion and one exclusion label must remain (`missing_label_kinds`,
`LABEL_KINDS_A_SCREEN_NEEDS`; the classifier needs both and refuses
to screen without them since phase 3, `label_kinds_refusal` in
llm_review.nw): `sessions labels` refuses a change that takes the
last of either; a merge may still reach none (two concurrent drops),
which the listing reports. `suggested_label_kind(uses)`: on keeps →
theme, only on discards → exclusion, on both → theme + flag.
Phase 3: the classifier's prompt (inclusion/exclusion apart from
themes, refuses without one of each) and the rescreen of former-default,
`dataset-record`-only, old `insufficient-information` and "kept:
adjacent" decisions (from `decisions_breaking_label_rules`); phase 4
(built): the audit table's Decision column, whose rule-break count is
`label_rule_breaches` with the guess (below, "Rules of the kinds").

**Rules of the kinds** (#793 phase 2; review.nw `sec:label-kind-rules`,
`sec:label-rule-check`): a keep carries >= 1 inclusion label and no
exclusion label; a discard >= 1 exclusion label and may carry inclusion
labels ("discarded: supports-claim, no-abstract-nor-fulltext" valid;
"discarded: supports-claim" alone and "kept: adjacent-subtopic" not).
Themes, notes, the mark count for neither. Of the categories only the
deciding (last) one read as inclusion or exclusion counts
(`deciding_labels(kinds, tags)`; stored keeps hold two after a change of
mind, `[adjacent-subtopic, supports-claim]` keeps the rules; a category
declared a theme replaces nothing). A label WITHOUT a kind (old
sessions, undeclared, dropped default) counts as no criterion: a keep
with `supports-claim` + undeclared `loops` passes, a discard resting on
undeclared `ec-pop` is refused and told to declare it (neither the
suggested kind, a guess, nor refusing every undeclared label).
The helps of `decide`, `screen` and `check-rules` state these rules in the
same sentences (`TestTheRulesInTheHelp`, #866); a change goes in all three.
`label_rule_breaches(kinds, status, tags)` -> names from
`LABEL_RULE_BREACHES` (`keep-with-exclusion`, `keep-without-inclusion`,
`discard-without-exclusion`; kept-adjacent alone breaks both);
`label_rule_problem(kinds, status, tags, session_name)` -> sentences
saying what to add/remove, listing the session's labels of the kind,
then (unless the only breach is keep-with-exclusion) "X has/have no
declared kind; declare the kind of a label meant as one: scholar
sessions labels S kind LABEL KIND."; `labels_of_kind`,
`undeclared_labels`. `decision_refusal(status, tags, named_by, *,
session, kinds=None)` (session REQUIRED since phase 2): two categories
first, then the rules (the old `unfitting_category` step is gone from
it), then `bears_tag_problem`. Enforced in `sessions decide` (every
source, `--keep/--discard` and every verdicts-file row, on the record
after the decision via `category_refusal(..., session=, kinds=)`; the
verdicts file's own row check `<<refuse verdicts without a fitting
category>>`, `batch_uses_categories`, `refused_category_rule` and
`fitting_category_rule`'s `named`/`batch` forms are gone), `decide -i`
(through `decide_answer_on`, kinds of the answer's new labels
included), every TUI path (`decide_as_human`, confirm `C`, batch `;`,
blind verdict, `r` on an unreviewed machine decision, `ctrl+t` edit of
a proposal, blind `decide -i`) and `sessions screen` (every verdict,
every `--as`: `verdicts_refused(given, session)`, which asks `decision_refusal` of each verdict (#858),
`LABEL_RULES_LINE`). The advice after a refusal adds "A stored
exclusion label stays on a keep unless --untag removes it." when a keep
would keep a stored exclusion label, and "A stored category stays
unless --untag removes it." only when the stored category is what
breaks a rule (`stored_category_breaks(kinds, status, tags, stored)`:
one of two categories, a keep's exclusion category by
`deciding_labels`, or beside `bears-on-claim` on a discard that keeps
the rules otherwise; #800: a discard under `supports-claim` alone,
decided again so or with `--tag bears-on-claim`, no longer gets
it). **Labels in use without a kind on a refusal (#799)**:
`undeclared_in_breach(kinds, status, tags)` (cli.nw, the labels
`label_rule_problem` names as undeclared: a rule broken other than
keep-with-exclusion alone, not two categories) fills
`DecisionRefused.undeclared` in `category_refusal`; `decide -i` asks
their kinds (above, "Deciding a paper yourself") and so does the review
TUI's `decide_as_human` through `kinds_asked(status, tags, refusal,
retry)` on the paths with a `retry` (`s`, `T`, `d` on the list and the
paper screen): one `ChoiceModal` per label (`kind_question`,
`kind_keys`), answered -> `apply_label_kinds(session, given)` then
`retry()` (saved at the end of the run). Both stop asking once the
kinds given let the decision pass (decide -i: `rules_refuse` =
`category_refusal` with `answer_kinds`; review TUI: `decision_refusal`
with the kinds given), and Escape skips one label keeping earlier
answers; no kind given -> nothing declared, the refusal shown (PR #803
review). A label skipped is not asked again by the `retry` of the same
decision (`skipped_kinds`, #806); the next key press asks it again.
Not asked (no retry): `;`, `C`, the review TUI's
blind verdict, `ctrl+t` edit of a proposal. Never a guessed kind
(`suggested_label_kind` is not used). **A keep over a discard keeps an
undeclared label silently no more (#800)**: `undeclared_kept_lines(
decisions, verdict_of, untag, session)` -> one line per record turned
from discarded to kept that keeps labels without a kind from the
discard (not those the decision names itself), ONE LINE PER LABEL
(papers named up to `MAX_PAPERS_NAMED` = 3, else counted): "X has no
declared kind and stays on ID, which a keep turns from discarded: if X
is declared an exclusion label, the keep would break the rule that a
keep carries none. Declare its kind (scholar sessions labels S kind X
KIND) or remove it (--untag X)." `kinds=` (default the session's):
`decide_answer_on` passes `answer_kinds(session, answer)`, so a kind
just declared in decide -i is not called undeclared. Printed by
`decide` on stderr before recording (also `--dry-run`, `<<warn of
undeclared labels a keep takes over from a discard>>`) and added to
`decide_answer_on`'s warnings (decide -i); recorded all the same (exit
0). `TestSessionsCheckRules.test_an_old_session_loads_and_
saves_byte_for_byte` reads `tests/data/sessions/old-rules-scholarcli-
1.30.json`, written by scholarcli 1.30's `save_session` (no
`label_kinds`) through `doc/eval/label-rules/write_old_session.py`
(refuses to run without `SCHOLAR_DATA_DIR`), and checks it saves byte for byte and check-rules reads
it; `test_the_keep_dialog_ticks_what_the_keep_stores` (tui.nw) drives
`T` on a discard on the list and the paper screen with no other keep
(ticks = `keep_ticked`, Enter stores them). `T`'s four dialogs list
the record's own labels (a batch's/work's shared ones) beside
`tag_choices(True)`, so no tick is dropped (PR #803 review: a
discard's `loops` was neither listed nor ticked when no keep held it).
`TestThePicks.test_the_batch_keep_dialog_lists_the_labels_it_ticks`
covers the batch's (`;` then `T`); the work's has no test yet (#806).
`TagSelectionModal` itself still drops a tick on a label it is not
offered: decide -i's `ask_answer` relies on it to untick a refused
category on the re-ask (listing every tick looped that refusal). **A keep drops a discard's
exclusion labels** as it drops a category (`unfit_on_keep(kinds,
status, tags)` -> the stored exclusion labels when the verdict is kept;
`decision_tags(..., unfit=)`/`tags_after_decision(..., unfit=)` drop
them only on a status change; passed by `record_verdicts`,
`category_refusal`, the TUI's `carried_over`/`tags_after_answer`/
`carried_tags` with the session's kinds), so overturning a discard
needs no `--untag`; a same-status keep keeps them (and is refused
until `--untag`). Consequences: `decide --keep` with
no inclusion label (e.g. the TUI's quick keep `s` of a pending paper
or a discard, in the list, the paper screen, a batch `;` and blind
mode alike; a keep with themes only) is refused, and the reviewer keeps
with `T` and an inclusion label; `T`'s dialog ticks a non-kept record's
tags without its exclusion labels (`keep_ticked`, tui.nw, for one
paper, a batch and a work), so the label `decide --keep` would leave
behind is not ticked; `--source llm --keep --tag
adjacent-subtopic` (allowed by the classifier's fit) is refused.
`keeps_not_bearing_lines` (#773's warning on a keep left with
adjacent/off-topic) is removed: the rules refuse such a keep. The
batch check's `exclusion-label-on-keep` (decision-checks.md) reads the
session's kinds (`keep_excluding_labels(kinds)`, `batch_findings(...,
kinds=)`, `answer_warnings(..., kinds=)`), so in practice it now finds
only `no-abstract` (the former default, no kind) and the mark. Test
fixtures (cli.nw) declare the kinds of their own labels
(`TEST_LABEL_KINDS`, a copy per session: `ml`, `loops`... inclusion,
`off-topic`, `no-abstract`... exclusion); the TUI's test classes each
declare theirs (`KINDS` of `TestDecideInTheTUI`,
`TestHumanDecisionInTheTUI`, `TestBlindReview`, `TestTheListsKeys`,
`TestThreads`, `TestAgentDecisionsInTheTUI`) and keep with `T` and an
inclusion label typed (`KEEP`, with the Tab: the dialog lists the
record's own labels, so it opens on its list; `KEEP_IN_THE_FIELD` is
gone).
`STATUS_CATEGORIES` is no longer a table of its own: since phase 3
(#802) it is derived from the default kinds (a keep takes the default
inclusion categories, a discard the default exclusion ones), and the
prompt states the rules of the kinds (`_label_rules_text`, llm_review.nw)
instead of a table of categories per verdict (`_category_status_rule`
is gone). `unfitting_category`, `fitting_categories`,
`fitting_category_rule(whose)` and
`verdicts_without_a_fitting_category(given)` read it and serve only a
relayed classifier (`decide --source llm` pre-load checks) and `screen
--as llm`; `category_misfit_message` is gone. `BEARING_EXCLUSION_ADVICE`
unchanged. The mark `bears-on-claim` stays valid (stored and new),
still refused beside a category (an inclusion category on a discard
says which way it bears) and beside a not-judged tag; an inclusion
label is not refused there (maintainer's example). The audit already
counts both as excluded although bearing (`excluded_although_bearing`).
The classifier's answers: `parse_llm_response(..., label_kinds=)`
(`<<check the answer against the rules of the kinds>>`, llm_review.nw
`sec:classifier-kind-rules`): a breach is a `category_problem` (retry,
then withheld). Since phase 3 in every session (the prompt offers the
labels by kind and states the rules; `STATUS_CATEGORIES` follows the
default kinds, so the table no longer lets a keep take
`adjacent-subtopic`; llm-screening.md, "Labels by kind in the prompt");
the proposal check of llmtools passes `session.label_kinds` too.
**Stored decisions are never refused or rewritten**:
`decisions_breaking_label_rules(session)` -> `LabelRuleBreach(decision,
breaches, undeclared)`, `label_rule_breach_counts(found)`, read by
`stored_decision_kinds(kinds)` (a dropped default keeps its default's
kind for stored decisions, as the audit table reads it; a NEW decision
may not rest on one); the audit table's warning counts the same rows
less the guessed discards (`audit_rule_breaches`, exports-latex.md);
`scholar sessions check-rules S [-f json]` (cli.nw
`sec:sessions-check-rules`, read-only, exit 0; exit 2 bad `-f`, 1 no
session): "N of M decided record(s) break the rules ...", counts per
breach, one line per record (`ID (title): status: tags -- breaches`),
"Labels without a kind on them: x (n)", the rules and the `kind`
command; JSON `{decided, breaking, counts, labels_without_kind,
decisions: [{paper_id, title, status, tags, breaches, undeclared}]}`.
`SESSION_FORMAT` stays 2 (argued in review.nw `sec:label-kinds`: phase
2 stores nothing new; phase 1 reads/writes `label_kinds`; only a
pre-kinds version drops them, and then a refusal names the label and
check-rules lists the records).

**The rescreen (#793 phase 3**, review.nw `sec:rescreen`, cli.nw
`sec:sessions-rescreen`): `rescreen_set(session)` ->
`RescreenEntry(decision, reasons, protected)`; `rescreen_reasons(decision,
labels)` (works on any object with `status` (enum or value) and `tags`,
so a file scan can use it), keys of `RESCREEN_REASONS` in order: the
three breaches, `guessed-criterion` (`audit_guessed_criterion`),
`dataset-record` (any decided record holding it), `former-default`
(`no-abstract`, `no-abstract-title-only`), `changed-meaning`
(`insufficient-information`). A discard by `no-abstract` alone has
both `former-default` and `guessed-criterion` (the audit table guesses
the former default); `dataset-record` reads the label in any case, and
`Dataset-Record` is that label (folded, #815). `protected` = not
`source.is_unreviewed` (human, llm_reviewed, agent_reviewed): never
reset; their new verdict goes to a screening (`llm classify
--second-screen --ids`), argued against a proposal in review.nw.
`rescreen_counts`, `rescreen_undeclared(session, entries)` (labels
without a kind on the set, former defaults left out, with
`suggested_label_kind` and `both`; nothing is declared automatically).
`scholar sessions rescreen S... [-f json] [-m MODEL] [--prices IN,OUT]
[--no-tools] [--ids-out DIR [--mark [--by NAME]]]`: read-only by
default, per session and total counts by reason, protected count,
undeclared labels, and `classification_estimate` (llm-screening.md)
for `-m` as given or `llm.get_default_model()` (not `llm.get_model`,
which loads every plugin and gpt4all goes to the network; an alias is
not resolved, so it gets dollars only with `--prices`);
each report holds `example_tokens` (the session's example block,
llm-screening.md), the total their paper-weighted mean;
`--ids-out` writes `redo.ids` (machine) and `screen.ids` (a human's),
its line on stderr so `-f json` prints JSON alone;
`--mark` (one session, needs `--ids-out`; exit 2 otherwise) refuses
(exit 2, nothing written, the ids included: checked before they are
written) while the set has undeclared labels or
`label_kinds_refusal` applies, else `keep_copy_before_run(...,
"pre-rescreen")`, `reset_decision(..., RESCREEN_NOTE, by, redo=True,
marks={RESCREEN_MARK: reasons})` for the machine's, saves, and prints
the `llm classify --ids`, `--second-screen --ids` and `llm sample
--rescreened` commands. `reset_decision` gained `marks` (extra keys of
the reset record). `rescreen_changed(decision)`: decided again since
its last `RESCREEN_MARK` reset and status or casefolded tag set
differs. `rescreen_record_labels(decision, tags, session)` (called by
`apply_llm_decisions`) gives `dataset-record` back to a decision whose
last reset, a rescreen, cleared it (the #678 ranking reads it), unless
the answer holds it, it has no kind (dropped), or it is declared
exclusion and the answer keeps. Not to be confused with
`llm classify --second-screen --rescreen` (a model screening again what
it screened); both help texts say so.

**One spelling per label (#815**, review.nw `sec:label-key` and
`sec:label-meaning-case`; builds on #609/#601): a label's identity and
only spelling is `label_key(label) = str(label).casefold()` (no NFKC;
`label_keys` folds a list, once each, in order). Folded on every write
and on read, no migration: `ReviewDecision.__setattr__` folds `tags`
and the tags of each `screenings`/`resets` record (`with_folded_tags`),
so the constructor, an assignment and a load all fold, and a decision
with two spellings keeps one; `add_tag`/`remove_tag`/`has_tag` take any
case. Glossary, kinds and proposals load folded (`folded_label_entries`,
`folded_label_kinds`, `one_proposal_per_label` keyed by `label_key`),
also in a kept file's baseline (`baseline_from_data`), and the three-way
merges re-fold their result, so a merge sees both sides folded: no old
spelling comes back and no false change. Two entries of one label that
agree fold to one. Two that DISAGREE are a conflict (`label_conflicts`)
that nothing picks: the raw entries stay in memory and in the file
until resolved; a lookup of that label (`stored_label_name`, through
`meaning_key`, `label_meaning`, `declared_kind`, `dropped_default`)
raises `LabelConflict(label, entries, what)` (a ValueError) naming both
entries and `scholar sessions labels`; other labels read normally.
`declared_label_kinds` (needs all kinds) raises on any kind conflict.
`without_label_conflicts(entries)` drops conflicted labels for readers
that must go on: `label_uses` (a conflicted kind counts as undeclared),
`label_uses_shown`, `read_label_vocabulary` (completion),
`sessions labels`' `missing_kinds`. `refuse_label_conflicts(session)`
raises for the first conflict: called by `PaperReviewApp.__init__`
(so `review`, `search --review` and `decide -i`'s `DecisionApp`) and
by `llm classify` before the model is looked up (prints the line,
exit 1). `main()` prints a `LabelConflict` as one line, exit 1 (pinned
on `sessions check-rules`, whose rules read every kind; a decide that
breaks a rule on a session in conflict likewise shows the conflict in
place of the rule's message). Read-only paths go on: `theme_counts`
(so `sessions show`, `themes list`) reads a conflicted label as
undeclared; `sessions show` prints in full plus one yellow line after
the themes, "Labels in conflict: X (entries in other cases disagree;
the themes read them as undeclared). `scholar sessions labels S` lists
the commands that resolve them.", and its JSON has `label_conflicts`
(label -> {"meanings": raw, "kinds": raw}) only when there are any
(`shown_label_conflicts`). Folded on the command line too:
`sessions export --theme TAG=NAME` (TAG stripped and folded, else the
readable name and the never-a-criterion rule were lost), `llm classify
--tag` (stripped and folded at the top, `<<fold the tags given to the
classifier>>`, so `--tag Supports-Claim` is the category and `--tag
Tracing` one label; classify pin unchanged), and `_restrict_tags`
reads a model's tag as `label_key(tag.strip())` with or without a
vocabulary.
`set_label_entry(entries, label, value)` removes every case variant and
writes the folded name (None removes): `sessions labels define/
undefine/kind` thereby resolve a conflict. `case_variant_of` and the
"second spelling" refusals are gone: `sessions labels` folds the labels
it is given (`<<fold the labels of the labels command>>`; `define
LOOPS` rewords `loops`, `kind LOOPS --clear`/`drop Loops` act on the
folded label); a `--from` file defining one label in two cases is
still a usage error (exit 2). `sessions decide --tag/--untag` and
`sessions screen --tag` fold their values first; verdicts files fold
in `read_tags_column`; `decide -i`'s checklist folds what is chosen or
typed (`ask_answer`), so a built-in name in another case is the
built-in label; the tools fold `define_label`'s name and name a label
in `label_examples` by its folded name (a conflicted label raises).
The classifier's probe sets its placeholder tags (`THEME`,
`MOTIVATION`) past the fold (`object.__setattr__`), so the classify
prompt and its pins did not move. Measured on the maintainer's 201
sessions (counts only, read-only, 2026-12-19): 20 sessions hold 842
unfolded tag uses and 102 in screenings; no decision held two
spellings, no session held a label in two spellings, and no glossary,
kinds or proposals held an unfolded or conflicting name.

**`sessions labels S`** (cli.nw `sec:sessions-labels`): listing by
declared kind (#793; `kind_listing`, `kind_listing_lines`): first "In
conflict (entries in other cases disagree)" (#815: each entry as
written with the `define`/`kind` command that keeps it,
`conflict_lines`; JSON entries have `conflict: {meanings, kinds}`, else
null; not counted as undefined), "Inclusion
criteria", "Exclusion criteria", "Themes", "Kind not declared" (with
"Its use suggests: K." and, for a label on keeps and discards, "Used on
keeps and discards: if it is also a reason to discard, give that reason
a label of its own."), "Notes and marks (no kind)", "No longer
defaults" (each former default marked "No longer a default:
no-abstract-nor-fulltext and no-fulltext cover it."), "Dropped
defaults"; the defaults always listed, unused labels "Not in use.", a
default whose kind the review changed "(this review's kind; the default
is K)"; in-use first (most used), then defaults, then own, each once
under its folded name; a missing kind: "No inclusion label: ... define one with `...
define LABEL MEANING --kind inclusion`." Each line built on `label_line`
(`label (N): meaning fit (built-in; ...)` or "no meaning recorded";
`defined_as` stays in the JSON, always null since #815). The listing by
use (`label_listing`, `label_listing_lines`: categories, themes,
"Criteria on kept papers" (#812), motivations, "Defined, not in use")
stays the `decide -i` glossary and the JSON's `labels`.
`rename OLD NEW`, `merge OLD NEW` and `split OLD NEW` (#823) are in
session-corrections.md; the listing says "formerly loops, until DATE by
NAME: MEANING" and "split off loops DATE" under the label of now
(`label_histories`; JSON entries have `history`, a list of
`label_changes`). **Old names** (`labels_of_now`, `label_renamed_line`:
"loops is called repetition since DATE."): every entry point that takes a
label reads a name that was renamed or merged as the name of now, and says
so once per run and name, on stderr (`labels_given_now`): decide, screen,
their files, `classify --tag` and `--exclude-tag`, a classifier's answer,
`synthesize --themes`, `export --theme`, `themes show` (per session: "In S,
loops is called repetition.", `theme` in its JSON), the TUI's tag dialog, `scholar mcp`
(in the answer, `renamed_told`; not to a blind agent that may not see the
name). `define`/`undefine`/`kind`/`accept`/`reject` of an old name is refused
with that line. One test over all: `TestAnOldNameIsUnderstood`, which reads the
options that take a label from the command tree: a new one fails it until it
has a row.
`define LABEL MEANING [--kind K]`, `undefine LABEL`, `kind LABEL K`,
`drop LABEL`, `restore LABEL` (positional words after S); `--kind` goes
with `define` or `--from` only (gives every label of the file the kind).
`undefine` is refused, exit 1, when the session has no own meaning (a
built-in one cannot be removed; reopens a model's proposal the meaning
closed, see below), and takes the own kind of a non-default label too
("X has no kind now."); a default keeps its kind (pinned, PR #794
review M01). `kind LABEL --clear` takes the review's own kind off any
label, also one whose meaning is only built in (a former default, which
`undefine` refuses): a default gets its default kind back ("X has its
default kind again, ..."), a dropped default is restored; refused when
the review holds no kind of it. Kept apart from `undefine` because
meaning and kind change apart everywhere else. `kind` on a dropped
default says "Restored the default label X, now K."; every label the
command is given is folded first (#815), so `drop Supports-Claim` drops
`supports-claim` and `kind LOOPS --clear` clears `loops` (the hints to
the glossary's spelling, PR #794 review N10, are gone). `kind X --clear` works on a kind left
without a meaning by a merge (the "no meaning" refusal is for a kind
given only; `test_a_kind_without_a_meaning_is_cleared`), and on one left on a
label that can have none (`outside_label_kinds`, #1003). On load
(`folded_label_kinds`) two stored spellings of one label that disagree
are both kept as written, a conflict (above; agreeing ones fold), and a
default's own kind, folded or written, is dropped (never stored). Refusals, nothing
saved: exit 2 for a kind not inclusion/exclusion/theme, `--kind`
elsewhere, wrong word count; exit 1 for a kind of a note or the mark,
or a label without a meaning (a second spelling is the label since
#815, no longer refused) ("`define X MEANING --kind K` gives
it both"), `drop`/`restore` of a non-default, a dropped default or one
not dropped, and any change leaving no inclusion or exclusion label
(labels whose kinds are in conflict are left out of that count, before
and after, so the change that resolves a conflict is never refused by
it)
("That would leave no K label, and a screen needs at least one
inclusion and one exclusion label: define another first, ..."). `--from
FILE` (`LABEL<TAB>MEANING`, blank/# lines skipped, utf-8-sig; any bad
line exit 2, nothing saved), one save per run (`store_label_meanings`,
shared with `-i`). A label holds no comma, tab or
line break (a verdicts file could not name it); a meaning is one
non-empty line. JSON: `{"session", "labels": {use-kind: [{label, uses,
meaning, meaning_from, builtin, fits, defined_as, kind, kind_from,
default, dropped}]}, "undefined": [...], "kinds": {inclusion|exclusion|
theme|undeclared|outside|former|dropped: [entry + former_default,
suggested_kind, both_ways]}, "missing_kinds": [...], "proposals":
[{label, kind, meaning, status, by, model, via, prompt_version, at,
paper_id}], "notes": [{id, about, text, by, model, via, prompt_version,
at, paper_id}]}` (a proposal's `kind` is the model's theme/motivation,
not a declared kind). `--undefined` is unchanged (meanings only).

**Labels and notes models propose** (#583; review.nw
`sec:label-proposals`, cli.nw `sec:labels-proposals-answered`):
`ReviewSession.label_proposals` (label -> record, `status` "proposed"
or "rejected", `kind` theme or motivation) and `model_notes` (id `n-`
+ 12 hex -> record, `about` "paper" or "review"), written by the tools
`define_label`/`add_note` (llm-screening.md, "A model that reads one
paper with tools"; agents: mcp-server.md, "Proposing", `by` "agent" and the name
in `agent`; `written_by_whom` gives either's name) by `add_label_proposal` and
`add_model_note`, the one way in, and kept apart from `label_meanings`:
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
models", or "agents": `label (kind; model via command, reading PAPER):
meaning`, made printable)
and notes ("Notes from models": `id (about the paper|review; ...):
text`) after the glossary; rejected ones only in the JSON. Answers:
`accept LABEL` (meaning into `label_meanings`, proposal dropped; any
case), `reject LABEL` (status rejected: models are then refused the
name), `define LABEL MEANING` (author's wording; drops a proposal of
the label, `store_label_meanings`), `dismiss NOTE_ID`; no open
proposal or no such note: exit 1, "No changes saved."; wrong word
count: exit 2; refused on a newer-format file. Answering is also what
makes room: while 20 proposals are open or 40 notes wait
(`MAX_OPEN_PROPOSALS`, `MAX_WAITING_NOTES`, #592), the tools refuse
further writes, whatever command or run, and the command says so once
a run (llm-screening.md, "The review's room").

**A rejected label is no theme** (#922, review.nw `sec:rejected-labels`):
`rejected_labels(session)` = proposals with status `rejected` that the
glossary does not define and that no kind makes a reason (since #922 with
`rejected_at`; older rejections have no date). It is the one question for
readers and for takers of labels: `labels_left_out` (llm_review.nw) keeps them
from the classifier's vocabulary, its examples and its answers, with tools and
without, and `llm classify --tag` says so in one line when it is given one (only
`define` takes a rejection back, `accept` refuses); `SessionTools.rejected_labels` and the recorder of `scholar mcp`
refuse or leave them out. Readers of THEMES take `theme_kinds(session)`, not
`session.label_kinds`: the stored kinds with `REJECTED_LABEL` for those (a
label the author made an inclusion or exclusion label stays one);
`theme_labels` leaves it out. The value is never stored. The audit table has
its own reader, `AuditLabels.rejected`: no theme on a kept row, still one on a
discard. So it is no theme in
`theme_counts`, the synthesis (plain, tools, `-t`/`-i`, `llm themes`,
`list_themes`; the writer is not shown it), the report's sections, matrix and
Themes column, `themes list`, the TUI's tag choices, the labels asked for by
the rescreen, and the completion of `--tag` (`--untag` offers it).
`label_uses` counts it under a kind of its own, `rejected`. The kinds of
decisions (`label_rule_breaches`, the audit table) are read from
`label_kinds` as before, and a discard's motivations keep it (it may be the
only reason). `rejected_labels_note(session)` is the one line that counts the
kept papers with one: the report's summary, `sessions show`, `llm synthesize`
(grouping notes), `llm themes`. `sessions labels` lists them apart (group
`rejected`, only those still on papers). The CSV keeps the tag. The report
lists kept papers without any label under "Papers without a theme"; before,
they were in its tables and in no section. Tested through every path of the
synthesis by the session `one-rejected` of `INCLUSION_SESSIONS`.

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
meanings are printed as `Text` (`label_line`, the TUI), never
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

**`sessions decide -i`** runs the review TUI's mode for chosen papers
since #602 (tui.nw `sec:tui-decide`, `DecisionApp(PaperReviewApp)`;
the line dialogue `DecisionDialogue` is removed). cli.nw
`sec:decide-interactive` keeps the command and the shared rules:
`decide_interactively` resolves the papers (`papers_selected`), builds
`DecisionApp(session, name, paper_ids, by=, show_machine=, evidence=,
all_copies=, strict_quotes=, open_pdfs=, model_id=, with_decision=)`,
calls `run()`, then prints `closing_lines()` on stdout (Textual leaves
nothing on the terminal): "Decided N of M paper(s) in session 'S'."
plus counts of blind screenings / not-blind screenings without a
decision and of papers left after consulting the model without a
name, then one line a paper `"  1. ID (title): decided: kept: tags.
Reason: ..."` / `skipped[: why]` / `left by the quit` / `not recorded: <words>` /
`shown, left unanswered when the run stopped` / `not reached`. The
paper whose screen is up when the run ends (Ctrl-C, a fault) gets the
fifth (#694): `decide_paper` keeps it in `on_screen` from the push to
the pop, and `settle_at_exit` (called by `PaperReviewApp.on_unmount`
after `abandon_turns`, a hook since Textual calls every class's
`on_unmount` in the MRO, subclass first) passes it to `leave`, so blind
screenings and unnamed questions are said and counted; an earlier
`decided` visit stays decided. `current` is not the test (set before
the paper's checks). Not counted in "N papers were left without an
answer", which counts `J`/`K` skips.
A refused save (#614) ends the run through `stop_on_refusal(error,
turn_paper=None)`: from the worker's `except` in `run_papers` (the paper
being asked, `DecisionApp.current`), from `finish_turn`'s override for
the saves of the model pane (`keep_writes`, `classified`, the sight noted
by `settle_unblinding`; `call_later` callbacks outside the worker, which
would otherwise end the app with Textual's traceback) and from
`end_abandoned` (turns settled at unmount); the last two pass the turn's
own paper, which may have been left meanwhile. A paper not left yet gets
the fate `not recorded`; one already left keeps its fate and gets the
words added; the paper being asked, if another, becomes `left by the
refused save`, not `not reached`. The words (`unsaved_words`) say where
the answer is: in the kept `<name>.json.unsaved-*` file when
`SessionNotSaved.unsaved` names one (`scholar sessions recover` merges
it), else "Answer it again in a new run"; they speak of what was done
since the paper's last save, since earlier saves stand. A meaning stored
by an earlier save is said to be in the session file (`meanings_saved`,
added after the save in `record_now` (after the `saves_together` block
for a proposal) and `record_blind`; since #701 only a blind verdict's
save can precede a refused one on the same paper). A model turn's end (`finish_turn`, `end_abandoned`) makes its changes in
memory and saves once (`saves_together`), so the kept file holds the
sight and the model's writes whatever their order; after a refusal
`persist` saves nothing to the session file (an unmount save could
otherwise write the refused answer and make "not recorded" false, and
wait for the lock again): `keep_after_refusal` (#633) compares
`kept_session_text` with `last_state` (at the refusal the kept file's
text, read back; without a kept file the text it would have had), so a
turn that changed nothing is no change, and writes a change into the
kept file (`rewrite_kept_session`, review.nw; same baseline, so
`sessions recover` merges it with the answer; it holds the kept file's
lock, session-integrity.md). `after_refusal` is the last rewrite's
outcome, `"kept"` or `"lost"` (no kept file, or the rewrite failed:
gone, a recovery holds its lock, disk full); each writes the whole
session, so a later success covers earlier failures. `later_changes`
counts changes (one per save asked for: a turn's batch, an answer, a
blind verdict), `kept_changes` the count at the last success;
`later_line()` speaks of changes, not model turns (PR #715 review: a
blind verdict and a decision were "2 model turns"): "A change was / N
changes were made to the session after the save was refused" + "; it
is / they are in the kept file too." / ", and it/they could not be
kept: ... in neither the session file nor a kept file." / "; the first
(K) went into the kept file, and the last (M) could not be kept: ...".
A paper whose answer or blind verdict was recorded after the refusal
(`recorded_after_refusal`, `note_if_after_refusal` in `record_now` /
`record_blind`) gets `after_refusal_words()` on its line ("... is not
in the session file; it is in the kept file PATH; scholar sessions
recover merges it in.", else "the last line says what could be
kept"), and its blind verdict "is recorded", not "stays recorded". `baseline_data_now()` caches `baseline_data` per
baseline object (text 0.42-0.47 s -> 0.20 s at 5,000 invented
decisions; the rewrite's read and check another 0.5 s; abandoned turns
share one `EXIT_TURN_WAIT` of 2 s).
Inside `saves_together` the batch check comes first, so one comparison
per batch. The batch saves in a `finally`, so a fault in a turn's end still saves the sight. For a paper already
left the words end "Ask the model again in a new run." What stands comes
from `leave`: a blind verdict is in `blind_screened` only after the save
in `record_blind` succeeded (or went into the kept file after an
earlier refusal), so "stays recorded as a screening" is true. A verdict
given after asking the model on the hidden paper (unblinded) stays as a
screening "not blind" (`screened_only`, its own count in the closing
sentence; tested since #633).
`return_code == 130` (Ctrl-C, the app's `ctrl+c` binding, priority)
prints "Stopped. N paper(s) decided in this run are saved." and exits
130; `q` and the end of the queue exit 0. Any other end is an error
(PR #611 review; before, a crash exited 0 with every paper "not
reached"): `DecisionApp.failure()` is the error (a refused save, which
`run_papers` catches and keeps in `refused_save`, or Textual's private
`_exception` unwrapped from `WorkerFailed`); a `SessionNotSaved` goes
through `print_session_not_saved` and exits 1 (130 if interrupted),
anything else prints "The decision screen stopped on an error: TYPE:
words. N paper(s) decided in this run are saved. scholar -vv shows
where (the traceback, without values)." on stderr and exits 1, after
the closing lines. No traceback with locals (#623): Textual 8.2.8's
`App._fatal_error` builds `Traceback(show_locals=True, ...)` for every
unhandled error without `__rich__` (callbacks and workers alike), so
`PaperReviewApp._fatal_error` replaces it: a line
(`fault_words`, "The review screen stopped on an error: ..."; empty in
`DecisionApp`, whose command says it) and, when the root logger is at
DEBUG (`scholar -vv`), `Traceback.from_exception(..., show_locals=False)`,
one `Group` since Textual prints only the first exit renderable. The
rest of `_handle_exception` (return code 1, `_exception`) is Textual's.
`test_a_fault_in_a_callback_prints_no_locals` (cli.nw) pins it.
`PaperReviewApp.failure()` unwraps `_exception` (`DecisionApp`'s puts
`refused_save` first). The review TUI's commands (`sessions resume`,
`search --review` via `run_review`) end in `tui.end_review(app,
session)`: status 0/None saves; any other keeps the session beside the
file and raises `SessionNotSaved` (cause `fault`, exit 1, #700;
session-integrity.md), tested through `main` for both commands
(`test_a_fault_in_the_review_keeps_the_session_beside_it`). Stand-in
apps of these commands need `return_code`. Three traps met in a real terminal and not
under Pilot's `run_test`, which settles after each key: the paper
screen is redrawn by `DecideScreen.redraw()` (only `#decide-body`'s
children); a full `recompose()` right after the push replaced the
Header before its mount-time `set_title` (NoMatches 'HeaderTitle').
`DecisionApp` is declared `class DecisionApp(PaperReviewApp,
inherit_bindings=False)`: Textual reads the class keyword, a class
attribute `inherit_bindings = False` is ignored, and the review list's
keys (C, T, r, n, a/A fetches, F) were live. The four modals take
their first answer only (`TakesOneAnswer`): pasted keys reached a
`ChoiceModal` twice and the second dismiss popped the paper screen.
Keys in a burst (#622, tui.nw "Keys in a burst" in "The context and
the modals"): `ChecklistModal`'s list is `ItemChecklist(TagList)` (no
priority Enter: Space+Enter in one write keeps the toggle) and
`LineModal`'s field `LineInput(TagInput)` (Enter taken in its own key
handler: `reason\ry` answers `reason`; the `y` is lost with the
dialog, not joined). Tests: `TestDecideDialogsInBursts` and
`TestDecideInTheTUI.test_keys_in_a_burst_answer_once` /
`test_a_reason_and_the_next_key_in_a_burst`, all with
`type_in_bursts` (#611's `burst`, which posted keys to the screen past
the app's routing, is gone; run the terminal's way the summary's `Jy`
never reaches a gone dialog, so the guard is tested per dialog).
The review TUI's `ReasonModal` and `ReviewerNameModal` have the same
(#711, tui.nw `sec:tui-reason-burst`): `LineInput` field,
`TakesOneAnswer`; `LineInput`, `ItemChecklist` and `TakesOneAnswer`
are tangled into `<<tui tag widgets>>` (written in the decide section)
so the earlier dialogs can use them. `SearchFiltersModal` is a
`TakesOneAnswer` and its priority ctrl+s `action_apply` posts
`SearchFiltersModal.ApplyFilters` to the focused widget, so the dialog
reads the fields after the keys queued before (`2020` + ctrl+s in one
write gave None); the binding stays priority, so the keymap checks are
unchanged; `dialog_chains` lists `LineInput` for ReasonModal and
ReviewerNameModal, `Input` for SearchFiltersModal's fields). Tests `test_the_reason_dialog_takes_keys_in_a_burst`,
`test_the_reviewers_name_takes_keys_in_a_burst`,
`test_the_search_filters_take_a_year_in_a_burst`.
`TestDecideInTheTUI.run_for_real` runs `App.run(headless=True,
auto_pilot=...)`; before each step it waits (60 s at most, failing with the step's name, the screen and the focus) for a mounted, unchanged screen and for what the step declares with `TestDecideInTheTUI.needs` (`pick`, `tags`, `line` and the asking steps do), never for a fixed time (#721; the record question's `y` is `TestDecideInTheTUI.yes()`, which needs a `ChoiceModal`; the whole run is bounded too, a lost last key failing in 60 s); the CLI's failure tests use it, and so do the model-in-TUI tests of #691 and #710 (`TestModelInTheTUI.proposal_steps`); `wait_until` is the one bounded wait (#724; `wait_for` is gone).

One path for the record: every answer is a `DecisionAnswer` (status,
tags, reason, untag, meanings) recorded by `decide_answer_on(session,
paper_id, answer, by=, all_copies=, strict_quotes=)`, the steps of
`sessions_decide` as functions on a session object (#602 commit 1:
`select_decisions`, `category_refusal`, `copies_refusal`,
`reason_quote_problems` under `--strict-quotes` only with a reason,
`record_verdicts(..., channel="decide-i")`); a refusal is a value
(`DecisionRefused(lines, advice)`), shown in a dialog box, and the paper
is asked again. It returns `(refused, warnings)`: the warnings are
decide's for the same answer (`answer_warnings`: quote misses with
"Recorded all the same; --strict-quotes refuses such an answer.",
joined quotes, the one-reason batch check's `keep_label_finding`),
notified and printed under the paper's closing line. The app saves with `save_session` after each answer
(`persist`; no stdout capture, no merge-back). `human_decided_via` is
`decide-i` (a parameter of `record_verdicts`, not an option; the
`HUMAN_CHANNEL` context variable is gone). Meanings of new labels are
given (`cli.apply_label_meanings`, in memory; `store_label_meanings` =
apply + save) only AFTER decide recorded the answer, and saved in the
answer's one save (#701: before, a save of their own came first, and a
refused answer said "No changes saved." of a changed glossary and
dropped the model's proposal of the label). A refused answer stores
nothing; its meanings wait in `DecisionApp.meanings_typed`, and
`ask_meaning(label, typed)` fills the question in on the retry. Only
`storable_meanings` (labels the glossary has no meaning for, #652) are
applied, in `record_now`, `record_proposal_answer` and `record_blind`
alike; `record_blind` saves through `persist` too (#713: it used
`store_label_meanings`, a direct `save_session`, so after an earlier
refusal a blind verdict bypassed the kept file; tests
`test_a_refused_blind_verdict_is_in_the_kept_file`,
`test_a_blind_verdict_after_a_refusal_goes_into_the_kept_file` and
`test_a_blind_verdict_alone_after_a_refusal_is_said_kept`, the last two
red without the fix, on an app built with a refused save
already kept; the first pins unchanged behaviour. No event order is
known that brings a blind verdict after a refusal: a key posted before
`stop_on_refusal` loses to ExitApp, since a dialog's non-priority
binding acts only after the key bubbles back to the App, Textual 8.2.8
app.py `on_event`/`_on_key`, tried in the PR #715 review. The fix is a
defensive one-save-path guarantee, whatever the order of changes). `record_blind` is never inside
`saves_together` (it awaits the confirmation; no `saves_together`
block awaits).
Chosen over saying what was saved (#658's way): one save keeps a label
from being in use without its meaning, which was the early save's
reason, and a meaning, unlike a proposal, is nothing paid for. Parity test
(`TestDecideInTheTUI.parity`) compares the stored JSON of the mode and
of `sessions decide` but for `human_decided_via` and the screenings.

Refusals, all before the session loads: with `-i` (exit 2, all
named) `--keep/--discard/--tag/--untag/--reason/--reasons-file/
--verdicts-file/-c/--keep-trace/--batch/--sheet/--strict/--dry-run/
--force/--without-abstract`, `--source` other than human, empty `--by`;
then no selection exit 1, then no terminal exit 2 (seam
`cli.stdin_is_terminal`). `--show-machine`, `--pdf`, `--model`,
`--without-decision` and the grep options without `-i` exit 2 ("...
go with -i"). Options count as given unless None/False/empty
(`option_given`: `-c 0`, `-C 0` count). Unknown session or paper: exit 1
before the app opens.

The run (`run_papers`, a `@work` worker using `push_screen_wait`; the
papers walked by `walk_papers`, which follows `PaperMove(index, step)`
answers of `J`/`K`/Tab, a paper left without asking (gone, copies)
passed in the direction of travel, back to the paper moved from before
the first; a paper shown again has its earlier outcome set aside in
`earlier` and restored if the visit records nothing, the closing
counts summed from per-paper `tallies`, so a revisited decided paper
counts once): the
name asked once in a `LineModal` if no `--by` (empty = none); the
`ContextScreen` (research context, the text search's groups, the
glossary with meanings and counts; "Press Enter to begin."; `c` shows
it again); per paper the session is reloaded (`load`), a paper gone
meanwhile is skipped (`GONE_WORDS`), copies decided apart without
`--all-copies` are skipped with that advice unless a record under the
id is hidden (`hidden_copies`; the advice would name the hidden
verdict, #636: the paper is asked, the blind verdict recorded, and
decide's refusal shown after it), else the `DecideScreen`:
headings (title, record line, Abstract, PDF/text state, Passages,
Decision), keys (mutt's since #618, see "The TUI's keys" below) `s`
keep, `d` discard, `J` next paper without answering (the skip; `s`
before #618), `K` previous paper, Tab/Shift+Tab next/previous paper
not yet answered in this run (round the selection; "Every other paper
of the run has its answer recorded." when none), `q` quit, `p` PDF
(`o` alias), `c` context, `v` all passages, `?` ask, `m` classify,
`ctrl+s` stop a model turn, `j`/`k`/Enter/Backspace scroll a line,
Space/`-` a page, F1 the keys' panel; the footer shows them; PgUp/PgDn page, unshown (`PagedScreen`, tui.nw
`sec:tui-paging`, #619: bound on the screen, so they work after a
classification redraws it and the scrolled column loses the focus; the
paper screen `AbstractScreen` and the model pane are `PagedScreen`s
too (the pane pages half its log, #750, "The TUI's keys");
`PagedScreen.recompose` refocuses the column when the screen's own
focus is None, so End/Home/arrows scroll again after a redraw;
`ContextScreen` pages by its focused `VerticalScroll` and is never
redrawn; the paper list is left to #618). Then dialog boxes: `CategoryModal` (only `categories_offered(status,
session.label_kinds)` with meanings: since #793 phase 2 a keep is
offered the inclusion categories and computable-data, and always
"none" (an own inclusion label, declared or typed new, follows; a keep
left without one is refused and asked again), a discard the exclusion categories and the
other default exclusion labels, then the inclusion categories it may
carry beside one; a theme such as dataset-record is no longer offered
among a discard's criteria), `TagSelectionModal` (themes for keep, motivations
for discard, each "label (count): meaning" or "no meaning recorded",
the highlighted one's whole meaning in a box under the list, #625;
new labels typed; a category typed as a tag is refused ("X is a
category: give it as the category." or, when the verdict is not offered
it, "... its kind does not fit it."); meanings asked in `LineModal`s and
checked with `label_meaning_problem`; then each NEW label's kind asked
(`ask_kind`, a `ChoiceModal` with `kind_keys(status)`: i inclusion, e
exclusion, t theme, a keep not offered e; escape leaves the answer: "X
is new and needs a kind."), stored with the answer
(`DecisionAnswer.kinds`, `storable_kinds`, applied by
`apply_label_kinds` after the meanings, also on the blind record), and
read by the rules for this answer (`answer_kinds`)), reason. A label IN
USE without a kind is not asked there; when decide's refusal names
such labels (`DecisionRefused.undeclared`, #799) `record` and
`record_blind` ask each (`declare_in_use`, `ask_kind(label, status,
why)` with the refusal above, `kind_question`), add the answers to
`answer.kinds` and try once more; escape declares nothing and shows the
refusal as before; a model's proposal recorded through decide does not
ask (it is stored first; the paper asked again does). On a
hidden paper: confirm the blind verdict (`y` record, `e` edit, still
blind), `record_blind` (`record_human_screening(..., via="decide-i",
blind=id(d) not in unblinded, evidence=consulted(d) when not blind)` on
every hidden copy under the id), then the machine's verdict is revealed
(`machine_words`). A paper is hidden when any record under its id is
(`hidden_copies`, #636), not only the one on the screen (the first): a
pending record beside an agent's hidden discard from another provider
is answered as the discard's blind verdict. Every question after the
verdict is asked of all records under the id (`records_of`, PR #650
review): carried tags are the union (`carried_over`; hidden-only tags
marked unseen and dropped by default), the summary shows each record's
tags when they differ and "You agree with/change the agent's decision
(provider)." per machine record when there are several, and
`confirm_change` asks when the answer changes a human's decision on any
record. `record_proposal_answer` gets the screen's record (the chat's
key); a missing chat is said ("Not recorded: the conversation ...").
`carried_over` returns (carried, dropped with words, unseen with each
tag's own record's machine; a tag a shown record carries is never
unseen). `records`/`copies` are read after `ask_answer` (a save during
the questions may merge in a hidden copy). The closing line of a
decided paper lists each record's verdict by provider when they differ. The paper
screen's Decision shows every record under the id (#653,
`decision_widgets` over `records_of`, each by `record_lines`, the rule
of one record as before), each led by "PROVIDER: " when two or more
show something; so after a blind verdict, `e` from the summary shows
the revealed copy's verdict, tags and reason (before, only the first,
pending record: nothing). A hidden record shows nothing before the
verdict, so the screen does not tell it exists. Carried tags in a `ChecklistModal`
(`carried_tags`/`dropped_by_default`: a hidden decision's are all
dropped by default, category included; otherwise a DISCARDED
record's tags are dropped when the status changes, a keep's themes on
a discard are not, PR #761 review). Summary `ChoiceModal` (`y` record,
`e` edit, `J` skip; `s` until the #618 fix round, which threw away the
composed answer on a keep key) with "You agree with it." / "You change it."
(`changes_the_verdict`); a human's decision changed asks to confirm.
Passages: `grep_evidence` as `llm classify --grep`, shown by
`passage_lines` with hits highlighted (`marked_text`: the `**` marks
become bold reverse spans), `PASSAGES_SHOWN` (3) a group, "N more
passage(s) here: press v to show all."; a paper without a text: "Not
searched: the full text is unknown (...)". Just in time (#676, tui.nw
`sec:tui-decide-fetch`): `decide -i` gives the app `fetch=
reader_fetch(no_fetch)` (new `--no-fetch`, -i only), told of the chosen
papers (`may_read`); with `--grep` on the full text, a paper whose text
is `no-pdf` and that has a known link (or a DOI and `by_doi`) is
fetched once a run in a daemon thread started before its first draw
(`fetch_text_in_background` before `redraw` in `ask_paper`, PR #707
review: after it, the screen said "unknown" until the end; `text_fetches[id]`: None while running,
then the `FullText`), the record line says "; fetching it" and the
passages "Fetching the full text; the passages follow."; the end
(`from_turn` -> `text_fetched`) redraws if the paper is still on the
screen (`on_screen`); `screen_text` shows a failure's reasons
(`grep_evidence(full_text=)`); `DecideScreen.drawing` (asyncio.Lock)
serialises `redraw`. The model pane shares the fetch
(`chat_for` -> `PaperConversation(fetch=self.fetch)`). Tests:
`TestDecideInTheTUI.test_the_passages_text_is_fetched_in_the_background`,
`test_without_a_fetch_the_passages_read_the_cache`,
`test_the_model_fetches_the_text_it_reads`,
`test_the_screen_says_the_text_is_being_fetched` (download held on an
Event), cli `test_the_passages_fetch_unless_no_fetch`; `--no-fetch`
without -i is refused (`test_verdict_options_are_refused`). PDF (`open_paper_pdf`):
cached first (`cached_pdf_of` = `cached_pdf_and_version(paper)[0]`:
DOI/pdf_url/url, then `oa_url`; since #669, when there is no own PDF,
the PDF of the version whose text `cached_full_text` reads (its
`version` and `pdf["path"]`), notified "This PDF is of the preprint
DOI, not of the version the record names."; the record line says
"PDF: cached, of the preprint DOI" (`pdf_words`); a version with XML
only has no PDF, so the own one is fetched; test
`test_a_versions_pdf_is_the_one_opened`), else
`fetch_pdf`; the lookup, fetch and viewer run in a daemon thread, every
line a notification via `from_turn` ("Fetching PDF...", "Opening ...",
"No PDF: ..."), so the screen never waits (no `viewer_wait`); `--pdf`
opens each paper's PDF when it is first shown, not again after an edit.
The review list's `p` and its paper screen's `p` (`AbstractScreen.
action_open_pdf`) use the same `open_paper_pdf` (PR #716 review: the
paper screen called `get_pdf` on the UI thread, own record only, so it
opened the published PDF after the model had read a preprint; the old
`TestOpenPDFAction` went with it; test
`TestTheListsKeys.test_the_paper_screens_p_opens_a_versions_pdf`).

Blind rule = decide -i's, plugged into the TUI's hooks (tui.nw
"The blind rule, and how it relates to blind mode"): `is_hidden` /
`machine_shown` call `machine_hidden_from` / `machine_shown_to`
(cli.nw; also used by `llm ask --by`) with `show_machine`, `revealed`,
`noted_seen=noted_ids`; `copy_of_hidden` hides the hidden decisions
on copies of a chosen paper's work (`same_work_as_any`, broad, #589;
since #636 of every chosen paper's work, not only of a hidden one's, so
a pending paper's hidden preprint is covered) from the screens; what the
MODEL may tell nothing of is more, `hidden_decisions`: every verdict of the
session that `is_hidden` holds for, in the run or not (#913, tool-groups.md
"One rule for one asker");
`paper_hidden` (overridden, #636) is true when such a hidden decision
is a copy of the paper's work, so `m`, `ctrl+t` (and `store_proposal`)
refuse and `?` asks first on a pending paper whose copy is hidden;
`label_hider` = the same rule for `labels_only_hidden` /
`label_uses_shown` (glossary, checklists, a classification's excluded
tags); a meaning is withheld by it too (#652,
`PaperReviewApp.withheld_meaning_keys`/`meaning_withheld`: glossary
names, by `meaning_key`, that only hidden decisions' labels take, never
a built-in): the tag dialog shows such a label typed as new as "no
meaning recorded" (`TagSelectionModal.withheld_keys`, read once per
dialog; blind mode of the review TUI too), and decide -i's
`check_tags` treats it as new (meaning asked, no "X is y in another
case" naming the glossary's spelling); the given meaning is never
stored over one (`storable_meanings`: only labels without any meaning;
also guards a define by another process meanwhile), the summary after
the reveal says "X is defined already: STORED Your meaning (GIVEN) is
not stored." (`new_label_line`; while still withheld, a label of
another chosen paper's hidden verdict, it shows "New label X: GIVEN"),
and the paper's closing lines say "The meaning you gave X is not
stored: the glossary defines it already: STORED" (`unstored_notes`, in
`warnings`, not notified, so nothing tells before the run ends; chosen
over storing it, which would reword another screener's label, and over
saying the label exists, which is the hint withheld). A name typed
while withheld stays withheld for the run (`typed_withheld`, filled by
`note_typed_withheld` from `TagSelectionModal.note_if_withheld` and
`check_tags`) while any decision under `label_hider()` holds a label
taking it, even after the reviewer's own decision (shown) holds the
label: before PR #710's review the meaning showed on the next paper.
It is computed over the hidden decisions' tags, not `hidden_labels()`,
so it may over-withhold after another holder's reveal, until the last
hidden holder is revealed. Where it would be shown, the reviewer's own
meaning from this run is (`shown_meaning`, `reviewer_meaning`): tag
dialog, context screen (`withhold_meanings` over `label_listing` in
both apps' `context_lines`), carried-tags checklist, proposal dialog
(both tested with the hidden holder on another paper, run of three
papers: a decision of a paper outside the run is not hidden in decide
-i, `copy_of_hidden`), and the model's tools (#712: `start_turn` sets
`tools.withheld_meanings = meanings_for_tools()` before each turn;
label_examples/define_label answer such a label as unknown, with the
own meaning if any; llm-screening.md "Meanings not told"); `told_shown` = `machine_shown_to` (what a question is told,
#582; `--without-decision` tells nothing); `note_seen` records
`seen_record(by, how, at, via="decide-i")` on `copies_of(d)`
(`surely_same_work_as_any`, sure copies only, not a namesake), adds
their ids to `noted_ids`, saves; without a name it only fills
`seen_unnamed` (said in the closing lines). `blind = not show_machine`
makes the TUI's `tool_turns_allowed` / `tool_turn_ends_blindness`
answer as the dialogue's calls did: a question on a hidden paper
before the verdict asks first (`BLIND_ASK_WARNING`, default No, nothing
sent); once a turn made a model call the paper is `unblinded` and the
verdict is recorded not blind with the conversation as evidence; an
empty question, a turn failed at its first call or one stopped before
it was sent keep it blind. `m` on a hidden paper (one with a hidden copy, #636) or a decided one is
refused before anything is sent; on a pending paper the classification
is stored unreviewed, revealed (`classified` hook) and saved, and the
answer reviews it (`mark_as_reviewed`), keeping the call and recording
a screening that is not blind (`shown="call"`, #764). The paper screen
ends with how the answer will be recorded (`answer_record_words`). `ctrl+t` in the pane
(#913, tool-groups.md) lists the groups of tools to turn on and off; the
first, `decide` (#624, llm-screening.md "A classification proposed in the
conversation"), gives the model `propose_classification` where `m` is
allowed; leaving the pane with a proposal asks `r`/`e`/`l`, and the
answer goes to the paper's waiting `next_verdict()`: `r` stores the
model's decision and records the proposal's verdict and tags through
`decide_answer_on` (LLM_REVIEWED, decide-i) in one save
(`saves_together`; decide's refusal shown after it, `record_now` +
`show_refusal`), `e` asks category, tags and reason with the
proposal's filled in, then the summary, and records the proposal and
the answer the same way (confirmed or changed, as `m` then `s`/`d`); an
edit left lets it wait again; `q`/`ctrl+c` ask while one waits, and the
paper's closing line names one left. When decide refuses the answer
after the proposal was stored (copies decided apart, which the stored
proposal itself may cause; `--strict-quotes`), the model's decision
stays stored, unreviewed, and the refusal's advice says so in place of
"No changes saved." (#658, `proposal_stored_words`: "The model's
proposal (VERDICT) is stored as its unreviewed decision on PROVIDER;
your answer is not recorded.", then "The paper is asked again."); the
paper's closing line repeats it if the paper is left undecided
(`proposals_stored`, read by `leave`). Only the sentence "No changes
saved." of decide's advice is replaced (`NOTHING_SAVED`); the rest,
e.g. `category_refusal`'s "A stored category stays unless --untag
removes it.", is kept. Chosen over refusing before
storing: a pre-check would have to run decide on the session as it
would be, and the proposal is the model's paid call, which `m` stores
unasked. Deviation from
the dialogue: a classification here does not look up a missing
abstract (as in the TUI); the hint says to run `scholar enrich`. The
model's writes (#583) are kept per turn and saved at once
(`keep_writes` → `persist`), recorded `via: "sessions decide -i"`.
At unmount every abandoned turn's writes are applied, its thread ended
in the `EXIT_TURN_WAIT` or not (#647: before, a turn still alive after
the wait kept nothing, silently): after `abandon` `before_call` cancels
every tool call, so nothing more is written, and waiting longer would
only get the answer, which an abandoned turn drops anyway
(`from_turn`). `end_abandoned` records a `CutOffTurn(paper_id, kind,
proposed, noted)` in `cut_off`, and the paper's closing line adds
`cut_off_words`: "The model was still at work on this paper (a
question) when the run ended: its answer is lost. What it wrote
before, 1 label proposal, is saved in the session." (or "is not in the
session file, since a save was refused"), by that turn's own save
(`CutOffTurn.saved`, set by `DecisionApp.end_abandoned` after its
`saves_together` block; PR #699 review: of two cut-off turns the first
saved and the second refused). In `sessions resume` and `search --review`
a cut-off turn's writes are applied and go with the one save at the
end; `tui.end_review` then prints a line per turn on stdout
(`say_cut_off_turns`, #702): "PAPER_ID (title): " + the same words
(`turn_cut_off_words(turn, where)`, which `DecisionApp.cut_off_words`
also uses), where = "is saved in the session" / "is not in the session
file: it is in the kept file X with the rest of the run" (refused save
or a run that ended on an error, printed before the refusal's line) /
"... could not be kept with the rest of the run". One outcome for all
turns (one save); `CutOffTurn.saved` is decide -i's only. Tested through
`sessions resume` with a blocking scripted model, saved and refused
(`test_resume_says_a_turn_cut_off_at_the_end`).
How it differs from the TUI's blind mode (a review sample's papers
hidden from a second screener, `blind_state`) is explained in tui.nw.

Tests: `TestDecideInTheTUI` (test_tui.py, Pilot, 93 tests; helpers
`session`, `run`, `drive`, `line`, `pick`, `tags`, `checklist`, `look`,
`pdf_seams`, `pdf_said`; the model scripted with
`TestModelInTheTUI.model`) carries every assertion of the removed
`TestDecideInteractively`/`TestDecideAsksTheModel` dialogue tests;
`TestBlindReview.test_the_context_and_the_meanings` (#570);
`TestDecideInteractively` (test_cli.py, 10 tests) drives the command
with `DecisionApp.run` replaced by a Pilot run (`driven`): the run and
its closing lines, exit 130, the passages, the options reaching the
TUI, and the refusals; and by a real headless run (`driven_for_real`):
a crash and a refused save exit 1. Phase 2 (meanings in the classifier prompt) is
not done.

Keys in a burst in the tag dialog (#613; tui.nw "Keys in a burst in
the tag dialog", `sec:tag-dialog-burst`):
`TagSelectionModal` has no priority Enter binding, since a priority
binding runs when the key reaches the app, before the keys before it
are handled in the focused widget's queue (a label and Enter written
at once lost letters; Space and Enter lost the toggle). `TagList`
binds Enter to post `TagList.Confirmed` to itself, behind the toggles
of earlier Spaces (which `SelectionList` applies when its
`OptionSelected` is handled); `TagInput` gives its line and empties
itself in its own key handler. The modal takes an answer only while
`is_active`, since every Enter of a burst now posts one. A Tab in a
burst still moves the focus late (the keys written with it go to the
checklist). Tests: `TestTagDialogInBursts` with `type_in_bursts`
(`App.run` headless, each write parsed by Textual's `XTermParser` and
posted by the driver's `process_message`, as the Linux driver does,
real pauses), not Pilot, whose `press` waits for idle after each key.

The whole meaning in the tag dialog (#625; tui.nw "Reading a label's
whole meaning", `sec:tag-meaning-box`): `TagSelectionModal` (review
TUI `T`/`d` on the list, the paper screen and blind verdicts; `decide
-i`) is 90% wide and keeps one line per label ("label (count):
meaning", cut with an ellipsis where too long: `SelectionList`'s CSS
is `text-wrap: nowrap; text-overflow: ellipsis`, and Textual 8.2.8's
`SelectionList.render_line` draws a wrapped option wrongly, a checkbox
on every line). Under the list a box (`#tag-meaning-box`, a
`VerticalScroll` that cannot take the focus, so Tab still goes list ->
field, holding the `Static` `#tag-meaning`; `show_meaning`, on
`SelectionHighlighted`) shows the highlighted label and its whole
meaning, wrapped, or "no meaning recorded"; hidden without labels.
`fit_checklist` (after the first layout, on resize, after a label is
added) gives the box the height of the longest meaning
(`wrapped_lines`, Textual's `visualize(...).get_height`, at the box's
width; the 1-column scroll bar shows only for a meaning that overflows) so the dialog does not move with
the cursor, but no more than leaves the list `LABELS_KEPT` (5) labels
(all when fewer) and at least one line, except on a small screen
(#632): there the list gives up labels down to `LABELS_FLOOR` (3), when
the screen has the room (60x16 keeps 2 labels, 60x14 one), so that the
box has up to `BOX_ROWS_WANTED` (3) lines (60x20: 4 labels and 3
lines instead of 5 and 2; 60x18: 3 labels, 2 lines); a box of one line (60x14) shows no scroll
note, so that the line holds the label and the start of the meaning
(Shift+Down/Up still scrolls); the list gets the rest of the
screen less a line above and below (`SCREEN_MARGIN`; at least
`CHECKLIST_MIN_HEIGHT` 3); margins are counted as Textual stacks them
(`stacked_margins`: the larger of two that meet). A meaning longer than
a box of two or more lines gets a dim "(Shift+Down/Up scrolls) " before it and scrolls
with Shift+Down/Shift+Up (modal bindings; the list and field bind
neither). Then the list scrolls to its highlight (Textual 8.2.8's
`OptionList._on_resize` only clears caches, so a list shrunk by a
resize showed its top). A label typed in the field, new or existing, is
highlighted (scrolled into view, its meaning in the box); a new one's
line is `tag_label` ("no meaning recorded"). Before, at 80x24 with 14
labels the field for a new label and the key line were off the dialog.
CSS cannot do it: a `1fr` list in an `auto` dialog makes the dialog its
maximum height. `decide -i`'s `ChecklistModal` (carried tags with their note)
has the same line under its list (`#checklist-whole`, `show_whole`,
`fit_whole`), which for carried tags (`wholes`, `carried_wholes`, #630)
is the tag's line and its meaning (`meaning_words`, the tag dialog's
words: ": MEANING" or ": no meaning recorded"); `CategoryModal` is an
`OptionList`, which wraps, so it cuts nothing; its list's maximum is
set in Python (`fit_list`, #630: the dialog's 90% less gutter and the
title; with `max-height: 100%` alone it lost its bottom border at
80x24). Tests: `TestTagMeaningBox` at 80x24, 120x40, 60x20 and
60x14, and across `pilot.resize_terminal`, reads the screen as drawn
(`_compositor.render_strips`), with 14 labels and meanings written for
the tests (one of 727 characters for the cap and the scrolling);
`TestDecideInTheTUI.drive` takes a `size`.

**The log while the window is open (#575)**: `ChatHost.run_async` (all
three applications; a test lists them) runs inside `log_held()`: each root
handler that writes to the terminal is replaced by a `HeldLines` (a
`MemoryHandler` that puts each record into words when it comes) and writes
its records, in order, once the window has closed, also after an error.
Held, not shown as notices, since a log line may name a verdict that
blind mode hides. What a thread *prints* goes to Textual's own stream and is
lost.

Screens too small for the tag dialog (#655; tui.nw "Screens too small
for the dialog"): `fit_checklist` first calls `shed_chrome`, which
sheds `SHED_ORDER` (field-margin, keys -> `SHORT_KEYS` "Enter: done;
Escape: cancel", box, title) while `chrome_rows` (the dialog with the
list at one label and the box at one line, title and keys measured by
`wrapped_lines` at the dialog's width, the field `FIELD_ROWS` 3) is
taller than the screen (the field's margin counted as `FIELD_MARGIN`
whether shed or not, else two fittings take turns for ever, #1052); if
even all shed does not fit, the dialog is
hidden and `#tag-too-small` says "The screen is too small for this
dialog: it needs N lines and has M. Escape cancels; a larger window
shows the dialog." While it shows, the focus is None (Textual drops
it from hidden widgets), so only the dialog's bindings (cancel, abort)
act. Each fit starts from the whole dialog, so a larger
screen restores it (`focus_first` when the focus was lost);
`SCREEN_MARGIN` is not counted (60x14 sheds nothing, as before).
Measured: 50x12 sheds margin+keys, 40x10 also the box, 30x8 shows the
notice (needs 10). Tests: `TestTagMeaningBox.SMALL`,
`test_a_screen_too_small_sheds_the_chrome`,
`test_a_screen_far_too_small_says_so`,
`test_a_larger_screen_gets_the_chrome_back`.

## Abstracts looked up for the model (#844)

The first question about a paper without an abstract looks it up when it is
sent, and the model's tools do when they are asked for one (llm-screening.md
"An abstract that a model asks for"; tui.nw `sec:tui-lookups-on-demand`):
`looks_up=` of `PaperReviewApp`, `DecisionApp`, `ThemesApp`, `run_review` (False
by default; the commands pass `not no_enrich`). `ChatHost.on_app_thread(change)`
is how a turn's thread has the session changed and waits: anything else a turn
must wait for goes through it. No save inside a turn (0.9 s for 5,000 records, on
the thread that draws): the review saves at its end, `decide -i` (`persist`) and
`llm themes` (`save_lookups`) at the turn's end. `decide -i` reads the session
again for each paper, so a lookup that ends after moving on is on an old session
object, which is saved too (`save_lookups_left`). Each save confirms the lookups
that it has (`confirm_saved`); without that the closing line says "not saved".

## Brackets: text that is not ours in the TUI's markup (#836)

tui.nw `sec:tui-markup`. A title with brackets was read as Textual markup
and stopped the review screen (`MarkupError`). Whatever is not written in
the program (paper fields, labels, notes, names, errors) goes to a widget
or a notice as text alone (`Text`, `markup=False`) or, among tags of ours,
through `as_plain_markup` (a backslash before every `[`; a zero-width
space after a trailing backslash). Not `rich.markup.escape`: it escapes
`[` only before a-z # / @, and Textual reads more as a tag (`[KP]`).
Rich's `escape` is right only for what is printed on the terminal
(`prompt_for_report`, the rename lines).
`test_text_reaches_markup_through_the_one_escape` reads tui.py: a new
`Static`, `Label`, `notify` or `update` that puts a variable into markup
fails it; escape it, or list a piece whose tags are ours in `OUR_MARKUP`.

**Control characters (#1056, tui.nw `sec:tui-control-characters`)**: taken
out of the finished lines, not of the texts: `ChatHost.get_line_filters` adds
`PRINTABLE_LINES`, which every widget's strips pass, so a new dialog needs
nothing. They have no width, so they leave no mark (`[2J` is what is seen of
ESC [2J), unlike in the commands, whose `printable` (utils.nw) shows the
escape. Stored texts are unchanged, and a field gives back its text with
them. `TestControlCharacters` draws the list, the screens and every dialog
and looks at the strips; a new dialog needs a row in its table. Not covered:
what the commands print outside the window, but for the line at the exit on
followed works (`end_review`, through `printable`).

## The TUI's keys (#618)

tui.nw `sec:abstract-screen` ("The keys follow mutt's"),
`sec:tui-list-keys`, `sec:tui-keymap`. Mutt's keys from the installed
NeoMutt manual (version 2026-01-05, table 9.2 generic menu (#688), tables 9.3/9.4 index and pager
bindings, table 2.5 page-based menus, ch. 2 sec. 4.1 for `^G`).

- List (`PaperReviewApp.BINDINGS`): `q` quit, `j`/down `k`/up, `s`
  keep (was `K`), `T`, `d`, `C`, `r`, `o` sort (was `s`), `O` reverse
  sort (`sort(True)`, id `sort-reverse`: `SortModal(reversed_)` flips
  the choice in `dismiss`), `f` filter, `l` limit (#640; was a second
  key of the filter; "The limit" below),
  `F` "Paper filters" (label was "Search"), `e` notes (was `n`),
  `a`/`A`, `b`, `c`, F1 the keys' panel (`toggle_help`: Textual's
  `HelpPanel`, also the palette's "Keys"). On the list widget itself
  also `J`/`K` (cursor down/up, ids `next-paper`/`previous-paper`) and
  `p` (`app.open_pdf` → `open_paper_pdf`, the threaded opener of decide
  -i, now an app method; the issue's bug 1), and since #639 `t` pick,
  `P` pick by pattern, `ctrl+t` unpick by pattern, `;` apply to picked
  (ids `pick`, `pick-pattern`, `unpick-pattern`, `apply-to-picked`;
  "Picks and `;`" below), and since #641 `alt+v`/`alt+shift+v`
  collapse a work / all works, `ctrl+n,alt+n`/`alt+p` next/previous
  work, `alt+t` pick the work (ids `collapse-work`, `collapse-all`,
  `next-work`, `previous-work`, `pick-work`; "Threads" below). Since #688 the list widget
  also has Enter/Space open (id `open-paper`, posts `PaperList.Opened`), Home/`=` first and End/`*` last paper (`to_end`, ids
  `first-paper`/`last-paper`; before, Home/End/PgUp/PgDn scrolled the
  container without the cursor), `z`/PgDn and `Z`/PgUp a page of papers
  (`page_cursor`: view height // `ROW_LINES`; at an end "This is the
  last/first paper of the list."; ids `next-page`/`previous-page`,
  mutt's names, NOT the paper screens' `page-down`/`page-up`: mutt binds
  next-page per menu (z/PgDn generic 9.2, Space/PgDn pager 9.4) and
  `tui.keys` has no menu, so a shared id refused `page-down =
  pagedown,space` and let `pagedown,ctrl+f` take the list's `z`; PR
  #714 review), and `B`
  (`app.open_page`, id `open-page`; also on `AbstractScreen` and
  `DecideScreen`): `paper_page_url` = `pdf.doi_resolver_url(doi)` else
  `paper.url` only if its scheme is http(s) (`WEB_SCHEMES`; else "No
  web page: the record's URL is not http(s)."; a `-x` URL used to stop
  the TUI with webbrowser's ValueError, which is caught too), else "No
  page: ..."; opened with `webbrowser.get()` by `open_in_browser`: in
  `App.suspend()` when `runs_in_the_terminal` (GenericBrowser not
  Background, or UnixBrowser not `background`: lynx/w3m/elinks without
  a display) and the driver can suspend (`SuspendNotSupported`, headless
  and web drivers: opened without suspending), else directly; `open`
  giving false is said with the URL. Not refused in blind mode (page shows no
  decision). Tests stand in a `BackgroundBrowser` subclass for
  `webbrowser.get`.
  (`PaperList`, so they act only with the list focused and
  Screen's Tab focus binding loses to the widget's): `/` search
  (`LineModal`, last query prefilled), `n`/`N` next/previous match,
  Tab/Shift+Tab next/previous paper still to be screened
  (`to_screen`: blind mode on a sample paper → `blind_state ==
  "hidden"`, else pending or `source.is_unreviewed`). Search
  (`paper_matches`): case- and spacing-insensitive substring of title,
  authors, venue, year, abstract only (never status/tags/reasons/notes);
  search and jumps wrap ("Wrapped to the top./bottom."; "No other paper in
  the list matches 'q'./is still to be screened." when only the paper
  under the cursor matches).
- `u` (id `undo`, #642, mutt's undelete) takes back the person's last act
  of the run, in the list, on a paper's screen and in decide -i; details in
  session-corrections.md, "Taking back one's own decision".
- Labels are not called themes (#957): `T` is "Keep with labels" (its id
  `keep-with-themes` stays), the dialogs of `T` and `d` are titled by
  `labels_title(keep)` ("Keep with labels"/"Discard with labels") wherever
  one opens, decide -i too, and the paper screen shows the labels by kind
  (`label_sections` over review.nw's `labels_by_kind`, which asks
  `declared_kind`): "Reasons to keep"/"Reasons to discard" (the verdict's own
  first), "Themes", "Labels without a declared kind", "Notes and marks".
- Paper screen (`AbstractScreen`): `s` keep, `T`, `d`, `p`, `e` notes,
  `G` enrich (was `e`; "press G to enrich it"), `C`, `r`, `a`/`A`, `?`,
  `m`, `c`, `J`/`K` next/previous paper of the filtered list
  (`show_beside`: dismiss, then push the neighbour with
  `_on_abstract_closed`; no wrap, "This is the last/first paper of the
  list."), `B` browser, Escape/`q`/`i` back (`i`: mutt's pager exit,
  #688; `x` left out), `j`/Enter `k`/Backspace a line, Space/`-` a page (chunk
  `<<pager keys of a paper screen>>`, shared with `DecideScreen`).
- Model pane: `ctrl+o` go on (was `ctrl+g`), `ctrl+g` abort (stop the
  turn if `chat.busy`, else back), `ctrl+s` stop, `ctrl+t` the model's
  groups of tools (id `classify-tool`, tool-groups.md), Escape;
  the pane of `llm themes` (`ThemesScreen`, #832) has the same keys
  (`ctrl+t` since #913), Escape named "End" (id `back`), and `ctrl+y` saves the
  proposal (id `save-grouping`; `Input` does not bind it);
  all shown in the footer (maintainer's wish). PgUp/PgDn page HALF the
  log's height (#750, maintainer 2026-12-14: a whole page moved the line
  being read off the screen; "as Claude Code does"):
  `ChatScreen.action_page_text` (the pane's base since #832, shared
  with `llm themes`' `ThemesScreen`) calls `page_text(log, pages,
  half=True)`, which scrolls `scroll_relative(y=±half_page(log))`,
  `half_page` = `max(1, scrollable_content_region.height // 2)`, the
  height Textual's `scroll_page_down` adds. Same ids `page-up`/`page-down`
  (a keymap moves the pane's keys with the paper screens'). The paper
  screens keep whole pages (mutt's pager). Anchor: `scroll_relative` ->
  `scroll_to(release_anchor=True)` like `scroll_page_down`, so up
  releases, a half page down reaching the end re-anchors
  (`_check_anchor` from `watch_scroll_y`), and the at-end check
  (`scroll_end`) comes before the half-page branch. Review of PR #755:
  (1) `#chat-log` is `VerticalScroll(..., can_focus=False)`: a focusable
  log (Tab, a click) ran its own `pageup`/`pagedown` bindings first, a
  whole page, and at the end released the anchor (#626 again); a click
  on the log now leaves the focus in the Input. (2) A log shorter than
  the pane is anchored with a NEGATIVE `scroll_y` (the compositor's
  `set_reactive`, unvalidated), so `scroll_y >= max_scroll_y` was false
  and PgDn released the anchor; `page_text` now calls `scroll_end`
  on an anchored column (`is_anchored`) whenever `max_scroll_y <= 0`,
  for either key. Anchored only (second review of #755): a paper screen
  redrawn (`refresh(recompose=True)`) has a new column with
  `max_scroll_y` 0 until its layout, and the lazy `scroll_end` sent a
  long paper to its end on PgUp/`-` (also on PgDn/Space at the end
  branch); `TestPaging.test_the_paper_screen` presses `-`, PgUp and
  Space in the step that asks for the redraw (`drawn_with`). Tests:
  `TestPaging.test_the_pane_pages_by_half_its_log` and
  `..._of_decide_i_...` (run_for_real, distance vs the log's height),
  and the two end tests in `TestModelInTheTUI`, on `run_for_real` since
  #750 (no fixed pauses); since #755 also
  `test_tab_and_a_click_leave_the_pane_paging_by_half`,
  `test_a_page_up_and_back_down_during_a_turn_follows_again` and
  `test_paging_a_short_log_during_a_turn_keeps_following`.
- Every dialog: `ctrl+g` = Escape (`<<cancel on ctrl+g>>`, id `abort`,
  unshown; `ChoiceModal` in `on_key`). Tag dialog checklist and decide
  -i's `ChecklistModal` take `j`/`k` (`VimSelectionList`), and so does
  the category dialog (`VimOptionList`, ids `down`/`up`, #686; the
  reason dialog's `OptionList` is left to the blind-review branch).
- decide -i's summary line: "N paper(s) was/were left without an
  answer." when papers end `skipped` (J/K passed them, or gone).
- Sort dialog (#688): mutt's prompt letters (from the `neomutt`
  binary, "Sort (d)ate,(f)rm,...,(s)ubj"; the manual does not print it)
  as second keys: `s` title, `d` year, `f` author (ascending, same
  bindings/ids as `t`/`y`/`a`); no capitals for them, `O` reverses. The
  filter dialog keeps `K` for Kept.
- Ids: every binding has one (`test_every_binding_has_an_id`; within a
  class one id = one action). An id is a meaning across screens
  (`keep`, `down`, `cancel`, `abort`, `back`, ...). A keymap entry
  replaces all keys of the id. Textual 8.2.8's `apply_keymap` deletes
  a binding whose key a setting takes and reports it to
  `handle_bindings_clash` only if it has no id, so with ids every clash
  is silent; `usable_keymap` therefore checks the chains Textual
  resolves a key along (`binding_chains`, `KeyChain(nodes, app, cut,
  home)`, one set per app: the focused widget first, then the screen,
  then the app. PaperList > Screen and VerticalScroll > DecideScreen
  are `home` (the app's bindings are theirs); VerticalScroll >
  AbstractScreen/ContextScreen; Input > ConversationScreen; for the
  third app, `ThemesApp` of `llm themes` (#832, not `home`), Input >
  ThemesScreen and the dialogs (`ChatScreen`, the panes' base, is
  checked within its subclasses); dialogs per
  focusable widget (`dialog_chains`: TagList or TagInput >
  TagSelectionModal, ItemChecklist > ChecklistModal, LineInput >
  LineModal/ReasonModal/ReviewerNameModal, Input > SearchFiltersModal,
  OptionList > ReasonModal, VimOptionList > CategoryModal, Button or
  SelectionList >
  SearchFiltersModal, VerticalScroll > ChoiceModal; every dialog with
  both apps, deliberately conservative; some dialog chains find nothing
  another does not today and are kept for future bindings), every
  other class alone).
  `chain_maps` lays the bindings out in Textual's order: the app's
  priority bindings first in every chain, dialogs included
  (`App._check_bindings(priority=True)` walks the whole
  `_binding_chain`), then the focused widget up; a dialog (`cut`) drops
  the app's other bindings; a focused Input's `check_consume_key` makes
  every printable key a later node binds typed text (`TYPED`); the
  later priority bindings' typed keys come after it (Textual drops them;
  kept so `apply = space` is seen to lose its only key). The first part
  binding a key acts (`acting_bindings`). Values are first normalised
  with `App._normalize_keymap` (what `set_keymap` does: strip, one
  character to its name, `/` is `slash`) and handed on normalised; each
  key must be one a terminal sends under that name (`key_problem`: a
  printable character's name, a modifier-free `Keys` name but `return`
  or a `_keyboard_protocol.FUNCTIONAL_KEYS` name (pause, menu, f25),
  with modifiers alt/ctrl/hyper/meta/shift/super in that order, a Ctrl
  or Alt letter in lower case, no `shift+` alone on a character). Textual
  turns on the kitty keyboard protocol (report all keys) at start, so
  `key_reach` says whether a key comes without it (`LEGACY_KEYS` from
  `ANSI_SEQUENCES_KEYS`, characters, alt+letter/digit) and with it
  (protocol names, characters by name, never `ctrl+@`); verified by
  feeding `XTermParser`: legacy `\t` is tab, `CSI 105;5u` ctrl+i,
  `\x00` ctrl+@, `CSI 32;5u` ctrl+space, `ESC ^X` ctrl+x, `ESC /`
  slash, `CSI 64;5u` ctrl+at. A value must keep a key for each kind
  (`reach_problem`): `ctrl+i` alone is left out ("... add tab"),
  `ctrl+i,ctrl+b`, `ctrl+space,ctrl+@` and `s,pause` pass. Left out,
  with a notification at start (`tell_keymap_warnings`, 30 s): a value
  with a key no terminal sends (`back = esc`, `abort = ctrl+G`) or
  without a key for one kind (`stop-run = ctrl+i`); an app priority
  binding given a key
  without Ctrl/Alt or a function key (`tui.keys.stop-run = y` would
  pre-empt `ChoiceModal.on_key`'s `y`); a setting that takes a key from
  an unmoved binding, or lands on (or leaves) a key whose other bindings
  of the node Textual then deletes; one that lands on a key an earlier
  part of the chain holds for another meaning (`keep = slash`: the
  list's search; `ask-model = home`: the paper screen's scroll; `cancel
  = j`: the tag dialog's list), but not an app binding outside the
  `home` chains (the screen's key by design) and not a key the field
  types while the binding keeps a key that acts there or had none before
  (`back = q,escape` passes, `back = h` does not); two meanings on a
  key; an unknown id. Iterated (half a swap). Textual's scroll actions
  raise `SkipAction` when there is nothing to scroll; the check takes
  their keys as held. Before the #618 fix rounds each class was checked
  alone, then without focused widgets and priority bindings, then on
  the values as written (`keep = /` passed).

## The limit: mutt's patterns (#640)

Language: `limit.nw` (`scholar.limit`, no TUI, no network); the TUI's
side: tui.nw `sec:tui-limit`. Mutt's manual = installed NeoMutt
2026-01-05, ch. 4 sec. 3 (patterns), sec. 2 (regex, smart case).

- Atoms (`ATOM_KINDS`): paper `~A`, `~t` title, `~a` an author, `~v`
  venue, `~y` year, `~b` abstract, `~B` cached full text, `~E` the same by a regex, `~p`
  provider, `~i` DOI or `Paper.id`, `~T` picked (#639; the row's
  `LimitRow.picked`, allowed in blind mode), `~W` part of a collapsed
  work of 2+ copies (#749: mutt's `~v`, "messages part of a collapsed
  thread.", table 4.4; `~v` stays the venue, maintainer 2026-12-14; `W`
  is in no row of mutt's table; `LimitRow.collapsed`, the TUI's
  `collapsed_test` = no copy in `app.expanded`; allowed in blind mode:
  works are session links, collapse is the view; re-matched at every
  drawing, so expanding a work under `l ~W` drops it, the list may go
  empty, `l ~A` restores); decision (`AtomKind.decision`,
  refused in blind mode) `~s` status (prefix of kept/discarded/pending),
  `~Y` a tag (always ignoring case, #815: tags are folded), `~o` source value (llm, agent_reviewed, ...), `~n`
  confidence in percent as the row shows it (`int(c*100)`), `~f` who
  decided (human_by, agent_by, llm_model), `~U`/`~R` unreviewed /
  reviewed machine decision (= filter's `l`/`L`). Ranges (`~y`, `~n`):
  `N`, `A-B`, `A-`, `-B`, `<A`, `>A` (bounds of `<`/`>` excluded, mutt
  table 4.8); `A>B` refused; no year/confidence = in no range.
- Text atoms: Python `re` (not POSIX: no `\<`/`\>`, and `[[:upper:]]` is a set to re, FutureWarning, matches neither "ABC" nor "pure"), mutt's smart case (upper case letter in the
  operand = case-sensitive); `=x` = the operand as text (re.escape),
  same smart case; field text with white space runs made one space; a
  list (authors, tags, deciders) matches if one item does.
- Words: end at white space, `|`, `)`; quotes keep them; quoted and
  bare parts that touch are one word; a backslash takes the next
  character and is removed (mutt strips one level: regex `\b` is
  typed `\\b`). `~a (A|B)` = `(~a A | ~a B)` (the unnumbered example after mutt's ex. 4.6: `~f
  ("Jim..."|"Ed...")`). Precedence `!` > juxtaposition (AND) > `|`.
- No unescaped `~ = %` -> simple search = the list's `/`
  (`paper_matches`, moved here from tui.nw; tui imports it); `all`,
  `.`, `^` = `~A`.
- What does not read is a `LimitError`, whatever it is (#900): a `!`
  with nothing after it ("Nothing follows the ! at character N"), more
  than `PATTERN_MAX_DEPTH` (100) levels of `!` and `(`.
  `test_a_random_pattern_reads_or_is_a_limit_error` tries 3000 seeded
  random patterns; add a new atom's or operator's pieces there.
- `~B QUERY` and `~E REGEX` (#892: the counterpart of `sessions grep
  -E`; the case is the text search's, none): `read_grep_options(...,
  fields=("fulltext",))` and `.search(passages=False)` on `cached_full_text(paper)` (no fetch, no extract:
  a cached PDF without text is unknown); `=B` = `~B`; grep refusals
  (NOT, field codes) -> `LimitError`. `GrepRecord` cached per
  ((letter, operand), paper id) in `Limit.verdicts` for the limit's life.
  `--near` has no atom (one operand; `DIFFERENCES` in test_textsearch.py).
- **A regular expression that does not end** (#892; text-search.md, "A
  pattern is stopped"): text atoms (`text_test`) and `~E` run through
  `run_pattern`. A stopped one leaves the row unknown (unless another
  text of the atom matched); `Limit.stopped` {paper id: message};
  `unknown_texts` (count) and `unknown_patterns` (messages) split
  `Limit.unknown`; `Selection.stopped`; `unknown_patterns_notice(said,
  left_out)` (a part per reason) in the TUI's notice and
  `limit_selection_lines`. Answers of a text atom's slow expressions are
  kept under a SHA-256 of the text (none for `ONE_WAY` words, none for
  `pattern-no-time`), so a redraw does not wait again.
- **What to know of a pattern** (`Limit.remarks`, `Selection.remarks`): a
  single backslash that the reader took from a letter or digit of a
  regular expression's escape (`~E '\bcode\b'` is read as `bcodeb`), and a
  `~E` range that does not find a member. Said once by the TUI
  (`say_unknown_texts`) and by `limit_selection_lines`.
- **Matched off the event loop** (#892 review; tui.nw
  `sec:tui-limit-ahead`, limit.nw `sec:limit-ahead`):
  `App.answer_ahead(limit, decisions, then)` has `limit.ahead()`, a limit
  of its own (same pattern, copies of the answers, no time in all, its own
  `PatternProcess`), judge the rows in a thread (`LimitRun`,
  `Limit.answer_ahead(rows, stop)`), waits `MATCH_AT_ONCE` = 0.2 s, else
  shows `MatchingScreen` ("Matching PATTERN: N of M papers. Escape
  stops."), and gives `then` the judged limit (`for_the_list`) or None when
  stopped. Used by `l`, `P`/unpick, `f` and `F` (`change_filter`, which
  sets the filter only when the rows are judged). The thread never touches
  the list's own limit: sharing it let a redraw run a slow pattern on the
  loop for 29 s. The loop itself has `DRAWING_SECONDS` = 2 s for new texts.
  Never call a new limit's `matches` over many rows on the loop.
  TUI tests that limit by `~B`/`~E` or a slow pattern wait with
  `until_matched`. A command has no total (`command_limit`).
- A PDF cache on an absent drive (#883): a command's `~B` raises
  (`command_limit` reads with `cached_full_text`); the TUI gives
  `Limit` `reachable_full_text`, whose `cache-unreachable` is unknown,
  not kept in `verdicts`, and its words in `Limit.unreachable`, which
  the notice shows in place of the advice to fetch. The paper screen
  says "PDF: not known. The PDF cache ...; text: not known", `p` says
  "No PDF opened: ..." and fetches nothing, `?` says why the pane stays
  shut.
- Three values (Kleene): only `~B`, `~E` and an atom whose expression was
  stopped can be unknown; `!unknown` unknown;
  AND false if a part is false else unknown; OR true if a part is true;
  `AllOf`/`AnyOf` short-circuit, so cheap atoms first spare text reads.
  Shown = True only. `Limit.unknown` = paper ids whose WHOLE pattern was unknown (added in `matches` when the value is None, not by the `~B` atom: `~B x | ~y 2020` on a 2020 paper is not counted; PR #738 review).
- `LimitRow(decision, picked)`: one decision. Since #641 the TUI matches
  a work's row copy by copy (`view_decisions`) and shows it when any
  copy matches, with a matching copy on the row ("Threads" below).
- TUI: `l` -> `LineModal(LIMIT_QUESTION, limit_typed or limit.text)`
  -> `take_limit`. Empty: nothing changes ("No pattern given ...; ~A
  shows every paper."), as `/`'s empty query. Unreadable: "Limit not
  applied: <LimitError>", text offered again. No match: not applied
  ("No paper in the list matches X; the limit stays as it was.").
  `~A`/`all`: clears pattern and status filter (in blind mode the
  pattern only; the sample stays). `get_filtered_decisions` = status
  filter AND search filters AND pattern. Status bar: "Limit: FILTER and
  PATTERN (n)" (`limit_status`; was "Filter: X (n)"), brackets shown
  via `as_plain_markup` (below, "Brackets"). `~B` unknowns:
  "N papers have no cached full text ... nothing was fetched ...".
- Blind: `refuses_a_decision_limit` (by syntax, names the atoms only,
  same words whatever is hidden); `b` on -> `drop_a_decision_limit`.
- decide -i: no list, no limit.
- One selection path (#865): `Limit.select(decisions, picked=,
  collapsed=)` is THE selection; the TUI's
  `<<keep the rows the limit's pattern lets through>>` calls it with its
  picks and `collapsed_test()`, the commands without them. Do not loop
  over `matches` elsewhere.
- In a command (limit.nw `sec:limit-command`): `command_limit(text)` =
  `Limit(text)` + refusal of the atoms with `AtomKind.view` (`~T`,
  `~W`) anywhere in the tree (LimitError "~T reads what the reviewer
  picked or collapsed in the review TUI, which a command does not
  have; ..."; NOT treated as false: `!~T` would select everything);
  `select_decisions(limit, decisions)` -> `Selection(pattern,
  decisions, total, unknown)` (selected in session order; `total` =
  all decisions given; `unknown` = `len(limit.unknown)`).
  `unknown_texts_notice(count, left_out)` is the TUI's `~B` notice too
  ("not shown" / "not selected"); `command_atoms_help()` lists the
  atoms but the view's, for the commands' help.
  One theme = `~s kept ~Y ^THEME$` (anchored: `~Y` searches a regex
  in each label, so bare `~Y THEME` also selects `THEME-online`,
  `no-THEME`; matcher kept mutt's; `^Retrieval-Practice$` meets the
  folded `retrieval-practice`; test_an_anchored_label_is_the_one_label).
  Copies: each decision judged alone, as the list's `view_decisions`;
  a per-record format lists the selected records, a per-work format
  (audit table) a work when one of its copies is selected, its row
  built from all copies (= the whole table's row).
  - `sessions export --limit PATTERN` (cli.nw `sec:export-limit`): csv,
    latex (+ .bib), table, all; screen sheet REFUSED (its own
    selection options; tier counts/rest samples are whole-session
    counts); unreadable / `~T` / `~W` -> status 2 before the session
    is read; empty selection -> status 1, nothing written; prints "The
    pattern P selects N of the session's M records." (+ unknown
    notice). What the documents say: exports-latex.md.
  - `sessions grep --limit PATTERN`: `--status a --status b` is read as
    `~s a | ~s b` (own check/message kept); both given = one pattern
    `(status part) (limit)`; the `--limit` text is read alone first
    for error places; the chosen records feed both the search and the
    fetch count; JSON `begin` has `"limit"` only when given; stderr
    says the selection line only with `--limit`.
  - The report asked for after the TUI (`sessions resume -R`, `search
    --review -R`; there is no export key): `prompt_for_report(session,
    app)` asks "Save only these papers?" (default no) when the list was
    limited, `report_selection(app)` (#868, tui.nw
    `sec:tui-report-limit`). The status filter joins as its atom
    (`FILTER_PATTERNS`); a filter without one is named as left out; in
    blind review nothing is asked and the report is of the whole session.
  - Not moved, on purpose (#868): `llm sample --kept/--discarded` (two of
    six conditions of `sample_population`) and `llm synthesize -t THEME`
    (one pass makes every theme's group). Tests in llm_review.nw hold them
    to `~s kept ~U` and `~s kept ~Y '^THEME$'`. Nor the screen sheet's
    `--pending`/`--sample`/tiers and `sessions show`'s lists.
- Tests: test_limit.py (parser, matcher, mutt's examples 4.6 and the
  `~t work ~f smith` one, errors, `~B` with the text search's test
  paper and the real cache, `command_limit`/`select_decisions`); tui
  `TestTheLimit` through `run_for_real`; cli `TestExportLimit` (the
  TUI's list on TestThreads' session vs export csv/table/latex and
  grep -l, the captions, the refusals).

## Picks and `;`: deciding several papers at once (#639)

tui.nw `sec:tui-picks`. Mutt's tag, called a **pick** in code and UI
(scholar's "tags" are labels; "mark" is the row's status/machine marks
and the label `bears-on-claim`). Stored nowhere: `app.picked` = set of
`id(decision)` for the run (same objects all run, as `blind_queue`).

- Keys on `PaperList` (list focus only): `t` toggle + cursor down
  (mutt's `$resolve`, default yes), `P` pick by pattern (mutt's `T` is
  scholar's keep-with-themes; `P` = parent-message in mutt, no threads
  here), `ctrl+t` unpick by pattern (mutt's `^T`; the conversation screen's
  `ctrl+t`, #624, is another chain), `;` apply (mutt's tag-prefix).
  Mutt's `Esc t` (tag-thread) is `alt+t` since #641 (pick every copy of
  the work). Row: `*` after the status mark (mutt table 2.8), in the
  space that was there; `+` when only some copies of a collapsed work's
  row are picked. Status bar "Picked: N" (records) when N > 0.
- `P`/`ctrl+t` take the limit's patterns (`Limit`, refusals "Nothing
  picked: ..."), over the papers shown (mutt: non-hidden); blind mode
  refuses decision atoms (`refuses_a_decision_limit(refused=)`). A pick or unpick by a pattern with decision atoms sets `picked_by_decision`; `b` on then drops ALL picks with a notice (`drop_picks_of_the_decision`, beside `drop_a_decision_limit` in `<<drop what reads the decision as blind mode starts>>`): else P "~s kept", b, l "~T" told the hidden sample's verdicts. Picks by `t` or by own-field patterns stay, unless a decision pattern changed the picks since blind mode last started (then all go: picks are not told apart); every start clears the flag, dropped or not, so a `t` pick after the drop stays (#740, `test_a_pick_by_hand_after_the_drop_stays`; the clearing was already in the code, only untested). Then `drop_picks_outside_the_sample` (#758, its own chunk `<<drop the picks outside the sample as blind mode starts>>`, after the decision drop): picks not in `sampled_for_review` go, notice "N picks outside the review sample are dropped: blind mode screens the sample only. K paper(s) still picked."; picks of sampled papers hidden by the limit stay (`test_a_sampled_pick_the_limit_hides_stays`). `b` asks the name (when none) BEFORE anything changes: `switch_blind_on` (blind, sample filter, both drops, `drop_a_decision_limit`) runs only once named, so Escape on the name keeps picks, limit and filter (`test_a_name_refused_keeps_the_picks`; before the PR #761 review the drops ran before the question). `--blind` at mount still turns on before asking (the list is first drawn under the question). Chosen over "`;` in blind mode acts on picks in view only": keeps `pick_targets`' invariant (every pick in blind mode is in the sample) so `;`, `~T`, marks and "Picked" need no blind rule (`test_blind_mode_drops_picks_outside_the_sample`).
- `;`: `ChoiceModal` of the decisions with the app's keys as the
  keymap left them (`batch_keys`: `_merge_bindings().copy()` +
  `apply_keymap(app._keymap)`, ids keep / keep-with-themes / discard /
  confirm); question says how many picked are outside the limit (all
  picked are decided, shown or not). `T`/`d`: one `TagSelectionModal`
  (`T` ticks the tags all picked papers not hidden by `label_hider`
  hold; `d` goes through `discard_dialog`: each paper's carried tags
  ticked and kept on the papers holding them, a motivation none of
  them holds required, #746, #762). Then whose-the-unnamed question once if any paper needs it
  (`asks_who_decides`, answer is the run's). Then ONE reason
  (`LineModal`; Enter empty = none, Escape cancels; > 
  `MAX_AGENT_REASON_CHARS` refused).
- Checked first (maintainer, 2026-12-13): `batch_refusal` per paper:
  blind hidden ("blind mode hides its decision ..." same words whatever
  is hidden) / own; `C` on a non-unreviewed or misfitting category;
  category rule (`decision_refusal`); a changed unreviewed machine
  decision without the batch's reason ("needs a reason"). Refusals ->
  `ChoiceModal` listing "title: why" with `a` apply to the other K /
  `c` cancel (Escape = c; all refused -> only `c`). No copies check:
  the picks are records the reviewer chose (decide -i's `copies_refusal`
  is for its whole-paper decisions; a collapsed work's row asks about
  copies decided apart itself, #641). Since #641 `batch_refusal(...,
  hides)` also refuses, in blind mode, a decision `label_hider` hides
  (an unreviewed machine decision on a copy of a hidden paper's work,
  e.g. picked with its work's row) with "blind mode hides it: " +
  `HIDDEN_VERDICT_WORDS`, before any check that reads it. The refusal
  dialog is `check_then_apply(choice, tags, reason, decisions, what,
  name, nouns)`, shared with a work's row; `apply_batch(..., nouns)`.
  Before any of that, `;` in blind mode refuses a batch whose every
  pick `label_hider` hides (`refuses_a_hidden_batch` in
  `action_apply_to_picked`, before the choice dialog; notice
  `BATCH_HIDDEN`, the words of `refuses_a_hidden_work`'s `WORK_HIDDEN`;
  picks kept, nothing recorded; #768: before, the reviewer chose a
  decision, answered the tag dialog and the reason prompt, then saw
  every paper refused; tui `TestBlindReview.
  test_an_all_hidden_batch_is_refused_at_once`). A batch with one pick
  in sight goes on, its hidden picks refused per paper (tests
  `TestThePicks.test_blind_review` and `TestThreads.
  test_blind_picks_of_a_work` add a revealed sampled paper for that).
- Applied via `decide_as_human(batch=)` / `confirm_as_human(batch=)`
  with a `PickedBatch(batch_id, at, reason)`: every decision gets
  `human_batch` = `picked_batch_id(at, n)` =
  `tui-YYYYMMDDTHHMMSSZ-N` (N-th batch of the run), one
  `human_decided_at`, the reason (else a kept human reason as alone).
  `sessions check-batches` checks it: the text only counts batches
  ("Stored batches ...: N, ...; k with findings") and names an id only
  for a batch with findings; `-f json` `batches` lists it (what "human
  decisions", batch id, rows); with a reason it is also a stored run of
  one reason ("human NAME, TIME (N human decisions)"). `sessions reset
  --batch ID --by NAME` resets it when NAME is the reviewer who decided
  it (#739, maintainer 2026-12-13; `human_by`, stripped); without
  `--by`, with another name, or for a TUI run without a name it is
  refused (exit 2, "N selected decision(s) were made or confirmed by a
  human ...", nothing saved). The verdicts taken back leave agreement
  (`taken_back`, session-corrections.md). Pinned by
  `test_the_batch_is_stored_once` (all three). Decided papers leave the picks; refused stay picked. One
  notice names the batch id. Saved once at the end of the run, as
  every key.
- Tests: tui `TestThePicks` (run_for_real): `t`, patterns, `;` with
  `s`/`T`/`d`/`C`, a refusal with both answers, all refused, blind,
  keymap-moved key, whose-question once, the save writes once and the
  stored batch is in `stored_batch_check`; test_limit `test_picked_rows`.

## The list widget (#837)

tui.nw `sec:tui-row-text`, `sec:tui-list-drawing`, `TestTheListIsDrawn`.
Until January 2027 a `ListView` with a widget per row, all made anew at
every drawing (the issue: 203 s to open a session of 11,162 papers, 461 s
to come back from a paper). Now `PaperList(ScrollView)` of Textual's Line
API, which makes the text of the rows in sight only. Measure with
`doc/eval/paper-list/measure.py`.

- A row's text comes from ONE function, `paper_row_text(row, marks,
  width)`; `RowMarks` is what the app knows beside the decision
  (`row_marker()`: what is the same for all rows once per drawing, the
  rest per row seen). Always two lines (`ROW_LINES`; a row's line is a
  multiplication, so never let a row wrap). `fit_cells` cuts the title and the
  authors by terminal cells; marks, year, provider and "N copies" are
  never cut. Foreign text goes in as plain `Content`, only our marks
  through `Content.from_markup` (#836's guard looks at it).
- One cursor: `PaperList.index`. The app's old `current_index` is gone.
  `_refresh_list(at=, on=)`: `at` a row number, `on` a test of a row
  (returns whether one was found), neither = the row number stays. A
  decision, a batch and a closed paper keep the number; a sort and a
  lookup follow the paper (`keeping_the_row`); a limit starts at 0.
- A key acts on the drawn row. `get_current_row()` compares
  `thread_key(session)` with `drawn_key`; when they differ it draws again
  with the cursor on the same decision (`held_as`, by `decision_id`), or
  says `ROW_GONE` and returns None. So a key asks for its row ONCE and
  hands it on (`decides_the_work(row, choice)`): a second question after
  a refusal gets the neighbour. Every dialog about a paper carries
  the decision it was opened for, and its answer goes through `still_held`
  (one paper) or `still_held_all` (`;` and a work, in `check_then_apply`:
  the gone are named, the others decided, picks follow the new object). `chosen_row()` adds the notice for an
  empty list.
- Up/Down are bound in `PaperList` without ids (ListView's words, for
  F1), else `ScrollView` scrolls with them. A click opens a paper only when press and release are
  on one row (the whole list is one widget, so a drag ends in a click).
  Selecting text with the mouse: `apply_offsets` + `get_selection`.
- Tests read the list with `listed(app)` (all rows, uncut), `cursor_row`
  and `screen_text(app)` (`sec:tui-reading-the-list`); a "not in text"
  test that queries `Static` itself does not see the list. What is drawn:
  `TestTheListIsDrawn.drawn`. Work is tested by counting calls of
  `paper_row_text`, not by time.

## Threads: the copies of a work (#641)

tui.nw `sec:tui-threads` (`work_threads`, `ListRow`, `list_rows`,
`TestThreads`). Maintainer's decision (2026-12-13, on the issue): a
decision on a collapsed work's row goes to every copy, as `sessions
decide`'s copies rule; expanding lets one copy be decided alone.

- One work = what the session's own links join (union-find over
  `session.decisions`, `work_threads(session)` -> `{id(d): tuple}`, one
  tuple per work in session order): (1) copies under one id in one
  `copy_unions` union (one title under a DOI id; hash id only when
  `plausibly_same_work`; an ambiguous copy alone); (2) a DOI-less copy
  and its DOI copy (`doi_copy_of` with `versions` over one paper per id,
  a published DOI before a preprint's, so two copies
  under one DOI do not make the target ambiguous, and `one_work_for_sure`:
  a copy without year or first author is only a possible copy); (3)
  `version_link_dois` (preprint/published links) naming another
  decision's id (`newer_versions` left out); (4) `renamed_copy_pairs` +
  `folded_then_renamed_pairs`. Namesakes join nothing (each link has its
  guard). No guessed links (no `audit_work_key`). A chain may join
  beyond one link's year guard (DOI-less 2020 ~ DOI 2021 ~ version link
  2022); `copy_unions` under one id does not chain (it compares with the
  union's earliest copy).
- Shown copy (`shown_first`): published with DOI, then preprint DOI
  (`utils.is_preprint_paper`), then DOI-less, session order within;
  among the copies the limit lets through. Rationale: the copy a fold
  or a version dedup keeps.
- Rows: `view_decisions()` (old `get_filtered_decisions` body: status
  filter, search filters, pattern, per decision) -> `list_rows()`: a
  work at its first viewed copy's place; collapsed = one row, `copies`
  = every copy of the work (also those outside the limit), `shown` =
  copies in view, `viewed` = the work's copies in view (same on every
  row of the work); expanded = one row per viewed copy (`branch` `|-> ` /
  last `` `-> ``, plain ASCII; "copy i of N"). Collapsed
  row's 2nd line "N copies" (+ ", decided apart" when two decided
  copies' `decision_verdict` differ, not in blind mode when hidden).
  `get_filtered_decisions()` = the rows' decisions (moves, search, J/K
  on the paper screen); `get_current_row()` = the DRAWN row ("The list
  widget" below). Works are cached in
  `app.works` = (`thread_key(session)`, works), found again when the key
  changes (ids of decisions and papers, titles, `renamed`, `folded`;
  papers are replaced, not changed, by adoption (`replace`, preprint.nw)
  and enrichment (`replace`/`merge_with`), except `enrich_paper`'s
  in-place text cleaning: ids are cached properties, but
  `doi_copy_index` hashes a DOI copy's title live, hence the title); `work_threads` took 0.37 s
  on 10,000 decisions on one machine. Default: collapsed. The note mark of a collapsed
  row: a note on ANY of its copies.
  `app.expanded` = ids of decisions of expanded works. Status bar
  "Works with copies: N" when N > 0; the kept/discarded/pending counts
  stay counts of records; the limit's "(n)" counts rows.
- Keys (PaperList, ids): `alt+v` collapse-work (mutt Esc v),
  `alt+shift+v` collapse-all (Esc V; collapses all, or expands all when
  none expanded), `ctrl+n,alt+n` next-work (^N, Esc n), `alt+p`
  previous-work (Esc p; mutt's ^P is Textual's palette, a priority app
  binding), `alt+t` pick-work (Esc t). NeoMutt manual 2026-01-05 table
  2.13. No wrap ("This is the last/first work of the list."); a paper
  without a copy: "This paper has no other copy in the session."
- A decision on a collapsed row (`decides_the_work` in `action_keep`,
  `_keep_with_themes`, `_discard`, `_confirm_llm`; the copies are
  `work_copies(row)`: None for an expanded/single row; in blind mode
  ONLY the viewed copies (`row.shown`), None when one is left (that copy
  is decided as on its own row, a hidden one taking the blind verdict).
  Before round 2 of the review, `C` after a lone hidden copy's verdict
  confirmed a copy outside the sample): blind check for the
  whole work (`hides_a_copy`: any copy `label_hider` hides -> refused
  whole, `WORK_HIDDEN`, nothing recorded, no per-copy words;
  `refuses_a_hidden_work`) -> copies decided apart (confirm too):
  ChoiceModal naming them (`copy_conflict_line`), `a` all (for C:
  "confirm each copy's own verdict") / `c` cancel (the TUI's
  `--all-copies`) -> tags once (T: common tags ticked; d: each copy's
  carried tags ticked and kept where held, #746) -> whose
  question once -> ONE reason (`LineModal`, `WORK_REASON`) only when a
  decided copy's verdict changes -> `batch_reasoned(..., decisions=)` ->
  per-copy `batch_refusal` (blind, confirm rule, category rule, needs a
  reason), refused copies named "id (provider): why", `a` apply to the
  others / `c` -> `apply_batch`: one batch id/time/reason on every copy
  ("Discard: 3 copies of the work as batch tui-..."). `r` on a collapsed
  row refused (`WORK_REASON_ALONE`); a cancel says `WORK_CANCELLED`
  ("Nothing recorded: the copies stay as they are."), not the batch's
  words (`check_then_apply(..., cancelled=)`). The paper screen of a
  collapsed row (Enter; J/K go by rows, `show_beside` -> `paper_screen
  (row)`) is the work's (maintainer, review of PR #747):
  `AbstractScreen(copies=work_copies(row))`, a line `WORK_SCREEN_LINE`,
  s/T/d/C refuse a hidden work on the screen, else dismiss it and run
  `app.decide_work(copies, choice)` (its questions open over the list;
  a cancel leaves the reviewer there), `r` refused. An expanded copy's screen decides it alone. e/p/B open no
  paper screen and act on the shown copy.
- Blind: a collapsed row is hidden (B, no machine mark, no "decided
  apart") when any copy is `label_hider`-hidden (`row_hidden`); an
  expanded copy's row is judged alone, as before threads. In blind mode
  the view is the sample, so only sampled copies make rows; the copies
  outside it are still in `copies` of a collapsed row, but in blind
  mode they are neither decided nor picked from the row
  (`work_copies` uses `shown`, `pick_targets` uses `viewed`).
  `PaperReviewApp.copy_of_hidden` (so `label_hider`, `paper_hidden`)
  counts a hidden decision's whole thread too, not only
  `same_work_as_any`: a rename whose title changed is joined by the
  threads but not by titles, and `;` named such a copy's LLM verdict
  ("needs a reason", review of PR #747). Errs on the side of hiding: a
  question about a pending copy asks first (`paper_hidden`), but
  `copies_of` (`surely_same_work`) does not unblind a thread-only copy,
  whose verdict then stays blind. Picks in blind mode
  (`pick_targets`: t, alt+t, P, ctrl+t, and the row's `*`/`+`) take only
  the viewed copies, and picks from before `b` outside the sample are
  dropped as it starts (#758), so `;` never decides a record outside the
  sample.
- Limit: atoms per copy; a work's row is shown when any viewed copy
  matches, showing a matching copy. `~T` true when a viewed copy is
  picked; `~W` (#749) true of every copy of a collapsed work. `t` on a collapsed row (and `alt+t` on any) toggles every copy
  (all picked -> unpick all); `P`/`ctrl+t` pick/unpick every copy of a
  row any viewed copy of which matches. The manual does not say what
  `t` does on a collapsed thread (it says only "Collapsing a thread
  displays only the first message in the thread and hides the others").
- Tests: tui `TestThreads` (session made by `create_review_session` from
  deduplicated `SearchResult`s of three searches: a version-linked
  preprint, a DOI-less copy, a namesake of 2009, a DOI-less copy without
  a year; one-id copies by save/load; a rename by `record_rename`;
  run_for_real for the keys, a decision on the row and on an expanded
  copy, a refused copy with both answers, copies decided apart, blind
  row / refusal / blind verdict on an expanded copy / `;` of a picked
  work, the limit and picks; since the review: the shown copy whatever
  search came first, no reason when nothing changes, two copies under
  one DOI + a DOI-less one = one work of 3, the paper screen of a work,
  a renamed copy with a new title in blind mode (picks, `;`, the lone
  hidden copy's blind verdict), a note on any copy).
