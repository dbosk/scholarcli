# Screen sheets, the screening tier and the sample of the rest

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Screen sheets, the screening tier and the sample of the rest

Part of the documents of a double screen (screenings-agreement.md,
"Double screen in the documents"); the three items are options of
`sessions export -f screen-sheet`.

- **Screen sheet** (cli.nw `sec:screen-sheet`): `scholar sessions
  export S -f screen-sheet [--sample ID] [--undecided-by NAME
  [--undecided-as human|agent|llm]] [-o F[.tsv]]` writes a header line
  `id title year venue abstract` and
  one line per paper (copies once; two titles under one DOI are two lines,
  each with its decision id, #1027), tab-separated UTF-8, nothing
  else; tabs and every `str.splitlines` break → space
  (`sheet_field`). Papers (`screen_sheet_decisions`) =
  `second_screen_candidates` (`over="all"`, or the sample: decided
  only, since a second screen needs a first verdict; reset-since-draw
  left out); `--undecided-by` drops papers where `verdict_by` finds a
  verdict of that screener, kind and name. The kind is `--undecided-as`,
  else the one kind that `review.kinds_named` finds for the name in the
  session; of two or more the export stops (exit 2, nothing written) and
  asks for it (#1019). Stderr says how many papers were left out and as
  whose, so that a paper never goes missing in silence. With `--sample`, the lines of `review.sample_giveaway` (moved
  from tui.nw with `sample_holding`, review.nw `sec:sample-giveaway`;
  the TUI imports both) go to stderr. These options with another
  format, or empty, exit 2; unknown sample exit 2 (screen's chunk).
  `--batch-size N` (#292; screen sheet only, >= 1, else exit 2; no
  default, the help gives the protocol's ~100 as a recommendation
  only: defaulted rows frequent at several hundred, rare at <= 100, in
  one run still in batches of 100) writes `BASE-001.tsv`… of at most N rows, each starting
  `# batch: <digest>-NNN`, `# session: <file name>`, `# records: n`,
  then header and rows as the single sheet (`csv.writer`, tab,
  `QUOTE_NONE`, `quotechar=None`, `\n`: quote marks as stored, bytes
  as the old tab-join, checked on 3.12-3.14; the reasons/verdicts
  reader stays own code, `csv.reader` splits at a lone `\r`); plus `BASE-manifest.tsv`
  (`batch file records first_id last_id`, written with `csv`, tab,
  `\n`, no comment line). Digest =
  first `SHEET_DIGEST_CHARS` = 8 hex of SHA-256 of [session file name,
  size, ids] (`screen_sheet_batches`): stable for one selection and
  size. Without the option the output is unchanged. `--pending`
  (#292, cli.nw `sec:first-screen-sheet`, `pending_sheet_decisions`)
  lists the pending papers instead (first screen; one per paper,
  same columns), exit 2 before loading with `--sample`/`--undecided-by`
  or another format; its batch ids differ from a decided sheet's
  because the id lists differ.
  Prints "N paper(s) on the screen sheet." and no machine-review
  table. `all` stays csv + latex.
- **Screening tier** (#302, review.nw `sec:screening-tier`, cli.nw
  `sec:sheet-tier`): `sessions export S -f screen-sheet [--pending]
  [--top K] [--min-providers N] [--provider P ... [--query-like T]]`
  keeps the sheet's papers meeting any given condition
  (`screening_tier(decisions, session, TierRule)`): `top` = place <= K
  on a link whose current record has `order == "relevance"`
  (`relevance_place`; a date-ordered first place never selects; a
  semantic answer holds <= 50, so K >= 50 takes it whole, on purpose);
  `min_providers` = distinct DATABASES of current, non-merged linked
  records (`returning_databases`; database = `provider_database(name)`
  = `review.PROVIDER_DATABASES.get(name, name)`, a static map so that
  `sessions show` and the CSV never import `scholar.providers` (a child
  interpreter test checks show text/JSON and CSV; a test keeps the map
  equal to `ratelimit.quota_group` of the registered providers):
  openalex, its source-pinned servers and openalex-semantic are one);
  `provider` = a link to a current
  non-merged record of P whose query holds T (casefold). Records via
  `LinkedRecords` (current only; key None resolved as `search_record`).
  `TierSelection` counts: `met` (overlapping), `only`, `several`,
  `not_selected`, `place_unknown` (no ranked link to a current record),
  `no_relevance_place` (ranks only outside relevance answers),
  `databases_unknown` (links only to merged records or old links that
  fit several records); selected = sum(only) + several. Rule JSON has
  `meaning` (`TIER_CONDITION_MEANINGS`). Pending papers are one per
  paper id and title (`review.pending_papers`, used by the sheet, the show line
  and classify). Printed by `tier_lines` and written to
  `BASE-tier.json` (session, selection, rule, counts) with or without
  `--batch-size` (batch ids follow the tier). Without the options the
  sheet is unchanged (tested), except that a stale `BASE-tier.json` of
  the same base is removed after the staged files are in place (a
  failed export removes nothing), and only when it is a JSON object
  with every key of `cli.TIER_FILE_KEYS` (`is_tier_file`); any other
  file is left with a warning. Exit 2 before loading: another format,
  K/N < 1, `--query-like` without `--provider` or empty; after loading:
  a `--provider` no current non-merged record has. `sessions show`:
  `tier_overview_line` (`TIER_SHOW_TOP` = 100, `TIER_SHOW_PROVIDERS` =
  3 databases, pending papers; "none placed in a relevance-ordered
  answer" when no pending paper has a relevance place, e.g. S2 bulk
  `unknown` order) only when some link has a rank; JSON `ranks`
  per decision (`link_places_data`, ranked links only, key absent
  otherwise). CSV: `best_rank`, `providers_count` (databases) after `provider`
  (both in `CSV_NUMERIC_COLUMNS`).
- **Names below the tier** (#436, llm_review.nw `sec:rest-names`, cli.nw
  `sec:sheet-rest-names`): `--rest-name NAME` (repeatable; one alias,
  `RestNameOption`) of `sessions export -f screen-sheet --pending <tier>`
  (with or without `--rest-sample`, `--dry-run`) and of `sessions
  tier-sample` (below the tier of each draw, once per rule, as pending now,
  not limited to the draw's years or group). `names_below_tier(session,
  rule data, names)` -> `NamesBelowTier` (`lines()`, `data()`): the papers
  of `pending_papers` outside the tier whose stored title or abstract holds
  a name, by `read_grep_options` with the name as one phrase (`*` may end
  it; an inner quote is refused); places by `relevance_place`, the best 5
  shown; papers without an abstract and without a match counted apart; the
  `sessions grep --in title,abstract --status pending -l` that lists them
  (it knows no tier: "(and N of the tier)"). Key `rest_names` in
  `BASE-tier.json` and in `tier-sample -f json`. Changes neither tier nor
  draw. Exit 2 without `--pending` or a tier, or on an unreadable name.
- **Sample of the rest** (#315, cli.nw `sec:rest-sample-sheet`,
  `sec:sessions-tier-sample`; review.nw `sec:tier-sample-record`;
  llm_review.nw `sec:tier-sample`): `sessions export S -f screen-sheet
  --pending <tier options> --rest-sample N --seed S [--batch-size B]
  [--dry-run]` lists instead of the tier a draw of N of the pending
  papers the tier leaves out (`outside_tier`; drawn by paper id, the sheet
  listing every title of a drawn id, so no
  decided and no tier paper), drawn by `llm sample`'s draw:
  `llm_review.smallest_keys(sorted ids, random.Random(seed), N)` (the
  key step of `draw_llm_sample`, now shared; `test_golden_draw` and the
  tier test's golden draw for seed 315 pin it), listed in key order;
  rest <= N -> all of it, `census` True; an empty rest is a ValueError
  (export exit 1). `draw_tier_sample` records a `review.TierSample`
  (`sample_id` `<drawn_at>/rest/seed=S/<12 uuid4 hex>`, `drawn_at` UTC,
  `seed`, `size`, `rule` = `TierRule.data()`, `rest`, `rest_digest` =
  sha256 of the sorted ids joined by newlines [:16], `papers` drawn ids
  in order, `census`) in `ReviewSession.tier_samples`: saved only when
  non-empty, old files load [], concurrent merge adds the file's draws
  by `sample_id` (real-subprocess race with a decide, both orders),
  ids repointed by `repoint_paper_ids` (folds and renames, #319; the
  version-link lookup of `drawn_decisions` stays only as a fallback).
  An older Scholar drops the
  list on save (read from its loader/serialiser, which know only their
  keys). This export SAVES the session (help says so): inside the
  staging, after `keep_copy_before_run(session, "pre-rest-sample")`,
  before the files are moved (the other order could leave a screened
  sheet whose draw is never recordable); a failure after the save says
  the draw's id is recorded and points to `sessions tier-sample`.
  A refused save (#317, `SessionNotSaved`, also from the pre-run copy)
  is re-raised for `main()`'s one line: staging discarded (no sheet, no
  tier file), nothing claims a recorded draw; the kept
  `.json.unsaved-*` file holds `tier_samples` (via `session_file_data`),
  so `sessions recover` adds the draw, sheetless (`sessions tier-sample`
  lists its papers). Tested with a real lock holder started after the
  pre-run copy.
  `--dry-run` draws in memory, prints no id, writes nothing. `BASE-tier.json`
  adds `rest_sample` (the record minus `rule`).
  **`--year RANGE`** (#419; only with `--rest-sample`, else exit 2
  before loading, as is a value `review.year_bounds` refuses: the
  parser of `search --year`, `SearchFilters.year_range`, plus a refusal
  of a range with no bound, since that parser reads "" as no filter,
  and of a reversed range like 2027-2026, which `search --year` still
  takes, unchanged, and finds nothing with;
  `--year=-2025` and `--year -2025` both work): the population is the
  rest (as before), then only ids whose FIRST copy's year is in the
  range (bounds compared in `tier_sample_population`, both ends
  included as in `SearchFilters.matches`); the year is read by
  `llm_review.stored_publication_year`: an int, or text spelling one;
  anything else (`"recent"`, 2026.0, True) counts as no year, so a
  hand-edited session gives no TypeError; no year -> left out and
  counted;
  the tier is not restricted. `llm_review.tier_sample_population(rest,
  years)` -> (sorted ids, ids before, without year) and
  `tier_sample_digest(ids)` are the step on its own, for anyone
  recomputing a digest (no code compares `rest_digest` today; a
  comparison must recompute with the stored years). The record then
  adds `years` {`range` as given, `start`, `end`; None = open},
  `rest_before_years`, `without_year`; `rest`/`rest_digest` are of the
  filtered population. Without `--year` none of these keys is written
  (record byte-identical, `TestTierSampleYears.OLD_KEYS`); old files
  load with `years` None. Empty population -> ValueError naming the
  years and what was left out (export exit 1). Words, one place
  (`review.tier_years_words`: "published 2026–2027" / "in 2026" /
  "2026 or later" / "2025 or earlier", en dash as `–`, `--` in
  LaTeX via `escape_latex`; `tier_years_note(before, kept, without)`:
  "by the publication year stored with each record, not the year a
  study was done; of the 5 outside the tier, 1 published in another
  year and 1 without a year were left out" (or "none was left out";
  only the first part when `rest_before_years` is None) in the export
  line (`rest_draw_line`), `tier_sample_line` (show), the `tier-sample`
  listing (`listed_years_words/_note`) and the error. Other years are
  not stored: `rest_before_years - rest - without_year`, so the three
  add up. The sentence (`tier_sample_population_text`) takes the rest
  before the filter as subject: "Of the 12 records pending on DATE
  outside the first tier (RULE), 7 were published 2026–2027 (by the
  publication year ...; 3 were published in other years and 2 have no
  year recorded [`tier_years_breakdown`]); a random sample of 3 of them
  (seed S) ...", a census "every one of them ... a census since the 2
  records published 2025 or earlier numbered no more than the 4 asked
  for", none bearing "... does not show that none of the 7 records
  published 2026–2027 does". The helps of `sessions export` and
  `sessions tier-sample` say the rate is then among the records of the
  given years. Unfiltered outputs unchanged. Merge by `sample_id`,
  `repoint_paper_ids`, `llm classify --tier-sample`, `sessions decide`
  unchanged (tested: `TestTierSampleYears`, `TestDrawTierSampleYears`,
  `TestRestSampleYearsSheet`, `TestTierSampleYearsReport`). Exit 2 before loading:
  `--rest-sample` without `--pending`, without a tier option, without
  `--seed`, N < 1, another format; `--seed`/`--dry-run` alone.
  Counting (`tier_sample_counts`, review.nw, no llm_review import so
  `sessions show` stays light): drawn ids looked up through
  `drawn_decisions` (`current_paper_id`: fold tombstones and renames,
  #319; then, only for an id no decision holds, a version-link DOI
  exactly one paper names: an adoption by a build without rename
  records); any other paper renamed before renames were recorded, or
  gone, is `not_found`. Screened = the first decided decision
  under the id (anyone). Counting goes by the paper's decision, not the
  draw, so a paper in two draws (e.g. an all-years draw and a later
  `--year` one) counts as screened, with one verdict, in both: right,
  since each draw's rate is over its own population and the paper is
  counted once within each; the two rates are never summed. `tier_sample_verdict(d, uses_categories)`
  (one function for counts, show, table, JSON, sentence): a discard
  with a version note (`AUDIT_VERSION_NOTES`) or a record criterion
  as its reason (`audit_record_reason`: its criterion in
  `audit_record_criteria(labels)` with the session's kinds, i.e.
  `AUDIT_RECORD_CRITERIA` plus no-fulltext and no-abstract-nor-fulltext;
  dataset-record, a theme since #793, is still about the record
  (maintainer 2026-12-18), so a discard of only dataset-record is
  EXCLUDED; or for a note row without a category its
  latest tag that is not a note or the mark if that is a record
  criterion, else no-abstract-title-only if it holds it; named themes
  are read like any tag since #773, maintainer 2026-12-16; #678
  added dataset-record and no-abstract-title-only) is EXCLUDED (counted by reason, out of the
  denominator `judged`); any other discard does not bear; in a session
  using categories (any tag in `AUDIT_CATEGORIES`) a keep bears iff its
  category is of bearing order, a keep without one is UNDETERMINED
  (rate withheld); without categories every keep bears, whoever kept
  it. NOT the audit table's kept rule (`check_bucket`), which ignores
  unreviewed keeps (review of #318: 0 of 60 vs 5 of 60). Deciders =
  `decision_source_items` over the screened drawn decisions, zero rows
  dropped at the call (JSON too; the function is unchanged), named in
  every output ("by human: 5; agent, unreviewed: 55"), never a reason
  to withhold. `sessions show`: one `tier_sample_line` per draw
  (`tier_sample_counts_text`) after the tier line, JSON `tier_samples`
  (record + screened, deciders, bearing, judged, excluded,
  undetermined, unscreened, not_found), both only with draws.
  `sessions tier-sample S [--report] [-f table|json]` (read-only): per
  draw counts and rule flags (`tier_rule_flags`), unscreened ids;
  `--report` adds rate = bearing/judged,
  `modified_wilson_interval(bearing, judged)` and `tier_sample_sentence`
  ("Of the 300 records pending on <draw date> outside the first tier
  (<`tier_rule_words`: the stored rule's own `meaning` with values put
  in>), a random sample of 60 (seed 7) was screened (by human: 5;
  agent, unreviewed: 55)[; k drawn records were excluded without a
  judgement of the work (no-abstract: k), so the rate is over the other
  n]; 3 bore on the question (5.0%; 95% modified Wilson interval 1.4%
  to 13.7%[: a sample in which none bore does not show that none of the
  rest does])."; a census: "every one was screened (...), a census
  since ..., so the count is exact"). Unlike `llm sample --report`,
  rate and interval are WITHHELD (`withheld_reason`, number agreement
  via `llm_review.counted`; the sentence then ends ". No rate is
  given: <reason>.") while any drawn paper is unscreened, not found,
  undetermined, or its decided copies give different verdicts
  (`copies_apart`, ids named; whichever copy is first), or when every
  screened one was excluded. A discard with a bearing category or,
  since #399, the mark `bears-on-claim` (`audit_excluded`) counts as
  not bearing and is stated (`discarded_bearing`: "k drawn record(s)
  was/were discarded although judged as bearing"; the mark is refused
  beside a record criterion or version note, so a marked discard is
  never "excluded without a judgement"). JSON adds `drawn`, `copies_apart`,
  `discarded_bearing`. `tier_rule_words` fills values in through
  `as_written` (a function replacement: `re.sub` would read `\d`, `\1`
  as escapes) and `one_line` (line breaks/tabs -> space), also in
  `tier_rule_flags`; one provider reads "of scopus", not "of one of";
  a complete census gets its rate, no interval. LaTeX report: after the
  search parameters, a sub-heading "Records outside the screening tier"
  and one sentence per draw (`build_tier_sample_latex`, nothing
  without draws). Audit caption unchanged. `llm classify S
  --tier-sample ID` classifies the draw's still-pending papers
  (`candidates=`); exit 2 with `--second-screen`, `--top`,
  `--min-providers` or an unknown id; exit 1 when none is pending.
  Since #580 `--top`/`--min-providers`/`--tier-sample` runs read each
  paper with tools by default (`--no-tools` for the plain batch);
  the selection is unchanged (llm-screening.md, "Tools by default").
- **Sample of the rest per group** (#651, review.nw
  `sec:tier-sample-groups`, llm_review.nw after `draw_tier_sample`,
  cli.nw `sec:rest-sample-sheet`; the groups themselves:
  search-records.md "Groups of searches"). `--rest-sample N --seed S
  --sample-group G [--sample-group H]` (repeatable, deduplicated; only
  with `--rest-sample`, a bad name exit 2 before loading; a group no
  current search holds exit 2 after loading, naming the session's
  groups, `search_groups`). One INDEPENDENT draw per group, same seed,
  all in one export (a later draw would miss the papers the first
  sample screened, since they are no longer pending); a group's pool =
  the population (rest, after `--year`) limited to paper ids a current
  search of the group found (`paper_groups`: union of `found_by` links
  via `link_group`; an old key-None link that several current records
  fit counts when they are all of one group; all copies of an id
  count). Draw = `smallest_keys(sorted pool, draw_stream(seed, group),
  N)`: a stream per group, `Random(f"{seed}/{group}")` (str seed ->
  SHA-512, independent of PYTHONHASHSEED); NOT the pooled draw of the
  pool alone. One stream `Random(seed)` for all pools coupled the draws
  (keys go by sorted position: pools ids[:700]/ids[:4970], 60 each,
  shared 8.46 vs 0.72 independent; `doc/eval/group-streams/measure.py`);
  a key hashed from (seed, id) would couple them fully. Coordinated
  keys were rejected too (about 5.1 vs 0.4 shared of 120 on the
  issue's numbers, and each draw would depend on the others). An
  older Scholar saving the session drops the group keys of a draw,
  which then reads as a pooled sample of `rest` papers, unless its id
  names the group (draws since #889, `lost_group` below). Overlap rule as read here: a
  paper in both pools is drawn per draw; drawn for both -> listed once
  on the sheet (union in draw order), screened once, counted in BOTH
  draws' rates (counts go by the paper's decision); drawn for one ->
  counts in that one only. Record (`TierSample`, only for group draws,
  else byte-identical): `group`, `rest` = pool size, `rest_digest` of
  the pool, `rest_before_group` (after years), `in_no_group` (of that
  population, found by no group's search), `group_searches` (record
  ids of the group's current searches when drawn). Empty pool ->
  ValueError "...no pending paper [years] found by searches of the
  group G to sample" (export exit 1, nothing saved). `draw_rest_sample`
  returns (tier, list of draws, union decisions), all draws of one
  call dated with one `now`; `BASE-tier.json`: `rest_sample` for the
  pooled draw (as before), `rest_samples` list whenever groups were
  asked for, also one (`rest_sample_data`). Lines: `rest_draw_line` adds "outside
  the tier found by searches of the group G" ("found by the search of
  the group G" when it held one search, `sample_group_words`);
  `rest_draws_lines` adds "N paper(s) drawn for K groups; M of them drawn
  for more than one group and listed once."; failure message
  `recorded_draws_text` ("The draw ID is recorded" / "The draws ID, ID
  are recorded"). `tier_sample_line` (show) and the `tier-sample`
  listing (`listed_group_words`) name the group; JSON adds `shared`
  [{sample_id, group, shared}] per group draw (`group_shares`); after
  the draws one line per pair of draws of DIFFERENT groups made by ONE
  export (`group_draw_overlaps`, `same_export`: same drawn_at, seed,
  rule, years; also 0: "share no drawn record"; 1: "the verdict on
  it"),
  `group_overlap_sentence(ids=True)`; LaTeX report the same sentence
  without ids after the draw sentences, with "drawn on DATE" (`when=`;
  "drawn at" the moment if two exports share a day) when the session
  holds group draws of more than one export. A population of one
  record says "it was screened" / "it bore (did not bear) on the
  question", never "every one of them" / "1 of the 1". Sentence
  (`tier_sample_population_text` + `tier_group_clause`): "Of the 13
  records ..., 6 were found by the search of the group counter (1 current
  search when drawn; 1 of the 13 was found by no search of a group);
  ..." (with years: "..., 7 were published in 2026 (...), and 3 of them
  were found ..."); census/interval clauses say "the 6 records found
  by searches of the group counter". Small denominators: a group draw
  says "k of the n bore" (n = judged); no size threshold and no
  withholding for smallness (the modified Wilson interval is the
  small-sample choice; its width carries it; a census is exact); the
  pooled sentence is unchanged.
- **Sample of the rest per group of ranks** (#889, review.nw
  `sec:tier-sample-ranks`; llm_review.nw `draw_rank_samples` and
  `sec:tier-sample-whole`; cli.nw `sec:rest-sample-sheet`,
  `sec:sessions-tier-sample`). `--rest-sample N --seed S --sample-ranks
  300,1000` cuts the rest by `relevance_place` (the tier's own place, of
  the copy the tier went by) into `rank_groups(bounds, top)`: with
  `--top 100` places 101-300, 301-1000, after 1000, and no place (its own
  group: never ranked is not ranked low, and no `--top` reaches it);
  without `--top` the first group begins at place 1. One draw per group
  that holds a paper, stream `draw_stream(seed, group.key)`
  (`ranks=101-300`, `ranks=1001-`, `ranks=none`), so a group's draw depends on
  the seed, its places and its papers only. Exit 2 before loading
  (`rank_bounds`): not whole numbers by commas, not ascending, first not
  above `--top` (or < 1), without `--rest-sample`, or with
  `--sample-group` (pools of searches overlap, so the ranks would not
  divide the rest, and "best place" would be ambiguous). With `--year`
  the years come first and the groups divide the rest of those years.
  All draws of the rest go through `tier_draw_population` and
  `record_tier_draw`.
  Record: `TierSample.ranks` = {`set` (id the export's draws share),
  `bounds`, `first`, `last` (None = open; both None = no place), `sizes`
  (of ALL groups when drawn, 0 for an empty one, which has no draw)},
  written only for such a draw; `rest`/`rest_digest` are the group's;
  `TierSample.population` = the rest (of the years) before any group. An
  older Scholar's save drops `ranks` (and #651's `group`), but not the
  `sample_id`, which names the group (`.../rest/ranks=101-300/seed=7/...`,
  `.../rest/group=counter/seed=...`; ids drawn before name none):
  `lost_group(sample)` = named by the id and gone from the record. Then
  every output says so, no rate or interval is given, `population` is
  None, and the JSON has `lost_group`. The sheet lists the union in a
  seeded random order (`SHEET_ORDER`, a stream of its own), since the
  order of the draws would tell the screener the rank; the sheets of
  groups of searches keep the order of the draws (a repeated seed would
  otherwise change handed-out batch ids). `BASE-tier.json`: `rest_samples` list always. Words
  for either kind of group: `pool_words(sample)`.
  Report (`WholeRestReport`, `whole_rest_reports`, from
  `rank_draw_sets`): per group `not_drawn`, `expected_left` = rate x not
  drawn, and its interval by `bearing_left`: (N - e)[L, U] - x cut to [0,
  N - n], with x the bearing records drawn and e those set aside
  (excluded without a judgement). NOT (N - n)[L, U]: fewer found than
  usual means more left, and that interval held the number left in 88 %
  of samples of 60 from 200 (62 % of 150 from 200) where this holds it in
  97 % and more. The whole likewise: the interval of all bearing records
  less those drawn, so it agrees with the share printed. The share takes
  a group's judged records to stand for its excluded ones, also in a
  census, and the sentence says so (`set_aside`). The whole = `stratified_estimate`
  (weights = sizes when drawn), withheld with the group named while any
  non-empty group has no rate or no draw. Interval of the whole and of
  all its bearing records: `recovered_interval`, the method of variance estimates
  recovery (Price & Bonett 2015 eq. 2, after Zou et al.; Tang 2021;
  Escudeiro et al. 2017; entries in `doc/bibliography.bib`) from the
  groups' own modified Wilson intervals; a census adds nothing to it.
  Chosen by `doc/eval/rank-sample/measure.py` (41 cases, 10,000 each):
  lowest coverage 90.5 % (score 86.2 %, adjusted Wald 87.2 %), and at
  most 1.3 % of its intervals lay below the true share (adjusted Wald
  12.4 %). Never average the groups' intervals. The confidence bands of
  `llm sample` still give no interval for the whole.
  `next_tier_line`: the group with the highest rate among those with
  records pending NOW (`pending_places`), with `sessions export` for the
  first tier's own rule with `--top LAST` (its other options kept,
  `tier_rule_flags`, now in review.nw) and how many records that selects
  (`screening_tier`); "after 1000" uses the deepest
  pending place; "no place" gives the sheet without a tier; none when no
  drawn record bore; ties go to the group nearest the top. Rates and
  sizes are those of the draw and do not move when the tier grows.
  Shown by `sessions tier-sample --report`: a table per set
  (`rank_groups_table`), `whole_rest_sentence`, the next line; JSON per
  draw `expected_left`, `expected_left_interval`, `pending_now`,
  `whole_rest` (the same object in each draw of the set). `sessions show`
  gives a line per draw, without rates, as for the other draws; the LaTeX
  report the sentences, without the next line. `llm classify
  --tier-sample ID` takes one group's draw.
