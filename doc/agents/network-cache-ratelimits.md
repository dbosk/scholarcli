# Network, caches and rate limits

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Network: proxy and User-Agent

`network.py` (`network.nw`, chapter `ch:network`) owns the route and the
identity of every request scholar makes itself (searches, metadata
lookups, full-text downloads). Not the model calls: those are made by
the `llm` package and its plugins, which never pass through
`network.get`/`new_session`, and the proxy is passed per request, never
put in the environment, so `--proxy`, `SCHOLAR_PROXY`, the `proxy`
setting and scholar's User-Agent do not reach them. By design (#848,
maintainer 2026-12-20): the proxy is there to reach publishers from a
campus address (IP-granted subscriptions, Scopus's view); model calls
are not publisher requests and stay out of it. Which proxy variables the
plugins honour is unverified (their code not read): make no claim.

- **Route**: global CLI option `--proxy URL` (stored by
  `network.set_proxy`, called by the app callback on every invocation)
  wins over `SCHOLAR_PROXY`, which wins over `proxy` in the
  configuration file (`configuration.md`; source `"proxy in <file>"`);
  the CLI callback pins the answer for the command (`pin_proxy`, reset
  by `set_proxy`, and by `unpin_proxy` when the command ends), so a file edited mid-run cannot switch the route;
  with none of them, requests' own
  `HTTP(S)_PROXY`/`ALL_PROXY`/`NO_PROXY` handling applies. The proxy is
  passed per request (`proxies=`), because requests lets the environment
  override a session's `proxies` attribute. The callback validates the
  URL (scheme http/https/socks4/socks4a/socks5/socks5h, a host, PySocks
  for SOCKS) and exits 2 on a bad one, since a broken proxy would
  otherwise make every provider silently return nothing. Recommend
  `socks5h://` (DNS at the proxy).
- **Identity**: `scholar/<version> (+https://github.com/dbosk/scholarcli)`,
  overridable by `SCHOLAR_USER_AGENT` (else `user_agent` in the
  configuration file). No email in it on purpose: the
  UA goes to every host (publishers included); OpenAlex/Crossref/
  Unpaywall get `SCHOLAR_EMAIL` via their own parameters. A
  caller's own User-Agent header is kept (arXiv's `arxiv.py/...`;
  DBLP's own `DBLP_USER_AGENT` is gone, #120). Never imitate a browser
  on scholar's own: bot checks (Cloudflare challenges, login pages) are
  a stopping point, not something to work around. One exception, the
  person's (#628, #843): the setting `pdf.retry_user_agent`
  (`SCHOLAR_PDF_RETRY_USER_AGENT`) for every download of scholar, or
  `pdf fetch --user-agent STR` for one run (wins), tries a link refused
  by a plain 403 once more with that agent, publisher hosts only
  (`download_pdf`, `resolve_doi_landing` read the run through
  `pdf.download_run`; no API code does; enrichment.md "A User-Agent for
  one more try"); `SCHOLAR_USER_AGENT` stays global (both argued in
  network.nw "The identity" intro).
- **Applying**: `network.get(url, **kw)` and `network.post` wrap
  `requests.get`/`post` (so tests that patch those still intercept); `network.new_session(retry)`
  returns a `ScholarSession` (S2, Crossref, Unpaywall, the arXiv client's
  `_session`); `network.configure_pyalex()` sets pyalex's User-Agent and
  wraps the private `pyalex.api._get_requests_session` (warns if a
  pyalex release removes it while a proxy is set). Every provider uses
  these, `DBLPProvider` included (search pages and probe call
  `network.post`, #94).
- **Downloads speak HTTP/2 where the server takes it** (#838, network.nw
  `sec:http2`): `network.get_over_http2(url, **kw)` = `get` on a session with
  `Http2Adapter`; only `pdf.paced_get` uses it (downloads and the publisher's
  page), the APIs stay on `get` and sessions. Why: Springer answers HTTP/1.1
  with a check page (status 200, "Client Challenge") and HTTP/2 with the PDF,
  whatever the User-Agent but a browser's (table in the section, issue 838).
  One TLS handshake offers `h2` and `http/1.1` (ALPN), the server picks;
  scholar's own name, urllib3's own TLS settings: never add a browser's
  fingerprint. urllib3 makes the connection (proxies of all
  schemes, certificates, timeouts as before) and `SpeaksHttp2`, mixed into
  the pool's `ConnectionCls` by `speaking_http2`, hands the socket to
  `httpcore.HTTP2Connection` when `h2` was picked; otherwise it is urllib3's
  HTTP/1.1. So redirects, hooks, cookies, `RedirectRefused`, errors are
  requests'. Rejected: httpx (its SOCKS handshake has no timeout: a dead
  tunnel hangs for ever, measured; no socks4; `socks5` resolves at the
  proxy), `urllib3.http2` (no proxies, no HTTP/1.1, whole body in memory),
  the `curl` program. Protocol errors become urllib3's `ProtocolError`
  (`http2_errors`). GET only (no body is sent). httpcore and h2 are imported
  at the first download. **Without h2** (an upgrade without dependencies;
  httpcore alone would raise RuntimeError) `http2_is_installed()` is False and
  the plain adapter is used, with one debug line. **Failing before any
  answer** (reset, GOAWAY, closed: `Unanswered`) gives one more try over
  HTTP/1.1 in `Http2Adapter.send`, so of the failed hop only, after
  `again(url)` (`paced_get` passes `pace_host`) and a debug line; never after
  the head of an answer of any status, nor after a timeout. **A goodbye**
  (GOAWAY NO_ERROR after the head of an answer) is kept from h2, which takes
  no frame after one, by `TlsStream.handed_on` (whole frames only), so the
  answer comes in whole as over HTTP/1.1; `leaving` and `is_connected` keep
  urllib3 from using that connection again (httpcore closes the socket by
  itself, and polling it raised ValueError out of a whole run). Anything else
  httpcore or h2 raise becomes `ProtocolError`, without a second try. Keep
  `if pool.scheme == "https"` in the adapter: `recorded_hosts` sends https
  requests to a plain server, so after a change here run its classes in
  test_pdf too. urllib3 is named in pyproject (2.2.3 is the lowest that
  TestHttp2 passed with; 2.0.7 fails). Tests: conftest's `tls_hosts` (`TlsHosts`,
  cache.nw `sec:tls-hosts`): one local port that is TLS hosts of any name in
  `TLS_NAMES`, SOCKS5 and CONNECT proxy; `versions`, `answer(version, host,
  path, headers)` (status None: fails before an answer), `requests`,
  `tunnels`, `silent`, body class `BreaksOff(body, how)` with `how` reset,
  goaway, closed or aborted, and `SaysGoodbye(body, code)`, sent whole with a
  GOAWAY in it.
  A test that stands in for a download patches
  `scholar.pdf.network.get_over_http2` (or `HTTPAdapter.send`, which still
  sees every request), not `requests.get`.
