# Exports: provenance blocks, CSV, LaTeX and BibTeX

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Provenance Round-Trip

The `bibtex+prov` export format wraps each entry in a provenance comment
block (`% === provenance: <key> ===` + `CLAIM`/`FOUND-VIA`/`PICKED`/`QUOTE`/
`VERIFIED`/`COUNTER`/`DATE`). `scholar prov` keeps those blocks in sync with `scholar
notes`:

- `scholar prov import refs.bib` parses each entry's block(s) into that
  paper's note, **merging by `CLAIM`** (idempotent — re-importing never
  duplicates) and preserving any personal note prose. A block that
  gives a field name twice (`ProvEntry.repeated`) is not imported
  (#353): one stderr line "FILE: KEY (line L, block B): NAME is given
  more than once; the block is not imported", the entry's other blocks
  and the other entries are imported, exit 1 at the end.
- `scholar prov export refs.bib` writes a paper's stored block(s) back above
  its entry; personal prose is never emitted. Prints to stdout (count on
  stderr) by default; `--in-place/-i` overwrites the file. A block
  import refuses (`ProvEntry.repeated`) is kept byte for byte among the
  kept comment lines (`_kept_comment_lines(lines, refused)`, above the
  regenerated blocks; before, export deleted it), with one stderr line
  per block "FILE: KEY (line L, block B): NAME is given more than once;
  the block is kept as written, not exported"; exit status unchanged.

A note is parsed into ordered segments — `personal` (verbatim) or `prov`
(a parsed block) — by `_split_note_segments`. Entries are keyed by
reconstructing a `Paper` from the `.bib` fields and reusing `Paper.id`
(DOI, else title+author hash). Our `.bib` fields are escaped (#230),
so the id is recorded: `bibtex+prov` writes `% ID: <Paper.id>` in each
block (`ID` is in `PROV_FIELD_NAMES`), `prov export` writes the note's
current id into every block it emits, and `prov import` keys by it
(`_recorded_id`) and drops it from the stored note (`_without_ids`).
An entry's own DOI beats the recorded id (a paper that gained a DOI, a
block copied above another entry; a differing id is a WARNING naming
both); for a DOI-less entry the recorded id is tried like the other
candidates, by whether a note exists under it, and keys a new note
only when none does.
Without the line (old or hand-made files, plain `-f bibtex` for
export) `_paper_from_entry` tries existing notes: the id with the
`BIBTEX_SPECIALS` escapes undone, then a DOI-less note whose
`escape_bibtex` title equals the entry's and whose id that title and a
spelling of the first author's surname give (`_unescaped_spellings`
over `LATEX_UNICODE_PUNCTUATION`, `MAX_SPELLINGS`; `_noted_titles` is
built lazily, once per command), then the id of the text as written
(notes imported from hand-escaped files before #230); else the
unescaped paper. An import keeps an existing note's title.
`_unescape_bib` also drops the `\scholarnonlatin` wrapper (#234). When
an entry uses that macro, `search -f bibtex`/`bibtex+prov` print one
`@preamble{ "..." }` line with `review.nonlatin_definition()` before the
first entry (`review.nonlatin_bib_preamble`; biber copies it to
the .bbl; checked with pdflatex/xelatex/lualatex); no stderr hint.
Line breaks (#323): a provenance value is written on one comment line.
`prov_one_line` turns each line break of Python's `str.splitlines` set
(`\n`, `\r`, `\r\n` as one, VT, FF, U+001C-U+001E, U+0085, U+2028,
U+2029) into one space, for every value and header key of `bibtex+prov`
and `prov export` (`_render_prov_blocks`). Not a `%` continuation line:
the reader joins one with a single space (#176), so the break would come
back as a space anyway, and an indented or empty continuation would be
read differently. Before, text after a break stood outside the comment
and `@misc{x,` there was parsed as an entry. Tests:
`TestProvValuesStayOnCommentLines`.
All round-trip code lives in `cli.nw`'s
`<<formatter classes>>` and `<<prov command>>` chunks.
Entry places (#355, `sec:prov-bib-layouts`): `_parse_bib_entries(text,
library=None)` takes each entry's start/end line and key from
bibtexparser (`_bib_spans`: `start_line`, end = start + newlines in
`raw`; kinds entry/failed/control/failed control/text; a failed
entry's key from `BIB_FAILED_KEY`: after the `{`/`(`, also on the next
line, and only if a comma follows, so `@article{` + `title = ...` has
none; none -> not an entry); the comment run is walked UP from the entry over `%` lines,
stopping at the end of the last entry/control block read whole (not at
a failed one, whose `raw` runs on to the next `@`); a failed entry's
end is clamped above the next entry's run (else export writes it
twice); a second entry on one line is dropped. Reads the key on the
next line, `@article(key, ...)`, and `title = "a { b"` (the old brace
count swallowed every later block). `BIB_ENTRY_RE` and `_entry_end`
are gone; fields are still `_extract_bib_fields`, one per line.
Import/export now print bibtexparser's warning for a failed entry;
its line numbers are 0-based, prov check's 1-based (left so).
The prov readers (`_bib_spans`, `read_prov_bib`, `stray_prov_blocks`,
the check command) parse with `_prov_bib_library`: the `@` of every
line beginning with `%` is read as a space (same line count), since
bibtexparser knows no `%` comments and read `@smith (2019)` in a QUOTE
as an entry (key 2019) and `@misc{zz, here}` in a CLAIM as a failed
one, cutting the block. `--cited-from` (`_cited_bib_papers`) parses with it too (#364).

**`scholar prov check FILE.bib ... [--quotes] [--metadata]
[--allow-unbacked] [-f table|json]`** (#346, cli.nw `sec:prov-check`):
read-only on the `.bib`, notes and sessions (tested byte-identical);
no request except `--metadata`'s Crossref lookups. Reading
(`read_prov_bib(text, library)` -> `ProvCheckEntry`): the line reader of
`prov import` (`_parse_bib_entries`: blocks, wrapped fields, stacked
blocks, `ID`) joined with bibtexparser (entry fields whole,
LaTeX-decoded) on the 0-based start line (`ProvEntry.entry_start` ==
`Block.start_line`, equal by construction since #355; the command
parses each file once (`_prov_bib_library`) and runs the line reader
once (`_parse_bib_entries`), passing both to `stray_prov_blocks`
first, then `read_prov_bib`, which decodes entries in place;
`TestProvCheckReadsOnce` counts; `_bib_entry_type(lines, i)` takes the
lines split once, as splitting per block made 2000 entries take 10 s); DOI
and URL from the undecoded entry, read BEFORE `transform_entry`, which
mutates its argument (DOI via `read_bibtex_verbatim`, URL as written).
A `DuplicateBlockKeyBlock` (checked from `ignore_error_block`) and a
`ParsingFailedBlock` are errors; `@comment/@preamble/@string` skipped.
A block cut off by a blank line is missing (prov import skips it too).
Files are read as `utf-8-sig` (a BOM made the first entry blockless).
`stray_prov_blocks` (every header on a `%` line outside the runs
`_parse_bib_entries` attached and outside entry/control blocks read
whole) reports each block no entry directly follows (end of file, above `@string` or
`@comment`, cut off by a blank line; a header INSIDE `@comment{...}`
is not reported since #355, the base reported it) as an error with its
line and
header key: `ProvStrayBlock`, text "  KEY (line L): provenance block
with no entry directly below it", summary ", N blocks without an
entry", JSON `unattached` list and `summary.unattached`. A header key
(`% === provenance: KEY ===`) other than the entry's key is an error
naming both (prov import ignores the header key; bibtex+prov and prov
export always write the entry's key, so no legitimate mismatch).
Blocks: per block `prov_block_problems` over `PROV_REQUIRED_FIELDS`
(CLAIM FOUND-VIA PICKED QUOTE VERIFIED COUNTER; ID and DATE not
required): missing, empty, placeholder (`is_prov_placeholder`: the value
BEGINS with the word `TODO`, capitals, so `TODO: find it` is one and
"keep the TODO list short" is not; or the whole value a `<...>`
template, bare or as the whole of one pair of double marks,
`"<verbatim passage>"` (`QUOTE_PATTERN.fullmatch`, #359; `--quotes`
skips it like `TODO`); a location, `(<loc>)`, judged alike). A QUOTE passage, or a
part of one between ellipses (`quote_parts`), with no letter and no
digit (`prov_passage_has_words`) is a block error "holds no words",
with or without `--quotes`, and is never looked up.
Fields are found by the first word of the name (`prov_field_values`:
`QUOTE (p.3)` -> location `p.3`). A name given twice in one block is
an error (`repeated_prov_fields` counts the comment lines, kept as
`ProvEntry.repeated` by the line reader; its dict keeps only the last,
so prov import refuses the block too, see above).
No block: error; `--allow-unbacked` makes it a note (summary "N entries
without a block"). `--quotes` (`prov_quote_checks`): passages via
`quotes_in_reason` (double marks only; a QUOTE without one is not
checked); VERIFIED starting `abstract` -> the entry's `abstract` field
(none -> not checked), else full text from `pdf.cached_pdf_for(doi,
url)` (DOI import keys `doi_pdf_paths`, the link of a cached Unpaywall
answer `unpaywall.cached_pdf_link`, never a request, the `url` field's
download; first readable wins); text `pdf.pdf_running_text` (pages
joined, PDFium's U+FFFE line-end mark and `-` + line break kept as
`-`, lines joined). Match: `normalized_for_quotes` +
`fold_word_hyphens` (a hyphen between letters/digits removed on both
sides) + `quote_parts`/`quote_occurs` (ellipsis parts in order); every
passage checked, no 3-word minimum. A download resolved by Semantic
Scholar or the landing page is not found (their answers are not
cached). No cached PDF / unreadable / no text -> not checked (counted,
printed, not an error). Measured 2026-11-27 on arXiv 1706.03762v7 and
1810.04805v2: 6 of 6 quotes found, a misquote reported; keeping or
dropping the U+FFFE mark without the fold missed 2 resp. 3.
`--metadata` (`prov_metadata_checks`, `sec:prov-check-metadata`):
`crossref.fetch_bibliographic(doi)` (side entry `("bibliographic",
doi)` = `{title, subtitle, families, years}` written by
`_remember_work`, built-in types, no `CURRENCY_CACHE_VERSION` bump; an
older entry costs one request; `families` holds `family`, else an
organisation's `name`). Title (`metadata_title_result`, no threshold):
`metadata_fold` (casefold, accents/TeX/braces dropped, `[\W_]` runs ->
one space, any script kept) of the bib title must EQUAL Crossref's
title or title + subtitle; bib title = Crossref title + ":" + a
subtitle, Crossref holding none -> note "subtitle not in Crossref's
record" (counted in `summary.metadata.notes`, summary ", N notes";
the entry counts as agreeing); else differs. Authors: sorted folded
surnames (bibtexparser name parts of the author decoded a second time
with `keep_braced_groups=True`, so `{The Study Group}` is one name and
meets Crossref's `name`; `and others` dropped), compared only when
both sides have some; year (`year`, else `date`) in issued /
published-print / published-online (not `created`/`deposited`; no
`published` field read, unverified). Differ -> error; 404 ->
not checked "DOI ... is not known to Crossref" (no DataCite); failure
(`last_lookup_error` set: 429, 5xx, connection, cooldown) -> result
and finding level `lookup failed` (#356), "lookup failed: metadata:
Crossref: <reason>", counted apart (`summary.metadata["lookup
failed"]`, text ", N lookup failed" only when N > 0), not an error but
exit 1; no DOI -> not checked. Exit 1 on any error or failed lookup,
else 0; 2 for an unknown `-f` (before reading); 1 with one line for an
unreadable file (before any check; with `-f json` stdout still holds
`{"files": [... {"file", "error"}], "entries": [], "unattached": [],
"summary": null}`). Text: "FILE: N entries", per
finding "  key (line L[, block B]): [not checked: |note: ]message",
summary "E entries, B blocks, X errors[, U entries without a block][,
S blocks without an entry][; quotes: f found, m not found, u not
checked][; metadata: a agree, d differ, u not checked[, f lookup
failed][, n notes]]." JSON: `entries` (file, key, line, blocks,
findings, `quotes`/`metadata` when asked), `files` (file, error
null), `unattached` and `summary` (`prov_check_counts`). Left to the backing-claims skill: VERIFIED level
words, causal/quantitative claims verified at abstract level, COUNTER
wording and `see <key>`, missing DATE, QUOTE
without a location. Tests: `RequestTargets.answer(path, body,
status=200)` (conftest) serves a recorded body, or an injected status
(a 429 for the failed lookup); `make_pdf` /
`make_cli_pdf` take a list of lines.

## Half a character in an export (#885)

A stored lone surrogate cannot be encoded. Every file written for a reader
is opened with `errors=utils.WHOLE_CHARACTERS` (a registered error handler:
U+FFFD for a half, the character for two halves side by side), and the
CLI's callback sets it on standard output when its errors are `strict`, and
on standard error, where Textual draws the TUI, when that is UTF-8. A
new export file needs the argument too. What identifies a stored text by a
digest encodes with it as well (`abstract_digest`, the synthesis cache).

## `search -f csv` rows (#300)

`search -f csv` is tab-separated, written by Python's `csv` module
(`csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")`, default
quote mark `"` and `QUOTE_MINIMAL`); read it with
`csv.reader(f, delimiter="\t")` (cli.nw `sec:search-csv-rows`). The `#`
lines and blank lines are printed as before; only the header and paper
rows go through the writer. A row whose fields hold no tab, line break
or quote mark is byte-identical to the old f-string output (tested);
**behaviour change**: a field holding a quote mark, a tab or a line
break is now quoted, its quote marks doubled (in the tests' invented
sample, 3 of 20 titles, the ones with a quote mark). Before, a tab or
line break split the cell or row. `clean_metadata_text` keeps tabs and
line breaks (and decodes `&#9;`/`&#10;` into them), so ingest cleaning
does not prevent them. Reading (cli.nw `sec:search-csv-comments`, in
the `--format` help): the output is blocks of `#` lines, a blank
line, the header, the paper rows, a blank line; parse it whole with
`csv.reader(f, delimiter="\t")`, rows up to the first empty row are
comments, then the header, then papers up to the next empty row. Never
drop lines starting with `#` before parsing (a quoted title can hold
`\n#...`, a title can begin with `#`). `csv_comment` turns tab,
CR and LF in every `#` line into spaces (a query `x<TAB>"y` or
`a<LF>"b` used to open a quoted field that swallowed every row);
quote marks stay, since a comment row is one field beginning with `#`
(tested with `"a b"`, several blocks, `# Results:`/`# Search:`
errors with line breaks).

## Spreadsheet-safe CSV (`--spreadsheet-safe`, #285)

`sessions export -f csv|all --spreadsheet-safe` and `search -f csv
--spreadsheet-safe` (review.nw `sec:spreadsheet-safe`) write each cell
that begins with a character of `SPREADSHEET_FORMULA_STARTS` (`=
+ - @`, tab, CR, LF, full-width U+FF1D U+FF0B U+FF0D U+FF20: OWASP's
CSV-injection list, read 2026-11-20 at
https://owasp.org/www-community/attacks/CSV_Injection, no more and no
fewer), or with `'` itself, with one `'` in front
(`spreadsheet_safe_cell`). The page's tab prefix was not taken: the
same page lists tab as a trigger. The page wraps and prefixes *every*
field; prefixing only trigger cells and leaving quoting to
`csv.writer`'s minimal rule is scholar's choice (exact undo, other
cells unchanged for scripts; quoting every field changed nothing in
LibreOffice, comma import). Numeric columns (`CSV_NUMERIC_COLUMNS` =
`year`, the places, `llm_confidence`,
`classifier_confidence`; `SpreadsheetSafeWriter` finds them by header
name, so a new column is text; search's year likewise) go through
`spreadsheet_safe_number`: left alone only for an int, a float or a
string `float()` reads that equals its `strip()` (`"\t5"` is text), else treated as text (a session can hold
`"year": "=1+2"`; `Paper.from_dict` keeps it). Undo: drop the first
character of every cell, in any column, that begins with `'` (exact: a
leading `'` is doubled, and a number left alone never begins with
`'`). `#` lines and headers are unchanged. In `search` the prefix is
put on the cell before `csv.writer` writes it, so a cell beginning with
a tab or line break stays one quoted cell (tested; LibreOffice read it
as one text cell, the old unquoted row as a formula). Off by default
and byte-identical without it (checked against e7dc5f5): scripts read
the raw file. To make it the default, set
`cli.SPREADSHEET_SAFE_DEFAULT = True` (the flag has
`--no-spreadsheet-safe`; `None` = not given). With another format it is
refused (exit 2; search: not csv/auto, before searching; export: not
csv/all, before loading). Limits, also in both helps: it protects only
a reader that uses the file's own separator (comma for the export, tab
for search; a semicolon import of the safe export gave the same
formulas as the raw one for a field holding `a;=1+2`); LibreOffice
shows the `'` as part of the text; Excel may drop the prefix on save
and reopen (the page). LibreOffice 26.2.6.3, tried 2026-11-20; Excel
not tried. Not covered: `sessions check -f csv`, the screen sheet.

## A selection: `sessions export --limit` (#865)

`sessions export --limit PATTERN` (cli.nw `sec:export-limit`; the
pattern and the matcher are the TUI's limit, review-sessions.md "The
limit") hands each generator a `Selection` (limit.nw; `pattern`,
`decisions` in session order, `total`, `unknown`). Not for the screen
sheet (refused, status 2). Each document says it is a selection:

- CSV (`generate_csv_report(selection=)`): the selected records, same
  columns; no caption and no session count in the file, so nothing to
  reword; `--spreadsheet-safe` works per cell, unaffected. The command
  prints "The pattern P selects N of the session's M records."
- Report (`generate_latex_report(selection=)`): lists, summary tables
  and `.bib` = the selected kept + discarded, with the keys of the whole
  session
  (`build_review_decisions_latex(decisions=)`; themes/motivations of
  the selection only); research context, searches, Summary counts and
  the abstract's counts stay the session's;
  `report_selection_sentence` ("The lists of this report hold only the
  records that the pattern \texttt{P} selects: N of the session's M
  records (k kept, d discarded and p pending). Every other count in
  this report is the whole session's.") ends the abstract and is the
  body of a `\section{Selection}` before the lists.
- Audit table (`build_audit_table_latex(selection=)`, review.nw "A
  table of a selection"): rows = the whole table's rows (built from
  all copies) that hold a selected copy (`AuditRow.records`);
  the screening and hand-added sentences get the decisions of those
  works only; searches, dates, samples stay the session's. Caption:
  template `caption_selected` ("Hit list" / "Träfflista", not "Full
  hit list"), `track_text` += `selected` (", selected by the pattern
  \texttt{P}" / ", urval enligt mönstret \texttt{P}", so the
  short caption has it), unique = `n_unique_selected` ("N of M unique
  hits" / "N av M unika träffar", M = rows of the whole table).
  `--bearing-only` keeps its template with the same two changes.
  A row shows its work's best copy (as in the whole table), so under a
  pattern on the status a listed row may show another status than the
  selected copy's (`~s d ~Y ^off$` can list a "kept" row); said in the
  export's help.
- The recipe for one theme is `'~s kept ~Y ^THEME$'` everywhere (help:
  `cli.LIMIT_THEME_HELP`, shared by export and grep): `~Y` is an
  unanchored regex search, so a bare `~Y THEME` also selects
  `THEME-online`, `no-THEME`; the anchors meet the folded label (`~Y`
  ignores case). No exact-label atom was added.

## LaTeX Output: Standalone, Fragment, Audit Table

`review.py` owns the shared LaTeX pieces: the escapers (`escape_latex`,
`escape_bibtex`: one pass, Unicode punctuation mapped to TeX, single
Greek letters and math symbols in math mode, symbol-only characters
beyond Latin Extended-B (`☆`, emoji) dropped so pdflatex never sees
them), `mend_latex` for a model's own LaTeX, never for plain text
(`sec:mended-latex`; llm-screening.md, "Mending at the assembly"),
`LATEX_PACKAGES` (with `amsmath` before `hyperref`, for a synthesis's
formulas; `csquotes` before `biblatex` and
`\SetCiteCommand{\parencite}`, for the syntheses' `\blockcquote`, #834;
csquotes keeps a long quotation in the line in a footnote, float or
parbox, and makes a block of it elsewhere; a plain test pins the order),
`latex_document` (compilable skeleton, escaped title), `latex_fragment`
(body plus a `%` header telling the includer which packages,
`\addbibresource` line and biber run it needs; `\addbibresource` is
preamble-only, so a fragment can only instruct), `refsection`,
`build_review_report_abstract` (the first line of the research context and
the providers' names and reasons escaped; no full stop after ? or !), the two
report body builders (`build_review_provenance_latex`,
`build_review_decisions_latex`) and the audit table
(`build_audit_table_latex` / `generate_audit_table`).

Dashes (#333, `review.nw` `sec:unicode-dashes`): `LATEX_UNICODE_PUNCTUATION`
maps U+2010, U+2011, U+FE63, U+FF0D and U+2043 to `-`, U+2012 to `--`,
U+2015 and U+FE58 to `---`, U+2E3A and U+2E3B to two and three em
dashes (U+2212 was mapped already, in `LATEX_MATH_SYMBOLS`). Both
escapers share the table, and a mapped character is not flagged as
beyond T1, so it is no longer dropped (it joined the words around it).
Ingest (`clean_metadata_text`) is deliberately unchanged: the DOI-less
hash id is built from the cleaned title (#120 is the precedent for an
id change). `TestUnicodeDashes` covers every character and compiles one.

Text in other scripts (#220, `review.nw` `sec:non-latin-text`): every
run of letters/digits pdflatex cannot set in T1 (Cyrillic, CJK, Arabic,
Greek *words*: 3+ letters or an accented one; single Greek letters stay
math) is wrapped in `\scholarnonlatin{...}` by both escapers, never
dropped (`split_nonlatin`; a run bridges spaces, digits and punctuation
between such characters, stops at a Latin letter, brace or backslash;
specials inside are escaped). Also flagged: the 213 code points in
U+0080..U+024F that T1+utf8 inputenc does not set up (`T1_UNSET_RANGES`:
C1 controls, `ĸ`, `ħ`, `ſ`, most of Latin Extended-B; exactly what
`t1enc/ts1enc/omsenc/utf8enc.dfu` of TeX Live 2025 leave undeclared,
checked by compiling each code point and by
`test_t1_ranges_match_the_encoding_files`); a word holding a flagged
*Latin* letter (Unicode name `LATIN…`, e.g. Vietnamese) is wrapped
whole. The `.bib` keeps it the same way. A table row's first escaped
cell goes through `latex_row_cell` (`{}` before a leading `[` or `*`,
else unchanged), so `\\` before it cannot read `[conference paper]` as
a length (audit table, provider-specific queries table; the others
start with `\citetitle` or a number). Readable characters beyond the
cutoff are rendered, not wrapped: ligatures U+FB00–FB06 folded by NFKC
(`LATIN_LIGATURES`, only these), super/subscripts U+2070–209C to
`\textsuperscript{}`/`\textsubscript{}` (`LATEX_SCRIPT_CHARS`, built
from names + NFKC; script minus → `-`), `ℓ` → `\ensuremath{\ell}`,
`ʻ ʽ` → `` ` ``, `ʹ` → `'`; other spacing modifiers U+02B0–02FF do not
make a run text (`SPACING_MODIFIERS`), so alone they are dropped. Cc
controls are dropped inside runs too (they stop the T2A recipe).
`latex_document` loads `\usepackage[T1]{fontenc}`
(`STANDALONE_FONTENC`) before `LATEX_PACKAGES`: in OT1 `\textquotedbl`
(any quoted query) and `« » ð þ` … failed; the one line is the only
change to Latin-only standalone output. Fragments do not load it (the
host's choice, like inputenc).
`latex_document`/`latex_fragment` add `nonlatin_definition(marker)`
only when the output uses the macro (`uses_nonlatin` over title,
abstract, body, appendix and the `bib_text` callers pass), so Latin-only
output is byte-identical: three `\providecommand` lines, the text under
XeTeX/LuaTeX (`\ifdefined\XeTeXversion`/`\directlua`), else the marker
`[non-Latin text]` (`NONLATIN_MARKER`; audit table:
`AUDIT_STRINGS[lang]["nonlatin"]`, sv `[icke-latinsk text]`). Standalone:
in the preamble; fragment: in the body before first use, with a `%`
header saying how to define it first (pdflatex Cyrillic:
`\usepackage[T2A,T1]{fontenc}` +
`\newcommand{\scholarnonlatin}[1]{{\fontencoding{T2A}\selectfont #1}}`).
Separator (#262): where a wrapped run touches a letter or digit of the
source (CJK written against Latin: `\u5b66\u4e60Mac OS X...`), both
escapers write `\scholarnonlatinsep{}` between them (`NONLATIN_SEP`,
`_touches_text`; never next to a space or punctuation, so such output
is byte-identical). `nonlatin_definition(marker, separator=True)`
prepends `NONLATIN_SEP_DEFINITION` (empty under XeTeX/LuaTeX, else
`\ `; deliberately no test of whether `\scholarnonlatin` is defined:
an earlier fragment or a cited scholar `.bib`'s `@preamble` defines it
too, and the marker then ran into the Latin words), added by
`latex_document`/`latex_fragment`/`nonlatin_bib_preamble` only when
`uses_nonlatin_sep`; the fragment header then tells a host whose
`\scholarnonlatin` prints the text to add
`\newcommand{\scholarnonlatinsep}{}` (without it: a space where the
scripts touch). `uses_nonlatin` detects either macro; `cli._unescape_bib`
drops the separator before the wrapper; the `--cited-from` reader
(bibtexparser decoding) already drops it (pinned). pdflatex prints
"[non-Latin text] Mac OS X [non-Latin text]", also after an earlier
fragment and after a cited new or old-style `.bib`
(`TestNonLatinSeparatorCompiles`).
An audit row whose title keeps no letter outside such runs
(`only_nonlatin_letters`) also prints `(paper id)` (`doi:…`, else the
hash id; `audit_title_cell`, `AuditRow.nonlatin_title`), and
`build_audit_table_latex` warns once per table counting those rows.
`TestNonLatinCompiles` (marker `latex`, registered in `pyproject.toml`;
`-m "not latex"` skips; skipped without latexmk/biber/engine/pdftotext)
compiles the standalone report and both fragments in a pdflatex+T1 host
and the table under xelatex and lualatex (DejaVu Serif, `pdftotext`
shows the text; the lualatex run covers the `\directlua` line); the
fixture has a quoted query, a `[`-row, `ĸ`, `CO₂`, a ligature. About
30–60 s in all.

- `scholar sessions export -f latex [--standalone|--no-standalone]` →
  `generate_latex_report(session, path, standalone=True)`. Always writes
  the sibling `.bib` (`build_report_bibtex`). Every `.bib` writer (this
  one, the synthesis's `_build_bibtex_content`, `search -f bibtex`)
  starts the file with one `@preamble{ "..." }` line defining
  `\scholarnonlatin` (`nonlatin_bib_preamble`, joined by
  `bibtex_file_text`) when an entry uses it (#243), so a user's own
  document can cite it; plain files are unchanged. The report's
  document then has both definitions (`\providecommand`: first wins,
  same text). Standalone output is byte-identical to before; the
  fragment wraps its body in a `refsection` so the host's
  `\printbibliography` is not polluted by the report's `\fullcite`s.
- `scholar llm synthesize -f latex [--standalone|--no-standalone]`: the
  document ends with the decision record (`build_review_decisions_latex`)
  as `\appendix` inside a `refsection`, after `\printbibliography`, so the
  References list exactly what the prose cites (discarded and uncited
  kept papers stay out). Standalone embeds the bib via
  `\begin{filecontents*}[overwrite]{<stem>.bib}` (`overwrite`: LaTeX
  otherwise keeps a stale file of that name); `--no-standalone` requires
  `--output`, writes `<stem>.bib` next to the `.tex` from
  `SynthesisResult.bibtex`, and is rejected for markdown.
- **How the synthesis was written** (#810, llm_review.nw
  `sec:synthesis-with-tools`). With tools (the default), a LaTeX
  synthesis gets `\section{How the synthesis was written}` after the
  decision record's `refsection` (`reading_appendix_latex`, passed to
  `_assemble_latex_synthesis` as `reading_appendix`): the model, the
  grouping used, and a `description` item per section and the
  conclusion (`\item[{title}]`, braces since a title may hold a `]`;
  papers, or drafts read for the record whose `kind` is
  `conclusion-tools`; the keys whose full texts were read, tool and
  model calls, tokens, told to submit, reused), all `escape_latex`d.
  The full record is JSON beside the output, `<stem>.evidence.json`
  (only with `--output`); the appendix names that file
  (`\texttt{...}`) or says the record was not kept. The provenance
  block of both formats gets a "Sections" line (`grouping_used`, #826):
  Markdown `- Sections: ...`, LaTeX `\item[Sections]`, listing the
  grouping's sections with their themes (the saved grouping; the
  one-run merges of `--suggest-groups` are gone, #833). `--no-tools`
  output differs from before only by that line (the dry-run prompts
  are byte-identical, pinned).
- **A key belongs to one paper for good** (#993, #849; review.nw
  `sec:stored-cite-keys`, `TestStoredCiteKeys`). `ReviewSession.cite_keys`
  maps key -> `decision_id`, in this direction so that no key can name two
  papers; no entry is ever taken out. A verdict, a corrected name, title or
  year, a rename, an adoption, a new search change no key; a removed paper's
  stays taken; a folded decision's reaches the survivor through
  `retired_decisions` and is an alias (`ids = {...}` in the `.bib`; biber
  resolves it, BibTeX and `backend=bibtex` do not: undefined, never the wrong
  work), and its own again when the fold is undone.
  - **Ask `session_cite_keys(session, beside=())`** and nothing else:
    `keys[decision]`, `keys.others(decision)` (aliases). Copies of one paper
    (`copies_of_each_paper`) share a key and one `.bib` entry
    (`build_report_bibtex`, the synthesis's too: `_synthesis_bibliography`);
    two titles under one DOI have two. Records that got keys as two papers:
    the first given is the key, the rest aliases (order of the map), also when
    the record that has it is discarded or reset; removing that record does
    move the key. `beside` = undecided papers: their keys are not stored but
    told (`_told_keys`, this process only), kept from other papers, and theirs
    when they are decided (`scholar mcp --decide`, #993 review).
  - Given (`give_cite_keys`) to each decided paper, kept ones first, then
    discarded (`report_order`): at a load with `record_baseline` (files from
    before get the keys of their last report: no difference for 197,808
    decided papers in 296 sessions, except the second records of 2 discarded
    papers held twice), after the merge of a save, and when asked. An export
    writes no file. Pending papers have no key.
  - Merge (`merge_cite_keys`, `sec:merge-cite-keys`): union; a key that both
    gave stays with the file's paper, ours gets a new one and a warning names
    both (`tell_keys_lost`; in `sessions merge` of a co-author's copy, `of_copy=`,
    ours stand instead, #820); of two keys of one paper the file's is the key.
    Our keys are followed by the decision object
    (`keyed`, taken at the start of the merge), not by the id, which the merge
    can give to another paper; a record brought back takes its keys along
    (`give_keys_back`). An older scholar drops the map; the next load
    gives keys anew. No new session format: what is left is not wrong.
  - A blind reader's tools, and those of the model that reads one paper, make
    their keys from the papers shown (`assign_cite_keys`): a session key's
    letter tells of a paper that is not shown.
- **Names in the .bib**: `bibtex_names` writes the author field in both
  writers (`format_bibtex_entry`, `BibTeXFormatter`): "John Smith Jr." as
  `Smith, Jr., John`, the only form in which BibTeX reads a suffix, a name with
  a recorded surname as `García López, Ana`, every
  other name as stored. `_split_bib_authors` reads it back with
  `given_name_first`.
- **One key scheme** (#85, `review.py`): `cite_key_base` = surname
  (`utils.author_surname(name, paper.surnames)`: the recorded one, else before
  the comma in `Smith, John`, else the last word, also `jr2020` for `John Smith
  Jr.`) lower-cased and reduced to letters/digits
  (biber-safe; `O'Brien`
  → `obrien`, `Smith-Jones` → `smithjones`, `Müller` kept) + year or
  `nd`; `unknown` without author. `assign_cite_keys` suffixes clashes in
  list order from `a` (`smith2024`, `smith2024a`, …, `z`, `aa`), past
  those `taken`. It makes the keys that a session then remembers (above), so
  changing it changes those of sessions not saved since January 2027. The
  synthesis cache hashes the keys its prose cites (`_theme_cache_key`'s
  `cited_as`; with tools they are in the hash of the opening).
  `search -f bibtex` and
  `bibtex+prov` have no session and use the scheme alone, which the help says
  (#122, `cli._keyed_papers`: keys assigned
  once over all results in output order); this changed their keys
  for comma-form names, apostrophes and clashes. Their title, author
  and journal go through `escape_bibtex` like the export's `.bib`
  (#230; before, raw `& % $ # _` and symbols stopped pdfLaTeX); the
  layout, field order and DOI (verbatim in biblatex) are unchanged.
  Every field of both writers (`format_bibtex_entry`, the search
  formatter's `_format_paper`) goes through `review.bibtex_field(name,
  value)` (#304, review.nw `sec:bibtex-field-values`). `doi`/`url`
  (`BIBTEX_VERBATIM_FIELDS`, `bibtex_verbatim_value`): as given except
  an unpaired brace (`unpaired_braces`, counted as biber counts), a
  backslash before a brace or at the end, and C0 controls, which are
  percent-encoded (`%7B %7D %5C %00`..`%1F`); `read_bibtex_verbatim`
  is the exact inverse and is applied to the DOI by both readers
  (`_cited_bib_papers` for `--cited-from`, `_paper_from_entry` for
  `prov import`) and to the `% ID:` line (`bibtex+prov` and `prov
  export` write it encoded, `_recorded_id` decodes; a line break in a
  DOI split the line and lost the entry). Exactly invertible: a `%`
  followed by zero or more `25` and then a writer code (`7B 7D 5C
  00`..`1F`, `BIBTEX_BEFORE_CODE`) is written `%25`; the reader decodes
  a code and such a `%25` (`BIBTEX_VERBATIM_ESCAPE`), nothing else, so
  `%20` stays and the DOIs `10.5555/a%7Db` (written `a%257Db`) and
  `10.5555/a}b` (written `a%7Db`) stay two papers (table
  `tab:bibtex-verbatim-escapes`; inversion tested on a generated set
  with every code after 0 to 3 `%25`). The `%25` rule is for the DOI
  and the ID line only (`exact=`): the `url` field keeps round 2's
  encoding, so a URL's own `%7B` stays and its link is unchanged
  (checked with `pdfinfo -url`). Old `.bib` files (DOI holding the text
  `%7D`): `prov import` keeps the DOI as written when the block's `ID`
  is that DOI's id (`<<keep the DOI as written when the recorded id
  names it>>`); `--cited-from` tries the decoded DOI, then the DOI as
  written for entries not matched by DOI (`_cited_bib_papers` returns
  `as_written_dois`), naming those on stderr. Other provenance fields carry no
  line break (placeholders, dates, fields parsed line by line), except
  FOUND-VIA's query (#323, left open: a shell command). Text fields (`bibtex_text_value`): tab
  and line breaks -> space, other C0 dropped (biber 2.21 core-dumps on
  a NUL); then `escape_bibtex` (review.nw `sec:latex-titles-in-bib`; the
  decoder `latex_text_pieces` is in utils.nw `sec:latex-titles`, shared with
  the ingest, providers.md "Provider Text Cleaning"): a value
  with a backslash is read as LaTeX by pylatexenc (declared dependency
  since #304; bibtexparser 2 depends on it) and written as its Unicode
  text only if every command is on the allow-list: accents
  (`LATEX_ACCENTS`, not `\d \b \t`), letters (`LATEX_LETTERS`), font
  commands and switches, escaped specials, `\textendash
  \textemdash \ ` (`LATEX_TEXT_ALLOWED`), and inside math only the
  decoder's one-character no-argument symbol macros plus the math
  alphabets (`_math_allowed`). Anything else (`\cite \url \href
  \footnote \ref \input`, environments, unknown) -> literal. Also
  required: strict parse, every backslash starts an allowed macro, at
  most `LATEX_DECODE_MAX_CHARS` 4000 characters (longest real title
  2042) and `LATEX_DECODE_MAX_DEPTH` 8, every decoded character
  settable (`_settable_in_bib`: Latin in T1 or mapped by the escaper; math
  alphanumerics U+1D400-1D7FF NFKC-folded), non-empty, and no exception
  (any `Exception` -> literal; `\href` raised IndexError, deep nesting
  RecursionError). Only command nodes are decoded; a math span without
  a command (`$x^2$`) stays as written. `^` is now escaped
  (`\textasciicircum{}`; outside math it stopped pdfLaTeX, checked on
  main; `escape_latex` always escaped it). Fuzz in the suite: every
  macro the decoder knows x 10 shapes, seeded, 5 s cap. `\{`/`\}`
  decode to `LatexBrace` ->
  `\textbraceleft{}`/`\textbraceright{}`. Anything else: every backslash
  -> `\textbackslash{}` (`BIBTEX_SPECIALS`), a still-escaped `\{`/`\}`
  -> brace commands. Printed (main / every backslash escaped / now):
  `Caf\'e` Café / Caf\'e / Café; `The \textit{wolf}` The *wolf* / The
  \textitwolf / The wolf; `{\em x}` *x* / \em x / x; `$\alpha$-stable`
  stops / $\alpha$-stable / α-stable; `x\y`, `C:\dir\new` stop / literal
  / literal (table `tab:latex-titles`). The report's `escape_latex`
  still prints titles as stored, which since #329 are decoded at ingest
  (math as written). Values
  without a backslash never reach the parser (byte-identical). Then an
  unpaired brace -> the same commands. No output
  value holds a backslash before a brace or at its end (bibtexparser
  then loses the entry, biber does not). Paired braces stay. 3 of 6,594
  papers of two copied real sessions write differently (2 titles with
  a backslash, 1 with a control character); keys never change.
  bibtexparser 2.1's writer was tried and not used: it encloses values
  unchecked and doubles braces on a second write. Biber counts `\{`
  as a brace, so there is no BibTeX escape for an unpaired one.
  `TestAwkwardBibCompiles` (latex marker) compiles such a report.
  `prov import/export`
  match entries by `Paper.id`, never by key, so old `.bib` files still
  round-trip.
- **Columns and criteria from the label kinds (#793 phase 4,
  maintainer 2026-12-17; review.nw `sec:audit-decision-column`,
  `sec:audit-columns-width`).** Supersedes the column, verdict,
  criterion and caption-sentence details of the #773/#782 bullets
  below where they differ. Columns: Title | Year | Database | Decision,
  then Reason only when a *listed* row (after `--bearing-only`) has a
  reason in words (`AuditRow.reason_text`, `audit_reason_text`, no
  ". " prefix any more), then Themes only with `--themes` or a
  `--theme` (sv Titel | År | Databas | Beslut | Skäl | Teman).
  `--theme TAG=NAME` strips and folds TAG (#815: tags are stored
  folded, so `--theme ML=...` names `ml`;
  `test_a_theme_named_in_another_case`).
  Widths per set (`AUDIT_COLUMN_WIDTHS`, `audit_column_spec`):
  4 columns 0.45/c/0.10/0.28; +Reason 0.25/0.10/0.17/0.27; +Themes
  0.36/0.10/0.20/0.13; all six 0.19/0.10/0.15/0.19/0.13;
  `test_every_set_of_columns_sets_without_an_overfull_box` (latex
  marker, A4 article, en/sv x 4 sets, fails on any Overfull). The
  Decision cell (`audit_decision_words`): verdict, ": " + criteria of
  its own kind (keep: inclusion labels; discard: exclusion labels, or
  the guessed criterion), then the labels of the other kind in
  parentheses (or, for a discard without inclusion labels holding the
  mark, "(bears on the claim)"), then maker/confidence, then notes:
  "\emph{kept}: supports the claim", "\emph{discarded}: no abstract nor
  full text", "\emph{discarded}: no full text (supports the claim)",
  "\emph{discarded}: new-scheme (bears on the claim)". Of the four
  categories only the deciding (last) one is shown; other labels of a
  kind all, in tag order, once. Words (`AUDIT_STRINGS[lang]["labels"]`,
  `audit_label_words`): no-fulltext "no full text"/"fulltext saknas",
  no-abstract-nor-fulltext "no abstract nor full text"/"varken
  sammanfattning eller fulltext", insufficient-information "too
  unclear to judge"/"för oklar för att bedömas" (true under its old
  and new meaning), dataset-record "data set record"/"datamängdspost",
  no-abstract "no abstract"/"sammanfattning saknas", computable-data
  (phase 2's default inclusion label)
  "data from which the results may be computed"/"data som resultaten
  kan beräknas från"; a review's own
  label by its NAME (escaped, `\_\allowbreak{}` after each underscore,
  since an underscored name ran 57pt out of a six-column cell), not
  its meaning (a screener's sentence, too long; the name is what the
  caption counts), never by a `--theme` name. A parenthetical inside
  the parentheses becomes a clause (`audit_words_in_parentheses`):
  "\emph{kept} (other topic, false hit)". Kinds: `AuditLabels(kinds)`
  from `audit_labels(session)`; `audit_label_kind` = declared kind, and
  a dropped default keeps its default's kind. A declared theme is never
  a criterion: #789's rejected case (`--theme ml="machine learning"` on
  a discard [ec-pop, ml], ml declared a theme) reads "\emph{discarded}:
  ec-pop" (`TestAuditDecisionColumn`). Names change nothing (the 12-16
  rule, upheld by the maintainer 2026-12-18): undeclared, ml is guessed
  as the criterion whatever `--theme` says, until its kind is declared.
  Undeclared labels: `audit_guessed_criterion` = the old rule (last tag
  of a discard without category, note or declared exclusion label) over
  labels WITHOUT a kind, skipping the mark and the label of a chain
  (`given_labels`, #1003); the export warns once:
  "audit table for S: N label(s) have no declared kind and are taken as
  exclusion criteria: a, b; declare each with `scholar sessions labels
  S kind LABEL KIND`, or, for a label without a meaning, `scholar
  sessions labels S define LABEL "MEANING" --kind KIND`" (`kind` is
  refused for a label without a meaning, as most old own tags are).
  `audit_exclusion_criterion(..., labels=)`: a declared exclusion label
  (the last) even beside a note, else the guess. Rule breaks (since
  phase 2 merged): `AuditRow.rule_breaches` = `audit_rule_breaches`
  = phase 2's `label_rule_breaches` by `stored_decision_kinds` (a
  dropped default keeps its default's kind, as `audit_label_kind`),
  only the deciding category (`deciding_labels`), minus
  `discard-without-exclusion` when the table guesses a criterion (the
  only audit-specific step). So on a session of one record per work
  the warning's rows = `sessions check-rules`' records less the guessed
  discards (`test_the_warning_agrees_with_the_listing`); elsewhere a
  row is a work read by its shown decision. Counted: keeps with an
  exclusion label ("\emph{kept} (adjacent subtopic)"), keeps without an
  inclusion label (also untagged keeps: the row reads "kept" with no
  ground, which the rule forbids), discards without an exclusion
  criterion (theme-only, `[dataset-record]`-only, untagged, note-only).
  One warning: "N row(s) break the rules of the label kinds and are
  shown as their labels stand: K kept with an exclusion label, B kept
  without an inclusion label, D discarded without an exclusion
  criterion; `scholar sessions check-rules S` lists the records" (zero
  counts left out). The caption is narrower, `audit_rule_break` (read
  off `audit_rule_breaches`): `AUDIT_BREAKS_KEPT` for a keep with an
  exclusion label, `AUDIT_BREAKS_DISCARDED` for a discard that holds a
  label of some kind and no note; untagged discards stay unclassified
  (#777/#780), note rows are read by their note. Orders and caption
  places unchanged. A `--theme` for
  a label declared inclusion or exclusion warns ("--theme names N
  label(s) the session declares an inclusion or exclusion label, not a
  theme, so the Themes column leaves them out: ..."). Caption:
  one sentence per column present, `columns_decision` (with the
  confidence), `columns_reason`, `columns_themes` (`{columns}` slot of
  both templates); new criteria phrases "excluded for lack of a full
  text", "... of both an abstract and a full text", "excluded as too
  unclear to judge" (sv with `_one`); discards with a rule break and no
  criterion are counted apart as "N discarded without an exclusion
  criterion" (`extra_no_criterion`), not among "other hits"; a
  criterion is named by its label, never a theme's name. Record
  criteria (`audit_record_criteria(labels)` over `AUDIT_RECORD_REASONS`
  = `AUDIT_RECORD_CRITERIA` + no-fulltext, no-abstract-nor-fulltext,
  keeping those of kind exclusion or none, plus `AUDIT_RECORD_THEMES`
  = {dataset-record} unless declared inclusion): dataset-record is a
  theme (shown only in Themes, never a criterion, never counted as
  one; alone it counts among the discards without an exclusion
  criterion) but still about the record (maintainer 2026-12-18, #678 holds):
  a discard of a data set's record never outranks the article's
  decision, in the ranking of copies or the tier sample
  (`audit_record_reason` finds it where it finds a note, when no tag
  judges the work; `test_a_data_set_record_says_nothing_on_the_work`).
  `AUDIT_RECORD_CRITERIA` itself is unchanged (read by
  `bears_tag_problem`; `label_fit` and `categories_offered` read the
  kinds since phase 2). The tier sample
  (`tier_sample_verdict(..., labels)`, `tier_sample_counts`) reads the
  session's kinds. The Themes column leaves out labels declared
  inclusion or exclusion and the row's criterion, guessed too (one kind
  per label). CLI: `sessions export -f table --themes` (refused with
  another format, exit 2, like `--cited-from`); `--theme` adds the
  column.
- Columns (#773, maintainer 2026-12-16: "We give a free text reason
  for discarding (or keeping). That is the reason we should give for a
  discard or keep. Not the themes."; "We can include a separate column
  containing the themes of the paper."): Title | Year | Database |
  Reason | Themes (sv Titel | År | Databas | Skäl | Teman), widths
  0.26/c/0.10/0.30/0.13 \textwidth (0.09 for Database overran by
  3.3 pt in English; widths per set of columns since #793 phase 4,
  above). Reason =
  verdict (`audit_verdict`) + `audit_reason_text`: ". " + text, the
  human's `human_reason` on a source in `REVIEWED_BY_A_HUMAN`, else the
  machine's whose call is the verdict (unreviewed, or reviewed and not
  `is_example`): `agent_reason` for agent sources, `llm_reason` for LLM
  ones, marked "Agent: "/"Model: " (sv "Agenten: "/"Modellen: ",
  `reason_by`); none for a correction, a human-source decision (machine
  fields are kept as the record of the call), an unknown source, a
  stale human reason under a machine source (`audit_given_reason`
  picks the text); whitespace collapsed, `escape_latex`. Long reasons
  (maintainer 2026-12-16, opt-in cut, review.nw
  `sec:audit-long-reasons`): printed whole by default, and the export
  warns (logger, stderr) for each *listed* row whose reason exceeds
  `AUDIT_REASON_LENGTH` (500): "audit table for S: the reason of ID has
  N characters, and its row may run off the page; --truncate-reasons
  cuts reasons at 500 characters" (`AuditRow.paper_id`,
  `AuditRow.reason_length`, counted before escaping). With
  `--truncate-reasons` (a flag, no length: the warning's limit, like
  `--truncate-titles`) the reasons are cut with `shorten_title` (500
  characters set in 22 lines of the column), each cut row is logged
  ("... (N characters) is cut at 500 characters (--truncate-reasons)"),
  and the caption adds, before the cited rule and the databases,
  "Reasons longer than 500 characters are shortened." / "Skäl längre
  än 500 tecken är förkortade." (`reasons_cut`) when a listed row was
  cut. `--truncate-reasons` with `-f all|csv|latex` exits 2 ("applies
  to the audit table only"), like `--cited-from`; the other table
  options are still ignored there. Verdict words (#782, maintainer
  2026-12-16: "papers kept by a model or agent are also counted as
  kept. The property of being verified by a human is a separate
  property."; review.nw `sec:audit-table`, `audit_verdict`): EVERY
  decided row, whoever decided, reads `\emph{kept}`/`\emph{discarded}`
  (`strings[status.value]`, sv behållen/utesluten) + ": category" where
  one; a bearing discard "\emph{discarded}: supports the claim" / "...:
  bears on the claim" (`bears`); a criterion discard "\emph{discarded}"
  alone; a note row "\emph{discarded} (recorded, not cited)" (verdict
  before the notes: #780's first part; its second part, a theme moving
  a note-only keep, is open). A machine's decision then names its maker
  and confidence (`audit_maker`): "(model, 0.90)" / "(agent, 0.85)" (sv
  "modell"/"agent"; an unknown source "source unknown" / "okänd
  källa"), "(model, confirmed, 0.90)" (sv "bekräftad") when a human
  confirmed it (reviewed and not `is_example`), "n/a"/"saknas" without
  a confidence; a human's own or changed decision has neither. No row
  says "unreviewed"/"unconfirmed" (strings `unreviewed_kept`,
  `unreviewed_discarded`, `excluded`, `bears_excluded`, `kept_uncited`
  removed; chunks `<<label a decided record without tags>>`,
  `<<label a machine's row by its notes>>`, `<<label a keep the text
  does not cite>>` gone). A *decided* record without any tag reads its
  verdict ("\emph{discarded} (model, 0.80)"); a decided untagged keep
  is kept (order 0) since #782, an untagged discard keeps
  `AUDIT_ORDER_PENDING` (#777 open for discards); a pending record still
  reads "pending, unclassified". Note rows keep
  their notes; only Scholar's notes are notes (`audit_note_tags`) and
  only they are lent. Themes (`audit_theme_tags`: not a category, note,
  the mark or the label of a chain; criteria included; `reason_tags` is
  defined through it;
  `audit_themes_cell`): the themes of the copy that gives the row plus
  those of the copies in `REVIEWED_BY_A_HUMAN` whose status equals the
  row's (maintainer 2026-12-16; the first version's union of every copy
  showed a human discard's and an unreviewed agent discard's tags on a
  kept row: probe keep [supports, ml] + human discard [not-about-code]
  + agent discard [wrong-field] gives "ml",
  `test_only_confirmed_copies_decided_alike_give_themes`); an unreviewed
  copy only when it gives the row; a record criterion
  (`AUDIT_RECORD_CRITERIA`) only from the row's copy; `--theme`-named
  first in option order
  under their names, the rest alphabetical (casefold); joined ", ".
  `--theme` changes no row, order, count or reason, only this column and
  the name of a named criterion in the caption's count
  (`TestAuditThemeOnlyNames`, `TestAuditThemesColumn`). Caption: "The
  Reason column gives the decision on each hit and the reason given for
  it{confidence}. The Themes column gives the themes of the decision
  shown and of the work's other records that a reviewer decided on
  alike." (sv "Kolumnen Skäl ger beslutet om varje träff och skälet som
  angavs för det{confidence}. Kolumnen Teman ger temana för det visade
  beslutet och för verkets andra poster som en granskare beslutade
  likadant om.").
  Every exported table changes with this: the fifth column, the
  verdict words, the reason text, and no theme or unnamed tag in the
  reason.
  `sessions decide` used to warn of a keep left with an adjacent or
  off-topic category (`keeps_not_bearing_lines`, #773); since #793
  phase 2 the rules of the kinds refuse such a keep instead
  (review-sessions.md, "Rules of the kinds").
- `scholar sessions export -f table --lang en|sv --label L --track T
  --theme TAG=NAME -o base` writes `base.tex`, always a fragment: one
  row per *work* (`audit_work_key`: title and first-author surname
  (`author_surname`; a blank author gives an empty surname; DBLP's
  homonym number is stripped first, #233) reduced to case-folded
  letters and digits, year ignored; joined
  provider strings like `openalex; dblp` are split, mapped to codes and
  deduplicated, keeping only the names `decision_provider_evidence`
  supports (#191, see Data Models); the best copy gives the row its reason,
  category, confidence, status, order and year (#204, one sort key
  `audit_copy_rank` = (tier, order, within-kept, discard,
  unreviewed): tier 0 = a keep or
  discard of the *work* by a confirmed source, i.e. not
  `is_unreviewed`, topical criterion discards included; tier 1 = such a
  keep or discard by an unreviewed/unknown source (#664); tier 2 =
  pending copies and discards of the *record* (an
  `AUDIT_VERSION_NOTES` note, or a reason in
  `AUDIT_RECORD_CRITERIA` = `no-abstract`, `insufficient-information`,
  `dataset-record`, `no-abstract-title-only` (the last two since #678,
  maintainer's option (a) 2026-12-12), found by `audit_record_reason`:
  the discard's criterion (every tag is read, `--theme` or not:
  maintainer 2026-12-16, #773 reversed #678's skip of named themes),
  or, for a discard with neither category nor criterion that holds a
  note (a note row), its latest tag that is not a note or the mark, if
  that is a record criterion, and
  with no such tag `no-abstract-title-only` if held (review-727 SHOULD
  1: the first version took the first record criterion anywhere and so
  overrode a later topical criterion); so `[no-abstract-title-only]`
  and `[no-abstract, recorded-not-cited]` are about the record, while
  `[not-literate-programming, no-abstract-title-only]` and
  `[no-abstract, off-topic-field, recorded-not-cited]` stay about the
  work (`test_a_topical_criterion_beside_a_record_note_judges_the_work`); a discard holding a category stays about the work,
  dataset-record or not (the maintainer keeps this; follow-up #728).
  `dataset-record` means a data set, replication package or other copy
  OF an article's work (built-in meaning narrowed 2026-12-13; since
  #793 a default label of kind theme, which gives no verdict, and since
  #793 phase 4 no record criterion of the audit, see the first bullet
  and review-sessions.md "Glossary"). OPEN GAP (#728, behaviour not changed):
  a data set record discarded under a category still represents its
  work; hpc-cli holds 445 such discards (299 adjacent, 86 off-topic,
  32 supports, 28 qualifies), which give 437 rows without `--theme`,
  60 of the caption's 175 "excluded although judged to bear"
  (`doc/eval/record-criteria/datacat.py`; an earlier count of 74 took
  only discards whose category was the last tag);
  pinned by `test_a_confirmed_data_set_record_does_not_discard_the_work`,
  the issue's case of a confirmed `[dataset-record, bears-on-claim]`
  copy and an unreviewed keep), whoever made them; on equal
  order a confirmed copy wins, not the machine's copy and its
  confidence; a human "qualifies" discard thus beats an
  unreviewed "supports" keep and stays out of `--bearing-only`. #782
  keeps this rank (review.nw `sec:audit-row-copy` argues it: copies
  compete for one row, the checked verdict is the better statement
  about the work and is the one the caption's check count is about).
  An unreviewed keep of only a note, "\emph{kept} (agent, 0.80)
  (recorded, not cited)", beats even a human
  `duplicate-record-of-cited-source` discard at equal order 6, whose
  note then shows as another copy's, and a human `no-abstract` discard,
  on purpose: the row is kept at order 6, the criterion
  leaves no trace in the row (criterion discards lend nothing) and the
  caption's "excluded for lack of an abstract" count drops by one,
  since a record criterion says nothing about the work (pinned by
  `test_an_unreviewed_keep_beats_a_human_record_criterion`). Year
  (#664): the year of the best-ranked copy that has one, i.e. the
  winner's, else the next in rank (`year_rank`, strict `<`, so the first
  of equal rank; `<<merge the copy's year into the row>>`; tested over
  all six orders of a pending 2022 / unreviewed keep 2024 / human keep
  without year)),
  but the notes of every copy
  are united, #196: `collect_audit_rows` passes the other copies'
  `audit_note_tags` (what each copy's own row shows as notes: its
  tags among Scholar's notes, nothing else since #773; pending copies
  included, after the pending label), one list per copy, to
  `audit_reason(..., also_notes=)`; the row's own notes first, then the
  lent ones in decision order, each once, after
  `AUDIT_STRINGS[lang]["other_copy"]` "another copy: {notes}" /
  "en annan kopia: {notes}" (`other_copies` "other copies:" / "andra
  kopior:" when 2+ copies lend a note the row does not show already;
  #664: a record-level note such as a review's `dataset-record` on a
  discarded Zenodo copy read as the cited paper's own; Scholar cannot
  tell the review's own record tags from work tags like
  `cited-in-report`, so every lent note is marked; its one known record
  note, `AUDIT_RECORD_NOTES` = `no-abstract-title-only`, is never lent,
  though a winner still shows its own; since #678 the never-lent list is
  `AUDIT_RECORD_CRITERIA` itself (`AUDIT_RECORD_NOTES` removed), so
  `dataset-record` is no longer lent at all: the DevGPT row read
  "supports the claim (0.90) (another copy: dataset-record)" under
  `--theme` and now reads "supports the claim (0.90)"
  (`test_a_data_set_record_lends_no_note`); the marking tests use a
  review tag Scholar does not know, `replication-package`. Measured on
  copies of 39 of the maintainer's 198 sessions (those where
  `doc/eval/record-criteria/prefilter.py` found a decision #678 could
  touch), base vs branch, plain and with every keep tag named as a
  theme, by `doc/eval/record-criteria/measure.sh BASE_SRC BRANCH_SRC
  SESSION...` (dump.py + compare.py): no row's status, order or
  criterion and no caption figure changed; under `--theme` the lent
  `no-abstract`/`dataset-record` left 216 rows in six sessions
  (hpc-cli 107, cli-efficiency 85, unix-lineage 19,
  help-answers-terminal 2, insecure-code 2, newer-models 1));
  themes are not lent as notes but reach the Themes column (#773:
  `test_themes_and_criteria_go_to_the_themes_column`); a
  lent version note makes the row a version row for the caption). The
  per-decision CSV is unaffected. The *last* category tag
  is the decision (`decide -t` appends while the status stays the
  same; a status change replaces the old category, #177); confidence is
  shown for unreviewed and human-confirmed LLM or agent rows, not for
  changed ones, and
  such a row without one shows `AUDIT_STRINGS[lang]["no_confidence"]`
  (`n/a`, `saknas`) because the caption promises a confidence. A
  machine row with only notes (#773, `<<label a machine's row by its
  notes>>`) shows its own notes, then the confidence, then lent notes
  in parentheses ("recorded, not cited (0.70)"); since #782 every row
  reads verdict, maker and confidence, then its notes: "\emph{kept}
  (model, 0.70) (recorded, not cited)"; an unreviewed agent keep [ml]
  (0.80) is "\emph{kept} (agent, 0.80)", kept at order 0.
  Whose
  confidence (#262): `audit_reason_and_confidence` also returns the
  origin when the label shows one (`audit_confidence_origin`: agent
  sources → `agent`, LLM and unknown sources → `llm`; `audit_reason`
  drops it), kept as `AuditRow.confidence_by`; `audit_confidence_sentence`
  picks `confidence_llm`/`confidence_agent`/`confidence_both` or none
  from the *listed* rows (both caption forms, `{confidence}`), then
  `audit_proposal_clause`: how many machine-classified rows the model
  proposed in a conversation (#635, `AuditRow.proposed`, "and confirmed
  by the reviewer" when all are). Numbers
  (#262): `audit_number(value, strings, decimals=None)` with
  `AUDIT_STRINGS[lang]["decimal_mark"]`/`["group_separator"]` (en `.`
  `,`; sv `,` `\,`), grouping from 1000, for every confidence and every
  caption count (categories, extras, k of n queries/searches, semantic
  n); years, DOIs, ids, dates never. Column head `provider` is
  "Database"/"Databas". The
  escapers decode HTML entities, strip inline markup, repair
  cp1252/Latin-1 mojibake and turn `"` into `\textquotedbl{}` (babel
  shorthand). Titles are printed whole unless `--truncate-titles`
  (word boundary near 180 characters, ellipsis). An empty table logs a
  warning. The CSV's last column is `paper_id` for `decide --paper-id`. Tags split three ways: category tags (`supports-claim` …),
  note tags (`AUDIT_STRINGS[lang]["notes"]`: `recorded-not-cited`,
  `duplicate-record-of-cited-source`, `extended-tech-report`, …) and
  theme tags (the rest, the mark `bears-on-claim` excepted; the Themes
  column).
  Vocabulary (#773, maintainer 2026-12-15): *cited* means the main
  prose of the paper the table backs cites the work, which only
  `--cited-from` can tell (Scholar does not read the prose); *kept* /
  *discarded* are the review's decisions. Without `--cited-from` the
  table never says "cited" (only the reviewer's own notes do,
  "recorded, not cited", "... of a cited source": the reviewer knows
  the prose). Until #773 a human keep under a theme or without tags
  was "cited" (a guess that changed with the tags and, the theme list
  being an allowlist, with `--theme`: SafeJIT's tags read "cited:
  qualifies ..." order 0 without names, "qualifies ... (...)" order 2
  under the workaround; a keep with only a category read "supports
  the claim", order 1). *Kept* (order 0, `AUDIT_ORDER_CITED`, which
  holds the cited rows with `--cited-from`) = a keep by a decision
  of ANY source (since #782; until then only `human`, `llm_reviewed`,
  `agent_reviewed`) with no tags or any tag that is not a note (the label
  of a chain is not counted, #1003)
  (`audit_keep_reading` -> `AUDIT_READS_KEPT`; it does not take
  `--theme`), label `\emph{kept}` (sv `\emph{behållen}`;
  `audit_keep_label` removed in #793 phase 4) + ": category",
  then the maker and confidence (`audit_maker`), then notes and the
  reason in words: "kept: supports the claim (model, 0.93)", "kept". A keep
  with only notes stays an "other" row ("recorded, not cited"): a
  kept row would count a duplicate twice or contradict the note.
  Every table exported without `--cited-from` changes: the word in
  the rows and the caption ("21 kept (2 of them supporting ...)", sv
  "21 behållna (varav ...)", singular "behållen"; `n_kept*` strings,
  chosen by `top_word`), confirmed keeps with only a supporting or
  qualifying category move from order 1-2 to 0, and confirmed machine
  keeps show their confidence. *Bearing* (maintainer
  2026-12-15): a keep that supports or qualifies, is under a theme or
  is untagged. A confirmed keep as `adjacent-subtopic` or
  `off-topic-false-hit` reads "kept: adjacent subtopic" (sv
  "behållen: angränsande delämne") but keeps its category's order (3/4;
  `<<place a kept row by whether it bears on the claim>>`), so it is
  not in `--bearing-only`, is counted in the caption under its
  category ("2 adjacent", not under "kept"; counts are by order, so they
  still add up to the unique hits), and `sessions check` files it as
  adjacent / other topic (`check_bucket` reads the order). Its category
  decides also when it holds a theme (`test_the_category_outweighs_a_theme`).
  `--theme` never changes which rows are kept, their order or the
  counts (`TestAuditThemeOnlyNames`: one session, no `--theme` / one
  naming a tag the rows hold / one naming another tag: same rows,
  order, status, kept works and both captions, but for a named
  criterion's name). Copy ranking (`audit_copy_rank`) is (tier, order,
  within-kept, discard, unreviewed): the within-kept part (review of
  PR #776, changed in the review of PR #785) is `audit_kept_rank`, the
  rank the rows sort by: supports, qualifies, then a keep under a theme
  or untagged (a theme beside a category no longer counts as no
  category), so a human's qualifying and a model's supporting keep
  give the supporting row in either session order, with and without
  `--cited-from` (`test_between_kept_rows_the_category_decides`), and a
  supporting keep beats a theme-only one, whose themes the row still
  shows when it is confirmed
  (`test_a_supporting_keep_beats_a_keep_under_a_theme`); the discard part
  (#773) makes a keep beat a discard of equal tier and
  order (`test_on_equal_order_a_confirmed_keep_beats_a_discard`:
  adjacent keep vs adjacent discard, either session order); it never
  touches order 0 (no discard has it) or the last tier (pending copies
  are order 5, record discards never are). Otherwise the order decides
  between confirmed copies: an off-topic keep (4) loses to an adjacent
  discard (3) (`test_a_keep_off_topic_loses_to_a_discard_as_adjacent`),
  as before #773. A keep's order no longer depends on names, so the
  winner is the no-names winner
  (`test_the_theme_list_does_not_change_which_copy_wins`).
  `--theme` reaches neither the ranking nor the counts: since the
  maintainer's decision of 2026-12-16 `audit_exclusion_criterion`,
  `audit_record_reason` and `audit_copy_rank` take no theme names.
  `sessions check` (`check_bucket`: order 0 = bearing) counts a human's
  supporting keep as bearing and an adjacent / off-topic keep as
  adjacent / other topic
  (`test_a_human_keep_of_an_adjacent_work_is_not_bearing`); since #782
  a machine's unreviewed keep under a theme or untagged is bearing too
  (was "unclassified", `test_an_llm_keep_without_category_is_bearing`),
  and `--bearing-only` lists such rows; `sessions
  decide`'s line on a replaced human keep is `no_longer_kept_note`,
  from `audit_place` (order, and kept per `audit_keep_reading`, since
  a kept row need not be order 0): "no longer counts it as kept by the
  review[, and --bearing-only leaves it out]; with --cited-from it is
  still cited if the main prose cites it", the bearing-only part only
  when the row was listed before (not for an adjacent keep,
  `test_a_kept_adjacent_work_is_no_longer_kept_but_was_not_bearing`);
  since #782 a machine's keep over a human's keep is still kept, so the
  line comes only for a discard or a keep of only notes
  (`test_the_line_says_what_the_audit_no_longer_counts`). The decide
  warning on an adjacent/off-topic keep still fires only for a human's
  or confirmed keep (unchanged by #782: an unreviewed adjacent keep's
  row never moved).
  Otherwise the last category tag (`audit_category`),
  with the maker and confidence for LLM or agent rows; notes are
  appended in parentheses, note-only rows are "other". No label
  names a theme (#773; before: a named theme on kept/cited/uncited
  keeps, #765, and unnamed tags as notes, which hid a named one on the
  other rows, review of PR #776); the themes are in the Themes column
  (review.nw `sec:audit-themes-column`), the reason in words after the
  verdict (`sec:audit-reason-text`).
  That is the rule *without*
  `--cited-from FILE.bib` (repeatable, `-f table` only, else exit 2;
  #218, review.nw `sec:audit-cited-from`/`sec:audit-cited-entries`).
  With it, *cited* = the main prose cites the work (the .bib holds the
  works the main prose cites; help "a .bib of the works the main prose
  cites"), whoever decided: the CLI
  reads the files with bibtexparser 2 (`_cited_bib_papers`, NOT `prov
  import`'s line reader, which misses wrapped fields and bare years:
  322 of 529 titles in intropy's `ltnotes.bib`; `LatexDecodingMiddleware`
  plus the `names` functions called directly, since the name
  middlewares skip a field spelled `Author`; the DOI from the
  undecoded parse, since decoding turns `--` into an en dash; year
  from `year`, else
  `date`; a second reading surname first when it names another surname,
  so `Lopez Gallucci, N.` matches either stored form), skips entries
  without title and DOI and counts unparsable blocks (stderr), and
  `match_cited_entries(entries, session)` reuses the sessions check's
  lookup (`matching_entries` over `session_match_index`: DOI incl.
  version-link DOIs, else `audit_work_key` under `none_tells_apart`;
  failing both, a second chance, #272: `match_loose_title` on
  `loose_title` (a trailing edition phrase `, 2nd edition`/`(3rd rev.
  ed.)`/`second edition`: digit ordinals of any size, word ordinals
  first-tenth, not after the/a/an, not when it leaves no word; and,
  on a side without authors only, a leading chapter number before a
  title with no lower-case and some upper-case letter) on both titles;
  `matched_by` `CHECK_BY_LOOSE_TITLE`; the bib's `edition` field, the
  entries' optional third element, read by `edition_number`, else its
  title's phrase (`entry_edition`), must equal an edition the session
  title names, one side alone matches, candidates naming the entry's
  edition drop those naming none; still `none_tells_apart`,
  author-less records by title, else same surname; candidates that
  differ in (named edition, surname) → no match,
  `CitedEntry.ambiguous`, else all of them. An entry naming an
  edition that the first lookup found only by title on records naming
  no or another edition takes the records naming that edition
  (`same_edition=True`) when there are any; a DOI match stands;
  `audit_work_key` and `sessions check` deliberately unchanged)
  → `CitedEntry.works` (the `record_names` of the matched decisions: their paper
  ids, or decision ids where one DOI has two titles, #1027; work keys
  until December 2026, which marked the row of a namesake too, #949) →
  `collect_audit_rows(..., cited_works=)`: a row is cited when one of its
  `AuditRow.names` is; ask rows by these names, never by `audit_work_key`.
  Of namesakes (several rows of one work key) `cited_namesake` takes the one
  matched by DOI, else the one of the nearest year; an entry that fits
  several alike cites none (`CitedEntry.namesakes`, named on stderr, counted
  as "that could be several of its works", not as "not in the session") → `audit_reason(..., cited=True/False)` per copy
  (None = the kept rule). Copies are still ranked on the screening's order
  (`audit_reason(cited=None)`), so the citation never changes which
  copy gives the row. Kept/pending + cited → order 0 (`\emph{cited}` +
  category, machine confidence kept; pending: ", pending,
  unclassified"); discarded + cited → own reason + note "cited in the
  text"; a keep not cited (any source) → category order (a review
  keep "\emph{kept}: category"), else "\emph{kept}, not cited in the
  text" (#782: was "kept, not cited ..." without the emphasis) (`audit_uncited_keep`, `AuditRow.uncited`;
  own caption count `extra_uncited`, ahead of duplicates). Caption
  gets `cited_rule` before the databases (en/sv), also when nothing
  matched. stderr: match counts (DOI / title / [title without
  edition or chapter number, only when > 0] / not in session), the
  loosened entries (key: bib -> session title) and the ambiguous ones
  (nothing extra when all match as before), then
  `cited_text_disagreements` lists the excluded WORKS (a matched row
  discarded; one group per work with the entries citing it, line
  "keys: short title" with the WORK's title as its row shows it (the
  first copy's; `CitedWorkGroup(title, entries)`; it was the first
  entry's, wrong for an entry citing two works), e.g. "dahl2019,
  dahltitle: Human discarded";
  re-review of PR #789: it counted entries) and the not-held entries
  (key: short title); the excluded are also in the caption's cited
  count as "discarded", the not-held are not (no row). Order: cited (0), `supports-claim` (1),
  `qualifies-claim` (2), `adjacent-subtopic` (3),
  `off-topic-false-hit` (4), pending (5), other (6). The status wins
  over the category (#89): a *discarded* row whose category is
  `supports-claim`/`qualifies-claim` (`audit_excluded`) is never in
  orders 0-2; it sorts as other (6) with reason "\emph{discarded}:
  <category>" (a machine's with maker and confidence after it; until
  #782 "<category>, excluded") and the caption
  counts it apart (`extra_excluded`), so
  `--bearing-only` never lists a rejected hit. Since #399 a discard
  without a category marked `bears-on-claim` (beside its criterion) is
  the same kind: one predicate, `excluded_although_bearing(status,
  tags)` (`audit_excluded(decision)` calls it), row
  "\emph{discarded}: bears on the claim" (a machine's "...: bears on
  the claim (agent, 0.80)", sv "\emph{utesluten}: relevant för
  påståendet (agent, 0,80)"; until #782 "bears on the claim, excluded
  (conf)"; the criterion is a theme since #773), order 6, `excluded=True`, so counted in `extra_excluded` (one
  number for both kinds, worded "{n} excluded although judged to bear
  on the claim" / "uteslutna trots att de bedömts som relevanta för
  påståendet"; before: "classified as bearing" / "klassats som
  relevanta") and never under "excluded by the criterion".
  `audit_exclusion_criterion` skips the mark. A hand-written discard
  holding the mark AND a bearing category is labelled by the category
  ("\emph{discarded}: supports the claim"). The mark is refused beside
  no-abstract/insufficient-information/version notes, so it never
  meets the record-only discards (review-sessions.md). The other rows (6) are
  counted by kind (#169): rows with a version note
  (`AUDIT_VERSION_NOTES`) as "duplicates or other versions of kept
  sources" (`extra_other_kept`; with `--cited-from` "... of cited
  sources", `extra_other`; review of PR #776), discards under an
  exclusion criterion (`audit_exclusion_criterion`: a discard with no
  category and no note tag, its last tag that is not the mark, named
  by `--theme` or not; the row shows it in Themes; e.g. `no-abstract`)
  per criterion as "excluded by the criterion <tag or its --theme
  name>" (`no-abstract`:
  "excluded for lack of an abstract", `AUDIT_STRINGS[lang]["criteria"]`),
  the rest as "other hits" (all localised). Criteria are the review's own labels, so
  there is no fixed list. The caption never
  names the session (it is a `%` comment in the fragment) and ends with
  a full-name-first "Databases searched:" ("Sökta databaser:", #262)
  sentence built from the providers
  the session searched (search records that answered at least once,
  zero hits included, plus the rows; rows only for old sessions). A
  database known only from records without an outcome and from no row
  is listed after it, "Also queried, with no recorded outcome: DBLP."
  (`AUDIT_STRINGS[lang]["unrecorded"]`, #188; the shortfall tuple's
  7th count); one
  whose `SearchRecord`s carry errors is marked
  "failed for k of n queries" / "incomplete for k of n queries"
  (localised), and one that failed every query outright is not
  named. How the searches were run (`via`) is counted before that
  (`audit_via_notes`, #450): "bulk search for 3 of 5 queries", with the words
  of each way in `AUDIT_STRINGS[lang]["via"]` (a test compares them with the
  providers' `*_VIA*` constants; DBLP has its own note). Retired search records (#275, review.nw `sec:audit-retired`)
  are left out of the databases and dates sentences and the shortfall
  notes (`build_audit_table_latex` passes `current_records`);
  `audit_retired_sentence` then adds "{n} earlier searches that have
  since been retired are not counted here." / sv "{n} tidigare
  sökningar som sedan har strukits räknas inte här." (singular
  `retired_one`; `audit_number`), and a row code known only from
  retired records (`retired_only_codes`) is not named among the
  databases but in that sentence, code first (`audit_coded_names`):
  "; rows coded WoS (Web of Science) were found only through them"
  (sv "; rader märkta ... hittades bara genom dem"; singular "it" /
  "den"). Semantic (ranked) codes are never named there; the semantic
  sentence appears for a current semantic record or an OA-sem row and
  counts from all semantic records, retired too. Rows are untouched. Without
  retired records the caption is byte-identical. `--bearing-only` lists only orders 0-2 and states the other
  counts in the caption: without extras "the A adjacent and B false
  hits" (`unlisted_pair`), with extras each group with its noun and
  `audit_joined_list` putting "and"/"och" before the last ("the A
  adjacent hits, the B false hits, 2 unclassified and 1 ..."); the
  `extra_*` strings have no leading comma (the full caption adds ", ").
  Cited rows by category (#765, #787, review.nw
  `sec:audit-cited-counts`): *cited* = the text cites the work (in the
  `.bib`), independent of the screening (maintainer, #773); the
  parentheses say what the screening made of the cited works. With
  `--cited-from` the cited count is of EVERY work the text cites: the
  rows at order 0 (kept or pending) plus the cited discards
  (`AuditRow.cited` and DISCARDED; review of PR #789: a caption said
  "3 cited" above six cited works, "0 cited" when all were discarded).
  A cited discard's row keeps its own place, reason and "(cited in the
  text)"; only the count moves: adjacent, false hits and the extras
  (criteria, excluded, other) are counted over the rows that are not
  cited discards (`<<set the cited discards apart from the other
  counts>>`, `counted`), and the unique hits are both together. It is
  ALWAYS divided into parts that add up to it, in the order of the rows
  (#787, `<<divide the cited count by what the screening made of the
  works>>`): supporting the claim, qualifying or contradicting it
  (these two given together, a zero too, when either is not 0), kept
  without a category, judged adjacent, judged off topic, not yet
  screened (pending), discarded (one part whatever the category or
  criterion: the row gives the free-text reason (if any) and its Themes column
  the criterion (#773: the Reason column holds the reason, not the
  themes; the review of PR #789 put the criterion back into the Reason
  and was reverted); no caption sentence counts the cited discards by
  criterion, "N discarded" is all (maintainer, 2026-12-17);
  sv "uteslutna"/"utesluten"); other parts
  of 0 are left out. "6 cited (1 of them supporting the claim, 1
  qualifying or contradicting it, 1 not yet screened and 3 discarded)
  and 1 more kept (...), 0 adjacent, 1 false hit"; `--bearing-only`
  does not list the cited discards and names them among the unlisted:
  "the 3 discarded works the text cites are not listed" (sv "de 3
  uteslutna verk som texten citerar listas inte", singular "det 1
  uteslutna verk ..."; `unlisted_cited_discarded[_one]`). That
  unlisted list (the form with items, used once an extra, a cited
  discard or a count of 1 is in it) leaves out the groups of 0
  (re-review of PR #789: "the 0 adjacent hits, the 0 false hits and
  ..."), and its verb is `not_listed[_one]` ("is not listed" when the
  groups hold one row in all; sv "listas inte" always), counted from
  `extra_counts`, which `add_extra` keeps beside `extras`; the pair
  "the 0 adjacent and 0 false hits are not listed" keeps its zeros
  (`TestAuditUnlistedGroups.test_a_group_of_none_is_left_out`). The stderr
  warning "the text cites N works that the session excludes" counts
  works too, so it equals the "N discarded" part (an entry that finds
  two discarded works is in both groups). "28 cited (3 of them supporting the claim,
  16 qualifying or contradicting it and 9 not yet screened)", "15 cited
  (8 of them ..., 6 ... and 1 judged adjacent)", "21 cited (21 of them
  kept without a category)", "1 cited (1 not yet screened)" (before
  #787: "1 cited", "21 cited", and the 9 and the 1 left out). sv
  "28 citerade (varav 3 stöder påståendet, 16 kvalificerar eller
  motsäger det och 9 ännu inte granskade)"; sv parts agree in number
  with their own count ("1 bedömd som angränsande" / "2 bedömda som
  angränsande", "behållen/behållna utan kategori", "bedömd som felträff
  / bedömda som felträffar", "ännu inte granskad/granskade"). Keys
  `n_cited_parts[_one]`, `cited_of_them[_one]` (en "of them" on the
  first part, dropped for one cited row: "1 cited (1 supporting the
  claim and 0 ..."), `cited_supports`, `cited_qualifies`, `cited_none`,
  `cited_adjacent`, `cited_offtopic`, `cited_pending`,
  `cited_discarded` (`n_cited_split` removed). No part says "cited". The uncited keeps that bear follow
  as "and 280 more kept (238 supporting the claim and 42 qualifying or
  contradicting it)" (`n_more_kept[_split]`, orders 1-2,
  `cited_and_kept`, slot `{bearing}` of both templates); when no
  uncited keep bears, the cited count stands alone, "21 cited (...), 1
  adjacent", sv likewise (review of PR #785; it read "and 0 more kept",
  "och ytterligare 0 behållna"). `TestAuditCaptionCitedParts` checks
  every combination of the nine kinds (with three discard kinds) adds
  up and no cited discard is counted again as adjacent or false hit. Before #765, "21 cited, 0
  supporting and 0 qualifying" read as if nothing supported the claim;
  before #782 the two counts were "N more supporting the claim, M more
  qualifying ..." (`n_more`, removed). Counts still add up to the
  unique hits; "of them" because a cited row may have no or a
  non-bearing category. Without `--cited-from` (#773, #782) the count
  is of EVERY kept row that bears, whoever decided: "301 kept (238
  supporting the claim and 63 qualifying or contradicting it)", with
  ", ... and 4 without a category" (sv "varav ... och 4 saknar
  kategori", `n_kept_split_none`) when a kept row has no bearing
  category (a theme or no tag), so the parts add up; no division when
  no kept row has a bearing category ("21 kept"; dividing would read
  "0 supporting ..."); no "more" slots (the issue's caption said "0
  kept (...), 238 more supporting the claim, 63 more ..." for a session
  machines screened alone). `TestAuditCaptionKeptCategories`
  (`test_the_keeps_of_machines_alone_are_kept`); the caption never says
  "cited". Kept rows sort by category within order 0
  (`audit_row_sort_key`, review.nw `sec:audit-row-order`) by
  `audit_kept_rank`: supports, qualifies, then theme or untagged (since
  the review of PR #785; before, those led), then, only with
  `--cited-from`, cited keeps as adjacent or off topic, then cited
  records without a decision ("\emph{cited}, pending, unclassified",
  `AUDIT_RANK_UNDECIDED`, after every kept rank; #787: they had rank 0
  and led the table); then title. The
  same rank chooses the copy (`audit_copy_rank`; a pending copy's
  screening order is 5, so it never meets `AUDIT_RANK_UNDECIDED`). A human's check never
  moves a row or changes a count (`test_a_humans_check_never_moves_a_row`,
  `test_kept_rows_sort_by_category_whoever_decided`).
  Machine checks (#782, review.nw `sec:audit-machine-checks`,
  `audit_machine_checks`, `AuditRow.checked` from `audit_checked_by`:
  machine = unreviewed incl. unknown, confirmed = reviewed machine not
  `is_example`, human = human or `is_example`, None = pending): after
  the counts and the cited rule, before the double-screen sentences,
  "Of the table's 4 decisions, a model or an agent made 2, of which a
  human reviewer confirmed 1, and a human reviewer made 2." (sv "Av
  tabellens 4 beslut fattade en modell eller en agent 2, varav en
  mänsklig granskare bekräftade 1, och en mänsklig granskare fattade
  2."; counts of the *listed* rows, so `--bearing-only` counts its
  rows; pending rows are no decision, and with `--cited-from` the
  cited ones are named, #787: "Of the table's 226 decisions (9 cited
  works have no decision yet), ..." / sv "Av tabellens 226 beslut (9
  citerade verk saknar ännu beslut) fattade ...", `checks_undecided`
  [`_one`]; uncited pending rows get no clause, the counts call them
  "unclassified"), then one sentence per sample in `session.llm_samples` (the
  report's: `llm_review.session_sample_sentences`, pooled sessions
  loaded read-only, `build_audit_table_latex(load=)`, written by
  `sample_style(lang, latex=True)`: `audit_number` numbers, "\%" /
  "\,\%", not escaped again), or "No reviewer has checked a sample of
  the machines' decisions." / "Ingen granskare har kontrollerat ett
  urval av maskinernas beslut." when there is none and not every
  machine decision was confirmed. A table without a machine decision
  gets neither sentence (`TestAuditMachineChecks`). The threshold for
  accepting machine screening is #783, not built.
  Every exported table changes with #782: the verdict words of machine
  rows, kept machine rows move to order 0, the caption's kept count and
  the machine-check sentences.
  `all` stays csv + latex.
- Double screen (#253 E): the report's screening section ends with a
  "Double screening" paragraph, the `llm synthesize` summary gets a row
  per screener pair, and the audit caption a few sentences (en/sv) before
  "Databases searched", all only when the session has screenings; see
  "Double screen in the documents". Since #662 the caption gives one
  pooled first-vs-second figure from 2 pairs on and the pair sentences
  only up to `CAPTION_PAIRS` (3): a longtable caption is set on one line
  first, and ~7 KB of pair sentences (the real session, 36 pairs)
  stopped pdfLaTeX with "Dimension too large" (longtable's own and the
  caption package's check); ~15 KB (the tests' invented 27x3 session,
  81 pairs) built, but left page 1 empty and filled page 2, stopping at
  a sentence boundary among the pair sentences, so the dates were never
  printed.
- Audit caption length and counts of one (#667, #671): a longtable
  caption is a box of `\LTcapwidth` that cannot break across pages
  (about 3.5 KB fits, 4.5 KB was cut off, article class at 10 pt) and
  is first set on one line, which stops pdfLaTeX with "Dimension too
  large" from about 6 KB. `split_audit_caption` keeps
  `AUDIT_CAPTION_LIMIT` (1500) characters in the caption and
  `build_audit_table_latex` sets the rest as a paragraph under the
  table, led by "Table N, caption continued:" (sv "Tabell N, rubriken
  fortsätter:"; not "(cont.)", which is longtable's own header on its
  later pages). The cut is the first of these in the second half of the
  limit: a sentence end outside parentheses, a comma or semicolon
  outside parentheses, inside one level, inside any, a space; else the
  latest cut; never inside braces. The counts parenthesis is the first
  sentence and with many criteria longer than the limit, so the head
  may end with a "(" still open (harmless in LaTeX); before this a
  caption collapsed to its title. Every caption, split or not, is
  `\caption[{short}]{...}`, the short form (`short_audit_caption(caption,
  named)`) the title and track for the list of tables, handed over by
  `build_audit_table_latex` (`audit_caption_name(template, track)`: the
  template's literal text up to the field `{track}`, read with
  `string.Formatter().parse` so "{{" is one brace, plus the track; None
  when another field comes first, and then the entry is the split
  head; review of PR #789), or the split head when that is shorter (#787: it scanned for
  the first " (", so a track "Search (2026)" cut the entry; review of PR #785:
  a caption within the limit had no short form, and a LoT listed all
  1,430 characters of one; `test_the_list_of_tables_gets_the_short_caption`
  pins the emitted line, en and sv). A reader of the lines looks for
  `\caption`, not `\caption{`. Every
  count phrase has a plural form and, where they differ, a `_one` form
  chosen by `audit_counted` (en "1 false hit", sv "1 utesluten enligt
  kriteriet"); 0 and 2 take the plural.
- Snowball rounds (#377, review.nw `sec:report-snowballing`): the
  report's table and both `llm synthesize` summary tables name the
  direction with `snowball_direction_label` ("Both" for a
  `sessions chain --direction both` round) and add, after the table, one
  sentence per round with a failed or incomplete answer
  (`snowball_shortfalls`); nothing for rounds without outcomes (those
  before #377, and the TUI's before #853). The table counts the papers
  each round added; the list
  "Papers Added via Snowballing" counts the kept ones that a chain added
  (`chain_added`, `chain_directions`, review.nw `sec:chain-added`; from
  the label alone until #1003, and a classification or a quick keep
  drops the label): a work found both ways under both directions, one
  whose direction the record no longer tells under "Direction not
  recorded", one that a search or a person had found before not at all. No new table.
- Works added by hand (#380, `sessions add`, review.nw `sec:origins`):
  counted beside the snowballed ones, never in a table. Report: one
  sentence (`hand_added_sentence`, papers by id with a `hand` entry,
  `hand_added_papers`; "(K of them also returned by a search)" via
  `returned_by_a_search` = a link, or a provider other than `hand`/
  `snowball`) after the hand-given abstracts AND in the report's
  abstract after the snowballing sentence; nothing when none. Audit
  caption: `audit_hand_sentence` after the retired sentence, rows whose
  `work` has a hand-added decision, en/sv (`hand`, `hand_one`,
  `hand_searched`, `hand_coded`: "; rows found only so are coded hand"
  when a row carries the code). The code `hand` (`HAND_PROVIDER`, a
  record's provider when only a hand entry put it in) shows in the
  Database column but is left out of "Databases searched". The
  snowball provider is still named there as a database (unchanged, on
  purpose: no other caption sentence explains the code, and the audit
  table is a fragment read without the report).
  `returned_by_a_search` and `audit_hand_sentence` use
  `NON_SEARCH_PROVIDERS`; `audit_databases_sentence` drops `hand` only.
- The TUI's `prompt_for_report` keeps the standalone default, and hands both
  generators a `Selection` when the reviewer wants the limited list only
  (#868, review-sessions.md).

**Labels renamed, merged and split (#823)** are one sentence of the report after
the summary's sentences (`label_changes_sentence`, review.nw), only when a change
still leads to a label of now; the audit table and the CSVs have no column for
it. A screening in an export keeps the words that the screener used.
