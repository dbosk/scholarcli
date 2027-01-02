# Full texts, abstracts and enrichment

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## PDF Cache and `scholar pdf import` (#296)

`pdf.py` caches PDFs in `<cache dir>/pdfs/<sha256(url)[:16]>.pdf`
(`get_cached_pdf_path`); a DOI download resolves candidate URLs first
and caches under whichever delivered, and writes a record
`<sha256(doi key)[:16]>.doi.json` (`record_doi_download`: file name,
candidate name, URL; `doi_download_of` reads it) so the file is found
by the DOI. No second file; `clear` deletes records whose file is gone
(`orphaned_doi_records`). **An import always wins** in every lookup
(`best_cached_pdf`: a readable file with an import record before any
automatic download, whatever key), so a later `pdf import --url` /
`--doi` is never hidden by a download and needs no `--replace` on
account of it.
- **Readable or absent** (pdf.nw `sec:pdf-import-check`): a cached file
  is used only if PDFium (the engine `extract_pdf_pages` uses) opens it
  and finds a page (`usable_cached_pdf` → `pdf_file_problem(path)`);
  otherwise it is ignored with a WARNING and downloaded again (older
  versions left truncated files that were returned as hits forever).
  Downloads stream to a `temp_beside` file (`.<name>.<rand>.tmp`) and
  `os.replace` into place, so a broken response or Ctrl-C leaves
  nothing. The temp file is checked with `pdf_file_problem` first: a
  body that is no readable PDF (encrypted, HTML served as PDF) is not
  cached, the download fails with the reason, and the failure is
  remembered for the process (`UNREADABLE_DOWNLOADS`, keyed by cache
  path, memory only; other failures are not remembered). `get_pdf`
  peeks with `usable_cached_pdf(..., warn=False)` so "Ignoring the
  cached PDF" is logged once. `pdf clear` deletes `.*.tmp` files in
  `pdfs/` older than an hour (`STALE_TEMP_SECONDS`, by mtime, under the
  lock); `pdf info` counts them (`stale_temporary_files`). `find_quote_candidates` turns a `PdfiumError` into `[]`, or
  with `raise_errors=True` (what `pdf quote` passes) into a one-line
  `PDFUnreadableError` (a `PDFDownloadError`). **Change:** `pdf quote`
  now exits 1 with "Download failed: ..." when no PDF could be had; it
  used to print "No candidate passages found." and exit 0, but a failed
  download is not an empty result.