- **A key stays with its service** (#992, network.nw
  `sec:keyed-redirects`, with the table of what each request carries):
  `request_options` adds a response hook, before the caller's own, that
  raises `RedirectRefused` (a `RequestException`, not a
  `ConnectionError`, so nothing retries it) when a request with a key is
  redirected to another host, port or scheme (requests'
  `should_strip_auth`; http to https at the standard ports goes on).
  Never pass a key past `network.get`/`post`/a `ScholarSession`. A key is
  any header not in `KEYLESS_HEADERS` (so a new provider's is covered; the
  list has only what is sent today, and a new harmless header such as
  `Range` must be added there), except an `Authorization` that requests
  makes itself from a login in the address or the user's `.netrc`
  (`logins_requests_sends`), or a parameter in `params=` named as in
  `KEY_NAMES` (not one in the URL itself: a PDF link's `token` is the
  publisher's; the registry tests fail for a provider with another name).
  Without a key redirects are followed as before (downloads, login hosts
  and their cookies). The text names the two
  hosts by scheme, host and port only and what was taken for a key by name
  ("(header x-api-key)"), and is the recorded reason of the
  search or lookup (`request_failure_reason` passes it on). Tests:
  conftest's `two_servers` (`RedirectingServer`), and
  `TestKeysStayWithTheService` (providers.nw) over the registry: search,
  lookup, citations, health check; a provider without a key goes in
  `KEYLESS_PROVIDERS`. snowball has httpx clients of its own, which
  follow no redirects.
- **A redirect that leads nowhere is a failure** (#1007, network.nw
  `sec:redirects-that-end`): `refuse_a_dead_end`, a response hook that
  `request_options` adds (`hooks_on_redirects`: the key's hook, this one,
  the caller's own), raises `RedirectToNowhere` for a final 3xx (one that
  requests' `get_redirect_target` finds no address for: no or an empty
  `Location`, a 300, a 304), since `raise_for_status` accepts it and its
  body was read as an empty answer. It and `RedirectRefused` are
  `RedirectFailed`, a `RequestException` that nothing repeats as such;
  catch the base class. The reason is "https://HOST redirects to nowhere
  (HTTP 302)", never the full address. A caller with
  `allow_redirects=False` gets the answer itself; none in scholar does
  that or sends conditional requests (a 304 would then be an answer, not a
  failure). Tests over the registry: `TestRedirectsToNowhere`
  (providers.nw).
- **Log lines of urllib3**: at `-vv` it logs every address (IEEE's
  `apikey`), so `redact_record` filters its loggers (`URLLIB3_LOGGERS`)
  through `redact_secrets`.
- **Reporting**: `scholar providers check` prints `Route: direct` or
  `Route: proxy <scheme://host:port> (<source>)` (credentials redacted)
  above the table; `--show-ip` adds the exit IP from api.ipify.org (only
  on request; skipped with `--offline`).
- Not done: per-provider proxy selection (e.g. only Scopus and PDF
  downloads through the tunnel).
- **Identifiers in URL paths** (#304): never paste a DOI or id into a
  URL; a `#` cut it at the fragment, a `?` started a query. Query
  strings go to `requests`/the client as a mapping. One encoder,
  `network.quote_identifier` (network.nw `sec:identifier-in-path`):
  encodes `# ? %`, space, C0/DEL, non-ASCII, `< > " { } | \ ^`, the
  backtick and `[ ]`; keeps `/ : @ ! $ & ' ( ) * + , ; =` literal. Rule:
  an identifier that worked before goes out exactly as before (DOI
  Handbook 4.7 would encode an inner slash, Crossref says not to;
  scholar always sent it literal). Used by
  `providers.s2_paper_url(paper_id, relation=None)` (DOI lookup,
  citations/references, `pdf.resolve_doi_s2`) and
  `pdf.doi_resolver_url(doi)`. `pdf.extract_doi` decodes a pasted
  doi.org URL once (`...CO;2-%23` was sent as `%2523`); a raw DOI is
  never decoded. The PDF cache key `get_cached_doi_pdf_path` stays
  unencoded (never requested). Already encoded, left as they were:
  Crossref and Unpaywall (`quote(doi, safe='')`, the `%2F` form is
  answered), OpenAlex (pyalex `quote_plus`s the whole
  `https://doi.org/...`; a space becomes `+`, unchecked whether
  OpenAlex reads it as a space), Europe PMC, IEEE, WoS, Scopus (query
  parameters), arXiv (library). Tests: conftest's `request_targets`
  (loopback stand-in for named hosts, rewrites in `HTTPAdapter.send`,
  keeps raw request targets; `paths()`/`queries()` decode),
  `awkward_doi` (`10.5555/a#b?c%d e<f>g`), and request lines pinned to
  what the code before #304 sent (`TestDoiInRequestPaths`).

**No browser or viewer in a test** (#752, cache.nw
`sec:no-browser-in-a-test`). `block_network` sees only the test's own
sockets; a browser or a PDF viewer is another program. The autouse
`block_viewers` fixture replaces `webbrowser.get`, `open`, `open_new`,
`open_new_tab` and `scholar.pdf.open_pdf` with stand-ins that note the
URL or file and answer `False` (a browser that did not start; no
raise, which a Textual action or the TUI's PDF thread would lose), and
fails the test at teardown naming them. Textual's `App.open_url` goes
through `webbrowser.open` (driver.py, 8.2.8), so it is covered. A test
that needs a browser puts its own stand-in in place in the test
(tui.nw's `browser(monkeypatch)`, `pdf_seams`); it runs after the
autouse fixture and wins (`test_a_tests_own_stand_in_comes_first`).
A binding of the real `open_pdf` made before the fixture (tui.py's
top-level import, unused; test_pdf.py's star import) is caught one
level down: the fixture also replaces `scholar.pdf.subprocess` (used
only by `open_pdf`) with a namespace whose callables (`run`, `Popen`,
`call`, `check_call`, `check_output`, ...: every callable but the
exception classes, #756) note the command and raise `OSError` (so
`open_pdf` answers False), the constants and exception classes being
`subprocess`'s; a test's `patch("scholar.pdf.subprocess.run")` lands on
the namespace and wins (TestOpenPDF,
`test_a_binding_made_before_the_guard_is_caught`). Conversely, a test
that replaces `subprocess.run` globally (`patch("subprocess.run")`) no
longer reaches `open_pdf`, which sees the namespace: such a test must
replace `scholar.pdf.subprocess.run`. Hand-built `webbrowser`
controllers (`webbrowser.BackgroundBrowser("x").open(url)`, around
`get`) are refused too: every controller class of `webbrowser` that
defines `open` (BaseBrowser, GenericBrowser, BackgroundBrowser,
UnixBrowser, Konqueror in 3.13; read from the module) gets the
refusing `open` (#756: a guard rather than a grep test of src/scholar,
which would miss libraries and tests). Editors: the fixture replaces
`click._termui_impl.Editor.edit_files`, where `click.edit` (text or
files) starts `$VISUAL`/`$EDITOR` (click 8.5.1), noting
`editor <file>`; `click.edit(text)` then answers None, an editor quit
unsaved. Tests that stub `click.edit` / `notes.click.edit` replace it
above that and win. `rq` without a question calls `click.edit` since
#759 (before, `typer.edit`, which typer 0.29.2 lacks). The failure message reads "test
tried to open a browser, a viewer or an editor". Not covered:
Windows's `os.startfile` branch; a TUI PDF thread (`open_paper_pdf`,
a daemon thread that imports `open_pdf` when it gets there) that runs
after its test ended. Integration tests are not exempt.
Guard tests compare the last dotted part of `__module__` with
`conftest` (`tests.conftest` under `--import-mode=importlib`).
`test_a_test_that_opens_something_fails` runs three tests without
stand-ins (`B` in the review TUI, `open_pdf`, `click.edit` with
`EDITOR=true`) in a subprocess (`BROWSER=true`, `-rE`) and expects an
`ERROR` line for each (not the closing count, which a warning
changes), naming the DOI's page, the file and the editor's file.
Found with a logging browser:
`BROWSER="log.sh %s"`, the script appending `$PYTEST_CURRENT_TEST` and
its argument to a file.

## Caching

Search results are cached to avoid redundant API calls:

- **Storage** (#612): one SQLite file per cache, `<name>.sqlite` in
  `~/.cache/scholar/` (`SCHOLAR_CACHE_DIR` overrides), table
  `entries(key TEXT PRIMARY KEY, value BLOB, written_at TEXT)`, value
  pickled. WAL mode, `synchronous=NORMAL`, busy timeout
  `CACHE_BUSY_TIMEOUT` (60 s), autocommit connections opened with
  `check_same_thread=False` plus an RLock per cache.
- **Expiration**: never (manual clearing only).

CLI commands:
```bash
scholar cache info   # Show cache statistics, old and unreadable files
scholar cache clear  # Empty the cached results (keeps LLM caches)
scholar cache clear --include-llm  # ... and the LLM synthesis caches
scholar cache path   # Print cache directory
```

**The cache object** (cache.nw `sec:persistent-cache`). `load_cache(name)`
returns a `PersistentCache(name)`, a `MutableMapping`, and does no I/O.
The store opens on first use, at the directory `SCHOLAR_CACHE_DIR` names
at that moment (it reopens when the variable or the pid changes, so each
test gets empty caches; after a fork the inherited connection goes to
`INHERITED_CONNECTIONS` and is never closed in the child). A lookup on a
cache with no file is a miss and creates nothing, so a DBLP-only search
never opens `openalex.sqlite` (tested by recording `sqlite3.connect`).
Reads go through a per-process memo (unbounded on purpose: it holds only
what the process touched, and keeps dict semantics: `cache[k] is
cache[k]`, in-place changes seen in-process). `__contains__` is a lookup,
so `k in cache` is true exactly when `cache[k]` succeeds. Nothing on a
search or lookup path iterates a cache; `len`/iteration list keys only.

**Writes** are write-through: each assignment is one upsert transaction
(later write wins; `write_many` batches in one `BEGIN IMMEDIATE`). A
write that fails (busy past 60 s, disk full) keeps the entry in memory
and in `_unwritten`; `flush()` (called by `save_cache` and the exit hook
`save_all_caches`) retries. A value that cannot be pickled is left out
of its batch with a warning (the rest is written) and kept in memory
only, never retried; `changed` is true until no
write is pending. `save_cache(name, plain_dict)` writes the dict in one
transaction. A value changed in place after assignment is seen by the
process (memo) but not stored: the store keeps answers as the service
gave them (enrichment may fill fields of returned papers; audited, none
needs persisting; `clean_paper_text` copies). Reassign to persist (the synthesis
does).

**Keys** (`encode_key`): compact JSON (`ensure_ascii`, no spaces) of
`str`, `int` (not `bool`), `None` and tuples of them (exact types);
anything else is a `TypeError`. `decode_key` gives tuples back. Equal
keys give equal text, also across processes (tested with another
`PYTHONHASHSEED`).

**Keys of a DOI** (#851, cache.nw `sec:doi-key`). Every cache that
keeps a service's answer about a DOI keys what was *found* by
`doi_key(*prefix, doi=doi)` = prefix + `Paper._normalize_doi(doi)` (lower case, blanks
and resolver prefix off; a trailing `.` is kept: the DOI Handbook 2025
4.3.3 lets the registrant choose the suffix's code points, 4.3.4 folds
only A-Z; 4.3.1 gives the structure, prefix / suffix, so a resolver URL
is no part of the name; blanks are dropped as copy residue, our choice,
not the Handbook's, which admits spaces). Users:
Unpaywall `("oa",)`, Crossref `("currency", 2)`, `("abstract",)`,
`("bibliographic",)`, Europe PMC `("search",)` (of the DOI it searched,
`searched_doi`, which drops end punctuation) and its pre-#526
`("abstract",)`; the providers' `get_paper_by_doi`: S2 `("doi",)`,
OpenAlex (and its source-pinned kin) `("doi", CACHE_VERSION)`, IEEE
`("doi",)`, arXiv `("doi",)`, with S2's and OpenAlex's
`prefetch_dois`, OpenAlex's `_work_locations` `(kind, CACHE_VERSION)`,
and S2's `_get_related_papers` (key shape kept: `(relation,
"DOI:<doi>", limit)`, through `form`; an id that is no DOI keeps its
key). WoS and Scopus
cache no DOI lookup. **An empty answer (`None`, `[]`) answers only for
the spelling it is filed under**, `(*prefix, bare_doi(doi))`: nobody has
checked that the services match DOIs without regard to case, so a shared
miss could hide a paper. For a lower-case spelling that key is the
shared one, so the *reader* decides by the value: an empty entry there
answers only when the lower-case spelling is asked. No marker in the
key: it would not cover the misses already cached. Empty also means "a
record without an abstract / such a location", which the entry cannot
tell from a 404; that costs one request more per further spelling.
One pair of functions does it, no client decides for itself:
`cached_doi_key(cache, *prefix, doi=doi)` reads (shared key first, so a
hit wins over any miss, then the spelling asked, which also finds the
entries from before #851) and `remember_doi_answers(cache, {prefix:
answer, ...}, doi=doi)` writes, in one transaction; an empty answer
never replaces a found one. So a fresh S2 citation or reference list
that comes back empty is returned to its caller (`sessions chain`), but
the cache keeps the list found before, and readers that do not ask
afresh still get that one. `miss=` says what is empty (Europe PMC's
`says_nothing`: neither abstract nor PMCID), `form=` places the DOI in
the key. IEEE's correction of a wrong cached work writes in place, on
purpose. An old entry under `https://doi.org/...` was the answer to that
string as sent (often a 404) and is never looked for. An old entry
under another spelling than the one asked is not found (no lookup
iterates a cache). The client asks the
service about `scholar.bare_doi(doi)` (blanks and resolver prefix off,
case kept), so an answer filed under the normalised DOI is an answer
about that DOI; S2's `s2_doi_id` uses it too.

**Damage.** A file SQLite calls corrupt or not a database
(`SQLITE_CORRUPT*`/`SQLITE_NOTADB` via `sqlite_errorname`) makes the
cache memory-only for the run, one warning, file never written. Other
SQLite errors are warned and passed (read = miss, write kept for
`flush`). A value that cannot be unpickled is a miss with a warning; the
row stays until a fresh fetch overwrites it.

**Old pickle files** (cache.nw `sec:cache-migration`). At a cache's
first use per process, `<name>.pkl` and `<name>.pkl.unmerged-*` (newest
first, then the `.pkl`; skipped when the store cannot be opened, before
the pickle is read) are imported with `INSERT OR IGNORE` (the store
wins) in batches (`IMPORT_BATCH_ROWS` 5,000 / `IMPORT_BATCH_BYTES`
64 MB per transaction, so a failed import keeps what it inserted and
the next one inserts the rest; a `TRUNCATE` checkpoint at the end),
under `file_lock` on the `.pkl` (the old version's save lock;
`CACHE_MIGRATION_TIMEOUT` 30 min, notices every 30 s; past it the import
is skipped with a warning), then renamed `<file>.migrated-<UTC time>`,
never deleted by scholar. The rename comes first, then the renamed
file's identity (dev, inode, size, mtime) is compared with the one
read: a file written in the pickle's place meanwhile is renamed on to
`<name>.pkl.unmerged-<UTC time>` and imported next time (a check before
the rename left a window); a file deleted meanwhile (by a clear) is an info line, other
rename errors a warning: nothing from the import reaches the lookup.
A file over `IMPORT_NOTICE_SIZE` (50 MB) is announced at WARNING (the
CLI's level), naming it and its size. The import loads the whole
pickle: several times its size (2x RSS on the real arxiv.pkl in #612,
3x to 13x in allocations on synthetic data, `sec:cache-memory`), so the
first command of the new version should run alone (said in
`cache --help` and `cache info`). An older scholar (pipx
copy) keeps writing `<name>.pkl`: one started after the migration writes
only its own fetches; one running during it loaded the whole old cache
and its exit save writes all of it back as a new `.pkl`, which the next
first use imports again (one more large import; store wins on shared
keys). One saving during an import waits 60 s for the lock, then
writes without it (old warning "writing without the lock"); the import
sees the changed file and makes it an unmerged file for the next first
use. The lock notices end with `MIGRATION_LOCK_HINT`, which carries its
own "; " (file_lock appends the hint as it is). An unreadable `.pkl` is left and warned about.

**Clearing** (`clear_cache`, cache.nw `sec:cache-clear`) empties each
selected store with `DELETE FROM entries` (never unlinks an open
database: sqlite.org howtocorrupt 2.5), then `VACUUM` with busy timeout
0 and `wal_checkpoint(TRUNCATE)`: a writer elsewhere makes the VACUUM
fail (warning, file not shrunk), a reader makes the checkpoint report
blocked (warning; the file shrinks at a later checkpoint, the last close
does one). It deletes the cache's `.pkl` and unmerged files (under the
`.pkl` lock), empties registered caches' memos, keeps `*.migrated-*`
and unreadable stores (warning). It waits for each `.pkl` lock as long
as an import may take (`CACHE_MIGRATION_TIMEOUT`, with notices) and
skips the cache with a warning past it; a store busy past the busy
timeout is left with a warning too; a skipped cache's memory in this
process is kept. Returns the number of caches cleared;
the CLI prints "Cleared N cache(s)." `cache clear` keeps the `llm_*`
caches (`is_llm_cache`, `llm_cache_names()`) unless `--include-llm`.
`--provider NAME` (repeatable; registered providers plus `crossref`,
`europepmc`, `unpaywall`; unknown exits 2; not with `--include-llm`).
A process running during a clear keeps serving its memo, but writes only
what it fetches afterwards.

Failed writes leave no open transaction: `roll_back` ends one only if
SQLite has not (after `SQLITE_FULL` it may have; a `COMMIT` failing with
`SQLITE_BUSY` leaves it open), so the warning names the real error.
`PersistentCache.update` writes its entries in one transaction (the
Crossref client writes its three per DOI so). `flush` looks at the
directory before copying `_unwritten`, so a move forgets them.

**Statistics** (`get_cache_stats`): entries counted with SQL per store
(fetch-meta side entries excluded by their key prefix), no import, no
value loaded; sizes of stores and `-wal`; lists `pickle_files` (not
imported), `unmerged_files`, `migrated_files`, `unreadable_stores`
(only for errors `store_is_unreadable` accepts; other errors are a
warning and a count of 0),
which `cache info` shows with hints (`OLD_CACHE_FILE_ROWS`/`_HINTS` in
cli.nw).

The cache directory also holds `withheld-answers/` (#422, the raw
answers of classifier batches that withheld papers, mode 0700, 20 files
at most: `doc/agents/llm-screening.md`) and `locks/`; `cache clear` and
`cache info` look only at top-level cache files.

Not covered: a cache directory on a network file system shared by
several machines (WAL needs one host).

Measured (synthetic, `doc/eval/cache-memory/measure.py`): adding one
entry and saving, old design 62 MB / 340 MB peak allocations for a
10.6 / 53.1 MB pickle, the store 12 kB and 2 ms at both sizes.

The keyed REST providers cache manually (search wrapper +
`_search_uncached` returning `(papers, cacheable)`) instead of via
`@cachedmethod`, so a rate-limited or errored empty result is never
frozen into the persistent cache.

**Doubtful zeros** (#453, providers.nw `sec:doubtful-zeros`). Every
provider's `search()` asks `serve_from_cache(provider, key)` before
answering from its cache (S2, OpenAlex and the source-pinned ones,
DBLP, WoS, IEEE, arXiv, HAL, Scopus's two keys; not S2's snippet
search nor `openalex-semantic`, which are ranked and never retried).
It is False when the key is absent, inside `refreshing_cache()` (a
ContextVar context manager: no search answers from the cache, fresh
answers are cached as usual; `sessions retry --zeros` uses it), or
for a doubtful cached zero. A cached zero without a total, of a provider
that reports totals (`reports_totals`: has `last_total`, not
`RANKED_LIST`), is doubtful and asked again once (#921: false zeros were
cached so); HAL's false zeros were cached with total 0 and
only `scholar cache clear --provider hal` removes them (DBLP's are under
the old search's key, which nothing reads, #94). A provider with a declared daily quota
(`has_daily_quota`: `LIMITS.daily`; only IEEE today) gets two rules:
`cache_answer` does not store an empty answer when
`limiter.quota_doubt()` gives a reason (sets `last_not_cached`, logs
"<name>: zero not cached: <reason>"; the answer is still a zero, not a
failure), and a cached empty answer whose fetch day (from the side
entry's `fetched_at`) has a remembered refusal is not served
(`doubtful_cached_zero`; warning "cached zero not used, asking
again"). An entry without `fetched_at` is served as before. Keying on
the refusals alone would have reached S2 (many 429s a day). The lookups by
DOI keep their answers through `remember_lookup(provider, answers, doi=)`
(#465, `sec:doubtful-misses`): the same rule, but a doubtful miss counts as
a failed lookup (`last_lookup_error` "no record found, but <refusal>"), so
enrichment advises to run again. Unpaywall declares a daily limit and keeps
its misses by itself: only a 404, no empty page. A miss kept before #465 has
no date and stays. A doubted
zero is not removed from the cache (writes never remove entries); it stays doubted
while the refusal of its day is remembered. `start_answer` resets
`last_not_cached`; one that the provider set before `cache_answer` is what
the answer lacks, is kept with it as the fact `lacks` and comes back with
the cached answer (#934). `search_provider` copies it to
`SearchResult.not_cached` (`provider_not_cached`, str or None), the
session keeps it on `SearchRecord.not_cached` (saved only when set).

## Rate Limits and Quotas

`ratelimit.py` tracks provider rate limits and quotas **persistently
across CLI invocations** — necessary because e.g. IEEE allows only 200
requests/day and each `scholar` run is a fresh process.
Searches fetch everything by default (#301, see Search Limit), so one
broad IEEE search (200 requests of 200 records) can spend the day, and
every OpenAlex page counts against its budget; the large-total notice
appears while such a search runs.

PDF downloads acquire no limiter, but for hosts that publish a rate:
Zenodo (#732, pdf.nw `sec:pdf-host-limits`; `enrichment.md`, "Zenodo's
guest rate"): group `zenodo`, one request per 3600/1999 s (guests: 60
a minute, 2000 an hour, developers.zenodo.org), every request and every
redirect hop to `zenodo.org` paced (`paced_get` + a requests response
hook), 429s and `X-RateLimit-*` headers recorded. What else bounds
downloads is the per-host cap of `pdf fetch --missing`'s parallel
downloads (#674: one connection per host, arXiv's domain as one host,
four in all; `enrichment.md`, "Downloads at once"); both apply. No
pause between two downloads from another host: arXiv's robots.txt
`Crawl-delay: 15` is not applied (left open).

- Providers declare limits as class attributes read via `getattr`:
  `LIMITS = Limits(per_second=10.0, daily=200)` (IEEE), plus optional
  `QUOTA_GROUP` for providers sharing one API budget (the eight
  OpenAlex-backed providers share group `"openalex"`).
- Providers bracket each HTTP request with `limiter.acquire()`
  (paces, counts, raises `RateLimited` when the budget is spent) and
  `limiter.record_response(response)` (429 → cooldown honoring
  `Retry-After`; syncs `X-RateLimit-*` headers, which is how Scopus's
  weekly quota is tracked). IEEE additionally decodes Mashery
  `X-Mashery-Error-Code` 403s: `ERR_403_DEVELOPER_OVER_RATE` = daily
  quota spent (marks the day exhausted), `OVER_QPS` = transient.
- State: one JSON file per quota group in
  `$SCHOLAR_DATA_DIR/rate_limits/` (data dir, NOT the cache dir —
  `scholar cache clear` must not erase quota memory). Written
  atomically on every change; fail-open on corruption. Every
  read-modify-write (`acquire`, `record_limit_hit`, the header sync)
  runs in `RateLimiter._exclusive`: the limiter's `threading.RLock`
  plus `utils.file_lock` on the state file (`.<group>.json.lock`), so
  threads and processes take turns and no count is lost (#148). The
  locks are never held across a sleep: `acquire` loops (lock, load,
  refuse/pace check, stamp+save or unlock-sleep-reload) and waits again
  if someone else stamped while it slept. Stamps are wall-clock
  (`_now`), shared across processes; a stamp in the future (the clock was
  set back) costs one interval, never more (#933). `acquire()` returns the stamp it
  paced against (the previous request's, any thread or process; None
  if none), read under the lock; only S2's throttled-key test uses it
  (#441). `acquire(limits=...)` assigns `self.limits` under the lock,
  on every turn of its loop: S2 lookups (anonymous, key throttled) and
  searches (keyed) may run in two threads, and an assignment before
  the call let one thread's rate pace the other's request (an
  anonymous lookup at 1.11 s). Daily quotas
  bucket on the UTC calendar day and self-correct via the provider's
  own rejection if the guess is wrong.
- Refusals (#453, `sec:ratelimit-refusals`): `record_limit_hit` keeps
  `state["refusals"]`, `[time, reason]` pairs, the latest of each UTC
  day for the last `REFUSALS_KEPT` (32) days, for an `exhausted_daily`
  rejection or with `refusal=True` (`record_response`'s 429); not for
  IEEE's `OVER_QPS` (slow down only). They outlive the cooldown.
  `quota_doubt(at=None)` -> reason or None: the latest refusal on the
  UTC day of `at` ("daily quota exhausted (IEEE) at 15:05 UTC"), else,
  when `at` is today, the reason of a quota `_availability` that says
  no (e.g. "daily quota spent (200/200 requests)"). No STATE_VERSION
  bump (absent list = no refusals); `providers limits --reset` clears
  it. Intended cost: one transient IEEE 429 doubts all that UTC day's
  zeros (one request per doubted cached zero per run that day; ends
  with the day).
- `search_provider()` (`scholar.py`, behind `Search.execute` and
  `rq`) pre-checks `check_available()` and **skips** a blocked
  provider with one `logger.warning`; its `SearchResult` has no papers
  and `error="skipped: <reason>; resets <time>"`, so it is recorded
  as a failed search and never overwrites an answered record (#165).
  Not for a cooldown a search waits out (`RateLimiter.may_wait_out()`,
  which `sessions retry` asks too): at most `LONGEST_COOLDOWN_WAIT` (60 s;
  never a quota), `COOLDOWN_WAITS` = 2 times a search, any provider
  (#928, #930, `sec:ratelimit-waiting`). **The wait is in `acquire()`**,
  in the place of the refusal, told in one line, and only within
  `waiting_out_cooldowns()`, which `search_provider` alone opens; so a
  cached answer does not wait, and lookups, citations, the preprint
  fallback, the TUI and `scholar mcp` give up at once. New code that runs
  a person's search calls `search_provider` (`sessions check` does);
  code that runs one for a model or a screen must not wait: wrap it in
  `giving_up_at_once()`, as Scopus's view probe and the `SearchDesk` are.
  It holds for a search that begins inside the block too (`_GIVES_UP`: the
  search's own `waiting_out_cooldowns()` does not undo it), and then S2's and
  DBLP's loops leave at the first 429 (`longest_wait()`).
  A provider without a retry of its own sends through
  `limiter.send(request, record=...)` (WoS, Scopus, HAL, IEEE) or
  `OpenAlexProvider._asked` (`pyalex` raises): a refusal (429, IEEE's
  OVER_QPS) is sent again after a waited cooldown, so 3 requests and
  122 s at most. S2 and DBLP keep their own 4 attempts and are not
  repeated on top (14 s, 180 s with `Retry-After: 60`; a longer one ends
  the search at once, DBLP's too). `SearchRequests` counts what a search
  sent: refused with nothing sent reads `skipped: ...`.
  Searches of one process share the patience: a limiter waited for twice
  without an answer since (`_waits_in_vain`, set back by `answered()`,
  which `record_response` calls for a status below 500 but 429, and `_asked` and
  arXiv's client for their libraries) is not waited for again, so
  `-p openalex,preprints` and a `sessions retry` of fifty records wait
  twice for a limiter, not twice for each search. A request that passes
  several limiters asks each `let_through()` before any counts it.
  A quota that outlasts the cooldown is what `_availability` reports
  (Scopus's 429 with nothing remaining), so it is not waited for.
  The search still exits 0 (as when every provider fails).
  `providers check` reports `quota exhausted`
  (yellow, exit 0) from persisted state without burning a probe.
- A caller's own bounds (#914, `sec:ratelimit-guard`):
  `guarded_requests(guard)` (a ContextVar) has every `acquire()` in the block
  ask `guard.refusal(status)` after the limiter's own checks, and refuse with
  the words it gets (`RateLimited`, no cooldown, nothing persisted);
  `guard.made(name, cost)` hears of each request let through, repeats too
  (`send`, `_asked`). Asked in `acquire` and `let_through`, never waited out,
  not noted in `SearchRequests`, no wait in vain. The searches of
  models and agents use it (`searching.RequestGuard`, tool-groups.md).
- CLI: `scholar providers limits` shows usage/remaining/reset per
  quota group; `--reset <name|all>` clears state (use after a key
  rotation or when the real quota is known to have rolled over).
  It first calls `ratelimit.import_limiter_modules()`, which imports
  `LIMITER_MODULES` (crossref, europepmc, pdf, providers, unpaywall:
  the modules that register a limiter at import), so every row has its
  declared limits (#742). A new module that registers a limiter at
  import goes in that tuple;
  `test_the_list_names_every_module_that_registers_a_limiter` compares
  two child interpreters (the list vs every module of the package).
- Tests: `tests/conftest.py` isolates `SCHOLAR_DATA_DIR` per test,
  resets the in-memory limiters (`fresh_rate_limiters`, whose snapshot
  is taken after `import_limiter_modules()`, #131/#742), what the
  registered arXiv and IEEE providers remember of unreadable answers
  (`forget_unreadable_answers`, #925) and
  no-ops the pacing sleep; `test_ratelimit.py` controls time via the
  module's `_now`/`_sleep` seams.
- OpenAlex meters requests in credits (a search is 10 credits, $0.001;
  the keyed budget is 10000/day, reset at midnight UTC). `LIMITS`
  therefore declares only the rate (`per_second=10.0`, shared by the
  source-pinned providers through the quota group) and the budget state
  comes from OpenAlex: the health probe's
  `X-RateLimit-Remaining`/`X-RateLimit-Reset` headers are synced via
  `record_response`, a keyed probe also reads `/rate-limit` for the
  detail column, and a search 429 that spends the budget becomes a
  quota block until `X-RateLimit-Reset` (`_note_http_error`), logged
  with the reset time and a key hint (`_warn_budget_spent`, shared with
  `openalex-semantic`).
  `openalex-semantic` (1 request/s) passes the group limiter and then
  a second limiter of its own, `get_limiter("oa-semantic",
  Limits(per_second=1.0))`: the group's 10/s cannot be lowered for one
  member (`get_limiter` honours limits only on creation). The short
  name keeps the `providers limits` table within 80 columns. A
  semantic 429 is routed by #138's rule (`_budget_spent`): a spent
  budget goes to the inherited `_record_429` (blocks the group); any
  other 429 cools down only `oa-semantic` (without
  `X-RateLimit-Remaining`). `check()` asks the group
  (`check_available`) before acquiring `oa-semantic`.
- OpenAlex prepaid credit (#138) is drawn after the daily allowance,
  and `X-RateLimit-Remaining(-USD)` count the allowance only (recorded
  2026-11-18); prepaid/one-time credit come as
  `X-RateLimit-Prepaid-Remaining-USD`/`X-RateLimit-Onetime-Remaining`.
  So: the detail column adds `+ $5.00 prepaid (expires …) + N one-time
  credits` when positive; a 429 is "spent" iff its body `reason` is
  `daily_budget` (documented: daily and prepaid spent), else iff
  `-Remaining-USD` ≤ 0 with no prepaid/one-time credit (headers read
  via `ratelimit._get_header`, either case);
  `OpenAlexProvider._record_response` drops `X-RateLimit-Remaining`
  before the limiter sync while such credit is reported, and for a 429
  whose `reason` is not `daily_budget`, so neither a spent day nor a
  per-second 429 blocks the quota group. Consequence: while prepaid
  credit is reported, `providers limits` gets no fresh remaining
  count (an earlier one until the reset, then none). A zero stored
  before the purchase stays until the reset
  (`providers limits --reset openalex`).
- Pacing is the limiter's job: S2 (`LIMITS` anonymous 1/3 per second,
  our own conservative choice: S2 documents only a shared 1000 RPS
  anonymous pool; `KEYED_LIMITS` 0.9, a margin under the documented
  1 RPS on all endpoints (the API page; the key's approval email
  gives the same figure, asks for a rate below it and names no daily
  limit); `_acquire(keyed)` re-declares per request,
  through `acquire(limits=...)`, because a rejected key, or one throttled for a kind of request
  (#441), changes the rate), OpenAlex and arXiv (a
  `PacedArxivClient` subclass overrides the package's `_parse_feed`, with
  `delay_seconds=0`) and DBLP (`per_second=0.5`: its FAQ says 1-2 s
  between requests; its SPARQL service names no number) declare rates; no provider keeps its own timestamp.
  DBLP's 429 loop records only non-429 responses (a mid-loop 429 would
  start a cooldown that refuses the retry) and, on giving up, a
  cooldown of the last `Retry-After`; its back-off uses
  `ratelimit._sleep`. A 429 with QLever's `exception` is a query that
  timed out, neither retried nor recorded.
  `Limits.per_second` is a rate, not the old seconds-between-requests
  `RATE_LIMIT` (those names are gone). Health probes pass `acquire()` too
  and record their responses, so a probed 429 starts a cooldown.
  The Crossref and Unpaywall clients declare `LIMITS` too (Crossref
  5/s anonymous, 10/s with a mailto, #270; Unpaywall 10/s and its
  100000/day; Europe PMC 5/s) and go through `acquire()` /
  `record_response()`; `all_status()` lists every in-process limiter, so
  `providers limits` shows them alongside the providers.
  Every WoS request (searches, probe, and the extended methods: related,
  citing, references, citation report, `_get_uid_for_doi`) goes through
  `WebOfScienceProvider._get`; Scopus has no extended methods and all its
  requests already go through `ScopusProvider._get`. IEEE, HAL and WoS
  probes are counted too. `pdf.resolve_doi_s2` (since #692 a wrapper of
`pdf.s2_pdf_link`, which returns `(link, reason)` so that the readers
can say why: a `RateLimited` becomes its reason and retry time) sends through the
  registered `s2` provider's `request_paper(paper_id, fields)` (#454),
  a public wrapper of `_request` that caches nothing and leaves
  `last_lookup_error` alone (the TUI's enrichment thread reads it), so
  it carries the key by `_sends_key(S2_LOOKUP)` and is paced at the
  rate of what it sends (before, a bare `acquire()` paced its keyless
  request at the keyed rate). Its `except` catches only `RateLimited`
  and `requests.RequestException`, so a stand-in without
  `request_paper` fails loudly. Given a run's `S2PdfLookups` (#500,
  `pdf fetch`; #692, a reader's `KnownLinkFetch`) it first reads that run's batch answer
  (`fetch_paper_batch`; kept in the object for the run, never cached).
- S2 has no urllib3 `Retry` (#148): `SemanticScholarProvider._send`
  (used by `_request`, so search, DOI lookup, the paper batch
  `fetch_paper_batch` (snippet ids, DOI prefetch, `pdf fetch`'s PDF
  links: one batch is one request), citations/references, the PDF
  lookup and the 403
  fallback) retries 429/500/502/503/504
  and connection errors up to `MAX_RETRIES`, each attempt through
  `_acquire()`, backing off
  `RETRY_BACKOFF * 2**attempt` (at least `Retry-After`) via
  `ratelimit._sleep`. Like DBLP it records no mid-loop 429; when the
  retries run out (or `Retry-After` exceeds `MAX_RETRY_WAIT`) `_pause`
  calls `record_limit_hit`, so every path gets the cooldown (a keyed
  429 after a quiet spell is first retried once without the key, see
  providers.md "A key throttled for one kind of request");
  connection errors (incl. `SSLError`/`ProxyError`) that persist pause
  it for `CONNECTION_PAUSE` (60 s), so an unreachable S2 or a broken
  proxy fails fast instead of 14 s of back-off per call. Exception
  (#498): `_send(..., pause_on_failure=False)`, used by the paper
  batch only, logs spent 5xx/connection retries instead of pausing (a
  429 still pauses), so a batch too large to answer does not refuse the
  single lookups that take over. `failure_retries` (#500) replaces
  `MAX_RETRIES` for a 5xx or a connection error (a 429 keeps
  `MAX_RETRIES`); `fetch_paper_batches` passes 0, its retry being a
  batch of half the size (providers.md "Halving"). Every retry
  adds to `last_retries`, which `search()` resets with `last_error`,
  so a page answered after a 500 shows "N after 1 retry". The
  offline tests in `TestS2OneRequestPerSecond` send to a
  loopback server (`s2_loopback` rewrites the host in
  `HTTPAdapter.send`), threads and two subprocesses included. They
  compare the limiter's stamps (recorded by wrapping
  `ratelimit.save_state`; a subprocess prints them) and require one
  stamp per arrival, not arrival gaps: gaps shrink under load (#313).
  A subprocess deadline guards a hang only (300 s), and a test waits
  for a line the subprocess prints, never a fixed time.
- Remaining (not done): urllib3 `Retry` back-off inside the
  Crossref/Unpaywall sessions is not counted by the limiter (only the
  request that reaches it is).
