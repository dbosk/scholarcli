# Configuration file (`scholar config`, #638)

`config.py` (`config.nw`, chapter `ch:config`) owns scholar's
configuration file; `scholar config` is in cli.nw `sec:config-command`.

## The file

- Running scholar from a checkout reads (and `config -s` writes) the
  real `~/.config/scholar/config.json` unless `SCHOLAR_CONFIG_DIR`
  points at a scratch directory, as for the cache and data dirs.
- `config.json` in `platformdirs.user_config_dir("scholar")`
  (`~/.config/scholar` on Linux), or in the directory
  `SCHOLAR_CONFIG_DIR` names. `config_path()` computes it at each call
  and never creates the directory by reading.
- typerconf's format (JSON nested by dotted names), read and navigated
  with `typerconf.Config` (`get`/`set`/`paths`); typerconf 2.13 is a
  dependency. The file is read with `json` by `load_config` (not
  typerconf's `read_config`) so that every unusable file is one
  `ConfigError` naming the file (missing or blank = empty; JSON that
  raises `ValueError` beyond `JSONDecodeError`, e.g. an int of over 4300
  digits, or `RecursionError`, e.g. 100000 nested lists, is "not valid
  JSON" too, #684).
- Written only by `config.store(name, value)` (`None` removes, and prunes the groups it empties): under
  `utils.file_lock(path, required=True)` (lock `.config.json.lock`
  beside it; a refusal says "is locked by another scholar process" or
  "cannot be locked (...; check its permissions)", as notes do), by `utils.atomic_write_text`, and created mode 600 in a
  directory made 700 (`create_private` first, since
  `atomic_write_text` keeps the replaced file's mode; a user's own
  chmod is kept). The lock file is **left** after each store (empty,
  same inode next time: `test_the_lock_file_is_left_and_reused`; the
  mutant that unlinks it after use failed it): removing the file
  after the release is unsafe (a waiter takes the lock between release
  and unlink, passes filelock 4.2.12's `st_nlink` check, and is left
  holding a nameless inode while a third process locks a new file;
  removal while held is caught by that check, `_unix.py`
  `_finalize_locked_fd`), and the directory is private (700). `test_writers_at_once_lose_nothing` runs three
  writer processes of 100 stores each that start together (ready files
  and a start file); the no-lock mutant failed it 10 of 10 runs.

## Precedence (the variable wins)

`setting_source(name)` -> `(value, source)` or `None`: the variable
when set and not blank (source = the variable's name), else the file
(source = `"<name> in <path>"`), else `None`. `setting(name)` is the
value. A CLI option wins over both where there is one (`--proxy`).
The file is read at each call (no cache), and reading never raises: an
unusable file or a value that is not a string is a WARNING once per
message (`warn_once`, `WARNED`) and counts as unset, because the
providers swallow errors. Only `Setting.numeric` settings (`max_read`)
take a whole number written by hand (`300000` and `3e5` -> `"300000"`; `-s 3e5` and `SCHOLAR_MAX_READ=3e5` are still refused;
`is_whole_number`); `true`, `null`, `2.5`, lists, objects and numbers
elsewhere are refused ("must be a string,
not true"; for `max_read`: "must be a whole number or a string"). `load_config` names JSON kinds (`null`, `a list`), never
Python types.

Read at each use: Crossref/Unpaywall address and the User-Agent (per
request), `max_read` (per conversation). **Once per command**, not per
use: the proxy (`network.pin_proxy()`, called by the CLI callback after
validation; `set_proxy()` and `network.unpin_proxy()` unpin, the latter
registered with `ctx.call_on_close` so the pin ends with the command, #657; the fixtures reset
`network._proxy_pinned`), so a file edited mid-run cannot switch the
route; `scopus.view` (`ScopusProvider.__init__` -> `view_mode`, at the
import of `scholar.providers`, like `SCOPUS_VIEW` before; the provider's
fallback state depends on it); and OpenAlex's email and User-Agent
(`OpenAlexProvider.__init__` -> `pyalex.config`). A long-running
command (the TUI) keeps the values it started with. `pdf.order`: once
per run of many fetches (`fetch_pdfs`, `pdf fetch --missing`), passed
down as `order=`; at each fetch for a single fetch (`get_pdf` without
`order`: `pdf open`, a paper's PDF in the TUI). `--full-text` no longer
uses it since #676 (known links + S2 batch: `reader_fetch`'s `by_doi`).

| Setting | Variable | Reader |
|---------|----------|--------|
| `email` | `SCHOLAR_EMAIL` | `utils.contact_email` (after the overrides `OPENALEX_EMAIL`, `CROSSREF_MAILTO`, then `SCHOLAR_EMAIL`, then the file; config imported inside the function: config imports utils) |
| `proxy` | `SCHOLAR_PROXY` | `network.configured_proxy` (`--proxy` first; the route report and the callback's usage error name the source) |
| `user_agent` | `SCHOLAR_USER_AGENT` | `network.user_agent` |
| `max_read` | `SCHOLAR_MAX_READ` | `llmtools.max_read_setting` -> `parse_max_read(value, source)`; the `SettingError` names the source |
| `scopus.view` | `SCOPUS_VIEW` | `providers.scopus_view_mode` (an explicit `value` argument still wins; the warning names the source) |
| `pdf.fetch` | `SCHOLAR_PDF_FETCH` | `pdf.reader_fetch` (`on` default, `off`; `--no-fetch` wins; bad value warns once, counts as on; `check_setting_value` refuses others). Readers: `sessions grep`, `llm classify` (tools, `--grep`, `--full-text`), `llm ask`, `rq --full-text`, `sessions decide -i` (passages, model pane), each with `--no-fetch` since #676 |
| `pdf.order` | `SCHOLAR_PDF_ORDER` | `pdf.pdf_order` (routes of every fetch by DOI since #675: `doi_pdf_candidates` (`get_pdf`, `pdf open/quote`, `pdf fetch` with sources, the TUI's `p`/`o`) and `pdf fetch --missing`: `s2`, `publisher`, `unpaywall`; a cached Unpaywall link comes first whatever the order; default `publisher,s2,unpaywall` with a proxy, `s2,unpaywall,publisher` without; bad value warns once, takes the default; the just-in-time readers (#692) ask Semantic Scholar unless it leaves `s2` out: `reader_fetch` -> `KnownLinkFetch(by_doi=...)`; since #676 so do `--full-text` (`record_pdf`) and `decide -i`) |
| `tui.keys.<binding id>` | none | `config.tui_keymap()` -> `PaperReviewApp.__init__` `set_keymap` (tui.nw `sec:tui-keymap`) |

The variable names live in `SETTINGS` (config.nw) only: network.nw's
`PROXY_VAR`/`USER_AGENT_VAR` were unused after #638 and are removed
(network cannot import the table: config is imported by network, #649).

Variables only, on purpose: `SCHOLAR_CACHE_DIR`/`SCHOLAR_DATA_DIR`
(the cache compares its directory at every use; tests isolate by the
variables), the per-service email overrides, and every API key/token.

## Names, values, keys

- `check_name` accepts `SETTINGS` and `tui.keys.<id>` (exactly three
  parts) and refuses the rest with the list of names. A name with a word that is
  `key(s)`/`apikey(s)` or ends in `token|secret|password` (plural too:
  `clientsecret` counts; no suffix rule for `key`: `monkey`, `turkey`;
  words split at `.`, `_`, `-`, digits and camelCase;
  `is_credential_name`; `tui.keys` and everything below it never counts,
  `tui.keys_secret` does, #657)) gets
  `CREDENTIAL_REFUSAL`: API keys stay env-only (file is meant to be
  shown and copied; the mode does not travel with a copy; every key
  already has its variable). Decision argued in config.nw
  `sec:config-keys`.
- `scholar config NAME -s VALUE` checks the value with the reader's own
  rule before storing (`check_setting_value` in cli.nw:
  `network.validate_proxy`, `llmtools.parse_max_read`,
  `SCOPUS_VIEW_MODES`, the TUI's keymap check for `tui.keys.<id>`, see
  "The TUI's keys"); a proxy with a user name or password is refused
  (it stays in `SCHOLAR_PROXY`); refused name/value/several `-s`/a value
  of spaces only/`--settings` with NAME or `-s` = exit 2; file errors =
  exit 1. `-s ""` removes. Says when the variable is set and wins.
  The argument's metavar is `NAME`.
- Show: `scholar config [NAME]` prints `name = value` leaves (typerconf's
  form); a missing name exits 1 (like `git config`). A proxy is shown
  via `redact_proxy` everywhere (show, `--settings`). A leaf whose name
  is a credential's (`is_credential_name`), which only a hand edit
  can put there, shows `(hidden: keys belong in the environment)`.
- `--settings`: the file's path, then each setting's value and source
  (proxy from `configured_proxy`, so `--proxy` shows), or its default
  (`SETTING_DEFAULTS` in cli.nw: `max_read = 200000 (default)`, the
  default User-Agent, `scopus.view = auto (default)`; imports llmtools
  for `MAX_READ`), or "is not set" for email and proxy, which have no
  default; then stored TUI keys.
- The callback skips the stored-proxy validation for `scholar config`
  (`ctx.invoked_subcommand`), so `scholar config proxy -s ""` can
  remove a bad proxy.
- Why not `typerconf.add_config_cmd`: it reads the file when added (at
  `scholar.cli` import) and keeps it in memory; its completion
  (`complete_path_callback` -> `typerconf.get()`) reads the default
  file of `sys.argv[0]`, not `conf_path`; `write_config` is
  `open(path, "w")` (umask mode, unlocked, not atomic); it stores any
  name. The command keeps its form (`NAME`, `-s`, empty = remove).
  Also noted in typerconf 2.13: the `-s` help says values are "treated
  as JSON if possible", but `config_cmd` stores the strings as given.
- Completion (`complete_setting_name`): settings with their summaries,
  `tui.keys.`, and stored TUI keys; reads the file through the module,
  so it follows `SCHOLAR_CONFIG_DIR`.

## The TUI's keys

Textual 8.2.8: `Binding(id=...)` + `App.set_keymap({id: "k1,k2"})`
replaces that binding's keys on every screen (`Screen._binding_chain`
applies the app keymap per node); the keys given replace all the id's
keys. Every scholar binding has an id since #618 (ids name meanings
across screens: `keep`, `discard`, `notes`, `down`, `cancel`, `abort`,
...; review-sessions.md "The TUI's keys"). Textual's clash handling is
silent for id'd bindings (`apply_keymap` reports a deleted binding to
`handle_bindings_clash` only when it has no id), so
`PaperReviewApp.__init__` passes the keymap through `usable_keymap`
first, which checks the chains of nodes Textual resolves a key along
(focused widget, screen, app, with the app's priority bindings in front
of every chain, dialogs included, and a focused field's typed keys;
review-sessions.md "The TUI's keys"): a setting that takes a key from a
binding the keymap does not move, lands on a key an earlier node of its
chain holds, puts two meanings on one key, gives a priority binding a
key without Ctrl or Alt, names a key no terminal sends under that name
(`esc`, `ctrl+G`), keeps no key for terminals with (or without) the
kitty keyboard protocol (`ctrl+i` alone), or names no id is left out,
with a
notification when the TUI starts. Values are read and handed on as
Textual normalises them (`App._normalize_keymap`: `/` is `slash`). Actions keep their guards, so a
rebinding cannot weaken blind review. Each key is stripped of spaces
(`config.key_list`: by `tui_keymap` and by `config -s`, so `"s, K"` is
stored and shown as `s,K`; Textual's `_normalize_key_list` strips too,
so the TUI always read it right, #686). `scholar config tui.keys.<id>
-s` asks the TUI's own check before it stores (`check_tui_keys` in
cli.nw -> tui's `keymap_refusals(keymap)` -> `(usable, refused with
why)`, which `usable_keymap` words as warnings; importing `scholar.tui`
starts no app): with the stored keys and the new value in place, it
refuses (exit 2, file unchanged) an unknown id (`NO_SUCH_ID`, with
`difflib` close matches: "kep is the id of no key of the TUI; did you
mean keep?"), a value the check leaves out ("... cannot be used: j is
Down (tui.keys.down) in the list of papers": every clash names the
holder's id, `binding_words`; Textual's own unmovable bindings have
none; "two meanings" lists both), and a value that would leave out a
stored setting the check used ("... would leave out tui.keys.down =
x,j,down: x is Next match (tui.keys.search-next) ..."; `tui_keys_lost`);
a stored setting already left out does not refuse it. A swap takes
three stores: move the id the refusal names first (keep=e is refused
naming tui.keys.notes, so notes -> free key, keep -> e, notes -> s).
`-s ""` is never refused (the way out), but warns on stderr for each
stored setting it leaves out ("Warning: tui.keys.keep = e will now be
left out: ..."). A removal prunes the groups it empties along its name
(`config.prune_empty_groups`; no `{"tui": {"keys": {}}}` left; other
empty groups stay). The TUI still checks at start (the file may be
edited by hand).
`scholar config --keys` (#717; cli.nw "The TUI's keys", `tui_key_lines`;
tui.nw `binding_listing`) lists every id, sorted, one line: `tui.keys.<id>
= <keys>: <meaning> in <places>`, `; `-joined when the keys differ by
place (back: `escape,q,i` paper screen, `escape` model's pane); keys
after `apply_keymap` of the usable stored keymap, so in Textual's merge
order (`pagedown,z`, not the source's `z,pagedown`); a used stored id
ends `(from the file)` (as `--settings`), a refused one shows the default
with "(default; the file's j is left out: ...)", an unknown id comes last
"(from the file, left out: it names no key of the TUI)". Refuses NAME,
`-s`, `--settings` with it (exit 2). Every `-s` refusal of a TUI key ends
"(scholar config --keys lists the TUI's keys)" (`KEYS_LISTED`).
Unnamed holders show their class name (SortModal, FilterModal: not in
`holder_words`).
`test_keys_from_the_configuration` proves the plumbing with a test
subclass that has an id'd binding;
`test_a_clashing_setting_is_said_and_the_keys_stay` the check.

## Tests

`tests/conftest.py` (cache.nw) sets `SCHOLAR_CONFIG_DIR` to the
per-process temp dir at import (the providers read settings at
collection) and the `isolate_cache` fixture to
`tmp_path/"scholar_config"` per test (not created). Tests write
settings with `config.store` (the real writer).
`test_a_test_run_leaves_the_real_directories_alone` puts a scholar
configuration in the fake `XDG_CONFIG_HOME` and runs
`test_a_test_reads_no_developers_configuration` inside, which checks
the file's values read at collection (`stored_value`, not `setting`:
a developer's `SCHOLAR_EMAIL` is still set while pytest collects) and
in a test. Its first check needs the conftest's import-time setting;
its second holds under either setting. The fixture's per-test directory
is what keeps tests apart (the mutant without it failed 23 of the
116 configuration-related tests run against it).

The tests of `config.nw` do not depend on the conftest for their
isolation (#693: a run without it wrote the maintainer's real file).
Their own autouse fixture `configuration_of_its_own` sets
`SCHOLAR_CONFIG_DIR` to a directory of the test, and `store()` calls
`refuse_the_real_file_under_pytest`: while `PYTEST_CURRENT_TEST` is set
it raises `RuntimeError` (not `ConfigError`, which callers catch) for the
platform's own file, so a test elsewhere that reaches `store` without a
directory fails loudly. `test_the_tests_of_this_module_leave_the_real_file_alone`
runs a copy of `test_config.py` in a directory with no conftest, in a
child with a fake `HOME`/`XDG_CONFIG_HOME` and a minimal environment,
and checks that the fake directory is unchanged. Removing the fixture
or the guard turns it red (mutation-checked, 2026-12-12).
