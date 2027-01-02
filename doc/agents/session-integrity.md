# Session arguments and session integrity

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Session Arguments

Every command that takes a saved session (`sessions show/export/decide/
relabel/reset/set-abstract/screen/resume/reconcile/check`, `llm classify/status/context/
synthesize/sample`, `enrich`, `verify`) opens it with
`cli.open_session_argument` → `review.load_session_argument` →
`resolve_session_argument` (#237, review.nw `sec:session-arguments`):
an argument ending in `.json` names that file in the sessions dir; a
`.json` path is accepted only into the sessions dir, any other
directory → `SessionArgumentError` "give a file name in <dir>" (taking
the base name had opened the live file of that name instead). Any
argument is also tried as `<arg>.json` and as its query's hash file.
More than one existing file → `AmbiguousSessionError` (a
`SessionArgumentError`; message names each file and what it holds,
`describe_session_file`). Both → exit 2, nothing read or written. One
file → read with `read_session_file` (the same file as the old
`load_session` lookup); none → None, also for a query too long to be a
file name. Tests of the commands stub `review.load_session_argument`.
`sessions reconcile` re-reads the resolved file under the lock. `llm
sample` and `sessions check` load a session named twice (`x x.json`)
once (by `session_file_path`). The `sessions list` table shows `name
(argument)` when they differ (`session_list_name`).
`session_argument(session)` /
`session_argument_for(label, path)` give what to type: the label, or
the file name when the label opens another file or fits two; used by
`list_sessions` (`argument` key), shell completion, `llm sample`'s drawn
list and `--report`'s "not yet reviewed" list (`SampleReport.unreviewed`
holds arguments). Never call `load_session` on a user-typed argument.

## Session Integrity

