# What identifies a paper and a decision (#495): a design

Status: design only, no code changed. Written against `main` at
5f9137a (2026-12-05). The issue is #495, which lists #170, #203, #211,
#443, #473, #477, #482, #483, #487, #488, #489, #490, #493 and #494.

How each claim was checked is marked:

- **[read]**: read in the literate sources (`src/scholar/*.nw` at
  5f9137a) or in `doc/agents/*.md`, with the place named;
- **[ran]**: run, either against the code tangled from 5f9137a in this
  worktree or as read-only scripts over the real data (section 2);
- **[issue]**: taken from the issue text, which itself says whether it
  was found by a probe or by reading.

Things I could not check are left out, and each omission is named
where it matters (and listed in section 9).

## 1. The problem in one paragraph

Today one string, `Paper.id`, does two jobs. It is the **matching key**
("might these two records be the same work?") for search-time
deduplication, the paper registry, DOI-less/DOI copy pairing and the
lookups in the notes file and the decision store. It is also the
**identity of a decision** in a session: the save's merge pairs
decisions by it, the baseline keys states by it, tombstones and rename
records are maps between such ids, and every command that names a
paper takes one. A matching key has to change when the metadata
changes (enrich fills a DOI or an author), and it is shared by records
that only might be one work (copies, namesakes). An identity must
do neither. Each issue listed in #495 is a place where the two jobs
pulled apart, and each fix added rules to follow one id to another.

What the code does today:

- `Paper.id` is `doi:` plus the normalised DOI (lower-cased, trimmed,
  resolver prefix removed), else `hash:` plus the first 16 hex digits
  of SHA-256 over `title.lower().strip()` and the last word of the
  first author's name, lower-cased. It is a `cached_property`, and
  `__eq__`/`__hash__` use it [read: scholar.nw, `<<paper methods>>`
  around line 962]. `legacy_hash_paper_id` repeats the hash part
  for a title and author list [read: utils.nw line 331].
- The saved decision's `paper_id` is written as `get_paper_id(d.paper)`
  [read: review.nw `session_file_data`, line 20262], and the loader
  never reads it back: it builds the paper from the stored paper fields
  and takes their id [read: review.nw `read_session_file`, lines
  19560-19700, which reads the decision keys by name]. On the real data
  the stored `paper_id` equals the id recomputed from the stored paper
  for every one of 489,011 decisions [ran].
- `plausibly_same_work` refuses a title match when both records have
  DOIs that differ and are not version-linked, or both have years more
  than `SAME_WORK_YEAR_SLACK = 1` apart [read: scholar.nw lines
  3486-3530].
- `copy_unions` groups the copies of one id into one paper per work at
  load: any copy under a `doi:` id is the same work, under a `hash:` id
  `plausibly_same_work` decides, and a copy that fits two unions belongs
  to none [read: review.nw lines 19786-19900; ran on a three-copy
  example: years 2020, 2024 and none gave unions 0, 1 and none].
- Renames (`ReviewSession.renamed`, old id to new id) and fold
  tombstones (`ReviewSession.folded`) are session-level maps from id to
  id. `current_paper_id` follows `folded`, then `renamed`, with a cycle
  guard, and an id a decision still holds counts as its own current id
  [read: review.nw lines 16334-16380]. `repoint_paper_ids` rewrites
  the ids stored in snowball rounds, LLM samples and tier samples
  through those maps [read: review.nw line 16381].
- The save's merge pairs our decisions with the file's per paper id
  (`pair_with_file`), then pairs the file copy of an id renamed here
  (`pair_renamed_file_copies`), and only then applies tombstones
  [read: review.nw `merge_concurrent_changes`, line 21361]. The
  pairing rule within one id (state, then `found_by`, then provider,
  then order) and the baseline keys `id`, `id#2`, ... are described in
  versions-copies-renames.md [read]. I did not read the body of
  `pair_with_file` or `SessionBaseline`; what this document says about
  them comes from that topic file and from #489 and #493.
