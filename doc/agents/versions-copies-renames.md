# Preprints, copies of one work and renamed papers

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Preprint Fallback (adopt a preprint when no PDF is found)

When enrichment ends with no `pdf_url` (providers + Unpaywall found
nothing), `preprint.find_preprint(paper, search=False, failed=None, leave=None)` (`failed` gets the services that did not answer, #925; `leave` says of a replacement that it is another work, and the search goes on to the next version, #1028) tries to locate a
preprint version and **replace the entry with it** (preprint DOI, venue,
pdf_url) so citations point at the version actually read. The published
DOI is kept in `Paper.published_versions`
(`{"doi": ..., "relation": "preprint-of"}`, drives
`is_preprint_substitute`). Tiers, first adoptable (= yields a PDF) wins:

0. `Paper.preprint_versions` links recorded by dedup (see below).
1. OpenAlex `locations` of the published DOI
   (`OpenAlexProvider.get_preprint_locations`); arXiv locations become a
   full replacement via the derived arXiv DOI, other hosts only fill
   `pdf_url` (no DOI to swap to).
2. Crossref `has-preprint` relation (`crossref.fetch_preprint_dois`,
   parsed from the same cached `fetch_currency` response; cache key is
   versioned via `CURRENCY_CACHE_VERSION`).
3. Only with `--preprint-search` (on `scholar enrich` and
   `search --enrich`): one OpenAlex `type:preprint` title search
   (`search_preprints_by_title`) + one arXiv search; candidates accepted
   only on exact `legacy_hash_paper_id(title, authors)` match — title and
   authors are the only data shared between versions, and fuzzy matching
   is deliberately avoided.

**Read every key, move nothing** (#495 phase 1, fixes #487/#488;
notes.nw `sec:notes-paper-keys`, review.nw `sec:session-renames`): no
automatic move of notes or decision-store records any more. Removed:
the `migrate_paper_id` calls in enrich's adoption (cli.nw, also the
title-lookup DOI), the append's homonym/surname-first rename and its
adoption branch (review.nw; their `moving_records` batches too) and
the TUI enrichment thread; `get_previous_decision` (moved a store
record on read, #487; only tests called it) is deleted. Each still
calls `record_rename`. Lookups read `notes.paper_keys(paper,
session=None, *, former=None, held=None)`: paper.id; with a session its
former ids (`review.former_paper_ids(session)`: held id -> ids the
renamed/folded maps lead to it via `current_paper_id`; a held id is
never a former id since `current_paper_id` returns it as it is, dead
ends excluded (tested); imported lazily by notes); a DOI paper's
legacy hash, unless the session leads that id to another paper
(`FormerIds.led`: a DOI paper showed the note of its namesake, whose hash it
was); `version_link_dois`; duplicates dropped. With a session
(or `held`) no key but paper.id may be an id another decision of the
session holds (fix round: a DOI-less namesake's hash = the DOI paper's
legacy hash, or a wrong version link, showed that paper's note here and
made this note impossible to empty; `TestKeysAnotherDecisionHolds`). `get_note`/`has_note(paper, session=None, *, former=None)`
return the first note re-keyed (`_note_under`), write nothing;
`note_keys` lists the keys holding a note (the TUI detail screen
names the others, `other_note_keys_line`); `save_note(paper, text,
session=None)` writes paper.id, `based_on` = the first other key's
note it was made from; `delete_note` own id only;
`edit_note_in_editor(paper, session=None)`. Callers with a session:
TUI list (former and held built once per redraw), detail screen, note
editing. `apply_tombstones`: a stale copy counts as noted when
dropping it would put one of its notes out of view
(`copy_note_lost_on_drop`): the copy's noted keys (`paper_keys` with
held = the session's ids minus the copy's, so another decision's note
under the copy's legacy hash or version DOI does not count) other than
the one note the target would show after the drop (its `paper_keys`
with the copy's id and the ids leading to it appended to its former
ids, first noted key). So a copy is kept for a note under a key the
target does not read (legacy hash when the target has another title),
for a note the target reads but shadows with its own (the stale
process noted the copy, the adopting one the target), or for two
notes. Before (951c26f) a note under the old id kept every stale copy:
a TUI/classify process open while enrich adopted wrote the published
version back beside the preprint
(`test_an_adoption_of_a_noted_paper_leaves_no_stale_copy`). What
reconcile does with a kept pair: notes under both ids → it folds
nothing (`reconcile_copies` skips such pairs), both stay in view; a
note only under the copy's id → fold, then `move_stranded_notes`; a
note under a joined copy's legacy hash or version DOI that the survivor
does not read (#502; `reconcile_copies(..., strays=)`, `lead_stray_notes`; only
where a note lies under it, no other decision here holds or reads it, and nobody
keeps it apart): a hash is recorded as a rename (with its year), also when
another session reads the note under it, and
`move_stranded_notes` takes the note along or says "shared" (without the record
the note was out of view here for good); a version's DOI is another record's
id, so no rename and no version link is recorded (a later search must find
that record as its own), and the note alone is moved after the save
(`notes.move_note_of_version`; its search-decision records stay). Killed between
the writes, or the notes lock refused: the version's note stays where it was and
no later reconcile finds it. **The same for a paper with a DOI whose title or
first author changes** (#984, #987, review.nw `sec:notes-left-behind`): one
function, `notes_left_behind(session, changed, noted)`, for the reconcile's
reading (`read_papers_again`, into `strays`), a lookup that adopts a preprint or
reads a name again (`apply_lookup`) and an append that replaces a published
record by its preprint. The last two call `lead_notes_of_changed`, which only
records the old hash as a rename and does not ask the other sessions
(`ids_held_elsewhere` parses every file for a hash id): nothing is moved, and
the next reconcile asks (`stranded_notes`: "left (shared)"). `store_record_of` also reads version-link DOIs (no session:
no renames). Without a session (`prov import`, `prov export`; `notes show` matches a raw id): keys 1, 3, 4.
`migrate_paper_id` has ONE caller left: `move_stranded_notes`
(`sessions reconcile`, checks `ids_held_elsewhere`, kept by the
maintainer's decision). A restored pre-enrich copy needs no note fix
(the "Restoring it does not undo ..." line is gone). Tests
`TestPaperKeys` (notes), `TestStrandedNotes`
(`test_the_session_finds_the_note_under_the_old_id`,
`test_a_held_old_id_is_no_former_id`,
`test_a_note_saved_since_is_joined_by_the_reconcile`),
`test_an_append_rename_moves_no_note` (lock held by a real process: no
wait, stores byte-identical), `test_a_store_record_is_found_through_a_version_link`,
`test_a_note_under_a_former_id_keeps_the_copy`, cli
`test_adoption_reports_and_moves_nothing`, `TestEnrichMovesNoNote`
(#488's probe: two sessions hold the DOI, both still show the note),
tui `TestEnrichmentMovesNoNote`.

`migrate_paper_id` (now only from `move_stranded_notes`) moves notes +
decision stores (a decision record already under the new id
wins). A note under both ids is never dropped (#328): `join_notes`
keeps the kept note's text byte for byte and appends to it as text
(never re-rendered: `_split_note_segments` keeps only the last of a
repeated field and folds indented lines). The old note's prose goes
below `From <old id>:`, unless the kept PROSE holds it as whole lines
(idempotent). Each old block is appended as written unless the kept
note has one for the same CLAIM: same text (trailing whitespace
aside, header and key included) is skipped, a different one is a
`NoteJoinConflict`, as is a moved note holding one claim in two
different blocks; claim-less blocks are skipped when the same, else
appended. `_note_parts` finds each part's raw text by parsing every
prefix (the parser is online); `_merge_prov` is not used. On a
conflict the old note stays under its old id. One WARNING either way
(naming both ids, and the reason for a conflict). `migrate_paper_id`
returns a `NoteMove`: MOVED (also nothing to move), JOINED,
KEPT_APART, LEFT (lock refused, the only false one), and SHARED, which
only `move_stranded_notes` gives (another session holds the old id;
true). `reconcile_copies` still skips a pair with two notes;
`move_stranded_notes` moves (or joins) an old note to the new id,
except when another session holds the old id. An adoption is announced
by `scholar enrich` ("Adopted preprint <doi> ..."), and reconciled at
session append in `review.py` (both directions: returning published
version folds into the adopted entry; a later-arriving adoption
upgrades an existing published entry, keeping its decision; a rename
is recorded, nothing moved).

**Version-aware dedup**: `deduplicate_papers` runs a second pass
(`deduplicate_versions`) grouping by `legacy_hash_paper_id`; a group of
exactly one published paper (`utils.is_preprint_paper` classifies by DOI
prefix/venue) plus preprints collapses onto the published entry, filling
content gaps via `merge_version_of` (never version-specific fields like
`pdf_url`) and recording `Paper.preprint_versions`
(`{"doi", "pdf_url"}`) for tier 0. Ambiguous groups are left untouched.
The full-text lookup reads these links too (#663): a record with no
PDF or XML of its own reads the cached text of a linked version
(`published_versions`, `newer_versions`, then `preprint_versions`),
and every reader is told whose text it is (text-search.md "Known
versions").

**One decision per work** (#942, review.nw `sec:one-decision-per-work`
and `sec:held-works`; rules tested in `TestWhichDecisionHoldsAWork` and
`TestOneDecisionPerWork`, commands on a file of November 2026 in cli.nw
`TestAnOldReviewGoesOn`). Before, the append COPIED a verdict to a new
decision under the DOI and kept the old one: 116 doubles in three real
sessions, made in memory, not by the merge.
- **One function**: `HeldWorks.holder(paper)` says which decision holds a
  returned paper, for the append, `add_found_work` (`sessions add`) and
  `add_papers_from_snowball` (`sessions chain`, the TUI). In order: under
  its id (of several, the first plausible one); the decision that links
  its DOI as a version (any decision, with a DOI or not); the one its id
  leads to by `current_paper_id`; for a DOI paper the one bare decision it
  is the DOI copy of, for a bare paper the decision with its DOI copy; for a
  bare paper the decision that would have its id with title and names put
  right (`ids_put_right`: as the ingest reads them, Scopus's order, DBLP's
  number; under `one_work_for_sure(known_id=True)` and not `keeps_apart`),
  whose paper `take` then puts right (`put_right`: the stored names where the
  ingest can read them, else the returned ones) and tells as a rename (#949).
  Copies are looked for by the title and first author **as read today**
  (`utils.hash_as_read`, in `doi_copy_index`, `doi_copy_of` and
  `HeldWorks.bare`), so "Lewis, Ashley" stored under a DOI meets a bare
  "A. Lewis" and the reverse, also in the copy lists and the reconcile.
  `add` and `chain` then still match by title and author, punctuation
  aside (`WorkMatcher`, `find_session_work`), under the same guard
  (`sure_title_match`).
- **The guard**: `one_work_for_sure` (scholar.nw `sec:one-work-for-sure`),
  for append, reconcile, tombstones of decisions added since the load, the
  TUI's threads and the copy lists. A version link settles it. Else: the
  title says something (`says_little`: `FRONT_MATTER_OPENINGS`, the one
  list, or fewer than three words), no thesis beside another kind of venue
  (`of_two_kinds`; scholar stores no publication type), first author named,
  years equal, or one apart when the DOI is a preprint's. `known_id` (a
  rename or fold leads from the id): a DOI settles it, a missing year is
  no objection. Test titles need three words or more. What fails gets a
  pending decision; the pair is in `possible_copies`.
  `plausibly_same_work` only says what CAN be one work: it still finds the
  candidates, and two that fit are no choice. Two records that BOTH lack a
  DOI are judged by the one rule for them, whichever of the three functions
  is asked ("Namesakes", below).
- `HeldWorks.take` / `change_paper`: the decision keeps `decision_id`,
  verdict, histories, links and its abstract; its paper is
  `stored_paper_with` (`one_entry_of`), another id is `record_rename`d.
- **Told**: `change_paper` notes each rename in `session._renamed_here`
  (not stored); `told_renames(session)` gives the lines once: `search -n`
  and `retry` on stderr, `rq`, `add`, `chain`, the TUI, the answer of
  `add_search` and the server's line. `sessions show` counts former ids,
  and its JSON has `renamed`. Enrich says its own (`changes`).
- `one_entry_of` (scholar.nw `sec:one-entry-of-two`) keeps what the
  search-time guard keeps: a bare record that names a published venue
  beside a preprint's DOI stays the entry, under its hash id, with a
  `preprint_versions` link (no rename; a fold then maps the preprint's
  DOI to the hash id); a bare preprint beside a published DOI becomes a
  link on it; else the DOI copy, filled. Never a DOI on the other
  record's venue. The search-time dedup is unchanged. A fold keeps the
  abstract of a decided DOI-less copy (unless the DOI copy's was given by
  hand): the verdict was given on it.
- A published DOI returned after a decision took the preprint's DOI is a
  new, pending decision, as for any two DOIs without a link.
- **Two namesakes, one hash** (`record_rename`, `unite_renames`): the map
  leads an old id to one work. A rename whose old id already leads to a
  decision of another year is not recorded, and a merge does not chain the
  DOIs of two such works; the file's entry stands.
- **Copied verdicts**: `verdicts_on_two_records` (`sessions show`) lists a
  bare decision and a DOI decision with the same verdict of the same time
  that no fold would join: an append before #942 copied it. A human verdict
  without a time (before 2026-11-18) cannot be told.
- Old ids: `cli.decisions_by_doi_and_id` also finds a paper under its
  `former_paper_ids`, DOIs included.
- The registry never lends a paper to a namesake: `register` (and so
  `get_or_create`, `Paper.from_dict`) gives the paper back as it is,
  unregistered, when it is another work than the one held (#513), and the
  load takes anything of the held object only if `may_be_copies`
  (`paper_as_read`, session-integrity.md "a session read again").
- **Two questions under one id** (#1027). *Is what a search or a lookup found
  the work held?* `same_work_under_one_id` (scholar.nw `sec:one-id`): a DOI
  yes, whatever the titles (a subtitle left out must not make two results of
  one); a hash `plausibly_same_work`, which for two records without a
  DOI is `same_work_without_doi`. Asked by the registry (`register`),
  `work_among` (`deduplicate_papers`, `placed_among`, the append),
  `parts_returning`, `apply_lookup` and `is_same_id_namesake` (hash ids
  only). *Do two records that a session holds share a paper?* `may_be_copies`
  (review.nw `sec:titles-under-one-doi`): under a DOI only with one title
  (`titles_differ`, by `letters_of`; one without a title fits any), so that no
  load or save writes one work's text over another's; a hash as above. Two
  titles under one DOI are two unions, two rows in the TUI, two papers for the
  classifier, and possible copies (`_one_id_pairs`), folded only when a person
  says so (`--one-work`, below). Titles and surnames are compared by one
  function everywhere, `letters_of` (scholar.nw: no case, accents, markup or
  punctuation; `titles_differ` asks it); `letters_only` keeps accents and is
  for venues alone, since namesakes' stored ids are made with it. `Paper.id` calls
  `legacy_hash_paper_id`, whose formula must not change
  (`test_stored_ids_do_not_move`).
- **The name of a paper whose id another has** (#1027; cli.nw
  `sec:a-name-of-two-papers`). The commands that change a record, and the lists
  of ids, take a decision id (`d:...`) where they take a paper id, also a
  retired one (`decisions_by_identity`; not `notes show`, `prov found-via` and
  the pattern `~i`): the
  shared resolver `decisions_by_doi_and_id`, the lists of ids
  (`listed_paper_id`, `listed_decisions`), the tools of models. A DOI or paper
  id whose selected records have different titles is refused, with each one's
  decision id, title, year and first author, never its verdict
  (`refuse_two_papers`, `decisions_chosen`; exit 2): `decide` (all forms),
  `screen`, `set-abstract`, `reset`, with `--all-copies` as the way for one
  work in two spellings; `relabel`, `withdraw-decision`, `llm ask` and
  `reconcile --keep-apart` without that way. A bad line of a file refuses the
  whole run, as any unknown id does. `review.record_names(session)` gives each
  decision's name (paper id, or decision id where titles differ) and
  `first_of_each_paper` one decision per paper: use these two, not
  `get_paper_id`, for anything that lists papers or keys them within a run
  (sheets, `DecisionApp`, `SessionTools`, `scholar mcp`, the draws of
  `llm sample`, `rescreen --ids-out`). What a session FILE
  stores by paper id stays so: notes (`notes.py`: two papers under one DOI
  share one note), draws of the rest (`--rest-sample`, `tier-sample`: both
  papers or neither), label proposals. The synthesis names
  papers by paper id too: it writes about the first and warns of the other.
- **Which record is this paper's?** (#1027; review.nw, after `record_names`;
  scholar.nw, after `titles_differ`). Never take a decision by its paper id
  alone: a verdict, an answer, a copy or a count then goes to the other paper
  of the DOI. Ask `one_paper(a, b)` of two papers (one id and not two titles)
  and `records_of(paper, held)` of the decisions held under an id (`held` from
  `decisions_by_id`): under the paper's own id only those of its title, also
  when another title is alone there; under an id that a rename or a fold led
  to, the only paper there whatever its title, and of two papers the one with
  its title, else none. `paper_key(paper)` where a set or a dictionary needs a
  key, `len(first_of_each_paper(...))` for a count, `titles_by_id` for a line
  that has only the id (it shows both titles). Who asks: `decided_since`,
  `apply_tombstones`, the pairs of a rename, a fold or a version link
  (`went_into`), `retirements_of_folds`, `keep_lost_records`,
  `drawn_decisions`, the journal of `scholar mcp`, `keep_lookup_of_papers`,
  `set-abstract`. By the id on purpose: PDFs, full texts and citation lists
  (one DOI, one answer), chains of renames and folds.
- **A DOI that two different works come with** (#1027; scholar.nw
  `sec:two-works-one-doi`). *Clearly* two works (`two_works_under_one_doi`):
  the titles differ and neither begins or ends with the other
  (`title_in_the_other`: a subtitle, "[Retracted]"), and so do the first
  authors' surnames, or the years by more than 1, or the kinds (thesis or not);
  a missing field says nothing. No measure of how alike two titles are, so
  every message says `MAYBE_TWO_WORKS` ("They may be two works, or one with two
  titles."), never that a DOI is wrong. Of 240,315 DOIs in the maintainer's
  sessions 33 are two works by this rule (December 2026; 61 before `letters_of`
  and `title_in_the_other`).
  A search, an add or a chain that meets such a work under a held DOI makes no
  record and writes nothing on the held one but the link to the search, and
  tells it (`note_other_work`, `told_other_works`, inside `told_renames`, so at
  every place that tells renames). Two services in one search: the first is
  kept, with a WARNING (`deduplicate_papers`); in a chain `one_doi_apart` parts
  the forms of one DOI, so that each title of the session gets its own entry and
  the second of two new works is told, not merged into the first; two forms with
  one title are never apart; a form without the DOI goes with its title, and the
  sources of the DOI count together for
  `--min-sources`. When two titles are HELD under
  the DOI, what is found goes to the record of its title (`work_among` prefers
  it, then one that begins or ends with it or the reverse; also `find_session_work` and `matching_entries`: `sessions check`,
  `--cited-from`), and to neither when it has neither. Lookups: "A DOI that two
  papers of the session have" in `enrichment.md`. Shown: `sessions show` and
  its JSON (`two_titles_one_doi`), the report, `sessions reconcile`; no
  conflicting copies, whatever their verdicts. `llm classify` takes the first
  and says which one a later run takes (`waiting_for_their_doi`). Counts of
  papers go by `copies_of_each_paper`. An ADOPTED DOI that a record holds which is
  not clearly another work: the paper takes that record's title
  (`DoiHolder.title`, in `apply_lookup`, enrich.nw `sec:title-of-the-held`), so
  that the next reconcile folds the two. Not told apart: the Crossref check
  (`verify`, `enrich`), which puts what it finds for a DOI on both. No command
  corrects a wrong DOI. An older scholar (before #1027) that saves the session
  writes the first title and its text over the second again, and this one cannot
  see that it happened.
- **Two titles that a person says are one work** (review.nw `sec:one-work`):
  `sessions reconcile S --one-work d:A d:B [--dry-run]`, in the hint of
  `sessions show` and `sessions reconcile` (`one_work_commands`). Every record
  with B's title is folded into A's by `reconcile_copies(pairs=...)`
  (`join_as_one_work`, tie `one-work`); A's paper stands and B's fills its gaps,
  with A's abstract unless only B's was looked at. Nothing else is folded or
  recorded. `NotOneWork` (exit 1): two DOIs, one title, a pair kept apart under
  an id that either had, or two verdicts that `_fold_direction` does not fold.
  The refusal says what differs (`differing_fields`, by `told_verdict`, which
  `copy_verdict` compares). Two records that one or two persons gave the same
  verdict and labels in two commands ARE joined: a person's time, name and
  reason are no part of `copy_verdict`. Two that an agent decided in two commands
  are not: its reason and time are. The way out (`way_to_one_verdict`, printed
  only where a run showed that it works): one agent, or one person, decides
  both `d:` ids again in one `sessions decide ... --force`, then `--one-work`.
  None after a reset, and none for two deciders: whoever decides over another's
  verdict leaves it in the history of each record, and the histories differ.
  The joined record keeps A's decision id, or B's when only B was decided
  (the decided record is the one that stays; A's title stands all the same).

**Namesakes: two works of one title and first author, without a DOI** (#949,
#513, #984; scholar.nw `sec:namesakes`, review.nw `sec:session-copies`;
`TestWorksWithoutADoi`, `TestNamesakes`).
- **The rule**, `same_work_without_doi` (the maintainer's decision, December
  2026): a thesis and another kind are two works. A title that tells
  (`says_little` false): one work when the years are at most 1 apart or one is
  missing, also when neither names an author. A title that says little: the
  years must be equal (missing equals only missing) and the venues not two
  different ones (`venues_of_two_works`, asked alone too); the same record that
  a search returns again must find itself. When only one of two names an author
  nothing is sure (`one_work_for_sure`): a chain counts the paper as
  `title_only`, the check finds it by title, and `sessions add` (whose user is
  told) joins them only when the title tells and the years are equal or one is
  missing (not when the work given has a DOI;
  `sure_title_match(person_told=True)`; a year apart is a second,
  pending record), and never gives a DOI to a record that names nobody. A
  reconcile therefore folds bare records one year apart when they are pending or
  decided alike; two verdicts are listed.
- **A missing field is an answer to the rule.** So ask it only of whole
  records. A title that somebody stored (`known_study_decisions`), an entry of
  a bibliography (`matching_entries(..., cited=True)`, `match_loose_title`) and
  a match by title alone ask `none_tells_apart` (years, DOIs) instead.
- **The choice**, `work_among(paper, papers)`: the rule is not transitive
  (2021 fits 2020 and 2022). Equal year, the nearer year, a missing one; then
  equal venue (before the nearer year among equal ones), then session order.
  Not a record without a year when another record without a DOI under the same
  id is another work: it cannot tell for which of them it stands. So give
  `work_among` ALL records of the title, not only the ones that fit.
- **The id.** The first work a session holds has `hash:X` for good, also after
  it got a DOI or was folded; one that comes after it has `Paper.namesake`,
  stored, and the id `hash:X-NAME`: the year, `-thesis`, or for a title that
  says little four digits of its venue (`namesake_name`). No paper is added
  under an id that means another work, so sheets, samples, verdict files, keys of tools and the TUI need nothing.
  The separator is `-`, not `@`: a `.bib` provenance stub has the id in a line
  outside an entry, and BibTeX takes `@` there for an entry. Under a DOI the
  name plays no part and is not saved.
- **Who finds a paper by its title** must look at all works of the `title_id`
  (utils.nw; `title_id_of(paper)` in review.nw), since a provider knows no
  name: `HeldWorks` (`titles`, `led_to` for the ids that renames and folds
  lead away, `with_own_id`), `add_found_work`, `add_papers_from_snowball`,
  `pair_with_file`, `_one_id_pairs`, `read_papers_again`, `apply_lookup`,
  `_identity_key` (its key is the `title_id`: the title-and-surname key does
  not find a record whose surname a comma set apart). Who gives a bare paper an
  id asks `with_own_id` / `placed_among`; do not `replace` a title or a name without it.
- **Whether an old id leads to a paper's work**: `is_the_work_renamed(session,
  paper, old_id, now)`, True, False or None (nothing tells), by the year that
  the rename recorded (#984 point 2) and by the venue of `now`, the paper the
  id leads to, unless that is a preprint server's (the paper was adopted).
  `led_to` and `with_own_id` ask it, so that a paper that does not join the
  work gets another id than that work had.
- A held record without a year gets that of the first record it is joined to,
  by `sessions add` and a chain too (`take_year`): else it would take every
  work of its title. That changes its citation key, and can take the key of
  another kept paper, so whoever gives a paper its first year notes it
  (`change_paper`, `note_first_year`), and `told_renames` tells it with the
  keys that moved (`told_years`; keys are not stored, #993). Whose key changed
  is asked by the reconcile's functions: `report_keys(session, papers)` takes
  the papers as they were, by the `id()` of their decision, then
  `report_keys_since`.
- `sessions add` of a work with a DOI beside a record without a year adds it,
  as a chain and a search do (`sure_title_match`), and names that record
  (`lookalikes`, search-records.md, #1001): it used to answer "held" and to
  lose the DOI.
- **The record that was renamed comes again** while a namesake holds its id
  with a name: `HeldWorks.left_its_id` asks the rename before the namesake
  gets the paper, by the nearer year.
- **One record that two processes took for two works** (review.nw
  `sec:split-from-record`): the merge takes our decision apart
  (`split_from_record`). The record, with its identity, verdict and
  corrections of it, is the work of who saved first; the other work gets a
  pending decision with what this process added for it. Only a verdict given
  here after the load (`verdict_since`) goes with the work that was shown. The
  snapshots among the screenings and the records in the history go by the
  verdict they hold (`verdict_mark`): the one that the record had when it was
  loaded is no screening of the other work, and one given here since is no
  history of the record. The id that the record was loaded with stays the
  record's, so stored chains, samples and notes never move to the other work. Also
  when the file's decision retired ours. A pending copy of the record's work
  that this process had added is joined with it (`join_new_copies`).
- **Two under one plain hash** (files from before, two processes that each
  added the first): `name_works` at the load and in the merge; the one in the
  file, or first in it, keeps the id. The file's name wins for a pair
  (`paper_of_a_pair`). What this process wrote about its paper under the id
  (samples, rounds, proposals, notes) follows it (`replace_paper_ids`), since no
  rename can be recorded.
- **Format 3** only for a file with a named paper (session-integrity.md).
- `same_id_copies` is only read now: the notes of before December 2026 stay,
  and are listed until the work has a decision. `SameIdWorkError` is gone.
- **Returned together** (`joined_forms`, the chain): copies without a DOI are
  placed by year, each with the first copy of a group (`work_among`), and never
  with one that another record of the session holds, or none, so that 2020, no
  year and 2024 are two works in any order.
- **Limits.** With records of three or more years in a row in one chain, one of
  them can be taken for its neighbour and be added only by the next run (1 of 60
  generated sessions, none by a search or `sessions add`). The id depends on the
  work a session met first, so a note, which is keyed by the id over all sessions, can show on the other work in a session
  that met them the other way round (no note lay under a hash id in December
  2026). When 2021 comes while 2020 is held (telling title), it joins it: a
  person who knows them for two works can only give one of them a DOI or another
  title. A file from before with records of 2020, 2021 and 2022 under one hash
  keeps them under one id, since each is one work with the next. The thesis of
  an article that adopted a preprint is taken for the article (and the reverse).
  `sessions add` joins a paper to a record with a DOI and no year, and says so.

**A reconcile first reads titles and names again** (#497, #329, #949,
review.nw `sec:read-again`; `TestReadPapersAgain`, cli.nw
`TestReconcilePutsNamesRight`): `read_papers_again` gives every paper the
title, venue and authors that the ingest reads today
(`clean_paper_text(paper, abstract=False)`), papers with a DOI too (their id
stays; a note under their old hash goes to `strays`). Bare papers get another
id: a rename, recorded after all papers are read (`record_rename(...,
repoint=False)`, one `repoint_paper_ids`), and not when a paper still has the
old id. Then the folds run on what has met; `read_again_and_fold` repeats both
until no fold frees an id that kept a paper back, and a second reconcile
changes nothing. **No id moves at a load.**
- **Two papers that are not one work never get one id**: when the record with
  the id is another work, the paper gets the id with a name (`with_own_id`,
  "Namesakes" above), in the reconcile, in `apply_lookup` and in
  `HeldWorks.take`. Only a paper that a person keeps apart from the record
  stays as it is stored (`reading_refused`, `KEPT_APART_FROM_IT`):
  `papers_left_as_stored(session)` lists such papers, and the reconcile and
  `sessions show` count them in one line (`left_as_stored_line`, JSON
  `left_as_stored` with `decision_id`).
- **A stored paper's citation key does not change when its names are put
  right**, by a reconcile, a lookup or an append: `Paper.surnames` (name as in
  `authors` -> surname) keeps a surname that the comma set apart and that is not
  the last word ("García López", "Smith" of "John Smith Jr."; utils.nw
  `sec:recorded-surnames`). `authors` and `surnames` travel together
  (`merge_with`, `PAPER_FIELD_GROUPS`); an append keeps the stored surname
  (`keeping_surname` in `change_paper`), a fold and the search time's
  deduplication take the full one (`with_full_surnames`), and so does a union
  of the copies of one id (`copy_unions`: load, reconcile), scholar.nw
  `sec:surname-of-two`; loading alone changed no citation key by it in the
  maintainer's 264 sessions (30,159 kept papers, 2026-12-29). Whoever wants a surname calls
  `author_surname(name, paper.surnames)`; `Paper.id` does not read it. Written
  only when there are any. Known limits: a scholar from before drops the field
  when it saves (the key is then made of the last word; no id moves); a paper
  that only came given name first ("Ana García López") has no recorded surname;
  an append that brings another year with a DOI, or a first author spelt so that
  the name does not end in the stored surname ("Fares E." -> "Elie Fares"), or
  that drops a DBLP number ("Wei Wang 0001"), changes the key as it did before
  (decided 2026-12-28: no mark in the file for the key). "Ada Lovelace," with
  nothing after its comma stays as stored, so that its key (`adalovelace2020`)
  stays, and is no copy of a returned "Ada Lovelace". Reading a file drops what
  is no surname of an author (`surnames_of_authors`).
- **Names are decoded as titles are** (#987, utils.nw `sec:names-decoded`):
  `author_as_read` = `given_name_first(decoded_name(name))`, in
  `clean_paper_text` and `hash_as_read`: LaTeX, entities, mojibake; a recorded
  surname is decoded along. This one does change the citation key
  (`vintildeas2026` -> `viñas2026`; decided 2026-12-28: no broken surname is
  recorded to keep it), so the reconcile and its dry run count the keys that
  change and name EVERY kept paper whose key does (`print_changed_keys`), and
  `names-csv` has `old_key` and `new_key`, with a row for each kept paper whose
  key alone changes. The keys are the report's, letter included
  (`report_keys` = `report_cite_keys(report_order(decisions))` before and
  after, `report_keys_since`; a decision is followed by its identity through
  the folds):
  a decoded name or a fold moves the letter of other papers. The synthesis
  orders its keys alike but counts a paper held twice once, and a report of a
  `--limit` selection gives letters among the selected only (the line says so).
  Papers that got one id are united at once (`unite_papers` in
  `read_again_and_fold`), and again after folds, as the next load would: a year
  or surname filled then changed keys untold. `names-csv` =
  `ReconcileOutcome.papers_told`: every paper put right, then kept ones whose key
  alone changes; `status` is kept, discarded or pending (before the run). A
  discarded one has its key in the report, letter included, a pending one the
  key without letter (`PaperPutRight.keys`). All kept ones are printed, no
  limit. Those whose old key names another paper afterwards
  (`ReportKey.holder`, kept or discarded) come first, with a line "KEY now names
  another paper: TITLE" ("would name" in a dry run) and `old_key_now_names` in `names-csv`.
  In 263
  sessions: 191 names of 160 decisions, 81 of them first authors, 8 ids, 66
  keys, two of them of kept papers. With letters and folds (trial of a reconcile
  of each of 264 sessions, 2026-12-28): 121 of 30,159 kept papers in 42 sessions
  get another key, 107 by the letter alone; 27 old keys (7 sessions) are then
  another kept paper's, 6 a discarded one's; no key changes at the next load.
- Told: `ReconcileOutcome` (`put_right`, `left`, `two_verdicts`,
  `other_labels`): how many names, titles and ids, each paper when there are at
  most 12, else `-f names-csv` (every paper before and after; stdout is CSV
  only); last how many decided pairs wait for a person. `sessions show` says
  that there is something to put right (#987, `papers_to_put_right`, JSON
  `to_put_right`: ids).
- Dry runs on copies (2026-12-28): 92,551 decisions (abstracts taken out):
  15,549 papers put right, 3,257 ids, 5,827 folds (5,544 of them foldable
  before), 15 left, 47 s, the run 102 s; it was 648 s until
  `pair_renamed_file_copies` looked retired decisions and heirs up in an index.
  Never two verdicts joined.

**What a reconcile shows** (#952, review.nw `sec:judging-folds`, cli.nw
`sec:sessions-reconcile`; `TestWhatAFoldJoins`, `TestReconcileToBeJudged`):
`foldable_copies` = `tied_copies(session)` without the tie (`COPY_TIES`:
title, version, one-id, earlier-id). `reconcile_copies(..., made=[])` and
`reconcile_session(..., made=[])` fill `made` with a `CopyFold(old, new,
tie)` per fold: both records before it (`FoldedCopy`: paper, status,
source), `old` the one whose id goes. `needs_look` = `compared_abstracts` is
not "same" (first 300 letters and digits, a leading "Abstract" dropped;
"unknown" under 100 letters, a placeholder; "missing") and titles differ, say
little (`says_little`) or have two first authors (`other_author`: the first of
neither is among the authors of the other, by `shared_names`, so "Peng-Hui Li"
is "Penghui Li"); with one abstract only two titles AND two first authors. On the 25,190-record session 4 of 1,181
pairs, none of them for the author's name. `CopyFold.link` names the record with
the version link and its field; a link stores no source, but only scholar
writes them: `preprint_versions` where a search or fold met both under one
title and first author, `published_versions` where a PDF lookup adopted the
preprint (`LINK_ORIGINS`). The command prints a table (kind by verdicts),
the pairs to look at, then those that only the abstract settles, at most
`FOLDS_SHOWN` (30) of these; one-title pairs only when there are at most
`FOLDS_ALL_SHOWN` (12) in all, else a line that names `-f csv` (every pair,
looks first; stdout is CSV only). Ids that were joined: `folded` in `sessions
show -f json`. `locked_session(session)` = lock, then the file read again, for
commands that change many decisions at once
(reconcile, `--keep-apart`, `labels --untag`, `recover_agent_journal`; takes a
session or a path). The second reading gives what was saved during the wait
for the lock (`test_a_reconcile_that_waited_undoes_nothing`); since #958 every
second reading does, so it needs no registry of its own.

**What a lookup did about a pair kept apart** (#1028, review.nw
`sec:lookups-and-pairs`, `TestLookupsOfPairsKeptApart`). `--undo` drops a
`title-kept-apart` record that no pair supports any more
(`forget_lookups_let_go`: in `let_papers_join`, at each load, and at the end of
the merge that each save makes, since a save prefers any lookup record to none). It drops a `doi-of-another` record too, when no record with another
title has the DOI any more. `--keep-apart` names an
abstract that one of the two got from the other: taken from its record, or
given by a service for its DOI (`abstracts_of_the_other`: the origin with the
text's digest; not one given by hand). `--drop-abstract` takes it away with the
lookup's record (`drop_abstract`), also for a pair kept apart before; never
unasked. A process that had loaded the text does not write it back (the last
case of "settle the abstract against the file's hand records": the only
abstract that a file can take away).

**Pairs kept apart** (#952, review.nw `sec:kept-apart`,
`TestPapersKeptApart`): `sessions reconcile S --keep-apart ID ID [--by]
[--note] [--dry-run]`, `--undo` takes it back; folds nothing in that run.
Stored in `ReviewSession.kept_apart`: key (the two ids as first written,
never changed) -> `{"papers": [id, id], "also": [[id, id], ...], "at", "by",
"note"}`, only when there are any. `papers` follow renames and folds
(`repoint_paper_ids` -> `repointed_pairs`, `move_kept_apart` in
`record_rename`). `also` = the pairs with every other id that the folds and
renames connect with either (`linked_ids`), and with what was folded into
either before the person looked: a stale process can bring such a record
back, under its old id or a new one, and it is kept apart too (not a held id
of another year, a namesake; not an id both papers lead to). What a person
SAID is the pair of `papers` or of the ids in the key (`about_pair`); `also`
only follows from it and can hold a wrong DOI that one of them once had. So
only a named pair refuses a version link that a held record has
(`link_refused`: `HeldWorks.holder`, `WorkMatcher`, `find_session_work`), or a
fold that led the returned paper to a record kept apart from the one with the
link (it goes where the fold leads); the
paper refused by a named pair follows no rename, becomes a record of its
own and is listed (`possible_copies` takes a record with a DOI whose id the
renames lead to another held one). `let_papers_join` takes away the record of
the named pair with all of its `also`, and returns it; a pair that is only in
`also` cannot be undone alone (the next save would derive it again), so
`--undo` refuses it with exit 2 and names the person's pair and its command
(`records_apart`). An id that two records hold is refused (exit 1), both
named, except in an `--undo` that names a stored pair by its ids. The
merge goes by key alone (gone on a side that had loaded it = let go) and
unites both sides' pairs, before `apply_tombstones`; in the kept baseline's
codec; carried by an append. Checked with random runs of three
processes (reload, decide, rename, reconcile, append, keep apart, undo): no
pair joined in 4,200, nor with namesakes. Known limit: an id renamed into a
paper BEFORE the person looked is not in `also` (one folded into it is), so a
stale process that brings it back after a reconcile also folded there can
leave a record that is not kept apart (1 of 1,200 runs). Ask
`keeps_apart(session, id, id)`, or `kept_apart_ids(session)` in a loop. Asked
by: `tied_copies` and the loop of `reconcile_copies` (also through a third
record), the append's homonym and adoption renames, `apply_tombstones`, `enrich.apply_lookup` (a preprint kept
apart is not adopted; the paper keeps no record of that lookup),
`work_threads`, `audit_row_keys` (own rows, "Unique works") and the lists of
copies. **Whose text a link leads to**: `links_apart(session, paper)` gives a
function `(doi, url) -> bool` that is true when the link names a work kept apart
(`names_apart`; `version_kept_apart` asks it once). The works are the ids that
`link_refused` refuses, as for a returned paper, so that a search and a reader
agree on whose a version is (a DOI the other had by mistake costs nothing), and
the records held NOW that `keeps_apart` names, by DOI, `pdf_url` and `url`.
`named_by_links` reads a link: the address without scheme, the arXiv id or DOI
in it, with and without a version number. A link with the paper's OWN DOI or
arXiv id is its own (the preprint's arXiv PDF is often the published record's
`pdf_url` too), also with one that it, or a copy folded into it, HAD before a
rename or fold (`ids_held`, #961), unless the other had it too; an address
without one that both have is nobody's (the session has no record of when an
address came to a paper, so "who had it first" cannot be asked). Asked for
every link to a full text, whoever gave it: versions, the record's `pdf_url`
and `url`, Unpaywall, Semantic Scholar, OpenAlex, the address of a stored
download (see text-search.md, "Kept apart"), and by `enrich.apply_lookup` for an
adoption by address alone. `SearchDesk.holders` gives `WorkMatcher` the session, so a try counts
such a paper as new, as the add makes it. NOT asked by: the deduplication of search results (it knows no
session; both decisions stay, one gets the link to that search), blind
review's `same_work_as_any`. The version link itself stays. Two decisions under ONE id
cannot be kept apart. A scholar from before this drops the field on its save
(the pair is listed again by the next reconcile); the format is not raised,
as for `label_kinds`.

**A held record is not folded** (review.nw `sec:unfold-held-records`): a save
ends with `unfold_held_records`: a `folded` entry whose id a decision holds (a
stale process brought the copy back, decided) becomes a `renamed` entry, so
that samples, notes and pairs naming the id mean the record that is there, and
the two are listed and reconciled as a renamed pair. A verdict given to the
copy by a process that loaded before the fold is the only thing that brings
one back (#972: every "fold undone" of the model of two processes;
`test_only_a_verdict_brings_a_folded_copy_back`). That a save does not give
the verdict to the survivor instead, as for a rename, is by design.

**The lists of copies together**: `copy_lists(session)` (`CopyLists`) makes
all lists of `sessions show`, its JSON and the report, each record told once,
and finds `foldable_copies` and `_decided_pairs` once (1.8 s on 25,190
records). Take it, not the single functions, when more than one is needed.

**Two verdicts on one title** (review.nw `sec:two-verdicts-on-one-title`,
`TestTwoVerdictsOnOneTitle`): `verdicts_apart_on_one_title(session)` =
`CopyConflict`s of records with one title (letters, `letters_of`; not one that
`says_little`) and a shared author (`names_of`, `shared_names`: the surname of
one is the first or last name of the other, or the same words in another
order; hyphens, accents and initials aside),
one kept and one discarded, e.g. a publisher's DOI and an arXiv DOI without a
version link. The conflicting copies are not repeated, which the list says.
Shown by `sessions show` (list; JSON
`two_verdicts_on_one_title`) and counted in the report; merges nothing. Left
out: pairs of `_decided_pairs` (already conflicting) and pairs kept apart
(so `--keep-apart` settles one). A real session of 25,190 records: 5 works,
1.1 s; 100,760 decided records: 16 s on a machine under load, most of it
`_decided_pairs` and cleaning titles. Which question to ask of two records:
`one_work_for_sure` (a verdict may follow: append, reconcile, threads),
`plausibly_same_work` (may be one, compare them), `audit_work_key` (one row,
whatever DOIs and years), `same_work_as_any` (blind review hides), this one
(a person should look).

**Records and works** (review.nw `records_and_works`): `sessions show` counts
records, the audit table and "Unique works" count rows (works). Where the two
numbers differ, `sessions show` has a line "Records: N, which are M works ..."
(JSON `records`, `works`, always) and the caption the sentence
`hits_are_works` (en, sv) with the number of records. No number changed.

**An id that changed since the file was written** (#895, #942,
review.nw `sec:id-changed-since-written`): a paper's id is computed from
its fields; where the `paper_id` a file stores for a decision differs (a
title cleaned of an entity, a DOI the load derives from an arXiv
address), `read_session_file` records `renamed[stored] = computed`,
unless a decision holds the stored id or a map names it. Saved with the
next save; a reading command writes nothing. `_renamed_at_load` has what the
load recorded, and `sessions show` tells of it in one line until a save. (A
lookup no longer causes this: it records its own renames, enrichment.md "A
lookup puts names and titles right".) In 220 real sessions
(578,804 decisions, 2026-12-24) no stored id differed from the one the
stored fields give, and 2 records had an arXiv address and no DOI.

**DOI-less copies and namesakes** (#170, `scholar.nw`
`sec:same-work-guard`/`sec:doi-less-copies`, `review.nw`
`sec:session-copies`): `plausibly_same_work` (moved from the sessions
check; DOIs differ and are not version-linked, or years > 1 apart →
not the same work) guards every title-based match (two records without a
DOI: "Namesakes", above). `deduplicate_papers`
merges two hash-id copies only when it admits them (a DOI merges
whatever the years), then `link_doi_less_copies` folds a DOI-less copy
into the one published DOI copy whose `legacy_hash_paper_id` equals its
id (`doi_copy_index`/`doi_copy_of`; preprints and ambiguous choices are
left alone, and so is a copy without a year or a first author,
`foldable_copy`; that is the search time's rule, a session's is
`one_work_for_sure`). Blind review (#589, `llm_review.nw` "Hiding is
broad, a sight is narrow") uses two relations: `same_work_as_any`
(any shared `same_work_keys` key: id, version DOIs, title + first-author
surname, so namesakes and author-less same-title records too) for
hiding a machine verdict, and `surely_same_work(_as_any)` (same id, a
version-DOI link either way, or title + surname + first initial, with
no DOI or year guard, so an unlinked arXiv preprint counts) for noting a sight (`seen_by`) and
unblinding: a lasting `seen_by` on a namesake would end its blind
screening for good. In sessions an append never folds two held
decisions (folding at
append time raced other processes: double folds, notes moved by
`get_note` on read, undo losing enrichment, stale saves resurrecting
copies). `scholar sessions reconcile S [--dry-run]`
(`reconcile_session`) takes the session file lock (reentrant, so the
inner `save_session` takes it again), loads fresh, folds every
`foldable_copies` pair with `reconcile_copies` (an `is_unscreened` copy
-- pending, untagged but for a chain's own label (`chain_labels`, which goes
along to a pending copy only, `unite_chain_labels`), human, no confidence or
`LLM_AUDIT_FIELDS` -- into
the other, or two equal decisions: `decision_state` includes source and
audit fields, so a fold never relabels a source; not if both ids have
notes; since #942 also a preprint's DOI copy, `_doi_copy_pairs` with
`versions=True`, paper by `one_entry_of`, all under `one_work_for_sure`;
copies of one work under one id, `_one_id_pairs`, which leave no tombstone
but a retirement, under a DOI only if the file stored one title for both,
`stored_title` (a further title is paired with the first record and listed
as a possible copy); and a pending decision into the one that links its DOI,
`_linked_pairs`; repeated until no pair is left, so a second reconcile folds nothing),
saves (its save meets the file it loaded, so `file_as_loaded`
keeps the merge from taking anything from a file copy, and the
survivor stays unpaired, kept out of the passes under the DOI by
`held_under_loaded_id`; both loaded copies count as unchanged gone
copies, and `pair_renamed_file_copies` pairs only renames, not folds:
#535, see session-integrity.md), and only then moves notes: `move_stranded_notes`
moves (or joins, `migrate_paper_id`) every `stranded_notes` entry to the
new id, except action "shared": another saved session holds the old id
(`ids_held_elsewhere`: for a decision's paper id, or among the `paper_keys` it
reads notes under, unless it reads the new id too), and then the note AND
the search-decision records stay under the old id (outcome
`NoteMove.SHARED`). Copying instead (f2fefcd) was unsound and removed
(no `keep_old_note`): `get_note`/`has_note`/`delete_note` fall back to a
DOI paper's legacy hash id (= the old id in the usual fold), so a
deleted note came back from the copy and was then moved on read; an
edit made the old note listed and re-joined on every reconcile; `notes
list` showed two entries. `ids_held_elsewhere(session, {old: new})`: one pass
over the other `*.json` session files (own file skipped); when all ids
are DOI ids, a file whose bytes contain no `_mention_needles` text is
not parsed; a hash id parses every file (`read_session_file(...,
use_registry=False, record_baseline=False)`); an unreadable file →
WARNING naming it, every id counts as held. Run only when
`stranded_notes` found something (reconcile AND show). Measured on 20
synthetic sessions x 2000 decisions (77 MB): 0.10 s (DOI, unmentioned),
0.16 s (DOI, held), 1.4 s (hash id; JSON parse alone 0.45 s). A re-run repairs a failed note
write or a note a stale process saved under the old id. **Notes under old ids**
(#443, review.nw after `move_stranded_notes`): a stale process writes a
note under the id it knows; since #495 phase 1 `has_note`/`get_note`
with the session find it through the session's renames/folds
(`paper_keys`, above); without a session only when old = legacy hash
and new = DOI, or old = a version-link DOI. **The lookup is read-only
(#473):** `get_note` returns a note under another key re-keyed to the
paper's id and moves nothing; `save_note` writes the paper's id
(keeping the other note's `created_at`) and leaves the other entry,
recording the version it started from in `PaperNote.based_on` (`{other
key: its updated_at ISO}`, written only when non-empty; older code
ignores it); `delete_note` deletes only the paper's own id. Then the
older note and the new note both show in `notes list` until `sessions reconcile`
joins them: `load_made_from()` -> `stranded_notes(..., made_from)` makes
the action "join" and `_move_records` drops the old note ("all its text is in
the note") when `made_from(kept, old_id, old)` (the old `updated_at` is
unchanged), so an edit is not joined back; an old note edited since
is joined as before; another session holding the id still means "shared".
Only `sessions reconcile` (`move_stranded_notes`) checks other sessions,
and it is now the only caller of `migrate_paper_id`. An empty
save over a legacy note, or over a DOI note made from one, raises
`NoteNotDeleted` from `edit_note_in_editor` (the TUI notifies "stored under
<id> (another id) and was not deleted"; there is no `notes edit` command).
Tests `TestLegacyHashNoteIsReadOnly`, `TestEditedLegacyNote`. Not
MOVED at lookup/save (notes are shared by all sessions and a hash id
may be another work's elsewhere), only read. `stranded_notes(session,
notes)` (`notes` = `load_note_texts()`, id -> text) gives `(old, new,
action)`: old has a note, no decision holds old, `current_paper_id`
leads it to a HELD new id (a dead-end chain is not listed); action
"shared" (another session holds old; checked last, wins), else "move"
(new has no note), "join" (also when the join adds nothing: the
reconcile then drops the old note, one entry per work), "by hand"
(`NoteJoinConflict`). The `old_id in held` guard is load-bearing:
`current_paper_id` leads a held id to itself. `sessions show`: "Notes
under old ids: N — run scholar sessions reconcile S" (move/join), "Notes
under old ids to join by hand: M (scholar notes)"; a shared note (another
session holds the old id) gets no line since #495 phase 1 (its "join by
hand" advice recreated #488; the lookups find the note), only JSON
action `shared`; JSON `stranded_notes` [{old_id, new_id,
action}] only when non-empty; notes read only for sessions with
`folded`/`renamed`; unreadable notes file → one stderr line "Notes
under old ids not checked: ...", exit 0. `sessions reconcile` prints
"Notes under old ids: X moved, Y joined, Z kept apart" (+ "(join those
by hand: scholar notes)", + ", K left (shared)", + ", N left for the
next run (notes locked)")
from `reconcile_session(..., note_moves=list)`; with `--dry-run` "Notes under
old ids would be: ..." (#984, `planned_note_moves`: the texts change in memory
from note to note, so that a second note to one paper is joined, as in the run;
`note_move_to_make` decides for both). Tests
`TestStrandedNotes`, `TestShowStrandedNotes`.
`--dry-run` runs `reconcile_copies` in memory without saving, so it
lists exactly what a real run folds. Each fold leaves a tombstone in `ReviewSession.folded` (`{old_id: new_id}`,
the DOI-less id always the old one; saved as `"folded"` only when
non-empty, united with the file's on save). `merge_concurrent_changes`
calls `apply_tombstones` after the three-way decision merge and the
disk additions (a disk target the session loaded and renamed is not
re-added). **Folding happens only in `sessions reconcile`; a save never
folds a decision.** `apply_tombstones` only drops an in-memory copy
under a tombstoned id that this process left untouched: unscreened,
unchanged since loaded, without a note, and no longer in the file (its
links, provider and metadata go to the target: gaps by `merge_version_of`,
and since #971 what this process changed on the copy goes where the target
still has the value the copy was loaded with, `with_changes_of`). A copy on
which this process changed only labels or the example mark counts as untouched
(#1024, `only_labelled`, for every kind below but a rename's; review.nw
`sec:labels-of-a-folded-copy`): `carry_from_dropped_copy` gives the target the
labels by `carry_labels` (against the labels the copy was loaded with; weight
`VERDICT` when the target's verdict is not the copy's), takes off those taken
off (not one that the target lacked at the load, or that a target unknown to this
process has, unless a chain gave it; a copy added anew takes none off), and the
mark only when the verdicts are one. A WARNING names what the target does not
get. A copy whose decision was changed stays, as before, and a WARNING says
that it is back beside the target; no save moves a verdict to another paper. A DOI
that this process found for the copy goes to the target (#1002,
`settle_found_doi`, review.nw `sec:doi-of-a-dropped-copy`) when the target
has none and is still the same work (`one_work_for_sure` of the two without
the DOI, `known_id=True`): the target is renamed (`record_rename`), with
`fields_of_the_standing`. A preprint's DOI beside a published venue becomes a
link (`with_preprint`). Otherwise a WARNING names the DOI and the paper, and the
copy goes in as it was loaded (but for an abstract by hand). A DOI another
decision holds is not given twice, and what was found with it goes to the target
under the same condition. No verdict moves. Before, the DOI was on
no paper, unsaid. Tests `TestADoiFoundForAFoldedCopy`.
A decision with no entry of its own in this process's baseline
(`baseline_key is None`: one the merge added from the file in this
save, which is read without a baseline, or one this process added since
it loaded) is dropped only into a target with `years_agree` (#537,
review.nw text "Every rule above asks whether a copy is untouched"): a
namesake of another year under the folded-away hash id, which a stale
process meets in the file as an addition (unscreened, no baseline
entry, unpaired), or added itself (review of #537, seed 5063 of
appends 0.1/reconciles 0.15: refused append save, reconcile, `sessions
recover`; `TestATombstoneKeepsANamesakeItsProcessAdded`), used to be
dropped into the survivor. Only keyless decisions: a loaded copy is
paired while the file holds it, and may rightly go to a target of
another year (fold, then the target renamed to a preprint years
earlier: `test_a_loaded_copy_goes_to_a_preprint_of_another_year`; a
guard on every copy, the first version of the fix, failed it). The
first review version passed the merge's additions as `added=`; that
set is a subset of the keyless ones (removing it from the condition
passed all of test_review), so the parameter went. Years, not all of
`plausibly_same_work`: a hash-id copy has no DOI, DOI ids have no
namesakes. A missing year agrees (tested). Keeping every addition was
rejected: it would also keep the folded work's own copy coming back.
Tests `TestATombstoneKeepsANamesake`, `TestATombstoneStillDropsCopies`,
CLI `test_reconcile_then_a_stale_save_keeps_a_namesake`, reconcile
seeds 36, 198, 261.
Every other copy stays beside its target, never copying or dropping a
decision, and is listed as foldable or conflicting for the next
reconcile. Races tested with real subprocesses in both save orders.
**Retired decisions** (#495 phase 2, review.nw
`sec:retired-decisions`, rule after `sec:fold-then-rename`): every drop
(`reconcile_copies`' fold, `apply_tombstones`' drop, the merge's absorb)
records `retired_decisions[retired id] = survivor id`
(`retire_decision`; saved only when non-empty, united on save, never
reused by `free_decision_id`; a format-1 file's `folded` entries are
converted at load, survivor None when the fold target is not held).
A copy whose identity is retired is judged by its exact tombstone
(`retired_target` follows the chain, cycle guard): dropped into the
survivor when unpaired (not in the file), its `decision_state` equal to
its baseline state but for labels and the example mark (decided or not: the reconcile chose the surviving
verdict; links/histories are united by `unite_dropped_copy`, so
"unchanged" on the decision state alone loses nothing), no note lost,
survivor held; else stays beside, listed (`same_id_pairs` when both
decided and differ under one id; between a DOI-less and a DOI copy,
`conflicting_copies` when the statuses differ and `alike_copies` when
only the tags do: `test_copies_decided_alike_and_a_stale_process`, in
both save orders, also pins that the relaxed rule is needed for two
decided copies). `retire_decision` clears the survivor's own entry (a
fold back). This removes #494 (a stale save after the
reconcile wrote the decided copy back beside its tombstone). Tests
`TestSessionCopies` (in-process, four expectations changed openly:
`test_a_stale_decided_copy_stays_one_decision`,
`test_a_copy_reset_by_the_stale_process_resets_the_survivor`,
`test_a_renamed_target_gets_no_duplicate`,
`test_a_stale_decision_on_the_taken_doi_copy_is_kept_apart`) and
`TestDecisionIdentityRaces` (subprocesses: #489, #493, #494, one paper
added twice, concurrent namesakes). The strict rule above stays for
copies without identities.
In the merge the tombstones run after the decision merge and before
the record merge and `supersede_merged_records`, which repoints the
links a dropped copy gave its target like all others; providers of
folded copies are united with `united_providers` (comma-joined, as
per-provider `found_by` records them). `repoint_paper_ids`
repoints snowball `source_papers` (and a chained round's outcome
`source`s, #377), LLM sample `paper_id`s, tier
sample ids and the `paper_id` of the models' `label_proposals` and
`model_notes` (#583, as new records: `repointed_records`, so that
`session_restorer` puts them back) through `folded` and `renamed`
(see Renames below);
`create_review_session` routes a result under a tombstoned id to its
target, unless `plausibly_same_work` rules it out (a namesake gets a
decision and an id of its own), and unless the loaded session holds a decision of
the result's work under that id (the namesake the reconcile left: the
result meets it). A loaded decision deferred for a result (its id
returned) that no result took is carried through after the conversion
(`taken_loaded`; before, the append lost a namesake under a folded id
and its save dropped it from the file; append seed 2014,
`TestAnAppendKeepsANamesakeUnderAFoldedId`, review of #539). The drop guard allows only for decided copies the file holds
under a tombstoned id that the session no longer holds.
**Renames** (#319, review.nw `sec:session-renames`):
`ReviewSession.renamed` (old id -> id the session now holds the paper
under; saved as `"renamed"` only when non-empty, old files `{}`,
united by `unite_renames(on_disk.renamed, session.renamed)` in
`merge_concurrent_changes`, carried by `create_review_session` like
`folded`). A separate map, not tombstones: the append routes a
result under a folded-away id only if `plausibly_same_work`, which
would make a published version years younger than its adopted
preprint a namesake. `record_rename(session, old, new)` (drops a
reverse entry, then `repoint_paper_ids`) is called by the append for a
name or title put right (`HeldWorks.take`) and in its adoption
branch (`replaced`), and by `enrich.apply_lookup` for an adoption or a
DOI found by title (#373: hash id -> doi id, see enrichment.md "Title
lookup"), whoever made the lookup: `scholar enrich`, `llm classify`,
`llm synthesize`, `rq`, the TUI's `G` (#845). A DOI-less decision met by its
DOI copy is no rename (the append keeps both; reconcile folds); so the
title lookup does not give a DOI a decision of another paper already
holds (`doi_held` in the lookup record); copies under the paper's own
old hash id all get it, a namesake there (years apart) does not (#845). `current_paper_id
(session, id, held)` follows `folded` (wins) then `renamed`, cycle
guard; an id a decision still holds is its own (so a copy kept apart,
or a stale process's write-back, keeps its sample entry).
`repoint_paper_ids` runs at each rename, in `read_session_file` and at
the end of every merge, so old files' samples are repointed once a
rename record names the id; renames before #319 left no record and
stay "not found". **With decision identities** (#495 phase 2,
`sec:renamed-pair`) a copy under a renamed-away id and the renamed
decision are one decision, joined by `decision_id` in `pair_with_file`
before any rule below runs, so the ordinary three-way rule settles the
verdict (only one side changed → that side's; both → the saver's, with
the both-decided warning naming both verdicts, sources and deciders)
and nothing stays beside. The rest of this paragraph (#327, #428, #431,
#442) describes the fallback for decisions without a matching identity
(a kept baseline from before identities, a file an older version
rewrote). Tests changed openly in `TestSessionRenames`:
`test_a_stale_copy_decided_again_decides_the_renamed_one`,
`test_a_stale_copy_of_a_paper_decided_since_goes`, the two two-way
rename races (one decision at once), `test_a_target_renamed_again_still_leads_to_one`,
`test_a_note_the_target_would_hide_is_listed_to_join` (the old id's
note is a stranded note, joined by reconcile),
`test_the_verdict_saved_last_under_the_old_id_follows_the_rename`,
`test_a_change_to_a_copy_folded_here_is_named` (seed flipped) plus
`test_a_change_to_the_copy_that_took_the_doi_is_merged`,
`test_a_new_id_decided_since_meets_the_decider_s_verdict`,
`test_a_verdict_of_ours_wins_and_names_the_decider_s`,
`test_a_pending_copy_brought_back_resets_no_verdict` (now one decision,
the human's verdict; the pending copy is absorbed). **Stale copies of a renamed paper** (#327,
`sec:stale-renamed-copies`): `renamed_copy_pairs` pairs each decision
under an id `renamed` leads to another held id (not a `folded` id)
with that target (`current_paper_id` with the old id not counted as
held). `apply_tombstones` drops such a copy when unchanged since
loaded, no note, unpaired (not in the file) as for folds, and also
answering for its own baseline key (`baseline_key == base_key_of`, so
loaded or saved by this process; an append's built decisions and file
additions are not) and unscreened OR `decision_state` equal to the
target's (a rename moves the decision, so equal loses nothing). Every
dropped kind (fold, chained, rename, retired) goes through
`unite_dropped_copy` (links, screenings, abstract records, the lookup
record by `lookup_that_stands`, #534, decision-checks.md); it and
`reconcile_copies`' fold also keep
the later `llm_refusal` by `at` (#512, review.nw
`sec:refusal-at-a-fold`). Kept (decided otherwise, or noted) → listed:
`foldable_copies` and `_decided_pairs` add `_renamed_pairs_apart`
(rename pairs that are not also DOI pairs), so `sessions show` lists
them and `sessions reconcile` folds them (since #942 under
`one_work_for_sure` with `known_id`;
but since the second review of #495 phase 2 `renamed_copy_pairs`
requires `plausibly_same_work`: a 2008 namesake appended under the
renamed-away hash id was folded into the 2021 work, a bug older than
identities; cost: a copy whose year is >1 from the adopted preprint's
stays a pending decision of its own; the append routes
by `renamed` since #942, under the same guard. The merge's twin (third review, s1/s3/s10):
in `pair_with_file` a file copy accounts for a gone baseline entry only
if `fits` (`plausibly_same_work` with the decision of ours that still
answers for the entry), so a namesake under the old id is added, not
given to the renamed decision and dropped. An entry no decision
answers for by `baseline_key` (an append's decision has none: its
entry is the built one, `sec:append-baseline`) is answered for by its
heirs (`heirs_of`: the decisions `current_paper_id` leads its paper id
to through `renamed`/`folded`; none → any copy fits, as for a decision
dropped here or an id still held: `TestAnEntryUnderAHeldIdHasNoHeir`,
format-1 file, kills the mutant giving heirs under a held id). The copy
must fit **every** heir (`all`; review of #539: with `any`, a year-less
heir under the DOI let a 2008 namesake in, `TestAYearlessHeirLetsNoNamesakeIn`);
cost: a real copy is added as a duplicate when the id holds two works.
#539: an append's decision renamed before its first save
let another process's namesake under the old hash id count as its gone
copy. Not mended by giving appended decisions their built keys: the
#327/#431 rules read a key of one's own as "loaded here" and would drop
a paper a search brought back; nor by refusing holder-less entries: a
copy folded away here would come back. Tests
`TestAnAppendedDecisionAnswersForItsEntry` (with the contrast: the
work itself appended elsewhere stays renamed, one decision). The heir
also stands in `pair_renamed_file_copies` (`<<find the renamed
decisions an append made>>`, review of #539): a gone key under an id
the session renamed, with no keyed decision, goes to a keyless heir
(an append's decision) plausibly of the copy's work, so another
process's verdict on the work under the old id is taken (it was
absorbed with only the "changed by another process" warning; append
seed 2233, `TestAnAppendedDecisionTakesAVerdictUnderItsOldId`). The
keyless condition is pinned by
`TestAVerdictUnderTheOldIdGoesToTheKeylessHeir` (without it the keyed
loaded decision takes the entry and the verdict stays on a fourth
decision under the old id); the plausibility condition is defensive
(with `fits` asking every heir no command sequence reaches it). The
append's carry of deferred loaded decisions (`<<carry the deferred
loaded decisions no paper took>>`) also covers results the renamed,
adopted or replaced branches take: `TestAnAppendCarriesADecisionTheResultPassedBy`
(adopted preprint; the published version's own decision keeps its
verdict; reconcile finds nothing to fold); `paper_filled_from`
merges two copies of different ids with `merge_version_of`, never
`merge_with`. In an ours-kept merge (format-1 file), a rename moves the
identity (`sec:rename-moves-the-identity`): where the file's `renamed`
(`renamed_in_file`) leads a decision of ours to a decision the merge
adds from the file, the target takes our id and our stale copy a free
ordinal (s9/s2/s12). No work check there and no keeper preference for
the moved id: the join's check refuses a wrong move at every other
holder, and no named case needs them. The join's agreement
check (`identities_agree`, session-integrity.md) reads both sides'
`renamed`: chains from a DOI, or two renames from one id where the
years agree (or, years apart, from the id this decision was loaded under, one
recorded year, #1012); and since #518 chains from a hash id whose rename recorded the
paper's year (`ReviewSession.renamed_years`, old hash id -> year, by
`record_rename(session, old, new, was)`; `is_the_work_renamed`,
`same_year`; `HeldWorks.holder` asks it too since #984, so that a record of
2022 that adopted a preprint of 2020 is known when a search returns it again):
before, an adoption from a hash id to a preprint 2+ years
apart, then any concurrent save, left two decisions that `sessions
reconcile` does not fold. A rename without the year (older files, an older
version's save drops the field, format not raised) still does. The field is
saved only when not empty, carried by an append, united with `renamed`
(`united_rename_years`: the side whose entry stands). Whoever renames goes
through `change_paper` or gives `was`. Theoretical gaps: rule 4 (`plausibly_same_work`) relies on one
identity implying one title-author key; rule 2 would accept a chain
from a DOI to a hash id; survivor takes the target's paper;
tombstone old -> target; `move_stranded_notes` then copies a stale
note; a sample naming the old id is repointed by that save).
**A fold, then a rename** (#431, `sec:fold-then-rename`): O folded
into F, F renamed to G. `folded_copy_targets` gives each decision under
a folded id its target via `fold_target_id` (the fold chain's end if
held, as before; else `current_paper_id` from that end, kind
"chained"). `apply_tombstones` judges a chained copy by the fold rule
(unscreened only; decided-alike stays) plus the rename's own-baseline-key
condition (keeps the save from dropping an append's pending O into G).
The append (`HeldWorks.led_to`) follows a
folded id whose target is gone on through `current_paper_id`; a result
`plausibly_same_work` keeps apart from G is a namesake with an id of its
own, a plausible one that is not sure stays a pending O. `folded_then_renamed_pairs` (joins `_renamed_pairs_apart`)
lists only plausible pairs, so reconcile never folds a 1990 namesake
into a 2021 G (reviewer's case); an implausible decision is counted in
`possible_copies`. Cost: a stale copy dated >1 year from the adopted
version is only counted there. Before #431, with G a preprint (no DOI
pair) the pair was kept and listed nowhere.
Tests `TestFoldThenRename` (in-process loads). A paper a
later search brings back under an adoption's old hash id (the append
does not follow `renamed`; homonym ids cannot come back, numbers are
stripped on input) is kept by the save, pending, and folded by
reconcile too (test `test_a_paper_brought_back_before_is_folded`; since
#942 an append sends it to the adopted decision itself,
`test_a_paper_brought_back_goes_to_the_adopted_one`);
a namesake of a distant year under that id is no longer folded into
the adopted decision (`plausibly_same_work` in `renamed_copy_pairs`,
test `test_a_namesake_appended_under_a_renamed_id_stays`). Why equal-or-unscreened
and not any untouched copy: when both processes decided the paper, the
renaming process that saves last keeps its own verdict (with a
warning, see the carry below), and a stale copy may then be the only
holder of the other verdict. **The file copy of a paper renamed here**
(#428, review.nw `sec:renamed-copy-in-the-merge`): `pair_with_file`
used to absorb a file copy under an id this process renamed as "loaded
and gone", with whatever another process had done to it since (a
human's verdict replacing the LLM's lost with no warning, the decided
count unchanged; a screening, a `set_abstract` record or a link, which
leave `decision_state` as loaded, lost too). Now
`pair_with_file(..., gone_copies)` reports every gone key with the file
copy that accounted for it and whether it changed (matched no gone
key's state) to `pair_renamed_file_copies`, which pairs the copy with
the decision whose `baseline_key` is that key, whose id differs now and
whose old id is in `session.renamed`; the merge then runs as for any
pair with the gone key's baseline state (`moved_keys`): file copy as
loaded → verdict unchanged; only theirs changed → the file's verdict,
source, human record taken whole; both changed → ours kept, the
both-decided warning naming "N (renamed here from O)"; histories
united either way; paper by `paper_of_a_pair` with the gone key's paper
state (since #971; session-integrity.md, "In the join").
Changed copies are given to gone keys by place; the renamed decision
takes, among the one given to its key and the added copies of its old
id, the one sharing a link with it, then its provider, then the first
(a pending copy inserted before the decided one does not take the
human's place; `test_the_renamed_decision_takes_its_own_changed_copy`).
If the renamed decision is already paired with a file copy under its
new id → a changed old-id copy is added beside it (kept by
`apply_tombstones`, listed by `renamed_copy_pairs`); an unchanged one
is dropped there (#327 behaviour), its histories not united except
its `llm_refusal` (`unite_refusal`, #512; `decision_state` leaves the
refusal out, so a copy only refused counts as unchanged). Both renames to the same N (#442): when the file's N copy's
`decision_state` equals the gone key's loaded state, the changed O copy
takes its place in `paired` (moved key = O's key, so the usual three-way
rule runs against the decider's verdict) after `unite_dropped_copy`
gives it the file N's links/metadata/screenings/lookup/refusal; the file N is
not added. NOT the naive "merge our N with the file N using O's base":
a pending N a search brought back would reset our verdict
(`test_a_pending_copy_brought_back_resets_no_verdict`). File N decided
since → O stays beside, listed. OUR N changed since load (e.g. a
human discard) → no merge, O stays beside, listed (a human verdict is
never reduced to the both-decided warning on this path).
`warn_if_decisions_dropped` counts decided file copies under renamed
ids this process no longer holds (`merged_here`; such a copy is always
under an id this process loaded, since the merge adds file copies of
ids it never loaded). `test_a_verdict_of_ours_keeps_the_decider_s_copy_beside`
(subprocesses), `test_the_other_copy_s_screening_comes_along`
(`unite_dropped_copy`). Real-subprocess tests
`test_two_appends_rename_...`, `test_two_adoptions_...`,
`test_a_new_id_decided_since_keeps_the_verdict_beside`. A gone
key no renamed decision answers for (folded/dropped here): still
absorbed (its `llm_refusal` goes to `retired_target`'s decision when
the fold retired it and `plausibly_same_work`: an older version's
rewrite can give a namesake the folded copy's identity, #512), a changed copy logged "... was changed by another process
meanwhile (...), but this process no longer holds it (folded or removed
here) ..." (the count warning misses a fold of a decided copy; from the
CLI unreachable for folds, as `reconcile_session` reads, folds and
saves under `session_lock`; only an in-process `reconcile_copies` on a
stale session meets it). B (the decider) saving last is unchanged: its
changed O stays beside N, listed as conflicting. The append's baseline
has a built state for the new id (`sec:append-baseline`), an adoption
in a loaded session none, so
`test_a_verdict_given_under_the_old_id_follows_an_adoption` is the
test that needs the gone key's state. Two targets of one old id (adoption vs append rename):
`unite_renames` follows both targets through the united map to their
ends (`resolve_folded_id`), keeps old -> winning target and adds losing
end -> winning end (none if the ends are one id, or the losing end has
an entry: a cycle; no other entry is changed), so a target renamed
again by a third process is still linked; a `doi:` end beats a hash
id, else ours. Both decisions stay (neither is a loaded copy), are
foldable, and reconcile leaves one under the adopted DOI; samples stay
on the adopted id. Real-subprocess tests in both orders; the
three-session case (a target renamed again by a third loader) in
`test_a_target_renamed_again_still_leads_to_one`. Since #1013 the merge first
leads the ids of a record that got two DOIs past the losing one, so that this
does not chain two DOIs (session-integrity.md, "Two DOIs for one record").
`settle_rename_cycles` (after the merge's union) drops the entry of a
pair `a -> b`, `b -> a` that leads away from the held id, so a rename
back leaves no cycle on disk.
Checked: the pipx build 1.29 loads a file with `renamed` and drops
it on save (decisions kept).
Nothing unreconciled is silent: `foldable_copies` (counted with the
reconcile hint), `conflicting_copies` (pairs with different statuses,
plus `same_id_copies`), `alike_copies` (same status, different
tags/source: not folded, merging tags is a judgement) and
`possible_copies` (DOI-less decisions sharing an `audit_work_key` with a
DOI decision but in none of those lists) are shown by `sessions show`
(lines; foldable and possible copies counted, ids in JSON) and counted
in the report (`stranded_notes` only by `sessions show`, see Notes
under old ids above). The pairs are DOI-less/DOI copy pairs plus two decided
decisions under one id whose `decision_state` differs (`same_id_pairs`,
any id, DOI too; #215: a store re-run can leave them, see review-sessions.md);
conflicting if statuses differ, else alike; same state or a pending
copy: not listed there but foldable since #942 (`_one_id_pairs`);
`sessions reconcile` never folds those decided apart. Such a pair lasts (#228): `_build_previous_decision_lookup`
holds the *first* decision of an id (the returned paper attaches to
it; in #208's pairs that is the copy a search reached), the other
copies are carried through unchanged after the conversion (before it
they would be in `decision_lookup` and catch the returned paper); the
baseline keys decisions by occurrence when taken (`decision_keys`:
paper id, then `id#2`, `id#3` in session order; one decision per id =
plain ids; `decision_ids` maps key → paper id; paper states stay by
id, the load gives copies of one work one `Paper`, see Copies on
reload below). Places move, so each
decision carries its key (`ReviewDecision.baseline_key`, not saved,
`compare=False`, kept by `replace`), set by `assign_baseline_keys` at
load, after a save and for a built baseline of a session that loaded
nothing; `base_key_of(d, base)` = that key when it is a decision id
the baseline holds (first: a merge without the join gives d the file's
id, which can name another decision in our baseline; seed 89, third
review, `test_s89_...`), else d's id when the baseline holds it, else
that key while `decision_ids[key]` is still d's paper id, else the
paper id (decisions made since,
renamed ones, a fold's survivor, which so meets the DOI copy's
baseline as before). The merge pairs via `pair_with_file` per paper
id: first our keyed copies with a free file copy in their loaded state
(among several: same `found_by` set, then same provider, then order),
then the rest by order; links, notes, paper fields and
decision changes pass only within pairs. Unpaired file copies: the
baseline's entries of the id no copy of ours carries were loaded and
are gone here (renamed/folded/dropped), matched by state first, then
by order; the rest are added (the one under an id renamed here is
paired with the renamed decision, #428 above). `apply_tombstones(session, base,
paired)` judges each decision under a folded id, "no longer in the
file" = unpaired; `warn_if_decisions_dropped` uses `base_key_of`.
`sessions decide` selects every decision of a `--doi`/`--paper-id`;
if any selected copies are a `same_id_pairs` pair it refuses (exit 2,
each pair named by `copy_conflict_line`, unsaved) unless
`--all-copies`; agreeing copies or a pending copy are decided together
without it. Its summary counts papers ("1 paper(s) marked kept (2
decisions)").
The report also states "Unique works" from the audit rows.
**Remaining gap**: the
pairing uses the exact title + surname hash, the audit work key is
looser (punctuation, case, year), so on the real sessions 2995 DOI-less
records share a work key with a DOI record and only 403 pair; the rest
are only counted as possible copies, deliberately not folded.
**Two works under one hash** had one decision until December 2026: the
newcomer was noted in `ReviewDecision.same_id_copies` (`{"year", "venue",
"provider"}`, saved only when non-empty, unioned by the concurrent merge).
`sessions show` lists a note as a conflicting copy naming both years until the
work has a decision of its own (`conflicting_copies`; "Namesakes", above).

**One DOI for many papers** (#933, utils.nw `sec:cut-arxiv-doi`): old
sessions may hold one record under `CUT_ARXIV_DOI`,
`10.48550/arXiv.sol`, which scholar gave to all papers of arXiv's archive
solv-int without a journal DOI. Which paper was decided on cannot be told,
so nothing is mended: `sessions show` says it (`one_doi_for_many_line`,
JSON `one_doi_for_many`), and the arXiv search, run again, adds each paper
under its own DOI beside the old record.

**Copies on reload** (#482, review.nw `sec:copies-on-reload`):
`read_session_file` reads all of a file's papers first and
`copy_unions` (or `united_copies`, papers only) makes the copies of one
work under one id one `Paper`: per id, a copy joins the union it may be
a copy of (`may_be_copies`: under a `doi:` id any copy of one title
(`titles_differ`, #1027), whatever the years; else `plausibly_same_work`
against the union so far) or starts one; a copy that may be of 2+ unions (a yearless
copy beside a 2020 and a 2024 work) is in none and keeps its own paper
(told after all unions are formed: members are re-judged against the
other unions, unions that lost one are merged again). Each union: its
earliest copy's values, gaps filled from later copies in file order
(`paper_merged_from(union, copy, None, one_work=...)`, the save's
no-baseline rule: Crossref notices and version links united, the
Unpaywall pair whole). The first union of an id is registered; other
unions and ambiguous copies stay outside the registry (before, they got
the first work's object and the next save overwrote their own). The
id's baseline is the first union (`stored`); after a save,
`SessionBaseline.of` takes, for an id whose decisions hold 2+ `Paper`
objects, the state of `copy_unions`' union 0 (else the first
decision's paper): it kept the last decision's, a namesake's, so
another process's change to the first work was written back, and the
first decision may be an ambiguous yearless copy. File order matters
where years alone decide (one year of slack is not transitive):
[2020, 2021, 2022] give three papers (2021 ambiguous), [2021, 2020,
2022] one paper of 2021; accepted, documented in the prose. The save's re-read (`use_registry=False`)
unites too. `llm classify`/second screen group copies by the same rule
(llm-screening.md, Copies of one paper). Fixed in the load, not the
registry (shared objects; no notion of namesakes) nor the save (files
already written keep copies apart). Known limits: conflicting non-empty
values: the earliest copy wins (as before; the other is in the `.bak`
after the next save), so a deliberate edit on a later copy alone (a
doubtful abstract replaced only there) is lost on reload; paper states
are by id, so a concurrent change to the second work of an id (a
namesake) is kept only where our copy lacks the field (per-decision
states would change `baseline_data`). A paper that a search or a lookup of
this process found before the load keeps what it has and gets its gaps from
the file at the load (until #958 it kept its gaps, and the save wrote them).