Commands that load a session and save it much later (`scholar enrich`,
`verify`, the TUI) used to overwrite whatever was saved in between. That
is how two classified sessions lost every decision and their research
context (#107). `review.save_session` now:

- **merges**: it re-reads the file and does a three-way merge against
  `session._baseline` (`SessionBaseline`, recorded by `read_session_file`
  and after each save). Decision fields and `research_context` this
  process did not change take the on-disk value (a changed one wins, so
  `llm context --edit` compares the file's context under the lock
  before it saves, #778, llm-screening.md). Papers, search records
  and snowball rounds that only the file has are added; known studies
  merge three ways per entry, so a removal is not undone (#375,
  `SessionBaseline.known_studies`, see Known studies in
  `search-records.md`); the glossary `label_meanings` merges three
  ways per label (#561, `merged_label_meanings(ours, theirs, base)`
  against `SessionBaseline.label_meanings`: ours as loaded takes the
  file's value, a removal included; ours changed stands, so the later
  save wins; no baseline: union, ours over theirs). Labels are folded
  (#815, review-sessions.md "One spelling per label"): the glossary,
  kinds and proposals load folded, the decisions' tags and screenings
  fold on load (`ReviewDecision.__setattr__`), a kept file's baseline
  is folded the same way (`baseline_from_data`, `folded_baseline_state`:
  the tags and each reset's tags, the resets found before the human
  review record by `len(HUMAN_AUDIT_FIELDS)`; pinned by
  `test_an_old_kept_baseline_is_read_folded`), and the merge's result
  is folded again (`folded_label_entries`/`folded_label_kinds`), so
  every side is compared folded: no old spelling comes back and no
  change is taken for the other side's. Entries of one label that
  disagree stay as written (a conflict) through loads, merges and
  saves until `sessions labels` resolves them. It is saved only
  when not empty (an old file saves byte for byte), carried over by an
  append (`create_review_session`), and in the kept file's baseline
  codec (`BASELINE_FIELDS_ADDED_LATER`, so older kept files read).
  The declared kinds `label_kinds` (#793, review-sessions.md "Kinds";
  label → inclusion/exclusion/theme, or `"dropped"` for a dropped
  default) are a field of their own, handled the same way in every
  respect (same merge function, `SessionBaseline.label_kinds`, saved
  only when not empty, carried, in the baseline codec); values that are
  no kind and no drop are dropped on load. Own field, not a richer
  glossary entry: the version before reads `label_meanings` values with
  `str()`, so a dict entry would show as a meaning; it ignores
  `label_kinds` and drops it on its next save, and the format is not
  raised for that (`SESSION_FORMAT` stays 2: a raise would stop the
  previous version saving any session this one saved). A drop and a
  kind of one label live in the one field so a merge yields one state
  (the later save), never "dropped and declared". A merge can leave a
  kind without a meaning (one side undefines, the other changes the
  kind), as it can a meaning without a kind: the listing shows "no
  meaning recorded", the rules read the kind (#793 phase 2), and `kind
  X --clear` takes it off. Phase 2 stores nothing new and keeps
  `SESSION_FORMAT` 2 (review.nw `sec:label-kinds`): a version from
  before the kinds still drops `label_kinds` on its save; afterwards a
  decision resting on a lost kind is refused with the label named, and
  `sessions check-rules` lists the stored ones; stored decisions are
  never refused on load or rewritten. On load `folded_label_kinds`
  keeps two stored spellings that disagree as written (found on the
  raw entries first: `Supports-Claim` theme beside `supports-claim`
  inclusion is a conflict, not a silent theme) and drops a default's
  own kind only where the spellings agree (folded or written). A kept
  baseline written by this version has the `label_kinds` field, so the
  version before refuses it (`baseline_from_data` wants exactly its own
  fields), as for every field added later.
  Labels renamed, merged and split (#823, review.nw `sec:names-in-merge`):
  `label_changes` is united (`united_label_changes`; in the baseline codec,
  saved only when not empty), and `bring_to_names_of_now(session, other)`
  brings ours, the file and the baseline to the names of now BEFORE anything
  is compared, each by the changes it lacks (`changes_lacked`), so a rename
  is no difference. Called first in `merge_concurrent_changes` and in
  `take_up_label_book` (`scholar mcp`), and in `settle_ids` (`sessions
  merge`); every new merge of two versions calls it too. A session without changes goes through no decision for it
  (`test_a_session_without_changes_pays_nothing`); a rename of a label on
  5,000 of 10,000 papers took 7.7 s, a `define` 5.4 to 6.6 s (2027-01-02, a
  busy machine). On the papers of a split, or of a merge taken back, these
  stand in order among the renames (`changes_of_parted`, read from the
  decisions' `labels_removed`), so a split followed by a rename or merge of
  what is left comes out right beside an unsaved decision. What can still be
  wrong is the label (never none) of a split-off paper whose unsaved decision
  was given under a former name, or by an agent of a `scholar mcp` that took
  up the names alone (`LabelBook` has no decisions) before its save.
  `settle_label_names` ends the save and follows an undo: a former name given
  since is put right WITH the record of the change (`replay_renames`), so that
  a merge taken back finds the paper. Tested as pairs
  of every change with decide, reset, untag and tag in both save orders
  against the two sequential results (`TestTwoChangesAtOnce`). Two
  processes that rename ONE label differently: both names stay in use and a
  line says to merge them.
  The models' `label_proposals` and `model_notes` (#583,
  review-sessions.md "Labels and notes models propose") are merged by
  the same function per key against `SessionBaseline.label_proposals`
  and `.model_notes` (whole records compared), saved only when not
  empty, carried over by an append and in the baseline codec likewise;
  tested with two writers (`test_two_writers_keep_each_others`,
  `test_a_rejection_and_a_new_note_meet`). Ours and the baseline's
  records are repointed (`repointed_records`, the merged maps) before
  they are compared, so a rename's repointing alone is no change of
  ours and does not outweigh an answer the file holds
  (`test_the_paper_of_a_proposal_or_note_follows_a_rename` for the
  baseline, `test_an_answer_made_after_a_rename_elsewhere_stands` for
  ours: a rename only the file knows). The file's records are not
  (#594): the rule compares only ours with the baseline, so the file's
  record is only taken, and the merge's last `repoint_paper_ids(session)`
  (same maps, same held ids) repoints it
  (`test_what_the_file_brings_is_saved_repointed` reads the saved JSON,
  since a load repoints again). The rule compares keys as written, so
  two writers' proposals of one label in two cases are two entries;
  the merge ends with `one_proposal_per_label` (#601, review-sessions.md
  "One proposal per label": rejected over open, then earliest, then
  name; the same precedence, `proposal_precedence`, decides between a
  proposal of ours and one the file got meanwhile, so an author's rejection is
  never undone by a run, #911), and every read folds likewise
  (`stored_proposals`), the
  save's read of the file included, so ours, the baseline's and the
  file's side agree and a dropped record never comes back. A
  proposal whose label the glossary defines (any case, built-ins too:
  `defined_label`) stays in the file but is not open (`open_proposals`):
  a run may merge it in after the author defined the label (#583
  review F2); `undefine` opens it again (#594, review-sessions.md).
  The four label fields merge in one function, `merge_label_book`, also
  without a save: `read_label_book(path)` reads only them
  (`utils.json_file_members`, which parses no other member of a file that
  scholar wrote and the whole of any other) and `take_up_label_book` merges
  them and moves their baseline, for a running `scholar mcp` (#911).
  The saved grouping of the synthesis `synthesis_sections` (#809,
  review.nw `sec:synthesis-sections`; a list of `SynthesisSection`:
  name, theme labels folded, why) is saved only when not empty (an
  old file saves byte for byte), read leniently (`sections_from_data`
  drops what is no section), carried over by an append, and in the
  kept baseline's codec (`BASELINE_FIELDS_ADDED_LATER`). It merges as
  one value (`merged_synthesis_sections(ours, theirs, base)`, the
  baseline `SessionBaseline.synthesis_sections` as `sections_state`):
  ours unchanged since the baseline takes the file's (so a save that
  never touched it keeps a grouping another process accepted
  meanwhile); ours changed wins, also over a different change of the
  file's (the later save wins), and the replaced grouping is named in
  a warning ("another process saved a grouping of the synthesis
  meanwhile, replaced by this one: ..."); a grouping removed stays
  removed. Whole, not per section: a grouping is accepted as a whole,
  and sections merged from two proposals could hold a theme twice.
  Tested in review.nw `TestSynthesisSectionsStored`.
  The pairs kept apart `kept_apart` (#952) merge three ways per key as
  the proposals do, ids made current first (versions-copies-renames.md
  "Pairs kept apart").
  Paper metadata
  of a paper both hold is merged three ways too (#206,
  `paper_merged_from(ours, theirs, base_state)`): the baseline keeps
  each decision's stored paper fields (`SessionBaseline.papers`:
  decision key → `paper_state(paper)`, per decision since #495 phase 2,
  so a namesake under one id has its own state, #493; a kept baseline
  from before keys them by paper id, read by `base_paper_state`; the `Paper.to_dict()` fields frozen into
  immutable copies, lists → tuples, dicts → sorted item tuples, so
  in-place changes are seen; `None` ≠ `()`). A field ours still has
  as in the baseline takes the file's value if that differs and is
  not `None` (a retraction `verify` saved; a `None` on disk is a gap
  from an older writer or a hand edit); a field we changed keeps
  ours (also when both changed); then gaps are filled (#194,
  `paper_filled_from` = `ours.merge_with(theirs)`).
  `PAPER_FIELD_GROUPS` (`oa_status`+`oa_url`, one Unpaywall answer;
  `authors`+`surnames`, #497; an empty first field is a gap)
  are decided whole first: ours as loaded and the file's pair
  different with a non-None status → the file's pair (its `None`
  link too); else ours holds a status or changed → our pair whole,
  restored after the fill; else fill. `pdf_url` and the Crossref
  pair stay per field (Crossref never writes `None` there).
  Crossref notices (`CROSSREF_NOTICE_FIELDS`: `updated_by`,
  `newer_versions`) are united (#219, `united_crossref_notices`:
  ours first, each notice whole, keyed by normalised DOI + `type` /
  `relation`, DOI-less notices by equality; None+None → None,
  []+None → []) when the paper has no paper state or both copies
  changed them since the baseline (a retraction lost is worse than a
  withdrawn notice kept, which `verify` replaces); only one side
  changed → the three-way rule (ours as loaded → file's list; ours
  changed, file as loaded → ours).
  Decision histories (`found_by`, `relabelled`, `resets`,
  `abstract_set`, `abstract_fetched`, `screenings`, `origins` of #380,
  `seen_by` of #564: who saw a machine verdict in `decide -i` without
  screening it, and since #590 who asked about it with `llm ask` (name
  None for an unnamed asker; extra keys `told_decision`, `model`),
  review.nw `sec:seen-by`; not in the decision state, no
  baseline codec needed, saved only when not empty, carried by an
  append and a fold) are united from the file copy paired with a
  decision, whatever the decision rules decide. **Decision identities** (#495 phase 2,
  review.nw `sec:decision-ids`, `sec:copies-in-the-merge`,
  `sec:renamed-pair`): every decision has `decision_id`
  (`"d:"` + 12 lowercase base32 letters of SHA-256 of
  `S + "\x1f" + K + "#" + n`; S = `own_session_file_name`, K = the
  stored `paper_id` for an old file, else the paper id at assignment,
  n = smallest ordinal held by no decision and named by no retirement;
  `assign_decision_ids` at load and at the start of every save, before
  the lock), stored, never recomputed, kept by renames; `cite_keys` names
  decisions by them (exports-latex.md, "A key belongs to one paper for
  good"). The merge
  (`pair_with_file`) first joins ours and the file's by `decision_id`,
  whatever paper ids they hold now, but only when the file stores its ids
  and both sides hold one issue of them (`joins_by_identity`:
  `stores_identities(on_disk)` and equal `_ids_issued`; since #942 our
  session may have been read in format 1, when the file's ids go back to
  the very text ours were derived from: two processes with one old file
  open). Ids re-derived from a format-1 file are not joined: after a rename a
  namesake under the old hash id derives the renamed work's id (review
  of phase 2: crash or verdict on the wrong decision). The issue
  (`decision_ids_issued` in format 2, `IDS_ISSUED_KEY`): random for a
  new session (`new-...`), `derived-<sha256 of the file text>[:24]`
  for a load that derives ids (format 1, or format 2 without the key,
  which reads as format 1; none exist outside tests); carried by
  `create_review_session`; a merge that does not keep ours takes the
  file's; a merge that keeps ours over a format-1 file keeps our issue
  (a new issue there, tried in the third review, lost seed 153's
  verdict). The join checks each identity pair (`identities_agree`):
  one DOI, a rename chain from a DOI (either side's `renamed`), two
  renames from one paper id with `years_agree` (two DOIs given one
  paper, "Two DOIs for one record" below) or one recorded
  year, both without one counting only when the rename leads to a DOI (to a
  hash it is a name that a reconcile put right, which every process holds and
  which says nothing of the work) and only from the id that *this* decision was
  loaded under, or that led to it when that was a DOI (#1012: the rename of
  the record of 2022, whose name a reconcile
  put right, made the undated record's 2018 and 2022 one work), or
  `plausibly_same_work`, or a rename chain from a hash id whose recorded
  year is that of the paper under it (#518, `renamed_years`,
  versions-copies-renames.md), or one id and one year (a venue put right on one
  side is no other work); theoretical gaps: rule 4 relies on one
  identity implying one title-author key, rule 2 would accept a chain
  from a DOI to a hash; one hash id alone is no agreement (namesakes; a
  format-1 rewrite derives ids by file order and can swap two
  namesakes', seeds 35/88). A refused pair of which ours was the file's work
  when it was loaded (a record without a year that two processes gave two) is
  taken apart: versions-copies-renames.md, "One record that two processes
  took for two works". Any other refused pair is unpaired on both sides,
  goes to the paper-id passes with its baseline key (`refused` keeps
  the key in `base_keys_by_id`, s88b), debug log only. It catches ids issued again after a format-1 interlude (a
  phase 2 reader re-derives and saves format 2; an earlier reader's
  ids differ; second review, random case 82): mismatch → old passes,
  file's ids and issue, warning "holds decision identities issued
  anew ..." when the file's issue is `derived-`, else
  "... issued apart from this process's (two sessions of one name were
  made separately)". Without the join everything goes
  to the old passes; a pair keeps our id when ours are stored and the
  file's derived (`ours_kept`, file's retirements ignored too), else
  takes the file's; duplicates after the merge are renumbered (the
  file's keeps it unless `ours_kept` and ours was loaded/saved here).
  In the join a decision renamed on one side is
  one decision (`paper_of_a_pair`: with the baseline's paper state three-way,
  whichever side renamed, a DOI over a hash, else ours; until #971 a rename
  of ours only filled gaps, and wrote the loaded abstract, venue or URL over
  the newer one the file had; `merged_under_one_id`). An adoption on either
  side is another version
  (`is_still_the_record` false: another DOI for the loaded one, or a
  preprint's DOI for none, unless `pdf_url` is as loaded, since `_adopt` needs
  a PDF and `find_preprint` looks for one only without, or the loaded venue and
  URL are): then the `VERSION_FIELDS` (scholar.nw `sec:version-merge`, all but
  `SHARED_FIELDS`; year, title, authors and affiliations too) are those of the
  side whose id
  stands, and the rest is merged. A record loaded without venue and URL that
  got a preprint's DOI and a PDF at once may be either (`may_be_the_record`;
  one sure sign: an adoption clears `preprint_versions`): the DOI side keeps
  only the version fields it changed, the rest goes three ways, so an adoption
  of a bare record takes a venue that another process filled in meanwhile. No
  baseline paper (a
  decision new here, whose file copy another process renamed) → the
  version merge, DOI over hash, else ours; before, the latter crashed
  in `merge_with`). A
  never-saved decision of ours under an identity the file holds for
  another work (`plausibly_same_work` false: concurrent namesakes)
  first joins a file decision of its work under its paper id (not
  settled, not held or loaded by us); else it, or one under a retired
  identity, is renumbered (next free ordinal; never the file's, never a
  saved one). A saved one the file retired goes to the tombstones. A
  file decision whose identity our baseline holds and we do not is
  gone here (folded/dropped; a changed one with a warning). Only what
  the join leaves goes to the old passes by paper id, for a paper without a DOI
  the `title_id`, since one side may have given it a name (state, then
  place; in both, two decisions with identities only if
  `plausibly_same_work`). A decision that answers for its own
  baseline key, whose loaded paper id (`base.decision_ids[key]`)
  differs from its paper id now and whose work the file still holds
  under the loaded id (`held_under_loaded_id`, review.nw
  `sec:loaded-id-in-the-passes`, #535) stays out of the passes under
  its new id: its loaded copy is a gone copy (renames:
  `pair_renamed_file_copies`). Before, `sessions reconcile` on a
  format-1 file paired the fold's survivor (decided DOI-less copy, now
  under the DOI) with the file's pending DOI copy by place, took its
  pending verdict (survivor counted unchanged by its d: key) and its
  retired identity, no warning; c9cdce8 made the same pairing but its
  paper-id base key counted ours as changed. A decision paired there or by
  `pair_renamed_file_copies` takes the file's identity (above).
  **No record is lost** (#1012, review.nw `sec:no-record-lost`,
  `keep_lost_records`, last in the merge of the decisions): each record that
  the file or this process held is looked for in the result, by identity, then
  retirement, then renames and folds of its id. One that is nowhere, or that got
  its first year since the load, has no DOI and went into a decision of a year
  that does not fit, comes back as a paper of its own with a WARNING ("was in no
  decision after the changes of two processes were joined"), pending if its
  verdict stands where it had gone. A step of the merge that drops a decision
  must say where it went, by a retirement or in `joined` (`join_new_copies`).
  A record of this process that another process folded into a copy comes back
  too, as the file's paper with its DOI, when this process gave the copy the
  year of another work (`work_of_the_fold`, asked of the pairs, so that files
  without decision ids are covered).
  A third process that still holds the folded record, whose identity now leads
  to the other work, is paired with the record that came back
  (`file_record_of` in `pair_with_file`, #1026), so its verdict, label or
  screening goes there; as long as the copy is of the record's own work, the
  tombstones judge as before. A label that went to the copy *before* it was
  found to be another work stays with the copy: nothing records whose it was.
  No loss: a year that replaced a loaded one on the same record,
  a DOI, and what this process loaded and holds no more. Before it adds, it
  looks for the work by title and first author among all decisions, those with
  a DOI too (`decisions_by_title`), and then asks `find_session_work` (2-3 s at
  20,000 records, so last); if only that names a decision, it warns ("unless it
  is the work of") and adds nothing. The first version looked past the
  decisions with a DOI and doubled a paper
  (`test_a_work_that_the_file_has_under_a_doi_is_no_loss`). A real loss that it
  catches: a reconcile joined two undated records to which this process gave
  two years (`test_two_records_that_a_reconcile_joined_were_two_works`). About
  0.1 s at 20,000 records when nothing is to be looked for.
  **Two DOIs for one record** (#1013, review.nw `sec:two-dois`,
  `are_two_dois`): both sides gave a record without a DOI one since the load,
  and they are not known as versions of one work. The last saver's DOI stands,
  with all that its lookup brought (`paper_of_a_pair` is not asked;
  `abstract_fetched` of that side only, and no `abstract_lookup` when the paper
  has no abstract, so that the next lookup asks). What the other lookup brought
  is not taken over; verdicts, labels, reasons and an abstract given by hand
  are. `warn_of_lost_doi` names the paper, both DOIs, `scholar sessions add S
  --doi LOSING --found-via WHERE` (quoted for the shell; no command changes a
  stored DOI), or says that one DOI is a preprint's, perhaps of the same work,
  or that the session has the other too, by its id (so it is logged after
  `keep_lost_records`),
  and, when a note was written under the losing DOI, `scholar notes show` with
  that id. The losing DOI leads nowhere, so that the other work can be added
  later; what led to it (a hash, a tombstone, a kept-apart pair) leads to the
  DOI that stands (`test_a_target_renamed_again_still_leads_to_one`), but only
  in the maps of the side whose DOI lost (`lead_past_lost_dois`), and only for
  the loaded id when that side has two records with it: another record may have
  the DOI by right, and keeps its ids, note and pairs. Tests
  `TestTwoDoisForOneRecord`.
  Paired
  decisions unite their providers (`united_providers`). A decision
  added here (no baseline state, session with a baseline) that gives
  no verdict counts as unchanged: the file copy's verdict is taken.
  **File as loaded** (review.nw `sec:file-as-loaded`, #535):
  `ReviewSession._file_digest` = SHA-256 of the text read with
  universal newlines (`read_session_file`, also on the save's re-read;
  fed piece by piece by `utils.load_json_file(path, digest)`)
  or last written (`save_session`, `session_file_pieces(session,
  digest)`); carried by a same-file append
  (`TestFileAsLoaded`), None after a recovery and for built sessions.
  When the file's digest equals ours (`file_as_loaded`) no decision
  takes anything from its file copy (`theirs = None`: no verdict, no
  "decided by another process" warning, no paper fields, links,
  screenings, abstract records or resets, no
  `settle_concurrent_screenings`); the rest of the merge (identities,
  tombstones, records) runs. A verdict-only guard was not enough: with
  a crosswise pairing the screenings' settling still set our verdict
  aside (`test_a_crosswise_pairing_changes_nothing_over_the_loaded_file`).
  Covers saves under a lock held since the load or last save
  (`reconcile_session`, the classifier's second save). The derived issue
  is `derived-` + its first 24 hex digits, as before. About 0.25 s per
  read or write of 57 MB of text (measured on synthetic text), paid by
  every `read_session_file`, `ids_held_elsewhere`'s scans included. A
  merge that raises is a refused save (`SessionMergeFailed`, cause
  `merge-failed`: kept file, file unchanged, exit 1, "a fault in
  scholar", report it; traceback at debug). The session kept is the
  one from before the merge: `session_restorer` notes the attributes
  of the session, its decisions, their papers and the items of its
  lists (containers copied one level) and puts them back when the
  merge raises; until the second review the half-merged session was
  kept and the file's values it held won as ours at recovery (a later
  hand verdict lost). The merge must therefore replace, never change in
  place, an item inside a container (the `previous` of an abstract
  record is now set on a copy; `repoint_paper_ids` builds new round
  outcomes and sample papers, third review); checked by running the whole suite
  with a merge-into-a-copy-and-restore probe (2,479 merges, the three
  differences all from that record; after the fix 2,720 merges, none). A pending decision marked
  `is_example` is not unscreened (`is_unscreened`), so it neither takes
  the file's verdict as "added here" nor folds away. The label that a
  chain gives (`chain_labels`: those of `CHAIN_LABEL_DIRECTIONS`) is nobody's
  look: until December 2026 it counted as one, and a save of a chained
  paper put a pending decision over the verdict that another process had
  saved on it. **A label is no verdict** (#1000, review.nw
  `sec:a-label-is-no-verdict`, chunk "settle what each side decided and
  labelled"): the merge weighs what each side changed since the load
  (`weight_of_change`; a paper added here is compared with an untouched
  decision), from the least: 0 labels only (`is_label_change`: labels gone
  from a decided paper count only with a record in `labels_removed`),
  `NO_VERDICT` (a machine's record, a reason or the example mark on a
  pending paper), `VOIDED`, `SAME_VERDICT` (something else about the loaded
  verdict: a source put right, the example mark), `RESET`, `VERDICT`
  (`verdict_since`; or one without a time, as `sessions decide` without a
  reason left it before #1008, whose side has a new record that the loaded
  verdict was taken back or replaced, `takes_back`: any new record will not do,
  since a merge puts others' there; the record's source may be one that a
  relabel since the load gave). Since #1008 every verdict has a time
  (`stamp_verdict`), so the limits named here for a verdict without one hold
  for old verdicts only; two given in the same second still look alike, and a
  relabelled one is under its old source's field and has no time for
  `verdict_since`. Two processes that give the same
  bare verdict (a machine's, no reason, no name, same evidence) gave one
  (`repeated_verdict`): the later time stands, no warning, no history. What a
  verdict says after a relabel is found by applying that relabel to the loaded
  one (`loaded_as_corrected`), so a moved name or time is no new verdict. The
  heavier stands whoever saves first, on a tie ours.
  `SAME_VERDICT`/`VERDICT` on both sides are two verdicts, as below. **But a
  correction beside a new verdict** (#1014, review.nw
  `sec:source-beside-verdict`) is none: a side that only relabelled or set or
  cleared the example mark (`only_corrected`; labels may have changed too)
  gives way in both orders, with one INFO line for a relabel, and a WARNING for
  a mark, which the new verdict does not get. A reason, a confidence, a time or
  labels gone without a record are a verdict still, since only who decides
  writes them; but what a relabel moves or clears (#1008, #1020,
  `without_bare_times`) are none, and a new time is one.
  `correct_loaded_verdict` corrects the old verdict where it
  went, before the two sides are weighed, so also when the side with the
  relabel went on to reset the paper or decide it again (#1032,
  `sec:correction-not-seen`; until then such a verdict was in the history twice,
  under both sources): in its reset record, which keeps what it said under
  `first_recorded` and the time of a relabel under `relabelled_at`
  (`corrected_reset`; `reset_key` and `unmarked_state` compare such a
  record as it first was, `as_first_recorded`, so one that another process
  holds uncorrected is the same); in the snapshots among the screenings; and in
  the `X_reviewed` source of a person's review of the call. A relabel is of the
  loaded verdict when its record has that verdict's time and, where it has a
  name, that name; the same screener twice in one second cannot be told apart
  (`corrections_of`, both sides' relabels together; the later one holds, also over the one who
  decided), and a record holds it by `verdict_mark` (`reset_places_of`). A decision
  without a new reset record, a snapshot or a person's review is passed over
  (`may_hold_it_elsewhere`): after `relabel --all` that is nearly every one.
  `correct_replaced_verdict` then sets the example mark on the record, and adds
  a record when the same screener changed their mind and the source was wrong.
  The outcome is that of the relabel and the verdict in sequence, but a person's
  verdict over a supposed person's stays `human` (in sequence it is the review of a machine's call). **A correction
  beside a plain reset** goes to the reset's record in the same way, so the
  verdict is in the history once; the relabel record and the labels stay with
  the pending paper, and there is no log line. The record's number of
  `screenings` set aside stays as the reset counted it. **Two
  corrections** (#1021, `sec:two-corrections`): when both sides only corrected,
  there is one decision and no history record: the later relabel's source and
  words stand (`later_correction`; of one second, the greater source value, so
  the order of saving does not matter), both relabel records are kept, an
  example mark that either put on stays, labels are carried one by one. Two
  versions of a corrected reset record: the later `relabelled_at`
  (`united_correction`, in `add_reset`). `sessions show`
  does not call the new verdict relabelled (`relabel_after_reset`). The lighter
  side's labels are carried one by one
  against the loaded ones (`carry_labels`): an exclusion label on a keep or
  a second category is left out, a label the verdict rests on stays, each
  with a WARNING, as when a label goes off a verdict given or changed
  meanwhile (it names the paper, the label, who took it off, and `sessions
  decide --tag`, which gives a rejected label again too; the file cannot
  tell a label typed again from one left over from the load); a reset's
  empty labels take none off; a chain's labels go
  to pending papers only. A plain reset stands over the verdict it saw; a
  verdict given since stands over it, both orders, with a WARNING. A
  **declared redo** also voids a verdict from at or before its time whose
  side does not have the redo (`redos_over`: one given with the redo in
  front of it stands whatever the times say, as with `mark-redo
  --include-replaced`; only the lighter side is voided) and that the redo
  could have reset (`voiding_redo`; `can_be_reset`, which `reset_decision`
  asks too: no person's or confirmed verdict but the redo asker's own; an old
  verdict without a time stands; the WARNING says why): `void_verdict` puts
  it in `resets` as the
  redo itself would have. The example mark of a pending paper does not go
  over to a verdict, nor does a reason or another note put on it without a
  decision (`notes_not_kept`; `resets` holds verdicts taken back only, so the
  WARNING has the whole text). Until
  #1000 any change of ours beat the file's verdict: a label saved last put
  the paper back to pending. `yield_to_hands_on_copies` uses
  `is_label_change` too. Tests `TestALabelIsNoVerdict` (every pair, both
  orders). A file
  decision new to us, under a paper id we renamed a decision to, that
  gives no verdict (`gives_no_verdict`) is absorbed into ours
  (`unite_dropped_copy`, retired into it; its `llm_refusal` comes
  along, the later by `at`, #512). Both-changed warning:
  "... was decided by another process meanwhile (S T) by <source>
  [name] [at time]; keeping this process's decision (S T) by ...; the
  other verdict is in the paper's history | beside the decision, among
  its screenings" (`decider_words`, `renamed_paper_label`). **The verdict
  that loses is kept** (#893, review.nw `sec:merge-lost-verdicts`,
  `keep_lost_verdict`; before, only the warning and the `.bak` had it): a
  machine's under a human's as a snapshot among the screenings (with what
  it read as `evidence`), any other as a replaced verdict in `resets`
  (`replaced_verdict`, `by_human` marked when two differently named
  people decided, both names set), at the time of the later of the two
  verdicts; also an agent's own other verdict, and a named human's own when
  it is the later (the earlier is dropped, as in sequence); not when
  `record_verdicts` or a reset has it (same status, screener and time; a tag
  may differ, unless the verdict has no time). An agent's `agent_evidence` is
  dropped unsaid by a scholar of fc2477e or older that saves the session. It
  is no part of `decision_verdict` either: when two processes gave a paper the
  same verdict without a time, one with `--searched`, the saver's
  decision stood, and with it the saver's evidence, or none (#542); with
  their times (#1008) two on different evidence are two verdicts, and the
  other is kept with its evidence, as with a reason. Which one
  stands is unchanged: the saver's, or with `save_session(...,
  hands_stand=True)` a human's in the file over a machine's of ours (the
  recovery, `scholar mcp` and both TUIs, for the model's answers to `m`).
  With `hands_stand` the rule is the paper's (review.nw
  `sec:hands-on-copies`, `yield_to_hands_on_copies`, called once after the
  decisions' loop of `merge_concurrent_changes`): a machine's verdict this
  process gave since its baseline yields also when a person decided another
  copy in the file meanwhile. The copy takes back the file's version of it
  (`take_verdict_of`; `clear_verdict` when the file has none), the verdict
  goes beside it (`keep_lost_verdict(..., beside=True)`), one WARNING each.
  "Meanwhile" is `decided_since(session, decided_before, moves_before)`,
  which `decided_meanwhile` (classify, rq) asks too: a decided state not
  there before (counted per id chain), or a person's under an id that a
  fold or rename made since leads to; of two papers under one DOI only a
  verdict on this one counts (`since(paper_id, paper)`, `records_of`, #1027).
  Never yields: a person's verdict, or
  a machine's that was in the baseline. The states are only computed when
  there is such a verdict (0.2 s on 10,000 decisions). (`hands_stand`
  replaced `yield_to_hand_verdicts`, which
  read the file a second time). A paper both added and decided is settled
  the same way. Tests `TestTheVerdictThatLoses` (a second process, every
  pair, both orders). "Changed here" is judged
  without the redo and withdrawal marks on reset records
  (`unmarked_state(state, decision)`, `RESET_MARKS`; PR #733): a
  process that only marked takes the file's verdict, its marks united
  by `add_reset`, and two that only marked log nothing. Before, a
  `mark-redo` or `withdraw-decision` saved after another process's
  decision kept the stale verdict, with the warning
  (`TestAMarkIsNoVerdict` in review.nw). The file's side is judged
  without its marks too (#737): a process that decides while the file
  only gained a mark
  keeps its verdict with no warning; until #737 it logged the
  "decided by another process" warning, though nothing was
  overwritten. A decision taken back since the load (`undone_since`, #642)
  weighs as a reset: it stands over a side that only holds the decision, and
  yields, with a warning, to a verdict that the other side gave; the labels of
  the side that took back are not carried. The file's verdict is compared
  with ours as well as with the baseline's: when both sides made the same change and only
  one also marked, nothing is logged
  (`test_the_same_change_and_a_mark_logs_nothing`, #751); and
  `unmarked_state` drops the marks of every reset record, not the last
  (`test_the_marks_are_left_out` has an earlier marked record). The
  old passes (#228,
  `pair_renamed_file_copies` for renamed copies, #428) remain for
  decisions without a matching identity and for every decision when a
  side's ids are derived (a kept baseline from before, a file
  rewritten by an older version). Tests `TestADecisionAddedHere`,
  `TestAMergeThatFails`, the review cases in `TestDecisionIdentities`,
  and `TestIdentitiesAtRandom` (seed 495, 300 runs of three processes
  through real saves, with format-1 rewrites; checks no failed save,
  unique ids, no work lost, no verdict lost; fails on the code before
  the review's fixes). `test_random_runs_with_reconciles` (#535) adds a
  `reconcile_session` step (`reconciles=0.1`; 0 keeps the old draws)
  that must leave each work's non-pending verdicts as they were; seeds
  21, 64, 97, 147, 244 failed before the #535 fix (nine of 300 did);
  36, 198, 261 lost a namesake under a folded hash id at a later stale
  save (#537, fixed in `apply_tombstones`, see versions-copies-renames.md;
  kept in `RECONCILE_SEEDS`). `test_random_runs_with_appends` (#539)
  adds an append step (`appends=0.1`, default 0 keeps the old draws: a
  new process runs `create_review_session` on the file with one search
  result, keeping the loaded baseline and digest; reconciles 0.15).
  Tests of #535: `TestReconcileOfAnOlderFile`,
  `test_a_namesake_under_the_loaded_id_is_not_the_work`,
  `TestFileAsLoaded`, `test_a_wrong_pairing_costs_no_verdict_over_the_loaded_file`,
  `test_a_crosswise_pairing_changes_nothing_over_the_loaded_file`,
  CLI `test_reconcile_of_an_older_file_keeps_the_verdict`.
  `ACCUMULATED_PAPER_FIELDS` are never judged three ways as a whole: sources,
  keywords, tags united; keywords and tags without the entries that the
  baseline has and one
  side's list lacks (#972, `without_removed_terms`: a removal by either side
  stays; a None list removes nothing; no baseline, only a union); `sources` is
  provenance and never reduced; and
  `citation_count` max (by `merge_with`),
  `preprint_versions`/`published_versions` united by
  `united_version_links` (ours first, links whole, matched by
  normalised DOI, DOI-less links by equality; also without a
  baseline). Paper states are recorded only from the file
  (`SessionBaseline.of(..., from_file=True)`: `read_session_file`
  and after each save); a baseline `create_review_session` builds
  (#209: other-file appends, new sessions, the ids a same-file append
  adds) has decision states only, since a built paper is no ancestor
  of the target's copy. No paper state (session never loaded or
  built, paper new here) → nothing taken, gaps filled, ours wins
  (Crossref notices united, above).
  `read_session_file` takes the baseline from the file's copy
  (`as_stored`, the copies of one work merged, #482), not from the
  paper the decision gets (`paper_as_read`, "A session read again"
  below), else the
  file's older values would overwrite ours; the save's re-read passes
  `record_baseline=False` (it never needs one). Cost on an
  11,162-paper session copy: ~5 MB, load ~+10%. Nothing is taken or
  filled from a namesake (`plausibly_same_work`; DOI-less hash ids
  collide). The decision keeps its very `Paper` object when nothing
  changed. The file is read with
  `read_session_file(path, use_registry=False)`, else the registry
  would mix our own changes in and hide the file's copies; a paper
  new on disk goes through `paper_as_read` like a paper of a reading
  (a find of this process wins, gaps filled from the file, in a copy; a held
  namesake: the file's paper stays).
- **a session read again** (#958, review.nw `sec:session-read-again`):
  one process reads a session several times (`sessions retry`, `llm
  themes`, `llm ask`, `decide -i`, a `SearchDesk` in `scholar mcp`, ...;
  the table there lists them all). The rule, in
  `paper_as_read(as_stored)`, the one place for every reading with the
  registry and for the papers that a merge adds: *the file's paper, with
  the fields this process changed since it last read or saved the paper*.
  `PaperRegistry.register_stored(paper, state)` keeps the file's
  `paper_state` and the paper as one entry (`entry(id)`: read it once, for
  `scholar mcp`'s threads; `paper_as_read` gives `register_stored` the entries
  it had `seen`, which registers nothing when a save has put another there
  meanwhile, compared and set under the registry's lock, #972; then the
  reading starts over). State None = a search or a
  lookup of this process found the paper (a **find**): the held object
  itself is given, and what it has is ours; its gaps are filled from the
  file and lists united, in place (`find_beside`; a copy for a paper that a
  merge adds). Before, a bare reference registered before the load made the
  next save blank the saved abstract and venue, since a save over a file as
  loaded merges nothing. Otherwise
  `with_changes_since(held, since, stored, state)`: per field, `held`
  against `since`; changed fields are carried (copied; the Unpaywall pair
  whole; of united lists only our own entries, `own_entries`, so nothing of
  session A's file goes into B's). When the file has changed too
  `paper_merged_from` settles it; when it has not (`state == since`) our
  fields stand, an emptied one too. References and
  citations (in no file) are kept. Ids: a paper that gets its DOI from an
  arXiv address at the load is looked up under its hash too, with the state
  found there; `register_saved_papers` also settles the entries under ids
  that `renamed`/`folded` lead from. **The held object is never changed**:
  the older session holds it with its own baseline, so a value put into it
  would count as that session's change and be written over a newer one.
  Two readings therefore give two objects; equal text is shared
  (`share_values`). `save_session` registers what it wrote
  (`register_saved_papers`), or a saved change would count as unsaved for
  ever. Two sessions that hold one paper keep their own values; only a
  change not yet saved goes from one to the other. Before: the second
  reading gave the papers of the first, and the save wrote them over what
  another process (or this one, through a new `Paper`) had saved between;
  `llm sample A B` wrote A's papers into B's file. So a caller needs no
  registry of its own and no `get_registry().clear()` (taken out of
  `locked_session` and of `scholar mcp`'s start). Tests:
  `TestASessionReadAgain` (every stored field, a second real process; 12
  random runs against a model), `TestCommandsThatReadTwice` in cli.nw:
  add a new command that reads twice there. Cost
  (`doc/eval/session-memory/measure.py again|held`, 25,000 papers): first
  load unchanged, a second 3.0 s for 2.8; memory in the prose.
- **guards**: `warn_if_decisions_dropped` logs a WARNING (session,
  before/after decided counts, `.bak` path) when the save still leaves
  fewer decided papers than the file has, beyond this process's own
  resets to pending. It never refuses the save.
- **locks**: the re-read, merge and replace run under
  `utils.file_lock` (`filelock`: `flock` on POSIX, `LockFileEx` on
  Windows) on a hidden sidecar `.<name>.json.lock`, so two processes
  saving at once take turns. Held for the merge and write only, never
  from load to save. A session save NEVER writes unlocked (#316,
  review.nw `sec:session-lock`): `session_lock(path, hint)` =
  `file_lock(..., required=True, timeout=SESSION_LOCK_TIMEOUT (300 s),
  notice_after=SESSION_LOCK_NOTICE (= LOCK_TIMEOUT, 10 s),
  notice_every=SESSION_LOCK_REPEAT (60 s), notice_hint=...)`: WARNING
  lines naming the file, time waited and left, and that Ctrl-C stops
  the wait. `utils.LockNotTaken(path, reason, held=, lock_file=)`:
  `held` True = another holder (timeout), False = the lock file cannot
  be opened/created (`OSError`, "cannot open the lock file X: ...").
  `save_session` takes the lock apart from the merge (`ExitStack`); on
  `LockNotTaken` or `KeyboardInterrupt` during the wait,
  `refused_save` keeps the session as `<name>.json.unsaved-<UTC
  time>-<random>` (`keep_unsaved_session`, mkstemp) unless the
  directory is not writable (`os.access`; then no attempt, said in the
  line), and raises `SessionNotSaved(path, unsaved, reason, cause=
  held|lock-file|interrupted, keep_error=)`; `cli.main()` prints it as
  one unwrapped line, no traceback, exit 1 (130 when interrupted).
  Kept file = `session_file_data(session)` with `"format"` =
  `min(_file_format, SESSION_FORMAT)` (a session read in format 1 is
  kept as format 1, so its recovery pairs by paper id; it was 2 before
  the second review, which trusted derived ids) + `UNSAVED_KEY`
  `"scholar_unsaved"`: `{"target": "<name>.json", "baseline":
  baseline_data(...) | null, "baseline_keys": [...]}`. The baseline is
  plain JSON (NO pickle: a pickled baseline ran code on recover, review
  of #317): `SessionBaseline` fields by name, values through a tagged
  codec (`baseline_value_data`/`baseline_value`: one-key objects
  `tuple`, `list`, `frozenset`, `dict` as pairs, `enum` [name, value]
  from `BASELINE_ENUMS` = DecisionStatus, ReviewSource; leaves str,
  int, float, bool, null); `baseline_from_data` checks tags, field
  names and types, else `ValueError` -> `SessionFileError`.
  The text is `kept_session_pieces(session, session_path,
  baseline=None)` (`baseline` = precomputed `baseline_data`, else
  computed), written in pieces; `kept_session_text` is the same text
  whole, for the TUI's comparison.
  `rewrite_kept_session(unsaved, text)` (#633) writes a later state of
  the same process's session over its kept file (atomic): the baseline
  is not renewed after a refusal (only a successful save or a load
  does), so the file stays one recovery with the same merge; refused
  (`ValueError`) when `text` has another `target` or baseline, and
  (`SessionFileError`) when the kept file is gone or not one (no new
  file is made). Used by `decide -i` for model turns ending after the
  refusal (review-sessions.md).
  **Kept file's lock** (#633 review): `kept_file_lock(path, timeout=
  SESSION_LOCK_TIMEOUT)` = `file_lock(path, required=True)` with the
  session-lock notices and `NOTHING_CHANGED_HINT`; held by the rewrite
  from `read_kept_file` to the write (`KEPT_REWRITE_TIMEOUT` = 2 s, then
  `LockNotTaken`), by `recover_unsaved_session` from its read to the
  unlink (taken before the session lock; body in `merge_kept_session`),
  and by `discard_unsaved_session` around read and unlink; recover and
  discard turn `LockNotTaken` into `lock_refusal` (`SessionNotSaved`,
  exit 1). Without it, real processes lost a change: recover read, the
  rewrite succeeded, recover merged its older read and deleted (change
  lost, "kept" said); or the rewrite checked, recover merged and
  deleted, the rewrite made the file anew (listed again; recovering it
  reverted a hand verdict). The rewrite never takes the session lock,
  so no cycle. The lock file `.<kept>.lock` is deleted by the holder
  once the kept file is gone (safe: a kept file never comes back, so
  any later holder, even on a new lock file, finds it gone; filelock
  4.2.12's UnixFileLock also retries when the locked inode was unlinked,
  `_finalize_locked_fd`, but pyproject allows >=3.12). A name that is
  not a kept file's (`.json` + `UNSAVED_MARK`) or a missing file is
  refused BEFORE the lock (`refuse_a_name_not_kept`, by recover and
  discard: `read_kept_file`'s error, else "not the name of a kept
  session"), so no stray lock file, no wait behind the session file's
  own lock, and missing stays "No such file" (recover exit 1, discard
  exit 2). A refused kept-file lock says "Kept file X ..."
  (`lock_refusal(error, what=)`, `SessionNotSaved(what=)`).
  `scholar sessions recover FILE` (`recover_unsaved_session`) accepts
  only a `target` that is a plain non-hidden `<name>.json` the kept
  file's own name begins with, written in the sessions directory;
  restores baseline and keys, saves through `save_session` (same
  merge, under the lock) and deletes FILE; refused again: FILE stays,
  the new copy is removed. `--discard` deletes a kept file
  (`discard_unsaved_session`: name has `.json.unsaved-` and
  `read_kept_file` accepts it; else exit 2); every refused save leaves
  one full copy, never removed automatically. Crafted kept files
  (deep nesting -> `RecursionError`, non-string `baseline_keys`) are
  one-line refusals. The keep writes a hidden temporary file first and
  asks for the kept file's name only then (`utils.write_unique_file`:
  mkstemp's exclusive name, mode 0600; an interrupted keep leaves no
  file), and holds
  back SIGINT while keeping (`InterruptHeldBack`, main thread only;
  the command then exits 130); an interrupt that still stops it gives
  "... could not be kept ..., so its changes are lost". SIGTERM is no
  interrupt: `decide`/TUI end at once without a kept file (143), only
  `enrich` turns it into one. Tests that SIGINT a child process
  (`TestInterruptedWait.SAVER`, reused by
  `TestSecondInterruptDuringTheKeep`) first restore
  `signal.default_int_handler` in it: a suite run as a background job
  of a non-interactive shell (`... &`) starts with SIGINT ignored,
  Python keeps it ignored, the child inherits it, and the wait ran out
  its 120 s with exit 1 (#705, not a load flake). `reconcile_session` and
  `keep_copy_before_run` take `session_lock` too (hint
  `NOTHING_CHANGED_HINT`; refused: `lock_refusal`, `SessionNotSaved`
  with no kept file, "run the command again"). `llm classify`'s
  `save_llm_decisions` (#483) holds `session_lock` around a catch-up
  `save_session`, its check, apply and a second `save_session(...,
  backup=False)` (the lock is re-entrant in a process: `file_lock`
  keeps one `FileLock` per path; refused: answers applied unchecked,
  `refused_save`'s kept file). `save_session(session, *, backup=True)`:
  a second save under one hold of the lock passes `backup=False`, so the
  `.bak` stays the file before the first save (the one its warnings
  name).
  `recover_unsaved_session` saves with `hands_stand`: a kept machine
  verdict (changed since the baseline) yields to a file copy changed
  since the baseline to a verdict `decided_by_hand`, and is kept beside
  it (above; llm-screening.md, #483). `scholar enrich` stops
  at a refused chunk save ("Stopped: saved K of N ...", exit 1 or 130;
  earlier chunks saved, the chunk in the kept file); the TUI's exit
  save raises through `run_review`/`sessions resume` (`tui.end_review`)
  to `main`; after a review TUI that ended on an error (`return_code`
  not 0/None, #700) `end_review` does not save: `refused_save(session,
  path, RunStoppedOnError(reason))` keeps it (cause `fault`, "was not
  saved after an error ended the run (TYPE: words)", "to keep the run's
  changes, a change the error cut short included, merge it in with:
  scholar sessions recover X"), file unchanged, exit 1, no report
  prompt (before: saved what the crash left, exit 0). A run that
  changed nothing keeps no file (`review.session_unchanged_since_read`:
  digest of `session_file_pieces(s, digest)`, the save's own
  text function, equals `_file_digest`; no digest or another writer's
  format counts as changed): `SessionNotSaved(path, None, reason,
  cause="fault")`, "Nothing was changed; ...", still exit 1. The
  `sessions list` warning says kept files hold "a session that was not
  written to its session file" (no save was tried for `fault`); a
  refused `search -n` prints nothing of its work (it saves first;
  results in the kept file and the caches); `llm synthesize` whose last
  save is refused still writes or prints the synthesis, then says the
  refusal with the kept file, exit 1 (#932, `save_for_now(keep=True)`).
  `sessions list` warns about kept files (`unsaved_session_files`;
  hidden names are left out since #633: kept-file locks and
  `atomic_write_text`'s `.<name>.<random>.tmp`, once listed and then
  refused by recover).
  Notes never write unlocked either (#319, notes.nw
  `sec:notes-lock`): `_holding_notes_lock` = `file_lock(required=True,
  timeout=NOTES_LOCK_TIMEOUT (30 s), notice_after=NOTES_LOCK_NOTICE
  (= LOCK_TIMEOUT, 10 s))`, one notice; refused -> `NotesNotLocked` (a
  `NotesFileError`; `held` as `LockNotTaken`; one line "Notes file X
  is locked by another scholar process (...)" / "cannot be locked
  (...; check its permissions), so no note or decision record was
  written."), nothing written. Locked writers: `save_note`,
  `delete_note`, `delete_all_notes` (`notes clear`), `import_notes`,
  `save_search_decisions`, `clear_all_decisions` and
  `migrate_paper_id` (`_move_records`; since #495 phase 1 called only
  by `move_stranded_notes`; `get_previous_decision` was deleted).
  Readers take no lock (atomic replace); `get_note` never writes (#473:
  it used to move a legacy note under `_if_notes_lock_free`, removed),
  so the TUI's detail screen never waits. `main()` prints `NotesNotLocked` as its one line without
  the `.bak` repair advice (exit 1); the TUI's
  `notes_unavailable_message` likewise, the typed note kept in
  `unsaved-note-*.md` (`edit_note_in_editor` catches any
  `NotesFileError`). `migrate_paper_id` first looks without the lock
  (`_records_under`; an unreadable store counts as holding records) and
  returns True at once when the old id has nothing to move; otherwise
  it catches `NotesNotLocked`, moves nothing and returns False. Within
  a `moving_records()` batch (a `ContextVar`; nested uses join the
  outer; since #495 phase 1 only `move_stranded_notes`: the append's
  conversion and the `enrich` run move nothing) the first refusal is
  remembered, later moves
  are left without a wait, and ONE warning at the batch's end names
  every `old -> new` pair and `scholar sessions reconcile`; outside a
  batch the warning comes at once. (Before #495 phase 1 the append
  and enrich moved notes in such batches, measured: three noted
  homonym renames took one wait instead of 90 s; the TUI's
  `notes_left_message` is gone with its move. Now an append with the
  lock held elsewhere takes no wait at all,
  `test_an_append_rename_moves_no_note`.)
  `move_stranded_notes` reads `renamed` as well as `folded`. Caches deliberately keep writing unlocked after
  `CACHE_LOCK_TIMEOUT` (60 s): atomic and merged, entries refetchable,
  and a refusal at exit would lose this process's entries for certain
  (cache.nw prose). Same machine only: no help across machines on a
  shared directory.
- **cost** (#316, review.nw `sec:save-cost`/`sec:pairing-cost`): a
  save is linear in the decisions. `pair_with_file` groups the
  baseline's keys by paper id once (`base_keys_by_id`; it used to scan
  every baseline key per paper id: 94 s at 30,000 decisions with five
  links each), and `save_session` runs under
  `paused_garbage_collection()` (gc off, then restored as it was).
  Measured after a load, invented session, 5 links per decision, under
  other jobs' load: 5,000 / 10,000 / 30,000 decisions 1.2 / 2.9 /
  8.1 s (before 4.1 / 15.5 / 172 s). The gc pause at 30,000: 12.3 s
  without it vs 7.7-8.4 s with it (ours); 13.3/18.8 vs 8.5/12.6 s
  (reviewer's), 2.6 vs 1.7-2.1 s at 5,000. Tests keep the old pairing
  as `reference_pair_with_file` (test_review.py; do not change it) and
  compare on the #228 scenarios (run without identities:
  `pairing_checked` replaces `assign_decision_ids` by a no-op) and 400
  seeded random cases (built in memory, no identities).
- **memory** (#880 step 1, review.nw `sec:session-memory`, utils.nw
  `sec:json-in-pieces`): the text of a session file is never held at its
  own width (one emoji = 4 bytes per character for the whole text).
  `utils.load_json_file(path, digest=None)` is the one reader of a whole
  session file's JSON (`read_session_file`, `session_file_format`,
  `_stored_identity`, `read_kept_file`, `list_sessions`,
  `read_label_vocabulary`, `read_model_writing`): it reads 8 K
  characters at a time, escapes characters above U+00FF (`WIDE_RUN`;
  never one right after a backslash, else a damaged backslash + emoji would
  read as an escaped backslash) and joins, so `json.loads` gets one byte
  per character; same values, same refusals (an error's column and
  character offset may differ, its line not; a byte order mark at the
  start is left for `json` to name). Text mostly in another script than Latin gains no memory and
  reads about 1 s per 50 MB slower. `utils.json_file_pieces(data)` =
  the bytes of `json.dumps(data, indent=2, ensure_ascii=False)` in
  pieces, for `atomic_write_pieces` / `write_unique_file`; a lone
  surrogate (half an emoji: a file with the escape loads, and until
  this no save of it could be encoded) is written as its JSON escape.
  A title with one and no DOI is hashed as `utils.whole_characters` reads
  it (U+FFFD for the half, #885; no other id moves), so such a session
  loads and saves; a load never repairs the text. The loader
  drops the parsed decisions as it builds them (`consumed`), and a save
  drops the file's copy (`on_disk = None`) before it writes. 51 MB
  session with an emoji: load 396 -> 171 MB, save 676 -> 339 MB, no
  slower. Bounded by `TestSessionMemory` (tracemalloc, multiples of the
  file size); scripts in `doc/eval/session-memory/`. The save's re-read
  is NOT left out when the file is as loaded: the merge also folds
  labels, feeds the dropped-decisions warning and puts back records,
  rounds and samples lost here (tried; two of these are shown by tests).
  What is left: a load holds the session, a save two.
- **writes atomically**: `utils.atomic_write_pieces` (temp file in the
  same directory, fsync, `os.replace`; `atomic_write_text`/`_bytes` go
  through it), keeping the previous file as
  `<name>.json.bak` (one generation): the old file itself, a hard link
  (utils.nw `sec:keep-backup`, #871), so a save needs room for the new
  text only. Order: `_second_name` links it under a temporary name
  (`.<name>.json.bak.<16 hex>.tmp`; a byte copy where `os.link` fails or
  the file is a symbolic link), the new file is renamed into place, and
  last `_place_backup` renames the temporary name onto the `.bak`. A
  failure up to the new file's rename leaves the file and its `.bak` as
  they were and no temporary file. A failure of the last rename is no
  refused save (the session IS saved): a WARNING, the `.bak` stays older,
  the version just replaced is lost. A crash between the renames leaves
  the new file, the older `.bak` and the version between under the
  temporary name. That name is always unlinked (rename(2) of two names
  of one file does nothing). Before the first rename two names are one
  inode, so nothing may ever write a session, `paper_notes.json` or a
  `.bak` in place; nothing does. A linked `.bak` has the old file's mode
  and mtime, a copied one the mode of the `.bak` before it and the time
  of the copy.
- **refuses when it cannot write** (#871, review.nw `sec:disk-full`,
  utils.nw `sec:room-for-a-file`): an `OSError` of the write, up to the
  new file's rename into place, is a refused save: session file and `.bak` as they
  were, no temporary file, the session put back as before the merge
  (`restore()`, as for a failed merge, else the file's values would win
  as ours at recovery) and kept as `.json.unsaved-*`; causes `disk-full`
  (ENOSPC, EDQUOT) and `not-written` (the rest). Where the kept file
  fails too: "... so its changes are lost" (`unsaved` None; enrich says
  "could not be kept"). Before the write `ensure_room(directory,
  pieces, expected)` raises `DiskTooFull` ("it needs 411.0 MB and its
  disk has 274.5 MB free"): the pieces are counted (one more
  serialisation) only when less than twice `expected_size` (the present
  file, or 128 MB for a new one) is free, so nothing is refused on an
  estimate. The keep asks the same, with twice that. The copy before a
  run that cannot be written is `refusal_before_changes`: nothing
  changed, the command stops. Tested with `/dev/full` behind the
  temporary file and with RLIMIT_FSIZE on the real command (no mount
  without root here).
- **refuses an unreadable or newer file** (#495 phase 1, review.nw
  `sec:session-format`): the save's re-read raising `SessionFileError`
  (cannot be opened; not JSON, an empty file included; not an object;
  a required key `query`/`providers`/`timestamp`/`decisions` missing;
  a bad value: non-ISO time, unknown status, bad `format`) is refused
  like a refused lock: `refused_save` keeps the session
  (`.json.unsaved-*`), `SessionNotSaved(cause="unreadable")`, file byte
  for byte, exit 1, line "... cannot be read (<reason>) ...; repair the
  session file, [restore it from <name>.json.bak, — only when the .bak
  exists] or move it out of the sessions directory (the merge then
  writes it anew), then merge the kept file in with:
  scholar sessions recover <kept>". It used to replace the file (the
  unreadable bytes survived one save in the `.bak`). A missing file is
  created as before. **Format marker**: every save writes
  `"format": format_needed(session)`: 2 (since #495 phase 2:
  `decision_id` per decision, `retired_decisions`; 1 before; first
  key), or 3 = `SESSION_FORMAT` when a paper has the name of a namesake
  (`Paper.namesake`, versions-copies-renames.md "Namesakes"; #949). The version
  before drops the name, gives two such papers of years at most 1 apart the
  paper of the first at its load and would write that (run, December 2026), so
  it must not save the file; it reads it, and every other file stays 2, byte for
  byte. A kept file with a named paper is 3 as well. `sessions recover` of a file
  that the version before kept (format 2, names dropped) loses no paper, but can
  leave a pending double of the first for the reconcile. No key = 1;
  `file_format_of` rejects a non-int, `True`, < 1 (unreadable).
  `ReviewSession._file_format` (not persisted). Re-read format >
  `SESSION_FORMAT` → refused, `cause="newer-format"` ("was written by a
  newer scholar (format N), which this version cannot save ...; upgrade
  scholar, then merge it in with: ..."). A field a version before drops on its save raises no format as long
  as what is left is not wrong (`label_kinds`, #579's
  `classifier_confidence`: the decider's number stays in
  `llm_confidence`). Reading loads warn once per
  file and process (`warn_about_newer_format`, only with
  `record_baseline`; kept `.unsaved-` files never warn: recover reports
  them itself); `sessions recover` into such a file is refused (kept
  file stays), and so is a kept file that is itself of a newer format
  (`SessionFormatTooNew`, kept file and target untouched; it may hold
  keys this version would drop). Every command opening a session with
  `cli.open_session_argument` refuses a newer file in the read itself
  (`load_session_argument(..., refuse_newer=True)` →
  `read_session_file(refuse_newer=True)` raises `SessionFormatTooNew`
  as soon as the format is read, before the decisions and before the
  reader's warning, so the refusal is printed alone; exit 1, before
  model calls, lookups or the TUI) unless opened with `reading=True`,
  which warns once and reads: lint, sessions show/check-batches/grep/
  explain-miss/agreement/conflicts/tier-sample/check, llm status, and
  the commands that save in one mode only in their other modes
  (`sessions export` unless `--rest-sample` without `--dry-run`;
  `sessions known` unless `--add`/`--remove`). `sessions reconcile`
  (via `review.reconcile_session`) refuses too, unless `--dry-run`.
  `TestNewerSessionIsRefusedFirst` runs every reading command (so a
  dropped `reading=True` fails) and every refusing one.
  `sessions list` reads files as plain JSON, no warning. The append's
  unreadable-file line names the `.bak` only when it exists. Appends
  check before they search:
  `check_append_target(name, query)` (`append_target_file` = the file
  `load_own_session` would load, via `continues_unnamed_session`;
  reads only the JSON) in `search -n`/`--review` and in `rq` after the
  question is known, before the model writes queries; raises
  `SessionFormatTooNew` (a `SessionFileError`; `exit_on_unreadable_session`
  prints it with "Nothing was saved.") or `SessionFileError`;
  `create_review_session` raises `SessionFormatTooNew` too.
  `save_llm_decisions`: a refused first save → answers applied
  unchecked, its kept file removed, kept again with the answers. Pre-
  phase-1 versions do not check (they drop new keys on save): install
  phase 1 everywhere before format 2. A format-1 file loads, its
  decisions get identities derived from the stored `paper_id` (copies
  of one id: n = 1, 2, ... in file order; `folded` entries become
  `retired_decisions` derive(S, old, 1) → the decision holding the fold
  target, else None, which only blocks the ordinal); the next save
  writes format 2. A stored identity that is invalid or repeats an
  earlier one is replaced, with a warning naming the file. A save of a
  process that read format 2 over a file an older version rewrote
  warns ("was saved by an older scholar since this process read it
  ..., this save pairs the decisions by paper id ... and writes this
  process's identities back").
  Notes and stores have no marker.
  Tests `TestSessionFormat`, `test_a_newer_session_stops_the_search_first`,
  `TestNewerSessionIsRefusedFirst`.
- **saves to the file it loaded** (#181): `read_session_file` sets
  `ReviewSession._loaded_from` (not persisted; `create_review_session`
  carries it over only when `appends_to_loaded_file`: both identities
  (name, else query hash) map to one file name; `search foo --review`
  must not write into named session foo's file) and
  `session_file_path` returns it, so lock, merge
  re-read, `.bak`, write and `keep_copy_before_run` use the loaded
  file, not the one the stored `name` maps to (`own_session_file_name`;
  new sessions still use that). A file whose stored name maps elsewhere
  (a hand copy) logs one WARNING per file and process
  (`warn_about_foreign_name`) and is flagged by `sessions list`
  (`name_mismatch` in the JSON, a stderr line); neither is renamed.
  A stored name is no key (named `foo` of query `bar` and the unnamed
  session of query `foo` both list as "foo"), so code that lists
  sessions reads each by its path, `load_listed_session(meta)` (#221:
  `list_all_themes`, `list_papers_for_theme`,
  `complete_session_paper_id`), never `load_session(meta["name"])`;
  pooled LLM sample sessions likewise by recorded file (#231).
  The loaded `_baseline` goes with `_loaded_from` (#207): an append
  that saves into another file takes `SessionBaseline.of(session)` at
  the end of `create_review_session` instead (no baseline would let
  the loaded file's decisions and context replace the target's; the
  loaded one reset the target's decisions of papers it lacked and
  dropped those under ids the append renamed). Same-file appends keep
  the loaded baseline (a renamed id must not come back from the file)
  and add the built state only for ids it lacks (#214: a paper new in
  this run, untouched, yields to another process's decision);
  `record_keys` and the context stay as loaded. A session that loaded
  nothing (brand new, or rebuilt from the decision store) takes the
  built state too (#214: two processes creating one session at once);
  only sessions constructed in code have no baseline. Whenever the
  session does not continue a loaded file, the built baseline's
  `record_keys` are empty: nothing was loaded from the target, so the
  legacy-record rule must not drop one of our legacy records.
- **an append loads only its own file** (#213):
  `create_review_session` loads `load_own_session(name, query)`, the
  file `own_session_file_name` gives (`<name>.json`, unnamed: the
  query's hash), never `load_session`'s other guess (an unnamed append
  for foo used to load named session foo's `foo.json`, whatever its
  query; `search bar -n foo` without `foo.json` the unnamed foo
  session's hash file). One exception, the `--review` default: a named
  append without its own file whose name is its query continues the
  hash file of that query if it holds an unnamed session of that query
  (that command always did); the session stays unnamed
  (`<<continue an unnamed session without a name>>`), so it saves back
  there with the loaded baseline and is found again next run. When the
  other file exists and is not continued, one line names it, what it
  stores (`_stored_identity`: name, or the unnamed session's query) and
  `pass -n '<its stem>'` to continue it: WARNING when the own file does
  not exist, INFO otherwise. A `<query>.json` too long for a file name
  reads as absent (the old lookup raised `OSError`).
  `appends_to_loaded_file` compares `previous._loaded_from.name` with
  `own_session_file_name(name, query)` (identities got hand copies
  wrong: `-n a` on `a.json` holding b took the built baseline and a
  renamed homonym id came back beside the new one). So every append
  that loaded a file continues it; the #207 built baseline serves only
  sessions that loaded nothing. `load_session` keeps its tolerant
  lookup for the user-facing commands (`sessions show/export/decide/
  ...`, `llm`, `enrich`, `verify`); `search -n`/`--review`, `rq` and the
  TUI all go through `create_review_session`. Real sessions
  (2026-11-19): no hash-named file, no unnamed session.

`scholar enrich` saves after every `ENRICH_SAVE_EVERY` (50) papers
(`cli.nw`, `sec:enrich-chunks`): `enrich.enrich_decisions` (lookup,
papers, `record_rename`, lookup records and origins; no note moves,
#495; #845) → Crossref check → `save_session`,
per chunk; the batched DOI lookups (S2, OpenAlex) run once for the
whole run with the first chunk (`prefetch_for`, #498). After such
a run `.bak` holds only the state before the last chunk, so before the
first chunk (only when there is something to enrich and the file
exists) `review.keep_copy_before_run` copies the saved file to
`<name>.json.pre-enrich-<UTC YYYYMMDDTHHMMSSZ>.bak.gz` (gzip of the
file's bytes, header time 0;
#432: the copies were plain `.bak`, 674 MB each for a large session).
The file is opened under the session lock, which fixes the state (a
save puts another file in its place), compressed piece by piece with no
lock held (it is slow; `gzipped`, `write_unique_file` to
`.<name>.json.<label>-<random>`, #871: never held in memory), and
renamed and pruned under the lock again. Each run adds a copy and the newest
`RUN_COPIES_KEPT` (3) of the session **and label** are kept (per label
on purpose: a later `relabel` must not push out the only way back from
an `enrich`; thirteen labels in December 2026 x 3 = at most 39 compressed copies; `pre-classify` since #580: `llm classify` with tools saves per paper, so it keeps one copy before its first save, as enrich does). `review.run_copies`
lists a label's copies, `.bak.gz` and the old `.bak` counted together,
so old uncompressed copies are pruned too; only the exact shape
`<name>.json.<label>-<time>.bak[.gz]` counts (`pre-rest` does not count
`pre-rest-sample`; a hand-made `<name>.json.bak.gz`, `save_session`'s
`.json.bak` and other sessions' copies are never touched). No command
reads a run copy: to restore by hand, with no scholar command running on
the session, run `gunzip -c <copy> > <name>.json.restoring && mv
<name>.json.restoring <name>.json` (optionally after `cp <name>.json
<name>.json.before-restore`); not `gunzip -k`, whose output has a copy's
shape and takes a slot. So continuing an interrupted run does
not overwrite the original; `review._utcnow` is the test seam for the
time. The end-of-run and interrupt messages print the new path. The copy
covers the session file only, which is all a run changes since #495
phase 1 (an adoption moves no note or store record; the old "Restoring
it does not undo ..." line is gone). The name does not end in
`.json`, so the `*.json` globs of `list_sessions` and
`sessions_mentioning` skip it (tested). Ctrl-C (and
SIGTERM, turned into `KeyboardInterrupt` while the loop runs, so the
atexit cache save still happens) prints `Interrupted: saved K of N
papers; run again to continue` and exits 130.

**Verdicts of agents beside a session**: `<session>.json.agents-*.jsonl`
is the journal of a `scholar mcp` whose agents write (mcp-server.md). It holds
what agents recorded, not a session; `sessions recover` takes it as it takes a kept
file, and every command that opens the session says that it waits.

**A co-author's copy** (`sessions merge S FILE [--dry-run]`, #820,
`mergecopy.nw`, cli.nw `sec:sessions-merge`). It calls
`merge_concurrent_changes` with `of_copy=CopyMerge()` and a baseline made for it:

- **Why a baseline must be made.** Nothing records what two files were when
  they parted, and without a baseline the merge lets this session stand in
  silence. `parted_baseline(session, copy)` makes it from the histories of each
  decision (`parted_decision`): both have the same verdict, so that is it; the
  oldest that both have had since, standing or taken back (`verdicts_since`);
  one that the other has in its history as a screening
  (`form_it_went_on_from`); one whose giver, a person or an agent by name, has
  given a later one on the other side, which stands there or did
  (`own_earlier_verdict`: `sessions decide` keeps nothing of a screener's own
  earlier verdict; not a classifier's, which decides pending papers only, so
  two verdicts of one model are two runs; `corrections_in`: a relabel record
  there names a verdict that was then replaced so; `labels_when_given`: a label
  put on the old one since comes in; two agents of one name look the same, so
  `MergedCopy.old` names each such verdict of the copy); else both decided. The
  labels of a record are compared under the names that they have got since in
  either version (`names_of_now_for`): a record keeps the words that were said,
  and a pending paper has no label whose change it could record. A
  verdict is compared in every form that it has had before a relabel
  (`forms_of`, `cleared_forms`,
  `before_relabel`), without its labels: a verdict relabelled from human to
  agent and then reset must not come back as a person's from a copy sent
  before (`TestACorrectedSource`, through the real commands). Values
  without a history: what is alike is the baseline, so an addition of either
  side comes in and what differs stays ours. Nothing proves a removal, so what
  only the copy has comes back and is listed with the command that removes it.
  `merge_session_copy(..., parted=BASELINE)` takes a better one (#1051); the
  tests hand in the true ancestor and get the same decisions.
- **What `of_copy` changes in the merge** (review.nw `sec:merge-a-copy`):
  `copy_verdict_stands` (a person's over a machine's, else the later, else a
  fixed rule; the same whoever merges); a person's own earlier verdict is kept
  in the history too (`keep_lost_verdict(of_copy=True)`, a save drops it);
  home's citation keys stand, also those of retired ids (`merge_cite_keys`);
  what an undo left (a verdict, labels) comes in, and a reset stands over an
  undo; nothing is logged as "another process" (`told_of_the_copy` reworks the
  rest); a snapshot is not added beside one of the same verdict that counts no
  more (`unite_screenings(of_copy=True)`). With `of_copy=None`, a save, all is
  as it was. After the merge `keep_what_stood` puts every verdict that stood on
  either side and is in no record into the history.
- **Ids** (`settle_ids`, before the merge): DOI-less papers of the copy first
  get the ids they would get if added here (`part_namesakes`, `with_own_id`),
  and a decision id of their own where a namesake here has that one; a paper
  under two ids (added on both sides, or folded in opposite directions) gets
  home's (`exchange_ids`); two works under one DOI (`two_works_under_one_doi`)
  are two decisions (`part_works`, `CopyMerge.apart` to `pair_with_file(new=)`),
  and the report names the DOI (`_compare_works`); a decision that one side folded while it has a
  verdict, now or in its history, that the survivor lacks comes back under its
  own id (its tombstone and retirement go). A save whose file is as it was
  loaded does not bring such a record back (`as_loaded` in
  `merge_concurrent_changes`). Inside it the two are brought to the names of
  now for their labels (`bring_to_names_of_now`, #823): after the ids agree,
  since a split is replayed by decision id, and before the folds are weighed,
  since those compare labels (`TestLabelsChangedSince`). `label_changes` is
  on the made baseline, and the report lists the changes that came
  (`MergedCopy.label_changes`).
- **What may come in** (`read_copy`): `read_session_file(check=)` with a table
  in the shape of the file (`SESSION`, `misfit`, `refuse_foreign_types`): a new
  field whose wrong type would break a command goes into it. Whatever the merge
  stumbles over after that is the copy's `SessionFileError`. Only a file whose
  `decision_ids_issued` is the session's (`CopyRefused`, exit 2). A file that a
  scholar from before decision ids *changed* cannot be merged, also when a new
  one has saved it since: its ids are made from the changed text.
- **What is said** (`MergedCopy`): first the papers decided here with another
  outcome now; most is found by comparing the session with what it was. What
  has no list is counted by field (`field_marks`, `_count_the_rest`), so a new
  field of `ReviewSession`, `ReviewDecision` or `Paper` has a line with its own
  name; `TestNothingComesInUnsaid` goes over them all and wants a value for it.
  `changed` compares the text a save would write, tables sorted. Nothing new:
  nothing is written. Before the save a `pre-merge` copy; a refused save leaves
  neither it nor a kept file, and says so (`SessionNotSaved` without
  `unsaved`).
- **Tests**: every pair of 17 acts over 6 starts in both directions, 1,000
  random cases of two acts on each side, and random lives of three people
  (`TestLivesAtRandom`): nothing lost, home's keys unchanged, a second merge
  changes no decision, all end with one set of decisions. Known to change in a
  second merge: the source in an old reset record, where each side relabelled
  another verdict of the paper (`add_reset` keeps the version with the later
  stamp whole, as in a save). Known to differ from the true ancestor: a label that was
  taken off and that an undo on the same side brought back may stay.
  Two files of 26 MB (10,000 papers): 310 to 363 MB at most, 16 to 18 s.
- It is no tool for models or agents, on purpose.

**Listing and deleting copies**
(`sessions copies`, #871, review.nw `sec:session-copies-listed`, cli.nw
`sec:sessions-copies`): `review.session_copies()` recognises copies by
name alone (`copy_of_name`; kinds `bak`, `unsaved`, a run label,
`leftover`; reads no session; copies of a session file that is gone are
listed). `leftover` = the hidden files a killed save, keep or
compression leaves (`LEFTOVER_SHAPES`, exact names; a new temporary name
needs its shape there), listed only when mtime and ctime are over a day
old (`LEFTOVER_AGE`), since a younger one may be a save going on. A
session argument resolves through `session_file_of_copies` =
`resolve_session_argument`, then the copies' names, refusing two fits
(exit 2). The options
`--kind` (repeatable; `runs` = every label), `--older-than DAYS`,
`--keep-newest N` (per session and kind, counted before the age) and
session names select; `--delete` deletes the selection, needs `--kind`,
asks (no answer = no), `--yes`, `--dry-run`. `unsaved` and `leftover`
only by that name. `delete_session_copy` deletes only the very file
listed (`file_identity`), check and unlink under the session's lock
(`COPY_LOCK_TIMEOUT` 10 s; not free: that file is skipped, named, exit
1), kept files through `discard_unsaved_session`. Scholar
never deletes across labels or by age by itself. A `.bak`'s time is its
mtime (when that version was saved).

`load_session(..., strict=True)` raises `SessionFileError` for a file
that exists but does not parse. `create_review_session` uses it, so
`search -n`/`--review`/`rq` stop with one line instead of rebuilding over
the file (since #495 phase 1 before they search, `check_append_target`).
Read-only callers still get `None` plus a warning; a save refuses the
file (see "refuses an unreadable or newer file" above).
Notes (`paper_notes.json`) and per-query decision files follow the same
rules (#114). A file that exists but does not parse raises
`notes.NotesFileError` instead of reading as empty, which used to make
the next save erase every other note. Writes are atomic with a `.bak`,
and write errors raise instead of being swallowed. `cli.main()` turns
the error into one line and exit 1. Two deliberate exceptions (#121):
the TUI catches it, shows it as a notification (and in red on the
detail screen), hides note markers and refuses note editing, but keeps
reviewing (a note whose save fails after editing is kept in
`unsaved-note-*.md`, data dir else temp dir, and the message names
it, #126); and `migrate_paper_id` logs a WARNING naming each unreadable
store file and both ids and skips it (raising would discard the
caller's enrichment run or search append), raising only on write
errors; a refused notes lock is skipped the same way (#319, see
`sec:notes-lock` above). `notes export` also writes atomically (no `.bak`).
**`notes import` merges** (#1050, notes.nw `sec:notes-import-merge`; until
January 2027 it replaced all notes by default, and `--merge` dropped the
second note on a paper unsaid): `read_notes_export(path)` reads and checks the
whole file before the lock and any question (`NotesExportError`, one line,
exit 1: no JSON, a foreign shape, over `NOTES_EXPORT_LIMIT`), then
`import_notes(export, merge=True)` -> `NotesImport` (came in, same, joined,
of these quoted, deleted, the `.bak`). Same id: `join_notes(..., of_another=True)`
(versions-copies-renames.md). Nothing new: no write, so the `.bak` stays,
also when `--replace` is given the same file again (the `.bak` is then the only
copy of what it deleted).
`--replace` counts what goes (`notes_lost_to`) and asks; `--yes`/`-y`; without
a terminal exit 2; nothing lost, no question. Notes have only the `.bak`, no
copy that outlives the next save; the question says so. Times with a zone are
read as local (`note_time`), else one foreign note stops every sorted list.
A note is another person's text since: `notes list` and `search` show it with
`printable` (`note_cells`), `notes show` with `utils.printable_lines`, which keeps
line breaks and tabs (Rich's `Text` lets an escape sequence through).
Tests `TestImportNotes`, `TestReadNotesExport`, `TestNotesImportCommand`.
`sessions export` stages all its files with `utils.staged_outputs` and
moves them into place only if every format succeeded (#83). The moves
are a transaction (#320, utils.nw `sec:staged-outputs`,
`place_staged_files`): every target is checked first
(`output_target_problem`: a directory there, an unwritable directory,
the sticky-bit rule of rename(2)); then each existing target is moved
aside into `.scholar-replaced-*` before the new file goes in, and a
failure part-way undoes the moves (old file back, new file without a
predecessor removed). Removals (`staged_outputs(dir, remove=[names])`,
the screen sheet's stale `BASE-tier.json`) are moves aside in the same
transaction, made after every file is in place. The moves run under
`placing_lock(dir)`: `file_lock` (required, `PLACING_LOCK_TIMEOUT` 5 s)
on `<cache dir>/locks/.export-<16 hex of sha256(resolved dir)>.lock`
(`placing_lock_path`, via `cache.get_cache_dir`, so
`SCHOLAR_CACHE_DIR` applies; `locks/` made on demand; `cache
clear`/`cache info` look only at top-level cache files, `*.sqlite`
and old `*.pkl`, tested). Nothing
of the lock lies in the output directory (exports go into paper
repositories). A lock another export holds fails the export with one
line ("another export is moving files into DIR"), moving nothing; a
cache directory that cannot hold the lock (`OSError`, or a lock file
that cannot be made) gives one WARNING ("Moving the files into DIR
without a lock ...") and the export goes on. Limit: processes with
different cache directories (agents with their own
`SCHOLAR_CACHE_DIR`) do not exclude each other; the identity check
then still keeps every export from removing or overwriting on undo a
file it did not place, so the worst case is files of two exports mixed
(as before #320), never a deleted file (tested with two cache dirs).
The undo removes
or overwrites a placed file only while it still is that file:
`file_identity` = lstat `(st_dev, st_ino, st_size, st_mtime_ns)` of the
staged file just before its rename (after `copymode`, which changes
ctime, not mtime; a rename keeps all four). Any write, a delete and
re-create (ext4 reuses inode numbers) and a mere touch (safe side)
count as another program's file: left in place, earlier version kept,
listed in `others` ("Replaced by another program meanwhile"). NOT
detected: a writer that restores size and mtime exactly; little to
compare on a file system without inode numbers and with coarse times.
SIGINT and SIGTERM are HELD BACK for the whole transaction
(`utils.InterruptHeldBack(HELD_SIGNALS)`, moved from review.nw, which
imports it and still holds only SIGINT for the session keep; main
thread only, elsewhere it does nothing): a signal is noted, the loop
checks the note between moves (never inside one), then undoes with the
signals still held, so a second or third signal changes nothing; the
outcome is raised once as `MovesInterrupted` (a `KeyboardInterrupt`
with `.failure`; `None` = the note came during the commit, every file
in place). Each move records its intent before the rename
(`pending_aside`, `placing`) and the undo settles a pending step from
the file system (`_settle_pending`: earlier version found in the
replaced-files directory = moved aside; target with the staged
identity = placed), so an exception between a rename and its record
(not only a signal) loses nothing. The replaced-files directory is
deleted after an undo only when nothing in it is unaccounted
(`strays`; else it stays and the error names the files, "Earlier
versions left, not put back"). Restore errors go into the one message
("Could not put back: ..."), not WARNING lines. The export prints one
line for Ctrl-C and SIGTERM alike ("Export stopped by an interrupt and
was rolled back: no files were written or changed.", or the lists when
a
restore failed) and exits 130. A replaced file's mode is kept
(`shutil.copymode` onto the staged file). Each export holds
`file_lock(staging / "staging")` (`.staging.lock` INSIDE the staging
directory) and, while its moves run, `file_lock(kept / "replaced")`
(`.replaced.lock` inside the `.scholar-replaced-*` directory); both go
with their directory and stay, unlocked, in a directory a killed
export (or a failed restore) leaves. Under the directory lock
`leftover_directories` reports each `.scholar-replaced-*` and
`.scholar-staging-*` whose own lock is free (`left_over`), so a live
export of another cache directory is never reported; one WARNING each
(`leftover_warning`; the replaced-files one says it holds the versions
from before the unfinished export and that the files in the directory
are the latest finished export's), deleting nothing. The export's own
staging directory is skipped BEFORE any lock is tried (#335:
`file_lock` is reentrant, so `left_over` took the export's own lock,
and a relative `-o` made `mkdtemp`'s absolute path differ from the
relative entries): `leftover_directories(dir, own=[...])` compares
`Path.resolve()` (`own_directory`), and `left_over` also answers held
for a lock this thread holds under that path (`is_locked`). The
replaced-files directory is made after the scan. Tested with relative,
`./`, `..` and symlinked spellings (`TestStagedOutputOwnDirectories`,
`TestExportRelativeOutput`). A failure raises
`OutputsNotPlaced` (`new`/`old`/`missing`/`not_written`/`others`, `kept`,
`rolled_back`, `changed`); `cli.export_failure_text` words the message
from it: "no files were written or changed" (with "and was rolled
back" when files had moved) only when `not changed`, else "Export
failed part-way and could not be rolled back" plus one line per kind
naming where an earlier version is kept (that directory is then left).
The rest-sample export says "None of the exported files was written or
changed" and "the screen sheet was not written" unless a restore
failed, then "... after the draw was recorded and could not be rolled
back" with the list. Limits (in the prose): several renames are not
one atomic step; between the move aside and the move in the name holds
no file; SIGKILL or a power loss undoes nothing: the moved files stay,
the earlier versions are in `.scholar-replaced-*` under their own names
(move them back, then delete both hidden directories), the unmoved new
files in `.scholar-staging-*`; the check is a forecast (`os.access`
caveats), the undo is the guard.
`sessions list` warns on stderr about sessions with records but no
decisions and no context (`needs_check` in the JSON), unless the session
is younger than `UNSCREENED_AGE` (a day, by its `timestamp`) and no
pending decision holds a trace of a verdict (`decision_left_a_verdict`:
`resets`, `llm_refusal`, `tags`; not `screenings`, a second screener may
go first): a fresh search is no lost review (#940; the first tutorial's
`sessions list` warned). A timestamp that cannot be read counts as
`datetime.min` (old); the age is `session_age` (aware times compared
with local time). The warning says "Not screened yet, or their
decisions were lost". The paper registry
is process-global, so a test that plays another process in this one, or
wants no unsaved change of an earlier session, uses `isolated_registry()`.

`sessions export -o` names a directory when it ends in a separator or
names an existing directory (#338): the files go inside it as
`DIR/<session name>.<ext>`. A missing directory is not created (the
export fails before moving anything). The staged and the reported
paths both derive from the one `output` base, so the "Exported:" lines
name what was written.