- The decision store (`search_decisions/<query hash>.json`) is keyed
  by paper id. It predates session files; the TUI no longer writes it,
  and `create_review_session` reads it only when no session file exists
  [read: notes.nw, section "Search Decisions Functions", around line
  1760]. `get_previous_decision` still moves a record from the legacy
  hash id to the DOI id, under the notes lock, when it reads one (#487)
  [read: notes.nw lines 1859-1903].
- `migrate_paper_id(old, new)` moves notes and decision-store records
  from one id to another [read: notes.nw line 2094]; its callers are
  enrich, the append and the TUI [read, via the subagent map below;
  #488 lists the same callers].

## 2. Measurements on the real data

### How they were taken

- Data: the 192 `*.json` files in
  `~/.local/share/scholar/review_sessions/` (2.6 GB; the other 256 files
  there are `.bak`, run copies and the like, and were not read), the 10
  files in `search_decisions/` and `paper_notes.json`.
- Read-only, one file at a time: the decisions were streamed with
  `ijson`; the small top-level keys (`folded`, `renamed`, samples,
  snowball rounds, known studies) were found by their two-space
  indentation in a read-only `mmap` and decoded alone. Five files are
  not indented that way; I loaded those five (all under 5 MB) whole and
  checked that none of them holds `folded` or `renamed` [ran]. Every
  file was read in full: no sampling. Nothing was written to the data
  directory, and no scholar code that saves was called.
- The current rules (`Paper.id`, `legacy_hash_paper_id`,
  `plausibly_same_work`, `copy_unions`, `is_preprint_paper`,
  `given_name_first`, `get_query_hash`) were not re-implemented: they
  were imported from the code tangled from 5f9137a in this worktree,
  with `SCHOLAR_CACHE_DIR`/`SCHOLAR_DATA_DIR` pointing to scratch.
- Only aggregates are given. The scripts were throw-away and were
  deleted with the scratch data; section 9 says how to redo them.

### The numbers [ran]

**Decisions and their ids.**

| | count |
|---|---:|
| decisions | 489,011 |
| under a `doi:` id | 428,506 (87.6 %) |
| under a `hash:` id | 60,505 (12.4 %) |
| decided (not pending), `doi:` / `hash:` | 147,725 / 23,815 |
| `hash:` decisions without a year | 1,060 |
| `hash:` decisions without an author | 2,396 |
| first provider of the `hash:` decisions | OpenAlex 29,261; WoS 11,945; Scopus 9,041; S2 7,721; IEEE 1,814; DBLP 620; others 103 |

**One id, several decisions in one session.**

| | count |
|---|---:|
| `hash:` ids with more than one decision | **0** |
| `doi:` ids with more than one decision | 4 (8 decisions; 3 of the 4 have identical metadata) |
| `hash:` ids holding more than one work (`copy_unions`) | 0 |
| namesakes noted beside a decision (`same_id_copies`) | 22 entries on 21 decisions |

So the copy and namesake machinery behind #477, #482, #489 and #493
deals, on this data, with 4 ids out of about 489,000. The 22 noted
namesakes are works that a search returned and that the session did not
take as decisions: they are listed by `sessions show` [read:
versions-copies-renames.md, "Known limitation"], but nobody screened
them.

**Renames and folds recorded.**

| | count |
|---|---:|
| `renamed` entries | 9, all `hash:` to `hash:`, in 4 sessions |
| `folded` entries | 44, all `hash:` to `doi:`, in 7 sessions |
| other stored ids: tier samples / LLM samples / snowball sources / known studies | 1,160 / 130 / 158 / 89 |

Renames from before #319 left no record [read:
versions-copies-renames.md], so 9 is a lower bound for renames.

**Copies of one work under two ids (the matching problem).** DOI-less
decisions whose id equals the legacy hash of a published DOI decision
in the same session, judged with `doi_copy_of`'s rule:

| | count |
|---|---:|
| DOI-less decisions with a hash match | 1,689 |
| exactly one plausible DOI copy (a pair) | 1,566 |
| more than one plausible DOI copy | 31 |
| hash match, but not plausibly the same work | 92 |
| pairs: both pending / one decided / both decided | 1,058 / 85 / 423 |
| pairs decided both, with different statuses | 18 |

These 1,566 pairs are screened twice or wait to be folded by
`sessions reconcile`; 18 have contradicting verdicts. Against 44 folds
recorded, this is the larger real-data problem, and it is a matching
problem: no identity scheme removes it.

**Would the richer hash split copies of one work?** Two tests, each
with records the data says are one work.

(1) The 1,566 DOI-less/DOI pairs above (one work by today's rule). A
key that differs between the two copies would no longer pair them:

| key | pairs split |
|---|---:|
| today: title + first surname | 0 (by construction) |
| **proposal: title + all surnames + year** | **699 (44.6 %)** |
| proposal, names and title normalised¹ | 676 (43.2 %) |
| title + all surnames, normalised, no year | 591 (37.7 %) |
| title + first surname + year, normalised | 138 (8.8 %) |

Why the proposal's key differs in those 699 pairs (a pair can have
several reasons): number of authors 460, a surname spelled differently
140, years one apart 98, a year missing on one side 39, the same names
in another order 19.

(2) One DOI seen in two or more sessions: 59,253 DOIs, of which 16,719
carry different titles, author lists or years in different sessions.
Here the DOI proves that the records are one work, so this measures how
often a title-and-author key would split a work if it had no DOI:

| key | DOIs split (of 59,253) |
|---|---:|
| today: title + first surname | 6,892 (11.6 %) |
| today's key, normalised¹ | 5,300 (8.9 %) |
| **proposal: title + all surnames + year** | **10,634 (17.9 %)** |
| proposal, normalised¹ | 9,394 (15.9 %) |
| title + all surnames, normalised, no year | 8,615 (14.5 %) |
| title + first surname + year, normalised | 6,355 (10.7 %) |
| title + year, normalised (no authors) | 2,032 (3.4 %) |

Reasons for the proposal's splits there: surname spelled differently
6,492, number of authors 2,828, title 1,853, year 1,501, order 43,
authors missing 29, year missing 17.

¹ Normalised: title case-folded, accents removed, punctuation runs
replaced by one space; surnames taken after `given_name_first`, with
accents and punctuation removed.

Caveat on test (2): a session stores a paper as deduplicated and
enriched by scholar, not each provider's raw record, and DOI works may
be better described than DOI-less ones. It is a proxy for DOI-less
works, not a measurement of them. I did not measure raw provider
records (the provider caches hold them, but `openalex.pkl` is 1.4 GB,
too large to load safely here), so that is left out.

**Namesakes the proposal would separate.**

| | count |
|---|---:|
| `hash:` ids holding 2+ works in one session | 0 |
| noted namesakes (`same_id_copies`), years more than 1 apart by definition | 22: a key with the year separates all 22 |
| `hash:` ids found in 2+ sessions | 6,040 |
| of which the records' years are more than 1 apart | 11: the proposal separates all 11 |
| of which the author lists differ | 132 (the data does not say how many are one work) |

**Shared state.**

| | count |
|---|---:|
| notes in `paper_notes.json` | 1 (under a `doi:` id) |
| decision-store files / records / under `hash:` ids | 10 / 2,099 / 107 |
| newest decision-store write | 2026-09-03 |
| store files whose query has no session file (the only case the store is read) | 5 files, 728 records |

On this installation, the cross-session state that the id-moving code
(#443, #473, #487, #488) protects is one note and 728 readable store
records. Other users of the public tool may have many notes; I have no
data on them.

### What the numbers say

1. The richer hash would separate 22 noted namesakes in sessions and 11
   across sessions, a total of 33 cases. It would split 699 of 1,566
   pairs of copies that today's rule joins. If DOI-less works behave
   like the DOI works of test (2), it would also split 17.9 % of works
   seen twice, against 11.6 % today. On this data it splits more works
   than it separates, by more than an order of magnitude.
2. The author list is what splits: the number of authors differs
   between providers more often than the year does. A key of title,
   first surname and year costs much less (8.8 % of the pairs, 10.7 %
   of DOIs) and still separates the 33 namesakes, since all of them
   differ by year. That variant is weighed in 4.1.
3. Within a session, copies and namesakes under one id are nearly
   absent (4 ids), and renames and folds are rare (9 and 44). The
   listed issues were found by probes and reviews, not by lost data
   (#477, #482, #483, #489, #493 and #494 each say "probe" or "found in
   review" [issue]). What they cost is review rounds and code: the open
   #483 branch adds 2,005 lines and removes 59 against `main` in five
   commits [ran: `git diff --stat`].

## 3. Two concepts, not one

Deduplication at search time and identity in a session are two
concepts, and the redesign starts by separating them:

- **Matching** answers "may these records be one work?" It is a
  judgement: a heuristic over DOIs, titles, names, years and version
  links. It must be allowed to improve, and to get a different answer
  once enrich fills a DOI. Search-time deduplication, DOI-less/DOI
  pairing, version-aware deduplication, the append's routing of a
  returned paper to an existing decision, and lookups in the notes file
  and decision store are all matching.
- **Identity** answers "which decision (or record) is this?" It is
  not a judgement. It is assigned once, never recomputed, and is the
  same in every process that loads the file. The merge's pairing,
  baselines, tombstones, samples and snowball sources, verdicts applied
  after a model call, and every round trip through a file the user
  keeps (screen sheets, `grep -l` lists) need identity.

Today `Paper.id` serves both, so every change to the matching key is a
change of identity that must be chased.

## 4. The designs compared

### 4.1 (A) A richer hash: title, all surnames, year

The id stays derived from the metadata. Only the hash part changes.

- **Namesakes**: separated where their years or author lists differ:
  the 33 cases measured above. Two works of one title, author list and
  year still collide (a talk given twice in one year).
- **Splits and renames**: every field in the hash is a field whose
  change renames a paper, and whose disagreement between providers
  splits one work. The data: 44.6 % of today's copy pairs split, and
  17.9 % of works seen twice (against 11.6 %). Enrich renames more: a
  filled year (1,060 `hash:` decisions have none) or a longer author
  list is a rename, besides a filled DOI.
- **Variant A′, title + first surname + year**: splits 8.8 % of the
  pairs and 10.7 % of works seen twice, and still separates the 33
  namesakes. It is the cheapest form of (A). It still renames on
  every filled year, and the year slack that `plausibly_same_work`
  allows on purpose (online-first against issue year [read: scholar.nw
  `sec:same-work-guard`]) cannot be expressed in an exact hash: 98 of
  the pairs are exactly one year apart.
- **Issues**: it removes none outright. It makes #203 and #211 (the
  store lending a namesake's decision) rarer. It makes #170 worse (more
  copies the pairing misses) and #443, #473, #487 and #488 (records
  under an old id) more frequent, because there are more renames. It
  leaves #477, #482 and #489 (copies under one DOI id) as they are, and
  #483, #490, #493 and #494 (the merge) too; #493 becomes rarer.
- **Migration**: every one of the 60,505 `hash:` decisions changes id
  at once, with each note and store record under one, and each stored
  sample, snowball source, rename and tombstone. Old and new versions
  would compute different ids for the same paper, so they cannot share
  files: each would read the other's decisions as unknown papers.
- **Users**: the shape of the id (`hash:` + 16 hex) stays, so every
  place that shows or takes one is unchanged in form, but every
  `hash:` id written in a sheet, a list or a `.bib` before the change
  stops matching.

Verdict on (A): it attacks the rarest symptom (namesakes: 33 cases)
and makes the most frequent one (renames, splits) worse. I recommend
against it, also in the A′ form, as a change of identity. A′ may still
be a useful *matching* signal once matching no longer renames anything
(phase 6 below).

### 4.2 (B) An identity assigned once

Each decision gets an identity when it is created, stored in the
session file and never recomputed. DOI and hash become matching keys
only. Two sub-choices: what the identity names, and how it is made.

**What it names: the decision, not the work.**

- A *work* identity shared across sessions needs a global registry
  that hands out work ids (a new shared file, locked, merged), and the
  first sighting of a work in a second session is still a matching
  problem. It moves the hard question without answering it.
- A *decision* identity needs nothing shared: it lives in the session
  file, which already has a lock, a merge and a recovery path. Within a
  session, after `sessions reconcile`, one decision is one work, so a
  decision id is a work id within a session.
- Across sessions (notes, the decision store) only matching can work,
  since the sessions found the paper independently. Section 4.4 says
  how those lookups change.

**How it is made: random, or derived once and then frozen.**

- *Random* (for example 10 base32 characters from `secrets`): unique,
  but two processes that add the same new paper at the same time (two
  `search -n` appends) make two ids, and the merge must then decide
  whether to unite them. That is matching again inside the merge.
- *Derived once*: computed at creation from the matching key the paper
  has then and the number of decisions this session already made from
  that key, for example `d:` + 10 base32 characters of
  SHA-256(`<Paper.id at creation>#<n>`), and then stored and never
  recomputed. Two processes adding the same paper compute the same id,
  so the merge pairs them with no rule. Old files migrate the same way
  (below), and every process computes the same ids for them. The one
  collision is two processes adding two *different* namesakes at once
  (both compute `#2`). The merge sees one decision id with two papers
  that `plausibly_same_work` keeps apart, neither in its baseline, and
  renumbers the file's copy to the next free `n`. That rule is local
  and rare: it needs a namesake and a race at once. On this data no
  session holds two works under one `hash:` id.

Derived-once is the better choice. The prefix must not be `doi:` or
`hash:`, and must not parse as a DOI: `listed_paper_id` reads anything
that does not start with `hash:` as a DOI [read: llm_review.nw line
10857], so a new prefix needs that reader changed first.

**What the session stores per decision** (all new keys, written only
when non-empty, except the id):

- `decision_id`: the identity.
- `former_ids`: the matching keys the decision had before (a filled
  DOI, an adoption, a homonym repair), oldest first. It replaces the
  session-level `renamed` map. A per-decision list cannot make cycles
  and cannot be shared by two works, which the id-to-id map can.
- `merged_into` at session level: retired decision id to surviving
  decision id, written by `sessions reconcile`. It replaces `folded`.
  Since decision ids are unique, a tombstone can never name a namesake.

**Concurrency.**

- Merge: our decisions and the file's are paired by `decision_id`, an
  exact join. The state, `found_by` and order heuristics of
  `pair_with_file`, and `pair_renamed_file_copies`, are no longer
  needed. The three-way rule (ours unchanged since the baseline, so
  take theirs) stays as it is.
- Baseline: decision states *and paper states* are keyed by
  `decision_id`. Today paper states are kept per paper id [read:
  versions-copies-renames.md, "Copies on reload"; #493]. The kept file
  of a refused save stores the baseline [read: session-integrity.md],
  so its format changes; it is read with the old format as fallback.
- Tombstones: a decision whose id the file lists in `merged_into` is
  dropped from the saving session when this process did not change it
  since its baseline, decided or not. A changed one is kept beside the
  survivor and listed, with a warning. This is the rule #494 asks for,
  and it can only be stated simply because the id names one decision.
- Two processes creating the same paper: same derived id, paired, no
  duplicate (above).
- Refused saves and `sessions recover`: unchanged in kind. The kept
  file holds the session with its decision ids and the baseline keyed by
  them. A kept file from before the change has no ids. Its decisions
  get derived ids on recover, as an old session file does, and its
  baseline is read in the old per-paper-id format. That means the old
  pairing code must stay for this one path, or a pre-change kept file
  must be refused with a message. I recommend refusing, since kept files
  are rare and never removed automatically, so the user can keep it and
  recover it with the old version.
- The registry: the paper registry shares one `Paper` per `Paper.id`
  across a process [read: session-integrity.md, end]. #482's cause was
  that copies under one id got one object at load. With decisions
  identified by their own id, a decision can own its paper, and the
  registry can stay a cache for matching (filling gaps across sessions
  in one process), never the source of identity.

**Migration.**

- Old session files: a decision without `decision_id` gets the derived
  id from its stored paper id and its occurrence number among that id's
  decisions in file order. Every process computes the same ids for the
  same file, so two new processes that load an old file at once agree.
  The ids are written by the first save. Old `renamed` entries become
  `former_ids` of the decision their chain ends at, and old `folded`
  entries become `merged_into` by the same rule. An entry whose chain
  ends at no decision is kept as it is, for the note lookup only.
- Old and new versions sharing files: the loader reads decision keys
  by name and ignores the rest [read: review.nw 19560-19700], and a
  save writes only the fields it knows. So an old version loads a new
  file and drops `decision_id`, `former_ids` and `merged_into` when it
  saves. versions-copies-renames.md records the same for `renamed`
  under the pipx build 1.29 [read]. A new version then re-derives the
  ids, which gives the same id for every decision whose matching key
  has not changed since creation. A decision renamed since gets a
  different id, so a new process still holding the old baseline sees
  one decision gone and one added. **Old and new versions must not
  write the same sessions.** The tool cannot enforce that, since an old
  version reads no format marker. On this machine it means one `pipx
  reinstall` and every checkout updated before the first new save.
- The decision store and notes: unchanged in format (keyed by matching
  key); see 4.4.
- Size: about 35 more bytes per decision for `"decision_id": "d:…"`,
  about 17 MB over the 2.6 GB of sessions (my arithmetic from the
  decision count, not measured).

**Users** (the places listed by a read-only sweep of cli.nw, tui.nw,
llm_review.nw, review.nw, notes.nw and enrich.nw, spot-checked by me
[read]):

- Today `sessions decide/relabel/reset/set-abstract/screen/chain
  --paper-id` and `enrich --paper-id` match `d.paper.id` exactly
  [read: cli.nw lines 21254-21280 for `decide`]; none follows `renamed`
  or `folded`. `llm classify --ids` follows folds, renames and version
  links (`listed_decisions`); `prov found-via` and `notes show` also
  take a substring.
- Proposed: every option that takes a paper id takes a decision id, a
  current matching key (`doi:…`, a bare DOI where accepted today,
  `hash:…`), or any former key of a decision (`former_ids`). It selects
  every decision the value names, as `decide` already does for copies,
  and refuses where today's copy rules refuse. A typed id then survives
  enrich and reconcile, which is what the round trips need.
- Shown: the text views keep showing the matching key (a DOI means
  something to a reader; a `d:` id does not), and add the decision id
  where two decisions share a key (copy lines). JSON outputs add
  `decision_id` beside `paper_id`. Screen sheets and `grep -l` write
  the decision id, since they are read back into the same session
  (`--verdicts-file`/`--sheet`, `llm classify --ids -`). The screen
  sheet's batch id is a digest over the rows' ids [read: cli.nw line
  18080], so batch ids of new sheets differ from old ones. Old sheets
  still import, through the former-key lookup.
- `bibtex+prov` writes `% ID:` and `prov import`/`prov export` read
  it back to find notes [read: cli.nw around 48829-48960]. Notes are
  shared across sessions, so this round trip keeps the matching key,
  not a decision id.
- Stability across sessions: the decision id is per session and must
  be documented as such. Derived ids of the same paper made from the
  same key will often coincide across sessions. Users and agents must
  not rely on that, since a decision made after a rename differs.

**Issues under (B):** see the table in 4.5.

### 4.3 (C) Other designs considered

- **C1, freeze today's id at creation** (the decision id is the
  `Paper.id` the paper had when the decision was made, with `#n` for a
  namesake, never recomputed). Migration is trivial (the id is the
  stored `paper_id`), and users keep the familiar form. Rejected
  because the frozen id lies once the paper changes: a `hash:` id on a
  paper that has a DOI, or the published `doi:` on a decision that has
  adopted the preprint. Code and agents would treat it as a matching
  key: `listed_paper_id` already reads any non-`hash:` id as a DOI.
  Derived-once (4.2) is the same idea with an opaque form that cannot
  be mistaken for a key.
- **C2, a global works registry** (one work id per work across all
  sessions, in a shared file). Rejected for 4.2's reasons: a new shared
  file with its own lock, merge and refusal, and the first sighting is
  still matching. On this machine the cross-session state is one note.
- **C3, better matching without new identity** (normalise titles and
  names in the hash; keep `Paper.id` as the identity). Normalising cuts
  the splits of works seen twice from 11.6 % to 8.9 %. But it renames
  every `hash:` decision whose title or first author normalises
  differently, at once, and fixes none of the listed issues. It is
  worth doing only after identity no longer depends on the key
  (phase 6).
- **C4, the hybrid I recommend**: (B) for identity inside a session
  (derived-once decision ids, `former_ids`, `merged_into`), matching
  keys for everything across sessions, and a rule that **nothing is
  ever moved from one key to another in the shared files** (4.4).

### 4.4 Cross-session state under C4: notes and the decision store

Notes and the decision store are shared by every session, so they stay
keyed by matching keys, and the moving stops:

- **Read** a decision's note or store record by every key it has had:
  its current key, its `former_ids`, the legacy hash of its title and
  first author, and its version-link DOIs. Where several keys hold
  notes, show them all, each labelled with its key. Today `get_note`
  already does this for one fallback, read-only since #473 [read:
  versions-copies-renames.md, "The lookup is read-only"].
