# What identifies a paper and a decision (#495): a design

Status: design only, no code changed. Revision 2, written against
`main` at 800bbd2 (2026-12-05; #483 merged as PR #496). Revision 1
(9a0a470, against 5f9137a) was reviewed independently. Section 10
lists each of the review's findings and what this revision did with it.

How each claim was checked is marked:

- **[read]**: read in the literate sources (`src/scholar/*.nw` at
  800bbd2) or in `doc/agents/*.md`, with the place named;
- **[ran]**: run, either against the code tangled from 800bbd2 in this
  worktree or as read-only scripts over the real data (section 2);
- **[issue]**: taken from an issue's text;
- **[review]**: taken from the independent review, not re-checked.

What I could not check is left out, and section 9 names it.

## 1. The problem

One string, `Paper.id`, does two jobs.

- It is the **matching key** ("may these two records be one work?") in
  search-time deduplication, the paper registry, DOI-less/DOI pairing,
  the append's routing of returned papers to decisions, and the
  lookups in the notes file and the old decision store.
- It is also the **identity of a decision**. The save's merge pairs
  decisions by it, the baseline keys states by it (`id`, `id#2`, ...),
  tombstones and rename records map one id to another, and every
  command that names a paper takes one.

A matching key has to change when the metadata changes (enrich fills
a DOI or an author). It is also shared by records that may or may not
be one work: copies and namesakes. An identity must do neither. Each
issue that #495 lists is a place where the two jobs pulled apart.

What the code does today:

- `Paper.id` is `doi:` plus the normalised DOI. Without a DOI, it is
  `hash:` plus the first 16 hex digits of SHA-256 over
  `title.lower().strip()` and the last word of the first author's name,
  lower-cased [read: scholar.nw `<<paper methods>>`].
  `legacy_hash_paper_id` repeats the hash part [read: utils.nw].
- A decision's `paper_id` is written as `get_paper_id(d.paper)`
  [read: review.nw `session_file_data`]. The loader never reads it
  back: it reads the decision's keys by name and takes the id of the
  stored paper [read: review.nw `read_session_file`]. On the real data,
  the stored `paper_id` equals the recomputed id for all 489,011
  decisions [ran].
- `plausibly_same_work` refuses a title match in two cases: both
  records have DOIs that differ and are not version-linked, or both
  have years more than `SAME_WORK_YEAR_SLACK = 1` apart [read:
  scholar.nw `sec:same-work-guard`].
- The append's conversion routes each returned paper by its id, in this
  order [read: review.nw `<<convert search results to decisions>>`]:
  1. a folded-away id goes to its fold target (a namesake there is
     noted instead);
  2. a namesake of a renamed fold target is noted;
  3. an id already held goes to that decision, or is noted
     (`same_id_copies`) when `is_same_id_namesake`;
  4. an id that names a held decision after a homonym or surname-first
     repair is renamed (`migrate_paper_id`, `record_rename`);
  5. a published version arriving after its preprint was adopted joins
     the adopted decision;
  6. an adoption arriving where its published entry is held renames
     that entry (`migrate_paper_id`, `record_rename`);
  7. the previous session's decision under the id is taken, or for a
     DOI paper the one under its legacy hash, if plausible;
  8. a record of the old decision store is taken;
  9. otherwise a new pending decision is made.

  **The append never makes a second decision under an id it holds**: a
  namesake goes to `same_id_copies`. Copies of an id beyond the first
  are carried through unchanged [read: same chunk and
  `<<carry the other copies of an id through>>`].
- Renames (`ReviewSession.renamed`) and fold tombstones
  (`ReviewSession.folded`) are session-level maps from id to id.
  `current_paper_id` follows `folded`, then `renamed`, with a cycle
  guard [read: review.nw]. `folded` is also matching: step 1 above
  routes a result by it, key to decision [read].
- The baseline keys decisions with `decision_keys`: the paper id for
  the first decision of an id, `id#2`, `id#3` for later ones.
  `ReviewDecision.baseline_key` holds that key, and `base_key_of`
  falls back to the paper id once the paper's id has changed. Paper
  states are kept per paper id, one per id, taken from the first union
  of `copy_unions` [read: review.nw `decision_keys`,
  `assign_baseline_keys`, `base_key_of`, `SessionBaseline`].
- `pair_with_file` groups our decisions and the file's by paper id. In
  each group it pairs copies in their loaded state first, then by place,
  and adds the file copies this session never loaded [read: its body
  and chunk names]. `merge_concurrent_changes` then pairs file copies
  of ids renamed here, runs the three-way rule per pair, adds the file's
  additions, unites `folded` and `renamed`, and calls `apply_tombstones`
  [read].
- **A save never folds a decision.** `apply_tombstones` drops only a
  copy under a folded-away id that is unscreened, unchanged since load,
  without a note and no longer in the file. The prose says why: every
  attempt to let a save settle a stale copy against its target lost a
  decision in some order of saves [read: review.nw "Tombstones"].
- The old decision store (`search_decisions/`) is read only when a
  query has no session file. `get_previous_decision` moves a record
  from a legacy hash id to a DOI id when it reads one, but it has **no
  caller outside the tests** [read: notes.nw; grep of all `.nw`].
- `migrate_paper_id(old, new)` moves notes and store records. It is
  called by four places without checking other sessions: enrich
  (cli.nw, `if migrate_paper_id(...)`), the append's steps 4 and 6
  (review.nw), and the TUI's enrichment (tui.nw). It is also called by
  `move_stranded_notes`, which `sessions reconcile` runs and which
  checks other sessions first [grep, read].
- Since #492, the loader unites the copies of one work into one paper
  on purpose. One reason: a retraction notice on one copy must not be
  lost to another copy's clean record. `llm classify` groups copies by
  the same rule [read: review.nw `sec:copies-on-reload`;
  versions-copies-renames.md].
- Since #496, `llm classify` applies its answers under the session lock
  (`save_llm_decisions`). It leaves papers decided meanwhile: these are
  found by counting decided states per paper id before and after the
  merge, along fold and rename chains (`decided_meanwhile`, `moves_of`,
  `paper_id_chain`). It holds back copies of a work decided by hand
  (`held_back_decisions`, through `copy_unions` and the chains) [read:
  llm_review.nw docstrings].
- A session file that lacks a required key (`query`, `providers`,
  `timestamp`, a decision's `status`, `provider` or `paper`) raises
  `SessionFileError` when it is loaded [read: `read_session_file`'s
  `except`]. When the save's re-read hits such an error, the save
  replaces the file, keeping the unreadable version as `.bak` [read:
  `<<merge changes other processes saved>>`].

Size of the surface: in the non-test modules tangled from 800bbd2,
excluding `providers.py`, about 744 lines name a paper id. The grep
pattern was `paper_id|get_paper_id|paper\.id\b|legacy_hash_paper_id|current_paper_id|"hash:|"doi:`.
The most are in review.py (236), cli.py (228) and llm_review.py (166)
[ran]. The review's rougher count was about 590 [review].

## 2. Measurements on the real data

### How they were taken [ran]

- Sessions: all 192 `*.json` files in
  `~/.local/share/scholar/review_sessions/` (2.6 GB) were read in full,
  read-only, one at a time. Decisions were streamed with `ijson`, and
  the small top-level keys were read through a read-only `mmap`. Five
  files are not indented the usual way. I loaded those whole (each is
  under 5 MB) and checked that none holds `folded` or `renamed`.
- Raw provider records: these are scholar's own provider caches
  (`~/.cache/scholar/{s2,scopus,wos,arxiv,ieee}.pkl`), unpickled
  read-only, one process each, under a memory limit. I kept the
  distinct records: 82,074 from Scopus, 68,116 from S2, 52,567 from WoS
  and 11,426 from arXiv. `openalex.pkl` (1.4 GB) was not loaded,
  because it is too large to load safely on this machine.
- Shared state: the 10 files in `search_decisions/` and
  `paper_notes.json`.
- The current rules were imported from code tangled from this branch,
  not re-implemented: `Paper.id`, `legacy_hash_paper_id`,
  `plausibly_same_work`, `copy_unions`, `is_preprint_paper`,
  `given_name_first` and `get_query_hash`. `SCHOLAR_CACHE_DIR` and
  `SCHOLAR_DATA_DIR` pointed to scratch, and nothing was saved.
- Only aggregates are given. The scripts were deleted with the scratch
  data; section 9 says how to redo them.

**Normalised** in the tables below means three things. The title is
case-folded, with accents removed and runs of punctuation turned into
one space. A surname is the part before the comma of a
`Surname, Given` name, or else the last word after `given_name_first`.
Accents and punctuation are also removed from surnames.

### Decisions and their ids

| | count |
|---|---:|
| decisions | 489,011 |
| under a `doi:` id | 428,506 (87.6 %) |
| under a `hash:` id | 60,505 (12.4 %) |
| decided, `doi:` / `hash:` | 147,725 / 23,815 |
| `hash:` decisions without a year / without an author | 1,060 / 2,396 |
| `hash:` decisions whose provider field names 2+ providers | 6,143 (2,241 decided) |
| `hash:` decisions whose first author is written `Surname, Given` | 13,436 (11,807 first found by WoS) |

The last row points to a defect in today's key. The WoS provider stores
the name as the API gives it, `Surname, Given` [read: providers.nw, WoS
author extraction and its fixtures]. `Paper.id` then hashes the last
word, which is the given name. 99.6 % of the first-author names in
the raw WoS records have the comma form (52,343 of 52,567) [ran]. A DOI-less WoS record
therefore matches another provider's copy only by chance, and
normalising the key would rename these 13,436 decisions. This is a
follow-up issue in its own right (section 8).

### One id, several decisions; renames and folds

| | count |
|---|---:|
| `hash:` ids with 2+ decisions in one session | 0 |
| `doi:` ids with 2+ decisions in one session | 4 (8 decisions) |
| namesakes noted beside a decision (`same_id_copies`), never screened | 22 entries on 21 decisions |
| `renamed` entries | 9, all `hash:` to `hash:`, in 4 sessions (a lower bound: renames before #319 left no record) |
| `folded` entries | 44, all `hash:` to `doi:`, in 7 sessions |
| other stored ids: tier samples / LLM samples / snowball sources / known studies | 1,160 / 130 / 158 / 89 |

### Copies under two ids (a matching problem)

DOI-less decisions whose id is the legacy hash of a published DOI
decision in the same session, judged by `doi_copy_of`'s rule:

| | count |
|---|---:|
| pairs (exactly one plausible DOI copy) | 1,566 |
| ambiguous / hash match but implausible | 31 / 92 |
| pairs: both pending / one decided / both decided | 1,058 / 85 / 423 |
| pairs decided both, with different statuses | 18 |

### Would a richer key split one work?

Pairing looks the DOI-less copy up in an index keyed by
`legacy_hash_paper_id` [read: scholar.nw `doi_copy_index`/`doi_copy_of`].
A richer id could keep that weak key for pairing, so how many of these
pairs a richer key splits is *not* a cost the richer id has to pay. It
is not used as an argument below.

The tests that do bear on it:

**R1. One DOI, raw records from 2+ providers** (52,188 DOIs). This is
the ground truth: one work, described by different providers.

| key | DOIs whose records get 2+ keys |
|---|---:|
| today's key, as computed | 40,625 (77.8 %), mostly because of WoS's comma names |
| today's key, normalised | 2,248 (4.3 %) |
| title + first surname + year, normalised | 5,422 (10.4 %) |
| title + all surnames, normalised | 6,898 (13.2 %) |
| **title + all surnames + year (the proposal), normalised** | **9,673 (18.5 %)** |
| title + year, normalised | 4,425 (8.5 %) |

**R2. DOI-less raw records that today's key joins across providers**
(380 groups, years within one of each other). This is the population
the proposal would split, measured directly:

| key | groups split |
|---|---:|
| today's key | 0 (by construction) |
| the proposal, as computed / normalised | 162 (42.6 %) / 154 (40.5 %) |
| title + all surnames, normalised (no year) | 49 (12.9 %) |
| title + first surname + year, normalised | 125 (32.9 %) |

In the sessions, the matching population is the 6,143 `hash:`
decisions whose provider field names more than one provider. These are
works that today's key joined across providers. If R2's rate holds for
them, the proposal would have split roughly 2,500 of them into two
decisions. That figure is an extrapolation, not a count.

**R3. Namesakes within the year slack.** Among 99,232 published DOIs
with a title in the raw records, 135 legacy keys are shared by 2+
distinct DOIs. For 105 of them the years are within one of each other.
Without DOIs, those would merge at deduplication and be counted
nowhere. The proposal (normalised) gives every record its own key in 37
of the 105; title + first surname + year does so in 29. Some of the 105
are probably one work under two DOIs (for example, conference and
journal versions); I did not check which. So the 33 namesakes counted
below are a lower bound, as the review said.

**Session proxy** (revision 1's test 2). One DOI seen in 2+ sessions,
59,253 DOIs, from session metadata that is already deduplicated and
enriched. Today's key splits 11.6 % of them and the proposal 17.9 %.
On the raw records (R1, normalised) the gap is wider: 4.3 % against
18.5 %. The proxy understated the proposal's relative cost.

**Renames on filled fields** were not measured: no history of filled
fields is kept. What can be said: every `hash:` decision without a
year (1,060) or with a shorter author list than another provider's
(R2: 12.9 % differ in authors alone) would be renamed when enrich
fills the field. In R2, 32.9 % of the cross-provider groups differ in
year by one. Which year the id holds would then depend on which
provider came first.

### Namesakes the proposal separates

| | count |
|---|---:|
| `hash:` ids holding 2+ works within a session | 0 |
| noted namesakes (`same_id_copies`; years more than 1 apart by definition) | 22: any key with the year separates all of them |
| `hash:` ids in 2+ sessions with years more than 1 apart | 11: the proposal separates all of them |
| namesakes within the slack | not countable from sessions (R3 estimates from DOI works) |

### Shared state

| | count |
|---|---:|
| notes | 1 (under a `doi:` id) |
| decision-store files / records / under `hash:` ids | 10 / 2,099 / 107 |
| newest decision-store write | 2026-09-03 |
| store files whose query has no session file (the only case the store is read) | 5 files, 728 records |

## 3. Two concepts, not one

- **Matching** answers "may these records be one work?" It is a
  judgement over DOIs, titles, names, years and version links. It must
  be free to improve (the WoS comma names above need it), and it must
  be free to give a new answer once enrich fills a DOI.
  Deduplication, pairing, version links, the append's routing, and the
  lookups in notes and the store are matching.
- **Identity** answers "which decision is this?" It is assigned once,
  never recomputed, and the same in every process that loads the file.
  The merge's pairing, baselines, tombstones, samples, snowball
  sources, verdicts applied after a model call, and round trips through
  files the user keeps all need identity.

Search-time deduplication and session identity are two concepts. Today
`Paper.id` serves both, so improving the matching key renames
decisions. With the identity separated, the comma-name fix becomes a
matching change instead of 13,436 renames.

## 4. The designs compared

### 4.1 (A) A richer hash as the id: title, all surnames, year

The id stays derived from the metadata, with more fields in the hash.

- **What it gains**: it separates namesakes whose years or author lists
  differ. That is all 33 counted cases (22 + 11), plus some within the
  slack (R3: 37 of 105 DOI collisions). Two works with the same title,
  authors and year still collide.
- **Splitting one work**: every field in the id is a field on which
  providers disagree. R1: 18.5 % of works described by two providers
  get two ids, against 4.3 % for today's key normalised. R2: 40.5 % of
  the DOI-less groups that today's key joins across providers would
  split, which is a population of about 6,143 decisions in the
  sessions. A split work becomes two decisions, screened twice.
- **Renames**: a filled year or a longer author list renames a paper,
  as a filled DOI does today. This is not measured (section 2), but at
  least 1,060 decisions lack a year.
- **Migration**: every one of the 60,505 `hash:` decisions changes id
  at once, together with every note and store record under one, and
  every stored sample, snowball source, rename and tombstone. Old and
  new versions compute different ids for the same paper, so they
  cannot share files.
- **The pairing need not suffer**: pairing can keep the legacy key
  (above). But then the append must also route returned papers by the
  legacy key plus `plausibly_same_work`, or a work returned by another
  provider becomes a new decision. Once it does, the richer id tells
  apart only what the matching rules already tell apart. The
  separation of namesakes can be had without renaming anything: make a
  namesake its own decision under an assigned identity (4.4).
- **Issues**: (A) closes none of the open issues. It makes #487 and
  #488 (moves of records under an old id) more frequent, because there
  are more renames. It leaves #489, #490 and #494 as they are, and
  makes #493 rarer.

Verdict: do not make it the identity, in the full form or as title +
first surname + year (10.4 % splits in R1, and every filled year a
rename). The author list and the year may still be useful as matching
signals once matching renames nothing (phase 5).

### 4.2 (B) An identity assigned once per decision

Each decision gets an identity, stored in the session file and never
recomputed. DOI and hash stay as matching keys only.

**It names the decision, not the work.** A work identity shared across
sessions would need a global registry: a new shared file, locked and
merged. The first sighting in a second session would still be a
matching problem. A decision identity lives in the session file, which
already has a lock, a merge and recovery. After `sessions reconcile`,
one decision is one work within a session.

**Derived once, then frozen.** The id is

    decision_id = "d:" + base32(sha256(S + "\x1f" + K + "#" + str(n)))[:12]

where:

- **S** is the session's identity: its own file name,
  `own_session_file_name(name, query)` [read: session-integrity.md].
  Mixing in the session means that two sessions get different ids for
  the same paper. Anyone who treats a `d:` id as a cross-session paper
  id then fails at once, instead of mostly succeeding. A hand copy
  keeps the ids already stored.
- **K** is the matching key when the id is given. For a decision in an
  old file, K is the **stored `paper_id` string**, not a recomputed
  `Paper.id`. Otherwise a later change to the matching key (phase 5)
  would make two releases derive different ids for the same old file.
  This means the loader must start reading `paper_id`.
- **n** is the smallest ordinal ≥ 1 for which the derived id is
  neither held by a decision of the session nor listed as retired (see
  `retired_decisions` below). So a new decision can never take a
  tombstoned id.

When the id is given: ids are assigned by one function,
`assign_decision_ids(session)`. It is called at load (for old files),
before each save's merge, and wherever a consumer needs an id before
the first save (`llm classify`). So none of the places that construct
decisions needs a change. Those places are `add_found_work`,
`add_papers_from_snowball`, `returned_works` (a stand-in),
`create_review_session`, `decision_from_record`,
`create_notes_session` and `read_session_file` [grep]. One effect: a
decision made and renamed before its first save gets an id from its
new key. Two processes that hold the same new paper under different
keys at their first saves (one enriched it, the other did not) make
two ids. Today's merge does not pair such a pair by id either.

**Concurrency.**

- *Two processes add the same paper*: both derive the same id with
  n = 1. The merge pairs the two decisions, and no duplicate arises.
- *Two processes add two different works with one key* (namesakes,
  each process unaware of the other): both derive n = 1, because the
  append makes no second decision under an id it holds. At the second
  saver's merge, the file holds the first saver's decision under that
  id, and the papers are not `plausibly_same_work`. The **saver
  renumbers its own decision**, never the file's: its decision is not
  in its baseline (never saved), so no other process holds that id.
  It takes the next free n. A decision that is in the saver's baseline
  is never renumbered. (Revision 1 renumbered the file's copy. Its
  writer would then pair its decision with the namesake under that id
  on its next save, and a verdict could land on another work.)
- *Refused saves and recovery*: the kept file holds the session with
  its ids, and the baseline keyed by them (below). A kept file from
  before the change has no ids. Its decisions get derived ids on
  recover, and its baseline's keys stay in the old form. The old
  pairing passes stay (4.3), so such a file is merged by them; there is
  no need to refuse it.

**What the session stores**:

- per decision, `decision_id`;
- at session level, `retired_decisions`: retired decision id to
  surviving decision id, written by `sessions reconcile`. It is the
  exact tombstone, and it is needed for n.
- `folded` and `renamed` stay, as matching maps that are still written
  (4.3).

### 4.3 Adding the id to the merge, not rewriting it

The merge already carries a per-decision key (`baseline_key`). So:

- `decision_keys` returns the `decision_id` when a decision has one,
  else today's `id` / `id#n`. Decision states, and **paper states
  too**, are then keyed per decision for every decision that has an id
  (#493). The kept file's baseline stores keys as opaque strings
  [read: session-integrity.md, `baseline_data`], so its codec needs no
  change.
- `pair_with_file` gets a **first pass**: an exact join of our
  decisions and the file's on `decision_id`, including the renumbering
  rule above. Only decisions left unpaired (those without ids: old
  kept files, files an old version wrote) go through the existing
  passes. Those passes retire once every file carries ids. This
  removes #489 for decisions with ids.

  Note (2026-12-06, after the review of the phase 2 code): ids that
  the loader re-derives for a file an old version wrote are not the
  stored ids in general, so they must not be joined. A re-derived id
  equals the stored one only when no paper under its key was renamed:
  after a rename the decision derives another id, and a namesake added
  under the renamed paper's old key derives the id the renamed
  decision had. Joined on that id, the save crashed (two papers that
  cannot be merged) or gave a verdict to the wrong decision. The join
  therefore runs only when both sides' ids are stored ones (the file
  is format 2 or later, and our session was read from or saved to
  such a file); otherwise every decision goes through the existing
  passes, and a decision paired there keeps the id of the side whose
  ids were stored. The claim in section 6 (phase 2 tests) that a
  downgrade save followed by a phase 2 load re-derives the same ids
  holds only for decisions without such renames and namesakes.

  Note (2026-12-06, after the second review of the phase 2 code):
  "both sides' ids are stored" is not enough either. After a format-1
  interlude the ids are issued again: a phase 2 process that reads the
  rewritten file derives them, and its save stores them in format 2.
  A process that read the file before the interlude holds the earlier
  issue. Both sides then say format 2, the join ran, and it paired that
  process's renamed work with the namesake that had derived the work's
  old id (the save crashed; found by the random runs, case 82). So a
  format-2 file also stores which issue of ids it holds,
  `decision_ids_issued`, and the join runs only between two sides with
  stored ids of one issue (`joins_by_identity`). A new session makes a
  random issue. A load that derives ids names the issue by a digest of
  the file's text, since derivation is a function of the file's
  content and name: two processes that read one format-1 file derive
  the same ids and the same issue, so they still join. A merge that
  takes the file's ids takes its issue. On a mismatch the save pairs
  by paper id, takes the file's ids and warns. An older version drops
  the key with the ids, and a format-2 file without it is read as
  format 1 (no such file exists outside tests: the key came with
  format 2). The token, not the format, is what makes the join hold.
  The kept file of a refused save holds its session's issue, and says
  format 1 for a session read in format 1.

  Note (2026-12-06, after the third review): a stored identity is a
  claim, and the join accepts it only where the papers agree: one DOI,
  a rename chain from the DOI of one to the other (either side's
  `renamed`, so a preprint renamed to its published version pairs),
  two renames from one paper id to papers whose years agree within
  `SAME_WORK_YEAR_SLACK` (two processes gave one paper two DOIs), or
  `plausibly_same_work`. One hash id, or a chain from one alone, is no
  agreement: it names namesakes too, which the year tells apart. A pair that fails is unpaired on
  both sides and falls back to the paper-id passes per decision (a
  debug line, no warning). Why at the point of use: after a format-1
  rewrite the file cannot recover the ids. The derivation numbers the
  copies of one paper id in file order, while the stored ids were
  numbered as the copies came, so a rewrite can swap two namesakes'
  ids (random seeds 35 and 88), and an ours-kept merge writes the
  swapped ids back under the shared issue. One meaning the ours-kept
  merge keeps: an identity follows a rename the file records to the
  rename's target, and our stale copy gets a free ordinal (cases s9,
  s2, s12: the other holder's save joined its renamed decision with
  our stale copy and failed for good). A first fix that wrote a new
  issue at that merge (never released) lost a newer verdict (seed 153:
  other holders were forced to pair by paper id); it was dropped. As
  backstops: two copies of different ids are filled as versions
  (`merge_version_of`, never `merge_with`); the merge's accounting of
  gone copies asks `plausibly_same_work` of the decision that answers
  for the entry (cases s1, s3, s10); `base_key_of` prefers a baseline
  key that is an identity the baseline holds (seed 89).
- `folded` and `renamed` stay and are still written. They are matching
  maps: step 1 of the append routes a result by `folded`, key to
  decision, and the retired decisions of old tombstones have no
  decision id. Writing them also means that a downgrade, which drops
  `retired_decisions`, keeps the tombstones. An old `folded` entry
  `old -> new` converts to `retired_decisions` as
  derive(S, old, 1) -> the decision holding `new`. That conversion is
  exact when one decision held the old key. On this data every
  `hash:` key has at most one decision. A fold of a fold is still
  followed, through `resolve_folded_id`.
- **Tombstones and "a save never folds a decision".** A retired
  decision is one whose id `retired_decisions` lists. For such a
  decision, I propose that a save drops our copy **when it is unchanged
  since our baseline** (state, links, histories), whether decided or
  not, uniting its links into the survivor as `apply_tombstones` does
  today. A copy we changed stays beside the survivor and is listed as
  conflicting. The principle holds, because nothing is folded by the
  save. The reconcile chose the surviving verdict, and it folds only an
  unscreened copy or two equal decisions [read:
  versions-copies-renames.md]. Take each order of saves the prose names:
  - *Reconcile, then a stale save* (#494): our copy equals what the
    reconcile saw, or is older than it. In either case it is unscreened
    or equal to the survivor, so dropping it loses nothing.
  - *We changed the copy after loading, then save after the reconcile*:
    kept beside and listed, as today.
  - *A stale save before the reconcile*: no tombstone exists yet. The
    reconcile loads afresh under the lock.
  - *A third process changes the copy between our load and the
    reconcile*: the reconcile folded that process's version, and ours
    is older, so dropping ours loses nothing.

  The failure cases the prose records came from a save *copying a
  verdict* between copy and target, and this rule copies none. The rule
  applies only to decisions with ids; renames keep today's rules. This
  argument should be checked by the phase 2 review with the existing
  subprocess race tests, in both save orders.

### 4.4 What becomes of namesakes

Today a namesake (same key, not plausibly the same work) is noted in
`same_id_copies` and never screened. There are 22 such entries here,
and an unknown number within the slack, which merge at deduplication.
Decision ids allow the direct fix: **a namesake becomes its own
decision**, under the same key with the next ordinal.

- The append's routing (steps 1, 3 and 7) changes from "one decision
  per key" to "the decisions under a key, chosen by
  `plausibly_same_work`", as `copy_unions` already chooses at load.
  A namesake that fits no decision under the key gets a new one.
- Notes under a `hash:` key are shared by namesakes. A note should
  carry the year of the paper it was written on (`PaperNote` holds a
  title, but no year [read: notes.nw]), and should be shown for a
  namesake only with a label naming the other year.
- `sessions add` refuses a namesake today (`SameIdWorkError`) [read:
  versions-copies-renames.md]. With ids it can accept it.
- Namesakes within the slack stay undetectable by any key: the data
  holds nothing that tells them apart. Whether author lists should
  count as evidence against a match (R3: they separate 37 of 105) is a
  matching question for phase 5. It is listed as an open question.

#### Settling a namesake, by a human or an agent (maintainer, 2026-12-06)

`plausibly_same_work` judges from the year and the DOIs only, so it
keeps apart two copies of one work whose providers give years more
than the slack of one apart, and it cannot see two works within the
slack. Its "different" is therefore a candidate, not a verdict.
Phase 4 lists every namesake for a verdict and lets either a person or
an agent give it:

- **List.** `sessions reconcile` lists the namesakes beside the copy
  pairs it lists today. A machine form (`--json`) gives each pair a
  pair id (a digest over the decision id and the two records' title,
  year, authors and DOI), both records in full (title, authors, year,
  venue, DOI, abstract, the providers that found each) and why they
  were kept apart (years N apart, DOIs differ).
- **Settle.** "Same work" joins the namesake into the decision, as
  reconcile's join does today; "different works" makes it a decision
  of its own (this needs phase 2's ids). Headless, in the shape of
  `sessions decide`: `--same PAIR` or `--different PAIR`, with
  `--source agent|human`, a required `--reason` and `--by NAME` for an
  agent, or a verdicts file (one line per pair) for many. A pair id
  that no longer matches the records is refused as stale, so an agent
  cannot settle a pair it did not read.
- **Refuse what a join would hide.** "Same work" on two sides with
  contradicting screening verdicts is refused (exit 2, naming both),
  and the pair is left for a person, since the join would otherwise
  keep one verdict silently.
- **Record.** Each settlement is stored in the session with its
  verdict, source, who, when, reason and the two records'
  fingerprints. A settled pair is not listed again unless its records
  change. `sessions show` and the report's audit name settlements by
  source. A later human settlement overrules an agent's, and the
  earlier one stays in the history.

### 4.5 Notes and the decision store: read every key, move nothing

Notes and the store are shared by all sessions, so they stay keyed by
matching keys. **No automatic move.** A lookup reads every key a
decision has had: its current key, the ids that lead to it through the
session's `renamed`/`folded`, its legacy hash (DOI papers, as today)
and its version-link DOIs. Writes go to the current key. This alone
removes #487 and #488, and it is phase 1 (section 5). It needs no
decision id.

### 4.6 Other designs considered

- **C1, freeze today's id at creation.** Migration would be trivial,
  but a frozen `hash:` id on a paper that now has a DOI, or a published
  DOI on an adopted preprint, would lie. `listed_paper_id` reads every
  non-`hash:` id as a DOI [read: llm_review.nw]. The derived-once `d:`
  form is the same idea in a form that cannot be mistaken for a key.
- **C2, a global works registry**: rejected (4.2).
- **C3, better matching first, without an identity**: the comma fix
  and normalisation would cut R1's splits from 77.8 % to 4.3 %, but
  they rename 13,436+ decisions at once. Do it after the identity
  exists (phase 5).

### 4.7 Issues

"Removed" means the cause cannot arise; "simpler" means a fix is still
needed but needs no id chasing. Seven of the fourteen are closed
already [ran: `gh issue view`].

| issue | state | under (A) | under the recommendation |
|---|---|---|---|
| #170 DOI-less and DOI copies apart | closed | worse if pairing also moved to the richer key; else unchanged | unchanged (matching) |
| #203 store lends a namesake's decision | closed | rarer | unchanged |
| #211 store restores a taken-over record | closed | rarer | unchanged |
| #443 note stranded after a rename | closed | more frequent | the lookup over every key covers it without its fix (phase 1) |
| #473 legacy fallback moves notes | closed | more frequent | moot: nothing moves (phase 1) |
| #477 classify decides one of two copies | closed | unchanged | moved, not removed: copies stay united at load (#492), and classify keeps grouping them |
| #482 reload drops a copy's abstract | closed | unchanged | moved, not removed: same reason |
| #483 classify overwrites a hand verdict | closed (#496) | unchanged | simpler: `decided_meanwhile` compares states per decision id, with no chains (phase 3) |
| #487 store record moved on read | open | more frequent | removed (phase 1) |
| #488 callers move held notes | open | more frequent | removed (phase 1) |
| #489 merge pairs copies by state | open | unchanged | removed for decisions with ids (phase 2) |
| #490 rq overwrites a hand verdict | open | unchanged | simpler: rq takes `save_llm_decisions`; with ids, by decision id (phase 3) |
| #493 one paper state per id | open | rarer | removed for decisions with ids (phase 2) |
| #494 stale save brings back a folded copy | open | unchanged | simpler: exact tombstones and the rule of 4.3, if its argument holds (phase 2) |

## 5. Phase 1, specified

Phase 1 stops every automatic move of notes and store records, makes
the lookups read every key, and adds a session format marker. It is
one PR and one release, and needs no decision ids.

### 5.1 Stop the moves

| place | today [read/grep] | phase 1 |
|---|---|---|
| `get_previous_decision` (notes.nw) | moves the record from the legacy hash to the DOI id on read; no caller outside tests | read-only: return the record re-keyed, write nothing (or delete it with its tests) |
| enrich's adoption (cli.nw, `if migrate_paper_id(get_paper_id(orig), get_paper_id(new))`) | moves notes and records | no call; `record_rename` stays, so the lookup finds the old key; the "Adopted preprint" line stays |
| append, step 4 (review.nw, homonym/surname-first repair) | `migrate_paper_id(old_id, paper_id)` | no call; `record_rename` stays |
| append, step 6 (review.nw, published entry takes the adoption's id) | `migrate_paper_id(...)` | no call; `record_rename` stays |
| TUI enrichment `finish()` (tui.nw) | `migrate_paper_id(...)` | no call; `record_rename` stays |
| `move_stranded_notes` (`sessions reconcile`) | moves or joins a note when no other session holds the old id | keep (explicit, checked); open question whether to keep it |

`migrate_paper_id` then has one caller, the checked one. Its
`moving_records` batches in enrich and the append go away, and so does
the warning that names notes "left for `sessions reconcile`".

### 5.2 Read every key

- A new function, `paper_keys(paper, session=None) -> list[str]`,
  returns in this order:
  1. `paper.id`;
  2. with a session, every id that leads to `paper.id` through its
     `renamed`/`folded` maps (the reverse of `current_paper_id`, with
     the same cycle guard);
  3. for a DOI paper, `legacy_hash_paper_id(title, authors)`;
  4. the DOIs of `preprint_versions`/`published_versions` as `doi:` ids.

  Duplicates are dropped.
- `get_note(paper, session=None)`, `has_note(paper, session=None)` and
  the cached form read the keys in that order and return the first
  note found, re-keyed as `_note_under` does today, writing nothing.
  When more than one key holds a note, the callers that show notes
  (`sessions show`, the TUI detail screen) say so and name the keys.
- `save_note(paper, text, session=None)` writes under `paper.id`. It
  records in `based_on` (an existing field) every other key's note it
  was made from, not only the legacy one.
- `delete_note` deletes `paper.id`'s note only, as since #473.
- Callers that have a session pass it: the TUI, `sessions show`'s
  markers and stranded-notes lines, and `apply_tombstones`'s note
  check (a copy whose note sits under a former key counts as noted).
  Callers without one (`notes show`, `prov import`/`export`) keep
  today's keys 1, 3 and 4.
- `store_record_of` (the store fallback when no session file exists)
  also reads the version-link DOIs. It has no session to supply
  renames.
- `stranded_notes` stays as a listing, now with nothing to strand
  automatically. `sessions show` keeps reporting notes under old ids,
  and `sessions reconcile` keeps joining them where no other session
  holds the id.

### 5.3 The format marker

- A new top-level key in session files: `"format": 1`. Phase 1 writes
  it on every save. A file without it counts as format 1.
  `SESSION_FORMAT = 1` is the highest format this version writes.
- When the save's re-read finds `format` greater than
  `SESSION_FORMAT`, the save is **refused**. It raises
  `SessionNotSaved` with the existing kept file
  (`<name>.json.unsaved-*`) and the message "<file> was written by a
  newer scholar (format N); this version cannot save it. Upgrade
  scholar; your changes are kept in <kept file>." The file is left
  byte for byte, and the exit status is 1.
- `create_review_session` (appends: `search -n`, `--review`, `rq`)
  checks before searching, and stops with the same one-line message.
  It does not search and then refuse.
- Read-only commands (`sessions show`, `export`, `list`, `check`, `llm
  status`) read a newer file with one WARNING per file. Unknown keys
  are already ignored by the loader.
- `sessions recover` into a target of a newer format is refused (it
  saves through `save_session`).
- An unreadable file (`SessionFileError`) is still replaced with a
  `.bak`, as today. Making that refusal too is a separate question
  (section 7).
- Which versions refuse what:
  - versions before phase 1 do not check. They load a newer file,
    drop the new keys on save, and write no `format`. This is the
    hazard that remains. The mitigation is to install phase 1
    everywhere (pipx and every checkout) before phase 2 ships.
  - phase 1 refuses to save over format ≥ 2.
  - phase 2 writes `"format": 2`. A phase 2 process whose baseline
    says format 2 but whose re-read finds no `format` key knows that an
    older version rewrote the file. It warns, re-derives the missing
    ids (same S, the stored K, n) and merges by the old passes.
- The notes file and the store change no format in any phase, so they
  get no marker.

### 5.4 Tests for phase 1

1. Enrich's adoption, the TUI's `finish()` and an append's step-4 and
   step-6 renames leave `paper_notes.json` and every store file byte
   for byte the same. Afterwards, `get_note(paper, session)` returns
   the note under the old key (#488's probe: sessions A and B both hold
   `hash:X` with a note; renaming in A leaves B's note under `hash:X`,
   still shown in both).
2. `get_previous_decision` leaves the store byte for byte the same
   (#487), or the function and its tests are gone.
3. A stale process writes a note under the old id after a hash-to-hash
   rename. `sessions show` and the TUI find it through the session's
   `renamed` (#443's case, now with no move).
4. A note under a version-link DOI is found for the adopted preprint.
5. `save_note` on a paper whose note lies under a former key writes
   `paper.id` with `based_on` naming that key, and `sessions reconcile`
   then joins them as it does now.
6. A file with `"format": 2`: the save is refused, the kept file is
   written, the target is byte for byte the same, and the exit status
   is 1. `search -n` stops before searching. `sessions show` works,
   with one warning. Recovering into it is refused.
7. A file without `format` saves and gains `"format": 1`. Version 1.29
   (pipx) still loads it, which is checked by hand, as the topic file
   did for `renamed`.
8. The documents: versions-copies-renames.md (notes under old ids,
   `migrate_paper_id`'s callers), session-integrity.md (the marker,
   notes locks) and the chapters' prose are updated in the same PR.

## 6. Recommendation and later phases

Adopt C4:

- a derived-once decision identity per decision, added to the merge as
  a first pass;
- `Paper.id` unchanged, as a matching key;
- `folded`/`renamed` kept and written as matching maps, with
  `retired_decisions` as the exact tombstone;
- notes and the store read by every key and never moved
  automatically;
- namesakes as decisions of their own.

Do not put more fields into the id.

1. **Phase 1** (now): section 5.
2. **Phase 2** (one release; was phases 2 and 3 in revision 1):
   `decision_id`, its derivation, `assign_decision_ids`, the loader
   reading the stored `paper_id`, `retired_decisions` with the
   conversion of old `folded`, `decision_keys` per decision id, the
   first pass in `pair_with_file` with the renumbering rule, paper
   states per decision, and the tombstone rule of 4.3. Port the
   subprocess race tests of #428, #431, #442, #489, #493 and #494, and
   add: two processes adding one paper give one decision; two
   concurrent namesakes keep both works and both verdicts; a downgrade
   save followed by a phase 2 load re-derives the same ids for
   unrenamed decisions (only when no namesake was added under a
   renamed paper's old key: see the note of 2026-12-06 in section 4.3).
3. **Phase 3** (later): consumers and CLI.
   - `decided_meanwhile` compares decision states per decision id
     before and after the merge, and follows `retired_decisions` one
     hop, instead of counting states per paper id along chains
     (`moves_of`, `paper_id_chain`).
   - `apply_llm_decisions` targets the decision ids of the copies shown.
   - `held_back_decisions` keeps its matching (`copy_unions`), without
     the chains.
   - #496's tests are behaviour tests, inputs and outcomes, and stay
     as they are.
   - rq goes through `save_llm_decisions` (#490).
   - Samples and snowball sources store decision ids.
   - Every `--paper-id`/`--ids`/`--verdicts-file`/`--sheet` reader
     accepts a decision id, a current key or a former key;
     `listed_paper_id` learns the `d:` prefix first.
   - `grep -l` and screen sheets write decision ids (batch ids change:
     they are digests over the rows' ids [read: cli.nw
     `screen_sheet_batches`]).
   - JSON outputs add `decision_id`.
4. **Phase 4**: namesakes as decisions (4.4).
5. **Phase 5**: matching. Fix the WoS comma names, normalise the key
   (R1: 77.8 % to 4.3 %), and decide on author lists and years as
   signals. Optionally import and retire the decision store.

Only phase 2 must ship as one release. Phases 3 to 5 can come one at
a time.

### Weakest points

- **The benefit is mostly lower maintenance, not data loss seen in
  the sessions.** Copies under one id (4), renames (9) and folds (44)
  are rare here, and the shared state is one note. Other users may
  have more; I have no data on them.
- **The tombstone rule of 4.3 relaxes a principle bought with lost
  decisions.** The argument for it is given, but only race tests in
  both orders can confirm it. If they fail, keep today's
  "unscreened only" rule for decisions with ids too. #494 then stays
  a listed conflict.
- **Pre-phase-1 versions cannot be stopped** from dropping the new
  keys. Phase 1's marker stops every later version, and the rest is
  procedure.
- **The renumbering rule is still a rule in the merge**, though it is
  local: only a never-saved decision of the saver is renumbered.
- **Namesakes within the slack stay unsolved.** Nothing in the
  records tells them apart.
- **None of this folds the 1,566 copy pairs** (18 of them with
  contradicting verdicts). That is matching, and needs reconcile runs
  and phase 5.
- **R2 and R3 are small** (380 groups, 105 collisions). OpenAlex, the
  largest provider of DOI-less decisions here, is missing from the raw
  records.

## 7. Open questions for the maintainer

1. Phase 4: should a namesake become its own decision, so that it is
   screened? Should notes under a `hash:` key record the year so that
   namesakes do not show each other's notes?
2. Phase 1: keep `sessions reconcile`'s checked join of notes under old
   keys, or stop all moving and only list them?
3. Should a session file that cannot be parsed still be replaced at
   save (kept as `.bak`, as today), or should that refuse too?
4. Phase 5: should author lists count as evidence *against* a match
   (they separate 37 of 105 DOI collisions within the slack, and split
   13.2 % of works described by two providers)?
5. Should the WoS comma-name defect (13,436 decisions) be filed now as
   its own issue, with its fix waiting for phase 2?
6. Retire the decision store after a one-time import for the 5 queries
   without a session?

## 8. Follow-up found while measuring

The WoS provider stores first authors as `Surname, Given`, and
`Paper.id` hashes the last word, which is the given name. This affects
13,436 `hash:` decisions (and 30,876 `doi:` decisions, where the
legacy hash is used for pairing and version deduplication). I checked
for an existing issue (`gh issue list --search`) and found none. It is
not filed: I report it to `main`.

## 9. Left out, and how to redo the measurements

Left out because I could not verify them:

- OpenAlex raw records;
- renames on filled fields (no history);
- other users' notes and stores;
- whether the append's step 7 (a DOI paper taking a previous decision
  under its legacy hash) records a rename. I did not trace it;
- the full bodies of `decided_meanwhile` and `held_back_decisions`,
  beyond their docstrings and opening lines;
- the review's code/prose/test split of #496 (380 / 510 / 1,033 lines
  [review]): I did not recount it, and revision 1's claim about it is
  withdrawn.

To redo the measurements:

- Stream each `review_sessions/*.json` with
  `ijson.items(f, "decisions.item")`, keeping `paper_id`, `status`,
  `provider`, `same_id_copies` and the paper's `title`, `authors`,
  `year`, `doi`, `venue` and version links. Read `folded` and
  `renamed` from the top level.
- For the raw records, unpickle each provider cache in its own process,
  with the tangled code on the path, and keep the distinct `Paper`
  records.
- Form the groups and keys with the imported rules.
- Only read; never call a function that saves.

## 10. The review's findings and what changed

1. **Renumbering hit the wrong copy**: the saver now renumbers its own
   never-saved decision (4.2).
2. **n was undefined, and the race example was wrong**: n is now the
   smallest ordinal free among held and retired ids. The example now
   follows the append (namesakes go to `same_id_copies`; concurrent
   namesakes collide at n = 1). What happens to namesakes: 4.4.
3. **Removals were overstated**: the table now says which issues are
   closed. #443, #473, #487 and #488 go with phase 1 alone. #477 and
   #482 are moved, not removed.
4. **Test (1) measured a cost (A) need not pay**: it is no longer used
   as an argument. The case now rests on R1 and R2 (raw records),
   migration, and renames, which are marked as unmeasured.
5. **"Nothing can enforce" was too strong**: corrected. Phase 1 adds the
   format marker, and the remaining hazard (versions before phase 1) is
   named.
6. **Shipping phases 2 to 5 together was unsupported**: only phase 2
   (the old 2 + 3) ships as one release.
7. **Phase 3 need not be a rewrite**: the id is now a first pass in
   `pair_with_file`, and the old passes stay for decisions without ids
   (4.3). `pair_with_file`, `SessionBaseline`, `apply_tombstones` and
   `create_review_session` were read.
8. **`folded` does matching**: `folded` and `renamed` are kept and
   written as matching maps. `retired_decisions` is added because the
   exact tombstone and n need it.
9. **The #483 cut is moot**: dropped. Phase 3 says how #496's code
   simplifies and why its tests stay.
10. **The tombstone rule reversed a recorded principle**: argued per
    save order in 4.3, with a fallback if the race tests disagree.
11. **Namesakes stayed unsolved**: 4.4 and phase 4. The 33 are called
    a lower bound, and R3 estimates the rest.
12. **The population at risk under (A) was not measured**: it is now
    measured. 6,143 multi-provider `hash:` decisions in the sessions;
    R2 on raw records; and the direction of the session proxy (it
    understated the cost).
13. **The routing branches and the places that create decisions were
    not read**: they are now read (section 1, 4.2).
14. **The #496 size claim was wrong**: withdrawn.
15. **No size of the surface was given**: about 744 lines by my grep
    (section 1).
16. **Several migration questions were open**: `folded`/`renamed`
    stay written during the transition; old-file ids derive from the
    stored `paper_id`; the session is mixed into the derivation.
    Nits: a key in two decisions' former ids is resolved by
    `current_paper_id`'s rule that a held id is its own, and an
    ambiguous selection selects every decision it names, as `decide`
    does for copies; a fold of a fold is followed (4.3).

## 11. The maintainer's decisions

On 2026-12-05 and 2026-12-06 the maintainer answered section 7:

1. **Namesakes** (question 1): yes, each is settled. Reconcile lists
   them for a verdict, an agent may settle them headless, and the
   pairs judged different become decisions of their own after
   phase 2 (4.4, "Settling a namesake").
2. **Reconcile's join of notes** (question 2): kept. Only the
   automatic moves stopped (phase 1, PR #503).
3. **An unparseable session file** (question 3): the save is refused,
   with a kept `.unsaved` file (phase 1, PR #503).
4. **The WoS comma names** (question 5): filed as #497, fixed after
   phase 2.

Questions 4 (author lists as evidence) and 6 (retiring the decision
store) stay open for phase 5.
