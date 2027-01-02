# Scholar CLI - Agent Reference

## Project Overview

Scholar is a CLI tool for searching academic papers across multiple providers (Semantic Scholar, OpenAlex, DBLP, Web of Science, IEEE Xplore, Scopus, arXiv, HAL, and — via OpenAlex source pinning — the preprint servers SSRN, bioRxiv, medRxiv, ChemRxiv, Research Square, Preprints.org, and IACR Cryptology ePrint), plus OpenAlex's semantic search (`openalex-semantic`) as a check on keyword searches.

## How these notes are organised

This file is the index: what every session needs. It is loaded into
every request of an agent session, so it stays short (it was 283 KB
before it was split on 2026-11-27). The details of each area are in
`doc/agents/*.md`, listed under "Topic files" below.

- **Before changing code in an area, read its topic file.** The topic
  files record what the code does, why, and what was measured or
  decided; much of it cannot be seen from the code.
- **A change that alters what a topic file says updates that file in
  the same pull request.** A new area gets a new file and a row in the
  table. Do not add detail here: add a line to this file only when
  every session needs it.
- A reference such as "see Search Limit" names a section or a
  paragraph that begins with that name in bold. The table says which
  file holds it, and `grep -rn "Search Limit" doc/agents/` finds it.

## Architecture

### Protocol-Based Provider System

Providers implement the `SearchProvider` protocol (structural typing, not inheritance):

```python
class SearchProvider(Protocol):
    name: str
    def search(self, query: str, limit: int = 100) -> list[Paper]: ...
```

Providers self-register via `register_provider()` at module load time.

### Key Files

