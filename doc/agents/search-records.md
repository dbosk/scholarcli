# Papers, search results and search records

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Data Models

**Paper** (`scholar.py:14-39`):
- `title`, `authors`, `year`, `doi`, `abstract`, `venue`, `url`, `source`
- `affiliations`: institution names (Scopus COMPLETE view, OpenAlex). Merges
  like `authors` (kept, else filled), **not** unioned like `keywords`: two
  providers' lists are two spellings of one fact. Names only, no countries.
- `venue` is always `str | None`: `__post_init__` joins a list/tuple
  (DBLP proceedings) with `"; "` via `normalize_venue`, which also
  repairs sessions stored with a list on load. Consumers need no guard.
- `doi` is always `str | None` (#869): `string_doi`, called by
  `__post_init__` and by `__setstate__` (a paper unpickled from a cache),
  makes anything else None with a debug line, so no converter checks the
  type. A string that fails `DOI_PATTERN` is KEPT: 92 stored decisions
  (December 2026) have such a DOI, and their ids are made of it.

**ReviewDecision identity** (#495 phase 2, review.nw
`sec:decision-ids`): `decision_id` (`"d:"` + 12 lowercase base32
letters), stored per decision in session files of format 2, never
recomputed, unchanged by renames and folds of other decisions;
`ReviewSession.retired_decisions` maps the identities of decisions
folded or dropped into others to their survivors and keeps them from
being given again. The paper id (`Paper.id`) remains the matching key
(append routing, deduplication, copies, notes, `found_by` consumers);
JSON outputs and CLI readers do not show identities yet (phase 3).
Details: `session-integrity.md` (merge, format) and
`versions-copies-renames.md` (retirements).

**SearchResult** (`scholar.py:42-67`):
- `query`, `provider`, `timestamp`, `papers`, `filters`, `limit`
- `error` (`None` = provider answered; else the reason it failed) and
  `retries` (repeats before the answer was accepted). `merge` prefixes
  each error with its provider and sums retries. Never show a failed
  result as 0: format counts with `hits_label(hits, error, retries)`
  ("12", "failed (reason)", "25, incomplete (reason)"). The label of
  one search (a `SearchResult` or a `SearchRecord`) is
  `search_hits_label(search, details=True)` (#850, scholar.nw
  `sec:search-hits-label`): it reads every field itself (count,
  error, retries, ranked, total, cap; a merged result is never
  capped), and the log line, the table and its per-provider lines,
  `sessions show`, `sessions retry`'s re-run (`retry_outcome`, on the
  `-f json` answer as a `SimpleNamespace`) and the CSV's `# Results:`
  (`details=False`: count or failure only) all call it. Before #850
  the table's own `result_hits_label`, and `retry_outcome`, left out
  the retries.
