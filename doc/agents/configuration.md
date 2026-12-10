# Configuration file (`scholar config`, #638)

`config.py` (`config.nw`, chapter `ch:config`) owns scholar's
configuration file; `scholar config` is in cli.nw `sec:config-command`.

## The file

- `config.json` in `platformdirs.user_config_dir("scholar")`
  (`~/.config/scholar` on Linux), or in the directory
  `SCHOLAR_CONFIG_DIR` names. `config_path()` computes it at each call
  and never creates the directory by reading.
- typerconf's format (JSON nested by dotted names), read and navigated
  with `typerconf.Config` (`get`/`set`/`paths`); typerconf 2.13 is a
  dependency. The file is read with `json` by `load_config` (not
  typerconf's `read_config`) so that every unusable file is one
  `ConfigError` naming the file (missing or blank = empty).
- Written only by `config.store(name, value)` (`None` removes): under
  `utils.file_lock(path, required=True)` (lock `.config.json.lock`
  beside it), by `utils.atomic_write_text`, and created mode 600 in a
  directory made 700 (`create_private` first, since
  `atomic_write_text` keeps the replaced file's mode; a user's own
  chmod is kept). `test_writers_at_once_lose_nothing` runs three
  writer processes.

## Precedence (the variable wins)

`setting_source(name)` -> `(value, source)` or `None`: the variable
when set and not blank (source = the variable's name), else the file
(source = `"<name> in <path>"`), else `None`. `setting(name)` is the
value. A CLI option wins over both where there is one (`--proxy`).
Read at each use (no cache), never raises: an unusable file or a
non-scalar value is a WARNING once per message (`warn_once`, `WARNED`)
and counts as unset, because the providers swallow errors. A number
written by hand is its text (`300000` -> `"300000"`).

| Setting | Variable | Reader |
|---------|----------|--------|
| `email` | `SCHOLAR_EMAIL` | `utils.contact_email` (after the overrides `OPENALEX_EMAIL`, `CROSSREF_MAILTO`, then `SCHOLAR_EMAIL`, then the file; config imported inside the function: config imports utils) |
| `proxy` | `SCHOLAR_PROXY` | `network.configured_proxy` (`--proxy` first; the route report and the callback's usage error name the source) |
| `user_agent` | `SCHOLAR_USER_AGENT` | `network.user_agent` |
| `max_read` | `SCHOLAR_MAX_READ` | `llmtools.max_read_setting` -> `parse_max_read(value, source)`; the `SettingError` names the source |
| `scopus.view` | `SCOPUS_VIEW` | `providers.scopus_view_mode` (an explicit `value` argument still wins; the warning names the source) |
| `tui.keys.<binding id>` | none | `config.tui_keymap()` -> `PaperReviewApp.__init__` `set_keymap` (tui.nw `sec:tui-keymap`) |

Variables only, on purpose: `SCHOLAR_CACHE_DIR`/`SCHOLAR_DATA_DIR`
(the cache compares its directory at every use; tests isolate by the
variables), the per-service email overrides, and every API key/token.

## Names, values, keys

- `check_name` accepts `SETTINGS` and `tui.keys.<id>` (exactly three
  parts) and refuses the rest with the list of names. A name matching
  `key|token|secret|password` (not a TUI key) gets
  `CREDENTIAL_REFUSAL`: API keys stay env-only (file is meant to be
  shown and copied; the mode does not travel with a copy; every key
  already has its variable). Decision argued in config.nw
  `sec:config-keys`.
- `scholar config NAME -s VALUE` checks the value with the reader's own
  rule before storing (`check_setting_value` in cli.nw:
  `network.validate_proxy`, `llmtools.parse_max_read`,
  `SCOPUS_VIEW_MODES`); refused name/value/several `-s` = exit 2;
  file errors = exit 1. Says when the variable is set and wins.
- Show: `scholar config [NAME]` prints `name = value` leaves (typerconf's
  form); a missing name exits 1 (like `git config`). A proxy is shown
  via `redact_proxy` everywhere (show, `--settings`).
- `--settings`: the file's path, then each setting's value and source
  (proxy from `configured_proxy`, so `--proxy` shows), then stored
  TUI keys.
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
applies the app keymap per node). Bindings without an id are untouched,
and **no scholar binding has an id yet**: the ids and the clash
reporting (`App.handle_bindings_clash`, a no-op by default) belong to
#618's key changes. Actions keep their guards, so a rebinding cannot
weaken blind review. `test_keys_from_the_configuration` proves the
plumbing with a test subclass that has an id'd binding.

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
in a test.