| File | Purpose |
|------|---------|
| `src/scholar/providers.py` | All provider implementations |
| `src/scholar/providers.nw` | Literate programming source for providers |
| `src/scholar/scholar.py` | Core data models (Paper, SearchResult) |
| `src/scholar/crossref.py` | Crossref currency/retraction checks |
| `src/scholar/crossref.nw` | Literate source for currency checks |
| `src/scholar/unpaywall.py` | Unpaywall open-access lookup (per DOI) |
| `src/scholar/unpaywall.nw` | Literate source for open-access lookup |
| `src/scholar/europepmc.py` | Europe PMC abstract lookup and open-access JATS full texts (per DOI) |
| `src/scholar/europepmc.nw` | Literate source for the Europe PMC lookup |
| `src/scholar/preprint.py` | Preprint fallback (adopt a preprint when no PDF found) |
| `src/scholar/preprint.nw` | Literate source for the preprint fallback |
| `src/scholar/ratelimit.py` | Persistent cross-session rate-limit/quota tracking |
| `src/scholar/ratelimit.nw` | Literate source for rate-limit tracking |
| `src/scholar/network.py` | Proxy route and User-Agent for every request |
| `src/scholar/network.nw` | Literate source for the network settings |
| `src/scholar/config.py` | The configuration file for typerconf and the owners of the settings (#638) |
| `src/scholar/config.nw` | Literate source for the configuration |
| `src/scholar/agreement.py` | Agreement and conflicts between screeners (#253) |
| `src/scholar/agreement.nw` | Literate source for agreement and conflicts |
| `src/scholar/query.py` | Query structure reader and lint (#379) |
| `src/scholar/query.nw` | Literate source for the query reader and lint |
| `src/scholar/textsearch.py` | Local text search of a session's records (#446) |
| `src/scholar/textsearch.nw` | Literate source for the local text search |
| `src/scholar/limit.py` | Mutt-style patterns for the review TUI's limit (#640) |
| `src/scholar/limit.nw` | Literate source for the limit's patterns |
| `src/scholar/searching.py` | Running a search and adding it to a session: the one path (#914) |
| `src/scholar/searching.nw` | Literate source for running and adding searches |
| `src/scholar/mergecopy.py` | Bringing a co-author's copy of a session home: `sessions merge` (#820) |
| `src/scholar/mergecopy.nw` | Literate source for merging a copy |
| `src/scholar/toolgroups.py` | The groups of tools, the places that give them, `--tool-groups` and its settings (#913) |
| `src/scholar/toolgroups.nw` | Literate source for the groups of tools |
| `src/scholar/latexprose.py` | The special characters of LaTeX prose: the tokeniser of the document's guard and of the check of a LaTeX synthesis, and `escape_bare` (#834) |
| `src/scholar/latexprose.nw` | Literate source for the tokeniser |
| `src/scholar/llmtools.py` | A model that reads one paper with tools (#564) |
| `src/scholar/llmtools.nw` | Literate source for the model with tools |
| `src/scholar/mcpserver.py` | `scholar mcp`: the tools served to agents over MCP (#893), and what they decide and propose (#911) |
| `src/scholar/agentjournal.py` | What agents record through `scholar mcp` (verdicts, proposed labels, notes), on disk before the answer |
| `src/scholar/mcpserver.nw` | Literate source for the MCP server and its journal |
| `src/scholar/cli.py` | CLI commands and output formatters |
| `src/scholar/cli.nw` | Literate programming source for CLI |
| `src/scholar/tutorials/*.nw` | Literate sources of the interactive tutorials (tangle to `*.md`, weave to chapters) |

### Data models in brief

- **Paper** (`scholar.nw`): `title`, `authors`, `year`, `doi`,
  `abstract`, `venue`, `url`, `source`, and more. `Paper.id` is the DOI,
  else a hash of the title and the first author's surname.
- **SearchResult**: `query`, `provider`, `timestamp`, `papers`,
  `filters`, `limit`, and the outcome (`error`, `retries`). Never show a
  failed result as 0: format counts with `hits_label`, and one
  search's outcome with `search_hits_label`.
- A session (`review.nw`) holds one `SearchRecord` per provider search,
  identified by `(query, provider, filters key)`, and the decisions
  (`ReviewDecision`), each linked to the records that returned its
  paper (`found_by`). Each decision has an identity of its own,
  `decision_id` (`d:` + 12 letters; stored, never recomputed, kept by
  renames, #495 phase 2), by which the save's merge pairs decisions;
  the paper id stays the matching key (`session-integrity.md`).

Everything else about them: `doc/agents/search-records.md`.

### Search Flow

1. CLI parses args → `cli.py:search()`
2. Creates `Search(query)` object
3. Calls `Search.execute(providers)` → `scholar.py:70-114`
4. For each provider: `provider.search(query)` makes HTTP request
5. Results collected as `SearchResult` objects
6. Formatted output (table/json/bibtex)

### Providers

| Provider | Name | API | Auth |
|----------|------|-----|------|
| Semantic Scholar | `s2` | REST API (`requests`): relevance search with `-l N`, else bulk search (operators, or no limit: the default) | `S2_API_KEY` (optional) |
| OpenAlex | `openalex` | `pyalex` client | `OPENALEX_API_KEY` (optional, 10x daily budget), `SCHOLAR_EMAIL` (optional) |
| DBLP | `dblp` | SPARQL service (sparql.dblp.org, POST), titles only | None required |
| Web of Science | `wos` | REST API | `WOS_API_KEY` (required) |
| IEEE Xplore | `ieee` | REST API | `IEEE_API_KEY` (required) |
| Scopus | `scopus` | REST API | `SCOPUS_API_KEY` (required); `SCOPUS_INST_TOKEN`, `SCOPUS_VIEW` (optional, see Scopus Views) |
| arXiv | `arxiv` | `arxiv` client | None required |
| HAL | `hal` | REST API (Solr) | None required |
| SSRN | `ssrn` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| bioRxiv | `biorxiv` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| medRxiv | `medrxiv` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| ChemRxiv | `chemrxiv` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| Research Square | `researchsquare` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| Preprints.org | `preprintsorg` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| IACR ePrint | `iacr` | OpenAlex (`pyalex`), source-pinned | `SCHOLAR_EMAIL` (optional) |
| OpenAlex semantic search | `openalex-semantic` | OpenAlex `search.semantic` (`pyalex>=0.21` `Works().similar`), opt-in, ranked top 50 | as `openalex` |

**Key arguments.** The keyed constructors (`SemanticScholarProvider`,
`OpenAlexProvider`, `IEEEXploreProvider`, `ScopusProvider`) treat
`api_key=None` (or `""`) as "not given" and fall back to the environment
variable: `ScopusProvider(api_key=None)` has a key when `SCOPUS_API_KEY`
is set. The registry builds providers without arguments, so the
environment is the normal key source. Tests wanting no key must
`monkeypatch.delenv` the variable (or clear `provider.api_key` after
construction). Exception: `WebOfScienceProvider` uses a sentinel, so an
explicit `None` disables that tier (the legacy `WOS_API_KEY` still
fills it).
Every API key and token variable, and the services' own contact
overrides (`OPENALEX_EMAIL`, `CROSSREF_MAILTO`, via `contact_email`), is read
through `utils.env_key` (stripped; blank means unset, #852); a variable
that has a setting (`SCHOLAR_EMAIL`, `SCOPUS_VIEW`, the proxy and
User-Agent, the PDF settings, `SCHOLAR_MAX_READ`; table in
`configuration.md`) is read through its typerconf setting, whose type
strips too. Never read one with `os.environ.get`.

## Topic files

In `doc/agents/`.

| File | Read before changing | Sections |
|------|----------------------|----------|
| `search-records.md` | `scholar.nw`'s data models, how a search is recorded in a session, who asked for it and whether screening had begun (`SearchRecord.added`), `--limit`, `--in`, the order and places of answers, the group of a search (`search --group`, `sessions group-search`), `prov found-via`, a session's known studies (`sessions known`) | Data Models (with Groups of searches, #651); Search Limit (#301); Order of answers (#303); Title-and-Abstract Search (`--in`); Search Provenance (`prov found-via`); Known studies (`sessions known`, #375) |
| `providers.md` | any provider in `providers.nw`: endpoints, errors and what a failed search records, health checks, DBLP, Scopus views, Semantic Scholar's two searches, the semantic check, the contact address; `query.nw`, the rows of `scholar syntax`, `scholar lint` | Semantic Scholar: relevance vs bulk search (#161); Preprint-Server Providers and Groups; Semantic Search Check (#136); Error Handling; Provider Health Checks; DBLP: titles through its SPARQL service (#94); Scopus Empty Results; Scopus Views; Contact Email; Provider Text Cleaning; Query Structure and `scholar lint` (#379) |
| `network-cache-ratelimits.md` | `network.nw`, `cache.nw`, `ratelimit.nw`: the proxy route and User-Agent, identifiers in URLs, what a cache may store and how it is stored (SQLite per cache, keys, import of old pickles, clearing), quotas and pacing (Crossref's two pools in detail: `enrichment.md`), the conftest's `block_viewers` | Network: proxy and User-Agent (with No browser or viewer in a test, #752); Caching; Rate Limits and Quotas |
| `enrichment.md` | `pdf.nw`, `enrich.nw` (with the riders of one paper's requests, #844), `unpaywall.nw`, `crossref.nw`, `europepmc.nw`: the PDF cache and `pdf import`, the one lookup of a session's records (`enrich_decisions`: `scholar enrich`, `llm classify`, `llm synthesize`, `rq`, `search --enrich`, the TUI, #845), `scholar enrich` and its tallies, abstract sources, Europe PMC full texts, doubtful abstracts, retraction checks | PDF Cache and `scholar pdf import` (#296); A page as an image (`scholar pdf page`, #904); Signs that a text has lost (#903); Open-Access Lookup (Unpaywall); Abstracts from Crossref and Europe PMC (#260); Full texts from Europe PMC (#526); Abstracts stored as paragraphs (#290); Doubtful Abstracts (#287); Currency / Retraction Checks |
| `versions-copies-renames.md` | `preprint.nw`, deduplication, `sessions reconcile` (what it shows, `--keep-apart`), tombstones (`folded`) and rename records (`renamed`), DOI-less ids | Preprint Fallback (adopt a preprint when no PDF is found), with Version-aware dedup, What a reconcile shows and Pairs kept apart (#952), Two verdicts on one title, Records and works, DOI-less copies and namesakes, Renames |
| `review-sessions.md` | `limit.nw` and the TUI's limit (`l`, mutt's patterns), the same patterns in commands (`sessions export --limit`, `sessions grep --limit`, `command_limit`, `Limit.select`, #865), its picks and `;` (batches of picked papers), its threads (a work's copies as one row, `work_threads`), the list widget (`PaperList`, `paper_row_text`, `_refresh_list(at, on)`, `still_held`, #837), `search -n` appends, `sessions show`, `sessions decide` (sources, `--force`, tags, `--untag`, `--keep-trace`, agent reasons), `sessions decide -i` and its TUI mode (`DecisionApp`, tui.nw `sec:tui-decide`), `sessions labels` and the label glossary (`label_meanings`, the default labels and the declared kinds `label_kinds` and their rules on decisions, `sessions check-rules`, #793), who decided as shown in outputs, the person's name as the default of `--by` (`screener_name`, #821), the rescreen of #793 (`sessions rescreen`, `rescreen_set`), the TUI's keys and their ids (mutt's, `tui.keys.<id>` clashes) | Headless Review Sessions (with Agent reasons, Unknown stored sources, A rejected label is no theme, #922); A DOI that a person types (`--doi`, #867); Deciding a paper yourself (#561, with Kinds and Rules of the kinds, #793); The TUI's keys (#618); The limit: mutt's patterns (#640); Picks and `;` (#639); The list widget (#837); Threads: the copies of a work (#641) |
| `decision-checks.md` | batch ids and `--sheet`, the quote check, the batch check and `sessions check-batches`, `--dry-run`/`--strict`, the line on records decided without an abstract | Checks on a batch of decisions: Batch ids; Quote check; Batch check; Records decided without an abstract |
| `session-corrections.md` | `sessions relabel`, `sessions labels reject|drop LABEL --untag` (#919), `sessions reset` (and `--redo`, `sessions mark-redo`), the human review record, `sessions withdraw-decision`, taking back one's own decision (`sessions undo` and the TUI's `u`, `undo_decision`, #642), `sessions set-abstract`, `sessions retire-search`, `sessions retry` and the warning on failed searches | Correcting a session's record: Correcting a source (relabel); `sessions reset`; Human review record; `sessions set-abstract`; `sessions retire-search`; `sessions retry` |
| `screenings-agreement.md` | `ReviewDecision.screenings`, `sessions screen`, TUI blind review, `agreement.nw` (`sessions agreement`, `sessions conflicts`), the double-screening text of the report, synthesis summary and audit caption, a human's decision over another human's | Screenings: a second screener's verdicts (#253, part A); Several human verdicts (#726); Agreement and conflicts (#253, part B); Double screen in the documents (#253, part E) |
| `screen-sheets-tiers.md` | `sessions export -f screen-sheet` (`--batch-size`, `--pending`, `--top`, `--min-providers`, `--rest-sample`, `--sample-group`, `--sample-ranks`), `sessions tier-sample`, `llm classify --top/--tier-sample` | Screen sheet; Screening tier; Sample of the rest; Sample of the rest per group (#651); Sample of the rest per group of ranks (#889) |
| `session-integrity.md` | how a session argument is resolved, `save_session` (merge, lock, refused saves, a full disk, memory, `sessions recover`), a co-author's copy (`mergecopy.nw`, `sessions merge`, #820), the `.bak` and `sessions copies`, baselines, appends, notes locks, `notes import`, `sessions export`'s staged moves | Session Arguments; Session Integrity |
| `exports-latex.md` | `bibtex+prov` and `scholar prov`, `search -f csv`, `--spreadsheet-safe`, `sessions export --limit` (what a selected CSV, report and audit table say), the LaTeX escapers, cite keys, `.bib` field values, the report, the audit table and `--cited-from` | Provenance Round-Trip; `search -f csv` rows (#300); Spreadsheet-safe CSV (`--spreadsheet-safe`, #285); A selection: `sessions export --limit` (#865); LaTeX Output: Standalone, Fragment, Audit Table |
| `llm-screening.md` | `llm_review.nw`: the prompt and its pinned version, an abstract looked up when a model asks for it (`LookupOnDemand`, #844), `llmtools.nw` (a model that reads a paper with tools, `llm ask`; `llm classify` reads with tools by default, `--no-tools`, #580; the prompt cache and its share in the token counts, #581; a question told the stored decision, `llm ask --by`, `--without-decision`, #582; `llm classify --confirmed-examples-only`, #593; `SCHOLAR_MAX_READ` and a classification proposed in the conversation, `ctrl+t`, #624), vocabulary and categories, the labels offered by kind with their rules and the data set rule (#793), the retry and run tally, the cost estimate before a run (`classification_estimate`), `llm sample --rescreened`, provider refusals (halving, `llm_refusal`, `--retry-refused`), the audit fields, `llm sample`, second screens, unknown models, `llm context` and its `--edit` (#778), `llm synthesize`'s themes, inclusion sections and unthemed group (#807, #860), `llm themes` and its TUI (`ThemesApp`, the pane `ChatScreen` it shares with the review TUI, #832), `propose_grouping` and the saved grouping the synthesis uses (`synthesis_sections`, `--ignore-grouping`, `--without-theme`, #809, #814; `--suggest-groups` and `-i`'s checklist of sections, #833), the tools that read a whole session (`SessionTools`, `TurnTools`, `TurnBudget`, #808), `llm synthesize` with tools (`SectionTools`, `ConclusionTools`, `WritingConversation`, the stop near the context window, the cache's texts check, the evidence record, `--no-tools`, #810; the estimate before the run as a range, `synthesis_estimate`, `--prices`, and the measured run's script `doc/eval/synthesis-tools/measure.py`, #811) | Classifier Vocabulary (with Open themes with `--allow-new-tags`, #872, and Labels by kind in the prompt, #793 phase 3); LLM Screening Record and Review Samples (Samples, Second screen, First tier); A model that reads one paper with tools (#564), with Tools by default (#580), A question about a decided paper (#582), Prompt cache (#581), The reading budget as a setting and A classification proposed in the conversation (#624); Synthesis themes and the unthemed group (#807); Grouping the themes: `llm themes` and the saved grouping (#809, #814); Writing the synthesis with tools (#810, with #816, #826 and #811); The research context: `llm context` and `--edit` (#778); Looking at pages as images: `page_image` (#904); Tools that read a whole session (#808) |
| `tool-groups.md` | `searching.nw` (the one path of a search into a session, `SearchDesk`: searches that models and agents try and add, #914), `toolgroups.nw`, `--tool-groups` and the settings `tools.*` in any command, `ToolLimits.groups`, `ChosenTools`, `review` for a model that reads one paper (`beside`, `other_papers`), the TUI's list (`ctrl+t`); a new group of tools | Groups of tools, and the places that give them (#913) |
| `mcp-server.md` | `mcpserver.nw` and `scholar mcp`: how agents are told apart, what they share, blind reading, the `mcp` package, the token and the other checks, the terminal's lines and the log; `ReaderTools` in `llmtools.nw`; `--decide`: its checks, the journal and its recovery, the saves; **the table of all tools of models and agents and their groups** (`TOOL_TABLE`, `--tool-groups`, #911): read it before adding a tool anywhere; proposals and notes of agents and how the author's answers reach the running server | The MCP server (#893) |
| `cli-and-documentation.md` | `cli.nw`'s lazy `snowball`/`tuxedo` loading, `scholar tutorial` and its lessons, the part "The methods behind the defaults" and `doc/bibliography.bib` | Snowball and Tuxedo Subcommands (lazy); Interactive Tutorials (`scholar tutorial`); The methods part of the documentation (#310, #311) |
| `configuration.md` | `config.nw` and `scholar config`: the configuration file, which variables have a setting (the variable wins), how it is written, why API keys stay env-only, the TUI's keymap (`tui.keys.<id>`, `config tui.keys --settings`), test isolation | The file; Declared settings (the owners); Precedence and reading; The command; The TUI's keys; Tests |
| `text-search.md` | `textsearch.nw` and `sessions grep` (its loop `grep_decisions`, #808): the query (escapes, refusals), normalisation, tokens and word boundaries, when a full text may say "absent", verdicts, passages, `--json`, the workflow of refining a full-text search locally | Local text search: `scholar sessions grep` (#446, part A); Refining a full-text search locally (#520) |

## Testing

```bash
uv run pytest tests/
```

Key test files:
- `tests/test_providers.py` - Provider unit tests (mocked HTTP)
- `tests/test_scholar.py` - Data model tests
- `tests/test_cli.py` - CLI integration tests

A test that puts a stand-in module into `sys.modules` does it with
`monkeypatch.setitem(sys.modules, name, module)`, never by assignment:
an assigned fake stays for every later test in the process (#284: the
rq test left a fake `llm` without `UnknownModelError`, and later tests
passed or failed by order).

Unit tests are offline by construction (`tests/conftest.py`, tangled from
`cache.nw`): the autouse `isolate_cache` fixture unsets every provider
key/option variable (`S2_API_KEY`, `OPENALEX_API_KEY`, `IEEE_API_KEY`,
`WOS_*API_KEY`, `SCOPUS_API_KEY`, `SCOPUS_INST_TOKEN`, `SCOPUS_VIEW`),
the contact emails and the proxy/User-Agent variables, so a test that
needs a key sets it explicitly. It also resets `pyalex.config.email`
and (except for live tests) `pyalex.config.api_key`, which the OpenAlex
providers built at import (during collection) had set from the
developer's environment (#160; pyalex is imported inside the fixture).
For non-live tests it also sets the registered providers' key
attributes (`PROVIDER_KEY_ATTRIBUTES`: `api_key`, `inst_token`, WoS's
`_api_key`/`_starter_key`/`_expanded_key` and the derived
`_api_tier`/`_api_url`) to None, restored afterwards (#174);
`test_keys_read_at_import_are_cleared_in_tests` checks it in a
subprocess with dummy keys in the environment. The autouse `block_network` fixture
refuses DNS and connections to anything but loopback and **fails the
test** naming the hosts (providers swallow errors, so a refusal alone
would go unnoticed). Both exempt `@pytest.mark.integration` tests, which
run only with `--run-live` and keep the developer's keys. The autouse
`block_viewers` fails any test (live ones too) that opens a web
browser (also through a hand-built `webbrowser` controller), `open_pdf`
(every callable of `scholar.pdf.subprocess` is refused) or an editor
(`click.edit`) without a stand-in of its own, naming the URL or file
(#752, #756; see network-cache-ratelimits.md). A test of what a
search costs takes the `databases` fixture: OpenAlex, S2's bulk search,
IEEE and HAL at the HTTP adapter, with invented numbered papers and the
real providers, caches and limiters. No `env -u`
prefix is needed to run the suite safely. The autouse
`fresh_paper_registry` fixture gives every test an empty `PaperRegistry`
(`Paper.from_dict` returns the registered object for a known id, so a
shared registry let one test's titles leak into the next), and
`fresh_rate_limiters` returns the limiter registry to its import-time
state after every test (test-created limiters dropped, the others'
limits, last request and warning flag reset). It restores rather than
empties: the clients' and Zenodo's limiters are registered when their
modules are imported, which `providers limits` and the fixture both do
through `ratelimit.import_limiter_modules()` (`LIMITER_MODULES`, #742),
the fixture inside its body (never at conftest level, #132) before
taking its snapshot;
otherwise the first test to trigger the import lost the registration at
teardown (#131). No test needs to pop `ratelimit._LIMITERS`.
The autouse `drop_log_handlers_of_closed_runs` removes, after each
test, the root stream handlers left on a closed `CliRunner` stream by
the CLI's `logging.basicConfig(force=True)` (they printed "Logging
error ... I/O operation on closed file" under `-s`).

Per-test fixtures cannot protect state touched at import or at exit:
until #612 provider caches loaded when their module was imported
(during collection) and the `atexit` hook saved them after monkeypatch
had restored the environment, which used to overwrite the real
`~/.cache/scholar` (search and LLM caches) on every run (#132). Since
#612 each cache is an SQLite store opened lazily at its first use, in
the directory `SCHOLAR_CACHE_DIR` names at that moment (so every test
gets the import-time providers' caches empty, and two providers of one
test share the test's store), written per entry; the exit hook still
flushes and closes, and any use outside a test goes to the directory
of the moment. `conftest.py` therefore
sets `SCHOLAR_CACHE_DIR`/`SCHOLAR_DATA_DIR`/`SCHOLAR_CONFIG_DIR` to a
per-process temp dir at import time (the fixture gives each test its
own `SCHOLAR_CONFIG_DIR`); keep it free of module-level `scholar` imports. It sets
`LLM_USER_PATH` and `XDG_STATE_HOME` (pytorial's state, #940) there
too and unsets `LLM_LOAD_PLUGINS` (#367: the
llm-ollama plugin makes its cache directory when `llm` is imported), so
a test sees no key, alias or default model of the developer's.
A live test that must ask the developer's model takes the
`developer_llm` fixture, which restores the remembered directory
(`DEVELOPER_LLM_USER_PATH`) for that test only and fails in a test not
marked `integration` or a run without `--run-live`.
`test_a_test_run_leaves_the_real_directories_alone` checks this in a
subprocess with fake `XDG_CACHE_HOME`, `XDG_DATA_HOME` and
`XDG_CONFIG_HOME`.

Outside pytest nothing is isolated. When you run `scholar` (or import
it) from a checkout to try something, set `SCHOLAR_CACHE_DIR` and
`SCHOLAR_DATA_DIR` to scratch directories on that command, so that a
development build never reads or writes the real cache and sessions.
The maintainer's configuration (`~/.config/scholar/config.json`) is
read as it is, so that runs use the settings the maintainer set up, but
never written: do not run `scholar config NAME -s ...` against it, do
not edit it, and do not print its values. Set `SCHOLAR_CONFIG_DIR` to a
scratch directory only for a run that writes a configuration (a probe
of `scholar config -s`).

## Adding Features

### One path per operation

Everywhere scholar does the same thing, it goes through the same
reusable function, whichever entry point starts it: a command, a TUI
key, a tool the model calls. A sweep in December 2026 found the forms
this takes (#843-#858):

- **A second copy.** Abstracts were filled in by five paths that each
  recorded different things (#845).
- **A fix in one caller.** #815's case fix missed the TUI (#847).
- **Setup only one entry point does.** Only `pdf fetch` set up the
  download retry (#843).
- **Old callers left on a replaced path.** The TUI's `a`/`A` keys were
  never moved to `sessions chain` (#853).

So, before writing code:

- search by intent for the function that already does the operation
  (`grepai search`, `grepai trace callers`), then call or extend it;
- put a fix in that shared function;
- give a shared function its own safe default instead of setup each
  caller must remember;
- move the old callers onto a new path;
- test the behaviour through every entry point.

Merge only what must behave the same.

Requests follow the same economy:

- **A lookup the model asks for is one batched request.** It holds the
  paper asked about, plus as many other papers still lacking that data
  as the request can carry (OpenAlex takes 50 DOIs, so 49 more).
- **Never look up or download a whole session up front.**
- **A PDF is downloaded only for the paper asked about** (#844).

### Never cut text for the model

Never cut an abstract, or any other text, that the model is shown. Show
it whole. Where it may be too long to show at once, divide it into pages
the model can turn (an `offset`, as the note tools have; #857).

### New Provider

1. Create class implementing `SearchProvider` protocol in `providers.py`
2. Call `register_provider(ProviderClass())` at module end
3. Add tests in `test_providers.py`

### New Tool for Models and Agents

1. A method marked `@model_tool` on the tool class (`llmtools.nw`)
2. A complete row in `TOOL_TABLE` (group, writes, network, blind); without
   it nobody is offered the tool. See `doc/agents/mcp-server.md`
3. A new group is a line in `TOOL_GROUPS` and the `gives` of its places
   (`toolgroups.nw`), nothing else. See `doc/agents/tool-groups.md`

### New CLI Command

1. Add `@app.command()` decorated function in `cli.py`
2. Add tests in `test_cli.py`
3. A `--by` option needs a row in `NAME_TABLE` (test_cli.py) and, where a
   person's name may be the default, `screener_name`

A chunk tangled into a command function must not use one of that
function's parameters as a `for`, `with ... as` or `except ... as`
name: Python has no block scope, so it overwrites the option for the
rest of the command (#280: `sessions decide --keep-trace` printed a
field name as the session's name). `TestNoLoopRebindsAParameter` in
`cli.nw` parses `cli.py` and fails on any such binding; plain
assignments (`by = by.strip()`) are allowed.

## Literate Programming

This project uses noweb-style literate programming. The `.nw` files are the source of truth:
- Edit `.nw` files, then tangle to generate `.py` files
- Use the `literate-programming` skill when modifying `.nw` files

The woven document (`doc/scholar.pdf`, pdfLaTeX, T1) must keep building
(#279, cli.nw `sec:woven-document`). `TestWovenDocumentSources` (in
test_cli.py, no LaTeX, under a second per check) reads every
`src/scholar/**/*.nw` and fails, naming file and line, on (a) a
documentation-chunk quote that takes a LaTeX bracket: noweb closes a
quote at the *last* two of a run of `]`, so `\item[A [[x]]]` leaves the
label open (runaway argument) and `\item[[[x]]]` (or `\item [[[x]]]`)
loses the label;
write `\item[A [[x]] ]` / `\item[ [[x]] ]` (`[[[]]]`, quoting code that
ends in `]`, is fine); (b) a character pdfLaTeX cannot set: allowed are
printable ASCII and tab, U+00A0-U+024F outside `review.T1_UNSET_RANGES`,
the `\newunicodechar`s of `doc/preamble.tex`, and
`DOCUMENT_EXTRA_CHARACTERS` (eleven code points with the `.dfu` file
declaring each, checked by a `latex`-marked test). Write CJK, Cyrillic,
U+2028, U+FEFF and the like in code chunks as Python escapes
(`"\u5b66"`), as
most non-Latin tests already did; name them in the prose if the reader
needs to know; (c) a TeX special character standing bare in the prose
of a documentation chunk or of `doc/scholar.tex`/`doc/introduction.tex`
(`documentation_problems`, over whole chunks with the small tokeniser
`latexprose.prose_problems`, which the check of a LaTeX synthesis shares,
since
quotes run over line ends; `doc/preamble.tex` is left out): `#`
outside a `\newcommand`-family body, `&` outside an alignment
environment, `_`/`^` outside math, inline math not closed in its
paragraph, `}` without `{` or `{` not closed in its chunk, `%` right
after a number (`50%`: the rest of the line is silently dropped), a
`[[` never closed, display math not closed, `\url|..|` with a special
character (hyperref takes braces only), and `\verb` (or a `#`/`%` in `\url`, `\path`,
`\href`, `\mintinline`) inside another command's braced argument.
Legitimate places it knows: code chunks, `[[...]]` quotes (also over
line ends), `verbatim`/`minted`/`lstlisting` and kin, `\verb`,
`\mintinline`, `\url`, `\path`, `\href`'s URL, math (`$`, `\(`, `\[`,
equation/align...), name arguments (`\label`, refs, cites, file
names), escapes and comments. `\texttt` protects nothing. It cannot
see: `~` (always legal), a backslash before an unknown word, a `$`
pair around prose (`$5 and $6` prints "5and6"), a `%` comment that
was meant as text after a non-number, a misplaced but counted brace,
verbatim in a bracketed argument (`\item[...]`), undefined macros.
Weaving a file without error proves nothing: noweave runs no TeX
(#318/#319 written bare stopped the book after the changed files wove
cleanly). New environments or commands with verbatim or name
arguments go in the lists in `latexprose.nw`. The full
build is `make -C doc check
LATEXFLAGS="-shell-escape -interaction=nonstopmode"` (between 7 and
26 minutes on the machines tried, longer under load; 2692 pages at
6b9d135). `doc/Makefile` exports `extra_mem_top` (10,000,000 words on
top of TeX's default 5,000,000 of main memory, which the book outgrew,
#368; a `pdflatex` run by hand must set it). `check` is `doc/check.mk` (included by `doc/Makefile`; it
sets latexmk's `$max_repeat=10`) plus `doc/check-settled.py`: it fails
on a missing or stale log, a LaTeX error, undefined references,
missing PythonTeX output, or a non-zero build status, and passes a
**cycle** of the references (a state that comes back within its 8
extra runs: a two-state flip, or up to 8 states; remembered in
`ltxobj/scholar.cycle`) with the warning "the references alternate
between two states and cannot settle" or "... cycle through N states
...". The full description is in cli.nw `sec:woven-document`
("What the check accepts", "Cycles of the references");
`TestDocumentCheck` (latex marker, about a minute and a half) tests it
on small documents. The root
`doc/scholar.pdf` target (used by `publish-github`) runs `check`.
`doc/Makefile`'s rules for `../src/scholar/%.tex` name the `.nw`, so a
changed source is re-woven (before, a stale woven chapter was used).
`doc/preamble.tex` redefines noweb's `\@subpageref` to always print
the chunk letter (`1865a`): with noweb's default, a letter only when
the page holds 2+ chunks, the references' width depended on the page
breaks and the document flipped between two layouts on every pass.
`doc/noindex.mk` (included by the two weaving Makefiles before
`noweb.mk`) lists identifiers left out of noweb's index: `search`,
defined in three chapters, had a list of about 264 chunks whose last
line flipped the layout (#360). A name goes there only when
`make check` names its list as the start of a cycle and the list is
long by right; a local variable taken for a definition is renamed
instead (`TestIndexLeavesOut`).

## Dependencies

`uv.lock` is the only lock file: after a change of the dependencies run
`uv lock` and commit it (`uv lock --check` tells whether it is current).
`poetry.lock` was removed (#907).

- `requests` - HTTP client (PySocks, optional, for `socks5h://` proxies)
- `httpcore[http2]` - The HTTP/2 connection of the PDF downloads (brings
  `h2`); imported at the first download; HTTP/1.1 without it
- `typer` - CLI framework
- `rich` - Terminal formatting
- `pyalex`, `arxiv` - Provider-specific clients (Semantic Scholar is
  called directly with `requests`)
- `cachetools` - Caching with decorators
- `pytorial` - Interactive tutorial runner behind `scholar tutorial`
- `llm` and its plugins (`llm-openai-plugin`, `llm-anthropic`, `llm-gemini`, `llm-mistral`, `llm-azure`, `llm-github-copilot`, `llm-gpt4all`, `llm-ollama`, `llm-openai-via-codex`) - model access for `scholar rq` and `scholar llm`
- `platformdirs` - Platform-appropriate cache directory
- `filelock` - Cross-platform file lock around session/notes saves
- `mcp` - The Model Context Protocol, for `scholar mcp` (brings
  `starlette` and `uvicorn`); imported only when a server is made
- `typerconf` - Configuration file format and dotted-name navigation
  (`scholar config`, `config.nw`)

## grepai - Semantic Code Search

**IMPORTANT: You MUST use grepai as your PRIMARY tool for code exploration and search.**

### When to Use grepai (REQUIRED)

Use `grepai search` INSTEAD OF Grep/Glob/find for:
- Understanding what code does or where functionality lives
- Finding implementations by intent (e.g., "authentication logic", "error handling")
- Exploring unfamiliar parts of the codebase
- Any search where you describe WHAT the code does rather than exact text

### When to Use Standard Tools

Only use Grep/Glob when you need:
- Exact text matching (variable names, imports, specific strings)
- File path patterns (e.g., `**/*.go`)

### Fallback

If grepai fails (not running, index unavailable, or errors), fall back to standard Grep/Glob tools.

### Usage

```bash
# ALWAYS use English queries for best results (--compact saves ~80% tokens)
grepai search "user authentication flow" --json --compact
grepai search "error handling middleware" --json --compact
grepai search "database connection pool" --json --compact
grepai search "API request validation" --json --compact
```

### Query Tips

- **Use English** for queries (better semantic matching)
- **Describe intent**, not implementation: "handles user login" not "func Login"
- **Be specific**: "JWT token validation" better than "token"
- Results include: file path, line numbers, relevance score, code preview

### Call Graph Tracing

Use `grepai trace` to understand function relationships:
- Finding all callers of a function before modifying it
- Understanding what functions are called by a given function
- Visualizing the complete call graph around a symbol

#### Trace Commands

**IMPORTANT: Always use `--json` flag for optimal AI agent integration.**

```bash
# Find all functions that call a symbol
grepai trace callers "HandleRequest" --json

# Find all functions called by a symbol
grepai trace callees "ProcessOrder" --json

# Build complete call graph (callers + callees)
grepai trace graph "ValidateToken" --depth 3 --json
```

### Workflow

1. Start with `grepai search` to find relevant code
2. Use `grepai trace` to understand function relationships
3. Use `Read` tool to examine files from results
4. Only use Grep for exact string searches if needed