- Session `SearchRecord`s store the same outcome (`hits`, `error`,
  `retries`; old records load as `hits=None`). A record's identity is
  `SearchRecord.key` = `(query, provider, filters_key(filters))` (#140):
  the same query with other filters (`--year`, `--in`, ...) is a record
  of its own, the limit is not part of the key. `filters_key`
  (`scholar.py`) is `SearchFilters(**stored).cache_key()` plus any
  unknown keys as sorted JSON; `""` for no filters. A failed re-run of
  the same key does not overwrite an earlier answered record. The audit
  caption counts each record as one query (two filter sets = two
  queries, on purpose). Legacy records (`SearchRecord.is_legacy`:
  `filters` and `limit` both `None`; written before #61, which stored
  both together, while every search since records a limit) have
  unknown filters: a re-run of their (query, provider) replaces them
  whatever its filters, their links move to the new key
  (`replaced_links` in `create_review_session`), and
  `merge_concurrent_changes` guards both directions: it does not re-add
  a legacy record from disk that this session replaced, and it drops
  this session's own legacy record when the file replaced it (the key is
  in `SessionBaseline.record_keys`, gone from the file, and the file has
  a record of that (query, provider)); links move to the successor.
  `OpenAlexSemanticProvider` sets `HONOURS_SEARCH_IN = False`. The report's provider table has a
  Filters column (`filter_flags`, `scholar.py`, shared with
  `_search_flags`) and appears also when two records share
  (query, provider), when the records have several queries, or when
  any record knows its outcome or dates (then with a Date column).
  The report's search parameters describe all records (#163, search
  part): `search_parameter_items` (Query/Queries, Providers from
  `searched_providers` incl. merged ones, Searched period from
  `search_period`), and the abstract's "The search covered ..." uses
  `searched_providers`, not `session.providers` (last append only).
  `searched_providers` lists only providers that answered at least one
  search; skipped / failed-outright ones go to "Not searched: ieee
  (skipped: …)" (`unsearched_providers`, `provider_failure`, which
  splits merged errors at their provider prefixes); a provider a merged
  record with papers names as failed is listed with "(failed or
  incomplete in a merged record)", as in the caption
  (`searched_providers_text`). Failed and skipped
  records have no `search_source_date` and stay out of the periods.
  Records from before outcomes were kept (`outcome_unknown`: `hits`
  None and no error; every search since records its hits) do not show
  that the provider answered (#188: DBLP served only its anti-bot page
  then). Such a provider counts as searched only if a decision's
  `provider` names it (`decision_provider_names`, each decision read
  through `decision_provider_evidence`, below);
  otherwise it is listed as "Outcome not recorded: dblp"
  (`unrecorded_providers`, in the items and the abstract), not as "Not
  searched", also when another of its searches failed. `record_rank`
  still ranks such a record as answered, but a re-run that failed
  outright (or was skipped) replaces it unless the session has
  evidence of an answer (`record_may_have_answered`, #190): a
  decision's `found_by` names its key (an old `(q, p, None)` link
  counts), or a decision's `provider` names its provider (as
  `decision_provider_names`, also for decisions with links: records
  without an outcome predate links, #128). Pre-#164 merged decisions
  name every merged provider, so without evidence they keep such
  records too; with sources only the providers the sources or
  single-provider links name (`decision_provider_evidence`, below). A failed record
  never counts as searched.
  Provider evidence (#191, review.nw `sec:provider-evidence`):
  pre-#164 merged searches wrote the merged string (`openalex, dblp`)
  on every paper, whichever returned it, and since #164 (and the #192
  repair) a multi-name string can also be honest, so
  `decision_provider_evidence(decision)`, when the paper has
  `sources`, keeps a name of `provider` only if a source or a
  single-provider `found_by` link (its provider splits into one name)
  names it; without sources nothing is ruled out, since links are
  younger than the merged strings and miss old runs (#190's argument)
  (case-insensitive; string, sources and links all split on
  `PROVIDER_SEPARATORS`, since the notes-module fallback stores a
  joined provider as a source). The string stands unchanged without
  sources, when the evidence names none of its providers
  (`s2` alone, `previous`), with one name (a merged search wrote two
  or more), and for names not in `PROVIDER_FULL_NAMES` (`snowball`).
  Two decisions sharing a paper id share one registry `Paper`, so the
  second is judged by the first's sources. Sources only
  confirm names, never add them (enrichment unions the enriching
  provider into `sources`; preprint adoption the candidate's); links
  add their provider at the end. Used by `decision_provider_names`
  (so also by #190's record replacement) and `collect_audit_rows` (so the caption's rows part); the stored
  `provider` is never rewritten, and displays (`sessions show`, TUI,
  CSV, JSON) show it as stored.
- One record per provider search (#164). `SearchResult.parts` /
  `found_in` (not compared): `merge` keeps the single-provider results
  it was made of and, per merged paper, the indices of the parts that
  returned it (`parts_returning`: same `Paper.id`, or the part's
  provider in `sources`; computed before enrichment, which keeps the
  order). `create_review_session` records one `SearchRecord` per part
  (`search_parts_of`, Mock-safe) and links each paper to its parts only
  (`paper_search_links`); the decision's `provider` names those
  providers. Pre-#164 merged records (provider `openalex, dblp`, query
  `q | q`) load unchanged: `SearchRecord.is_merged`,
  `search_outcome_label` ("merged record (providers …): outcome cannot
  be split"); the audit caption counts them as a query of each provider
  and marks each provider their error names (the merge prefixed each
  error with its provider; `merged_record_failures`) as "failed or
  incomplete for k of n queries, in a merged record"; providers named
  in a merged record without papers count as not searched for it.
  A merged record is superseded once per-provider records of the same
  query (positional `q1 | q2` ↔ providers) and filters exist for every
  provider it names (`merged_record_cover`; the covering record must
  have answered, not failed outright or been skipped, and have a limit
  at least the merged one's unless that is unknown);
  `supersede_merged_records`
  (end of `create_review_session` and of `merge_concurrent_changes`)
  drops it, drops its links where the paper links to a covering record,
  else links the paper to all covering records. Partly covered: kept.
- Totals and caps (#166). Providers set `last_total` (+
  `last_total_estimated`) from the field they already page on
  (OpenAlex `meta.count`, DBLP the COUNT in its SPARQL, WoS `total`/`RecordsFound`,
  IEEE `total_records`, HAL `numFound`, Scopus
  `opensearch:totalResults`, arXiv feed header; none with arXiv's
  client-side year filter unless it is 0; an absent field is `None`, not 0), reset
  next to `last_error`, and announce it there through
  `first_total_known` (#301, see Search Limit). `search_provider` reads them Mock-safely
  (`provider_total`) into `SearchResult.total`/`total_estimated`,
  stored on `SearchRecord`. `hits_label(..., total=, limit=,
  estimated=)` / `count_label`: "100 of 2,130 (capped at 100)" (capped
  when hits == limit and the total does not show nothing was left);
  plain counts read as before. CSV keeps `# Results: N` numeric and
  adds `# Total reported:` / `# Capped at limit:` / per-provider
  `# Search:` lines; JSON adds `total` and `searches`. Audit caption:
  "capped at the limit for k of n queries" (`search_was_capped`). A
  narrower re-run (same key, smaller limit, both answered) never
  replaces a wider record: the wider one is kept, nothing new is
  recorded, links already share the key (`search_width`: None/0 =
  all; legacy records never count as wider).
  `ReviewSession.add_search_record(record)` carries records over whole.
  All record rules are one sort key, `record_rank(r)` =
  `(answered, width, searched_at, hits, complete)` (legacy width,
  unknown dates and unknown hits rank lowest); `preferred_record(a, b)`
  keeps the higher, `a` on equal keys (a total preorder: no cycles, no
  order dependence). So a search's record is its latest answered run of
  the widest scope, with that run's own outcome (a newer partial run
  reads "incomplete"); the date beats hits because PRISMA asks when each
  source was last searched; older runs' links stay on the same key.
  `create_review_session` (new run first) and
  `merge_concurrent_changes` (own record first, for a shared key) both
  use it through `session_preferred_record(a, b, links,
  provider_names)`, which adds the one session-dependent rule (#190,
  above; from the previous session's decisions, resp. the merged
  decisions plus the file's provider names), so `record_rank` stays a
  key of one record.
  No exception for a smaller partial re-run (#396, review.nw
  `sec:short-rerun`): a guard that kept the stored record over a
  later, smaller, incomplete run was built and removed, since it dated
  the search to the older run (audit caption, `sessions show`), let a
  stale save roll the record back (A 10 incomplete day 1, B 3 complete
  day 2, C 5 incomplete day 3; a process loaded at A saves a decision
  change: the file read A again; `TestShortRerun::
  test_a_stale_save_does_not_roll_the_record_back`) and left a short
  re-run of a retired search retired. The linked count below answers
  the issue instead.
  `linked_paper_counts(session)` -> {record key: distinct papers
  linked}, one pass over the decisions; an old link (filters key None)
  counts for the one record of its query and provider, for none if
  several (as `prov found-via`). `search_outcome_label(record, linked)`
  appends "; N papers of this session are linked to this search" when
  `papers_linked_beyond(record, linked)` (more than `hits`; never for
  merged records or unknown counts), else is unchanged. Callers:
  `sessions show` (text; JSON `linked_papers` only then), `sessions
  retry` (its lines and its `--dry-run` list), the report's
  provider-specific table (`search_outcomes`).
  Not changed: `sessions known` (prints the record's label without
  the number) and the audit table (counts searches per provider,
  prints no search's hits).
- How a search was run (`via`, #450): `record_provider_label(record)`
  (review.nw `sec:report-via`), "s2 (via bulk)", names the provider in
  `sessions show`, `sessions known` and the report's table of searches; the
  audit caption counts the ways per database (`audit_via_notes`,
  exports-latex.md).
- Answers cut short without an error (#430, scholar.nw `sec:stopped-short`).
  `stopped_short(search)` (a `SearchResult` or `SearchRecord`) is the one
  place that decides: OpenAlex or a server pinned to it
  (`OPENALEX_PAGED_PROVIDERS`), no error, at most 10,000 papers where
  `min(limit, total)` is above 10,000, answered (fetch date for a cached
  answer; no date = old) no later than 2026-12-04, when #426 mended the
  paging. No slack: the old paging could bring no more. A count below the
  total alone says nothing, since copies are folded (measured 2026-12-27 on
  260 sessions: OpenAlex up to 1.2 %, DBLP up to 50 % and Scopus up to 18 %
  of small answers), so no other provider has a rule. It reads as
  "9,914 of 39,288, incomplete (scholar read at most 10,000 works of an
  answer then)" in `search_hits_label`; the audit caption counts it as
  incomplete, `sessions known` as `KNOWN_INCOMPLETE`, `record_then` says it,
  the CSV writes `# Missing:`, `sessions show -f json` gives
  `stopped_short`. Running one again: session-corrections.md.
- Search dates (#167). `SearchResult`/`SearchRecord` have `searched_at`
  (UTC ISO, the run; `utils.utc_now_iso`), `fetched_at` (when the
  service answered; for a cache hit the original fetch, `None` =
  unknown) and `from_cache`. Providers report them through
  `last_fetched_at`/`last_from_cache`, set by four helpers in
  `providers.py` (`start_answer`, `answer_from_cache`, `fetching_now`,
  `cache_answer`) at each `search()`'s reset, cache hit, fetch and
  store. The fetch time and total of a cached answer live in a side
  entry of the same cache dict, `cache[(FETCH_META_KEY, key)]`
  (`cache.fetch_meta` / `remember_fetch` / `is_fetch_meta_key`): one
  top-level entry per answer, assigned via `__setitem__`, so the
  `PersistentCache` marks it changed and the merge-on-save keeps other
  processes' facts; reading never marks the cache changed. Old entries
  keep loading and read as "fetch date unknown"; no CACHE_VERSION bump.
  `not_cached` (#453, both classes; since #921 also arXiv's reason for a
  zero its year filter made, which has no total): why a zero of a daily-quota
  provider was not cached (`network-cache-ratelimits.md`, Doubtful
  zeros). It also says which listed papers are missing (arXiv, #931):
  `hits_shortfall(search)`, which the CSV writes as `# Missing:` and the
  audit caption counts ("without some of the papers it lists for k of n
  queries"). For a zero that is so only when the year filter removed what
  was read of a list with a gap, told by `BEFORE_YEAR_FILTER` in the text
  (old records have it too). `answer_note(search)` is the shortfall or the
  other reason of a zero ("not cached: <quota>", or arXiv's "none of the N
  results read is from the years asked for"; CSV `# Note:`), and
  `search_hits_label` appends it, so every view of a search says it: never
  print a bare count beside the label. "No results found." is printed only
  for the label "0" when no part of a merged result has a note either.
  JSON: `not_cached` in `search` and its `searches`, as in
  `sessions show`, only when set. A merged result
  has the shortfalls of its parts, with the provider's name.
  `incomplete` (#934, both classes, stored and printed only when true): the
  search has an `error`, but every request was answered and the error is
  what the answer lacks (`last_incomplete` of a provider; only arXiv sets
  it). `failed_outright` (scholar.nw) is the one test for "failed": an
  error, no papers and not `incomplete`; never write `error and not hits`.
  A "0, incomplete" ranks between a failure and an answer (`record_rank`).
  A merged result is incomplete when a part is and no part failed outright.
  An older scholar drops the field at a save; then it reads "failed (...)".
  `search_dates_label` ("searched 2026-11-18, cached answer fetched
  2026-10-02") in `sessions show`; `search_source_date` feeds the audit
  caption's "Searched A to B." (+ "Search date not recorded for k of n
  searches.", en wording since #275; sv "Sökdatum saknas för ..."); `bibtex+prov`'s `DATE` is the fetch date of the parts
  that returned the paper, "unknown (cached answer, fetch date not
  recorded)" when the cache does not know, the timestamp's date only
  for results without any dates. The session's `timestamp` is
  unchanged.
- Retired searches (#275, review.nw `sec:retired-searches`).
  `SearchRecord.retired` = `{"at", "by", "note"}` or None (saved only
  when set, old files load None; `retire_record`, `retired_label` /
  `retirement_label` "retired 2026-11-20 by X: note",
  `current_records` / `retired_records`; the note's white space is
  collapsed, blank -> None). Not in `key`, not in `record_rank`.
  `SearchRecord.record_id`: first 7 hex digits (`RECORD_ID_LENGTH`) of
  SHA-256 of the key joined by `\x1f`; same across re-runs of the
  key, unlike the list position (each run's records go first);
  `records_with_id_prefix` (case-insensitive prefix). A re-run of the key (`create_review_session`) whose
  record wins replaces it unmarked (WARNING line "... running it again
  makes it current"); a kept retired record (failed/narrower re-run)
  keeps the mark (WARNING "... which stays retired"). A retired record
  never covers a current merged record (`merged_record_cover`); a
  current one covers a retired merged record. Concurrent merge
  (`sec:retired-in-merge`): `SessionBaseline.retired` (key -> mark
  copy); when both
  records of a key are the same run (`same_run`: searched_at,
  fetched_at, limit, hits, error), `merged_retirement` three-way (one
  side changed -> that side; both or no base -> ours), applied to the
  kept record via `replace`; different runs: the kept record's own
  mark. Reports count current records only: `searched_providers`,
  `unsearched_providers`, `unrecorded_providers`,
  `searched_providers_text`, `searched_queries`, `search_period`; the
  report adds a "Retired" item and the abstract the caption sentence
  (`audit_retired_count`); when every record is retired
  (`all_searches_retired`) the parameters are one item "Searches: all
  N searches of the session have been retired; see the table of
  searches" and the abstract "The N papers (...) were found through
  searches that have since been retired, in <full names>"
  (`retired_databases_text`, semantic left out); the provider table keeps every record,
  query cell "q (retired ...)" (`search_retirements`, `query_cell`),
  and is shown whenever any record is retired. Checked: the pipx 1.29
  build loads such a file and drops the mark on save; the searches
  then count as current again in every report. Both sides retiring one
  run with different notes: ours (the last save) wins.
- Groups of searches (#651, review.nw `sec:search-groups`,
  `sec:carry-groups`, `sec:groups-in-merge`). `SearchRecord.group`:
  one name or None (one group per search, argued there; a second split
  would need a second field). Name = `GROUP_NAME_PATTERN` (`\w[\w.-]*`,
  not starting `_`/`.`/`-`; `check_group_name` raises ValueError
  "...one word..."). Saved only when set (`"group"` key), loaded with
  `rec.get`; older Scholar drops it. Not in `key`, not in
  `record_rank`. Belongs to the search, not the run:
  `create_review_session(..., group=None)` gives this run's records the
  group; after the merge `<<carry the groups of the searches over>>`
  sets every key of this run to `group` if given, else the previous
  record's group, whichever record `preferred_record` kept (a
  narrower re-run with `--group` regroups the kept wider record); a
  replaced legacy record hands its group on; a legacy record kept over
  a FAILED run of this run's search takes this run's `--group`
  (`this_run` grows by `replaced_links`). Concurrent merge:
  `SessionBaseline.groups` (key -> group; in `BASELINE_FIELD_TYPES`,
  and in `BASELINE_FIELDS_ADDED_LATER` so older kept files load;
  `baseline_from_data` gives every `record_keys` key without an entry
  None, else recovering a file kept before groups took a search out of
  the group another process gave it),
  `merged_group` three-way, applied WHATEVER the runs (unlike the
  retirement mark's `same_run` condition). `search_groups(records)`:
  sorted groups of current records (retired ones do not count). Set by
  `search -n S --group G` (cli.nw `sec:search-group-option`; exit 2
  without `-n`, with `--review`, or a bad name, before searching) or
  `sessions group-search S GROUP|--clear --query Q [-p P]
  [--filters-like T] | --record ID...` (`sec:sessions-group-search`;
  selection by `records_of_query`, shared with retire-search, but a
  query run under several filter sets is grouped whole,
  `one_filter_set=False`, since its direction is one;
  `--dry-run`; copy `pre-group-search`; exit 2 usage, 1 no match).
  `sessions show`: " — group: G" after the dates; JSON `group` only
  when set. Used by the rest sample per group (screen-sheets-tiers.md).

- How a search came into the review (#914, review.nw
  `sec:added-searches`, `sec:mark-added`, `sec:added-in-merge`).
  `SearchRecord.added`: `{"at"}` with `by`, `via`, `why` (a model or an
  agent asked for it: its name or id, `scholar mcp` ..., its reason) and
  `decided`, `of` (how many of how many papers were judged, by a decision
  or a second screener, when it was added); None when there is nothing to
  say (a person's search from before the screening) and for old records.
  Saved only when set. Of the adding, not of a run: a re-run keeps the
  mark or its lack; a search that had failed outright is marked when it
  answers: `answered` (when), `decided` and `of` are then of that run, and
  who asked, why and `at` stay (`answered_mark`). A scholar older than
  2026-12-23 drops `added` when it saves the session, as it drops every key
  it does not know; the format (2) did not change, so nothing warns. Made in
  `create_review_session(added=)`, which counts the
  judged papers of the file (`judged_papers`) and takes a larger number in
  `added["decided"]` (a server's unsaved verdicts). Merge: the earlier
  mark stands, of one mark the answered form (`earlier_mark`). Told by `added_label`: `sessions show`
  (JSON `added`), the report's table of searches (`search_marks`) and its
  items, the abstract and the audit caption (`audit_added_sentence`, en and
  sv): "Searches added after the screening had begun: n of m."

## Search Limit (#301)

`scholar search` and `scholar rq` fetch everything unless `--limit` is
given (cli.nw `sec:no-limit-default`): the option is `Optional[int] =
None`; None and 0 both go to providers as `UNLIMITED_PROVIDER_LIMIT`
(`effective_limit = UNLIMITED_PROVIDER_LIMIT if not limit else
limit`), `-l N` limits. `DEFAULT_SEARCH_LIMIT` (1000) is gone; help
text `SEARCH_LIMIT_HELP` points to `scholar syntax`, whose table
"Searches without --limit (the default)" states the costs from the
code's constants: S2 always bulk (relevance only with `-l N`;
`S2_BULK_SAFETY_CAP`), `openalex-semantic` keeps 50 (lowered before
the search), IEEE `LIMITS.daily` 200 requests of `MAX_LIMIT` 200,
OpenAlex pages of 200 against the metered budget.
- **Reproduced commands always carry the limit**: `_search_flags`
  prints `--limit N` whenever the record knows it (`--limit 0` for the
  sentinel), legacy records (limit None) none. Changed output for
  existing sessions: records of limit 1000 (the old default) now show
  `--limit 1000` in `sessions show`, `prov found-via`, `bibtex+prov`
  FOUND-VIA and `retire-search` record lines (before: no flag).
- **Notice**: providers call `first_total_known(name, total,
  estimated)` (providers.nw `sec:first-total`) where they read the
  first page's total: OpenAlex (+ source-pinned), DBLP, WoS Starter and
  Expanded, IEEE, HAL, Scopus, arXiv (client, `_try_index == 0`), S2
  bulk (request without `token`, with `cap=S2_BULK_SAFETY_CAP` when
  unlimited). Not S2's relevance search (total known only at the end;
  an unlimited search never uses it) and never a cache hit. Restarts
  (arXiv after a page that was empty though its total was not)
  announce again. The listener `(name, total, estimated, cap)` lives
  in a `ContextVar`, installed by `listening_for_totals(listener)`
  (None = nothing); `search`/`rq` install `cli.large_total_notices()`
  (a fresh closure per command, remembering noticed providers: at most
  one notice per provider) only when `--limit` was not given. For a
  total >= `LARGE_RESULT_NOTICE` (10,000) it prints one unwrapped
  (`soft_wrap=True`) stderr line, `large_total_notice`:
  "<provider>: [about ]<total> results for this query; fetching all of
  them (give --limit N to take fewer)", or above a cap "...; fetching
  the first 100,000 (Semantic Scholar's safety cap; give --limit N to
  take fewer)" (`PROVIDER_FULL_NAMES`). `-l 0` gets none. Nothing is
  refused or cut. `--limit` has `min=0` on both commands (a negative
  limit is a usage error, exit 2).
- `scholar syntax`'s table reads `S2_BULK_SAFETY_CAP`,
  `OPENALEX_SEMANTIC_MAX_RESULTS`, IEEE's `LIMITS.daily`/`MAX_LIMIT`
  and `OPENALEX_PAGE_SIZE` (200, also the OpenAlex paging size).
- Tutorials keep `-l 5` on every practice search, and every search
  step's required pattern has the lookahead
  `scholar\s+search(?=.*\s(?:-l\s*|--limit[\s=]+)[1-9])\s+...` (accepts
  `-l5`, `--limit=5` and the limit first; tiered-search writes
  `(?:.|\\\n)*` for `.*`, so a continued line passes too), so a learner
  who drops it fails the step. `test_tutorial_searches_carry_a_limit` (any line running
  `scholar search`/`rq`, wherever on the line) and
  `test_tutorial_search_steps_require_the_limit` (each search pattern
  matches the step's command, and not without its limit) check them.
  pytorial matches regex patterns with `re.search` on the recorded
  transcript (no DOTALL, continuations not joined; bash's PS2 `> `
  after a line break), so commands are fed as typed
  (`tutorial_commands(text, typed=True)`) and
  `test_tutorial_patterns_match_commands_as_typed` checks every regex
  pattern of every lesson; a pattern spanning a continued command uses
  `(?:.|\\\n)*` instead of `.*` (a command shown over two lines).
  `TestShowPinnedOutput` pins a limit-1000 record's `--limit 1000`.

## Order of answers (#303)

A limited search keeps the head of a provider's list, so each answer
records its order (providers.nw `sec:answer-orders`, scholar.nw
`sec:search-result-order`): `ANSWER_ORDERS` = `relevance`, `date`,
`citations`, `unknown` (`None` = not recorded). Each provider class
declares `ANSWER_ORDER` (the order scholar *asks for*, or the
documented default when it asks none); `start_answer` copies it into
`last_order`, reset with `last_error`; S2 sets it per search
(`s2_order`: relevance search `relevance`, bulk with a limit
`citations`, bulk without `unknown`) and a refused S2 search records
None. Path as `via`: `provider_order` (Mock-safe, vocabulary only) in
`search_provider` → `SearchResult.order` (`deduplicate` keeps it;
`merge` gives `unknown` when either input has one, else None) →
`result_order(part)` in `create_review_session` → `SearchRecord.order`
(saved only when set, old files → None; not in the key nor in
`record_rank`, so a re-run in the new order replaces the old record of
the key as any newer run) → `sessions show` " — order: X" after the
outcome for every recorded order, relevance included (shown only for
non-relevance, an old record would look ranked), JSON `order` when
set.

| Provider | Order | Source (read 2026-11-23) |
|---|---|---|
| scopus | relevance: sends `sort=relevancy` on every page | Scopus Search API WADL (dev.elsevier.com/documentation/ScopusSearchAPI.wadl): `sort` options incl. `relevancy`; no default stated |
| wos (both tiers) | relevance: sends `sortField=RS+D` | Starter OpenAPI (developer.clarivate.com/apis/wos-starter/swagger): supported fields list "RS - Relevance", example RS+D "Relevance (Descending)"; Expanded (…/apis/wos/swagger): no field list, RS rests on its example ("Relevance": RS+D) and the separator text ("'+' or ' '"); no default stated |
| openalex, source-pinned, openalex-semantic | relevance (no `sort` sent) | help.openalex.org/api/searching/: "sorted by it (descending) by default" |
| s2 | per endpoint (providers.md, "Semantic Scholar: relevance vs bulk search") | swagger.json (#161) |
| arxiv | relevance (`sortBy=relevance&sortOrder=descending`) | info.arxiv.org/help/api/user-manual.html |
| hal | relevance (`HAL_SORT` "score desc,docid asc") | api.archives-ouvertes.fr/docs/search: "Par défaut, les résultats sont triés par pertinence" |
| ieee | unknown (no sort sent) | developer.ieee.org Sorting_and_Paging_Parameters: `sort_field` only article_number/article_title/publication_title, no default stated |
| dblp | date (`ORDER BY` year, newest first, then DBLP's key) | our own SPARQL (providers.md, "DBLP") |

Before #303 Scopus and WoS sent no sort and answered newest first
(issue's measurement on twelve cached queries: Scopus all lists, WoS
89 %). Both now key their cache by the order (`SCOPUS_ORDER_KEY`,
`WOS_ORDER_KEY` = `"sortField=RS+D"`, plain strings, no
`CACHE_VERSION` bump): old entries are unused, not deleted. So every
earlier Scopus/WoS cache entry is a miss: re-running an old session's
searches spends live quota on those two, and the #139 fallback to old
standard-view Scopus entries (off campus, inconclusive probe) no
longer finds them, so such a search fails. Right all the same: an old
entry's order is not the one now recorded, and a limited old entry
holds other records (the newest) than a relevance search returns.
Probes, DOI lookups (WoS: the tier functions take `sort_field`, only
`_search_uncached` passes it) and WoS's extended methods send no sort.
`search_provider` records no order for a search that failed outright
(error, no papers) or was skipped; an incomplete answer with papers
keeps it. Only DBLP records `date`.

## Title-and-Abstract Search (`--in`)

`scholar search/rq --in title-abstract` sets `SearchFilters.search_in`
(#135; values in `SEARCH_IN_CHOICES`, a Typer `Enum` in the CLI so a bad
value is a usage error). It is a filter: in `as_dict`/`cache_key` only
when set (old cache keys unchanged), in the session record's key, and
rendered back by `filter_flags` as `--in title-abstract`. A search
records the filters its provider *applied*
(`scholar.applied_filters(provider, query, filters)`, used by
`Search.execute` and rq): a provider's own `applied_filters(query,
filters)` method if it has one (Scopus), else `search_in` is kept only
when `HONOURS_SEARCH_IN is True` (OpenAlex and subclasses, WoS).
Provider cache keys still use the requested filters (an ignoring
provider caches an `--in` search separately; harmless).
`SearchResult.merge` keeps `search_in` when the inputs differ only in
it, since a merged record stands for the whole command. Per provider
(docs cited in `providers.nw`, section "Searching title and abstract
only"; `scholar syntax` has a "Default Search Fields" table):
- OpenAlex + source-pinned servers: scoped parameter
  `search.title_and_abstract=` instead of `search=` (which also matches
  full text). The filter form `title_and_abstract.search` is deprecated
  in OpenAlex's docs. `_base_query(query, filters)` is the seam;
  subclasses must pass `filters` on. Boolean queries work (checked live
  2026-11-18 via `meta.x_query.oql`). A query with a wildcard sends
  `search.title_and_abstract.exact` (#412, providers.md "OpenAlex: a
  wildcard goes to the exact search"). OpenAlex lacks abstracts for many
  works (its docs: >60% of 2022 works have one, ~45% pre-2000), so this
  is not the same search as in WoS/Scopus.
- Scopus: query wrapped as `TITLE-ABS-KEY(...)` unless it already has a
  field code (`SCOPUS_FIELD_CODE`, case-insensitive over the explicit
  `SCOPUS_FIELD_CODES` list from Elsevier's search tips, plus
  `PUBYEAR`/`REFPUBYEAR` with an operator); then it warns and does not
  record `search_in`. WoS: nothing to do
  (`TS=` = title, abstract, author keywords, Keywords Plus).
- S2, DBLP, IEEE, arXiv, HAL: `warn_search_in_ignored()` logs
  "`<name>: --in title-abstract not supported, ignoring`" and searches
  as usual.

What each provider searches without `--in`, in words, is
`DEFAULT_SEARCH_FIELDS` / `default_search_fields(name)` (providers.nw), read
by `scholar syntax` and by the answers to a model's tries (#953,
tool-groups.md "Where a try searches"). `stored_filters(dict)` (scholar.nw)
makes a `SearchFilters` of a record's dict. `run_search(filters=)` also takes
a dict by provider, for searches whose providers are asked differently.

**A query without words** (#956) is refused in `search_provider`, where
every search passes, the library's `Search.execute()` and `scholar.search()`
included (#975), and before that in `run_search`
(`QueryWithoutWords`, from `require_words`), before a provider is asked or
anything is saved. `query.has_words` (query.nw `sec:query-without-words`)
decides: no words are tokens of only blanks, punctuation, control/format
characters and ASCII symbols (`is_mark`: quotes, parentheses, `|`, `-`, a lone
`*`, U+200B), field codes, a known field name with nothing after its colon
(`QUERY_FIELD_NAMES`: the `field_codes` of the syntax tables' rows, such as
`abs:`, `title_t:` and the quoted `"All Metadata":`, and `title:`
`author:`) and upper-case AND/OR/NOT/ANDNOT; all else is sent (`*:*` by name,
a lone `and`, `SAME`, `PUBYEAR > 2019`, `Fairness:`, an emoji), since refusing
a query that means something is worse than sending one that does not. Exit 2
for `search`, `rq` (its question, before the model is paid; a model's query
without words counts as none, and the question's first line that has words, cut
to 200 characters, is used: `cli.first_line_with_words`) and `sessions check` (`cli.exit_on_query_without_words`); a `SearchRefused`
from `SearchDesk.checked_text` for the tools. An editor left empty in `rq`
stays exit 1. `sessions retry` names such an old record, does not run it and
points to `sessions retire-search`. DBLP's own check stays. Who calls
`search_provider` or `Search` by its bare name is pinned by
`TestWithoutWords.test_nobody_else_asks_a_provider`. `QueryWithoutWords` and
`require_words` live in `query.nw`.

`--exact` (`SearchFilters.exact`, #524) is a filter on the same terms:
`{"exact": True}` / `exact:1` only when set, `--exact` from
`filter_flags`, kept in a record only where `HONOURS_EXACT is True`
(OpenAlex and subclasses), warned about and dropped centrally in
`search_provider` for the rest (providers.md "OpenAlex: `--exact` and
`~N` proximity").

## Search Provenance (`prov found-via`)

Each `ReviewDecision` records the searches that returned its paper in
`found_by`: `(query, provider, filters key)` keys of the session's
`SearchRecord`s (merged `q | q` / `openalex, dblp` keys included), set in
`create_review_session` on every branch that resolves a result to a
decision, persisted as `found_by` in the session JSON
(`{"query", "provider", "filters"}`), and unioned from
disk by `merge_concurrent_changes` (#128). Old two-part links (no
`"filters"`) are resolved at load when exactly one record has that
query and provider; otherwise they stay `(q, p, None)` and are saved
back without `"filters"`. A resolved link supersedes the unresolved
links of its (q, p) (`without_superseded_links`, on record and on
load). `ReviewSession.search_record(q, p, key)`
matches the full key; with `key=None` it answers only a unique
(q, p). `prov found-via` prints one
command per resolved link via `search_record` and
`cli._search_command` (shared with `bibtex+prov`'s `_found_via`; undoes
the merge joins). JSON `link` is `recorded`, `inferred` (no links, but
the provider ran exactly one search in the session) or `missing` (no
command; printed under `Not reproducible:` with `candidate_queries`,
never with the `FOUND-VIA:` token; an ambiguous old link is `missing`
with the records of its query and provider as candidates). The
command carries no `via`: an OpenAlex record made before #412 by the
stemmed search for a query with a `*`/`?` re-runs as the exact search
(another count; providers.md "OpenAlex: a wildcard goes to the exact
search"). Old sessions get links when their
searches are re-run with `-n` (cache hits cost nothing). Never fall back
to `search_record_for(provider)`: with several queries on a provider it
returns the latest search, which is how #128 named wrong queries.

**Places (#302, review.nw `sec:review-found-by`, scholar.nw
`sec:answer-places`).** A link may be a `SearchLink`: a tuple subclass
equal to and hashing as its 3-tuple key, with `.rank` = the paper's
1-based place in that part's answer (`link_rank(link)`, None for a
plain tuple; not part of the identity). Saved as `"rank"` in the link
object only when set; `stored_rank` reads a whole number >= 1, else
None; old files load None (a pre-#302 Scholar reads only
query/provider/filters and drops `rank` on save: read from its
`_load_found_by_link`, not run). Source: `SearchResult.places`
(empty = list order) and `place_of(i)` (None for a merged result);
`deduplicate()` recomputes places (`answer_places`: first occurrence,
matched by id, title-author hash of a DOI paper with
`plausibly_same_work` for a DOI-less copy, version DOIs; a part known
only by `sources` -> None); `merge` sets `found_at` (places per
`found_in` entry, `places_in_parts`). `paper_search_links` returns
`SearchLink`s (recomputes places when `found_in`/`found_at` do not
fit). Every link site uses `record_link(link)` /
`record_search(q, p, k, rank)` (a held link keeps the smaller rank,
`smaller_rank`, so a place can predate the record now kept: the tier
asks whether the search ever ranked the paper high): the six append branches, folds (`reconcile_copies`,
`apply_tombstones`), the concurrent merge union. Repoints use
`united_links` (dedup, smaller rank): legacy replacement in
`create_review_session` and in the merge, `supersede_merged_records`;
a link moved to another record is a plain key, so no rank (a covering
record's link keeps a rank only if the paper already had one). Copies
(`list(prev.found_by)`) carry ranks. Snowball adds no links.
A retired search's command gets a shell comment on the same line
(`FOUND-VIA: scholar search ... # retired 2026-11-20: note`,
`_retired_comment`, whitespace collapsed), so it stays inside a
`prov import` block and is ignored when pasted to a shell; JSON adds
`retired` (absent for current searches). `bibtex+prov` only writes the
search just run, which is current, so it never carries the mark (#275).
`review.sessions_mentioning(fragment)` finds the sessions by a
case-insensitive byte search for the id in each file (every decision
stores `paper_id`; an arXiv DOI also matches its bare arXiv id) and
decodes only those; non-ASCII/`"`/`\` fragments decode every file.

**Works found outside the searches (#380, review.nw `sec:origins`,
cli.nw `sec:sessions-add`).** `ReviewDecision.origins`: list of dicts,
each `kind` + `at`; `kind: "hand"` adds `text` and `by` (only when
given; `hand_origin`). Readers never ask the kind: load keeps every dict
entry (non-dicts dropped), save writes `origins` only when non-empty,
`add_origin` dedups whole entries and sorts by `at`, the concurrent
merge unites, an append copies, both folds (`reconcile_copies`,
`apply_tombstones`) carry; a rename carries them (tested on the DBLP
homonym append). Not in
`decision_state`. Only printing knows kinds: `origin_description`
(`ORIGIN_DESCRIPTIONS[kind]`, else generic "found outside the searches,
as KIND (DATE): field: value; ..."; the tests' unknown kind is
`poster`). `chain` (`ORIGIN_CHAIN`, `chain_origin`, #377) stores its
source id as of then: printing resolves it (`current_paper_id`).
`add_found_work(session, paper, origin, provider=HAND_PROVIDER)`: a
work `find_session_work` finds (`matching_entries` over
`session_match_index`, DOI match preferred; an authorless paper also by
title alone; where only one of the two names an author the years must be
equal or one missing: versions-copies-renames.md, "Namesakes") only gets the
entry, and its DOI or year where the record has none (a first year is told);
else (also for a namesake, a DOI-less work with the title and first author
of a held one, which gets an id of its own by `with_own_id`; `sessions add`
then names the other: versions-copies-renames.md, "Namesakes") a
new pending decision with provider `hand` (a later search unites its
provider: `hand, openalex`). `NON_SEARCH_PROVIDERS` = {`hand`,
`snowball`}, `names_a_search(provider)`. Snowball's representation (provider
`snowball`, tags) is unchanged. `scholar sessions add S (--doi D |
--title T [--author A]... [--year Y] [--venue V] [--url U])
--found-via TEXT [--by NAME]`: usage errors exit 2 before loading
(`--doi` must match `pdf.DOI_PATTERN` after `Paper._normalize_doi`;
`--by` only as given, never a login, as in relabel/decide); with
`--doi` the session is asked first (held: no lookup), else
`work_by_doi` (searching.nw, #953) = `look_up_papers` without `pdf_url` (no Unpaywall, no
preprint adoption; its record and the abstract's origin are kept on the
new decision, #845; it also says whether the work was retracted, #954,
enrichment.md "Currency"), given values fill gaps; no title found = failed:
exit 1, or with `--title` the given values are stored and a yellow line
says so. An answer under another DOI is refused by `merge_with` inside
`enrich_paper`, so it counts as failed (stand-in provider test). No
pre-run copy (adding is not destructive; `.bak` as usual).
`prov found-via` appends one record per origin after the search
records (`link` "origin", `origin` in JSON), printed under `Not
reproducible:`; the "did not record which search" record (with its
candidate commands) still comes first when the provider names a search
(`names_a_search`), and is left out only for `hand`/`snowball` alone.
`bibtex+prov` (writes only the search just run) and `prov export`
(writes stored note blocks) carry no not-reproducible lines at all, so
nothing changed there. `sessions show`: "Added by hand: N" (papers)
only when N > 0; JSON per decision `origins` when non-empty.

**The records that an added work may be confused with (#1001).**
`lookalikes(decisions, paper)` (review.nw, after `add_found_work`): the
papers with the title and first author of the work, as they are read today
(`hash_as_read`) or by their letters alone (`copy_key`: `audit_work_key`, None
for a title without a letter; the key of `possible_copies` too, so what that
lists after the add is named at the add: a colon for a full stop, an accent,
DBLP's homonym number), unless both have a DOI, each with its sentence. A DOI on
one side, or another way of writing it (another `hash_as_read`), and years at
most one apart or missing: "A record has its title and
first author, and may be the same work: ID (year, venue)." Otherwise "A
record that is taken for another work ...": said so, and not that it is
another work, since a year may be wrong (#1004). Used where the asker is told
of an added work: `sessions add`, the answer of `add_work` (in the frame), the
person asked before the add (`WorkPlan.lines`) and told after it
(`AddedWork.words`), and the terminal's line (`added_search_line`). Not in
the news that other agents get of it (`searches_news`), nor for a chain or a
search, which add many works at once: `possible_copies` lists those of the
whole session.

The tool `add_work` (#953) goes through the same `work_by_doi` and
`save_work` (searching.nw `sec:save-work`). Its entry has `via` (`scholar
mcp` ...), which only a model's or an agent's has: `origin_description` says
"by agent-1 through scholar mcp", and `machine_added(decision)` (every hand
entry has a `via`) is counted apart in the report's sentence and the audit
caption (`hand_machines`, en and sv). A held work gets no entry from it,
unlike from the command.

**One path (#853).** `searching.Chain(session, records, direction,
providers=None, told=)` (searching.nw `sec:follow-citations`) follows
citations into a session for `sessions chain` and for the TUI's four actions;
nothing else may call `chain_answer` without a limit, `chained_works`,
`add_papers_from_snowball` or a provider's
`get_paper_citations`/`get_paper_references`
(`test_citations_are_followed_by_one_path`). `.ask()` asks and changes nothing
(any thread); `.add(min_sources)` changes the session (its own thread), does
not save, and returns the round or None (every answer failed, or no source
answered whole; `.outcomes` is empty for the second). Only sources that every
provider answered count (`.answered`), so a stopped run (`.stopped`; `add`
sets it, and need not wait for the thread) leaves a true round. After the stop
no request is sent, not even the next page: `ask` sets a guard
(`UntilStopped`, `ratelimit.guarded_requests`) that every limiter asks.
`.stop()` (both `add` and `more_than` call it) also leaves the thread its list
of answers and goes on with a copy, so what was counted is what is added.
`.more_than(n)` counts the works that `add` would add, on a deep copy of the
session (2 s for 11,000 records, made only when more than `n` distinct works
came: by DOI, without one by id, title, year and names, #1044). Source
ids are led through `current_paper_id` at `add`. The TUI's part (tui.nw
`sec:tui-follow`): `app.follow` -> `start_chain` (thread, `app.chain`,
progress in the title line) -> `settle_chain` -> `take_chain`; a question
before more than one source; the key pressed during a run asks whether to
stop; `end_chain` at a quit, its words printed by `end_review`. A run (ended
or stopped) with more than `MOST_ADDED_UNASKED` (200) new works adds none:
`app.chain_kept` holds it, a notice and the title line say so, and the next
press of a key asks (never the program by itself: a letter being typed would
answer). No drops them; a quit adds none and prints the `sessions chain`
command. When the save at the exit is refused, those words go with the
`SessionNotSaved` as a note (`add_note`), which `print_session_not_saved`
prints below the refusal. It never uses a list that `G` fetched, and looks
nothing up.
In a blind review (`sec:tui-follow-blind`, #1044) the list's keys leave out
every kept paper that `label_hider` hides, say how many decisions are hidden
(the status bar's number, never how many of them are kept), and name no paper
("1 paper"; `names_followed`, asked when the words are said). The line at the
exit gives no `sessions chain` command then, which would follow and name every
hidden keep, but the key to press again. Words alone could not do it:
the number of requests, the log and the works added tell a hidden keep too.
The paper screen's keys follow and name the paper that is on it.

**Following citations (`sessions chain`, #377, cli.nw
`sec:sessions-chain`, review.nw `sec:session-chain`, providers:
`providers.md` "Citation answers").** `scholar sessions chain S
--direction citations|references|both [--from kept | --paper-id ID...
| --doi D...] [-p s2|openalex|wos]... [--min-sources N] [--dry-run]`.
Sources: kept records (default) or named as `sessions decide` names
them (missing name: exit 1, nothing asked); without a DOI counted and
named "Not chained"; one per DOI; none with a DOI: exit 1. Usage errors
(exit 2 before loading): bad direction, `--from` not `kept`, `--from`
with names, `--min-sources` < 1, a `-p` that cannot follow citations
or is unavailable. Each source x provider x direction: `chain_answer`,
printed as it arrives (`hits_label` words). Every answer failed: exit 1,
file untouched. Else `chained_works` (each returned paper with the one
`origins` entry of its answer: `{"kind": "chain", "direction",
"source", "provider", "at"}`; no merging there) ->
`add_papers_from_snowball(..., origins, min_sources=, outcomes=)`, the
one path (`origins` is required since #1044; tests use `snowball` of
test_review.py). It first makes the returned
forms one (`returned_works`: pairs of forms by `WorkMatcher`, joined by
`joined_forms` in two steps, so never two works through a copy: forms
with a DOI among themselves and DOI-less copies among themselves, then
each copy group joins the ONE work it fits (a returned version group,
or a held record with a DOI, the session's matcher passed in; two held
records one work unless `different_dois`, factored out of
`plausibly_same_work` in scholar.nw); a copy group fitting two works ->
`ReturnedWork.fits_two`, set apart before any held lookup; the result
is independent of arrival order; paper =
`merged_form`, DOI wins, else `metadata_score`; `merge_with` for equal
ids, `merge_version_of` otherwise; entries unioned), so every count is
of merged works. `WorkMatcher` = `session_match_index` entries
(`add_to_match_index`) narrowed: same work only by DOI, version link,
or title+first author with authors on BOTH sides; the index's `title`
entries and, for an authorless work, any plausible same-title record
are "title alone". `find_session_work` is unchanged for `add_found_work`
and `sessions add`. Per work: held (any form, DOI preferred) ->
entries via `add_origin_once` (no second entry of same kind,
direction, source under `current_paper_id`, provider; first `at`
stays), status untouched (also below the rule); title alone with a
held record or another returned work, or `fits_two` -> `title_only`
(the name of the first reason, kept for saved rounds; it counts works
that could not be told from another record with certainty) (+ titles in
`title_only_titles`), neither annotated nor added; same id but another
work -> added as a namesake (rounds before December 2026: counted in
`same_id`, not added); new with fewer distinct sources (`ReturnedWork.sources`,
those of the other titles of its DOI included, #1027) than `min_sources`
-> `left_out` (no record); else pending, provider `snowball`, put into
the matcher at once, tags from the origins' directions
(`snowball_tags`). `SnowballRound` gains `outcomes` (dicts: source,
provider, direction, hits, error?, total?; `chain_outcome`,
`chain_outcome_label`), `works_returned` (None = a TUI round from before
January 2027, `.chained`), `already_held`, `left_out`, `same_id`, `title_only`,
`title_only_titles`, `min_sources`, `by_source_count` {"1","2","3+"}
(`works_returned` = held + added + left_out + same_id + title_only);
the command prints "N works could not be told from another record with
certainty (the same title without authors, or one copy without a DOI
that fits two works) and were left as they are:" and the titles; saved
only for a chained round
(`round_chain_fields`/`chain_fields_from`), so old rounds stay
byte-identical; direction may be `both`. `repoint_paper_ids` repoints
outcome sources too. `prov found-via`: a chain entry is `link`
"chain" with `command` `scholar sessions chain S --direction D
--paper-id SRC -p P` (`_chain_command`, SRC through `current_paper_id`,
no `--min-sources`), printed under `FOUND-VIA:` after the searches,
each command once (`chain_commands_given`).
Report and both synthesis tables: `snowball_direction_label` ("Both")
and `snowball_shortfalls` (a sentence per round with failed or
incomplete answers).

## Known studies (`sessions known`, #375)

`ReviewSession.known_studies`: `KnownStudy(doi, title, why, added_at,
added_by)` (review.nw `sec:known-studies`). Saved as `known_studies`
only when non-empty (no key otherwise; old files load `[]`; an older
Scholar drops the list on save). `key` = `doi:<normalised>`, else
`title:<known_title_key>` (`audit_work_key`'s letters-and-digits title).
Appends carry the list over (`<<carry the known studies over to the
append>>` in `create_review_session`); without it the merge would read
the gap as a removal. Concurrent saves merge three ways per key against
`SessionBaseline.known_studies` (key -> `state()`), `merged_known_studies`
(`sec:known-studies-merge`): one side as loaded yields to the other's
change or removal, both changed -> ours; no baseline -> union, ours
first. Kept files from before the field read with
`BASELINE_FIELDS_ADDED_LATER` (no known studies); other missing fields
are still refused.
Matching: a stored DOI via `known_entries` (the semantic check's
lookup, unchanged: `session_match_index`, identity + version links); a
stored title only on the WHOLE title by `known_title_key` (case and
punctuation ignored), never by substring (a stored "Password recovery"
matched other works); a DOI entry with no DOI record falls back to its
title the same way; both title paths guarded by `none_tells_apart`
(`known_study_decisions`). A title-only entry with no whole-title match
gets a hint, `known_title_near` (records whose key contains its key;
the report prints "Not matched; N records hold this text in their
titles:" and at most three), and counts as not in the session.
Substring matching is only for what the user types: `--add` by title
matches `known_title_key(typed) in known_title_key(record title)`, takes
the matched record's title, and its DOI when the matches name exactly
one; matches of different titles -> `AmbiguousKnownStudy` (exit 2).
`--add` is refused (exit 1, stored entry named, "To replace it: ...
--remove REF, then --add") when `known_study_held` finds a stored entry
with the same key or overlapping records (a study added by title while
absent, then by DOI; the "same normalised title" case is covered by the
overlap). `known_studies_named` for `--remove` (DOI key, title key,
else title part; several -> exit 2, none -> 1).
Report (`known_study_report`): cells = `current_records` (retired left
out). `known_cell_state(record, linked, unlinked)`, in this order:
returned (a record of the study links there, `linked_records`, links
resolved by `search_record(*link)`, old `(q, p, None)` links included);
skipped (failed outright, error starts "skipped:"); failed
(`failed_outright`); "not recorded" (`KNOWN_UNLINKED`: a decision names
the cell's provider via `decision_provider_evidence` but has no
`found_by` link of that provider, `unlinked_providers`: records from
the #128 window, outcomes stored but no links; counts as returned by a
search, "Returned by: a search of P, not recorded which"); incomplete
(error with hits: "Not in the part returned (incomplete)"); outcome
not recorded (`outcome_unknown`); capped (`search_was_capped`: "Not
among the N returned (capped at L)"); else not returned. Labels:
`known_cell_label`. Never "not returned" for a cell that may have
returned the study. Outcomes: returned / in the session (another route)
/ absent; last line `known_summary_line`: "K of N known studies were
returned by a search; M are in the session by another route; L are not
in the session." (study/studies by N; was when K or N is 1, else were,
#395: "0 of 1 known study was"; is/are by M and L). `--strict` exits 1 when M + L > 0. Per query (`KnownQueryRow`, one
row per stored query string, so an old merged `q1 | q2` record keeps
its own row): study numbers, "none of the known studies", or "failed
on every provider", plus the cells that cannot tell
(`cell_counts`: "(1 search failed, 1 incomplete; not recorded for study
2)"). JSON: per study `cells[].state` (the state constants) and
`title_text_in`; per query `cannot_tell`, `not_recorded`; summary
`not_in_session`. `sessions show` prints "Known studies: K of N
returned (scholar sessions known S)" and its JSON gets `known_studies`
(entries + `returned_by` record ids), both only when the session has
any (pinned outputs unchanged).

## Explaining a miss (`sessions explain-miss`, #378)

`scholar sessions explain-miss S (--doi D... | --known) [-p P]...
[--record ID]... [--max-requests N] [--dry-run] [-f table|json]` (cli.nw
`sec:sessions-explain-miss`). A DOI that two titles of the session have is one
work here, asked about once, and both titles are named (`MissedWork.other_titles`,
JSON `other_titles`, only then; #1027). Works: `--doi` (normalised; step 0 takes
the cell states of `known_study_row` (review.nw, also used by
`known_study_report`), so a `KNOWN_UNLINKED` cell is "not recorded:
the session does not say which search of P returned it", never asked)
or `--known` = rows of `known_study_report` with outcome !=
`KNOWN_RETURNED` and a DOI (the report's own data; DOI-less ones
counted on a notice line; no work at all -> one line saying why: no
known studies / all returned / N without a DOI, exit 0). Records:
`current_records`, `-p` via `expand_provider_names`; an unknown name
exits 2 before loading ("Unknown provider: X"), a name/group with no
current search exits 2 after ("--provider X: no current search of the
session (it has ...)"). `--record` (#392): ids as `sessions show`
prints them, resolved among ALL records by retire-search's functions
(`exit_on_short_record_ids` < 4 chars exit 2 before loading,
`records_by_ids`, `print_record_id_problems`: ambiguous exit 2 naming
the records, unknown exit 1); a retired one exit 2; intersected with
`-p` ("Left out by -p: <record line>" notice, stderr with json; none
left exit 2 "--record: no search named is one of -p X"); the count is
of the selection. Plan first
(`explain_miss_plan` -> `MissPlan`): returned (linked), merged /
ranked -> "not explained", provider unregistered or without
`search_finds_doi` (`work_question`; `RANKED_LIST` providers never) ->
"cannot be asked: no restriction to one work is implemented for P",
filters not rebuildable (`stored_search_filters`, shared with
`sessions retry`) -> "cannot be explained". `search_in` (`--in`) and
`exact` (`--exact`) are part of the query: kept in EVERY question
(`MissPlan.query_filters`); only
the restricting filters (year, OA, venue, citations, type:
`MissPlan.restricting`, their flags) are left out by steps 3-4 and
named. Most requests (`most_requests`) = 1 per provider + per record 1
+ (restricting) + `removable_groups` x (2 if restricting else 1);
+ 1 for a one-group query with restricting filters
(`MissPlan.asks_alone_filtered`); printed first (stderr with `-f
json`); above `--max-requests` (100) exit 1 and nothing asked;
`--dry-run` prints `plan_text` per record, never refused, last line
(stderr with json) "Dry run: nothing was requested; a run would be
refused (more than --max-requests N) and passes with --max-requests
M." when above. Steps (`explain_record`,
`WorkQuestions` keeps step 1 per provider and counts requests): 1 work
alone (no / failed -> every record of the provider), 2 query + stored
filters ("returned now; " + `record_then`: failed / broke off / capped
/ unknown outcome / index changed), 3 query without the restricting
filters (only if any), 4 `searching.query_without(n)` (same kind of search
as the whole query, see `providers.md` on `--count`) without them
(`explain_by_groups`: one group -> `explain_the_only_group`: with
restricting filters asks the work alone (query None) with the filters
minus `search_in` and `exact`; not returned -> "excluded by group 1, the query's
only group, and by the filters (<flags>); group 1: <label>"
(`EXPLAIN_GROUP_AND_FILTERS`), else / no restricting filters "excluded
by group 1, the query's only group: <label>"; then `filtered_too`
asks each group found again WITH the stored filters: still missing ->
"excluded by group n and by the filters (<flags>); group n: <label>"
(`EXPLAIN_GROUP_AND_FILTERS`) or, for several, "; the filters (...)
exclude it also without groups ..."; one back -> "excluded by group n:
<label>", several -> `EXPLAIN_EACH_GROUP`, none ->
`EXPLAIN_SEVERAL_GROUPS`, or "cannot be explained" when a group could
not be left out alone, e.g. the first of `a NOT b`). A failed request is never "not in the index".
Never saves the session (test: bytes equal). Exit 0 always with
outcomes; 1 unknown session or refusal; 2 usage (both/neither of
`--doi`/`--known`, `EXPLAIN_DOI` mismatch, format, negative limit).
Tests: `WorkIndex` stand-in (words + year per DOI, the year applied
with or without a query, `answers`, `failure`), OpenAlex and Web of
Science on the recorded answers of providers.nw.
