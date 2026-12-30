# Local text search: `scholar sessions grep` (#446, part A)

`textsearch.nw` (`scholar.textsearch`, no network) is the engine;
cli.nw `sec:sessions-grep` the command. The session file is
byte-identical afterwards (tested). Since #672 a record with no cached
text (own or a version's) has its PDF downloaded when reached, from a
known link (`fetch=` of `cached_full_text`; enrichment.md "Readers
fetch a missing PDF just in time"), and since #692, when those fail or
there are none, from the link Semantic Scholar names for its DOI
(batched over the selected records (`--status`, `--limit`),
`fetch.may_read`; off when
`pdf.order` leaves `s2` out); `--no-fetch` / `pdf.fetch = off`
keeps the old no-request behaviour. Start: stderr warning
(`fetch_warning(count, name, dois)`: without DOI-only records the #672
words "N records have no cached full text but a known PDF link; ...
look for links the others lack, stop here and run: scholar pdf fetch
--session S --missing --text"; with M > 0 records with no cached text,
no known link and a DOI: "N records have no cached full text but a
known PDF link, and M have only a DOI, which Semantic Scholar is asked
for a link, one request per 500 DOIs; ... look for links on the
publishers' pages and in Unpaywall too, stop here and run: ..." or,
N = 0, "M records without a cached full text have only a DOI, ..."),
counted by paper id over the selected records (`grep_chosen`) with
`has_cached_text` +
`links_to_fetch` (+ `paper_doi`), only when N + M > 0. End: stderr
`fetched_summary` ("Fetched N PDFs in this run (S by a link Semantic
Scholar named); K links failed (--unknown --json ...); Semantic
Scholar named no link for D DOIs; Semantic Scholar could not be asked
about F DOIs", parts only when non-zero), printed when `fetch_tried`
(a download, a failure or a lookup); `--json` summary
`fetched`/`fetch_failed`/`fetched_via` ({route: n}),
`fetched_with_retry` (PDFs the retry of `pdf.retry_user_agent` got,
#843, only when > 0; the line adds "(N with the retry's User-Agent,
after the publisher refused scholar's own)") and, when DOIs were
looked up, `s2_no_link`/`s2_failed`; record `fulltext.fetched`,
`fulltext.fetched_via` and `fulltext.fetched_with` only when
something was tried/fetched (and, for the last, retried). A fetched
text is extracted whatever `--extract`. Otherwise only `--extract`
writes: the `<hash>.txt` of a cached PDF, through `write_pdf_text`, or
the `<doikey>.europepmc.v<N>.txt` of a cached Europe PMC XML, through
`write_jats_text` (#526).
The search itself stays read-only. A verdict that rests on it is recorded with
it by the command that gives the verdict (#542; decision-checks.md "A verdict
on the full text"):

    scholar sessions grep S 'opus OR gpt*' --json --no-fetch > search.jsonl
    scholar sessions decide S --source agent --by screener-1 \
        --verdicts-file verdicts.tsv --searched search.jsonl

`read_searched` (cli.nw) reads `begin.session`, `.query`, `.groups[].kind/text`
(regex), `.near`, `.fields` and per `record` `id`, `verdict`,
`fulltext.usable/.sha256/.version`: a change of these keys changes it. A
record's `id`, in every form of the output, is its name (`record_names`): the
paper id, or the decision id (`d:...`) where two titles have one DOI (#1027);
`drawn_decisions`, by which `read_searched` finds the records, takes both.
`GrepPassage.start` (#564) is the offset in the field's text where a
passage begins; the tools of `llmtools.nw` give it to the model so that
it can read on from there. It is not in `as_dict`, so `--json` is
unchanged.

- **One definition of the options** (#892; textsearch.nw
  `sec:textsearch-options`): `read_grep_options(query, groups, patterns,
  fields, context, near, selectivity, per_group, max_count, max_chars,
  offset, *, time)` checks them all and returns `GrepOptions`, whose
  `search(title, abstract, full_text)` and `search_all(decisions,
  full_text)` run `grep_record`/`grep_decisions`. Every surface goes
  through it: `command_grep_options` in cli.nw (`sessions grep`, `llm
  classify --grep`, `sessions decide -i`; `GrepEvidenceOptions(
  GrepOptions)` with `.of(options)`), `search_options` in llmtools.nw
  (`search_text` of `PaperTools` and `SessionTools`), `full_text_test`
  in limit.nw (`~B`, `~E`). A fault is a `GrepOptionError` (a
  `GrepQueryError`) with `.problem` ("no-query", "query", an option's
  name, "near-alone", "selectivity-alone") and `.value`; each surface
  words it. **A new option**: add it to `read_grep_options` and
  `GrepOptions`; `TestSurfacesOfTheSearch` (test_textsearch.py) then
  fails until every surface offers it (`OPTIONS_OFFERED`) or
  `DIFFERENCES` says why not, and a parameter added to one surface only
  fails too. `test_no_module_calls_the_engine_past_the_options` (AST)
  keeps other modules off `grep_query`/`grep_record`/`grep_decisions`.
  `GrepTally` counts verdicts and words the selectivity lines for the
  command and the session tool. **No group at all** (None, "", blanks,
  no pattern) is refused, in `grep_query` too (`NO_GROUP`): it used to
  match every record (`sessions grep S ''`). An empty pattern is
  refused (it called every record absent; "the regular expression is
  empty").
- **Control characters are refused** (`refuse_control_characters`,
  shared by `grep_query`, `pattern_term` and the limit's text atoms via
  `read_expression`): `\b` is a JSON escape, so a model's `["\bcode\b"]`
  arrives as backspaces and every text was "absent". Patterns:
  `NOT_IN_A_PATTERN` (C0 and DEL but tab, line feed, VT, FF, CR, whose
  escapes mean the same character to JSON and to `re`); queries:
  `NOT_IN_A_QUERY` (VT and FF too: `\frac`). Tab, line feed and CR are
  white space in a query of the command and the limit, wherever they
  stand (queries kept in files). Only the models' tools
  (`search_options`, whose arguments come through JSON) refuse
  `EATEN_IN_A_QUERY`: a CR not before a line feed, and a tab or line feed
  straight before a letter at the start or after a space, quote or
  bracket (`\right`, `\theta`, `\nabla`). `ControlCharacter` (a
  `GrepQueryError`, `.held`): the message says to write the backslash
  twice in JSON; the limit has its own words.
- **A pattern is written for the normalised text** (`NormalPattern`,
  textsearch.nw `sec:textsearch-normal-pattern`): its literal non-ASCII
  characters (also `\xdf`, `\u00df`, `\N{...}`, octal) go through
  `normalise` one by one with their accents; escapes, group names and
  comments are copied; an ASCII pattern is returned as it is (tested on
  random patterns). `ss` for a sharp s is grouped before a repeat, and
  stands beside a set (`(?:ss|[a])`). Refused: a set that EXCLUDES a
  character the text has as several, a range whose end does not stay one
  character, a pattern of soft hyphens alone, a look-behind that gets two
  lengths. A verbose pattern (`(?x)`, also scoped) is never rewritten:
  refused when a character of it would have to be (also in a comment), else
  taken as it is; any other error of the rewriting is a `GrepQueryError`
  too (`pattern_term`). A range that keeps its ends but holds such a member
  (U+00C0-U+00FF holds the sharp s) stays, with a remark
  (`GrepQuery.pattern_remarks`: stderr of the commands, a line of the
  tools' answer). `GrepPattern.written` is what outputs show. Before, a
  pattern with a sharp s, a ligature or U+0130 was a silent false absent.
- **A pattern is stopped** (#892; textsearch.nw
  `sec:textsearch-pattern-time`): `run_pattern(regex, text, time,
  spans=True)` is the one way a user's or model's expression is run
  (the search, and the limit's text atoms). Python's `re` in a process
  of its own (`PATTERN_PROCESS`, one per scholar process, lock, started
  at first use, ended at exit), which ends itself with
  `faulthandler.dump_traceback_later(exit=True)`; also 1 GB of address
  space where `resource` exists. Same matches as before by
  construction. The `regex` package was tried and rejected (other
  matches: `\w` on 25,498 characters, `{e}` fuzzy), refusing nested
  repeats too (misses `(a|aa)+$`, refuses `(?:\w+\s+){3}x`). Cost:
  19 ms once, 60 us + copying a text (`doc/eval/pattern-time/measure.py`).
  An expression without `*+?{(` (`ONE_WAY`, at most 200 characters)
  runs in place. Limits: `PATTERN_SECONDS` = 5 a text; given up after
  `PATTERN_STOPS` = 5 stopped texts; `PatternTime(in_all)`: 30 s for a
  whole search by default (tools), none for the commands
  (`PatternTime(None)`) and for the TUI's `answer_ahead`; 2 s for what
  the TUI's drawing itself runs (`DRAWING_SECONDS`). A session tool's
  same search again goes on with the texts not tried (llm-screening.md).
  One process behind one lock: in a server (#893) one agent's slow
  pattern makes the others' patterns wait up to 5 s a text. A stopped expression: `PatternStopped(reason)`;
  the group is `unknown` in that field, never absent, not even with a
  usable full text (`settled`); `GrepRecord.unknown` gets `{field,
  reason, message, group}` (`group` only there), reasons
  `PATTERN_REASONS`: `pattern-too-long` "not searched: the pattern took
  too long", `pattern-too-large` (memory), `pattern-not-run` (no
  process), and for a text never looked at (`PATTERN_NOT_TRIED`)
  `pattern-given-up` "not tried: the pattern was given up after being
  stopped on 5 other texts" and `pattern-no-time` "not tried: the time
  for patterns was spent on other texts". It is the verdict `unknown` with its own reason, not a
  fourth verdict. In `sessions grep`: counted in the summary's reasons,
  `--unknown --with-title`, a "note: group N in the FIELD: ..." line of
  a matched record. In `llm classify --grep` and `decide -i` the
  paper's whole search is unknown (`GrepEvidence.usable` False), so no
  prompt says "none found" and the prompt version stands.
- **Query** (`grep_query` → `GrepQuery`/`GrepGroup`/`Term`): read with
  `read_query`; its top-level groups are the groups counted (the
  numbers `scholar lint` gives). Each group's text is re-parsed with
  `QueryParser` into `("term", Term) | ("and"|"or", parts)`;
  side-by-side words are AND (in one field), a phrase keeps order.
  A phrase with `~N` (`"a b"~3`, OpenAlex proximity, #524) is searched
  as the phrase: the `~N` is not applied locally (`--near` is the local
  proximity) and `warn_about_the_query` says so on stderr
  (`GrepQuery.phrase_proximities`). The phrase's span ends after the
  `~N`, so its text is taken with query.nw's `phrase_body`, never by
  slicing off the quotes (that searched `code"~3`, #524 review).
  Refused (`GrepQueryError`, exit 2): unreadable (reason), NOT/ANDNOT
  (would make "absent" mean "has a word"; `-L` is the way), field codes
  and Scopus comparisons (`--in` chooses fields; `\:` for a literal
  colon), proximity operators (`NEAR/3`, `W/n`: the message points to
  `--near N`, proximity between groups), an unescaped `?`, a `*`
  inside a word or after a
  symbol, an empty term. **Escape:** backslash makes the next character
  literal (`A\*`, `why\?`, `\+`); `C++` needs none. A quoted `*` is
  still a wildcard (one rule, the backslash; the old claim that
  Scopus/WoS truncate in phrases was unbacked and is dropped). `*`
  ending a word = prefix; `short_wildcards()` (a one-token term, < 3
  characters, e.g. `A*`) → warning on stderr. A wildcard on < 3
  characters that more of its term follows (`"A* search"`) is refused
  (exit 2, hint `A\*`): it could never match a text with the star, a
  silent false absent. A short wildcard at a term's end (`gpt-4*`,
  `"Opus 5*"`) is allowed.
  A `*` after a cluster that normalises to a word and then a symbol
  (`i` + U+0307, U+0130, `x` + U+0301: the tokens keep the combining
  mark apart) is refused too (exit 2), with a message naming the
  cluster (#528); before, the first and last raised AttributeError and
  the other said "inside a phrase" of a lone word. The prefix is the
  last word token that ends where the star stands, measured on the
  normalised text (U+00BD `*` prefixes its `2`: `1`, U+2044, `2`).
- **Normalisation** (`normalise` → `NormalText(original, text,
  offsets)`): per character cluster NFKC + casefold (ASCII runs:
  `lower()`, fast path), then soft hyphen (+ following white space) and
  zero widths deleted; superscript/subscript digits (U+00B2, U+00B3,
  U+00B9, U+2070-U+209F) get a gap BEFORE them (GPT-4 + footnote 1
  would be gpt-41; CO + subscript 2 still finds CO2). `offsets` maps back to the original for passages
  (`original_span` keeps a ligature whole). Accents kept (NFKC keeps
  them: naive does not match naive with a diaeresis). Runs of
  other characters: `NON_ASCII_RUN` plus the ASCII character before,
  taken by index (the old `[\x00-\x7f]?[^\x00-\x7f]+` tried a match at
  every character, #521). `offsets` is a `cached_property` built from
  `plan` (`(first, count, linear)` stretches) and `deleted` (joiner
  spans) on first use, so a text without a match never builds it.
  Tests keep the first version's per-character build as the definition
  (`_as_first_version`) and compare on the recorded texts.
- **Tokens** (`text_tokens`): words split at letter/digit (`gpt4o` →
  gpt 4 o), symbols one each, gaps of four kinds (dashes include U+2043, U+02D7; U+00AC only
  before a line end): `GLUE` (none), `JOIN`
  (only `.`/dashes/`_`), `BREAK` (dash + line end, or U+FFFE, PDFium's
  joined line-end hyphen), `OPEN` (space, slash, ...). Any gap may stand
  between a term's tokens (Opus 4.8 = Opus-4.8 = opus-4-8 = opus4.8). A
  `BREAK` is read both ways: a gap, or a join a term token is spelled
  across (`re-\nleased`). **One pass** (#521): `TOKEN` matches word
  parts (`\d+|[^\W\d_]+`) and symbols only; a gap is the text between
  two tokens (none = GLUE, before the first token at 0 = OPEN), its
  kind from `cached_gap_kind` (lru, `GAP_SPELLINGS_KEPT` = 4096). Tests
  keep the piece-by-piece reader as the definition (`_piece_by_piece`).
  **Candidates** (#521): `term_token_spans` tries a term only at
  `term_candidates` (from `Tokens.places()`, token text -> indices,
  built once per text): the first token's text, for a prefix every
  token text starting with it, and its proper beginnings only where a
  word follows across a BREAK (`co` of `co-\ndex` for `codex`; the one
  case `spelled_until` goes on from a shorter piece, so a common word
  such as `code` is not tried); same greedy skip. Tested equal to trying every index on the
  recorded texts and a text of hard cases. Boundaries: each end is a whole token, as
  `rg -w` (o1 not in co1d or o10), and nothing more: GPT-4 IS found in
  gpt-4o and gpt-4-0613, Opus 5 in Opus 5.5, Llama 2 in Llama-2-7b-chat.
  **Generic on purpose** (user, 2026-12-05): the first version refused
  matches cut at a number or a glued word, and the review found false
  absents from it (M1: Llama 2 absent in Llama-2-7b-chat, GPT-4 in
  gpt-4-0613). Do not add model-name rules back; precision is the
  caller's `-E` regex. A prefix takes the rest of its glued word
  (`gpt*` marks gpt4o). Tested on the real checkpoint lines in
  `tests/data/textsearch/checkpoints.tsv`.
- **Regex groups** (`-E/--regex`, `GrepPattern`, `pattern_term`,
  `pattern_spans`): one group each, after the query's groups, AND-ed;
  may stand alone or beside a query, never OR-ed inside a word group.
  Python `re` (run by `run_pattern`, above), IGNORECASE, on `NormalText.text` (NFKC, casefolded, soft
  hyphens gone; line-end hyphens and U+FFFE kept), spans mapped back
  with `original_span`, empty matches skipped. Bad pattern: exit 2 with
  re's message. Example: `opus[ _.-]?5(?![._-]?\d)` (Opus 5, not 5.5);
  a narrow regex turns matches into absents. `--json` begin groups carry
  `kind` (`words` or `regex`).
- **Prefilter** (`FieldText.may_contain`): the term's letters/digits in
  a row (split after each prefix) must be in the text with all
  non-word characters removed (`squashed`), and its symbols in the text;
  only then is the field tokenised. Exact (a necessary condition).
- **Usable full text** (`cached_full_text` → `judge_full_text` →
  `FullText`): PDF by `cached_pdf_for(doi, pdf_url, url)` (DOI import,
  cached Unpaywall link, the recorded download for the DOI, whatever
  route delivered it, pdf_url, url; a PDF under a link nothing records
  → `no-pdf`). The old note "NOT PDFs found via S2" was stale since
  downloads by DOI are recorded (`record_doi_download`).
  **Known versions** (#663, textsearch.nw "The texts of a record's
  versions"): only when the record has NO PDF and NO XML of its own,
  `known_versions(paper)` is tried, each through `cached_text_of(doi,
  pdf_url, None, title, ...)` (the same steps as the own text: PDF,
  then that DOI's Europe PMC XML); the first version with a cached
  PDF/XML decides (even if unusable, like the own rule). Order:
  `published_versions`, `newer_versions`, `preprint_versions`; within a
  field list order; DOIs compared casefolded, the record's own and
  repeats skipped; a link without DOI by its pdf_url; junk ignored.
  **Kept apart** (`sec:textsearch-kept-apart`, `TestVersionKeptApart`):
  `known_versions(paper, session)` leaves out a version that a person keeps
  apart from the paper (`review.links_apart`; the reasons in review.nw
  `sec:kept-apart`), so also the cached text, the hash lookup, `links_to_fetch`,
  `WorkIds.of` and `recorded_preprint_urls`. The same function goes as `apart`
  to the PDF module's own candidates (`cached_pdf_candidates`,
  `doi_download_of`, `known_pdf_links`, `download_by_doi`, `download_doi_pdf`,
  `fetch_missing`): Unpaywall's cached link, the DOI's stored download (by its
  recorded url), Semantic Scholar's and the record's own links are left out too
  when they name the other paper; the failure says `KEPT_APART_LINK`. An import
  under the DOI always counts. A caller that HAS a session must pass it, and
  `test_every_reader_gives_its_session` reads the sources of all modules for
  calls without one (places by `inspect.signature`, `session=None` outright is
  without; exceptions in its short list with a reason; add a new reader function
  to its names). Not knowable: a copy at an address that no record has
  (a repository's), a file under the DOI's key without a record.
  An own text that exists but is unusable (not extracted, another
  work) is NOT replaced by a version's (its reason is actionable).
  Judged against the RECORD's title and ids (a renamed preprint is told
  by its arXiv id, #944). `FullText.version` = `{"kind": published|newer|
  preprint, "doi", "pdf_url"}`, or `{"kind": "other", "doi": None,
  "pdf_url": None, "via"}` for the record's own DOI download whose
  record says `other_version` (pdf description then has
  `other_version: true`); None for the own text. `version_words(v)`:
  "the preprint 10.48550/...", "the published version ...", "a newer
  version ...", "another version of the work (via ...)". A version's
  text may say absent like the own (as the adopted preprint already
  did), but `grep_record` adds the note `{"kind": "other-version",
  "version": ...}` first whenever the full text was searched and
  usable. A version's text that is there but unknown keeps its
  `version` too, and `of_version(words, full_text)` appends "; the text
  is that of the preprint DOI" where its reason is told to a person
  (`sessions grep --unknown --with-title`, the decide TUI's "text:
  none (...)" line). `llm classify --grep` keeps the version in the
  decision's evidence (`GrepEvidence.version`, `record()["version"]`
  only when not None) and, since #669, its prompt says it: the paper's
  block has `grep_version_line(version)` ("The full text searched is of
  the preprint DOI, not of the version the record names; the two may
  differ.") under "Text search:" (llm_review.nw "A text of another
  version"; the probe's first paper is a preprint's, so every `--grep`
  run's prompt version moved; pinned in
  `TestGrepPromptVersion.test_the_version_of_a_text_search_is_pinned`,
  was 2c17b1818d490039). The decide TUI's `p`/`o` open the version's
  PDF too since #669 (review-sessions.md, decide -i's PDF). Tests:
  `TestCachedFullText` (dedup record with the PDF only under arXiv's
  link; own first; `_adopt`ed preprint reading the imported published
  PDF; recorded other-version download; the first version with a
  cached text decides even when unknown, not extracted or of another
  title; a version's own other-version download keeps its kind),
  `test_known_versions_published_first_then_preprints`.
  Text must be current (`text_is_current`), else `not-extracted` /
  `stale-text` unless `--extract`. Then: not empty (`empty`); ≥
  `MIN_CHARACTERS_PER_PAGE` = 500 non-space characters per page on
  average, lines on more than half the pages (≥ 3 pages; digits evened)
  not counted, so download stamps and running heads do not count
  (`too-short`; the six recorded real texts have 2,801–6,829 characters
  a page with white space, about 2,400+ without); ≥ `MIN_DOCUMENT_PAGES`
  = 2 pages and ≥ `MIN_DOCUMENT_CHARACTERS` = 3,000 counted characters
  (`short-document`: a preview, a cover sheet, a truncated text; the
  review found a 1-page 752-character text judged usable); a stored
  title (`no-title`); the title in the first `TITLE_PAGES` = 3 pages,
  cut at the FIRST `REFERENCES_HEADING` in them (a related paper's
  reference list on page 3 passed before): a title of > 4 words as a
  chain of consecutive title words, each ≤ `TITLE_GAP` = 2 text words
  after the previous, ≥ `TITLE_SHARE` = 0.75 of its words and ≥ 4; a
  title of ≤ `TITLE_MIN_WORDS` = 4 words on lines of their own (the
  words of one or a few consecutive lines are exactly the title's)
  among the first `TITLE_TOP_LINES` = 20 non-blank lines of page 1
  (`title_on_own_lines`); HTML tags stripped, line-end hyphens read
  joined and split (`title-not-found`). Skipping title words was tried
  and rejected: an invented related paper passed. The first author's
  surname was rejected for short titles: a related paper by the same
  author has it too. Since #944 a title of > 4 words and >= `TITLE_LETTERS`
  = 25 letters also passes when all its letters stand in a row, whatever
  spaces are between them (small capitals `S MALL C APITALS`, a stored
  title that lost a space). Reasons and messages: `UNKNOWN_REASONS`.
  Asking also WHERE the title stands (first 20 lines of a page, or near an
  author) was measured and not taken (#961, 2026-12-28, `measure.py --place`):
  it refuses 12 of 8,859 texts, 11 of them the record's own and 1 another
  document, and leaves 134 of the 328 (at least) pairs of a record and another
  paper's text that pass the check of the title.
  `own_text(text)`: the text without its reference list (appendices after it
  stay; `reference_span(text, begins_a_list)`: only a heading with an entry-like
  line or a year among the next `LIST_LINES` = 8 lines, so not one in a table of
  contents; stricter rules were measured and not taken, #987, 2026-12-28,
  `doc/eval/contents-heading/measure.py`: no contents line is taken for the list
  in 10,625 cached texts, and the best rule made 4 of them worse) and without running heads (lines of 2 to `HEAD_WORDS` = 30 words
  among the first or last `HEAD_LINES` = 3 lines of a page, in the same place
  on `HEAD_PAGES` = 2 pages or more); for the rule on
  what a quote shows (decision-checks.md "A verdict on the full text").
  **The ids on the first page** (#944, textsearch.nw `sec:textsearch-ids`):
  `judge_full_text(text, title, paged, ids=WorkIds.of(paper, session))`; every
  reader goes through `full_text_found`, which passes them, also for a text
  that the run has just fetched (`cached_text_of` has no default for `ids`).
  `ids` is a function there (`partial(WorkIds.of, paper, session)`), called only
  for a text whose title is not found or whose page 1 has an arXiv stamp: over
  25,000 records without texts the ids took 2 of 9 s.
  `WorkIds`: DOIs and arXiv ids of the record AND of its version links
  (`known_versions`, by their DOIs; a record without a DOI by the arXiv id in
  its `url`), and the authors as (first given name, surname words;
  `compared_name` reads `Smith, A.`, `Smith A.`, `Smith A`). An arXiv id that
  stands only in a `pdf_url`, the record's or a version's, is NOT its own: the
  PDF came from that link, so its stamp agrees whatever paper it is (but a
  session's append and an enrichment turn a DOI-less record's arXiv link into
  its DOI, `derive_arxiv_doi`, also a `pdf_url`).
  `id_on_first_page(text, ids, title)` -> ("own", id) | ("another", id) |
  (None, None), on page 1 only, never for an unpaged text:
  an arXiv stamp (`ARXIV_STAMP`: id with version, [category], date) or, when
  there is none, a DOI alone on its line (`dois_of_page`: only its label or
  an ISSN beside it; columns split at 3+ blanks; one broken over two lines is
  put together, only after "/", ".", "-" or "_" and when the whole is own; not
  after a references heading, nor when the two lines above
  speak of a version, correction, data ... (`ABOUT_ANOTHER_WORK`), nor when
  the four above hold a year and an author of the record = a reference; void
  on the whole page when one of the first `NOTICE_LINES` = 10 lines has a word
  such as erratum, reply, comment, retraction (`NOTICE`)). ALL ids of that
  kind on the page must be own, and an author of the record must be named
  there (`names_author`, case kept: the surname with a capital, and the given
  name, or an initial of it, at most `NAME_GAP` = 3 words before it or
  directly after; an INITIAL of the record only directly at the surname, past
  other initials and particles, and after it only as an initial: "Smith,
  Brown" is no B. Smith; "The", "A" in prose, "and" are no names; not
  what follows somebody else's given name + surname; mail addresses count,
  `names_in_addresses`). The surname alone took a book chapter for another
  one, whose author had it as a middle name; a prefix rule took "the" for
  Theodore. A DOI (not a stamp) also needs a second sign (`second_sign`):
  `TITLE_RUN` = 3 words of the title in a row, two of them content words
  (`word_runs`; of a title of two words both, and both content words; a title of
  one word is no sign), or a second author of another surname.
  It costs 3 right papers of 20 in the cache, on purpose (orchestrator,
  2026-12-24), and is WEAK: on other papers' first pages that name an author of
  the record it stands on 12 percent (160 of 1,355, `measure.py --chance
  1000`), with two words in a row on 21; the reviewer's draw had 29 and 42.
  What gets past is above all another paper of the same team; the DOI alone on
  its line carries the rule. Stop rule agreed: with fewer than 15 let-ins by a
  DOI the DOI part goes out. A wrong text that is read is worse than a right
  one to open by hand. Own -> usable without the title,
  `FullText.identified` = "arXiv:..." | "doi:..." (`as_dict` key only then).
  Stamps none of which is own, when the record knows an arXiv id -> unknown
  `another-id`, also with the right title. Another DOI is never a doubt
  (Zenodo's concept and version DOIs). Told: note `other-title` (`id`) of
  `grep_record` (sessions grep, JSON), the tools' first line
  (`whose_text_lines`, once a paper, with the version's), the question's
  line on the text, the decide screen's `text:`; `identified` in the
  record of a reading by `llm` and in an MCP agent's evidence
  (`text_evidence`), so verdicts made on such texts can be found.
  Nothing judged is stored: texts are judged at each reading, so an
  `unknown: title-not-found` in an old decision's evidence is history.
  `pdf fetch` passes no ids, as it passes no title. Measured
  (`doc/eval/title-or-id/`, 2026-12-24, 10,953 records with a text): 367
  refused for the title -> 234; 78 by arXiv id, 17 by DOI, 38 by letters,
  all 133 looked at and right; 0 newly refused.
  `cache-unreachable` (#883) is only given by `reachable_full_text`,
  for readers that go on when the PDF cache's drive is not mounted;
  `cached_full_text` raises (`sessions grep` exits 2). See
  enrichment.md, "A link to an absent drive".
  **Europe PMC's XML text** (#526): only when `cached_pdf_for` finds no
  PDF (PDF first; verdicts of records with a PDF unchanged),
  `cached_full_text_xml(doi)` (`<doikey>.europepmc.xml`); both go
  through `judged_cached_text(source, write, write_error, title,
  extract, paged, pdf=|xml=)`: `text_is_current` against the XML,
  `--extract` rewrites from the XML (`write_jats_text`, no request).
  `judge_full_text(text, title, paged=False)`: `pages` None, no
  per-page and no two-page check; still `empty`, `short-document`
  (`N characters, no pages`, < 3,000) and the title checks (the whole
  text is "the first pages", cut at its first reference heading).
  `FullText.xml` = `xml_description` (source `europepmc-xml`, path,
  pmcid, sha256 when `pdf_sha256`); `pdf` is None then. `--json`
  `fulltext` gained `xml` (null for PDF texts) and `pages` may be null.
  Reason `no-pdf` when neither exists; its message is now "no cached
  PDF or XML full text", and `not-extracted`/`stale-text` say "PDF or
  XML" (names unchanged for --json readers; `llm classify`'s
  `CLASSIFY_UNKNOWN_REASONS` likewise).
- **Verdict** (`grep_record` → `GrepRecord`): a group's expression is
  evaluated over the known fields TOGETHER (`group_holds_in`; a term is
  found if it is in any of them), since the review found the false
  absent of per-field evaluation (`"GPT-4" evaluation`, GPT-4 in the
  title, evaluation in the abstract). Per field: `matched` (holds
  alone), `partial` (holds only with other fields, some terms here),
  `absent`, `unknown`. Coverage complete when the full text is searched
  and usable or every searched field is known (a usable full text
  covers a missing abstract). Group: matched if it holds, else absent if
  complete, else unknown. Record: absent if any group absent, matched if
  all matched, else unknown. Count = places of the group's terms in the
  known fields when it holds. Note `not-in-fulltext` when a group holds
  in title+abstract but not in a usable full text alone (the reverse is
  the normal case and is not noted).
- **Each word counted, the rarer first** (#920): `GroupOutcome.words` =
  `[(written, count)]` for a group of two or more different terms, also when
  the group does not hold (its own count is 0 then), near matches with
  `near`; `words_counted(outcome)` -> `"50%" 1, "feedback" 87` (words that
  stand nowhere left out of a matched group, at most `WORDS_COUNTED` = 8).
  Shown by `sessions grep` (`matches: group 1: 88 ("50%" 1, "feedback" 87)`;
  JSON `groups[].words` = {word: count}, absent for one word) and the tools
  (llm-screening.md). `-c` prints the groups' counts as before.
  **Order**: of a group whose top expression is an AND (words side by side;
  `x AND y` are two groups), `GrepPassage.rank` = {group: (-parts shown,
  matches of the rarest part shown)} (`group_parts`, `rank_passages`); lower
  is better. `first_passages(passages, most)` (`sessions grep -m`, text and
  JSON) keeps the best when all passages are of ONE such group, still in
  text order; with several groups the first `most` as before.
  `select_grep_passages` sorts by it after references-last and more groups.
  `passage_cuts` keeps the sentence of the first match of each PART too.
- **Near** (`--near N`, `grep_record(..., near=N)`, #522; textsearch.nw
  `sec:textsearch-near`): matched only where ONE match of EVERY group
  stands in ONE field with no two more than N words apart (distance =
  from the end of one match to the start of the other: next word 1,
  same words 0; set condition `max first - min last <= N`). The weaker
  "each pair near somewhere" was rejected (three places of a text
  could satisfy it). Unit: words, not sentences (PDF sentence ends are
  rough). A word (`Tokens.word_numbers()`, cached, built only in a
  field where every group holds alone): a word token not glued to a
  word token before it starts a word; hyphen, full stop, space count
  alike (opus-4-8 = Opus 4.8 = 3 words); glued `gpt4o` one word;
  symbols are no words; a line-end hyphen counts as a gap (+1 word). A
  match is placed by its first and last word (a phrase measured from its
  ends); a regex match by the tokens its normalised span touches
  (bisect on the same `Tokens`), its first word the first WORD token
  touched (a leading symbol carries the word before: `#tag`, `\(cve`
  were one word early before the fix round); touching no word (gap or
  symbols only): the next word, else the last.
  `FieldText.normal_spans` (cached) feeds `spans` and `word_spans` in
  the same order; nothing is re-tokenised (tested by call counts).
  Fields never counted across (title/abstract are separate texts); with
  near a group must hold in the field itself. AND inside a group: only
  needs to be in the field; one of its terms is near (proximity is
  between groups). Algorithm (`near_intervals`): each match x is the
  range `[first-N, last]`, a group the union, near places where all
  unions meet; a match is near when its range meets that; `m log m`;
  `field_near` -> `NearField(marks, windows, nearest)`. Compared with a
  brute-force reference over every combination on 300 generated texts,
  and on the recorded excerpts (2609.18298: 1 word, xsci: 4,
  2608.20963: 24 because two columns run together). Verdict: all groups
  hold but no window -> absent if coverage complete, else unknown; group
  outcome still "holds"; group count = its NEAR MATCHES (matches in
  some near place), not the number of windows (tested where they
  differ). Note `not-near` (`field`, `words` = fewest words they come
  within, `nearest_words`, halving) for each field where all groups hold
  but never near; `field`/`words` null when all groups hold but no
  single field holds every group. Such a record's passages are those of
  all matches. Matched record: passages of near matches only, passages
  meeting one window joined (`joined_passages`, one linear sweep, both
  lists sorted and disjoint; tested by counting reads), near places
  sharing a sentence chain into one passage; with --near a passage's
  long middle is cut (`passage_cuts`: keeps the passage of the first
  match alone and of the last alone, plus, #548, the sentence (no
  context) of the first match of each group neither end shows, so
  every group of `passage.groups` has a match in the text shown; one
  marker per stretch cut; a stretch is cut only if longer
  than `PASSAGE_SIDE_CHARACTERS` x context; marker `[... C characters,
  W words and M matches left out ...]`; the review saw one passage of
  128,276 characters at N=70 before). Windows (`NearWindow`: field,
  place, page of the start, start/end in the field's original text; no
  groups, a window always holds all) merged when they overlap or touch
  (`merged_windows`), built only with passages (`record_windows`, the
  field's cached `FieldText.locate`). Six recorded excerpts (551 words,
  picked around model names): 5.75 characters a word with white space
  collapsed, so #520's ~400 characters ~ 70 words.
- **Selectivity** (`--selectivity`, `grep_record(..., selectivity=True)`
  -> `GrepRecord.alone`/`.without`, one verdict per group; #523;
  textsearch.nw `sec:textsearch-selectivity`): per group, the verdict of
  the group alone and of the query without it. Exact from one search: a
  group's outcome depends only on the group and the record's fields
  (coverage is the record's), so alone = its outcome, without =
  `verdict_of` (the three-valued AND, also the main verdict now) of the
  others. With near: without a group the near condition is asked of the
  groups left (`verdicts_without`: `near_intervals` on their word places
  in fields where each holds alone; word places found once per field
  and group); one group left, or a group alone: no near (the command
  refuses --near with one group). No term matched again (tested by call
  counts on `term_token_spans`/`pattern_normal_spans`); compared with
  `grep_record` on the smaller queries over 300 seeded random records.
  Monotone: dropping a group moves a verdict only up absent < unknown <
  matched, so equal counts = no record changed: "dropping it changes
  nothing" = redundant given the others, NOT "filters nothing" (a group
  matching no record makes every other group redundant; review of
  7625cbc). "alone it matches every record" (alone matched = records
  searched, > 0) = filters nothing (the #520 code group). The guard
  that each remaining group holds alone in the field (near) is tested
  by a fixed record whose AND group holds only across title and
  abstract (`HELD_ACROSS`), also fed to the random comparison. Name: the docs' and the issue's word; `--group-counts` was
  rejected beside `-c` (counts of matches per group).
- **Passages for the classifier** (#544): `grep_record(..., cut_long=True)`
  / `record_passages(..., cut_long)` cut every passage's long middle
  with `passage_cuts` (otherwise only near windows); default off, the
  command's output unchanged. `llm classify --grep` uses it
  (llm-screening.md, "Evidence of a text search").
- **The records one by one** (`grep_decisions`, #808; textsearch.nw
  `sec:textsearch-each-record`): a generator yielding `(decision,
  GrepRecord)` per decision as each is searched; `full_text(paper)` is
  called only when "fulltext" is among the fields (default
  `cached_full_text`, no download). `sessions grep`'s loop calls it
  (with its `--extract`/`--json`/fetch text and the status filter as a
  generator, so printing stays incremental and a closed pipe stops the
  reading; its output is unchanged, its tests untouched), and so does
  the model's search over a session (`SessionTools.search_text`
  without a paper, llm-screening.md "Tools that read a whole session"),
  both through `GrepOptions.search_all` since #892.
  Test: `test_a_sessions_records_are_searched_one_by_one`.
- **Passages** (`passage_spans`, `passage_text`, `record_passages`):
  `-C` sentences each side (default 1), sentence ends after `.!?` + space
  except after a lone capital (initials), blank lines, form feeds; cut at
  300 characters per side per sentence (`...`); overlapping merged,
  touching kept apart; matches between `**`. A field's
  `sentence_starts` are found once and handed to `passage_spans` and
  `passage_text` (the first version re-scanned the whole text per
  passage, #521). `grep_record(..., passages=False)` builds none; the
  command passes it for -l, -L, --unknown and -c (`with_passages`),
  verdicts/counts/notes unchanged (tested). Place: title, abstract,
  body, references (last heading line "References"/"Bibliography"/...,
  up to an appendix heading; none → body), appendix (from that heading
  on, #547). Appendix headings (`appendix_start`): keyword lines
  (`APPENDIX_HEADING`: Appendix/Appendices/Supplementary|Supplemental
  Material(s)|Information), or a lettered heading (`LETTERED_HEADING`:
  capital letter, optional `.N` parts, then a short title with no
  `.,:;`; "A. Smith" never matches), judged by
  `lettered_appendix_start` / `appendix_heading_holds`: letter A first,
  then B. A heading holds when a later heading is its subsection (A.1;
  no entry guard), or the next later heading of another letter is the
  next letter (B) with no `REFERENCE_ENTRY` line between, or, with
  neither, no `REFERENCE_ENTRY` line follows it to the end (a lone
  appendix). A later heading of the same label takes what follows; any
  other letter breaks. `REFERENCE_ENTRY`: `[n]` at line start, doi,
  arXiv preprint, In Proceedings, a year right after ". " or ", " with
  a full stop ("Writer. 2025.", "Lee, 2023."), or "(2023)."; prose such
  as "max tokens 2048." or ", in May 2023." is no entry. Limits: a
  heading split or with `.`/`:` in its title; a lone A that cites in
  entry form stays references; a wrapped title "A ..." then a
  punctuation-free "B ..." with no entry between, or a last entry's
  wrapped title whose rest has no entry mark, ends the list early
  (appendix, not references: leans to inclusion); a passage is placed
  by its first match, so one running from the last entry into the
  appendix is references. Page = form feeds before + 1;
  None for an unpaged text (`FieldText(..., paged=)` from
  `full_text.pages is not None`, `locator(name, original, paged)`; the
  CLI and llm_review already skip a None page). The XML text (#526)
  puts its references after the rest under a line `References`, then
  its appendices under a line `Appendix` (a keyword heading), so their
  matches are placed `appendix` (tested).
- **Command**: `scholar sessions grep SESSION [QUERY] [-e GROUP]...
  [-E REGEX]... [--near N] [--selectivity]
  [--in title,abstract,fulltext] [--status S]... [--limit PATTERN]
  [-l|--matched |
  -L|--absent | --unknown] [--with-title] [-0|--null] [-c] [-C N]
  [-m N (10)] [--json] [--extract]`. `-e` groups are AND-ed, each in
  parentheses. `-e`, `-E`, `--in`, `-C` are shared `Annotated` aliases
  and the query is read by `command_grep_options` (cli) ->
  `read_grep_options` (textsearch), both shared with `llm
  classify --grep` (cli.nw `sec:grep-shared-options`; a query error is
  now reported before the --status/listing checks). `--status` and
  `--limit` (#865) select the records through the TUI's limit
  (`~s a | ~s b`, both given = `(status) (limit)`;
  review-sessions.md "The limit"). Default: matched records with passages, then a summary
  line (stdout). A record searched in another version's text (#663)
  gets the first note line "note: the full text searched is the
  preprint DOI, which may differ from the record's own", and the
  summary line (stdout or stderr) ends "; searched in another
  version's full text: 1 matched, 1 absent" (counts by verdict, zero
  counts left out; with -l/-L/--unknown/-c only the listed verdict),
  only when there is such a record (output of other sessions
  unchanged; the first wording "N of them ..." read as "of the
  unknown" and was replaced in the review of PR #668). `-l`, `-L`, `--unknown`: the bare id, one per line, as
  `grep -l` (#471; the `id<TAB>title` lines of #460 are gone from the
  default), each id once (copies under one id; copies with different
  verdicts may put one id in two listings); `--with-title`: `id<TAB>title`, `--unknown`:
  `id<TAB>reason message<TAB>title`; `-0`: NUL after each id/line
  instead of a newline (ids hold colons). **Reason of an unknown
  record** (fetch a PDF, `--extract`, or read the paper): per record
  and field in `--json`'s `unknown` list (`field`, `reason` code,
  `message` beginning with `UNKNOWN_REASONS[reason]`), e.g.
  `scholar sessions grep S Q --unknown --json`, and on
  `scholar sessions grep S Q --unknown --with-title`; the stderr
  summary counts reasons only. `--with-title`/`-0` need -l/-L/--unknown
  and go with neither -c nor --json (exit 2). No terminal-dependent
  default (rg's `name:line` when piped was rejected: passages span
  sentences, `id:...` cannot be split at colons, piping to a pager
  would change the view). `-l` pipes into `llm classify S --ids -`
  (llm-screening.md). `-c`: `id<TAB>count per group...<TAB>title`;
  the summary of -c and the listings on stderr.
  `--json`: JSON Lines `begin` (session, query, groups with normalised
  terms, fields, statuses, context, max_count, extract,
  scholar_version; `near` only with --near), `record` per record (all,
  or the listed verdict):
  id, doi, title, status, verdict, groups (number, outcome, count,
  fields), unknown, notes (`other-version` first, #663; `not-in-fulltext`; `not-near`
  with --near),
  passages (field, place, page, text, groups), `near` (windows, only
  with --near),
  passages_total, fulltext (usable, reason, message, sha256,
  characters, pages (null without pages), version (ONLY for another
  version's text, absent otherwise, so other sessions' JSON is
  unchanged, tested; #663), xml ({source europepmc-xml,
  path, pmcid, sha256} or null, #526), pdf: {source doi-import (an import record
  marks it, DOI key) | url-import (an import record, a link's key) |
  unpaywall-link | doi-download (+ via: the candidate that delivered;
  + other_version: true when its record says so, #663) |
  doi-key (a file at the DOI key that nothing records) | pdf-url, path, sha256} or null without a PDF; `pdf_description`
  hashes the PDF only when asked (`cached_full_text(pdf_sha256=...)`,
  set for --json alone; other views' descriptions have no `sha256`, #521)
  and labels the first of `cached_pdf_for`'s candidates that is the PDF); `summary` (records, matched, absent, unknown,
  unknown_reasons; `other_version` (#663) only when there is one:
  {matched, absent, unknown} counts of records (all records, not only
  listed ones) whose searched full text was another version's; with --selectivity also `groups`: number, kind, text
  (as in begin, with the parentheses -e added), alone and without, each
  {matched, absent, unknown}; begin and record objects unchanged).
  `--selectivity` without --json: one line per group, `group N (text):
  alone A matched, B absent, C unknown; without it ...`, `-E ` before a
  regex, the -e parentheses around the whole group dropped
  (`grep_enclosed`), then the summary line, all on stdout; no record
  printed, no passage built (-C, -m ignored, as with -c); exit 0 if the
  full query matched a record. Without `--selectivity` the output is
  1bae15a's (19 views compared by the review of 7625cbc; counts equal to
  2k+1 real runs on 300 random queries).
  Usage errors (exit 2): no query, bad `--in` or
  `--status`, two of -l/-L/--unknown, `-c` with -L/--unknown/--json,
  `--with-title`/`-0` without a listing or with -c/--json, `--near`
  below 1, `--near` with a single group, `--selectivity` with -c, -l,
  -L or --unknown, or with a single group. Without `--near` the output is
  the base's (no `near` keys; status, stdout and stderr of 10 views
  compared on a scratch session against 2569387, only the `NEAR/3`
  refusal message changed, by its hint).
  Exit 0 if a record is listed, 1 if none, 2 on a usage error or a
  missing or unreadable session (as grep/rg for an unopenable file;
  `exit_on_unreadable_session(error, status=2)`).
  A reader that closes the pipe early (`| head`): exit 141 (128 +
  SIGPIPE, as GNU grep), no output, no traceback (#462). `sessions_grep`
  catches `BrokenPipeError` and calls `exit_on_closed_pipe()`, which
  points stdout at /dev/null first (else Python prints "Exception
  ignored" at exit). Without it click exits 1 = "nothing listed". Tested
  with a real subprocess pipe (`TestSessionsGrepClosedPipe`).
- **Recorded data** (`tests/data/textsearch/`, cited by identifier in
  textsearch.nw `sec:textsearch-recorded`): `checkpoints.tsv` (real
  checkpoint lines, name TAB line) and six trimmed excerpts of real
  cached texts (title lines without authors/affiliations/emails, then
  the lines around the model names, passages after form feeds that are
  NOT page breaks): five studies of #440 that must be matched by the
  name group, 2610.37888 that must be absent. The test simulates the
  page structure (parts on pages of their own, filler pages up to the
  full text's pages and average characters a page) and says so; each
  excerpt alone must be unusable.
- **Acceptance run** (orchestrator, 2026-12-05, on b46fa5f, read-only
  copy of a full-text session of 11,809 records, its name group): 354
  screened → 165 matched, 0 absent, 189 unknown (188 no-pdf), all 16
  keeps matched; 11,455 pending → 985 matched, 1 absent (2610.37888),
  10,469 unknown (10,466 no-pdf), 11 s. Only 24 usable full texts: the
  PDFs were never fetched (~25 cached texts for the session's DOIs), so
  the `cached_pdf_for` gap is not the main limit.
- **Timing** (synthetic, this machine, 2026-12-05, on b46fa5f, before the fix round): 2,000 records with
  3-page texts, 80 % with a PDF: 8.9 s for a selective name query (`-L`),
  19 s for a common word; 300 records with 10-page texts: 3.4 s and
  12 s.
- **Speed over thousands of texts** (#521, textsearch.nw "Speed over
  thousands of texts"; scripts in `doc/eval/textsearch-speed/`, each
  refuses to run without SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR):
  synthetic session (`make_session.py 3000 0.5 12`), 1,454 records with
  a 12-page PDF and a 9-16-page text (50-95 KB); laptop (i7-8565U, load
  about 1), base e24988c vs #521 (both commits), output, stderr and exit
  status identical (`compare.sh`): name group -L 33.8 -> 24.9 s,
  --unknown 37.2 -> 25.8, --json 35.9 -> 25.7, default 36.2 -> 26.5;
  `model OR students` -c 170 -> 41.2, -L 170 -> 42.2; two groups -l
  181 -> 41.8. **Gain by query**: about 1.4x for a selective name group,
  4-5x for common words. Fixed: passages only where shown, sentence
  starts once per field, term tried only at `term_candidates`, one-pass
  tokens, `NON_ASCII_RUN`, lazy `offsets`, PDF hashed once
  (`remembered_sha256`) and only for --json (an import is still hashed
  by `import_record_of`). Hashing: ~2.2 ms/MB (`bench_pdfs.py`; 3 MB
  padded PDFs via `make_session.py 1000 0.5 12 3`: 2.3-3.1 s of
  11.5-18.3 s saved per query without --json). Left, per text
  (`bench_text.py`, median of 30): tokens 6.4 ms (only when a term
  passes the prefilter), `judge_full_text` 5.3, normalise 3.1, squash
  2.7. **Not reproduced**: the issue's ~170 ms per text (14+ min for
  ~5,000 texts); synthetic now 17-29 ms (base 23-117 ms). Suspects not
  covered: MB-sized PDFs with real structure for PDFium to open, a cold
  disk, a concurrent `pdf fetch`. The real run is to be timed after a
  release (PR says "Part of #521"); never read the user's session or
  cache for it. Not done: parallel workers, a cache of judged texts.
- **Refining a full-text search locally** (#520, user documentation:
  cli.nw `sec:refine-locally`, after `sec:sessions-grep`): search into a
  session of its own, pilot (`sessions grep S names --unknown | shuf -n
  200 | pdf fetch --text --session S`, then grep the sample for yield,
  disk and time), fetch the rest if it pays, narrow with `-e`/`-c`/`-C`/
  `-E` (selectivity of a group = count without minus count with),
  `-l | llm classify S --ids -`; unknown is never absent. Cautions:
  OpenAlex stems (help.openalex.org/api/searching, "Last updated
  December 1, 2026", read 2026-12-06) while `sessions grep` matches
  tokens; a local exclusion is an exclusion by full-text search, record
  the command line (#461). All figures in it are from one case (the
  issue). Tool gaps, not documented as features: #521 speed (the section's note:
  grep is faster since #521, about 1.4x for name groups and 4-5x for
  common words on a synthetic session; the real case not yet timed).
  #524 landed: the stemming caution points to `--exact` (OpenAlex's
  unstemmed search; exploitable 134,179 vs 6,975,523 stemmed, recorded
  2026-12-07), and a caution says `"a b"~N` is sent to OpenAlex as
  proximity while `sessions grep` searches it as the phrase with a
  stderr note; the local proximity is `--near` between groups
  (`insecure -e code --near 3`).
  #522 landed: step 4 describes `--near N`, the cautions add that words
  of two columns run together count. #523 landed: step 4 shows
  `--selectivity`. `--near 70` is only the counterpart of #520's 400
  characters, not a default (orchestrator, 2026-12-07): on the review's
  16 kept studies (13 usable texts) `--near 70 --in fulltext` gave 9
  matched, 4 absent, 3 unknown (not-near distances 92, 147, 326, 375
  words); `--near 200` 11 matched, 2 absent; cause unchecked (passages
  not read, two columns not ruled out). Step 4 advises:
  how far apart two concepts stand varies by kind of study, so measure
  it: choose N from the not-near notes of known relevant records with a
  margin, check the known keeps stay matched (the "proximity suits one
  sentence" rule and the methods-section cause were dropped as unbacked
  in the fix round).
  `TestRefiningLocally` (cli.nw) runs
  the steps on the invented session of `TestSessionsGrep`; the fetch
  and the classify run are not run (network, model).
