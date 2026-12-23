# Groups of tools, and the places that give them (#913)

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

A person chooses which groups of tools a model or an agent has, in the same
way everywhere: `--tool-groups`, else the setting `tools.PLACE`, else the
place's default. The parts:

| What | Where |
|------|-------|
| the groups, the places, reading a choice, the settings, the help | `toolgroups.nw` (light: imports no `llm`; cli.py and `scholar config` use it) |
| which tool is in which group (`TOOL_TABLE`), `offered_names` | llmtools.nw `sec:llmtools-groups`; mcp-server.md "Which tools" |
| `review` for a model that reads one paper | llmtools.nw `sec:llmtools-other-papers` |
| what is given at a turn, blindness, telling the model | llmtools.nw `sec:llmtools-chosen` (`ChosenTools`) |
| the options that say something of the groups too | cli.nw, "The groups of tools" (`chosen_tool_groups`, `without_tool_groups`, `blind_tool_groups`) |
| the TUI's list | tui.nw `sec:tui-tool-groups` (`ChatHost.choose_tools`) |

**There is no second list.** A place is a `ToolPlace` in `TOOL_PLACES`:
`reader` (the kind of reader: `paper`, `synthesis`, `mcp`; `not_at`, `also_at`
and `only_with` of a `ToolRow` name readers, not places), `gives`, `default`,
`always`, `words` (what a group is there, when `TOOL_GROUPS`' words mislead),
`option_only` (groups that its setting refuses, with the reason), `sizes`.
**To add a group** (#914): a line in `TOOL_GROUPS`, its tools' rows, and the
`gives` of each place. The option, its help, the setting, the TUI's list and
the README's table (`places_table`, a test compares) follow; `sizes` of the
places wants its count (`test_the_sizes_that_the_help_tells` names it).
`with_a_new_group` in test_llmtools.py adds one in a test, for every place.
Places with one kind of reader share the default, since a version or a record
without `groups` means the default
(`test_a_reader_has_the_same_default_wherever_it_reads`).

**A choice** is a `ChosenGroups(place, groups, by, left_out)`; `by` is
`--tool-groups`, the setting's name, or "". `without(group, why)`: refused
(`ValueError`, exit 2) when the option gave it, a line in `left_out` when a
setting did (printed by `tell_tool_groups`, after the usage checks), silent
for the default.

| Option | Together with the groups |
|--------|--------------------------|
| `llm ask --read-only` | takes `propose` and `search-add` away; since #913 the two writing tools are not offered (before, offered and refused at each call) |
| `--no-tools`, and `--full-text`/`--grep` in classify | refuse a typed `--tool-groups`; a setting says nothing about such a run |
| `--allow-new-tags` | agrees with any choice; without `propose` a new theme has no meaning told |
| `--second-screen`, `llm ask --without-decision`, `--by` and the review sample while a verdict of the session is hidden from the asker | take `review` away (`hidden_from_blind`): a reason or a note on another paper may tell the verdict (`OTHERS_MAY_TELL`) |
| `--no-examples` | takes `review` away: it shows decided papers |
| `--confirmed-examples-only`, `--exclude-tag` | agree with `review`: the scope and the labels follow them |
| `scholar mcp --decide` | adds `decide` to the choice |
| `--max-new-records` (`mcp`, `ask`) | needs `search-add` |

`tools.mcp` refuses `decide` (`option_only`): agents record only when the
command line says so. `tools.mcp` and `tools.ask` refuse `search-add` for the
same reason. `tools.tui` may hold both: there the tools propose, and the person
records, or allows the search. The conftest unsets `SCHOLAR_TOOLS_*` by
prefix.

**`ToolLimits.groups`** carries the choice (None: the default); `given(place)`
reads it, `TurnTools.groups` is it. Versions: `as_dict` names `groups` only
when they differ from the default, and `decide` not at all there (it has
`procedure["proposal"]`), so every pinned version stands. Records: `groups` in
a decision's evidence and in a section's when not the default, always in a
proposal's; `tools_changed` (turn, groups, what the model was told) when they
changed in the conversation; `other_papers` by key, with the paper id and
what was read.

**`review` beside one paper.** `PaperTools.beside = SessionTools`: a tool that
`PaperTools` has not itself comes from there (`others_tool`), so a session's
tool with a row reaches a paper's reader too. `other_papers()` makes one
`SessionTools` over the kept papers that `may_see` lets through (the rule of
`label_examples`: never the paper, a copy, a work hidden by the run or from
the reader; confirmed ones only when the run says so), sharing frame, watcher
and `TurnBudget`. Tools that both classes have to read with (`reads_either`)
take `paper`: left out, the paper itself; `search_text(paper="all")` the
others. Every answer from there starts with a line that says so
(`from_others`). `texts()` holds the paper's own text alone, so another
paper's words fail the quote check. Keys are given once per conversation
(`keys_for`); the scope is taken anew at a turn when it changed
(`refresh_others`, `SessionTools.take_scope`).

**Blindness is the conversation's own rule** (`PaperConversation.reads_blind`,
`groups_given`): `blind` (second screen, the TUI's `asks_blind`), no stored
decision, this paper hidden now, no examples. Asked at each turn, whoever
turned the group on. A group is hidden from a blind reader when it has a tool
of the class beside that the table withholds (`hidden_from_blind`).
`label_examples` stays (it is there without the group), without what is hidden.

**One rule for one asker** (cli.nw `hidden_from_model(session, rule)`, called
by `llm ask` and by the TUI's `hidden_decisions`): every decision of the
session that the asker's rule hides, whatever paper is asked about and whatever
papers a run was started for, is no example and in no scope, and while there is
one the asker is blind (no `review`). The rules: a screener with a name or in
`decide -i`, `machine_hidden_from`; `llm ask` without a name, the copies of the
sampled papers; the TUI's blind mode, `copy_of_hidden`. `decide -i` left out
only the papers of its run before, for `label_examples` too. Which machine
proposed what a human then decided is not covered: that record is told of other
papers. Proofs: `test_a_verdict_on_any_other_paper_is_not_told` (the four
askers), `test_a_blind_asker_learns_nothing_through_a_group` (every tool
called, with everything on, answers as with the defaults).

**The TUI**: `ctrl+t` (id `classify-tool`, footer "Tools") in every
conversation's pane: a `ChecklistModal`, `decide` first and highlighted, so
`ctrl+t`, Space, Enter is what `ctrl+t` alone was. Under it the highlighted
group's tools, its size here, and why not now (`group_refusal`). Refused while
a turn runs. A line under the status always names what is on, and the key as
the keymap has it (`tools_text`, `key_of`). In `llm
themes` the one choice is `propose`; what the model writes is saved at the end
of each turn (`ThemesApp.keep_writes`), and in `llm synthesize` after each
conversation, also a failed one (`text_written`). A save that fails ends
neither (`review.save_for_now` gives the reason and drops the kept file): the
conversation's tools hold the writes until a save took them, the last try is at
the end; the synthesis's session holds them, and the section is cached.

**Searching (`search`, `search-add`, #914)**, given at `mcp`, `ask` and `tui`,
never by default; not at `classify` (a run of thousands of papers would reach
every bound in its first ones), `themes` or `synthesize`. The tools
(`try_query`, `check_search`, `list_searches`, `add_search`) are methods of
`SearchTools` (llmtools.nw `sec:llmtools-searches`), below `LabelTools`, so
both kinds of reader have them. They only tell; a `SearchDesk` (searching.nw
`sec:search-desk`; `tools.searches`, one a server, a run of `ask`, an
application) does it, and `tools.searcher` is who asks.
- *One path*: `run_search` and `save_search` (searching.nw) are what `scholar
  search -n` (so `sessions retry` too) and `add_search` go through; a test
  compares the two files. `rq` and `search --review` still save by themselves
  (a query per provider; the review comes between). `check_search` and
  `sessions check` both ask by `search_provider`.
- *A try* is the search without a limit, ended by the guard once the provider
  has announced its total (`first_total_known`), so with one page (`FirstPage`);
  with a limit S2 would ask another endpoint. An answer of one page is cached
  under the add's key; a longer one's first page is asked for again.
- *Bounds* (`RequestGuard`, asked by the limiter at every request,
  ratelimit.nw `sec:ratelimit-guard`): `REQUESTS_A_RUN` 100 a quota group and
  run, a quarter of a declared daily quota, nothing once half of it is used
  or a service reports fewer than `REPORTED_KEPT` 500 left. `add_search`:
  refused when it surely brings more than `NEW_RECORDS_MOST` 2,000 new records
  (before fetching), or does (before saving), or needs more requests than are
  left. The numbers are judgement.
- *No waiting*: everything a desk asks is within `giving_up_at_once()`
  (`asking_services`), an added search too; a refusal says when the service
  can be asked again (`when_again`), and an added search that broke off is
  recorded as incomplete (`AddedSearch.failures`).
- *Memory*: an add takes about 5.9 times the session file's size beyond what
  the process holds (`doc/eval/session-memory/measure.py add`), so it is
  refused when less than `ADDING_MEMORY` 7 times is available
  (`utils.memory_available`, Linux only), with the command for the author; a
  `MemoryError` is told, with whether the file has the search.
- *Agents' words*: `list_searches` sets the query, the name and the reason of
  a machine's search apart (`set_apart`); the documents keep them plain.
- *Consent*: the TUI plans only (`asks_first`, `planned_searches`) and asks at
  leaving the pane (tui.nw `sec:tui-planned-searches`: `a`, `l`), without the
  bound on records, since the person sees the number.
- *A provider left out* (already searched there, retired by the author, not to
  be asked, no answer) is told and not recorded; one that fails during the run
  is recorded as failed. A search that a bound or a stop ends is not added.
- *The record*: `SearchRecord.added` (search-records.md).
- *What a blind reader gets*: `try_query` and `add_search` whole ("the review
  has it" is no verdict); `list_searches` without how far the screening had
  come, the reasons and the notes on retired searches; `check_search` without
  which the known studies are. Proof: the sweeps, with `SEARCH_SECRETS`
  planted, and `test_what_a_blind_searcher_is_told_does_not_follow_the_verdicts`.
- *Safety*: a query is one line of at most `QUERY_MAX` 4,000 printable
  characters, sent as one parameter; names only of registered providers that
  are available; no filter. Whatever stands in a query leaves the computer.

**Sizes** (characters a request, counted 2026-12-23, `group_size`): a paper's
reader 6,400 with its default, `review` +4,600, `propose` 1,800, `decide`
+1,000; the synthesis 10,500 to 10,800, `propose` +2,100; an agent of the
server 7,400 with `read`, `review` +3,200, `propose` +2,400, `decide` +1,400;
`search` +2,200 and `search-add` +1,000 everywhere.
No counter of tokens is installed.
