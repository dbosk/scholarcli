# Configuration file (`scholar config`, #638)

`config.py` (`config.nw`, chapter `ch:config`) wires scholar to
typerconf 3 (>= 3.0.1); each setting is declared with typerconf in the
module that reads it. `scholar config` is typerconf's command
(`typerconf.add_config_cmd(app, strict=True)`, cli.nw
`sec:config-command`).

## The file

- Running scholar from a checkout reads (and `config -s` writes) the
  real `~/.config/scholar/config.json` unless `SCHOLAR_CONFIG_DIR`
  points at a scratch directory, as for the cache and data dirs.
- `config.json` in `platformdirs.user_config_dir("scholar")`
  (`~/.config/scholar` on Linux), or in the directory
  `SCHOLAR_CONFIG_DIR` names: `config_path()`, given to typerconf by
  `typerconf.set_conf_file(lambda: str(config_path()))`, so it is
  resolved at each read. `TYPERCONF_FILE` is ignored (a test checks it).
  `set_app_name("scholar")`.
- typerconf reads and writes it: JSON nested by dotted names; missing or
  blank = empty; not an object, not JSON, or nesting deeper than 100
  objects = an error naming the file. Written under the lock
  `config.json.lock`, by an atomic replace into a file of mode 600 in a
  directory of mode 700 (a user's chmod is not kept); a removal prunes
  the groups it empties; writing the platform's real file while
  `PYTEST_CURRENT_TEST` is set raises `RuntimeError`.
- Write it in code with `typerconf.set(name, value)` (`None` removes);
  there is no scholar writer.
- The tutorial shell (cli.nw `tutorial_shell_environment`, #940) sets
  `SCHOLAR_CONFIG_DIR` to `<workspace>/scholar-config`. At each step's
  start `copy_learner_config` writes the learner's file there (mode 600,
  dir 700; a failed copy or an unreadable file is a warning) with the
  lesson's own settings (`lesson-settings.json`) laid over it, and
  `config.json.copied`: an HMAC-SHA256 of each value under a random key
  per copy (no values). `screener.name` is left out of the copy
  (`without_the_learners_name`), so that a lesson prints the same for all. `tutorial_shell_runner` turns SIGHUP/SIGTERM
  into `SystemExit(128+n)` while the shell runs (`ending_on_hangup`,
  old handlers restored), and in a `finally` `keep_lesson_settings`
  keeps only the settings the copy changed (`changed_settings` against
  the record; null = removed) and removes the copy and the record. A
  copy left by SIGKILL is read the same way at the next start; one
  without a record is dropped. pytorial never deletes a workspace, so
  nothing else may keep the address or the proxy there. The learner's
  file is remembered in `SCHOLAR_TUTORIAL_LEARNER_CONFIG`
  (`LEARNER_CONFIG_VAR`), since after the first step the process's
  `SCHOLAR_CONFIG_DIR` names the sandbox. Lessons read the learner's
  email, proxy, User-Agent, keys and so on, and a lesson's `config -s`
  writes only the copy.

## Declared settings (the owners)

`config.nw` names the owners and their names
(`typerconf.declared_in("scholar.utils", names=["email"])`, ...), so the
command imports only the owner of a name it is asked about (llmtools
imports `llm`, tui imports Textual). A test checks the list against the
registry; typerconf raises if an owner declares more or fewer names.

| Setting | Variable | Owner and reader |
|---------|----------|------------------|
| `email` | `SCHOLAR_EMAIL` | `utils.EMAIL`; `utils.contact_email` (after `OPENALEX_EMAIL`, `CROSSREF_MAILTO`) |
| `proxy` | `SCHOLAR_PROXY` | `network.PROXY` (validate `validate_proxy`, redact `redact_proxy`); `--proxy` is `PROXY.override(url, "--proxy")` via `set_proxy`; `configured_proxy()` raises `ProxyConfigError` naming the source for an unusable one |
| `user_agent` | `SCHOLAR_USER_AGENT` | `network.USER_AGENT` (default `default_user_agent`); `network.user_agent` |
| `max_read` | `SCHOLAR_MAX_READ` | `llmtools.MAX_READ_SETTING` (type `reading_budget`: a whole number above 0, as text or a number written by hand; `3e5` refused as text, taken as a number); `max_read_setting()` raises `SettingError` |
| `screener.name` | none (a shell hands its variables to agents) | `utils.SCREENER_NAME` (type `name_on_one_line`: `text` with every Unicode space as a plain one; validate `check_screener_name`: one printable line). Read by `cli.screener_name` and `cli.unused_name_words` ALONE, which first check that a person is at the keyboard; no other module may read it (review-sessions.md, "The person's name") |
| `scopus.view` | `SCOPUS_VIEW` | `providers.SCOPUS_VIEW_SETTING` (`auto`/`complete`/`standard`, lowered); `scopus_view_mode(value)` (an explicit value wins; bad = warning, `auto`) |
| `pdf.fetch` | `SCHOLAR_PDF_FETCH` | `pdf.PDF_FETCH` (`on`/`off`, lowered, default `on`); `reader_fetch` (`--no-fetch` wins; bad = warning, on). Readers: `sessions grep`, `llm classify`, `llm ask`, `rq --full-text`, `sessions decide -i` |
| `pdf.order` | `SCHOLAR_PDF_ORDER` | `pdf.PDF_ORDER` (type `pdf_order_text`: routes `s2`, `publisher`, `unpaywall`, each once, stored as `a,b`; default by `proxy_configured()`: `publisher,s2,unpaywall` with a proxy, an unusable one included, `s2,unpaywall,publisher` without); `pdf_order()` (bad = warning, the default) |
| `pdf.retry_user_agent` | `SCHOLAR_PDF_RETRY_USER_AGENT` | `pdf.PDF_RETRY_USER_AGENT` (type `text`, validate `check_user_agent`: printable ASCII 32-126, no default = no retry); `retry_user_agent()` (bad = warning, ignored). The agent of the one retry after a plain 403 for every download (#843, pdf.nw `sec:pdf-download-run`); `pdf fetch --user-agent` wins for its run |
| `tools.<place>` (`classify`, `ask`, `tui`, `themes`, `synthesize`, `mcp`) | `SCHOLAR_TOOLS_<PLACE>` | `toolgroups.TOOL_SETTINGS`, one per `TOOL_PLACES` (type `groups_setting(place)`: the text of `--tool-groups`, stored written out; `tools.mcp` refuses `decide`); `chosen_groups(place, text)` (`--tool-groups` wins; bad = warning, the default); tool-groups.md |
| `tui.keys.<binding id>` | none | `tui.TUI_KEYS`, a family (`sec:tui-keys-setting`); `stored_keymap()` -> `usable_keymap` -> `set_keymap` |

Variables only, on purpose: `SCHOLAR_CACHE_DIR`/`SCHOLAR_DATA_DIR`
(the cache compares its directory at every use; tests isolate by the
variables; for the same reason there is no `pdf.cache_dir` (#883): a
trial run with a scratch `SCHOLAR_CACHE_DIR` reads the real
configuration, so its `pdf clear` would empty the real PDF cache; a
link at `<cache>/pdfs` moves the PDFs), the per-service email overrides, and every API key/token
(`protect_credentials`: a credential's name is refused by `-s` with
scholar's `CREDENTIAL_REFUSAL`, and one written by hand is shown as
`(hidden: keys belong in the environment)`; argued in config.nw
`sec:config-keys`). A proxy may hold a user name and password in the
file (maintainer's decision, 2026-12-14); it is shown redacted
everywhere.

## Precedence and reading

The variable when set and not blank, else the file, else the default;
`--proxy` over all three. Values are text (`config.text`: strips, blank =
unset, `true`/numbers/lists refused) except where the type says.
Readers deep in requests use `S.get_or_default()`, which never raises
(typerconf >= 3.0.1: a file that cannot be read too): a value or file
that cannot be used is one WARNING per message (`typerconf.warn_once`,
`typerconf.WARNED`) and the default applies. `S.get()` raises
`typerconf.SettingError` (a `ValueError`): `"<VARIABLE>: <why>"` or
`"<name> in <path>: <why>"`.

Read at each use: the email and the User-Agent (per request),
`max_read` (per conversation). **Once per command**: the proxy
(`network.pin_proxy()` in the CLI callback, which raises
`ProxyConfigError` -> `typer.BadParameter` for an unusable one; skipped
for `scholar config`, so `config proxy -u` can remove a bad proxy;
`unpin_proxy` via `ctx.call_on_close`, #657); `scopus.view`
(`ScopusProvider.__init__`), and OpenAlex's email and User-Agent
(`OpenAlexProvider.__init__` -> `pyalex.config`). The TUI keeps the
values it started with. `pdf.order`: once per run of many fetches
(`fetch_pdfs`, `pdf fetch --missing`, passed as `order=`), at each fetch
for a single one (`get_pdf` without `order`). `pdf.retry_user_agent`:
once per download run (`download_run`), so once per command, at its
first download (the CLI callback begins the command's state; outside a command, at
each call of `download_pdf`/`resolve_doi_landing`/`get_pdf`).

## The command

typerconf's: `scholar config [NAME]` shows `name = value` leaves;
`NAME -s VALUE` stores after the setting's type and check; `NAME -u`
removes (`-s ""` is refused as no value); `--settings [NAME]` lists
values and sources (`(default)`, `(from SCOPUS_VIEW)`,
`(from max_read in <path>)`, `email is not set (...)`). Silent on
success; notes on stderr that a set variable wins. Refused name, value,
or option combination = exit 2 ("no setting emial (did you mean
email?)"); a missing name, a file that cannot be read or written = 1.
Completion: stored paths, then the declared names (`tui.keys.` for the
family, its ids once typed).

## The TUI's keys

Textual 8.2.8: `Binding(id=...)` + `App.set_keymap({id: "k1,k2"})`
replaces that binding's keys on every screen (`Screen._binding_chain`
applies the app keymap per node); the keys given replace all the id's
keys. Every scholar binding has an id since #618 (ids name meanings
across screens: `keep`, `discard`, `notes`, `down`, `cancel`, `abort`,
...; review-sessions.md "The TUI's keys"); the TUI of `llm themes`
(`ThemesApp`, #832) reads the same keymap, with one id of its own,
`save-grouping` (`ctrl+y`). Textual's clash handling is
silent for id'd bindings (`apply_keymap` reports a deleted binding to
`handle_bindings_clash` only when it has no id), so
`PaperReviewApp.__init__` (and `ThemesApp`'s) passes the keymap through `usable_keymap`
first, which checks the chains of nodes Textual resolves a key along
(focused widget, screen, app, with the app's priority bindings in front
of every chain, dialogs included, and a focused field's typed keys;
review-sessions.md "The TUI's keys"): a setting that takes a key from a
binding the keymap does not move, lands on a key an earlier node of its
chain holds, puts two meanings on one key, gives a priority binding a
key without Ctrl or Alt, names a key no terminal sends under that name
(`esc`, `ctrl+G`), keeps no key for terminals with (or without) the
kitty keyboard protocol (`ctrl+i` alone), or names no id is left out,
with a notification when the TUI starts. Values are read and handed on
as Textual normalises them (`App._normalize_keymap`: `/` is `slash`).
Actions keep their guards, so a rebinding cannot weaken blind review.

The family `tui.TUI_KEYS` (tui.nw `sec:tui-keys-setting`):
- type `key_list`: keys separated by commas, each stripped (`"s, K"` is
  stored as `s,K`, #686); a list written by hand is joined.
- validate `check_keys(name, keys, conf)`: `keymap_refusals` with the
  keys stored in `conf` and the new ones in place; refuses an id no
  binding has (`NO_SUCH_ID`, with `difflib` matches: "kep is the id of
  no key of the TUI; did you mean keep?") and keys the check leaves out
  ("j cannot be used: j is Down (tui.keys.down) in the list of papers");
  both end "(scholar config tui.keys --settings lists the TUI's keys)"
  (`KEYS_LISTED`). typerconf runs it on `-s` (exit 2, file unchanged),
  and on `--settings`, where a stored key left out shows
  "tui.keys.X cannot be used: ...".
- names `binding_ids()`; defaults `default_keys()` (only ids whose keys
  are the same wherever they are bound); member help `key_meanings()`
  ("Keep in the paper screen, the list of papers, ..."; keys per place
  for the others: back is `escape,q,i` on the paper screen, `escape` in
  the model's pane), from `binding_listing({})`.
- Keys stored or removed that leave out another stored key are kept;
  typerconf warns on stderr ("config: warning: tui.keys.keep can no
  longer be used: ..."). The first version refused such a store.
- A swap takes three stores: move the id the refusal names first (keep=e
  is refused naming tui.keys.notes, so notes -> free key, keep -> e,
  notes -> s).
- The TUI reads `stored_keymap()` (types only, no validation per key:
  `usable_keymap` checks them all at once and notifies), so a key
  written by hand that is left out is said when the TUI starts.
`test_keys_from_the_configuration` proves the plumbing with a test
subclass that has an id'd binding;
`test_a_clashing_setting_is_said_and_the_keys_stay` the check; cli.nw's
`TestConfigCommand` the command's side.

## Tests

`tests/conftest.py` (cache.nw) sets `SCHOLAR_CONFIG_DIR` to the
per-process temp dir at import (the providers read settings at
collection) and the `isolate_cache` fixture to
`tmp_path/"scholar_config"` per test (not created); it also clears
`--proxy` (`network.PROXY.override(None)`) and `typerconf.WARNED`.
Tests write settings with `typerconf.set` (the real writer).
`test_a_test_run_leaves_the_real_directories_alone` puts a scholar
configuration in the fake `XDG_CONFIG_HOME` and runs
`test_a_test_reads_no_developers_configuration` inside, which checks
the file read at collection (`typerconf.get()` == `{}`) and in a test.

The tests of `config.nw` do not depend on the conftest for their
isolation (#693): their autouse fixture `configuration_of_its_own` sets
`SCHOLAR_CONFIG_DIR` to a directory of the test, and typerconf refuses
to write the platform's file under pytest.
`test_the_tests_of_this_module_leave_the_real_file_alone` runs a copy of
`test_config.py` in a directory with no conftest, in a child with a fake
`HOME`/`XDG_CONFIG_HOME`, and checks that the fake directory is
unchanged.
