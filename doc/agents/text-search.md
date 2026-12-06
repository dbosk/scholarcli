# Local text search: `scholar sessions grep` (#446, part A)

`textsearch.nw` (`scholar.textsearch`, no network) is the engine;
cli.nw `sec:sessions-grep` the command. Read-only: no request, the
session file is byte-identical afterwards (tested). Only `--extract`
writes: the `<hash>.txt` of a cached PDF, through `write_pdf_text`.
Part B (recording the run in the session, a `sessions decide`
exclusion label such as `names-absent-fulltext`, tagging) is not built;
`--json` carries what it needs.

- **Query** (`grep_query` → `GrepQuery`/`GrepGroup`/`Term`): read with
  `read_query`; its top-level groups are the groups counted (the
  numbers `scholar lint` gives). Each group's text is re-parsed with
  `QueryParser` into `("term", Term) | ("and"|"or", parts)`;
  side-by-side words are AND (in one field), a phrase keeps order.
  Refused (`GrepQueryError`, exit 2): unreadable (reason), NOT/ANDNOT
  (would make "absent" mean "has a word"; `-L` is the way), field codes
  and Scopus comparisons (`--in` chooses fields; `\:` for a literal
  colon), proximity, an unescaped `?`, a `*` inside a word or after a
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
- **Normalisation** (`normalise` → `NormalText(original, text,
  offsets)`): per character cluster NFKC + casefold (ASCII runs:
  `lower()`, fast path), then soft hyphen (+ following white space) and
  zero widths deleted; superscript/subscript digits (U+00B2, U+00B3,
  U+00B9, U+2070-U+209F) get a gap BEFORE them (GPT-4 + footnote 1
  would be gpt-41; CO + subscript 2 still finds CO2). `offsets` maps back to the original for passages
  (`original_span` keeps a ligature whole). Accents kept.
- **Tokens** (`text_tokens`): words split at letter/digit (`gpt4o` →
  gpt 4 o), symbols one each, gaps of four kinds (dashes include U+2043, U+02D7; U+00AC only
  before a line end): `GLUE` (none), `JOIN`
  (only `.`/dashes/`_`), `BREAK` (dash + line end, or U+FFFE, PDFium's
  joined line-end hyphen), `OPEN` (space, slash, ...). Any gap may stand
  between a term's tokens (Opus 4.8 = Opus-4.8 = opus-4-8 = opus4.8). A
  `BREAK` is read both ways: a gap, or a join a term token is spelled
  across (`re-\nleased`). Boundaries: each end is a whole token, as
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
  Python `re`, IGNORECASE, on `NormalText.text` (NFKC, casefolded, soft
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
  `FullText`): PDF by `cached_pdf_for(doi, pdf_url)` (DOI import,
  cached Unpaywall link, pdf_url; NOT PDFs found via S2 or a landing
  page: those are cached under an unrecorded URL → "no cached PDF").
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
  author has it too. Reasons and messages: `UNKNOWN_REASONS`.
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
- **Passages** (`passage_spans`, `passage_text`, `record_passages`):
  `-C` sentences each side (default 1), sentence ends after `.!?` + space
  except after a lone capital (initials), blank lines, form feeds; cut at
  300 characters per side per sentence (`...`); overlapping merged,
  touching kept apart; matches between `**`. Place: title, abstract,
  body, references (last heading line "References"/"Bibliography"/...,
  up to an appendix heading; none → body). Page = form feeds before + 1.
- **Command**: `scholar sessions grep SESSION [QUERY] [-e GROUP]...
  [-E REGEX]...
  [--in title,abstract,fulltext] [--status S]... [-l|--matched |
  -L|--absent | --unknown] [--with-title] [-0|--null] [-c] [-C N]
  [-m N (10)] [--json] [--extract]`. `-e` groups are AND-ed, each in
  parentheses. Default: matched records with passages, then a summary
  line (stdout). `-l`, `-L`, `--unknown`: the bare id, one per line, as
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
  scholar_version), `record` per record (all, or the listed verdict):
  id, doi, title, status, verdict, groups (number, outcome, count,
  fields), unknown, notes, passages (field, place, page, text, groups),
  passages_total, fulltext (usable, reason, message, sha256,
  characters, pages, pdf: {source doi-import (an import record
  marks it, DOI key) | url-import (an import record, a link's key) |
  unpaywall-link | doi-download (+ via: the candidate that delivered) |
  doi-key (a file at the DOI key that nothing records) | pdf-url, path, sha256} or null without a PDF; `pdf_description`
  labels the first of `cached_pdf_for`'s candidates that is the PDF); `summary` (records, matched, absent, unknown,
  unknown_reasons). Usage errors (exit 2): no query, bad `--in` or
  `--status`, two of -l/-L/--unknown, `-c` with -L/--unknown/--json,
  `--with-title`/`-0` without a listing or with -c/--json.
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
  12 s. Most time: normalisation, the squash, the title check, and
  tokenising fields that pass the prefilter.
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
  issue). Tool gaps, not documented as features: #521 speed, #522
  proximity, #523 per-group counts, #524 unstemmed OpenAlex and `~N`;
  update the section when they land. `TestRefiningLocally` (cli.nw) runs
  the steps on the invented session of `TestSessionsGrep`; the fetch
  and the classify run are not run (network, model).