- **A link to an absent drive** (#883, pdf.nw `sec:pdf-cache-drive`):
  `pdfs` may be a link to a folder on an external drive.
  `get_pdf_cache_dir`, the only way to the directory, raises
  `PDFCacheUnreachable` (neither an `OSError` nor a `PDFDownloadError`,
  so that no per-file or per-paper handler takes it for a missing
  text) when the link leads to no folder; it never creates the target
  and never replaces the link. A link should name a folder ON the
  drive: one to the mount point itself cannot be told from a new empty
  cache. `cli.main` prints one line and exits **2** (`sessions grep`'s
  1 means no match). `cached_full_text` lets it through: `pdf *`,
  `sessions grep`, `--limit ~B`, `llm classify` (tools, `--grep`,
  `--full-text`), `llm ask`, `llm synthesize`, `prov check --quotes`
  stop; classify and synthesize ask for the cache before their
  lookups; so does `sessions export` (the report's quotes, `~B`),
  nothing written. The drive may go after the function answered:
  `download_into_cache` and `cached_full_text` (around
  `full_text_found`, for every outcome without a usable text) ask for
  the cache again before they give a failure. Readers that go on use `textsearch.reachable_full_text`
  (unknown reason `cache-unreachable`): the TUI, the session's tools,
  a paper's tools once the conversation has begun; an answer that is
  KEPT (classification, second screen, synthesis) is refused then, see
  llm-screening.md. `sessions show` goes on, with a line on stderr and
  the quotes counted and marked as not checked (`text_unreachable`,
  decision-checks.md).
  **A new `except Exception` between a reader and the cache must let it
  through.** No setting `pdf.cache_dir`: see configuration.md. Tests:
  the conftest's `pdf_drive` fixture (`unmount()` moves the test's cache
  to a drive and leaves the dangling link, `mount()`; its teardown
  checks the link and the empty mount point), cli.nw
  `test_an_absent_drive_stops_what_needs_the_texts` (add a command that
  reads texts there) and `..._stops_nothing_else`.
- **Import**: where a publisher answers with a bot check (scholar stops
  there, see Network), `scholar pdf import FILE (--url URL | --doi DOI)
  [--from TEXT] [--replace]` (FILE takes the positional slot of
  `open`/`quote`'s URL, their usage unchanged) → `import_pdf`
  (`sec:pdf-import`). The file is copied to a temp file in `pdfs/`,
  checked and hashed there (`file_sha256` = `hashlib.file_digest`;
  PDFium opens the path; nothing held in memory), then renamed in.
  Refusals exit 2: no file/key, both keys, not a PDF (HTML named,
  `looks_like_html`; an encrypted PDF, PDFium's `FPDF_ERR_PASSWORD`:
  "the PDF is encrypted; save an unencrypted copy"), bad DOI, other
  readable content cached without `--replace` (says "a downloaded" or
  "an imported" PDF and its sha256). An unreadable cached copy is
  replaced without `--replace`. A PDF with no text on any page is
  imported with a warning (`pdf_has_text`).
- **Key**: by URL, the download's key. By DOI, the key of
  `https://doi.org/<normalized_pdf_doi(doi)>` (`Paper._normalize_doi`
  plus trailing `.,;:'"` stripped; `get_cached_doi_pdf_path`, no index
  file); a `doi.org` `--url` counts as that DOI; the output says "Stored
  under DOI …". `download_doi_pdf` uses that file before resolving;
  `get_pdf(paper)` checks the DOI import first, then a cached `pdf_url`
  download, before any request (a non-string or blank `doi` counts as
  none), so `pdf quote <doi or doi.org URL>` and the full-text
  classification use it offline.
- **Record**: `<hash>.import.json` beside the copy (`import_record_path`):
  `sha256`, `size`, `imported_at` (UTC), `file_name` (base name only),
  `from`, `url`, `doi` as given, `stored_doi`. Written (atomically)
  before the PDF is renamed in. A PDF counts as imported only when its
  record's `sha256` is the file's (`import_record_of`); other records
  are orphans (`orphaned_import_records`): `pdf info` counts them,
  `clear` and an import of that key delete them.
- **Lock**: import and clear share one directory lock,
  `pdfs/.import.lock` (`pdf_cache_lock`); no per-PDF lock files.
  A download takes it only around its final rename: if the key then
  holds an import (record matches), the import stays and the download
  is discarded (one INFO line), so a hand-fetched file is never
  replaced by an automatic one (threads test, both orders).
- **Overwrite**: same content → no-op ("unchanged"), or adds the record
  to a same-content download ("recorded").
- **Clear/info**: `clear_pdf_cache` keeps imports unless
  `include_imported` (`pdf clear --include-imported`); `pdf clear` says
  how many it kept. `get_pdf_cache_info` adds `imported`,
  `imported_bytes`, `orphaned_records`; `pdf info` shows them and
  `--list-imported` lists `list_imported_pdfs()`. `scholar cache clear`
  touches only top-level cache files (`*.sqlite`, old `*.pkl`) and never touches `pdfs/`
  (tested).
- **Fetch** (#345, pdf.nw `sec:pdf-fetch`/`sec:pdf-text`, cli.nw
  `sec:pdf-fetch-cli`): `scholar pdf fetch [SOURCE ...] [--text] [-f
  tsv|json|jsonl]` → `fetch_pdf(source, text=, progress_callback=)` →
  `PDFFetch(source, path, error, text)`, never raises for the source:
  `source_problem` (not `extract_doi` and not an http(s) URL with a
  host → row error "neither a DOI nor an http or https URL", no
  request), else `get_pdf` (same DOI resolution, import first, route as
  open/quote); `PDFDownloadError` → `one_line` (lines joined by "; "),
  `OSError` → its strerror. No viewer. **Session ids** (#509, pdf.nw
  `sec:pdf-fetch-ids`/`-lookup`, cli.nw "Session ids"): sources are read
  by `fetch_requests(sources, session=None)` → `FetchRequest(source,
  target, error)`; the row names `source` exactly as written (case,
  repeats, `HASH:`), blank lines get no row; `fetch_pdfs` takes str or
  `FetchRequest`, `fetch_pdf` also a `Paper` (named by its id). `doi:`
  (any case) → the DOI by `typed_doi`, lower case, no session needed;
  `hash:` without `--session` → error row saying to pass it. With
  `--session S` (`reading=True`) all `doi:`/`hash:` sources go through
  ONE `review.drawn_decisions` call (it indexes every decision; one call
  per id was minutes on big sessions); the record is fetched as
  `get_pdf(Paper)` does (cache keys, `pdf_url`, then the DOI without
  the `pdf_url` again) when it has a DOI or `pdf_url`, else by its
  `url` as a string; not held / nothing to fetch by → error row, never a
  skip. `--ids FILE|-` adds entries from `llm_review.list_entries` (BOM,
  NUL or line lists, title after a tab cut), kept raw, repeats kept, URLs
  untouched (`llm classify --ids` uses `read_paper_ids` over the same
  entries: normalised, deduplicated); `read_ids_source` opens the file
  for both. An `--ids` list with no entry and no arguments exits 1 and
  never reads stdin; with neither, stdin lines are read the same way
  (`#` lines skipped). **Findability** (the loop `sessions grep
  --unknown | pdf fetch --session`, then grep again): `cached_pdf_for(doi,
  url, page_url)` order: DOI key, Unpaywall link, recorded DOI download,
  `pdf_url`, `url`, imports first (textsearch passes `paper.url`).
  `cached_pdf_for` knows nothing of versions; textsearch calls it again
  per known version (preprint/published/newer links) when the record
  has no text of its own (#663, text-search.md "Known versions").
  The fetch does NOT fetch by `url` (indexer landing pages, none a PDF):
  a record with neither DOI nor `pdf_url` is an error row telling to
  `scholar pdf import FILE --url URL`, which grep then finds.
  `pdf_description` source: an import record decides first (`doi-import`
  at the DOI key, `url-import` elsewhere); then `unpaywall-link`;
  `doi-download` (+ `via`: the candidate that delivered, e.g. Semantic
  Scholar); `doi-key` (unrecorded file at the DOI key); else `pdf-url`.
  No `.doi.json` is written for a file that is an import; `clear`/`info`
  treat a record whose file is gone or now an import as an orphan
  (`orphaned_doi_records`, `info["orphaned_doi_records"]`);
  `import_record_of` hashes a file once (`remembered_sha256`), and so
  does `pdf_description`'s `sha256` (#521: it read and hashed the PDF
  again on every lookup, imports twice; it is computed only when asked,
  for `sessions grep --json`). Tested by fetch-then-grep over
  four kinds of record.
  **S2 in batches** (#500, pdf.nw
  `sec:s2-pdf-batch`/`sec:pdf-fetch-batch`): the command runs
  `fetch_pdfs(sources, text=, progress_callback=)`, a generator of
  `fetch_pdf` outcomes in order that makes one `S2PdfLookups` from the
  sources' `extract_doi` values (URLs not sent, duplicates once) and
  passes it down as `s2_lookups` (`fetch_pdf` → `get_pdf` →
  `download_doi_pdf` → `doi_pdf_candidates` → `resolve_doi_s2`; all
  default None = one GET per DOI as before; the TUI and `pdf
  open/quote` pass none). Lazy: the first DOI that reaches the S2 step
  sends itself and the next not-yet-asked DOIs, up to `S2_BATCH_MAX`
  (500), via `fetch_paper_batches(["DOI:<doi>", ...], S2_PDF_FIELDS)`;
  so an imported DOI, or one an earlier route delivers, costs no S2
  request and the batches never exceed the old single count. Since
  #696 `S2PdfLookups` keys every DOI by `normalized_pdf_doi` (in
  `__init__`, `include`, `look_up`): batch ids are lower case, no
  resolver prefix, no trailing full stop, and two spellings are one id
  (test `test_two_spellings_of_a_doi_are_one_id`); the single GET that
  takes over sends the provider's `s2_doi_id` (#851: resolver prefix
  off, the caller's case kept; `TestDoiInRequestPaths` pins it), so
  whether S2 answers `DOI:https://doi.org/...` (never recorded) is
  moot. Entry dict → link via
  `s2_open_access_url` (shared with the single); `null` → no link (as
  the single's 404); anything else → that DOI's single GET. A failed
  batch is halved by the provider (providers.md "Halving": 500, 250,
  125; 3 failures in a row or 4 in all, at most 7 requests, then that
  batch's rest to single GETs; the next lazy batch starts at 500
  again). DOIs settled by it are marked asked; DOIs it
  did not send (the limiter refused: `RateLimited` during a cooldown)
  stay unasked, so the next DOI retries the batch (no request while the
  cooldown lasts; its singles are refused too, as before). A 429 does
  not shrink and pauses S2; 5xx/timeout pause nothing. Answers live in the run's
  object only (not the provider cache, not across runs). Order of
  sources and error texts unchanged. Tests:
  `TestFetchPdfsAsksS2InBatches` (test_pdf, stand-in at
  `HTTPAdapter.send`, simulated clock),
  `TestPdfFetchCommand.test_dois_are_asked_in_one_batch`. The `pdf` command's positional is
  now `arguments: Optional[list[str]]` (metavar URL); `<<take the URL
  from the positional arguments>>` sets `url = arguments[0]`, and any
  other action given a second one prints Click's "Error: Got unexpected
  extra argument (...)" on stderr and exits 2 (a `click.UsageError`
  raised in the command exited 1). No argument: stdin lines
  (`fetch_sources_from_stdin`: blank and `#` lines dropped; a terminal
  is not read); none at all → exit 2, as is a `-f` other than tsv/json/jsonl
  (checked first). Rows in input order, `csv.writer` tab, `\n`, no
  header, flushed per source: source, path or `-`, `OK` | `ERROR:
  reason`, with `--text` the text path or `-` (`fetch_row`); `-f json`
  objects `source, path|null, status OK|ERROR, error|null[, text]`
  (`fetch_object`), printed at the end; `-f jsonl` the same objects, one per
  line (U+0085, U+2028, U+2029 escaped), flushed per source like tsv, so a
  stopped fetch keeps them (#571); with `--missing` every format prints all
  rows at the end, since `fetch_missing` goes route by route.
  Exit 1 if any row failed (a
  text not written counts, path kept). Progress on stderr.
  **Text check** (#410, pdf.nw `sec:pdf-fetch-check`): with `--text`
  `fetch_pdf` calls `judge_fetched_text(text_path, works)` =
  `textsearch.judge_full_text(text, title, ids=)` (the SAME function
  `sessions grep` uses; imported inside
  the functions). **Against what** (#480, `works_to_check(source, session,
  records, title, ask_crossref)` -> `[WorkToCheck(title, paper, session)]`,
  asked only when there is a text): the title given (`--title`, one source);
  the record, its title and ids: a `Paper` source, the record of a session
  id, and with `--session` also that of a bare DOI or of an address that is a
  record's `pdf_url`/`url` (`FetchRequest.records`), and `--missing`. Of
  several records with one address the text is right when it is that of any
  (`text_title` = that one's); of none: `text_title` null, `WorkToCheck.tried`,
  a stderr line with all titles; untitled records are asked only when alone.
  For a DOI
  Crossref's CACHED title (`crossref.cached_bibliographic`; with its subtitle
  when it has <= 4 words), and only with `--crossref-title` a request for it.
  `--title`/`--crossref-title` without `--text` or beside another action:
  exit 2. Without a title a text that passes the length
  checks comes back as `no-title`, read as "plausible, title not
  checked"; the ids of a bare DOI can still speak against it (`another-id`:
  another arXiv stamp), never for it (no authors). `title-not-found`,
  `another-id`, `empty`, `too-short`, `short-document` and `unreadable-text`
  (a .txt that cannot be read; the batch goes on) make
  `PDFFetch.text_suspect`. Where the title did not settle it, the summary ends
  "; doi:... is on page 1" or "; no id of the work is on page 1" (#961;
  `textsearch.ids_on_first_page`: anywhere on the page, proves nothing). `text_summary`: "N pages, M characters of
  text; NOT usable as the work's text: reason, message" (M = the
  non-space count the judgement uses) or "...; long enough for a whole
  work, title in the first pages" / "title not checked". A suspect text is a warning: file cached,
  status `OK`, exit status unchanged (0), a 5th TSV column (columns 1-4
  as before; `-f json` is the stable interface: `text_check`,
  `text_usable`, `text_reason`, `text_title` = the title looked for or
  null), stderr names the source and counts
  (also when another source failed). `--strict` makes a suspect text
  count as failed (exit 1). Known misses: an abstract plus its
  translation on 2 pages (3,100 characters, `no-title`); a full-length
  wrong paper when no title is known. Not done: marking a cached file "not
  the article"; thresholds were
  measured on Latin-script texts only.
- **Text** (`--text`): `write_pdf_text(pdf)` → `<hash>.txt`
  (`pdf_text_path`), PDFium via `extract_pdf_pages` (not `pdftotext`,
  which the old skill script ran: not a dependency), `\r\n`/`\r` → `\n`,
  each page + `PAGE_END` "\n\f" (pdftotext's page break). Kept when not
  older than the PDF (`text_is_current`, mtime_ns >=); else extracted
  outside the lock and written (`atomic_write_text`) under
  `pdf_cache_lock` only if `file_identity(pdf)` is unchanged, up to
  `TEXT_ATTEMPTS` 3, then `PDFTextError`. `clear_pdf_cache` deletes
  `orphaned_texts()` (no `.pdf` beside) after its deletions, which
  takes the deleted PDFs' texts too; an imported PDF kept keeps its
  text; `get_pdf_cache_info` adds
  `text_files`, `text_bytes`, `orphaned_texts` (`pdf info` rows "Text
  files", "Orphaned text files" when > 0); `import_pdf` deletes the
  text under the lock before renaming a new file in ("unchanged" and
  "recorded" keep it). A download that replaces an unusable cached file
  deletes the old text under the lock too.
- **Europe PMC XML in the PDF cache** (#526, pdf.nw
  `sec:pdf-cache-imports`): `<doikey>.europepmc.xml`
  (`europepmc_xml_path(doi)`, the key of a DOI import) and its text
  `<doikey>.europepmc.v<N>.txt` (`pdf_text_path(xml)`; N =
  `EUROPEPMC_TEXT_VERSION`, the version of `europepmc.jats_text`, since
  `text_is_current` compares only mtimes: raise it when the reading
  changes; `test_the_version_of_the_reading_is_raised_with_the_reading`
  pins a hash of the synthetic texts to it), never the names of the
  DOI's PDF/text. `text_source_path(text)` = the XML for any
  `<key>.europepmc.*.txt`, else the PDF; `orphaned_texts` = source gone
  OR name != `pdf_text_path(source)` (older reading). `clear_pdf_cache` deletes every
  XML (a download), its return value still counts PDFs only;
  `get_pdf_cache_info` adds `europepmc_xml`, `europepmc_xml_bytes`
  (`pdf info` row "Europe PMC full texts").
- **Fetch fallback** (#526, pdf.nw `sec:pdf-fetch-europepmc`, cli.nw
  "A text without a PDF"): with `--text` only, when `get_pdf` raised
  `PDFDownloadError` and the source has a DOI (`extract_doi` / the
  Paper's `doi`), `text_from_europepmc` calls
  `europepmc.fetch_full_text(doi)`. Got text: `PDFFetch(path=None,
  error=None, text=..., text_source="europepmc-xml", pdf_error=<the PDF
  failure>)`, judged with `judge_fetched_text(path, paged=False)`,
  summary prefixed `no PDF, text from Europe PMC's XML: ` and `N
  characters of text, no pages`. No text: error = PDF error + `;
  Europe PMC: <reason>`. Row status `TEXT` (`cli.fetch_status`; not OK:
  column 2 is `-`; not ERROR: exit status unchanged), JSON `status
  TEXT` and, with --text, `text_source` (`pdf` | `europepmc-xml` |
  null) and `pdf_error`; stderr line `K of N sources: no PDF, text from
  Europe PMC (JATS XML, no pages)`. A PDF text now has
  `text_source="pdf"`. A rerun with `--text` tries the PDF routes again
  before using the cached XML (a PDF may have appeared; tested), so the
  failing PDF requests are repeated.
- **Refusals, HTTP 403** (#527, pdf.nw `sec:pdf-refused`,
  `sec:pdf-other-copies`, "Refused, not found, or failed"; cli.nw
  "Refused, not found, other errors"): `download_pdf` raises
  `PDFRefusedError(url, protection, refused_at)` (a `PDFDownloadError`)
  for any 403; `url` = the route asked (the cache/import key, named in
  the message), `refused_at` = `response.url`, where redirects ended
  (S2's `doi.org/10.3390/...` 302s to MDPI's page, which 403s). Hosts
  are judged by `refused_at`: `doi.org` is never marked as refusing
  unless it answers 403 itself; message "refused by the publisher (HTTP 403[, a Cloudflare
  challenge | , Akamai's Access Denied]); if you have access, save the
  PDF from a browser and run `scholar pdf import FILE --url URL`". Not
  worded as "the paper is open": a 403 from Elsevier/Wiley/T&F may be
  closed access. `refusal_protection`: `cf-mitigated: challenge` →
  `cloudflare-challenge` (bioRxiv PDF+JATS, ChemRxiv, Europe PMC render
  recordings; Cloudflare documents the header); `Akamai-GRN` header, or
  `errors.edgesuite.net` in the first 8 KB of the page after
  `html.unescape` (MDPI writes it as `&#46;` references) →
  `akamai-denied` (MDPI recordings only; no Akamai doc found);
  `<title>Client Challenge</title>` → `client-challenge` (Springer, per
  #628), an `<input ... type="password">` → `login-form` (both in the
  same 8 KB, case-insensitive; NO recordings: tests use hand-written
  pages, `CLIENT_CHALLENGE_403`, `LOGIN_FORM_403`; #730 MUST 1); else
  None (PMC's bare 403). No retry, no other headers: never past the
  protection. **A check page with any status is a refusal too** (#1034,
  `sec:pdf-check-pages`): `refusal_of(url, response)` is the one judge of an
  answer that is no PDF: 403 always; an HTML page with another status when
  `refusal_protection` names one (`.status` on the error, "refused by the
  publisher (HTTP 200, a Client Challenge page)"); else the old "URL did not
  return a PDF" / "HTTP error N". Away from 403 the `Akamai-GRN` header alone
  names nothing (only the page's reference does), and a password field counts
  only below 400 and for 401/403 (a 404 page may have a login in its header).
  `page_protection(bytes)` is the part that reads the page. The publisher's
  page (`resolve_doi_landing`) still says nothing of a refusal: a check page
  or 403 there ends as "no open copy found". Every `PDFDownloadError` has `refusals` (tuple of
  `PDFRefusedError`); `download_doi_pdf` collects them, ends its message
  with `If you have access, ... --doi DOI` (by DOI: found by every later
  lookup), `hint=False` lets `get_pdf` put "The paper's own link: ..."
  before it. No candidate at all and no refusal → `PDFNotFoundError`
  (also `resolve_doi_to_pdf`). **Other open copies**, only after a
  refusal (own `pdf_url` counts, passed as `refused=`) and only after
  ALL candidates incl. the publisher page (no extra request for DOIs
  that deliver today): `other_open_copies(doi, preprint_urls,
  refusals)` yields the record's `preprint_versions` PDF links
  (`recorded_preprint_urls`, no request; source "a recorded preprint
  (<host>)"), then the copies of Unpaywall's cached answer
  (`cached_pdf_locations`, no request; source `Unpaywall (<host>[,
  <version>])`, #559), then `OpenAlexProvider.get_pdf_locations(doi)` (one
  request, provider cache + limiter; source `OpenAlex (<host>,
  <version>)` when OpenAlex's `version` is not `publishedVersion`,
  else `OpenAlex (<host>)`), skipping links tried and hosts that
  refused (`refused_hosts`, re-read per copy; hosts compared by
  `link_host`: no `www.`, no default port). Budget: without
  `OPENALEX_API_KEY` this spends the per-address daily budget (the
  #524/#527 recordings: `X-RateLimit-Limit-USD: 0.1`, a filtered list
  request cost 0.0001, a search 0.001; a one-work lookup's cost was
  not recorded); a 429 goes to
  `_note_http_error` (cooldown/quota block), the lookup returns [] and
  caches nothing, so it fails safely. **Another version**:
  `record_doi_download(..., other_version)` stores `other_version` in
  the `.doi.json` (True for recorded preprints and for non-published
  versions of OpenAlex's and Unpaywall's other copies, one rule:
  `open_location_route`; the first Unpaywall link, a candidate, is never
  marked); `PDFFetch.via` (the record's `source` when the
  path is the DOI's recorded download) and `.other_version`; `pdf
  fetch` JSON `via`, `other_version`, a stderr "Note: ...: the PDF is
  another version of the work, from <via>", and with `--text` the
  summary starts "another version (<via>): ". `sessions grep` labels it
  `doi-download` with `via` = the route name. The record's identity is
  not changed (unlike enrich's `find_preprint`, which adopts the
  preprint and fills `published_versions`). No title check before
  filing such a copy under the DOI (argued in pdf.nw: same OpenAlex
  work / exact-title dedup link, no title for a DOI fetch, preprint
  titles differ; `sessions grep` checks the title at use). Crossref `has-preprint` / title
  search are NOT used (they adopt a record: enrich's
  `find_preprint`). Europe PMC with `--text` still comes after (a 403
  reaches it). `PDFFetch.refusals`, `.not_found`; `.failure` =
  `refused` > `no-open-copy` > `error` (None if no error; a TEXT row
  after a refusal is no failure but keeps `.refused`). `pdf fetch`
  JSON always has `failure` and `refused` ([{url, refused_at,
  protection}]); stderr
  line `F of N sources failed: R refused by the publisher (HTTP 403, a check
  page or a login form), M no open copy found, E with another error` (zero kinds left out); exit
  status unchanged. Tests: `recorded_hosts` (pdf.nw) is a loopback for
  named hosts answering trimmed recorded 403s (ids zeroed, Cloudflare
  page cut after its title), redirects, and OpenAlex/arXiv, and gives
  each response the URL asked (not the loopback's); `no_open_locations`
  seeds OpenAlex's cache so a test with a 403 makes no OpenAlex
  request (the Europe PMC fetch tests need it).
- **Springer** (#838, pdf.nw `sec:pdf-http2`, `sec:publisher-pdf-link`):
  downloads and the publisher's page go over HTTP/2 where the server takes it
  (`paced_get` -> `network.get_over_http2`, network-cache-ratelimits.md).
  `resolve_doi_landing` uses `citation_pdf_url`, else `publisher_pdf_link`:
  when the redirect ended on a host of `PUBLISHER_PDF_LINKS`
  (`link.springer.com` only) at a path that ends in the DOI, and the page is
  no check page, `https://link.springer.com/content/pdf/<doi>.pdf`. By the
  landing page, not by DOI prefixes. Live on 2027-01-01 at 92f37cc4 through
  the campus proxy: 3 of 3 papers came (one URL, two DOIs); not looked at:
  whether the landing page has `citation_pdf_url`. Before, the HTTP/1.1
  check page had no link and the DOI ended as "no open copy found". Off campus a closed
  Springer DOI costs one more request and fails as `error` ("did not return
  a PDF") instead of `no-open-copy`. Tests: `springer(...)` and the `campus`
  fixture in pdf.nw (cli.nw uses both).
- **A User-Agent for one more try** (#628, pdf.nw `sec:pdf-given-agent`,
  cli.nw `sec:pdf-fetch-user-agent-cli`): `pdf fetch --user-agent STR`
  (fetch only: exit 2 with another action, empty, or anything but
  printable ASCII 0x20-0x7E, since http.client encodes headers in
  Latin-1 and an em dash raised UnicodeEncodeError out of the run;
  stripped; `download_into_cache` also turns a `UnicodeError` into a
  `PDFDownloadError`). The command runs inside
  `download_run(given)` (#843; a `contextvars.ContextVar`,
  `FETCH_AGENTS`, set by `fetch_agents(FetchAgents(given))`); only
  `download_pdf` and `resolve_doi_landing` read it, so S2, Unpaywall, OpenAlex, Europe PMC, Crossref never get STR
  (test `test_apis_never_see_the_given_agent`). Rules (`may_retry`):
  the first request is always scholar's name; only a 403 with
  `protection` None (Cloudflare challenge, Akamai denial, Client
  Challenge page and login form, with any status, are stops)
  is retried, once per link per run (`retried`), never on a host in
  `stopped` (`link_host`); a retry that fails in any way (403, login
  page, unreadable)
  `stop_at`s the refusing host and re-raises the refusal with
  `retried` = the retry's reason ("...; once more with the given
  User-Agent: ..."). The landing page gets the same retry
  (`landing_page_response(doi, user_agent)`); a retried page naming no
  PDF stops the host; the PDF it names goes under scholar's name first.
  `FetchAgents.note(path, agent)` for every download of the run;
  JSON `user_agent` / `user_agent_given` (null for a file not
  downloaded in the run: cache hit, import; not persisted across runs);
  stderr "Note: S: fetched with the retry's User-Agent, after the
  publisher refused scholar's own". `download_pdf` = cache checks +
  `download_into_cache(url, cache_path, progress, user_agent)` (the old
  request body). `RecordedHosts.answer(..., agent=)`, `.agents`,
  `.agents_of(url)`.
- **One download run for every caller** (#843, pdf.nw
  `sec:pdf-download-run`): the retry's agent is also the setting
  `pdf.retry_user_agent` (`SCHOLAR_PDF_RETRY_USER_AGENT`;
  `PDF_RETRY_USER_AGENT`, type `text`, check `check_user_agent` =
  printable ASCII, which `--user-agent` uses too; a bad value = one
  warning, ignored; `retry_user_agent()`; no setting = no retry).
  `download_run(given=None)` is the one set-up: with `given` a run of its
  own (`pdf fetch --user-agent`, wins over the setting), else the active
  run (`active_download_run()`: the context variable, else the command's
  run), else a new run with the setting's agent. `download_pdf`,
  `resolve_doi_landing` and `get_pdf` call it themselves, so every entry
  point gets the retry with no set-up: `pdf fetch`, `pdf open URL`, the
  TUI's `p`/`o` (`open_pdf_saying` -> `fetch_pdf`), the model's tools
  (`reach_full_text` -> `cached_full_text` -> `KnownLinkFetch.download`),
  `sessions grep`/`--full-text`/`llm classify`, quote extraction
  (`find_quote_candidates` -> `get_pdf`). The CLI callback begins one run
  per command: `utils.begin_command()`, ended via
  `ctx.call_on_close(end_command)`; the run is the command's value
  `command_value("download run", make)` (utils.nw `sec:command-state`),
  so the callback does not import scholar.pdf (#130's lazy loading: about
  0.1 s of every command). Process state, not the context variable,
  because the TUI's threads (`threading.Thread`, empty context in Python
  3.13) must see it; made lazily at the first download, so `scholar
  config` reads no setting. So a host stopped for one paper stays
  stopped for the rest of the command, which for the TUI is the whole
  TUI session (meant). The conftest's `isolate_cache` calls
  `end_command()` before and after every test and unsets
  `SCHOLAR_PDF_FETCH`/`_ORDER`/`_RETRY_USER_AGENT` (`PDF_SETTING_VARS`). Record: `KnownLinkFetch.retry_agent_of(link)`;
  `FullText.fetched_with` (set with `fetched`/`fetched_via` by
  `textsearch.mark_fetched`, the one marking path); records
  `fetched_with` in `FullText.as_dict`, llmtools `record()`, the
  synthesis's `reading_record()` (`read_from[key]`),
  `GrepEvidence.record()`; `sessions grep`'s last line "(N with the
  retry's User-Agent, after the publisher refused scholar's own)" and
  JSON summary `fetched_with_retry` (only when > 0); measure.py's column
  "fetched by the retry". `pdf open`, the TUI and quote extraction
  report nothing new (they had no report of what was fetched).
  Tests: pdf.nw `TestDownloadRun` (entry points parametrised; protection;
  no setting; given wins; threads of a command's run), cli.nw
  `test_the_pdf_commands_retry_with_the_setting`,
  `test_the_option_wins_over_the_setting`,
  `test_the_retry_of_the_setting_spans_the_command` (sessions grep),
  llmtools `test_the_models_download_retries_with_the_setting`,
  `test_the_record_names_the_retry_agent`, tui
  `test_the_tuis_pdf_open_retries_with_the_setting`, llm_review
  `test_the_record_names_the_retry_agent`.
- Test PDFs are written by hand (`make_pdf` in pdf.nw, `make_cli_pdf` in
  cli.nw: optional text line, optional `/Encrypt`); in a code chunk
  every `<<` of PDF syntax must be written `@<<`.

## A page as an image (#904)

pdf.nw `sec:pdf-page-image`: `page_image(path, number, part)` ->
`PageImage`, the one function that draws a page: for the model's tool and
`scholar mcp` (llm-screening.md, "Looking at pages as images"), and for
`scholar pdf page SOURCE N [--part P] [-o FILE]` (cli.nw `sec:pdf-page-cli`;
source as for `pdf open`; without `-o` never over an existing file).
- **Size**: as large as every provider takes without making it smaller:
  at most `PAGE_IMAGE_PATCHES` 1,568 patches of 28 pixels and 1,568 pixels
  on the long side (Anthropic's older models; the section cites each
  provider's page). A4: 924 x 1308, 112 dpi. A `part` ("upper", "lower",
  or "l,t,r,b" in percent) gets the same pixels, so it is larger.
- An image under `PAGE_IMAGE_DPI_LEAST` 100 dpi (a poster) says so and
  advises a part (`PageImage.size_in_words`).
- PNG written with zlib (no Pillow): gray when no pixel has colour.
- Errors: `PDFPageError`, words without a path. Drawn under `PDFIUM_LOCK`,
  one page in memory at a time.
- `printed_page_number(text, n)`: the number printed on page n when at
  least half of the pages are ahead of their own number by the same.
- Tests: `drawn_paper`/`squares_at`/`png_pixels` in test_pdf.py (used by
  other modules' tests too): each page's square stands at a place of its
  own, so a test sees which page an image shows.

## Signs that a text has lost (#903, point 4)

pdf.nw `sec:pdf-lost-signs`: `lost_signs(path, text)` -> `LostSigns(places,
pages, checked)` or None. A minus before a number may be missing from a text without
a trace.
- **Cause**: fonts for signs without a ToUnicode table whose glyph names no
  list has (`H11002`, `C0`). PDFium then gives the glyph's number as the
  character (`\x01` for =) and leaves out numbers 2, 3 and a few more, which
  it keeps for itself (`IsControlChar` in cpdf_textpage.cpp). It says so of
  each character: `FPDFText_HasUnicodeMapError`.
- **Rule**: such a glyph before a number, in a font that is no extension
  font of mathematics (large brackets) and no icons (`NOT_SIGNS`) and has at
  most `SIGN_GLYPHS_MOST` 9 unknown glyphs (else it is a chart's alphabet)
  unless its name is that of a font for signs (`SIGN_FONTS`; not CambriaMath,
  whose glyphs are letters);
  or, from the text alone, an inverted exclamation mark before a number
  (`SIGN_AS_MARK`: TeX's minus in charts), a letter that stands alone before
  one (`SIGN_AS_LETTER`: a quarter for =, a thorn for +, mathabx's accents;
  since #915 not an acute accent before a decade ("the ´90s") nor a
  quarter after a word of `NO_STATISTIC` such as "of", "about") or
  statistics with a lone 5 for = (`SIGN_AS_DIGIT`).
- **A text that is not PDFium's** (its first such page is not in it; mostly
  `pdftotext -layout` from before `pdf fetch --text`): lost too where it has
  the glyph's number before a number on that page (`traces_left`), else
  `checked=False`: "could not be checked", since `pdftotext` knows some signs.
- **Measured** on the maintainer's 9,464 PDFs (2026-12-23): 187 warned (2.0
  percent), some 35 needlessly, and 15 that could not be checked. "A control character before a number" alone
  holds for 1,748, nearly all with TeX's brackets: do not go back to it.
  `doc/eval/lost-signs/measure.py` measures again.
  `pdftotext` was compared on 1,500 and is not used: it finds one text more
  and itself loses the minus of the most common font (`AdvP4C4E74`).
- **When, and once**: 0.2 to 0.3 s a text (10 s for 1,000 pages), asked by
  whoever shows a text, never for those only searched. `lost_signs` keeps the
  answer, "none" too, in the cache `lost_signs` under `LOST_SIGNS_RULE` (raise
  it when the rule changes) and the hashes of the text and the PDF, so nothing
  is written beside the PDFs; the version of pypdfium2 is in the value, not in
  the key. `look_for_lost_signs` does the work and gives `PDFIUM_LOCK` up after
  every page. `lost_signs_told()` for records asks nothing. A cache that
  cannot be read or made means that the PDF is asked each time, never "none
  lost" (#915).
- **Said**: the tools' first result from a text, and a session's search for
  the papers it shows (`signs_line`, `SessionTools.signs_note`); whoever
  shows passages of a `GrepRecord` asks its `lost_signs(shown)`, which asks
  the text only for a passage with a digit (`sessions grep` and its JSON, not
  `-l`/`-L`/`-c`; `GrepEvidence`: prompt, record, the TUI's passages);
  since #915 `--json` asks for any passage FOUND, so `-m 0` warns too, and
  each passage shown with a digit on such a page is marked
  (`GrepPassage.pages`, `pages_without_signs`, `signs_mark`: "signs lost on
  p. 8" beside the page in `sessions grep`, the tools' `[fulltext, ...]`
  heads and the TUI; JSON passage `lost_signs`: [8]; not in the `--grep`
  prompt, whose template is versioned). Not done (#915, 10): to tell signs
  lost in formulas from those in results, which no rule at hand tells;
  `QuoteCandidate.lost_signs` (`pdf quote`, the passages of `llm classify
  --no-tools --full-text`); the record (`lost_signs` in `llm_evidence`,
  `read_from[key]`, `agent_evidence`); from the record alone
  (review.nw `lost_signs_read`): `sessions show`, the report
  (`lost_signs_sentence`), the TUI's reason and machine record;
  `pdf fetch --text`'s summary and JSON `lost_signs`.
- **No repair**: the extraction is unchanged, since stored evidence names
  texts by their hash. A repair would read the glyphs' names from the font's
  data (`FPDFFont_GetFontData` and a parser of CFF).
- Tests: `signs_pdf` in test_pdf.py makes a PDF with such a font; the font
  is not in the file, which PDFium does not need for the text.

## Readers fetch a missing PDF just in time (#672)

pdf.nw `sec:pdf-reader-fetch`, textsearch.nw `sec:textsearch-jit`.
Readers: `sessions grep`, `llm classify --grep` (`grep_evidence`), the
model's tools (`llm ask`, `llm classify` with tools), since #676
`llm classify --full-text`/`rq --full-text` (`record_pdf`, below) and
`sessions decide -i` (passages in the background, model pane; tui.nw
`sec:tui-decide-fetch`), since #708 the review list's model pane
(`sessions resume`, `search --review`: `PaperReviewApp(fetch=)`, the
`reader_fetch(no_fetch)` told every session paper with `may_read`;
`run_review(fetch=)` tells the session it makes; tui.nw
`sec:tui-model`). NOT the quote check (cache only, below).
- The screen says a download is running (#708): `TurnWatcher.fetching()`
  is told by `PaperTools.reach_full_text` before the download when
  `fetchable()`; `pane_watcher` shows `FETCHING_TEXT` (kind
  `fetching`, under the tool call) in decide -i's pane and the list's;
  `line_watcher` (llm ask/classify) does not take it. Tests: llmtools
  `test_the_watcher_is_told_before_the_download`, tui
  `TestModelInTheTUI.test_the_lists_model_fetches_the_text_and_says_so`
  (download held on an Event, pane read while held),
  `test_run_review_hands_the_fetch_to_the_app`, cli
  `test_resume_hands_the_model_to_the_tui`,
  `test_search_review_hands_the_opt_out_to_the_tui`.
- `KnownLinkFetch(by_doi=False)` (one per run): `download(url,
  route="a known link")` -> `(path, None)` or
  `(None, reason)` via `download_pdf` (refusal `PDFRefusedError.reason`,
  login page = "URL did not return a PDF. Content-Type: text/html",
  timeout "Request timed out after 30 seconds", `OSError` strerror);
  failures remembered per link for the run (`failures`), `fetched`
  links, `link_of(path)` (which link a cache file came from this run),
  `route_of(link)` (`routes`: the words of `pdf fetch --missing`'s via).
- Known links first, no API request: `known_pdf_links(doi, pdf_url)` =
  pdf_url, then `unpaywall.cached_pdf_link(doi)` (cache read only).
- **Then Semantic Scholar, lazily batched (#692)**, pdf.nw
  `sec:pdf-reader-s2`: with `by_doi` (what `reader_fetch` gives unless
  `pdf.order` leaves `s2` out; its place in the order does not matter;
  `KnownLinkFetch()` built directly has it OFF, so #672's tests are
  unchanged), a record with a DOI whose known links (own + versions')
  all failed or that has none: `download_by_doi(doi)` -> `s2_link(doi)`
  -> `s2_pdf_link(doi, lookups)` (split out of `resolve_doi_s2`, which
  wraps it: `(link, None)`, `(None, None)` = no link / 404 / batch
  `null`, `(None, reason)` = cooldown "rate limited (HTTP 429); retry
  HH:MM (in 1m)", request error, other status "HTTP 500", no provider).
  The `S2PdfLookups` is made at the FIRST need, `[doi at hand]`, and
  each lookup whose DOI is unasked fills its batch lazily (PR #716
  review: the first version tested every `may_read` paper before the
  first request, 11.8 s at 30,000 papers in the turn's thread under
  `fetch.lock`): `room = lookups.room_after(doi)` (S2_BATCH_MAX less
  the unasked DOIs from `doi` on; 0 once asked), then
  `dois_to_ask(doi, room)` walks `KnownLinkFetch.order` (the
  `may_read` papers in order; `place` = normalized DOI -> first index)
  from the paper after `doi`'s, wrapping to the run's start, until
  `room` DOIs are found; each index tested once a run (`tested`), a
  DOI the lookups hold (`position`) skipped before `has_text`. Found =
  `paper_doi`, not held, no `has_text`; those without `links_to_fetch`
  first, then those WITH, within ONE walk (deviation from the issue,
  argued in pdf.nw: never costs a request, saves one per failed known
  link). Tests `test_a_lookup_tests_only_the_papers_its_batch_takes`
  (4000 papers: < 500 `has_text` calls, a paper outside batch 1 gets
  its own POST of 500 starting at it, disjoint) and
  `test_a_paper_is_tested_once_and_a_held_one_not` (S2_BATCH_MAX
  patched to 3); the 501-paper test now leaves out the paper just
  before the one at hand (wrap). A DOI not
  in it: `S2PdfLookups.include(doi)` (new) appends it. DOIs keyed by
  `normalized_pdf_doi` (run list and DOI at hand), so spellings of one
  DOI are asked once. Answers (link / no link, `S2_NO_LINK` =
  "no PDF link") kept per DOI for the run in `answers`; a FAILED
  lookup is stored too (for grep's `s2_failed`) but asked again at the
  next need: free under a cooldown (limiter refuses before sending),
  real after it (test `test_a_failed_lookup_is_asked_again_after_the_cooldown`;
  memory of answers: `test_an_unknown_doi_is_no_link_and_asked_once`,
  a single lookup's 404 = no link). Only the paper at hand's
  link is downloaded (route "Semantic Scholar"), recorded with
  `record_doi_download(doi, path, "Semantic Scholar", link)` unless an
  import. `may_read` callers: `classify_papers_with_llm` registers
  `selected` on `reading.fetch` / `grep.fetch` (first and second screen;
  a paper's own conversation registers nothing); `sessions grep` its
  selected records (`--status`, `--limit`); `llm ask` nothing (= the one DOI). Publisher page
  and Unpaywall per DOI stay with `pdf fetch --missing` (argued).
- `textsearch.cached_full_text(..., fetch=None)`: own cached text ->
  versions' cached texts -> (with fetch) `fetched_full_text`: links of
  `links_to_fetch(paper, session)` (own links first, then each `known_versions`
  entry's), first that downloads is extracted at once (`cached_text_of`
  with extract=True) and gets `FullText.fetched = link`,
  `fetched_via` = route ("a known link", "a known link of its
  preprint", "Semantic Scholar"); then the S2 step
  (`<<the text of the link Semantic Scholar names, if any>>`); all fail
  -> unknown `fetch-failed` (UNKNOWN_REASONS: "no cached full text, and
  no PDF could be fetched", reworded in the #692 fix round since a
  DOI-only record may have had no download; detail `"<link>: <reason>;
  ...; Semantic Scholar names no PDF link"`, `"Semantic Scholar could
  not be asked: <cooldown reason>"` or `"<link> (Semantic Scholar):
  <reason>"`); the S2 step looks the text up by the DOI AND the link
  (`cached_text_of(doi, link, ...)`: a PDF imported under that link
  is found by the download but never recorded under the DOI; it used
  to come out `no-pdf` without a reason); S2 naming no link is
  `fetch-failed` (the tools do not try again; a retry would only read
  `answers`), nothing to try (no link, no DOI or no `by_doi`) -> `no-pdf`
  as before. A cached VERSION's text is read before
  downloading the record's own link (argued in textsearch.nw: grep's
  warning and `pdf fetch --missing` count the same records).
  `fetched_in_the_run` marks a text found cached but downloaded earlier
  in the run (link and route); every marking goes through
  `mark_fetched(found, fetch, link)`, which also sets `fetched_with`
  (the retry's User-Agent, #843). `as_dict` has `fetched` (+
  `fetched_via`, `fetched_with`) only when set; so do llmtools `record()` and
  `GrepEvidence.record()`.
- `has_cached_text(paper)`: paths only (`pdf.cached_pdf_candidates`,
  split out of `cached_pdf_for`, + Europe PMC XML), own and versions;
  nothing opened.
- Offline: `--no-fetch` (`cli.NoFetchOption`, on `sessions grep`, `llm
  classify`, `llm ask`, since #676 `rq` and `sessions decide -i`, since
  #708 `sessions resume` and `search` (only with `--review`: without
  it exit 2, "--no-fetch goes with --review", chunk "refuse the
  model's options without the review" (since #720 it also refuses
  `--without-decision` without `--review`), test
  `test_search_refuses_no_fetch_without_the_review`; PR #716 NIT)) or
  setting `pdf.fetch` = off. `--full-text` offline:
  `classify_papers_with_llm(fulltext_fetch=None)` ->
  `_gather_supporting_quotes(fetch=None)` ->
  `find_quote_candidates(offline=True)` -> `pdf.cached_pdf_of` (test
  `test_full_text_reads_only_the_cache_without_fetching`).
- **`--full-text` on the known-link fetch (#676)**, pdf.nw
  `sec:pdf-reader-record`: `fulltext_fetch` is now the run's
  `KnownLinkFetch` or None (was a bool; default None = cache only,
  also for `second_screen_with_llm`); the classifier registers its
  selection on it (`may_read`, chunk "tell the run's fetch which papers
  it may read", only with `use_fulltext`). `find_quote_candidates(fetch=)`
  -> `KnownLinkFetch.record_pdf(paper)`: usable cached PDF of the
  record (`best_cached_pdf(cached_pdf_candidates(doi, pdf_url),
  usable_only=True)`), its known links, then `download_by_doi` (with
  `by_doi`); `(None, reasons joined "; ")` or
  `RECORD_PDF_NOTHING_TO_TRY`. The record's own PDF only, no version
  (passages carry pages, shown as the paper's) — unlike `sessions
  grep`, `--grep` and the tools, which read a version's text. A record
  whose cached text is a version's (or Europe PMC XML) is skipped by
  `pdf fetch --missing` (`missing_records`), so `--full-text` fetches
  its own PDF at run time, or has no passages with `--no-fetch`. The
  batch follows the reader: `may_read(papers, has_text=)` sets
  `KnownLinkFetch.has_text` (default `has_cached_text`), which
  `dois_to_ask` uses; the classifier gives `--full-text`'s fetch
  `own_cached_pdf(paper) is not None` (pdf.nw, the usable own PDF that
  `record_pdf` reads), so such a record is in the run's one batch
  (PR #707 review: before, `[[v-1, v-3], [v-2]]`; tests
  `test_a_version_s_text_does_not_leave_a_record_out_of_the_batch`, the
  cli `..._semantic_scholars_only` with a cached preprint; the order of
  the batch still splits by `links_to_fetch`, versions' links included). Requests (read in
  `doi_pdf_candidates`/`download_doi_pdf`): before, per paper whose link
  failed or was missing, one single S2 GET (no batch), one Unpaywall
  GET (with email), doi.org + the landing page, and OpenAlex after a
  403; now ceil(n/500) S2 batch POSTs for the run, nothing else. Tests:
  `TestRecordPdf` (pdf), cli
  `test_full_text_fetches_known_links_and_semantic_scholars_only`
  (order and email set so the old path would ask Unpaywall/doi.org),
  `test_rq_full_text_takes_no_fetch`.
- **Thread safety (#676)**: `KnownLinkFetch.lock` (RLock) around
  `download`, `s2_link` and `download_by_doi` (lookup + download +
  `record_doi_download` as one step; reentrant since it calls the other
  two), since the decide TUI's background text fetch and a model turn
  share one fetch. Held for the whole download: a turn about paper B
  waits for A's background fetch (up to the 30 s timeout); the screen
  never waits. `fetched` lists a link once
  (`test_two_readers_share_one_lookup`: one batch, one download, one
  `fetched` entry).
- **Stale temporary files swept (#676 fix round)**: `download_pdf`
  calls `sweep_stale_temporary_files()` (once a process per cache dir,
  `SWEPT_CACHE_DIRS`): deletes `stale_temporary_files()` (`.*.tmp` older
  than `STALE_TEMP_SECONDS`, 1 h, by mtime), left by daemon threads
  killed at exit (TUI text fetch, `p`/`o`), crashes, kills. Chosen over
  joining the thread at exit (would hold the exit up to 30 s). Test
  `test_a_download_sweeps_stale_temporary_files`.
- **The quote check stays cache-only (#676, argued from #670)**: it
  checks quotes against the text the decision read; fetching at check
  time would check against a text no one read (#670's false
  pass/fail, made worse) and make a check download. Callers unchanged.
  Since #670 it finds that text by the evidence's `sha256`
  (`textsearch.cached_text_with_sha256`, decision-checks.md).
- Setting: `SCHOLAR_PDF_FETCH`;
  `pdf.reader_fetch(no_fetch)` -> fetch or None (None = no S2 lookup
  either); a bad value warns once and counts as on. A dry run gets
  `pdf.dry_fetch(fetch)`, which asks nobody (#831, llm-screening.md).
- Tests: loopback `recorded_hosts` (test_pdf) serving `pages_pdf` PDFs
  and the recorded Cloudflare 403; timeout injected at
  `network.get_over_http2`.
  Since #692 `RecordedHosts` also answers a POST (`answer_post(url,
  function(body))`); `serve_s2_batch(recorded_hosts, entries)` stands in
  for `POST /graph/v1/paper/batch` with bodies from
  `S2_OPEN_ACCESS_PDF_RECORDING` / `S2_CLOSED_ACCESS_ENTRY` (recorded)
  and returns the batches asked; fixture `s2_clock` (simulated limiter
  clock + fresh `s2` provider). S2 tests: `TestReaderLooksUpByDoi`,
  `test_reader_fetch_asks_s2_unless_the_order_leaves_it_out` (pdf),
  `TestJustInTime.test_a_doi_alone_*`/`_refused_own_link_then_*`/
  `test_no_link_in_semantic_scholar_is_a_reason` (textsearch), llmtools
  `test_semantic_scholar_is_asked_only_when_the_model_reads` (the
  laziness pin), `test_the_reading_model_sends_one_batch_for_the_run`,
  `test_a_paper_without_an_abstract_is_read_by_semantic_scholars_link`,
  cli `TestSessionsGrep.test_a_doi_alone_is_looked_up_in_semantic_scholar`.
  `TestSessionsGrep._make_session` sets `SCHOLAR_PDF_ORDER=
  publisher,unpaywall` (S2 off) so the grep tests written for #446/#672
  keep their offline "no-pdf" record.
  `TestKnownLinkFetch`, `TestJustInTime` (textsearch),
  `TestSessionsGrep.test_records_are_fetched_as_they_are_reached` /
  `test_no_fetch_stays_offline`, llmtools `test_the_text_is_fetched_*`,
  `test_an_answer_from_the_abstract_fetches_nothing`,
  `test_a_refused_download_is_a_reason`,
  `test_a_paper_without_an_abstract_is_fetched_before_its_turn`,
  `test_a_conversation_fetches_the_text_of_an_unread_paper`,
  llm_review `test_a_missing_text_is_fetched_when_the_paper_is_reached`.

### `pdf fetch --session S --missing` (#672, commit 2)

pdf.nw `sec:pdf-fetch-missing`, cli.nw `sec:pdf-fetch-missing-cli`.
- Records: `missing_records(session)` = distinct papers with
  `has_cached_text` false (paths only), session order. `--missing`
  needs `--session`, takes no sources/`--ids` (exit 2 before any
  request), and goes with `fetch` only (`pdf open --missing`: exit 2);
  none missing -> "Every record of S has a cached text;
  nothing to fetch.", exit 0.
- Plan line on stderr before the first request (`missing_plan` ->
  `missing_plan_words`): records, known links, then per route in
  order: ceil(dois/500) S2 batch requests "more if a batch fails"
  (NOT a bound: a failed batch is halved and resent, then one GET per
  DOI; test `test_a_failing_batch_costs_more_than_the_plan_says`), at
  most one page per DOI, at most one Unpaywall request per DOI (0
  without SCHOLAR_EMAIL; that route is then skipped with one progress
  line, no per-record reason); the downloads of the links the routes
  find are "on top" (not counted). Since #696/#675: `dois` = distinct
  `normalized_pdf_doi` values (the routes' unit), `with_doi` = records
  with a DOI (the line adds "(N DOIs)" when they differ), and
  `missing_plan(papers, order, text=)` has `after` = {`openalex`:
  with_doi} (+ `europepmc`: with_doi with `--text`: searches, at most
  as many XML downloads), worded by `MISSING_AFTER_WORDS` (cli.nw).
- `fetch_missing(papers, order, text=)`: step 1 every `links_to_fetch`
  link (own first, then versions; via "a known link" / "a known link of
  its <kind>", `other_version` for a version); then per route of
  `order`, only records still without a PDF that have a DOI: all links
  looked up, then downloaded; a DOI route's PDF is recorded with
  `record_doi_download(doi, path, route name, url)`. A link is
  downloaded at most once per run (`tried`). Outcomes are `PDFFetch`
  (rows/JSON unchanged; `via` = route); failure reasons joined with
  "; "; `not_found` when no route named a link (failure
  `no-open-copy`), `refused` when a 403 was met, else `error`. Each
  route asks each DOI once, in `normalized_pdf_doi` spelling (#696;
  except Unpaywall: `unpaywall_spelling` asks with the first stored
  spelling, equal up to case/blanks/resolver prefix, whose answer is cached
  (`unpaywall.has_cached_answer`), since before #851 `fetch_oa` keyed
  its cache by the spelling asked and `enrich` asks with `paper.doi` as
  stored: else an enrich-cached closed answer or 404 for
  `10.5555/UPPER-1` cost a request, PR #698 review; test
  `test_unpaywall_answers_cached_by_enrich_cost_nothing`; since #851
  `fetch_oa` finds a record from any spelling, but a 404 only from the
  spelling that got it, so the choice matters for 404s and for entries
  from before #851),
  and maps the answer back to every record of it (`take_for_doi`
  downloads via `take`'s once-per-run `tried` and records under the
  DOI). After the routes (#675): a record with refusals, a DOI and no
  PDF gets `other_open_copies(doi, recorded_preprint_urls(paper),
  refusals)` (a link whose `tried[url]` is an Exception is skipped,
  so a recorded preprint that failed among the known links is neither
  retried nor listed twice; one that delivered for another record is
  taken; the copy is recorded with `other_version`); with `text=True`
  a record still without a PDF that has a DOI gets
  `text_from_europepmc(source, paper, ...)` (given the paper, as
  `fetch_pdf` does, so the query keeps the stored case,
  `searched_doi`; `test_europe_pmc_is_searched_alike_by_both_fetches`)
  (outcome takes text/text_check/text_source/pdf_error, or the error +
  "; Europe PMC: ..."). `missing_records` dedups by `Paper.id`, so two
  spellings of a DOI reach `fetch_missing` from the CLI only via a
  trailing full stop. Tests:
  `TestFetchMissing.test_each_route_asks_a_work_once`,
  `TestFetchMissingAfterTheRoutes` (recorded_hosts + serve_s2_batch +
  s2_clock + europepmc_server).
- **Downloads at once (#674, pdf.nw `sec:pdf-downloads-at-once`)**: only
  `fetch_missing`'s downloads: known links in rounds (round r = the r-th
  link of each record still without a PDF; same per-record order as
  before) and the links each route found, via `download_all` ->
  `download_at_once(urls, download, at_once=DOWNLOADS_AT_ONCE (4),
  cap=download_cap)`; outcomes go into `tried`, then the run's thread
  `take`s them in record order (rows, reasons, DOI records unchanged).
  Lookups (S2 batch, pages, Unpaywall, OpenAlex) and other open copies
  stay serial; `fetch_pdfs` (sources) and the readers stay serial; no
  look-ahead for `sessions grep` (not done). Caps: `download_slot(url)` =
  host name, or the `HOST_CAPS` domain it is in (`arxiv.org` covers
  `export.arxiv.org`); `HOST_CAPS = {"arxiv.org": 1}` (arXiv API ToU:
  "a single connection at a time"; robots.txt Crawl-delay 15 NOT
  applied, left open), `DEFAULT_HOST_CAP = 1` (status quo; no guidance
  read allows more: Zenodo gives rates only, paced since #732, see
  below; PMC: see "PMC website links"). The total 4 is scholar's own, unmeasured.
  Scheduler: workers (daemon threads, each in `contextvars.copy_context()`
  so `FETCH_AGENTS` reaches them) take the first queued link whose slot
  has room, else wait on a Condition; a non-download exception stops new
  takes and is raised in the caller. Fewer than 2 links or `at_once` < 2:
  in the caller's thread. Thread safety: own temp file per download +
  `pdf_cache_lock` (filelock thread-local context, flock); PDFium under
  `PDFIUM_LOCK` (RLock; `pdf_file_problem`, `pdf_has_text`,
  `extract_pdf_pages`; pypdfium2 says PDFium is not thread-safe); workers
  touch no SQLite cache and no API's limiter (Zenodo's host limiter
  only, #732); progress via `serialised(cb)`.
  The cap counts the link's host name, not the host a redirect ends at.
  `download_slot` returns the URL itself when `urlsplit` raises
  (`http://[bad/x.pdf`: a failed row, as serially); a cap below 1 counts
  as 1; an interrupt in the joins is appended to `unexpected` under the
  condition (workers take no new link) and re-raised
  (`test_an_interrupt_stops_the_workers`, #736: a `KeyboardInterrupt`
  raised from a replaced `Thread.join` once two gated downloads run;
  after releasing all, only those two were taken; dropping the append
  fails it). The cap test finds the caller's join frame by
  `frame.f_code is threading.Thread.join.__code__` (#736). Tests added in
  #730's fix round: `test_pdfium_runs_under_its_lock` (stand-in
  `PdfDocument` asks from another thread whether the lock is free),
  `test_a_malformed_link_is_a_failed_row`,
  `test_a_record_its_own_link_delivered_asks_no_version` (the rounds'
  `outcome.path is None` filter).
  Tests: `GatedDownloads` stand-in (holds each download until released,
  counts per host; the test waits for states, never times),
  `test_downloads_at_once_keep_the_caps`,
  `test_two_downloads_of_one_link_leave_one_good_file` (loopback sends
  half of each body and waits at a Barrier: `RecordedHosts.before_body`),
  `test_a_run_downloads_several_hosts_at_once_and_arxiv_alone`,
  `test_the_links_a_route_finds_are_downloaded_at_once`.
- **Zenodo's guest rate (#732, pdf.nw `sec:pdf-host-limits`)**:
  developers.zenodo.org "Rate Limiting" (read 2026-12-13): guests 60
  requests/minute, 2000/hour; headers `X-RateLimit-Limit/-Remaining/
  -Reset`; 429 = rate limiting; silent on whether file downloads count
  (taken to count). `HOST_LIMITS = {"zenodo.org": ("zenodo",
  ZENODO_LIMITS)}`, `ZENODO_LIMITS = Limits(per_second=min(59/60,
  1999/3600))` = one request per 3600/1999 s (~1.8009): n requests in a
  window take n-1 intervals, so the plain 1.8 s would let 2001 land in a
  closed hour. Limiter group `zenodo` (registered at pdf import;
  `acquire(limits=ZENODO_LIMITS)` every time, since `all_status` may
  have made it bare from `zenodo.json`). Every request of
  `download_into_cache` and `landing_page_response` goes through
  `paced_get`: `pace_host(url)`
  (acquire for a `HOST_LIMITS` host or subdomain) then
  `network.get_over_http2(...,
  hooks={"response": pace_the_next_hop})`; the hook (requests 2.34.2:
  `Session.send` dispatches it per response, redirects included, before
  `resolve_redirects` sends the next hop with the same hooks) calls
  `record_response` for a Zenodo response and paces a redirect to Zenodo
  (`doi.org/10.5281/zenodo.N` -> record page). `RateLimited` (cooldown
  after a 429): a `PDFDownloadError` "zenodo: rate limited (HTTP 429);
  retry ..." without a request; `resolve_doi_landing` returns None.
  Meets the #674 cap: both apply (cap = one open, pace = how often they
  start); the worker holding Zenodo's slot sleeps in `acquire`, others
  go on; a doi.org link's hop to Zenodo counts against doi.org's slot
  but waits for Zenodo's turn. `scholar providers limits` shows the
  row with its limits: it imports `ratelimit.LIMITER_MODULES`, which
  names `scholar.pdf` (#742; before, only europepmc's import of pdf
  brought the row). Tests (`sent_at` fixture: simulated limiter clock + send
  times, over `recorded_hosts`): `test_zenodo_downloads_are_paced`,
  `test_a_redirect_to_zenodo_is_paced`, `test_a_zenodo_429_pauses_zenodo`
  (429 written by hand: none recorded),
  `test_the_zenodo_pace_keeps_both_guest_limits` (62 acquires on the
  `limiter_clock` fixture; the hour from `2000 * interval > 3600`),
  `test_zenodo_is_its_host_and_its_subdomains` (sandbox.zenodo.org yes,
  notzenodo.org no) and
  `test_a_zenodo_limiter_made_without_limits_still_paces` (a bare
  `RateLimiter("zenodo")` in the registry: `acquire(limits=...)` is
  load-bearing). The page's other limits (search API, OAI-PMH,
  thumbnails: "different endpoints have different limits configured")
  are for endpoints scholar does not ask.
  A cooldown that refuses a given-agent retry (#628's `--user-agent`)
  does not `stop_at` the host (#744): the retry was never sent.
  `download_into_cache` raises its `PDFDownloadError` `from` the
  `RateLimited`, and the retry chunk checks `error.__cause__`;
  `resolve_doi_landing` sets `retried_at = None` on `RateLimited`.
  The link stays refused (its `retried` names the cooldown) and its one
  try is spent. Tests: `TestACooldownDuringARetry` (the cooldown starts
  from the progress callback that announces the retry).
  `download_into_cache`'s `UnicodeError` guard:
  `test_a_request_that_cannot_be_sent_is_a_failed_download`.
- **PMC website links (#731, pdf.nw `sec:pdf-pmc-links`, a decision,
  no code)**: links to `pmc.ncbi.nlm.nih.gov/articles/PMC.../pdf/...`
  reach a fetch from S2's `openAccessPdf`, Unpaywall's best location or
  a record's known link (a provider's PDF link); scholar calls none of
  PMC's own services (no module names E-Utilities, BioC, OAI or
  ncbi.nlm.nih.gov). PMC's "PMC Open Access Subset" page
  (pmc.ncbi.nlm.nih.gov/tools/openftlist/, as quoted in #731): "The PMC
  Cloud Service, PMC OAI-PMH Service, E-Utilities and BioC API are the
  only services that may be used for automated retrieval of PMC
  content. Systematic retrieval (or bulk retrieval) of articles through
  any other automated process is prohibited." Nothing on PDFs,
  downloads or links found elsewhere (per the issue). Maintainer's
  decision (2026-12-13): use such links as given; a link S2 or Unpaywall
  returns counts as a valid link to download, since those services
  obtained it, and following it saves PMC's own services the requests.
  No routing through PMC's Cloud bucket. It rests on the maintainer's
  reading, not on the page's words. The code neither skips nor warns
  about PMC links, and must not start to without a new decision.
- Summary line after the rows: "PDFs by route: N a known link, M
  Semantic Scholar, ...; K records without a PDF." (`missing_summary`);
  with records whose text came from Europe PMC (`fetch_status` TEXT):
  "...; T records with Europe PMC's text instead of a PDF; K records
  with neither."
- Setting `pdf.order` (`SCHOLAR_PDF_ORDER`): comma list of `s2`,
  `publisher`, `unpaywall`, each at most once, left out = not asked
  (`parse_pdf_order` via the setting's type, so `config -s` refuses
  others; a bad value warns once and takes the default). Default by
  `pdf.proxy_configured()`, which counts an unusable proxy as one: with
  a proxy `publisher,s2,unpaywall`,
  without `s2,unpaywall,publisher` (argued in pdf.nw). Since #675
  `doi_pdf_candidates` (`get_pdf`: `pdf open/quote`, `pdf fetch` with
  sources, the TUI, `resolve_doi_to_pdf`) follows it too (pdf.nw
  `sec:doi-candidates`), so the default without a proxy now asks S2
  before Unpaywall; it yields the link of a cached Unpaywall answer
  (`cached_pdf_link`, no request) first, named "Unpaywall", whatever
  the order (else an enriched session would pay an S2 lookup first).
  Tests: `TestCandidatesFollowTheOrder`; `test_candidates_are_lazy_and_distinct`
  pins `unpaywall,s2,publisher`. `order=` (a tuple) is threaded
  `fetch_pdf` -> `get_pdf` -> `download_doi_pdf` -> `doi_pdf_candidates`
  (default: read the setting); `fetch_pdfs` reads the setting once per
  run, `fetch_missing` takes it from the CLI; single fetches (`pdf
  open`, the TUI's `p`/`o`) read it at each fetch. `--full-text` no
  longer goes through `get_pdf` since #676 (`record_pdf`). The
  just-in-time readers (#692: `sessions grep`, `llm classify --grep`,
  the tool-reading model; #676: `--full-text`, `decide -i`) download
  known links only and read only whether the order names `s2`
  (`reader_fetch`'s `by_doi`). #706:
  `test_a_run_of_sources_reads_the_setting_once` has a `Paper` source
  without a link, pinning `order=` in `get_pdf`'s Paper branch.
- Tests: `TestFetchMissing` (pdf.nw; `RoutesStandIn` = `S2PdfStandIn`
  + pages), `test_the_order_follows_the_proxy_unless_set`, cli
  `test_fetch_missing_takes_the_records_without_a_text`.

## Open-Access Lookup (Unpaywall)

`unpaywall.py` mirrors `crossref.py`: a cached per-DOI lookup, **not** a
search provider (Unpaywall's search endpoint is title-only and its OA data is
what OpenAlex already serves). `fetch_oa(doi)` returns
`{is_oa, oa_status, oa_url, pdf_url, host_type, version, license,
pdf_locations}` (`pdf_locations`: every copy with a PDF link, that of
`pdf_url` first, each with its own `host_type` and `version`, #559; an
answer cached before lacks it, counts as its one link and is not asked
again; read with `cached_pdf_locations(doi)`, no request) or
`None` (undetermined: no DOI, no email, 404, 429, error);
A record is cached under `doi_key("oa", doi=doi)`, a 404 under the
spelling asked (`remember_doi_answers`); Unpaywall is asked about
`bare_doi(doi)` (#851). `cached_pdf_link` and `has_cached_answer` read the same way
(`cached_doi_key`), so `known_pdf_links` finds a link cached under
another spelling.
`annotate_paper(paper)` writes `Paper.oa_status`/`oa_url` and fills a
missing `pdf_url` (never overwrites one); `resolve_pdf_url(doi)` serves
`pdf.resolve_doi_unpaywall`. `enrich.enrich_paper` calls `annotate_paper`
whenever `pdf_url` is among the requested fields, so `scholar enrich`,
`search --enrich`, and the TUI all get it; `scholar enrich` prints an
`Open access: N of M checked papers (K with PDF link)` tally (or a
`set SCHOLAR_EMAIL` hint). `Paper.is_open_access` (checked status, else
`bool(pdf_url)`) backs the client-side `--open-access` filter.

`scholar enrich` flags (#137): `--pending-only` restricts everything
(metadata, Unpaywall, preprint adoption, Crossref check, tally) to
decisions whose stored status is pending; decided papers are saved
unchanged. `--fields abstract,pdf_url,keywords` (the default) is checked
against `enrich.ENRICHMENT_FIELD_NAMES` (unknown name: exit 2);
leaving out `pdf_url` also skips Unpaywall and the preprint fallback
(`--fields abstract` is the cheap run). The Crossref check always runs.

**One lookup for a session's records (#845, enrich.nw
`sec:enrich-decisions`).** `enrich.enrich_decisions(session, decisions,
fields, **options)` is what every place that looks up a session's
records calls; it never chooses the decisions, saves or prints (#844
will hand it one request's worth). Two halves:
`look_up_decisions(session, decisions, ...)` / `look_up_papers(papers, ...)`
asks and returns a `PaperLookup` (`before`, `after`, `outcomes`,
`judged`, `lacked`, `at`, `titles_wanted`, `titles_withheld`), changing
nothing (safe in a thread); `apply_lookup(session, decisions, lookup)`
writes it: papers, a DOI found by title (`sec:title-doi`),
`record_rename`, `keep_abstract_lookups` (+ `doi_held`),
`note_abstract_origin` (`abstract_fetched`), and returns
`EnrichedDecisions` (`lookup`, `changes` = `IdentityChange(old, new,
by_title)`, `held`). `look_up_decisions` judges every abstract except a
hand-given one; `look_up_papers` judges none unless told (`judged`): a
search has no limit, and a complete result with a short abstract would
be sent to every service. So a doubtful abstract from a search or its
lookup is kept (with its origin), and caught by `scholar enrich` and the
TUI's `G`; classify, `rq` and synthesize do NOT catch it, since they look
up only records without an abstract. `look_up_papers` does not change the papers it is
given: it enriches copies (the TUI looks
up in a thread) and returns the given object when nothing changed.
**A lookup puts names and titles right** (#895): `enrich_paper` ends with
`clean_paper_text`, also when it found nothing, so a bare paper stored as
"Lovelace, Ada" comes back with another id. `lookup.before` has the cleaned
text under the id the paper was given with (`given_paper`), so `apply_lookup`
records the rename and puts the other copies of the work under the old id right
too; `IdentityChange.by_reading` tells it from an adoption, and `scholar
enrich` and the TUI say so. Before, the paper kept its old cached id and the
next load renamed it without a word.
| Entry point | Call | Fields | By title |
|---|---|---|---|
| `scholar enrich` | `enrich_decisions` per chunk, then `annotate_papers` | `--fields` | decided per run |
| `llm classify` (+ second screen), `llm synthesize`, `rq` | `llm_review.fill_missing_abstracts(session, ...)`, papers without an abstract and a completed lookup only (a HELD doubtful abstract is not chosen; one a service supplies during the lookup is replaced); a dry run looks nothing up (#831) | abstract | at most 50 |
| a model's tools, on demand (#844) | `llm_review.LookupOnDemand`: `look_up_decisions(session, [d], prefetch_for=[], riders=...)`, then `apply_lookup`; the riders below | abstract | yes (the paper asked about) |
| TUI `G` | `look_up_decisions(session, [d], fetch_refs_cites=True, prefetch_for=[])` in a thread, `apply_lookup` by `call_from_thread` inside `app.keeping_the_row` | all | yes (1) |
| `search --enrich` | `look_up_papers` -> `SearchResult.lookup`; `create_review_session` writes it (`-n` and `--review`) | abstract, pdf_url, keywords | never |
| `sessions add --doi`, the tool `add_work` | `look_up_papers([...], judged=[True], prefetch_for=[])` in `work_by_doi`, `keep_lookup_of_papers` after `add_found_work` in `save_work` (both searching.nw) | all but pdf_url | has a DOI |
For the last two no decision exists at the lookup:
`keep_lookup_of_papers(session, lookup, stored=)` matches by paper id
and writes only where the decision holds the text the lookup left, never
over a later record, nor over any record when nothing was asked
(`no-doi`); idempotent. References that `G` fetched carry their lookups
in `LookupOutcome.links` (kept in `app.link_lookups`, written by
`app.keep_link_lookups` once a chain has added the works: "none found"
stays on a work, an abstract that `G` found does not get onto it);
references read from a session file or the enrichment cache of an earlier
run have none. The TUI's `a`/`A` look nothing up (#853).
That cache (enrich.nw `sec:enrichment-cache`, references and citations) keeps
what the services returned: a list is written when it was fetched, the other
one stays as the text it is (`_cached_enrichment_data`), never read through the
registry and written again (#973: a session's abstract got in). The read and
write of a file run under one lock for the directory, and the file is replaced
whole. Caches written
before are kept.
The Crossref check is NOT part of it (another question, one request per
DOI): only `scholar enrich` and `scholar verify` make it.
**Ids change over the call**, so hold decisions, not ids:
`llm_review.under_current_ids(copies)` rekeys the classifier's and the
second screen's copy groups, `PaperTools.paper` is a property of the
decision, `keeping_the_row` keeps the TUI's cursor. `G` on a paper whose
lookup has not ended is refused (`app.looking_up`, by paper id).
Its notice names what was gained, else what is missing, and why a list of
references or citations is unknown (`LookupOutcome.lists_unknown`, from
`ListUnknown.why`); "already enriched" only when nothing is missing.
**Short lists (#853).** A list that lacks works carries what is missing, in
words, and whether a provider failed: `Paper.lists_short` (`{"citations":
{"missing": "openalex: 100 of 340 (capped at 100)", "failed": false}}`),
stored beside the lists in a session file and under `lists_short` in the
cache, absent for a whole list. It goes where its list goes
(`notes_of_lists_from` in `merge_with` and `with_changes_since`,
`short_list_notes` when read). `_fetch_refs_cites` asks again only for a list
that lacks the answer of a provider that `failed` (`asked_again`): one that
was cut, is withheld by a provider or has a reference that OpenAlex cannot
resolve would be the same. It looks up only the works that the stored one has
not, and keeps the stored one when nobody answers or when the new one is short
too and has fewer works. Lists without a note (older files) are taken as they
are. The screen's heading and the notice say "100, not all: ...".
Tests: `TestEveryLookupRecordsTheSame` (cli.nw `sec:enrich-one-path`:
every entry point on recorded HTTP answers, with request counts, and the
held ids; no other module may call `enrich_paper(s)`), `TestLookUpDecisions`, `TestApplyLookup`,
`TestKeepLookupOfPapers` (enrich.nw),
`test_a_lookup_keeps_the_row_under_the_cursor` (tui.nw).

**Riders: the room in one paper's requests (#844, enrich.nw `sec:riders`).**
A lookup of the paper that a model asks for takes others along that lack an
abstract, and none of them causes a request: every request holds the paper asked
about, also when a batch fails (S2's `fetch_batch_about` halves it as the
prefetch does, `S2_BATCH_TRIES` times at most, but sends only the half with that
paper; the other half's riders get no record and can ride later; OpenAlex's is
neither halved nor paged). `BatchRiders(papers, asked=,
done=)` is passed to `look_up_papers`/`look_up_decisions` (`riders=`) and down to
`enrich_paper`, which goes through its services as ever; right before it asks
S2 or OpenAlex (`DOI_PREFETCH_PROVIDERS`) about its DOI, `ride()` sends that
service's batch instead: the paper and as many riders as fit
(`provider.doi_batch_size`: `S2_BATCH_MAX`, `OPENALEX_DOI_BATCH_SIZE`; never a
literal). So "one request's worth" is each service's own, and a service that
the asked paper does not need is not asked. No batch: the answer is cached, the
asked paper was in that service's batch before (`done`), or no rider can come
along (one paper alone gets the single lookup). A rider takes no place where it
was asked before (`asked`), has got an abstract, or is cached (then its cached
answer is used). Riders are filled from the batches' answers alone: they go
through `enrich_paper` with `sources=` of `BatchAnswer`s, which hold an answer
and can send nothing, so Crossref, Europe PMC, IEEE, WoS, Scopus and the title
search are asked for the asked paper only. A paper without a DOI is searched by
title, alone; riders go with the requests about the DOI found (#988). OpenAlex: an asked paper that its batch has no
work for is asked about once more alone (an absence is no answer,
providers.md), so 2 requests. The providers' part: `batch_answers(dois, about)`,
`has_answered_doi`, `batch_takes_doi` (providers.nw `sec:doi-batch-for-one`). In
the `PaperLookup` the answered riders follow the papers; `rode` has their
positions. A rider with an abstract is `found`; without one **`partly-asked`**,
not completed (decision-checks.md); one whose text is doubtful gets none of it
and is `partly-asked`; one that no batch answered gets no record. `found` speaks
of the abstract alone: enrich selects by `needs_enrichment`, so a rider's
`pdf_url` and keywords are looked up as before
(`test_a_rider_loses_no_other_lookup`). Tests: `TestRiders`, with the fixture
`abstract_services` (conftest, cache.nw `sec:abstract-services`: S2, OpenAlex,
Crossref, Europe PMC at the HTTP adapter with recorded bodies; `sent` lists
every request). Who asks, saves and tells: llm-screening.md "An abstract that a
model asks for".

Selection (#373, cli.nw `sec:enrich-selection`): `--top K`,
`--min-providers N` (without `--pending-only` the tier can hold
decided papers, which classify's tier, drawn from pending ones, never
takes: left so, said in both helps, #395; the tier of the sheet and
`llm classify`, via
`review.screening_tier` over one decision per paper id of what the other
selections left, the first PENDING one if the id has one (as classify
judges it), else the first; every decision of a selected id is enriched; < 1 is
exit 2 with classify's words, before the session is read; no
`--provider`, as classify) and `--doi D` / `--paper-id ID`
(repeatable, matched as `sessions decide` matches: DOI casefolded,
id exact, every decision under it, a former id leads on;
`cli.decisions_named`; any unknown name: `Not in session: ...` lines, exit 1,
no request, no save). All narrow `selected` by intersection with each
other and `--pending-only`, so every step (metadata, Unpaywall,
adoption, Crossref, `abstract_lookup`) covers only them. `scope` grows
(`pending papers named by --doi/--paper-id of the tier (--top 10)`,
spelt by `tier_rule_flags`) and is used by every later line; a narrowed
run prints `tier_lines` and `Selected N <scope>; K to enrich.` instead
of `Found ...`; an empty selection prints `No <scope>: nothing to
enrich.` and exits 0 (classify exits 1 on an empty tier).

Title lookup (#373, enrich.nw `sec:enrich-title-lookup`, providers.nw
`sec:openalex-title-search`, cli.nw `sec:enrich-title-doi`):
`enrich_paper(..., title_lookup=True)` (who asks for it: the table
above) looks a paper up in OpenAlex when
`wants_title_lookup` (no DOI, none from an arXiv link, lacks the
abstract judged as usual, title has a letter/digit) and `providers` is
None or names `openalex`: `OpenAlexProvider.search_by_title(title,
limit=25)` (`filter=title.search:`, title only, no type filter, cached
as `(papers, cut)` incl. empty answers, failure in `last_lookup_error`,
`last_title_search_cut` = meta `count` > works on the page, or a full
page without a count; docs
https://help.openalex.org/api-entities/works/search-works read
2026-12-01). Price: a search, incl. any `.search` filter, $1 per 1,000
vs $0.10 for list+filter; $1/day keyed, $0.10/day (100 searches)
without a key (https://help.openalex.org/access/example-costs/, updated
2026-11-15, read 2026-12-01). `match_by_title(paper, works, cut)`: no
work of the same `audit_work_key` title -> `title-not-found`; cut and
the last work has that title -> `title-ambiguous`; else a work passes
(`title_candidate_passes`) only if BOTH have a first author with the
same surname, `title_as_spelt` equal (casefold, NFC, without white
space and `TITLE_SEPARATORS` `:;,.` dashes quotes brackets; `+ # * /`
and digits count: C != C++), years within `TITLE_LOOKUP_YEARS` = 1 when
both have one; exactly one passing (by DOI) -> "matched", else
`title-ambiguous`. A record without authors is looked up but can only
end ambiguous. Tests: recorded NumPy answer (providers.nw) and recorded
"Introduction" answer (enrich.nw, 1,227,803 works, served to the real
provider). A match is merged
like a DOI answer but with the paper's own title/authors and no DOI
(the hash id must not move outside the rename path); doubtful-abstract
chunks reused; source noted as `openalex`.
**The DOI found goes on through the loop of a paper's own DOI** (#988, enrich.nw
`sec:doi-by-title`) for every field still missing, OpenAlex left out (the
title's answer was the same record), and is taken off again at the end:
`apply_lookup` gives it. Unpaywall and the adoption wait for the next run.
`enrich_papers` searches the titles of its papers first and puts the DOIs found
in one batch (`_search_for_titles`; not for one paper alone, whose S2 request is
for its riders); each paper's lookup gets its `title_match`. Requests for a paper that no service has
an abstract of, without keys: 4 (title, S2, Crossref, Europe PMC; was 1), of
which S2's is shared by up to 500 papers of a call. The record gets
`doi_asked: true`, also when the run could ask OpenAlex alone
(`--enrich-providers openalex`: `none-found`, completed, as for an own DOI). A
`none-found` by title with a `doi` and without `doi_asked` is an older
scholar's: `review.lookup_outcome(record)` reads it as `partly-asked`, and every
reader of an outcome goes through that function; the record and verdicts stay
(2026-12-28: 46 such in 15 of 263 sessions, 34 of them `doi_held`).
No preprint is sought for a paper whose DOI was found by title in this run
(`doi_by_title`), also with `--preprint-search`: the adoption would drop the DOI.
Unless another record holds the DOI (`doi_held=`, `dois_held_in(session)`, given
by `look_up_decisions`; the one rule is `held_by_another`, which `apply_lookup`
asks too): the paper never gets it, so the preprint is adopted at once. Its
`published_versions` does not name that DOI; the lookup's record does (`doi`,
with the preprint's id in `paper_id_after`).
**Another record of the session has the DOI and the abstract** (#1016, enrich.nw
`sec:held-abstract`): the paper takes the abstract from it, before anybody is
asked. `dois_held_in(session)` gives a function `(paper, paper with the DOI
found)` -> `DoiHolder` (id, abstract to take, its source, `apart`) or None;
`take_held_abstract` takes it, for the title's DOI and an adopted preprint's
alike, and `_search_for_titles` leaves the DOI out of its batch when nothing else
is wanted. What else is missing is asked for by the title's DOI, never by an
adopted preprint's (that is asked about because of the abstract only). The DOI
alone is not enough, since a thesis may carry the article's: the record must
surely be the work, by the session's rule (`review.sure_title_match` over
`one_work_for_sure`, for records that pass `title_candidate_passes`), asked
without version links, which name the record by the DOI in question. Not taken,
so that the services are asked: a record not surely the work (another title, author
or kind, a missing year, years apart but for a preprint's one), and a doubtful
abstract (also one given by hand). The text is cleaned unless its source is
an abstract service (`ABSTRACT_SOURCE_FIELDS`). The lookup is `found`; its record has `abstract_of` (the other record's id) and
no `doi_asked`/`after_asked` unless a service was asked for something else; the
origin in `abstract_fetched` has `record` (that id) and `from` (where that record
had it from, the id when unknown). No DOI is given and nothing is folded:
`EnrichedDecisions.taken` and `lines_on_other_records` say that the two may be one
work (`scholar enrich`; a warning of `fill_missing_abstracts`; the TUI's `G` and
`looked_up_words` in words of their own), and promise nothing of
`sessions reconcile`, which does not show every such pair. After a fold of the
two, `fetched_abstract_source` passes over a record that names the paper itself.
**A DOI kept apart from the paper** (`--keep-apart`; `found_kept_apart`, the one
check, which `apply_lookup` asks too): the title's match counts as none
(`without_kept_apart`): nobody is asked about the DOI, nothing of the work is
stored, and the outcome is `title-kept-apart`, a completed one, with the DOI in
`candidates`. A preprint kept apart is not adopted, before anybody is asked, so
what the lookup found for the paper itself, and its record, are kept. Nor is one
whose DOI a clearly different record holds (`DoiHolder.other`,
`LookupOutcome.left_to_other`; `lines_on_shared_dois` says it). Both are asked
per version (`preprints_to_leave`, given to `find_preprint`), so the next one is
tried (#1028).
**A DOI that two papers of the session have** (#1027, enrich.nw
`sec:doi-of-two-papers`): `doi_held(paper, paper)` gives the other one, of
another title (`other_of_its_doi`, `LookupOutcome.doi_of_two`). The services
are asked, and an answer counts only for the paper whose title it has
(`match_by_title`); `of_another_title` lists the others. Crossref, Europe PMC
(their answers hold no title), Unpaywall, the search for a preprint and the
references are left out. The outcome without an abstract is `doi-of-another`,
a completed one, dropped when no other title has the DOI any more
(`forget_lookups_let_go`, versions-copies-renames.md).
**The DOI of an adopted preprint is asked about** (#1015, enrich.nw
`sec:adopted-doi`): a paper that had no DOI when it adopted and still lacks an
abstract that is wanted goes through the same loop (`ask_about_doi`, the only
one; also for the paper's own DOI and the title's) with that DOI, in the same
call, one paper at a time. `LookupOutcome.adopted_asked` lists who was asked;
the outcome is then what they said (`none-found`, `none-asked`, `failed`), not
the title search's miss, and the tally counts the paper as one with a DOI.
Who can adopt: whoever asks for `pdf_url` (`scholar enrich`, `search --enrich`,
the TUI's `G`); not `llm classify`, `llm synthesize`, `rq`, a model's
tools, `sessions add`. A paper that had a DOI and adopts is not asked about
again.
Every record names the paper as it was looked up (`paper_id`, #984), and by
`paper_id_after` a DOI that the lookup gave it, with `after_asked: true` when
the services were asked about that. `LookupOutcome.title_lookup
/ title_doi / title_candidates`; `abstract_lookup_outcome` returns the
two misses after `failed`, before `none-found`
(`TITLE_LOOKUP_MISSES`); `ABSTRACT_LOOKUP_OUTCOMES` and `abstract_gap`
(`title_none_taken` since #395, before: not asked) know them; the record adds `by: "title"`, `doi`,
`candidates`, and `doi_held`. CLI (`--title-lookup/--no-title-lookup`, three
states, decided once per run before the chunks over `wants_title_lookup`
papers of `selected`, by id): `--no-title-lookup` none, silent;
`--enrich-providers` without openalex: none, dim line `N papers without
a DOI could be looked up by title with openalex among
--enrich-providers.`; given: all; neither: all if <=
`utils.TITLE_LOOKUP_UNASKED_MAX` (one for all commands) = 50 (half the $0.10 no-key day, 1/20 of
the keyed $1), else none and a yellow line naming the price relative to
a list request and `--title-lookup`. The rule is
`enrich.title_lookup_withheld(wanting, providers, asked, limit)` ->
None (made) or "none"/"providers"/"too-many"; `look_up_papers` applies
it with the same limit for every caller that does not say (#404, #845).
`no-doi` thus means "no DOI and no
title lookup made". `apply_lookup` gives the DOI after the lookup
(in `scholar enrich` before the Crossref check), unless a decision of ANOTHER paper holds
that id (then `doi_held`, id kept, yellow line) or the id changed
(preprint). Copies under the same old hash id are one paper: all get
the DOI (or `session.renamed[old] == new` and the years agree, #952), the
session's other decisions of that id (later chunks, unselected) get it
at once, unless they are namesakes (`plausibly_same_work`, years; since
#845, before every decision under the hash id got it); `apply_lookup` runs `record_rename` once (no
note/store move since #495 phase 1; the note is found under the hash
id through the rename) and prints `Found by its title: DOI ... (was
hash:...)` once per paper (`changes` lists the first copy in the
batch, #395). A copy outside the run gets the DOI only, not the filled
gaps (left so, #395). Unpaywall sees the new DOI on the next run. Tally: two
indented misses lines and `Matched by title: N papers without a DOI
matched one work in openalex, K with an abstract.` Every count line of
the run counts papers (ids before the run, `cli.one_per_paper`), except
the Crossref failure line (per decision checked). Stand-ins for
`enrich_papers` must now also accept `title_lookup=` (or `**kwargs`).

Lookup tally (#259, enrich.nw `sec:enrich-lookup-outcomes`, cli.nw
`sec:enrich-lookup-tally`): `enrich_paper(..., outcome=LookupOutcome())`
/ `enrich_papers(..., outcomes=[])` (optional; `look_up_papers` always
collects them) record per paper the
providers asked, the failed ones with reasons, the declined ones
(`LookupOutcome.declined`, not in `asked`) and the Unpaywall failure.
`scholar enrich` collects them per chunk and, when `abstract`
is in `--fields`, ends (also on the exit-130 interrupt path, over the
saved papers) with `abstract_tally_lines`: "Still without an abstract:
N of M papers." then answered by every database asked (every provider
that was asked answered; declined ones do not count) / without a DOI /
"with a DOI that no database was asked about: each one declined or was
unavailable" / one info line per declined `provider not asked: reason
(N papers)`, no hint / failed lookups per `provider: reason (count)`
plus "Run again to retry the failed lookups." only when something
failed. After the `Open access:` line, `open_access_tally_lines` splits
unknown statuses into without a DOI / not in Unpaywall / with a DOI found in
this run (`LookupOutcome.open_access_doi`, the DOI asked, is not the paper's
now, #1015) / failed (per
reason). Then, with or without Unpaywall, `preprint_tally_lines`: the
papers left without a `pdf_url` for which a service that knows of
preprints did not answer, per service and reason (#925;
`LookupOutcome.preprint_failed`, filled by `find_preprint(failed=)` from
OpenAlex's and Crossref's `last_lookup_error` and arXiv's `last_error`).
`search --enrich` prints no such tally. Existing lines unchanged. What is stored of it is the dated
`abstract_lookup` record. Stand-ins for `enrich_papers` must accept
`outcomes=` (or `**kwargs`).

**Batched OpenAlex DOI lookups.** `OpenAlexProvider.prefetch_dois(dois)`
(`sec:openalex-doi-batch`) fills the `doi_key("doi", CACHE_VERSION, doi=doi)` cache
that `get_paper_by_doi` reads, 50 DOIs per request via
`pyalex.Works().filter_or(doi=[...]).get(per_page=100)` (OR with `|`,
documented max 100 values). It caches a DOI only when exactly one work
matches (never misses: the singleton lookup caches a real 404), groups
the caller spellings under `Paper._normalize_doi` and stores one entry
per group under that key (#851), skips DOIs
with `,|+` or whitespace, and stops quietly at the first failure.
`SemanticScholarProvider.prefetch_dois` (#498, `sec:s2-doi-batch`,
providers.md "DOI lookups in batches") does the same for S2, 500 DOIs
per `POST /paper/batch`, and also caches misses (`null` answers); a
failed batch is halved (#500, providers.md "Halving") instead of
ending the prefetch.
`enrich_papers` calls `_prefetch_doi_lookups` before its loop: for
each name of `DOI_PREFETCH_PROVIDERS` = (`s2`, `openalex`) in the
provider order (the loop's order), it calls that provider's
`prefetch_dois` with the DOIs (or derived arXiv DOIs) of papers that
`needs_enrichment` (a judged doubtful abstract counts as missing). A
provider is prefetched for only when named there, not merely for
having the method. So S2 first in `ENRICHMENT_PROVIDERS` no longer
costs one request per paper: N papers cost ceil(N/500) S2 requests,
and only papers S2 cannot fill reach the later providers
(`TestEnrichPapersS2Batch`, the real provider at the HTTP adapter).
`enrich_papers(prefetch_for=...)`: None batches the call's own papers;
a list of `(paper, judge)` batches those instead; `[]` batches none.
`scholar enrich` (chunks of `ENRICH_SAVE_EVERY` = 50) passes the whole
selection with the first chunk and `[]` with the others, so a run of
N DOIs costs ceil(N/500) S2 and ceil(N/50) OpenAlex batches however it
is chunked (before: one S2 batch per chunk; OpenAlex would also be
re-asked about the misses it does not cache).
`test_one_s2_batch_for_the_whole_run` (test_cli): 120 papers, 3
chunks, 1 POST, no GET, prefetch run once over 120. The CLI help of
`--enrich-providers` no longer advises putting openalex first. Both
prefetches skip an answer entry their converter cannot read (not
cached; the single lookup records the failure).

**DOI lookup outside enrich (#380).** `sessions add --doi` looks up
`Paper(title="", authors=[], doi=D)` for `ENRICHABLE_FIELDS`
minus "pdf_url" (searching.nw `work_by_doi`; through `look_up_papers` with its
record and origin kept since #845): the same
provider order, but no Unpaywall and no preprint fallback, which could
replace the work by a preprint under another DOI. No title afterwards =
failed (reason from `outcome.failed`, else the providers asked); an
answer under another DOI never merges (`merge_with` raises, the loop
skips it), so it fails too; a DOI-less answer is stamped with the DOI
and merges, so a lookup must never return another work without a DOI
(#386, providers.md "A lookup answers with the work"). Tested
on a recorded OpenAlex work served by `request_targets`
(`RECORDED_OPENALEX_WORK`, the other lookup hosts answer 404).

## Abstracts from Crossref and Europe PMC (#260)

`ENRICHMENT_PROVIDERS` = s2, arxiv, openalex, ieee, wos, `crossref`,
`europepmc`, scopus: the two per-DOI abstract services (not registered
providers) come before Scopus, whose weekly metered quota they save;
Scopus stays last. `enrich.enrichment_source(name)` resolves a name to
`abstract_source(name)` (the module's shared client,
`<module>.enrichment_source()`) for the names in
`ABSTRACT_SOURCE_FIELDS`, else `get_provider`. Both clients have
`get_paper_by_doi` (a `Paper` with only DOI, abstract and
`sources=[name]`) and `last_lookup_error` (Europe PMC also
`last_lookup_declined`, for a DOI holding `"`), so the loop, the merge,
`Paper.sources` and the #259 tally treat them like any database. The
loop asks them only while the abstract is requested and still missing
(`<<skip an abstract service with nothing to fill>>`): a present
(hand-given, #258) abstract is never asked about; `--fields` without
`abstract` asks neither. `--enrich-providers` is validated
(`cli.parse_enrich_providers`, exit 2, before loading/searching; an
empty value is an error too; `search` checks it even without
`--enrich`; both help texts say so) against
`enrich.enrichment_source_names()` = registered providers with
`get_paper_by_doi` + the two services. Test files with enrichment
switch them off with `scholar.enrich.abstract_source` → None
(test_enrich autouse fixture, `TestEnrichLookupTally._invoke`).
- **Shared reading** `utils.markup_to_text` (utils.nw
  `sec:markup-to-text`): keeps the MathML version of a JATS
  `<alternatives>`, JATS/HTML block elements (p, sec, title, break, br,
  h1-h6, li, td, ...; any namespace prefix) → space, other tags (`<`
  directly followed by a letter) removed, entities decoded after, white
  space collapsed. Limit: plain text like `a<b and c>d` loses its
  middle. Both services return `None`, never `""`, for an abstract
  without text.
- **No double cleaning**: `enrich_paper` still cleans the whole paper
  at the end (held title/venue/abstract/authors included, so `enrich` repairs
  old sessions' entities, mojibake and surnames written first), via
  `clean_paper_text_except(result, plain_abstract)`: the one exception
  is an abstract Crossref or Europe PMC supplied in that very call,
  already plain (`clean_metadata_text` is not idempotent: it decodes
  again, then strips `<i>`, so a JATS `&lt;i&gt;` would be lost).
- **Crossref** (`crossref.nw` `sec:crossref-abstract`): no request of
  its own. `_fetch_work` (shared by `fetch_currency` and
  `fetch_abstract`) caches both the currency result and the raw JATS
  abstract, a side entry `ABSTRACT_KEY` (str or None; a 404 caches None
  in all three; written by one `remember_doi_answers`, so a None is
  filed for the spelling asked and never empties what another spelling
  found, and read by `_work_entry`, #851, network-cache-ratelimits.md
  "Keys of a DOI"). Chosen over bumping
  `CURRENCY_CACHE_VERSION`, which would re-fetch every DOI's currency on
  the next enrich; an old currency entry without the side entry costs
  one request only when its abstract is asked for. `jats_to_text` =
  drop a leading `<title>Abstract</title>` (also as the first `<sec>`'s
  title) + `markup_to_text`. Docs (read 2026-11-20): the REST API page
  (abstracts exposed; "Some abstracts ... may be subject to copyright
  by publishers or authors"), the abstracts best-practice page (JATS),
  swagger `abstract: string`.
- **Crossref pools (#270)**: documented limits (access-and-authentication
  page, updated 2025-10-16): public 5/s, concurrency 1; polite (mailto)
  10/s, concurrency 3; announced in `x-rate-limit-limit` /
  `x-rate-limit-interval` (a recorded anonymous answer of 2026-11-20:
  5, 1s, concurrency 1). `CrossrefClient.LIMITS` 5/s,
  `POLITE_LIMITS` 10/s, chosen per request by `_acquire()` from
  `mailto` (as S2's keyed limits). The limiter does not read the
  `x-rate-limit-*` headers (its sync knows only
  `X-RateLimit-Remaining/Reset`).
- **429s reach the limiter**: Crossref's and Europe PMC's sessions no
  longer list 429 in urllib3's `Retry` `status_forcelist` (it retried
  out of the limiter's sight and ended in `RetryError`, so no cooldown):
  one 429 → `record_response` cooldown → later lookups refused without
  a request, tallied as failed (loopback tests). Unpaywall's session
  likewise (one 429 → cooldown → the next lookup refused without a
  request, a failed open-access lookup).
- **Europe PMC** (`europepmc.nw`, `EuropePMCClient`, cache
  `europepmc.pkl`, limiter `europepmc`): `GET
  https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:"<doi>"
  &resultType=core&format=json&pageSize=5`; `abstract_for_doi` returns
  the raw `abstractText` of the first result whose `doi` matches
  (case-folded) and whose abstract leaves text, passing over the
  others; the cache holds it raw, read with `markup_to_text` on return;
  no result list → failure (not cached). The optional `email` parameter
  (registers the address for news) is never sent. Source: the API's
  OpenAPI document `.../rest/v3/api-docs` (records carry a three-letter
  source code: MED, PMC, PPR, ...; no coverage claim made); the
  europepmc.org pages were behind a bot challenge (2026-11-20, not
  read). Rate 5/s is scholar's choice (a forum reply says 10/s or
  500/min). PubMed E-utilities are not added.
- `cache clear --provider europepmc`, `providers limits` (imports
  europepmc), conftest `fresh_rate_limiters` imports it too (#131).
- **Shared search** (#526): `_search(doi, renew=None)` makes the one
  search for both lookups and caches `{"abstract", "pmcid", "asked"}`
  under `doi_key("search", doi=searched_doi(doi))`, the same text as
  `("search", normalized_pdf_doi(doi))`, or, with neither abstract nor
  PMCID (`says_nothing`), under the spelling searched; a renewal that
  says nothing keeps the abstract held, with the new time (declined `"`, failure not
  cached). The query and the answer's DOI comparison use `searched_doi`
  (prefix and end punctuation stripped, case kept), so `https://doi.org/X`
  or `X.` neither misses nor poisons the clean entry (tested). `fetch_abstract` reads an older `("abstract", doi)` entry (via
  `cached_doi_key`, so also under the normalised DOI)
  first (pre-#526 caches), never renews. `open_access_pmcid` renews a
  None PMCID older than `EUROPEPMC_RECHECK_SECONDS` (30 days: PMC
  deposit delays, embargoes); a PMCID found is kept.

## Full texts from Europe PMC (#526)

europepmc.nw `sec:europepmc-fulltext`. Recorded 2026-12-07 for
PMC13763751: PMC `/pdf/` 403 (134-byte page), Europe PMC
`?pdf=render` 403 Cloudflare challenge (never bypassed), REST
`/{PMCID}/fullTextXML` 200 JATS. OpenAPI doc (fetched 2026-12-07 by the
orchestrator, kept outside the repo as `europepmc-api-docs.json`):
fullTextXML = "full text in XML format for the Open Access subset";
only 200 documented; `isOpenAccess`/`inEPMC`/`inPMC` are undocumented
strings (recorded "Y"). So: any non-200 or non-JATS answer = no text.
- `open_access_pmcid_for_doi(doi, answer)`: first result with our DOI
  (casefold), `isOpenAccess == "Y"`, `pmcid` matching `PMC\d+` (it goes
  into a URL path); none -> None, cached in the shared search entry,
  asked again after 30 days.
- `fetch_full_text(doi) -> EuropePMCText(text, xml, pmcid, problem)`:
  cached XML first (no request; text rewritten if missing/stale), else
  PMCID lookup, `_full_text_xml` (client session + limiter, streamed,
  `EUROPEPMC_XML_MAX_BYTES` 50 MB), `read_jats` (root `article`, needs
  `body`), `check_jats_doi` (article-id doi, `normalized_pdf_doi`),
  XML written atomically under `pdf_cache_lock`, then
  `write_jats_text` (as `write_pdf_text`: current if not older than the
  XML, `file_identity` check, 3 attempts). Failures not cached;
  problems are phrases read after "Europe PMC:" (`no DOI`, `no
  open-access copy`, `PMCxxx: HTTP 404`, `PMCxxx: the XML cannot be
  read (...)`, ...).
- XML safety: stdlib `ElementTree`/Expat, no defusedxml (last stable
  0.7.1, 2021). Python docs "XML security": Expat < 2.7.2 may be open to
  billion laughs, quadratic blowup, large tokens; Expat is built into
  the interpreter (dev venv 3.13.13: 2.6.3; pipx on 3.14.4: 2.7.4).
  So `check_document_type` refuses any internal DTD subset before
  parsing (Expat's `StartDoctypeDeclHandler`'s `has_internal_subset`,
  stops at the root; works for UTF-16 too), message `JATS_INTERNAL_SUBSET`;
  Europe PMC's DOCTYPE has none. The 50 MB cap counts decoded bytes.
  Named DTD entities (`&nbsp;`) are unreadable (undefined).
- `jats_text`: title (+subtitle) line, each abstract under "Abstract"
  (unless titled), `Keywords: a; b`, body, `floats-group`, back matter
  (ack, notes, supplementary stay here: body), then `References` + one
  ref per paragraph (label + text; `element-citation` parts
  space-joined, `mixed-citation` as written), then `Appendix` + the
  `app-group`/`app` blocks (their own titles kept; for #547's
  "appendix" place). A `ref-list` is taken from ANYWHERE (JMIR and
  Wiley put it in a body `sec` "References" with no `<back>`, seen in
  two articles of 2026-11-23); a `sec` left with only its heading
  (`holds_text`) gives no paragraph. `alternatives`: table, else MathML,
  else first not left out (an image first no longer hides the table).
  `flat_text` (cells, titles, labels, kwd, mixed-citation) reads like
  the walk: `break`/blocks = space, one alternative. Paragraphs/headings/rows separated by blank lines; labels
  join the next text (`2.1. The functions`, `Table 1 Caption`); table
  rows = `cell | cell` paragraphs (cells KEPT: a name only in a results
  table would otherwise be a false absent); formula: MathML of
  `alternatives`. Left out: other front matter (authors, emails,
  affiliations, dates, licence), `sub-article` (reviews), graphics,
  `alt-text`, `long-desc`, `object-id`, `permissions`. No form feeds.
- `xml_description(xml, with_sha256)` = {source `europepmc-xml`, path,
  pmcid (iterparse, stops at `article-meta`), sha256 via
  `remembered_sha256` when asked}; `cached_full_text_xml(doi)`.
- Not done: PMCID from the failed Unpaywall PMC link (would save the
  search); a fallback when a PDF was had but its text is suspect.
- Tests: loopback server (`europepmc_server` fixture in
  test_europepmc, empties the client's cache; imported by test_pdf and
  test_cli), trimmed recorded search answer (`RECORDED_OPEN_ACCESS`, no
  authors), recorded PMC 403 body (`RECORDED_PMC_403`), synthetic JATS
  `tests/data/europepmc/synthetic-jats.xml` (fictive author Tolvan
  Tolvansson at example.org; the recorded XML holds real e-mails and is
  not in the repo) and `synthetic-jats-body-refs.xml` (no back, refs in
  a body sec, then associated data).

## Abstracts stored as paragraphs (#290)

WoS Expanded gives a multi-paragraph abstract as a list (XML `<p>`s);
the provider joins it since 311e42e (2026-03-03), but older sessions
and pickled WoS cache entries can hold the list. `utils.join_paragraphs`
(utils.nw `sec:abstract-paragraphs`): list/tuple → non-empty parts as
strings joined by `"\n\n"` (`PARAGRAPH_JOINER`, as the provider), empty
→ None, anything else unchanged. Applied by the WoS provider, by
`Paper.__post_init__` (sessions repaired on load, saved back as text,
like `normalize_venue`) and by `clean_paper_text` (unpickled cache
hits skip `__post_init__`). Title/venue/identifiers: not changed (title
feeds the DOI-less id); the calibration tool counts any non-text field.

## Doubtful Abstracts (#287)

A service's abstract field can hold a disclosure statement, a keywords
line, a table fragment, ... Flag, never drop.
- **Check** `scholar.abstract_check.doubtful_abstract(text) -> reason |
  None` (enrich.nw `sec:doubtful-abstracts`; its own module, tangled
  from enrich.nw, stdlib + `scholar.utils` only, so `sessions show` and
  the report do not import providers or the Crossref cache). Order:
  (1) `is_table_of_contents` (front-matter heading at the start, not
  followed by a lower-case word other than "by <Capitalised>", and "Chapter 1"/"Part I"/"1. X" within
  `FRONT_MATTER_CHARS` = 300) → "table of contents"; (2) `DOUBTFUL_OPENINGS`: per kind (the reason
  string) a few regexes matched only at the START of the text, after
  `TEXT_START` (white space, inline tags, footnote marks/quotes, a
  leading "Abstract"; `[` kept); (3) `first_sentence_statement`: the
  first sentence (≤ 300 chars) whose first "is/are (word) available"
  is within `AVAILABLE_WITHIN` = 120 chars, no `;` before it, and whose
  part before "available" names `SUPPLEMENTARY_MATERIAL`
  (supplementary/supplemental material(s)/information/data/file(s)/
  table(s)/figure(s)/appendix/appendices/text(s), or supporting
  information) → supplementary-material note, or names
  `AVAILABLE_THINGS` (data, dataset(s), code, material(s),
  transcript(s), script(s), software, questionnaire(s), protocol(s))
  with "available (up)on (word) request" → data-availability statement
  (the word "supplementary" alone, or a repository alone, is not a
  sign); (4) a statement from (2)/(3) is
  NOT doubtful when `abstract_follows`: later an `ABSTRACT_HEADING`
  (Abstract, Background, Objective(s), Purpose, Introduction, Aim(s),
  Methods; capitalised or caps, after space/punctuation, then `:`/`.`)
  with ≥ 100 chars after it (not for table/reference fragments,
  `NOT_RESCUED`; the TOC returns before); (5) `TOO_SHORT` = "fewer than
  100 characters" (`MIN_ABSTRACT_CHARS`, after collapsing white space;
  `weighed_length`: East Asian wide/fullwidth characters, W or F, count
  `WIDE_CHAR_WEIGHT` = 2, so short complete CJK abstracts pass).
  Kinds of (2): conflict-of-interest statement (incl. disclosure prose:
  Dr/Prof/Professor + 1-3 capitalised names, or "the author(s)", +
  has received honoraria/consulting|speaker|personal fees/grants/
  research support, serves as … editor, is an employee of, reports
  grants/fees), data-availability statement, funding statement ("This
  work was supported/funded by" unless the sentence goes on with "and"
  + one of `STUDY_VERBS` within 200 chars),
  acknowledgements (heading), opens with thanks ("We (would like to)
  thank", "The authors are grateful"), keywords line, author address or
  correspondence ("Correspondence to" needs `:` or a capitalised name;
  a bare "Corresponding author(s)" needs a delimiter),
  supplementary-material note, table fragment ("Table N" not followed
  by shows/lists/presents/summarises/reports/compares/gives/contains),
  reference-list fragment ("References"/"Bibliography" heading, or
  "[1] " with "[2]" within `REFERENCE_ENTRY_CHARS` = 200, so numbered
  paragraphs are not lists). A word that can be a topic ("Disclosure of
  HIV status", "Funding agencies", "Correspondence analysis",
  "Email-based", "Table tennis") is a heading only with `heading()`
  evidence: a delimiter (`: .` en/em dash, ` - `) not followed by a
  lower-case "a"/"an" ("Funding: a key determinant ..." is a topic),
  the end of the text, or a capitalised run-in word from a short
  case-sensitive list. A list
  or tuple is judged joined (`join_paragraphs`); other non-text values
  are not judged. All patterns and thresholds are scholar's own choice.
  `python -m scholar.abstract_check FILE.json ...` (reads the JSON
  only, never the data dir; dedups by paper id; skips hand-given
  abstracts; prints counts by reason, "Stored values that are not text:
  FIELD N" over `TEXT_FIELDS`, and each flagged text's first 80
  characters). Calibration (developer's sessions, scholar's own
  measurements, enrich.nw `sec:abstract-check-calibration`, shapes only,
  no real texts in the repo): first run 2026-11-20, 147,108 abstracts,
  667 flagged (0.45 %), 649 by the floor; its false positives (a
  disclosure or keywords line before a real abstract, numbered-paragraph
  articles) led to (4) and the "[2]" rule. Second run 2026-11-20:
  145,772 judged (36,981 papers without an abstract), 729 doubtful
  (0.50 %): 648 floor, 68 TOC, 6 thanks, 2 COI, 2 supplementary, 1
  keywords, 1 funding, 1 acknowledgements heading; 22 list abstracts.
  The review of PR #294 then narrowed (3), the heading delimiter, the
  table/front-matter/funding/correspondence openings and the floor (CJK)
  for real topics it found. Third run 2026-11-20: 145,772 judged, 724
  doubtful (0.50 %): 647 floor, 65 TOC, 6 thanks, 2 COI, 1
  supplementary, 1 keywords, 1 funding, 1 acknowledgements heading; 22
  list abstracts; against run 2 five dropped, none added (a complete
  Chinese abstract, a supplemental-content sentence before a real
  abstract, and three true TOCs opening "Foreword by <Name>"). After
  it, a front-matter word followed by "by" + a capitalised name is a
  heading again ("Foreword by the editors ... argues" stays prose). Not covered: free-form statements, an
  article's opening paragraph, non-English boilerplate. 10,000
  abstracts of ~1,000 characters take about 0.2 s (the test compares with
  collapsing the white space of the same texts: at most 25 times that).
- **enrich** (`sec:replace-doubtful-abstract`): `needs_enrichment(p,
  fields, judge_abstract=False)`, `enrich_paper(..., judge_abstract=
  False)`, `enrich_papers(..., judge_abstracts=[bool per paper])`.
  Off by default in these; `look_up_papers`/`look_up_decisions` (every
  lookup of a session's records, #845) turn it on, per paper
  `not review.hand_given_abstract(d)` (a hand-given abstract, #258, is
  never judged or replaced). When
  judged, a doubtful abstract counts as missing (further sources incl.
  Crossref/Europe PMC are asked, OpenAlex prefetch includes it); the
  first non-doubtful abstract from a later source replaces it (merge
  into `replace(result, abstract=None)`); else the doubtful text stays
  (a later doubtful text never replaces it). A non-doubtful abstract is
  never replaced. `LookupOutcome` gained `abstract_from` (source whose
  abstract the call stored; dropped when a preprint adoption replaced
  the abstract), `doubtful`, `doubtful_text`, `doubtful_from` (None =
  held before the call), `abstract_adopted` (a preprint adoption
  replaced the abstract) and properties `doubtful_replaced`,
  `doubtful_ending` ("replaced" / "adopted" / "kept").
  `LookupTally.doubtful` counts `(reason, ending)`;
  `doubtful_tally_lines` prints after the abstract tally (also on the
  interrupt path): "Doubtful abstracts (...): N papers." then per
  reason "k replaced by a later source's abstract, j replaced by an
  adopted preprint's abstract, m kept, no better one found"
  (`DOUBTFUL_ENDINGS`), and `DOUBTFUL_KEPT_HINT` (sessions show,
  `sessions set-abstract --replace`) when any was kept. Known costs
  (prose and `enrich` help): a kept doubtful abstract is looked up
  again by every source on every run (WoS/Scopus DOI lookups are not
  cached), as a paper without an abstract is; no cache added. A DOI
  lookup returning another work can replace a doubtful abstract with
  that work's text; `replaced.text` keeps the old text and the source
  is named.
- **Origin** (review.nw `sec:fetched-abstract`):
  `ReviewDecision.abstract_fetched` = `[{"at", "from", "chars",
  "digest", "replaced"}]` (`replaced` = `{"text", "reason", "from"}`
  of the doubtful text it replaced), written by every lookup of a
  session's records (#845) via `note_abstract_origin` ->
  `note_fetched_abstract(decision, source, at, replaced)`.
  On the decision like `abstract_set` (no paper-merge rule): saved only
  when non-empty, old files `[]`, append copy, united by
  `merge_concurrent_changes` and by both folds, not in
  `decision_state`. The stored abstract itself is not copied into the
  record (would double the file), only `chars` and `digest`; the
  replaced doubtful text, when there is one, is kept in full in
  `replaced.text`. `abstract_digest` (sha256[:16]) lets
  `fetched_abstract_source(d)` name the source only while the paper
  still holds that text; old data
  and changed abstracts show nothing. Search ingest records no source
  (the merged paper's abstract provider is unknown there), except for an
  abstract `search --enrich` then looked up.
- **Display**: `review.abstract_doubt(d)` (None for a hand-given
  abstract) is computed when shown, nothing stored. `sessions show`:
  "(doubtful abstract: REASON[, from SOURCE])" after the title
  (`cli.doubtful_mark`), a "Doubtful abstracts: N papers have ...;
  replace one with `scholar sessions set-abstract --replace`." line
  after the summary (both built as `Text` through `paper_line_notes` /
  `print_show_line`, stored strings plain, #286), JSON
  `abstract_doubtful` and `abstract_fetched_from` (each only when set;
  not `abstract_from`, the CSV's column for where a hand-given abstract
  was found); help text names `set-abstract --replace`.
  Report: `doubtful_abstracts_sentence` after the hand-abstract
  sentence (papers counted). Audit table and decisions unchanged (the
  review's `no-abstract` criterion is the reviewer's).

## Currency / Retraction Checks

`crossref.py` checks whether a paper has been retracted, corrected, or
superseded, using Crossref's `updated-by` (Retraction-Watch-backed) and
`relation` metadata. Results are cached per DOI via the shared cache layer,
under the normalised DOI, a 404 under the spelling asked (#851; see
network-cache-ratelimits.md "Keys of a DOI"); Crossref is asked about `bare_doi(doi)`.

- `Paper.updated_by` / `Paper.newer_versions` hold the findings;
  `None` means "never checked", `[]` means "checked, clean".
- `Paper.is_retracted` / `is_corrected` / `is_superseded` are convenience
  predicates; `crossref.currency_status(paper)` reduces these to one word
  (`retracted`/`corrected`/`superseded`/`preprint`/`ok`/`unknown`).
  `preprint` means a deliberately adopted preprint (see versions-copies-renames.md) whose only
  "newer version" is the recorded published DOI — info, not a warning.
- `scholar verify "<session>"` reports per-paper status (with `--json`);
  `scholar enrich "<session>"` warns on issues as a side effect. Both
  persist the findings back to the session.
- A failed check (any `fetch_currency` failure) leaves the paper
  unchanged, so `updated_by` stays None ("never checked"). Both commands
  count failures per reason (#259, crossref.nw
  `sec:crossref-check-failures`): `noting_failures(counter, callback)`
  wraps `annotate_papers`' progress callback (read right after each
  lookup; `annotate_papers`' signature is unchanged, so stand-ins keep
  working) and `check_failure_lines` prints "Crossref check failed for
  N papers (not checked in this run):" (true also for a paper whose
  earlier result is kept after a failed re-check) + `crossref: reason
  (n)` + `network.RUN_AGAIN_HINT`; enrich after its currency line,
  verify on stderr (JSON stays pure). The run never aborts.
- One work added by hand (#954, crossref.nw `sec:currency-words`):
  `work_by_doi` (`sessions add --doi`, the tool `add_work`) checks it with
  `checked_work(paper)` -> the paper with its notices and one sentence
  (`currency_words`: every status is said, also "Crossref has no retraction,
  ..." and "Not checked ...: reason"); the work is added all the same. At
  most one Crossref request, none when the abstract was asked for there, also
  when that failed: the lookup's `outcome.failed["crossref"]` is then the
  reason, and nothing is remembered, so a later add asks again. A
  held work repeats its record's finding, unasked. Records of a search are
  not checked on the way in.
