# Providers

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Semantic Scholar: relevance vs bulk search (#161)

`SemanticScholarProvider.search` picks the endpoint per search
(`s2_uses_bulk(query, limit)`, providers.nw `sec:s2-two-searches`, API
description https://api.semanticscholar.org/graph/v1/swagger.json):
a query with operators (`s2_has_operators`: UPPERCASE AND/OR/NOT,
quotes, parentheses, `|`, a word-initial `+`/`-`, `*`) or a search
without a limit (`None`, `<= 0`, or `UNLIMITED_PROVIDER_LIMIT`, now
defined in `scholar.scholar` and imported by the CLI) goes to
`/paper/search/bulk` (`_search_bulk`, pages by `token` until it is
empty/absent or the limit is reached; with a finite limit it sends
`sort=citationCount:desc` and `last_via` is `"bulk, most cited first"`
(capped bulk answers are otherwise arbitrary, paperId order); without
a limit it stops at `S2_BULK_SAFETY_CAP` = 100,000 papers and records
"stopped at the 100000-paper safety cap" as incomplete;
`s2_bulk_query` translates AND→`+`, OR→`|`, NOT/AND NOT→`-` outside
quoted phrases and quotes unquoted hyphenated words, since bulk reads
an inner `-` as negation, #161 comment: `re-execution` 18,149 vs 251;
`s2_mixes_and_or` → WARNING for ungrouped AND/OR, no documented
precedence).
Hyphen quoting takes the whole blank-delimited token (`don't-care` →
`"don't-care"`; leading `+ - | (` and trailing `| )` stay outside);
a hyphenated word with `*` (`pre-print*`) is refused like foreign
field syntax (`s2_hyphen_wildcard`; the docs define `*` for words
only). A refused search has `last_via` None and `_routed` reset, so
`applied_filters` reports no `--in` for it.
A page refused with 429 after the retries (`_page_refused`) logs the
sign-up hint ("Get a free API key ... set S2_API_KEY") only without a
key; with a key that was sent (`_sends_key(S2_SEARCH)`, the test
`_send` uses) it logs "s2: Rate limited
(429) although S2_API_KEY is set: the key's quota was exceeded."; after
a 403 marked the key rejected (requests go without it) it logs "s2:
Rate limited (429) without a key: S2_API_KEY was rejected (403)
earlier in this run; check or replace it."; while searches go without
a throttled key, "... a search got HTTP 429 with S2_API_KEY and was
answered without it, so searches go without the key for a while."
(#396, #441, `TestS2KeyHint`).

**A key throttled for one kind of request (#441,** providers.nw
`sec:s2-throttled-key`): S2 answered a valid key 429 on DOI lookups and
citations (anonymous-pool body, `x-amzn-ErrorType:
TooManyRequestsException`, no `Retry-After`) while search with the key
and the same citations without it got 200 (2026-12-04, recorded in the
tests as `S2_THROTTLED_429`). `_send` retries a keyed 429 once without
the key when it names no `Retry-After`, follows a quiet spell (no
request from any thread/process in `QUIET_INTERVALS` = 2 keyed
intervals, 2.2 s; `RateLimiter.acquire()` returns the previous stamp)
and answers the first or the last attempt (the last is quiet after
the 8 s back-off only if no other thread/process sent meanwhile);
once per call, not counted in `MAX_RETRIES` but in `last_retries`. If
the anonymous answer is taken (`s2_answered`: not 429/401/403/5xx),
`_mark_key_throttled(kind)` logs one WARNING per kind and process
("s2: paper lookups: HTTP 429 with S2_API_KEY, answered without it;
sending paper lookups without the key, at the anonymous rate, and
trying the key again in 10 minutes": what was seen, no cause) and that
kind goes without the key at `LIMITS` for `KEY_THROTTLE_EXPIRY`
(600 s; `_key_throttled` maps kind -> `ratelimit._now()` of the mark,
per provider object, not persisted). After it the next request of that
kind carries the key under the same rule: answered, keyed again;
suspicious 429 and anonymous answer, the mark is renewed (INFO line, no
second warning). Ten minutes: trying the key costs one request in 200
(anonymous rate; the 429 follows a quiet spell), at worst 3 keyed
retries and 14 s in 600 (or the pause, with other threads sending, as
for the first refusal). Else back-off/retries/pause as before (one
request more). Kinds (`s2_request_kind`): `S2_SEARCH`
(relevance, bulk, snippet search URLs) and `S2_LOOKUP` (everything
naming a paper, the batch included). `_sends_key(kind)` drives the
headers, the rate (`_current_limits(kind)`, `_acquire(keyed)`) and
the hint. The 403 fallback in `_request` tests instead what `_send`
returns with the response, whether that response answered a request
with the key: a 403 to a request sent without it (a throttled kind, or
the anonymous retry of a keyed 429) never marks the key rejected
(`_sends_key` would still say yes after a 429 and an anonymous 403). Tests: `TestS2ThrottledKey` (loopback, a
simulated clock `s2_clock` for the quiet spell);
`test_spent_retries_pause_every_path` now expects `MAX_RETRIES + 2`
arrivals (its first 429 hits a fresh provider). Lookups without the key
and keyed searches may run in two threads: `_acquire` passes the rate
to `RateLimiter.acquire(limits=...)`, which declares it under the lock
(see network-cache-ratelimits.md), checked on real stamps by
`test_anonymous_lookups_keep_their_pace_beside_keyed_searches`.
`scholar.applied_filters(provider, query, filters, limit)` passes the
limit to a provider method that names a `limit` parameter (S2's does,
and recomputes the endpoint from query and limit), so a search skipped
by the rate limiter records the same filters, hence key, as an
answered one. `s2_foreign_field_syntax` refuses Scopus/WoS/arXiv field
codes before any request: `last_error` "query uses <db> field syntax,
not supported by Semantic Scholar" (failed, not cached). Plain words
with a limit stay on `/paper/search` (`_search_uncached`), which never
asks past offset 1000 and sets `last_error = S2_RELEVANCE_CEILING`
("relevance search stops at 1000", shown as "1000, incomplete (...)")
when it stops there with more asked for and reported. Bulk results are
cached under the relevance key plus `"bulk"` (old relevance entries,
including the wrong zeros of Boolean queries, are never served for a
bulk search; plain-word entries keep serving). **The cache holds
built-in types only** (an older scholar unpickles the shared file): the
papers as a plain list; fetch time and total go through the shared
hooks (`start_answer`/`answer_from_cache`/`fetching_now`/
`cache_answer`) into the `(FETCH_META_KEY, key)` dict side entry; the
snippet backend also keeps `("__s2_ranked__", key) = (scores,
fetched_at)`. A test unpickles a written cache with
`scholar.providers` unimportable. `search` sets `last_total` and
`last_total_estimated = True` (the description calls both totals
"Approximate"), and `last_via` (`"bulk"`, `"bulk, most cited first"`
or None). `--in title-abstract` is honoured on bulk (it matches
title+abstract by default): `SemanticScholarProvider.applied_filters`
decides from the query and the limit `search_provider` passes (before
and after the search, so a skipped search gets it too); `_routed`
(query, bulk) noted by `search` is read only by a caller without a
limit; only the relevance search
warns, once per search. `via` flows `provider_via()` (in
`search_provider`) → `SearchResult.via` (kept through `merge` as
`"s2: bulk"` and `deduplicate`) → `result_via(part)` per part in
`create_review_session` → `SearchRecord.via` (saved/loaded as `"via"`,
old files → None; not part of the record key nor of `record_rank`, so
a newer or wider bulk re-run replaces a relevance record, as intended) → `sessions show` ("s2 (via bulk): q", JSON
`via` when set). Bulk stems terms and matches title+abstract only
(`scholar syntax` says so). Not verified live: what `-` does before a
parenthesis or phrase.

**DOI lookups in batches (#498,** providers.nw `sec:s2-doi-batch`).
`fetch_paper_batch(ids, fields) -> (answer, reason)` is the one sender
of `POST /graph/v1/paper/batch` (`S2_BATCH_URL`): ids in the JSON
body, `fields` as query parameter, through `_request`/`_send` (one
batch = one limiter request, `S2_LOOKUP` kind), at most `S2_BATCH_MAX`
= 500 ids (more raises `ValueError`; the swagger: "Can only process
500 paper ids at a time"). It returns the list (one entry per id, in
order, `None` = unknown id) or `(None, reason)` for a non-200, an
answer that is not a list of `len(ids)` entries, `RateLimited` or an
exception; caches nothing, leaves `last_lookup_error` alone. The
snippet backend's `_identify` uses it (500 at a time, the first failure
ending it). `_post_paper_batch(ids, fields, failure_retries=None)` is
its body and also returns how the batch ended: `answered`, `refused`
(`RateLimited`), `throttled` (a 429 after the retries) or `failed`.
**Halving (#500,** `sec:s2-batch-shrink`).
`fetch_paper_batches(ids, fields) -> (answers, settled)` sends many
ids in order, in windows of 500; a `failed` batch (5xx, timeout,
connection error, 400, bad answer) is asked again as its first half,
then the rest, one after the other (500 → 250 → 125, not a tree), an
answered batch doubles the size again (up to 500); after
`S2_BATCH_TRIES` = 3 failures in a row, `S2_BATCH_FAILURES` = 4 in the
window in all (bounds a window at 7 requests: without it alternating
failures/answers cost ~2 requests per id;
`test_a_batch_of_500_costs_at_most_seven_requests` runs all 1024
outcome sequences), or a failed batch of one id, the rest of that
window is given up (settled, unanswered: single lookups) and the next
window starts at 500 -- unless the window had no answered batch: then
the batching ends (rest unsent), so an outage costs the prefetch 3
requests in all, not 3 per 500. A 5xx with `Retry-After` >
`MAX_RETRY_WAIT` (`wait`) ends the batching at once (that window
settled, rest unsent), answered before or not. Batches are sent with
`failure_retries=S2_BATCH_FAILURE_RETRIES` = 0 (`_send` retries no
5xx/connection error at the same size; a 429 keeps `MAX_RETRIES`).
`throttled` ends it (that
batch settled, the rest unsent), `refused` ends it (that batch and the
rest unsent). `answers` maps index → entry (None = unknown id); the
first `settled` ids were sent or given up, the rest were not sent.
Every attempt passes the limiter in `_send` (keyed ~1.1 s apart,
anonymous 3 s; `test_the_halves_keep_the_pace`). A batch made for one paper (#844,
`fetch_batch_about`) follows only the half that holds it, so no request is made
for the others alone. Users: `prefetch_dois`
and the PDF module's `S2PdfLookups` (#500, `fields=openAccessPdf`, see
enrichment.md "Fetch"). `prefetch_dois(dois)`
fills the `doi_key("doi", doi=doi)` cache of `get_paper_by_doi` through
`fetch_paper_batches` with `S2_DOI_FIELDS` (the single lookup's
fields, now a constant): spellings grouped by `Paper._normalize_doi`,
one id per group, `s2_doi_id` of the first spelling (`bare_doi`:
resolver prefix off, case kept); a found paper is cached under the
normalised DOI, which every spelling finds; a
`null` (recorded 2026-12-06: unknown DOI → `null` in its place, status
200) is a miss for the spelling sent only, resolver prefix aside
(`remember_doi_answers`, #851, network-cache-ratelimits.md "Keys of a
DOI"), and spellings with other capitals ask by themselves. A failed batch caches nothing (no
raise); its halves are asked, and what they cannot answer the single
lookups do. The 10 MB answer cap ("Can only return up to
10 MB of data at a time") leaves 20 KB/paper at 500, 80 KB at 125 (the
floor), and the spec's only batch error is a 400 "Bad query
parameters". The batch passes `pause_on_failure=False` to `_request`/`_send`:
spent retries on a 5xx or a connection error/timeout pause nothing (the
failure may be the batch's size; the singles retry and pause by
themselves); a 429 still pauses. The prefetch sends only values that
pass `looks_like_doi` (a bare resolver prefix never becomes `DOI:`),
skips cached spellings (found or miss), and skips an entry `_convert_paper` cannot
read (no cache entry; its single lookup records the failure).
`_identify` (snippet check, limit up to 1000) sends its corpus ids in
batches of `S2_BATCH_MAX`, the first failure ending it with its reason.
Tests: `TestS2DoiBatch` (`_replay_s2`, the 2026-12-06
recording as `S2_DOI_BATCH_IDS`/`S2_DOI_BATCH_ANSWER`; a timeout is
injected at the adapter; the halving tests call
`fetch_paper_batches` with `s2_clock`), `test_snippet_works_are_identified_500_at_a_time`.

## Preprint-Server Providers and Groups

The seven source-pinned providers exist because their servers have no
usable public search API (SSRN/Research Square: none; bioRxiv/medRxiv:
DOI/date lookup only; ChemRxiv: Cloudflare-blocked; Preprints.org:
registration-gated; IACR: HTML-only search). Each is an
`OpenAlexSourceProvider` — a subclass of `OpenAlexProvider` pinned via
the `locations.source.id` filter (not `primary_location`, which would
hide preprints later published elsewhere). They set
`default_enabled = False`, so `get_default_providers()` skips them: an
unscoped search already gets their papers through `openalex`, and
running them by default would only duplicate requests. Select them
explicitly (`-p ssrn`) or through the group alias `-p preprints`, which
`expand_provider_names()` (in `providers.py`) expands to
arxiv, hal, ssrn, biorxiv, medrxiv, chemrxiv, researchsquare,
preprintsorg, iacr. Groups are aliases, not registered providers, so
they never appear in `providers list/check` and provenance stays
per-server. TechRxiv is a known gap: no API and not in OpenAlex.

`OpenAlexProvider.get_preprint_locations(doi)` (preprint hosts, for
`preprint.find_preprint`) and `get_pdf_locations(doi)` (every location
with `is_oa` and a `pdf_url`, for the PDF download after a 403, #527)
share `_work_locations(kind, doi, pick)`: one `Works()[doi.org URL]`
request on the limiter, cache key `(kind, CACHE_VERSION, doi)` (two
keys, so the same DOI asked by both costs two requests), empty list on
failure, only a work or a 404 cached.

## OpenAlex: a wildcard goes to the exact search (#412)

providers.nw `sec:openalex-exact` (OpenAlex's page
help.openalex.org/api/searching, "Last updated December 1, 2026", read
2026-12-04: `search.exact`, and each scoped parameter has an `.exact`
form). `OpenAlexProvider._exact_search(query)` decides once, from
query.nw's `openalex_needs_exact` (lazy import: query imports
providers): True for ANY `*` or `?` in the text (the user's rule
"switch to exact when * or ? are present", applied literally since
the fix round: the recordings of 2026-12-05 showed the exact search
answering `A* search heuristics`, `covid-19* vaccine uptake`, `why?
privacy`, which an earlier narrowing had kept stemmed);
`EXACT_FOR_WILDCARDS = True` (the semantic provider sets False). `_base_query` appends `OPENALEX_EXACT_SUFFIX` (`.exact`) to
`search` / `search.title_and_abstract` (dict-built builder; plain
`search` keeps `Works().search()`, which mocked tests expect); the
pinned preprint servers and `search_finds_doi` inherit it. `search()`
sets `last_via = OPENALEX_VIA_EXACT` ("exact search, unstemmed", None
otherwise), so records print `openalex (via exact search, unstemmed)`
and JSON has `via`; logs `OPENALEX_EXACT_NOTICE` through scholar.nw's
`notice_once(logger, key, msg, *args)`: once per query inside
`Search.execute` (which runs its loop in `notices_once_per_run()`, a
ContextVar; `-p preprints` gives one line, not seven), every time
outside it (also from the cache): "the query has a * or ?, so it goes
to OpenAlex's exact search, which stems none of its words: Q"; the
cache key gets `OPENALEX_VIA_EXACT` appended (an
old stemmed answer of the same query is not served). Cost: the exact
search stems none of the words (recorded oql `("phishing" AND
privac*)`, each term `fulltext.search.exact`). Recorded 2026-12-04,
keyless, one work, `RECORDED_OPENALEX_EXACT` (trimmed; meta `page: 1`
replaces the cursor because keyless paging is by page number): all
five answered (`privac* AND phishing` both parameters, `"smart* phone"
AND privacy`, the four words, `"smart* phone"`). Recorded 2026-12-05,
keyless, page 1 of one work by page number: stemmed and exact both
answered `A* search heuristics` (344789/333074, star dropped),
`covid-19* vaccine uptake` (89063/78805, star dropped although the
page says covid-19* is rejected), `why? privacy` (975807/974388, ?
dropped); exact `A* search privac*` (872630, `"A" AND privac* AND
"search"`). The four exact answers are in `RECORDED_OPENALEX_EXACT`,
the stemmed `why? privacy` is `RECORDED_OPENALEX_STEMMED_WHY` (an old
record). No exact-search refusal has been recorded; the page's (< 3
characters before a wildcard) would be a failed search with OpenAlex's
message like any 400 (tested with the hand-made `OPENALEX_EXACT_400`).
A record made before #412 by the stemmed search for a query that now
switches has no `via`, but `prov found-via` prints the same command,
which now runs the exact search (another count); same record key, so
the new record replaces it. The report's search table shows no `via`
(as for S2; #450). Tests: `TestOpenAlexExactSearch` (loopback replay,
parameter, pinned server, semantic, cache key, notice per search and
once per query across servers, exact-search refusal, record and
found-via line, old stemmed record, integration drift test), query.nw
`TestOpenAlexNeedsExact`, scholar.nw `TestNoticeOnce`.

## OpenAlex: `--exact` and `~N` proximity (#524)

`--exact` (search and rq) sets `SearchFilters.exact` (scholar.nw
`sec:search-exact`: an option, not a query marker, because a marker
would reach every other provider and every query reader; `as_dict`
`{"exact": True}` and `cache_key` `exact:1` only when set, so old keys
are unchanged; `filter_flags` renders `--exact`; `sessions retry` and
`explain-miss` rebuild it, explain-miss keeps it in every question
like `--in`). `HONOURS_EXACT = True` on `OpenAlexProvider` (pinned
servers inherit), False on the semantic provider; `applied_filters`
drops `exact` for every provider without it (`honours_exact`,
`without_exact`), and `search_provider` warns once per provider
("`<name>: --exact not supported, ignoring ...`") and asks it without
`exact` (one place for all providers: unlike `--in` it never depends on
the query). `_exact_search(query, filters)`: True for `filters.exact`
or a wildcard; via `OPENALEX_VIA_EXACT` either way; the #412 notice
only for the wildcard. Recorded 2026-12-07 (keyless, `per-page=3`,
`select=...`; replayed unchanged from `tests/data/openalex/`, test
asks `limit=3`): `exploitable` stemmed 6,975,523 vs exact 134,179.
Tests: providers.nw `TestOpenAlexExactOption`, scholar.nw `TestExact`,
`TestSearchProviderExact`, cli.nw `TestExactOption`.

`~N` (query.nw `sec:openalex-tildes`, providers.nw
`sec:openalex-proximity`): the reader takes `"a b"~N` (`~N` directly
after the closing quote, not followed by `"`) as one phrase token, value
`~N`; `term_words(token)` gives a phrase's words without it. Sent as
written to OpenAlex. Every other `~`/`~N` ending a word (between two
phrases, spaced or tight; standing apart after a space; fuzzy
`word~N`) stays unknown syntax for the reader and is refused by the
provider before any request (`openalex_tilde_refusal` via
`_tilde_refusal`, called by `search()` and by `search_finds_doi` (raises
`WorkQueryFailed`, so explain-miss says "could not be asked") when
`CHECKS_TILDES` (semantic: False); error `not sent: <reason>`, nothing
cached). Evidence (recorded x_query,
2026-12-07): `"insecure code"~3` oql "within 3 words of each other"
(4713 vs 3053 for the phrase; exact 3034); spaced `"x" ~20 "y"` split
into three AND-ed filter rows (`~20` a row; search and search.exact);
tight `"x"~20"y"` one row, oql null, "fuzzy matching (`~`) has no OQL
form"; both 1494. Follow-up recordings (same day, eight requests,
`tests/data/openalex/search-operands-*`, `*-word`, `*-fuzzy1`): plain
AND of the two phrases 1878; tight ~1 1836, ~200 571; spaced ~1 1836
(three filter rows); no proximity reading of any operand form. Counts
FALL as N grows, all below the AND: the opposite of proximity. "N
matched as an AND-ed term" is inference only (shown by x_query for the
spaced form, not the tight). Both refused forms ARE documented
(help.openalex.org/api/searching, read 2026-12-06: "join two quoted
operands with `~N`" -> "within `N` words of each other, in either
order"; "Append `~N` to a term to allow up to N character edits"); they
are refused because the recorded answers contradict the documentation,
not because they are undocumented. Wording kept to the evidence:
"OpenAlex documents proximity between two quoted operands, but its
answers on 2026-12-07 did not behave so" -- never "treats it as AND".
A `~` after a term without a letter (`10~20`) has its own message
(`OPENALEX_NUMBER_TILDE_REFUSAL`): no recording shows it. The
refusals' numbers are hand-copied; `test_every_number_of_a_refusal_is_a_recorded_count`
checks each against the recording it describes. The refusal runs
before the exact search is named, so a refused wildcard query gets no
notice. `sessions grep` searches a phrase with `~N` as the phrase
(`phrase_body`; its span ends after `~N`, not at the quote) and warns
on stderr that the `~N` is not applied locally (`--near`). Fuzzy (refused, with and without --exact):
`search` exploitable 7,023,657 vs exploitable~1 10,173 (fewer, not
fuzzy-like); `search.exact` 135,152 vs 169,593 (more; might work with
--exact, not supported). Not
verified: that hits satisfy the proximity; `sessions grep --near`
counts words itself. Lint: unreadable + `provider-code` finding for
every provider whose registered instance has `CHECKS_TILDES`
(`tilde_refusal_findings`); `phrase-proximity` feature listed only
where the Phrase cell names `"..."~N` (`PHRASE_PROXIMITY_CELL`,
`ProviderSyntax.phrase_proximity`: OpenAlex and, since #551, S2, whose bulk
search documents `~N` as the term distance after a phrase and the edit
distance after a word, providers.nw `sec:s2-operators`; documented, never
tried). An unreadable `word~N` gets s2's `edit_distance` fact as a
`provider-documentation` finding (`edit_distance_findings`).
Tests: query.nw `TestOpenAlexTildes`, `TestQueryTokens`; providers.nw
`TestOpenAlexProximity` (replays, refusals, a test reading the
recordings the refusal cites, integration drift test).

## Semantic Search Check (#136)

A keyword search's record cannot show what it missed; a search by
meaning can check it. `OpenAlexSemanticProvider` (`openalex-semantic`,
providers.nw `sec:openalex-semantic`; limits from
https://help.openalex.org/api/semantic-search/: 50 results, 1 request/s,
1,500 characters, the cap of `search=`
(https://help.openalex.org/api/searching/; the first page says 2,000, #1049), one search parameter per request) is one
request `pyalex.Works().similar(q).get(per_page=min(limit, 50))`, no
paging (`limit` 0 → 50). `default_enabled = False`, `MAX_LIMIT = 50`,
`RANKED_LIST = True`, quota group `openalex`. It refuses (failed, not
cached, via the inherited `search()` catch-all) any filter
(`not filters.is_empty()`) and any question over `OPENALEX_SEMANTIC_MAX_CHARS`
(OpenAlex refuses it or truncates it, and then the recorded question would
not be the one matched). It returns a `RankedPapers` (list subclass with
`scores` = `relevance_score` per rank and `fetched_at`, UTC ISO); that
is what the cache stores (`CACHE_VERSION = 3`), so a hit keeps the
original fetch time; `search()` sets `last_from_cache`. A limiter
refusal sets `last_error` (else it would read as 0 works).

- **Ranked, not a count.** `scholar.RANKED_PROVIDERS` (a test keeps it
  equal to registered providers with `RANKED_LIST`) and
  `is_ranked_provider()` (joined strings: ranked only if every part
  is); `hits_label(..., ranked=True)` → "top 50, ranked (not a count)"
  (failed/incomplete unchanged). Every call site passes `ranked=`;
  `sessions show` drops the "hits:" prefix for such records, and
  `sessions show -f json` adds `"ranked": true` to them (key absent
  otherwise).
- **CLI search** (`<<refuse what a semantic search cannot do>>`, right
  after provider names are resolved): with `openalex-semantic` it must
  be the only provider and the query ≤ 1,500 (exit 2); the limit is
  lowered to 50 before the search, so the record (and
  `prov found-via`) says `--limit 50`. Filters are refused by
  `<<refuse filters for a semantic search>>` right after the
  `SearchFilters` is built (`not filters.is_empty()`), so a new filter
  needs no change there, only in `SearchFilters.is_empty`.
- **`rq`** refuses `-p openalex-semantic` (exit 2) before asking for the
  question: its LLM writes keyword queries, mixes providers in one
  session, records a keyword search's limit and applies filters.
- **Audit table**: ranked records/rows are left out of the
  "Databases:" sentence and of `audit_search_shortfalls`; code `OA-sem`;
  `audit_semantic_sentence` adds `AUDIT_STRINGS[lang]["semantic"]` (en,
  sv) after it: "the 50 works" when every semantic record asked for the
  same number, "up to 50 works" (largest) when they differ or some do
  not say, "the works" when none does.
- **`scholar sessions check S [S ...] -s Q [-s Q2] [-k DOI|title-part]
  [-l N≤50] [-f table|csv|json] [-o DIR] [-b openalex|s2-snippets]`**:
  `-b s2-snippets` uses `SemanticScholarSnippetSearch` (providers.nw
  `sec:s2-snippets`; unregistered, name `s2-snippets`, own cache,
  `QUOTA_GROUP = "s2"`): one `/graph/v1/snippet/search` request with
  `limit=1000`, `fields=snippet.snippetKind`, reduced by
  `s2_snippet_works` to works (each once, at its best snippet, score
  kept) in a `RankedPapers`; snippets carry no DOI or year, so one
  `POST /paper/batch` (`CorpusId:` ids, `fields=externalIds,year`,
  through `fetch_paper_batch`, see "DOI lookups in batches") fills them
  in; if it fails, nothing is cached and `last_note` ("... matched by
  title and first author only") appears as `note` in the check's
  text/JSON/evidence (`check_note`). The 1,500-character question limit
  applies to `openalex` only. Per question one
  provider search (quota pre-check → failed with the limiter's reason),
  then `review.check_against_sessions(papers, sessions, known)` →
  `(CheckRow[], KnownRow[])`. `session_match_index` keys: `Paper.id`
  (not for a DOI-less untitled paper), version-link DOIs
  (`preprint_versions`/`published_versions`) and
  `audit_work_key` when its title is non-empty, plus the title alone
  for a session paper without authors; `matched_by` `doi`,
  `title+author` or `title` (a session paper without authors records
  `title` on every title key, #152). A title match is dropped
  (`_plausibly_same_work`) when both papers have different DOIs not
  joined by a version link, or both years are more than 1 apart.
  Buckets per decision: bearing = kept by the audit rule
  (`audit_reason` order `AUDIT_ORDER_CITED`: a keep a human made or
  confirmed that holds more than notes and no adjacent or off-topic
  category, #773) or supports/qualifies; adjacent; other topic;
  excluded (discarded with a bearing or no category: status wins, #89);
  unclassified (no category, pending or LLM keep included). Across
  sessions the most relevant wins (`CHECK_BUCKETS` order: bearing >
  adjacent > unclassified > other topic > excluded); the per-session
  list shows every view. `check_tally(rows)` gives the per-question
  line "N works: x bearing, …". `--known`: exact DOI if it normalises
  to `10.`, else case-insensitive title part (empty → exit 2); a known
  study not returned is still looked up in the sessions. Exit 1 for a
  missing/unreadable session (before any request) or a failed
  question; usage errors exit 2. Strictly read-only (test: session file
  byte-identical). Each question records `check_date` and `source`
  (`fetched <t>` / `cached, fetched <t>` / `cached (date unknown)`,
  never the check date as fetch time). `-o DIR` writes `<n>.json`
  (question, provider, limit, check_date, source, error, the works as
  `Paper.to_dict()` plus `rank` and `relevance_score`) and `<n>.txt`
  (the table-format text).

## Error Handling

All providers still return an empty (or truncated) `list[Paper]` on errors,
and no exceptions propagate to the CLI — but a failure is no longer
silent. A provider resets `last_error = None` first thing in `search()`
(before the cache lookup) and sets it to a short reason on every failure
path, which is also every path that declines to cache; a retrying
provider sets `last_retries`. `Search.execute` (and `rq`) read them via
`provider_outcome()` (Mock-safe) onto `SearchResult.error`/`retries`, and
the search output (`# Results: failed (...)` in CSV, the table, JSON),
`sessions show` ("Queries by provider:") and the report's provider table
show "failed". S2 and IEEE set the generic `SEARCH_CUT_SHORT` in the
`cacheable=False` branch when an HTTP request failed (not when a redirect
to another host was refused for the key's sake, #992, or led nowhere,
#1007: `network.RedirectFailed`); every other failure has its reason
(WoS: always, from `_tier_failure`). A new provider should give reasons.

**No false zeros (#921, providers.nw `sec:unreadable-answers`,
`sec:no-false-zeros`).** A zero is recorded only when the service said
it. Four pieces, all shared:

- `search_failed(provider, failure)` records why a search ended:
  `RateLimited`/`PagingIncomplete` give `.reason` (not logged again),
  anything else is logged and gives its redacted text. All providers'
  searches use it, but for OpenAlex (`_failure_reason`, same rule plus
  its refusals) and WoS, whose tiers also serve lookups and keep the
  reason in `_tier_failure`.
- `answer_object(response)` (a JSON object, else `UnreadableAnswer`) and
  `require_an_answer(records, total)` (neither records nor an int total
  = `UnreadableAnswer`, "the service answered with something that is not
  a list of results", with "(HTTP 200, text/html)" when it is no JSON),
  called for EVERY page. OpenAlex: `openalex_answer()` around pyalex; it
  turns only errors raised while an answer is READ (`raised_reading`, by
  the traceback), not a KeyError of our request code or pyalex's
  ValueError for a bad `per_page`; the cause is logged at `-vv`.
  `short_answer_reason` says the same for zero works without a total.
  Seen: true zeros with a total from S2, WoS, IEEE, Scopus, OpenAlex
  (records with total 0, set only from the field) and arXiv (asked
  2026-12-23) and DBLP's SPARQL service (same day). NOT seen: HAL, the
  S2 snippet search; if one leaves
  the field out, its true zeros read as failed and are asked every run.
- A page that fails after others keeps them: `N, incomplete (reason)`,
  in DBLP and HAL through `PagesCutShort` since #921 (they dropped them),
  and in WoS when the Starter fallback brings fewer.
- `last_answered`: `start_answer` sets it False, `cache_answer`,
  `answer_from_cache` and `answer_taken` set it True.
  `scholar.provider_outcome` (every caller of a search reads it) turns
  "no error and `last_answered` is False" into a failure, with the
  limiter's reason while it refuses, else `NO_ANSWER`. So a path that
  forgets `last_error` fails instead of giving 0; a whole answer that is
  not cached must call `answer_taken`.

**Pages without their list (#1007, providers.nw
`sec:pages-without-a-list`, with the table of every paged reader).** A
page of status 200 without its list is an unreadable answer, on a chain
too, not the last page: S2's readers all go through `s2_page(data,
total=None)` (`[]` only when the total is 0), OpenAlex's references are
read inside `openalex_answer()`, and WoS's one-page citing works and
references through `wos_only_page`. Papers of the pages before are kept,
`N, incomplete (reason)`. `TestPagesWithoutTheirList` runs every chain at
the HTTP adapter.

**Lists that the publisher withholds (#1007, providers.nw
`sec:s2-withheld`).** S2 answers 200 with `data: null` and a notice
("... elided by the publisher: {'references'}.") for many papers'
references, fewer citations (three public GitHub projects report it, named
in the prose; no recording of ours). Until #1007 that was a cached 0.
`s2_related_page(data, relation)` raises `ListWithheld` when the page has no
works and `s2_withholds` finds a notice naming THIS list in any string
outside `data` (its place is undocumented): "the publisher withholds this
paper's references from Semantic Scholar", a failed answer, not cached,
logged at info, not asked again in the run. Empty lists cached by older
versions are not believed: S2's new ones are under `(relation,
S2_EMPTY_LISTS, id, limit)`, and the enrichment cache names its own in
`found_empty` (`EMPTY_LISTS`, enrich.nw).

`TestNoFalseZeros` runs every registered provider (plus `s2 bulk`, `wos
expanded`, `scopus standard`) through `Search.execute` with real
`requests` answers; a new provider needs rows in `ZERO_ANSWERS` and
`FIRST_PAGES` or fails. S2's total is approximate by its documentation,
so its "0 of about 3" stays a zero.

arXiv (`sec:arxiv-unreadable`): `arxiv` 4.1.0/4.1.1 (same `_feed.py`)
gives an empty feed with total 0 for an empty body, text, HTML and a
feed without `totalResults`; a `malformed` feed never has results there.
`PacedArxivClient` keeps the body (`KeptAnswer`, on a copy of the client
per request) and reads the total from it (`arxiv_total`): an empty first
page without a stated total = `UnreadableAnswer("arXiv")`; papers
without a total are kept, incomplete (`ARXIV_NO_TOTAL`), not cached; the
manual's error feed (`/api/errors#`) = `ArxivSaysError`, not retried;
0 results of a total above 0 = `PagingIncomplete`, retried.
Scholar pages itself (`PacedArxivClient.page`, `ArxivReading`): after
any failure the same place is asked for again, `MAX_RETRIES` = 5 times
at most, counted anew for each page; after a 5xx (`sec:arxiv-pages`,
#928) by half the page, 100, 50, 25, for the rest of the search.
arXiv's relevance order moves between requests (`sec:arxiv-overlap`,
#931): a page begins `ARXIV_OVERLAP` = 10 places before the end of the
last, doubles go by arXiv's id, and after each page the entries (undated
ones included, from the body) are counted against the places read; a gap
is looked for once, by a page around that border, and what it finds goes
to its place in the order. What stays missing, and entries without a date,
go to `not_cached` and so into every label (`hits_shortfall`; under a year
filter with the numbers from before it). An answer that lacks only undated
entries is cached with that reason (the fact `lacks`, #934); one with lost
papers is not cached. It
is an error, for `sessions retry`, only if arXiv's total changed meanwhile
or more than max(2, min(10, 1 %)) papers were lost. If the year filter then
leaves nothing, `last_incomplete` makes it "0, incomplete (...)", not
"failed" (search-records.md). A page after the last one read that stays
empty at all attempts is taken for the end of the list when no more than
that many places are left (`ArxivReading.ends_here`; "the last N places of
arXiv's list stayed empty"), and only if it was asked for at `_reached`:
an empty page over places read before (the overlap, or a page that went
back) is a fault and an error, however few are left. A 5xx at place `ARXIV_MOST_RESULTS` = 30,000 or later (the
manual's limit) ends incomplete with "so make it narrower"
(`sec:arxiv-deepest`). A query of more than `ARXIV_LONG_QUERY` = 800
characters begins
with pages of 50 (`sec:arxiv-long-query`, five requests measured with
`doc/eval/provider-pages/arxiv_length.py`); when it fails with a 5xx all
the same, its reason names the length and the advice of
`two_queries_for()` (`sec:arxiv-long-failure`, #890), which the lint's
`long-query` finding gives beforehand. Whether the other providers
that page by places (S2 relevance, WoS, Scopus, IEEE, OpenAlex without a
key) keep their order is not measured: `doc/eval/provider-pages/order.py`
does it, 6 requests each; DBLP keeps it. A page of known papers
is asked for in another size; `ArxivReading.spent` bounds the pages.
Cache keys end in
`ARXIV_OVERLAP_KEY`; older answers are served only if they were one page. An unreadable answer (any page) is asked again ONCE, and over all
searches of the process only once until arXiv is readable again
(`_unread`), so the preprint fallback does not double its requests; one
that says "Rate exceeded" starts the cooldown of a 429. A search waits out
a short cooldown, as every provider's does
(network-cache-ratelimits.md); else a 429 and the limiter's refusal of
the retry read "rate
limited (HTTP 429); not asked again: in a cooldown, resets ...";
`last_retries` counts repeats that were sent. The lookups of
arXiv, IEEE, Scopus and S2 (single and batch: `_looked_up_paper`, an
object with neither `paperId` nor `title`, #925) treat an unreadable
answer as failed; arXiv's and
IEEE's used to cache it as "not held". An entry's DOI without a journal's
is `utils.arxiv_doi_from_url` of its URL, never a cut of our own: a split
at the first "v" gave all of the old archive solv-int one DOI (#933); a
cached answer with that DOI (`has_cut_arxiv_doi`) is asked for anew. IEEE is not asked for the same DOI
again in the process (`_unread_lookups`, with the reason). `--year` is
applied to arXiv's results after reading them: its `submittedDate` filter
is documented, but not which version's date it means, so it waits for a
live check (`sec:arxiv-years`, #925). arXiv's error feed for an id
stays "not held", cached. The code needs `arxiv>=4.1.0,<5`.

DOI lookups (#259, providers.nw `sec:lookup-outcome`): every
`get_paper_by_doi` (S2, OpenAlex + subclasses, IEEE, WoS, arXiv,
Scopus; DBLP and HAL have none) resets `last_lookup_error = None`
first thing (its own attribute, so a lookup never overwrites a
search's `last_error`) and sets a reason on every uncached failure
path; an answer (record, 404/empty result, cache hit, arXiv's instant
"not an arXiv DOI") leaves None. Reasons are worded once in
network.nw (`sec:request-failure-reason`): `http_status_reason` ("rate
limited (HTTP 429)", "HTTP 503") and `request_failure_reason`
(`RetryError` -> `RETRIES_SPENT`, connection/timeout -> "connection
failed (SSLError)", other `requests` exceptions -> class name only,
since their text quotes the URL with DOI, key or address; anything
else, e.g. the `OSError` "Could not find a suitable TLS CA certificate
bundle, ..." -> its text, redacted, one line, <= 120 chars);
`providers.lookup_failure_reason` adds the limiter's reason for
`RateLimited`. WoS: each tier keeps the caught exception's reason in
`_tier_failure` (reset at the tier's start); the lookup records it,
`SEARCH_CUT_SHORT` only as fallback (searches record it too, #921).
arXiv's `UnexpectedEmptyPageError` ->
`ARXIV_EMPTY_PAGE` (its text quotes the URL). A third outcome,
*declined*, goes to `last_lookup_declined` (reset first thing too;
`last_lookup_error` stays None): keyless IEEE/Scopus/WoS (reason names
the variable) and Scopus without COMPLETE, under `SCOPUS_VIEW=standard`
or after the 401 view refusal (`_lookup_declined_reason`). Declining is
not failing: off campus Scopus would otherwise make every paper
"failed" and every run say "run again". `UnpaywallClient` and
`CrossrefClient` keep `last_lookup_error` the same way (module
`last_lookup_error()`). Both attributes hold a value per thread
(`LookupReasons` of utils.nw, `sec:reasons-per-thread`, #1007): a class with
`get_paper_by_doi` takes them from there, and the caller reads them in the
thread that asked, right after the call (another thread sees None, which reads
as an answer). OpenAlex's `last_title_search_cut` likewise. The warning lines
of the two clients log the exception through
`network.redact_secrets`. Enrichment reads both attributes Mock-safely
(`enrich.lookup_error`/`lookup_declined`, only a non-empty str counts).

**A lookup answers with the work under the DOI, or None (#386,
providers.nw `sec:lookup-answers-doi`, table `tab:doi-lookups`).**
Enrichment stamps the asked DOI on a DOI-less answer before
`merge_with`, so it cannot catch a wrong DOI-less work (that is how
IEEE stored a standard under the text `10.`; reproduced in
`TestEnrichmentGetsNoOtherIEEEWork`; an answer under another DOI was
already refused by the merge). The stamp stays (S2/OpenAlex answers by
identifier may lack the field); the check is in the providers whose
lookup is a search: `work_under_doi(paper, doi)` (`Paper._normalize_doi`
on both; no DOI = not the work) in IEEE (free text over "all
configured metadata fields and abstract text"), WoS (`DO=`, one record)
and Scopus (`DOI("...")`, a loose phrase: punctuation ignored). IEEE
(`max_records=IEEE_DOI_LOOKUP_PAGE`, 25) and Scopus (`count=MAX_LIMIT`,
25) ask for a page in their one request and take the first record that
passes; a miss (cached by IEEE) only when none does. WoS's
`_get_uid_for_doi` (the UID behind `sessions chain`/TUI citations)
applies the same check through the tier's converter: a record under
another DOI or none gives no UID, so the chain answer fails with
`WOS_NO_RECORD_FOR_DOI` (`TestWosUidChecksTheDoi`); an answer without a
record or a total, or with a total above 0 and no readable record
(`_whole_or_short`, as in the search), is a failed lookup, in both tiers
(#1007). The Expanded
converter reads only identifier type `doi`; which other types carry a
DOI is undocumented (swagger lists none), so a record with only e.g.
`xref_doi` is now refused: left until a recorded record shows one. By
identifier, no check: S2, OpenAlex (+ subclasses), arXiv (stamps),
Crossref (builds with the DOI), Europe PMC (already compares the
record's DOI). IEEE also declines (`IEEE_NOT_A_DOI`, no request, no
cache) a text failing `looks_like_doi` (`pdf.DOI_PATTERN` after
normalization, imported lazily; `www.doi.org/...` and subdivided
registrants like `10.1000.10/x` fail, shown as "not asked" in the
enrich tally; `_normalize_doi` deliberately unchanged), and turns a
wrong work found in its cache into a miss without a request. IEEE's documented `doi` search parameter (Metadata_API_details,
read 2026-12-02) is untried; the request stays the quoted `querytext`.
Scopus's exact phrase in braces (suggested in review, undocumented
here) is likewise untried: the thing to try with a live check.

OpenAlex (#150, #151): a limiter refusal sets `last_error` to its
reason; a refusal or failed request after some pages keeps those pages
(`PagesCutShort` from the paging loop → `N, incomplete (reason)`,
uncached). What counts as a cut: `OPENALEX_PAGE_REFUSALS` =
`OPENALEX_CHAIN_REFUSALS` (limiter, `RequestException`, pyalex
`QueryError`; the last was missing before #332, so a keyless cursor's
401 on page 2 dropped page 1 and failed the search; keyless now pages by
number, so the catch guards a key refused mid-walk) + `PagingIncomplete`.

**Paging to the end (#332, providers.nw `sec:openalex-paging`).**
pyalex 0.21's `paginate()` defaults to `n_max=10000` and ends the
iteration there exactly as at the last page: unlimited searches stopped
at ~9,9xx of 24k-39k with no mark. Now one generator,
`_openalex_pages(works, page_size)`, serves the search and the citing
works: limiter before every request, `n_max=None`, cursor with a key,
page numbers without (help.openalex.org/api/paging, read 2026-12-04:
`page*per_page` <= 10,000; keyless cursor past page 1 = 401), raises
`PagingIncomplete(CHAIN_REPEATED_PAGE)` on a page of no new ids and
`PagingIncomplete(chain_page_cap_reason())` after `CHAIN_PAGE_CAP`
(1000) pages; it hands on an empty page (its `meta.count`) then ends.
Callers stop taking pages at limit/total (`_search_has_all`,
`_chain_has_all`), so no request finds the end. The search's limit
counts returned papers, its total counts DISTINCT OpenAlex work ids
(`W...`; id-less works one each), not `Paper.id`: a work repeated on
two pages must not stop the paging early, and works sharing a DOI or
title hash are distinct works (live walk 2026-12-04, keyed, `"pair
programming"`: 13,538 works = `meta.count`, 13,533 distinct
`Paper.id`s, 135 s, ~68 requests). Every work is still returned. A
total from a first page with `meta.timed_out` is not stopped at
(`total_to_reach` stays None). Keyless: page 51 at 200
answers 400 "Pagination error." / "Maximum results size of 10,000
records is exceeded..." (recorded 2026-12-04, `RECORDED_PAGINATION_REFUSED`)
→ "10,000 of N, incomplete (HTTP 400: Maximum results size ...; no API
key: set OPENALEX_API_KEY to page by cursor past 10,000 works)" (the
hint: `_key_hint`, 400 with `error` == `OPENALEX_PAGING_ERROR`); the
first total is announced with `cap=KeylessCap(10_000, "OpenAlex",
"OPENALEX_API_KEY")` when keyless, an `int` subclass, so listeners and
pinned tuples are unchanged, and `cli.large_total_notice` says
"OpenAlex's cap for clients without an API key; set OPENALEX_API_KEY to
fetch all of them, or give --limit N to take fewer". Pages that end
without an error short of the limit (papers) and the total (distinct
works) → incomplete "the pages ended at k of n works"; a page with
`meta.timed_out` (help.openalex.org/api/searching,
read 2026-12-04: 5 s, then count and results incomplete) → incomplete
"OpenAlex's search timed out on page p[ and m more], ..." (paging
continues; this reason wins over the count's; also when a limit was
met on that page: not cached, since the results within the limit can
differ when asked again). Zero works with such a
reason = recorded as failed (search records have no shortfall flag).
Tests: `TestOpenAlexPagingToTheEnd` (loopback, invented works, 10,300
by cursor, 10,000 + the recorded 400 by page number).

**Short answers of the other providers (#429, providers.nw
`sec:short-answers`).** The count rule is shared:
`short_answer_reason(works, limit, total, cap=None)` (None = whole:
distinct works >= min(limit, total), or works and no int total; no
works and no total = `UnreadableAnswer`'s text; else "the pages
ended at k of min(limit,total) works[: cap]"). The LIMIT is compared
with distinct works too (review of the first version: WoS Starter gave
75 papers of 50 works for `-l 75` and cached it as whole), so a
limited OpenAlex answer with a repeat is now short as well.
`DistinctWorks` counts by the service's id (None/"" one each). OpenAlex
uses both (its timeout reason still wins). WoS Starter (`uid`) and
Expanded (`UID` via `wos_record_key`), IEEE (`article_number`), Scopus
(`eid`), HAL (`docid`, HAL's documented unique key, added to
`HAL_FIELDS`; not `halId_s`) apply it to pages that ended without a
failure: not cached, reason in `last_error` (WoS/IEEE via
`_short_answer`, which `search()` records instead of
`SEARCH_CUT_SHORT`; HAL raises `PagesCutShort`/`PagingIncomplete` like
OpenAlex). WoS sets `_tier_failure` for DOI lookups worded "Web of
Science reported N record(s) but sent k". IEEE appends
"; IEEE's daily quota is in doubt: <quota_doubt>" (`doubtful_zero`) on
a day of refusals. WoS Starter asks every page with ONE size,
`min(WOS_STARTER_PAGE=50, limit)`, and trims the last page to the
limit: the API numbers pages (`page` of `limit` records), so a smaller
last page began earlier and repeated records. The other providers page
by offset and were checked: no such pattern. WoS/IEEE read the total
before the empty-page `break` (an empty first page announces its
total). WoS tiers compare with their own `answer_total`, not
`last_total` (lookups do not reset it). Documented paging caps (read
2026-12-05), each a `PagingCap(int)` (service, unit; `.words()` gives
"<service>'s paging cap of N <unit>; narrow the query or give
--limit"), announced with the first total (`first_total_known(cap=...)`,
`cli.large_total_notice` says "fetching the first N (<service>'s paging
cap; narrow the query to fetch the rest, or give --limit N to take
fewer)") and named in the reason: WoS Expanded `firstRecord` <= 100,000
(swagger; `wos_paging_cap()`, the page before is cut so exactly 100,000
records are reached); Scopus "5000 item total result limit without
cursor pagination" (dev.elsevier.com/api_key_settings.html; the wadl
only says "system-level default"; `scopus_paging_cap()`,
`SCOPUS_PAGING_CAP`, last count cut to the cap). Capped answers are not
cached (the cache keeps no reason). No cap stated for WoS Starter
(`page`), IEEE (`start_record` note "maximum results is 200" = page
size) or HAL (`rows` <= 10000, no `start` bound): none assumed. Tests:
`TestShortAnswerReason`, `TestWosShortAnswers` (Expanded on the
recorded citing pages; Starter's page numbering by a small fake),
`TestIEEEShortAnswers`, `TestScopusShortAnswers`,
`TestHALShortAnswers`, cli `test_a_paging_cap_names_the_service_and_no_key`.
`strict_replies` fails inside `requests.get` and providers swallow it:
assert call counts / `last_error`, never rely on it to fail a test. S2
bulk still checks only its safety cap.


**OpenAlex refusals (continued from "Paging to the end").** A refused
request that reaches scholar as an `HTTPError` records `HTTP <code>: <message>` from the JSON body (`message`, else
`error`; `openalex_error_message`, shortened to
`OPENALEX_REASON_MAX_CHARS` = 120), or `HTTP <code>` without one, plus
`; no API key: set OPENALEX_API_KEY` when keyless and the refusal is a
503 with OpenAlex's message in the body or a budget-spent 429;
`providers check` gives the same detail. Two refusals pyalex raises
itself as a `QueryError` before any `HTTPError`: a 400 whose `error`
mentions "query parameters" (the exception holds the body's
`message`) and a 401 whose `error` mentions "API key" (`error` plus
pyalex's "Did you configure a valid API key?"). Those record the
exception text, shortened, without the `HTTP <code>:` prefix. The
constructor sets `pyalex.config.retry_http_codes =
[]`: pyalex's default (`max_retries=0` with 429/500/503 listed) retried
nothing but turned those statuses into a `RetryError` without a
response, so no search ever saw a real 429 or 503 body. The per-paper
lookups (`get_paper_by_doi`, `get_preprint_locations`,
`get_pdf_locations`, `search_preprints_by_title`) hand an `HTTPError` to
`_note_http_error(e, during=...)`, so a 429 there starts a cooldown.

Keys in messages (#159): `network.redact_secrets(text)` hides the
values of `api_key`/`apikey`/`api-key`/`key` URL parameters and
`mailto`/`email` (personal data, #160, #259), in any case, and (#306)
the URL parameters `access_token`/`token`, the header/mapping forms
`api-key`/`api_key`/`apikey` (also with `x-` or `x-<vendor>-`, e.g.
`x-goog-api-key`)/`authorization` followed by `:` or `=` and a bare or
quoted value (scheme word Bearer/Basic/Token kept: `SECRET_HEADER`) and
any `Bearer <token>` (`BEARER_TOKEN`); in those two forms a value
counts only if it holds a digit or has >= `MIN_BARE_SECRET_CHARS` (16)
characters, so prose ("api_key: API key", "a bearer token") stays.
Idempotent: `[redacted]` is never redacted again. `check_provider` applies it to every health message; the
OpenAlex and IEEE (`apikey` in the URL) error logs use it. The OpenAlex
`/works` probe sends the key as `Authorization: Bearer` (documented,
as pyalex does); `/rate-limit` keeps the `api_key` parameter (the only
form documented for it).

**A missing key (#1049).** A keyed provider without its key sends nothing and
fails the search with `missing_key(VARIABLE, ...)` ("no API key: set
IEEE_API_KEY"), never `SEARCH_CUT_SHORT`; a lookup by DOI has the same words in
`last_lookup_declined`. Not cached. `TestSearchWithoutItsKey` goes over every
registered provider that is not available, so a new keyed one is held to it.

## Citation answers (`chain_answer`, #377)

providers.nw `sec:chain-answers`, `sec:openalex-chain`.
`fetch_related(doi, relation)` (the TUI's `G`, never `scholar enrich`;
`fetch_references`/`fetch_citations` were removed with #853) has limit
100 and merges the providers. It returns `RelatedWorks(papers, missing,
failed)`:
`missing` names each provider that failed, withholds, or whose works were
cut (`ChainAnswer.whole`, from `total` and `limit`; S2 gives no total, so
100 works of it read "100 (capped at 100)"), `failed` tells that one of them
failed and may answer another time (not: cut,
a full page of WoS, withheld, unresolved, no record),
`.note` is both, for `Paper.lists_short`. An empty list only when
a provider answered none and no provider failed (`sec:no-list-is-no-zero`); else `ListUnknown` with each provider's reason,
or its kind `ListWithheld` when the publisher's notice is the only failure:
the TUI says it, enrichment stores nothing (warning; info without a `fault`:
withheld, or no provider knows the paper, which S2 and WoS log as info too).
Each provider is asked through `chain_answer(..., limit)` (a limited call
leaves `related_fresh` alone). The TUI's `G` can ask for two papers at once,
and a chain runs beside it (`a`, `A`, #853), so the three `last_related_*`
attributes below and `related_fresh` are kept per thread
(`PerThread` of utils.nw in the mixin `RelatedOutcome`,
`sec:answers-per-thread`): set and read them in the thread that asked, right
after the call, and give a new provider with citation methods the mixin. Works with neither title nor DOI are no zero either.
"No record" (the three constants) is neither failure nor zero; a provider
that declines counts as absent. Works from one provider while another
failed are merged, with the failed one in `missing`. The providers include
OpenAlex (`SNOWBALL_PROVIDER_NAMES` = s2, openalex, wos, in that order;
wos only with the Expanded key). `chain_answer(provider, doi,
direction)` asks one provider with `limit=None` and returns
`ChainAnswer(papers, error, total, incomplete)`; `.label()` =
`hits_label(..., incomplete=)`. Providers report via the tolerant
`last_related_error` / `last_related_total` / `last_related_shortfall`
(all cleared by `chain_answer` before the call;
`NotImplementedError` and escaped exceptions = failed). FAILED only
when a request failed/was refused and no work came: a shortfall
(records left out, pages ended early, every request answered) is set
with `note_chain_shortfall(provider, reason)`, and `chain_answer` reads
`incomplete` when the final error equals `last_related_shortfall` (a
later failure overwrites it and reads failed); so "0 of 1, incomplete
(...)", never "failed". Used by OpenAlex (pages ended, unresolved ids)
and WoS (pages ended, distinct short, untitled). Stored outcome
(review.nw `chain_outcome`) gets `"incomplete": true` only when hits 0;
`chain_outcome_failed` is the one failure test (the command's "Every
answer failed; nothing was saved"). A long answer is announced once after its
first page: `warn_of_a_long_chain_answer` logs WARNING (stderr in the
CLI) "wos: 56,691 citing works reported for <uid>: about 567 requests"
when ceil(total / page size) > `CHAIN_LONG_ANSWER_REQUESTS` (10: five
seconds at WoS's 2/s); called by WoS (`RecordsFound`) and OpenAlex
(citing `meta.count` / page size, references ids / batch), only with
`limit=None`; S2's related pages carry no total, so S2 says nothing. `chain_answer`
sets `provider.related_fresh` for the call: S2 and WoS then do not READ
their cached related answers (they still write them; `fetch_related`, i.e.
the TUI's `G`, reads as before). `Chain.ask` calls `start_chain_run`
first (OpenAlex `forget_chain_sources`). Every paging loop stops as
incomplete at a page with no new id (`CHAIN_REPEATED_PAGE`) and at
`CHAIN_PAGE_CAP` (1000) pages (`chain_page_cap_reason`). S2:
`limit=None` pages by the response's `next` (#505: absent = the
end, also after a full page; present = continue from it, also after
a short page; swagger "Absent if no more data exists", confirmed by
the recording of 2026-12-06; an empty page with `next`
(`S2_RELATED_EMPTY_PAGE`) or a `next` that is not an int at or past the end of the page
(`S2_RELATED_BAD_NEXT`) is incomplete, not cached; fixtures
`tests/data/s2`; lists cached under the old short-page rule are kept, the key
has no version, because on the recorded answers both rules agree), in pages of 1000
(`S2_RELATED_PAGE_MAX`, swagger "Must be <= 1000", #499; a limit
below 1000 is its own page; a 400 whose JSON `error` says "exceed" and
"maximum size" (swagger Error400: "Response would exceed maximum
size....", `s2_size_refusal`) on a page above 100 is asked again in
pages of 100, any other 400 is one failed request, and a refused
request is no page of `CHAIN_PAGE_CAP`; the last page asks only what
the limit leaves; cache keys hold the limit, so entries for the limits
None and 100 hit as before; size of a 1000-page with abstracts
not recorded); a 404 reads as
`S2_RELATED_NOT_FOUND` (failed) and is NOT cached; a 404 on a LATER page
is `HTTP 404`, incomplete, not cached (#1007).
WoS (#394, `sec:wos-chain-paging`; Expanded swagger read
2026-12-02: `/citing` and `/references` page by `count` 0-100 and
`firstRecord` 1-100000, `QueryResult.RecordsFound` is the total, no
cursor): `limit=None` (`_all_wos_related`/`_wos_related_pages`) asks
pages of `WOS_RELATED_PAGE` (100) by `firstRecord` until the records
reach the first page's `RecordsFound` (no request past it), or a short
page ("the provider's pages ended at k of n" if below the total). A
first page without `QueryResult.RecordsFound` = FAILED
(`WOS_NO_RECORD_COUNT`), records dropped, not cached. Pages reaching
the total with fewer distinct records = incomplete "k distinct records
of n: the service's list moved between pages", not cached. Stops on
repeat (key = `UID` only; records without a UID are never duplicates,
all kept), at `WOS_FIRST_RECORD_MAX` (100000, the documented firstRecord
bound: "stopped at record N: Web of Science takes no firstRecord above
100,000", checked before the cap, which it equals at 100 a page), the
cap, a failed page (kept, incomplete); cached under
`(endpoint, uid, None)` only when whole. References without a title are
dropped as before and, with no limit, said as a shortfall ("k of n
cited references have no title and were left out"; a limited call says
nothing). A limited call (TUI, enrich) is one
page as before: a full page of 100 is `WOS_PAGE_FILLED` (also from the
cache). No UID = `WOS_NO_RECORD_FOR_DOI`, but the request's own reason
when the lookup of the UID failed (#1007). Starter: NotImplementedError
(failed). Tests `TestWosChainPaging` replay two recorded citing pages
(2026-12-02, source 10.1038/nature14539, RecordsFound 56691, trimmed to
3 records, page size patched to 3) with `strict_replies` and real
`requests.Response` objects; the references pages are hand-built.
OpenAlex: source
by DOI (memo per provider instance, not persisted), citing works by
`filter=cites:W...` through `_openalex_pages` (above; a keyless
cursor's 2nd page answers 401 "API key required for cursor paging",
recorded 2026-12-01), stops at
`meta.count`; pages that end before it = incomplete "the provider's
pages ended at k of n"; references = `referenced_works` resolved in
batches of `OPENALEX_CHAIN_ID_BATCH` (50) via `Works()[ids]`, fewer
works than ids = incomplete "k of n referenced works could not be
resolved"; a refused page (`OPENALEX_PAGE_REFUSALS`) or batch
(`OPENALEX_CHAIN_REFUSALS`, incl. pyalex `QueryError`) = incomplete; 404 = `OPENALEX_CHAIN_NOT_FOUND`. Answers
are not cached. Tests replay the recording (`TestOpenAlexChain`, with
`openalex_strict_replay`, which fails a request past its replies; the
S2 paging tests use `strict_replies`); parts are assembled from it
(numbered-page `meta`, other counts; page 2's work), said in the prose.

## Provider Health Checks

Because search errors degrade silently, `scholar providers check` probes each
provider with a one-result request and reports
`ok`/`key rejected`/`rate limited`/`http error`/`network error`/`not
configured`. Exit code is 1 iff a *configured* provider fails — usable as a
pre-flight gate before a big search. `--offline` skips the network probes.
Implemented as `check_provider()`/`classify_check_response()` plus a
per-provider optional `check()` method in `providers.py`.
`classify_check_response(..., expect_json=True)` turns a 2xx body that is
not JSON into `http error` "non-JSON response (HTTP 200, text/html)"
(`non_json_reason()`); every JSON probe uses it (DBLP, Scopus, S2,
OpenAlex and its preprint servers, HAL, IEEE, WoS); arXiv's Atom probe
needs a feed with a total instead (`arxiv_total`, #925), and reads "Rate
exceeded" as rate limited. DBLP's probe asks the SPARQL service's text index
for one title; without it `ok` with a message (searches are slower).
S2's probe (#441): with a key and a search answer of ok it also looks up
`S2_CHECK_DOI` (10.18653/v1/N18-3011, S2's own paper, `fields=title`)
with the key (`_check_lookup`); a 429 there is `rate limited` "search
answers with S2_API_KEY, but a paper lookup with it got HTTP 429: the
key may be throttled for lookups ..." (not a failure, exit 0) and is
NOT passed to `record_response` (it would pause all of S2, persistently,
for a minute); other refusals read "paper lookup: <classifier message>".
Without a key, one request as before (`TestS2CheckProbesALookup`).

## DBLP: titles through its SPARQL service (#94)

`DBLPProvider` (providers.nw `sec:dblp`) asks
https://sparql.dblp.org/sparql (QLever, public beta, no key, data synced
daily) by POST (`network.post`); nothing of scholar's goes to dblp.org,
whose search API answers programs with a robot check since Sep 2026
(never try to pass it). Titles only: DBLP has no abstracts.

**Query.** `dblp_condition(query)` walks the tree of `read_query` into
`("and"|"or", parts)`, `("not", part)`, `("term", [TitleWord])`. A word
is a run of Unicode letters and decimal digits, whole, any case, not
stemmed (`attack` does not match "attacks"; the old API matched
prefixes; `lint` says so once per query, `last_via` = `DBLP_VIA` in the
record, and the report and audit caption name it, `dblp_note`);
`word*` is a prefix; a phrase or hyphenated word is its words
in a row; accents count; a `+`/`#` after a word and a `.` before one are
matched as written (C++, C#, .NET). Refused (`DBLPQueryRefused`, "not
sent: ...", recorded as failed, no request; `scholar lint` shows it
through `dblp_refusal`): unreadable queries, field codes of any database
(`author:` too), proximity, other wildcards, a term without a word.

**SPARQL.** `dblp_sparql(condition, restrictions, count, offset,
by_index)`. The text index (`ql:contains-word`, `title_candidates`)
narrows, `FILTER(REGEX(LCASE(?title), ...))` (`title_filter`) decides:
the index alone finds too much (phrases, C++, prefixes ignore accents).
**Never REGEX's `"i"`**: the index lowers with the function that is
SPARQL's LCASE (QLever's source), RE2 folds more (µ = μ, ϵ = ε), and the
index missed 777 of 3,709 titles for four Greek letters. Words are
lowered with `str.lower` (equals ICU's on every letter,
`doc/eval/dblp-index/lower.py`); the dot that a lowered İ leaves
(U+0307) is part of the word only after an i, else a separator
(`WORD_START`, `AFTER_I`);
`LOOK_ALIKES`/`spellings` ask for both spellings of a word with one such
letter, in index and filter alike. Counts agree in 21 of 22 queries
(table `tab:dblp-index`, 2026-12-23; one filter ran out of time). One request
gives the total (no total row = no answer), a page and a row that proves the index answers
(`?indexed`, `DBLP_INDEX_WORD`). Total 0 without that row, or a query
error of the service: asked once more by the filter alone (all 8.9
million titles, about 10 s per AND-ed group; the service stops a query at
30 s), with a warning. Without an index QLever gives no rows and no
error, so never drop the `?indexed` check.

**Injection.** Only letters, digits, `+`, `#` and our own constants
enter the SPARQL, for query and venue alike (`TitleWord`); there is no
escaping of a person's text to get wrong. SPARQL decodes `\uXXXX`
before it parses, so an escape is no protection. Keep it so.

**Filters** (`dblp_restrictions`) stand beside the whole condition: year
(numbers), venue (part of `publishedIn` or of the stream's title), types
(`DBLP_CLASSES`; preprint = Informal). The venue's OPTIONALs must come
after `?work` is bound, else the service joins everything (timed out).

**Pages.** 1000 works a request, `ORDER BY DESC(year) work`
(`ORDER_DATE`), `DBLP_CAP` = 20,000 works, told as incomplete;
`sessions retry --incomplete` does not run such a search again.

**Errors.** `_answer` sends every query, `check`'s too. QLever sends 429 for its own time-out, with a JSON
`exception`: `DBLPQueryFailed`, not retried, no cooldown. A 429 without
one is throttling: waited out up to `DBLP_MAX_RETRIES` times, then a
cooldown of its `Retry-After`. The cache key ends in `DBLP_SEARCH_KEY`,
so the old API's answers (false zeros) are never served.

**Records.** Fields and ids as the old API's: the title keeps its final
full stop (it is part of DOI-less ids), DOI = the primary page's.
Venue of proceedings in a series: the series only (was name; series).
Recordings: `tests/data/dblp/`.

DBLP author names carry homonym numbers (`Wei Wang 0001`); `_convert_work`
drops a trailing space + exactly four digits
(`utils.strip_dblp_homonym_number`), else the number becomes the
surname in cite keys, `audit_work_key` and the legacy hash id (#120).
At session append `review.py` strips it from incoming papers too
(old records and imports may carry it) and reconciles entries stored with
it like Scopus's surname-first ones (`homonym_free_id()` +
`record_rename`, keeping decisions; notes stay under the old id and are
found through the rename, #495 phase 1).
Papers stored with the number and not re-run keep it (in their id,
authors and cite key, e.g. `00012014`); `audit_work_key` strips it
(#233), so their audit rows and possible copies meet the plain-name
copies; `cite_key_base` deliberately does not (keys already cited stay
put; changing it would need a `SYNTHESIS_CACHE_VERSION` bump).

## Scopus Empty Results

A Scopus search with no hits returns one placeholder entry,
`{"@_fa": "true", "error": "Result set was empty"}` with
`opensearch:totalResults` "0" (live shape). `scopus_result_entries()`
drops it (any entry with `error`, or `@_fa` "false"), so it is never
converted into an empty paper (#106).

## Scopus Views

Searching Scopus works from any network, but how much each result holds
depends on the *view*: the default (STANDARD) view has title, venue, DOI
and the first author only; `view=COMPLETE` adds abstract, author
keywords and the full structured author list, and Elsevier serves it
only to the subscribing institution's IP range or with
`SCOPUS_INST_TOKEN` (elsewhere: HTTP 401 `AUTHORIZATION_ERROR`; a bad
key is 401 `AUTHENTICATION_ERROR`, and `scopus_view_refused()` tells
them apart). COMPLETE caps pages at 25, which is `MAX_LIMIT` anyway.

`ScopusProvider._get_best_view()` asks for COMPLETE and, on refusal,
falls back to the default view for the rest of the process (one INFO
line, one wasted request). `SCOPUS_VIEW=auto|complete|standard`
(else `scopus.view` in the configuration file, `configuration.md`)
overrides: `standard` never asks, `complete` never falls back.
`providers check` reports which view it got.

The never-expiring cache is keyed by view and order (#303):
default-view results are `(query, limit, filters, "sort=relevancy")`
(`SCOPUS_ORDER_KEY`), COMPLETE results add `"COMPLETE"` after it; the
old 3-tuple / `"COMPLETE"` 4-tuple entries (newest first) are never
served and stay unused until `cache clear --provider scopus`; so old
sessions' Scopus re-runs cost live requests, and off campus a search
that the old standard-view entry used to serve (#139) now fails. COMPLETE results are served to everyone (unless
`SCOPUS_VIEW=standard`); default-view results only when COMPLETE is not
available, which a new process learns from one `count=1` probe
(`_complete_confirmed()`); a failed probe still serves the cache.
When it is served because the probe was inconclusive (HTTP 429/5xx/403,
a bad key, `RateLimited`, a network error; a *refusal* is the normal
off-campus case and silent, and so is `SCOPUS_VIEW=standard`), the
provider logs one WARNING per process naming the reason and the remedy
`scholar cache clear --provider scopus` (#139). The route (proxy or
direct) is deliberately not part of the key: what changes the data is
the view the route entitles, and that is already keyed.

`ScopusProvider.get_paper_by_doi()` (a `DOI("...")` search for one
page of 25, taking the first entry under the DOI, #386)
makes Scopus the *last* entry of `ENRICHMENT_PROVIDERS` (after the
abstract services `crossref`, `europepmc`, #260). It returns
`None` unless the COMPLETE view is served (the default view has no
abstract to add), and after one refusal it declines without a request,
so an off-campus enrichment run costs Scopus a single request.

Scopus writes names surname first (`Fares E.`), which made
`legacy_hash_paper_id` hash the initial. `scopus_authors()` uses
COMPLETE's `given-name`/`surname`, else `utils.given_name_first(name,
trailing_initials=True)`. Sessions that
stored the old form are reconciled at append in `review.py`
(`ids_put_right()` in `HeldWorks`), keeping decisions.

**One reading of a name** (#497, #949; utils.nw `sec:utils-surname-first`):
`given_name_first(name)` turns "Lewis, Ashley" and "Bosk, D." round, puts a
suffix last ("Smith, John, Jr." and "Smith, Jr., John" -> "John Smith Jr."),
drops a comma after a single word, and leaves bodies and what it cannot read as
written ("John Smith, Jr." too: nothing to turn round, and its key would
change). `clean_paper_text` applies it to every author of every provider at
ingest (Web of Science writes nearly all names so, OpenAlex some). Initials at
the end of a name without a comma are moved only with `trailing_initials`
(Scopus, `given_name_first_id`, textsearch's `compared_name`): for other
providers "John A." cannot be told from "Smith J.". The formula of `Paper.id`
is unchanged, so no stored id moves at a load: it takes the last word, "López"
of "Ana García López" and "jr." of "John Smith Jr." (known limit). The surname
that the comma set apart is kept in `Paper.surnames` for cite keys, the .bib
and comparisons (versions-copies-renames.md). `split_name_suffix` splits the
suffix off (`bibtex_names`, `compared_name`).

## Contact Email

`SCHOLAR_EMAIL` is the one contact address for every service that asks for
one: OpenAlex and Crossref (polite pools, optional) and Unpaywall
(mandatory). `scholar.utils.contact_email(*override_vars)` resolves it;
`OPENALEX_EMAIL` / `CROSSREF_MAILTO` still work as per-service overrides;
after `SCHOLAR_EMAIL` comes `email` in the configuration file
(`configuration.md`).
The overrides, like every provider key and Scopus's institution token,
are read through `utils.env_key(name)` (#852): the value stripped, a
blank one taken as unset. Before #852 S2's, IEEE's, Scopus's and WoS's
keys were taken as they stood (a trailing newline was sent, a key of
only spaces counted as configured); `TestKeysFromTheEnvironment` in
providers.nw covers each variable.
The test `conftest.py` unsets all three so unit tests never make live calls.
Read the address when a request is built, never at construction or
import (#241): the Crossref and Unpaywall clients are built at import
(`_client`), which pytest does while collecting, before the conftest
unsets anything, so a stored value was the developer's real address.
`CrossrefClient.mailto` and `UnpaywallClient.email` are properties
calling `contact_email` per request; subprocess tests
(`TestCrossrefAddressAtRequestTime`, `TestUnpaywallAddressAtRequestTime`)
import with a dummy set, unset it, and check the requests a loopback
server records. The OpenAlex providers still write the address into
`pyalex.config` at construction; the conftest resets it per test
(#160, `TestPyalexConfigIsolation`). Keys held by registered providers
are reset the same way (#174).

OpenAlex additionally reads `OPENALEX_API_KEY` (free key from
openalex.org/settings/api; ten times the metered daily budget). The
provider hands it to `pyalex.config.api_key` (sent as a bearer token);
the health probe sends it as the `api_key` query parameter; `conftest.py`
unsets it too.

## Provider Text Cleaning

`utils.clean_metadata_text` / `clean_paper_text` decode HTML entities,
strip inline tags (`<i>`, `<sup>`, …) and repair cp1252/Latin-1 mojibake
by a checked round trip; `clean_paper_text` also reads the authors' names
(`given_name_first`) and decodes LaTeX in title and venue (`clean_title_text`
= `clean_metadata_text`, then `latex_to_text`; #329): accents, letters, font
commands, escaped specials and dashes, by the allow-list decoder of the .bib
(`latex_text_pieces(..., keep_math=True)`, utils.nw `sec:latex-titles`). Math
stays as written, group braces go only from a title that is decoded, and a
title with any other command, `Children\'s` or `{0,1}` beside a command stays
as it is; the abstract is never decoded, an author's name is (`author_as_read`,
#987). Reading a title twice
changes nothing (tested on 3,000 random ones). bibtexparser's middleware and
bare pylatexenc cut "50% of ..." at the % and drop unknown commands. It never
changes the paper given: it returns a cleaned
copy, whose id is computed anew, or the paper itself when it is clean, so use
what it returns. Applied at ingest in `search_provider`, `add_found_work`
(before the session is asked for the work),
`ReviewSession.add_papers_from_snowball` and at the end of
`enrich_paper` (except an abstract an abstract service supplied in
that call, `clean_paper_text_except`, #260); the LaTeX escapers apply it too, for sessions recorded
earlier. Half a character (a lone surrogate, #885) becomes
U+FFFD in every field (`with_whole_characters`), a service's abstract too.
A DOI-less paper's hash id derives from the cleaned title, so a
record with markup ingested before this change gets a new id when it is
searched again.

## Query Structure and `scholar lint` (#379)

(`has_words`, which refuses a query without words: search-records.md.)

`query.nw` (`scholar.query`, no network; imports `scholar.providers`
for `SCOPUS_FIELD_CODES`, `SCOPUS_NUMERIC_FIELD_CODES`, `get_provider` and
`s2_hyphen_wildcard`) reads a query as stored. **The rows of
`scholar syntax`'s first two tables are data here**: `SYNTAX_TABLE`
(`ProviderSyntax`: marks `SYNTAX_YES/NO/IMPLICIT`, `wildcards` cell
text, `field_codes`, `proximity`, `spellings`, `documented` (named
facts of the provider's documentation: `fact(name)`); `boolean_notes`
(→ `notes`) and `other_notes` (→ `feature_notes`) are format strings
filled from `proximity`/`spellings`/`documented`). `syntax` renders
them (`syntax_boolean_cells`/`syntax_feature_cells` in cli.nw);
`TestSyntaxTablesPinned` holds the rows and fails on any cell
change, so a correction to a row is a deliberate change to both
`syntax` and the lint (s2's `~N`, #551; before: OpenAlex's Notes, #393; its
Wildcards cell `✓ * ? (exact)` and wildcards note, #412; its Phrase
cell `"..." "..."~N`, the stemming note's `--exact` and a proximity
note, #524). OpenAlex's
facts (help.openalex.org/api/searching, "Last updated December 1,
2026", read 2026-12-02): precedence NOT > AND > OR (shown, not used by
the reader: Scopus's tips page states OR > AND > AND NOT, change
announced for 2026), words side by side one AND group also beside OR
(`side_by_side`), a minus sign does not exclude a word (`minus`),
stemmed + stop words, kept only in a short quoted phrase of a title or
abstract search (the page's list names `title_and_abstract.search`, not
the parameter scholar sends; `search.exact` unstemmed), `wildcards`:
`*`/`?` as wildcards need `search.exact`; the stemmed search answered
400 on 2026-12-02 (`privac* AND phishing` by `search` and
`search.title_and_abstract`, `"smart* phone" AND privacy`, `educat*
technolog* school* teacher*`; quoted in providers.nw "A wildcard.",
their replay tests retired by #412), so such a query now goes to the
exact search (section "OpenAlex: a wildcard goes to the exact search"
above). Not every `*`/`?` is a wildcard: the
lint reads each by the page's rules (query.nw `sec:openalex-wildcards`,
`openalex_rule`/`OPENALEX_RULES`, `openalex_wildcard_places`,
registered as `PROVIDER_CHECKS["openalex"]`): wildcard ("is a wildcard,
so scholar sends the search to OpenAlex's exact search, which stems
none of its words: <rule>"; since the exact-search recordings of
2026-12-04 also a quoted phrase, alone or beside words, and a `*`
ending a word of 4+ words; fewer than 3 characters adds "so the exact
search may refuse it too"), punctuation (a `*`
at a word's start, after < 3 characters or doubled, in 2+ words without
AND/OR/NOT, and since 2026-12-05 a `*` after < 3 characters of the last
part of a hyphenated or slashed term there, `covid-19*`; "OpenAlex's
page calls ... punctuation there, not truncation, but scholar still
sends the search to OpenAlex's exact search, ..."), question mark /
lone `*` ("is not a wildcard, but scholar still sends ..."; every
reading has a finding now, since every one switches), or unsettled
("may be read as a wildcard, so scholar sends ... exact search": a
leading or doubled `*` where `*` stays a wildcard; a `*` inside a word
of 4+ words; a leading `?`; counts that differ when hyphenated terms
are split). `openalex_needs_exact(text)`: any `*`/`?` in the text
(readable or not). Words are counted between spaces, without
operators and pieces with no letter/digit, and also split at `-`/`/`.
The pinned-preprint providers switch too. **They have OpenAlex's row
and all its findings in their own name (#415)**: their class says
`SYNTAX_OF = "openalex"`, and `syntax_row(name)` /
`query_language(name)` are how the lint looks anything up by provider
(never `SYNTAX_BY_PROVIDER.get` or `name in IMPLICIT_AND` directly); a
check of `PROVIDER_CHECKS` takes `(structure, name)`. In the table and
for models `finding_messages` says once what several providers share;
the JSON has one finding per provider. OpenAlex's `~N`: see
"OpenAlex: `--exact` and `~N` proximity" above. `read_query(text) -> QueryStructure`: tokens
with spans (`query_tokens`: phrase, field in three shapes `=`/`()`/`:`
plus IEEE's `"All Metadata":` (a phrase directly before a colon, shape
`:`) and HAL's `title_t:` (underscores only in the names the tables list, so
`snake_case:x` is a word; HAL has a row in the tables since #975, query.nw
`sec:syntax-field-names`), Scopus `PUBYEAR > N` comparison, upper-case AND/OR/NOT/ANDNOT,
proximity names taken from the table, `NEAR/5` read as `NEAR`), a
recursive-descent parser (nesting bounded by `QUERY_MAX_DEPTH` = 100,
unreadable beyond, never RecursionError), then one wrapper (field +
parens or plain parens) looked into and the top-level groups. An
operand that is one field-coded or parenthesised AND level (ANDs +
optional final NOT; not when negated; doubled parentheses looked
through) is split into its parts, at EVERY depth (#378: one level only
broke `without_group`, e.g. `a AND (b AND (c AND d))` without a): groups
with `within` (spans of the operands split, outermost first),
`part_of` (property: the innermost) and `inside` (`TITLE-ABS-KEY( ... )`).
A comparison, or a YEAR field code (`YEAR_FIELD_CODES`: `PY` WoS,
`year` DBLP's web search, `PUBYEAR` Scopus, each with its source; the code nearest
the number decides) on a number or range (`PY=2020`,
`PY=(2018-2020)`, through one-item parentheses), is a group of `kind`
`restriction` (else `terms`; `TI=(1984)` is terms). Decisions: adjacent words/phrases are ONE
alternative (implicit AND holds for S2 bulk, DBLP (our SPARQL) and OpenAlex:
help.openalex.org/api/searching, read 2026-12-01, "Words not separated
by boolean operators are treated as AND");
lower-case operators are words; unreadable (reason, never guessed):
unbalanced quotes/parens, unknown syntax (S2's `|`, leading `+`/`-`,
trailing `~N` except directly after a phrase's closing quote, brackets, `=<>` in a word), operators that meet at one
level other than all-AND, all-OR, ANDs + one final NOT, or one
proximity; a NOT (AND NOT, ANDNOT) followed by several items (S2's
translation negates only the first); a parenthesis adjacent to a term;
a leading or trailing operator. `without_group(n)` (1-based, the base
of #378) cuts the original text (operator before the group; for group
1 the one after), wrapper kept; a part is cut among its operand's parts
(field code kept); ValueError for one group, a first unit before a
negated one, unreadable. `TestWithoutGroup` checks over
`WITHOUT_GROUP_EXAMPLES` and 200 seeded random queries
(`generated_queries`) that re-reading gives the other groups
(alternatives, negation, kind): add every new reading's example there.
`cut_units(within)` lists a split operand once per group (no merge:
it never changed a result).
A group's alternatives are an OR level's operands, else its content
inside parens/field, so they match when the group is left alone as a
wrapper. `lint_query(structure, providers)` → `QueryFinding`s (kinds
`unreadable` (followed only by the `minus`, `~N` and refusal findings, read
from the scanner's tokens: a leading `-` is what makes such a query unreadable;
`lint` prints them under the reason, exit still 1), `groups`,
`one-alternative` (not for restrictions),
`adjacent-or` (terms next to each other beside OR; with providers it
says which rows' `side_by_side` fact states the lint's reading and for
which "the tables of scholar syntax state no grouping": a statement
about the tables, not the providers' documentation),
`provider-documentation` (a `documented` fact: a character the
`wildcards` fact names is skipped by `not-listed` and read by the
provider's check, also inside phrases; a word or a quoted phrase
(`-"mice rats"`) starting with `-` where `minus` is documented), `hyphenated`,
`typographic-quotes`; per provider `not-listed` (a wildcard character
counts only where the row lists it, `$` before a digit never; a
comparison is a Scopus field code; lower-case and/or/not between terms
where the Notes say UPPERCASE), `phrase-and-proximity`, `implicit-and`
(`IMPLICIT_AND`: dblp, hal, openalex, s2 bulk, scopus; the last of each
page is quoted in query.nw `sec:adjacent-terms`; none for wos and ieee,
whose help pages refuse programs), `read-two-ways` (no provider: the
query goes to providers of both kinds, so their counts are of different
queries), `implicit-or`
(`IMPLICIT_OR`: arxiv, #991;
evidence: the title of arXiv's answer to the plain words on 2026-12-28,
`all:literate OR all:programming`, kept in query.nw's
`ARXIV_READ_PLAIN_WORDS`, 93,791 papers against 230 with `AND`; its manual
is silent, and a phrase beside a word was not asked; the row's fact is
`side_by_side_or`, which `adjacent-or` quotes as
"otherwise"), `provider-code` (`PROVIDER_CHECKS`:
the WoS provider's `_format_query` wraps a `TS = (...)` with a space;
S2's `s2_hyphen_wildcard` and DBLP's `dblp_refusal` refuse),
`stop-words` (s2, one for all quoted phrases with a word of
`QUERY_STOP_WORDS`, Lucene's default list, a guess at which words) and
`long-query` (arxiv, over `ARXIV_LONG_QUERY`), both reported by a review
in December 2026 and worded as seen, not as documented (#890,
`sec:seen-not-documented`; no automatic splitting; `stop-words` only when
fewer than two other words are left in the phrase ("learning by", not
"state of the art"); `long-query` also for openalex and the pinned servers,
there as documented: `search=` takes 1,500 characters
(`OPENALEX_SEARCH_MAX`), its exact and title-abstract forms have no such
limit, so none for a query with `*` or `?`; the advice
(`openalex_long_query_advice`) also ends the failed search's reason; and for openalex-semantic, whose
questions have the same limit and no other form),
`not-in-syntax`). `scholar lint
"Q" [-p P]... [-f table|json]` / `scholar lint -n SESSION` (current
records only, each query with its providers, merged records'
`merged_providers` each); default providers =
`get_default_providers()`; exit 0 with findings, 1 if a query is
unreadable or the session is missing, 2 on usage. `--count` (#898, cli.nw
`sec:lint-count`, searching.nw `sec:group-counts`) asks each provider, which
`-p` must name, how many records the query finds and how many without each
group (`query.removable_groups`, shared with `sessions explain-miss`): one
request each, by `searching.read_first_page`, which `try_query` uses too
(the first page of the unlimited search, never `-l 1`). The query without a
group is asked of the kind of search that the whole goes to:
`searching.query_without(structure, n, provider, filters)`, the only caller
of `without_group` for what is sent, adds `exact` where OpenAlex's
`filters_of_part` says so (the group left out held the only wildcard);
`sessions explain-miss` uses it too. Exit 1 when a count
failed ("failed (reason)", no difference); "about" for estimates; fewer
without a group than with it is told as numbers that do not add up; JSON
`counts` by provider. Not with `-n`, not for the ranked search, nothing
recorded. Not run in `search`,
but for one line: `searching.joined_with_or(query, names)` gives the
`implicit-or` finding, which `scholar search`, `rq` (stderr, before the
request) and `add_search` tell; `try_query` has all findings. Scholar
never writes the AND itself (orchestrator's ruling, 2027-01-01): the
query is sent as typed, so that the record stays true.

## Web of Science: filters after a query of its own (#414)

providers.nw `sec:wos-filters-after-group`. The filter chunks append
clauses to `filter_clauses` (`PY=`, `SO="..."`, `(DT=... OR ...)`,
Expanded only `OA=(gold OR green OR bronze)`); both tier functions
call `_query_with_filters(query, clauses)`: no clause -> the query as
`_format_query` gives it; else that query in parentheses, unless
`_format_query` changed it (its own `TS=(...)` wrapper, byte-identical
to before), then ` AND `-joined clauses. Measured 2026-12-04, Expanded,
limit 1 (no operator-precedence page readable: Starter swagger names
none, the help page on operators 301s to the zendesk help centre):
`TI=(graphene) OR TI=(perovskite) AND PY=2020-2021` 219,110 found,
`(TI=(graphene) OR TI=(perovskite)) AND PY=2020-2021` 44,457,
`TI=(graphene) OR (TI=(perovskite) AND PY=2020-2021)` 219,110: AND
binds before OR, the bare filter restricted the last alternative only.
Recorded (trimmed, authors invented): `RECORDED_WOS_OR_*`
(`TestWosFiltersAfterAGroup`).
Cache: `_grouping_key(query, filters)` (chunk `<<wos cache key of a
grouped query>>`) adds `WOS_GROUPED_KEY` to the
key when the query has a field tag (`_format_query` left it as is) and
a year, venue, type or open-access filter is given (conservative: made
before the tier is known); old answers for such searches are not
served, plain-query keys unchanged. Stored session records were not
changed: a WoS record with a field-tagged query, OR outside
parentheses and such a filter (`sessions show` lists query and
filters) may hold works outside the filters. `sessions retry` runs only
failed searches (`--incomplete`: with an error), never a completed
one; rerun with `scholar search QUERY -p wos -n S` plus the record's
filters and limit (the `prov found-via` line); the later record is
kept (#396). That corrects the RECORD only: the bare run's papers
keep their `found_by` link and their place (pending or decided), and
`sessions show` then reads "hits: N; M papers of this session are
linked to this search" (M > N). Find them with `sessions export S -f
screen-sheet --provider wos --query-like QUERY` (decided; `--pending`
for pending): id, title, year, venue, so a year or venue outside the
filters shows; `--query-like` matches every wos search holding the
text (`prov found-via ID` names a paper's searches); no type or
open-access column, so those need a look at the source; then
`sessions decide`. Tested by hand (offline replay, 2026-12-04), not
pinned. Tests: cache rule per filter (year, venue, types, open access
on Expanded) and old key kept without a clause (no filter,
`min_citations` only); `test_the_recorded_answers` replays all three
answers through the provider (bare and explicit grouping sent as the
query itself, no filter). Other providers that put filters in query
text: Scopus `(query) AND clauses` and arXiv `cat:X AND (query)`
already group the query; DBLP appends ` year:`/` venue:`/` type:` after
`_sanitize_query` dropped uppercase OR and parentheses.

## Asking whether a search returns one work (`search_finds_doi`, #378)

Optional protocol method `search_finds_doi(doi, query=None,
filters=None) -> bool` (providers.nw `sec:search-finds-doi`; probed
with `getattr`, one line in the `SearchProvider` body); `query=None`
asks whether the provider's index has the work, with the restricting
filters applied when given (#392; `search_in` is not, it needs a
query). A failed request raises `WorkQueryFailed(reason)`, never
False. No search cache read or written. Implemented for OpenAlex and
Web of Science.

OpenAlex (`sec:openalex-search-finds-doi`): `_base_query` (or
`_index_works()` without a query; preprint-source subclasses pin their
source) + `<<openalex apply filters>>` (also without a query, #392) +
`filter(doi=https://doi.org/D)`, `select(id, doi)`, `per_page=1`,
through the limiter; `OPENALEX_DOI_UNSAFE` DOIs refused without a
request. Docs (read 2026-12-01): help.openalex.org/api/filtering
(doi filter, comma = AND); /api/searching and /api/works do NOT show
`search=` with `filter=` in one request; the recorded answers' `oql`
("... in the title, abstract, or full text where DOI is ...") show they
combine. Recorded 2026-12-01 (no key, no contact): `RECORDED_WORK_*` in
`TestOpenAlexSearchFindsDoi`; the work alone with a year has no
recording (request checked only).

Web of Science (`sec:wos-search-finds-doi`, #392): the tier functions
`_search_starter`/`_search_expanded` take `restriction=`, joined after
the filters as `(<query as sent>) AND DO=<doi>` (`<<wos restrict the
query>>`; the parentheses because an appended AND could bind to the
last OR alternative); limit 1, no `sortField`; the Expanded fallback
to Starter passes it on. Without a query: `(DO=<doi>) AND <filters>`
(the field-tagged query rule of #414, above); with one:
`((TI=a OR TI=b) AND PY=...) AND DO=<doi>`. Yes only for a record
under the DOI (`work_under_doi`); no only for records under other
DOIs or an empty page; a record with no
readable DOI raises `WorkQueryFailed` ("states no DOI to compare":
"could not be asked", not "not in the index").
`WOS_DOI_UNSAFE` (white space, parentheses, `"`, and the wildcards
`*` `?` `$` of the WoS row of `SYNTAX_TABLE`) refused without a
request; no key -> `WOS_NOT_CONFIGURED`. An Expanded->Starter
fallback mid-run can split one search's questions across tiers, as
for `search` (left as is). The tests' `wos_reply` is the one defined
with `TestWosChainPaging` (a real `requests.Response`); define no
second one. Docs (read 2026-12-02):
Starter swagger (`q` = advanced search query; field tags table lists
`DO` "DOI"; "Expanded offers all available field tags"); Expanded
swagger (`usrQuery` "ex: TS=(cadmium)", examples on the advanced
search help page, which redirects to webofscience.zendesk.com, 403 to
programs). Recorded 2026-12-02 on Expanded:
`RECORDED_WOS_WORK_MATCHED` / `_NOT_MATCHED` (`TestWosSearchFindsDoi`,
authors invented); no Starter answer recorded (Starter tested on the
request with a hand-written empty page).

Not implemented: S2 (graph/v1 swagger, read 2026-12-01: `/paper/search`
and `/paper/search/bulk` take no DOI or id restriction), Scopus and
IEEE (no requests to them), DBLP, arXiv, HAL; the semantic provider
inherits the method but `RANKED_LIST` keeps it from being asked.