- **Write** under the current key. Keep `based_on` (the version of an
  old-key note a new note was made from) as today [read: same place].
- **Never move** on read, rename, adoption or fold. This removes what
  #473, #487 and #488 are about (moving a record another session still
  holds) and the stranding of #443 (a note under an old key is found
  through `former_ids`). `migrate_paper_id`, `move_stranded_notes`,
  `ids_held_elsewhere` and the `SHARED` outcome are then not needed for
  correctness. Joining two notes of one work into one stays available
  as a user command.
- The decision store is read only when a query has no session file
  [read], which on this machine is 5 files and 728 records. Make
  `get_previous_decision` read-only (#487). Later, offer a one-time
  import of a store file into a new session and retire the store.

### 4.5 Which issues each design removes

"Removes" means the cause cannot arise. "Simpler" means a fix is still
needed but needs no id chasing. "Leaves" means the design does not
touch it.

| issue | what it was | (A) richer hash | (B)/C4 decision ids |
|---|---|---|---|
| #170 | DOI-less and DOI copies stay apart | worse (more splits) | leaves (matching) |
| #203 | store lends a namesake's decision | rarer | leaves (matching, already guarded) |
| #211 | store restores a record a DOI paper took over | rarer | simpler (no takeover moves; store read-only) |
| #443 | note stranded after a hash-to-hash rename | more frequent | removes (former-key lookup) |
| #473 | legacy fallback moves another session's note | more frequent | removes (nothing moves) |
| #477 | classify decides one of two copies | leaves | removes (verdicts per decision id) |
| #482 | reload drops a copy's abstract | leaves | removes (a decision owns its paper) |
| #483 | classify overwrites a hand verdict | leaves | simpler (apply to ids still pending on disk, under the lock) |
| #487 | store record moved on read | more frequent | removes (nothing moves) |
| #488 | migrate_paper_id's callers move held notes | more frequent | removes (nothing moves) |
| #489 | merge pairs copies by state | leaves | removes (pairing by decision id) |
| #490 | rq overwrites a hand verdict | leaves | simpler (same path as #483) |
| #493 | baseline keeps one paper state per id | rarer | removes (baseline per decision id) |
| #494 | stale save brings back a folded copy | leaves | removes the ambiguity; the rule is "tombstone wins over an unchanged decision" |

## 5. Recommendation

Adopt **C4**:

- a derived-once decision identity per decision (`decision_id`, an
  opaque `d:` form), stored in the session file and never recomputed;
- `former_ids` per decision in place of the session-level `renamed`
  map, and `merged_into` (decision id to decision id) in place of
  `folded`;
- `Paper.id` kept exactly as it is, but used only as a matching key;
- notes and the decision store keyed by matching keys, read by every
  key a decision has had, and never moved.

Do not put more fields into the hash as a change of identity.

### Phases, each a pull request

1. **Freeze the moving.** `get_previous_decision` read-only (#487);
   `migrate_paper_id`'s direct callers stop moving notes and records
   that another session may hold (#488): leave the old record, as
   reconcile does. Small, and independent of the rest. Removes the data
   hazard now.
2. **Carry decision ids.** The field, its derivation at creation and
   for old files, `former_ids`, `merged_into` (with the conversion of
   `renamed`/`folded`), serialisation, and refusal of a kept file from
   before the change. No behaviour change otherwise. Tests: two
   processes that derive ids for one old file agree; an append of one
   paper in two processes gives one id; two concurrent namesakes get
   two ids; an old-version save followed by a new load keeps the ids
   of unrenamed decisions.
3. **Merge by decision id.** `pair_with_file` joins on the id; the
   baseline (decision and paper states) is keyed by it; tombstones by
   `merged_into`; `pair_renamed_file_copies`, `renamed_copy_pairs`,
   `folded_copy_targets` and the fold-then-rename chain retire. Keep
   the subprocess race tests that exist and port their scenarios
   (#428, #431, #442, #489, #493, #494). This is the riskiest phase: it
   rewrites the code every save runs.
4. **In-session consumers.** `llm classify` and `rq` apply verdicts
   per decision id under the session lock, to decisions still pending
   on disk (#477, #483, #490). Samples, tier samples and snowball
   sources store decision ids (`repoint_paper_ids` retires). Each
   decision owns its paper at load (#482).
5. **CLI.** Every `--paper-id`, `--ids`, `--verdicts-file`, `--sheet`
   and `--abstracts-file` reader accepts decision ids, current keys and
   former keys (`listed_paper_id` first). `grep -l` and screen sheets
   write decision ids. JSON outputs add `decision_id`. Topic files and
   the tutorial are updated.
6. **Matching, freely.** Once nothing is renamed by a key change,
   improve the key (normalised titles and names: 8.9 % against 11.6 %
   splits of works seen twice) and consider title + first surname +
   year as an extra signal for namesakes. Optionally import and retire
   the decision store.

Phases 2 to 5 must ship in one release, or behind one switch: a
version that carries ids but still merges by paper id would write ids
that the next version trusts without having kept them right. Phase 1
and phase 6 stand alone.

### The open #483 branch meanwhile

The branch `fix-483-classify-concurrent-verdict` has five commits and
2,005 added lines against `main` [ran], most of it the id chasing that
phase 4 replaces. I recommend not merging it as it is. Instead:

- If the race must be closed before the redesign, land a conservative
  cut of it. Under the session lock, re-read the file and apply a
  verdict only to a decision whose paper id and baseline key are
  unchanged and that is still pending on disk. Hold back, and count in
  the output, anything renamed, folded or split since: no chain
  following. On this data renames (9) and folds (44) are rare, so the
  hold-back seldom triggers. `rq` (#490) takes the same path.
- Keep the branch's race scenarios as tests to port into phase 4.

## 6. The weakest points of the recommendation

- **The benefit is mostly maintenance, not observed data loss.** On
  this machine, copies under one id (4), renames (9) and folds (44) are
  rare, and the shared state is one note and 728 readable store
  records. The case for C4 is the cost of review rounds and code in
  this area (the #483 branch alone adds 2,005 lines), and the hazards
  reviewers proved with probes. It is not damage seen in the sessions.
  Other users may have many notes; I have no data on them.
- **Phase 3 rewrites the most delicate code in the project**, the
  save's merge, with years of edge cases encoded in it. A bug there
  loses verdicts. The existing subprocess race tests are the guard, and
  they were written for the old keys.
- **Old and new versions cannot safely write the same sessions**, and
  nothing in an old version can be made to notice. The mitigation is
  procedural (reinstall everywhere first).
- **The derived-once id has one race left**: two concurrent namesakes
  under one key. It is rare, but it needs a renumbering rule in the
  merge, which is the kind of rule this redesign tries to remove.
- **It does nothing for the larger real-data problem.** 1,566
  DOI-less/DOI pairs sit unfolded (18 with contradicting verdicts), and
  2,995 DOI-less records share a work key with a DOI record while only
  403 pair (that last figure is from versions-copies-renames.md, not
  re-measured here). That is matching, and it needs its own work:
  phase 6, or running `sessions reconcile`.
- **The measurement of splits is a proxy.** Session metadata is
  already deduplicated and enriched, and DOI works stand in for
  DOI-less ones. Raw provider records were not measured.
- **Users see a second kind of id.** It is shown only where needed,
  but documents, agents and habits that assume "the paper id is the
  DOI" must learn that in-session tools write `d:` ids.

## 7. Open questions for the maintainer

1. Does an occasional unscreened namesake (22 noted here) matter enough
   to want title + first surname + year as an extra matching signal
   (phase 6)? It would not be the identity.
2. Is it acceptable that screen sheets and `grep -l` write `d:` ids
   instead of DOIs? The alternative keeps writing keys and resolves
   them through `former_ids` on the way back in. That works across
   renames, but not between two copies under one key.
3. Should a kept file from before the change be refused (my proposal),
   or should the old pairing be kept for that one path?
4. Phase 1 alone (stop moving records) removes the shared-state
   hazards cheaply. Should it go first, whatever is decided on the
   rest?
5. Retire the decision store, after a one-time import for the queries
   that have no session (5 files here)?
6. #483: land the conservative cut now, or wait for phase 4?

## 8. Places read

- doc/agents: versions-copies-renames.md and session-integrity.md in
  full; the identity parts of the others only through those two and
  the issue texts. I did not read search-records.md, review-sessions.md,
  llm-screening.md, session-corrections.md, enrichment.md and
  exports-latex.md in full; where this document relies on them, it says
  so.
- scholar.nw: `Paper.id`, DOI normalisation, `plausibly_same_work`,
  `different_dois`, `SAME_WORK_YEAR_SLACK` and its prose,
  `doi_copy_index`, `doi_copy_of`, `foldable_copy`,
  `link_doi_less_copies`.
- utils.nw: `legacy_hash_paper_id`, `given_name_first`.
- review.nw: `ReviewDecision`, `ReviewSession`, `session_file_data`,
  `read_session_file` (decision part), `copy_unions`, `may_be_copies`,
  `resolve_folded_id`, `current_paper_id`, `settle_rename_cycles`,
  `record_rename`, `repoint_paper_ids`, `apply_tombstones` (docstring),
  `merge_concurrent_changes` (decision part).
- notes.nw: `ReviewDecisionRecord`, `SearchDecisions`,
  `get_paper_id`, the search-decisions functions,
  `get_previous_decision`, the list of note functions.
- llm_review.nw: `listed_paper_id`, `read_paper_ids`.
- cli.nw: `sessions decide`'s selection (21254-21280),
  `screen_sheet_batches` (18080). The other id surfaces in cli.nw,
  tui.nw, enrich.nw and agreement.nw come from a read-only sweep by a
  subagent, which I spot-checked at these three places.

## 9. Left out, and how to redo the measurements

Left out because I could not verify them here: raw provider records
for one DOI (the caches are too large to load safely on this machine);
how often enrich would rename under (A) in practice (no history of
filled fields is kept); notes and stores of other users; the bodies of
`pair_with_file` and `SessionBaseline`; timing of any of the proposed
phases.

To redo the measurements: stream each `review_sessions/*.json` (for
example with `ijson.items(f, "decisions.item")`), keep `paper_id`,
`status`, `provider`, `same_id_copies` and the paper's `title`,
`authors`, `year`, `doi`, `venue` and version links, and read `folded`
and `renamed` from the top level. Then call `copy_unions`,
`plausibly_same_work`, `legacy_hash_paper_id` and `given_name_first`
from the tangled code to form the groups and keys. Only read; never
call a function that saves.
