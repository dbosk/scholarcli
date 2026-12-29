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
| `--max-new-records`, `--max-new-records-total` (`mcp`, `ask`) | need `search-add` (`new_records_alone`) |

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
papers a run was started for, with the copies of their works, is no example and
in no scope, and while there is
one the asker is blind (no `review`; `hidden_verdicts_words` says how many and
what ends it, for every asker). The rules: a screener with a name or in
`decide -i`, `machine_hidden_from`; `llm ask` without a name, the copies of the
sampled papers; the TUI's blind mode, `copy_of_hidden`. `decide -i` left out
only the papers of its run before, for `label_examples` too. The machine's call
under a human's decision follows the rule for the paper at hand
(`machine_shown_to_asker`, `told_shown`; `call_hidden` in the tools): where it
is hidden, `label_examples` and `paper_info` say "a human", without the call's
confidence, a confirmed agent's reason, or the corrected ones first (#935). Why
`review` is refused whole and not given in part: llmtools.nw
`sec:llmtools-other-papers`. Proofs: `test_what_would_tell_a_hidden_verdict_goes_with_it`, `test_a_verdict_on_any_other_paper_is_not_told` (the four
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
(`try_query`, `check_search`, `list_searches`, `add_search`, `add_work`) are methods of
`SearchTools` (llmtools.nw `sec:llmtools-searches`), below `LabelTools`, so
both kinds of reader have them. They only tell; a `SearchDesk` (searching.nw
`sec:search-desk`; `tools.searches`, one a server, a run of `ask`, an
application) does it, and `tools.searcher` is who asks.
- *One path*: `run_search` and `save_search` (searching.nw) are what `scholar
  search -n` (so `sessions retry` too) and `add_search` go through; a test
  compares the two files. `rq` asks through `run_search` too, once per
  provider (#956); it and `search --review` still save by themselves
  (a query per provider; the review comes between). `check_search` and
  `sessions check` both ask by `search_provider`. A query without words is
  refused at all of them (search-records.md, "A query without words").
- *What the review has* (`SearchDesk.holders`): `WorkMatcher(decisions,
  session)`, as the append asks, so a paper that a person keeps apart from the
  record that links it is new to a try too (#952).
- *Where a try searches* (#953, `sec:desk-fields`): as the review's own current
  queries at that provider (people's, not machines'; the most common filter
  set, of ties the latest; at a provider not asked before as at the others),
  with all their filters, unless `search_in` (`title-abstract`, `all`; there is
  no title search, since `--in` has none) or `year` is given. `how_asked` ->
  `Asked(filters, where, note)`: only the filters that the provider applies, the
  place in words (`where_words`, in every answer and in `list_searches`, never
  as options), and a note when the own queries differ. Other filters of the
  author's are told and cannot be changed. An option typed into a query
  (`typed_options`) is refused with the argument to give; nothing is sent. A
  short option, or one after a dash, only with a value that fits, `-n` and `-f`
  only beside another: a false refusal is worse than a wasted request.
- *One known work*: `add_work(doi, why)` -> `plan_work`, `carry_out_work`,
  through `sessions add`'s `work_by_doi` and `save_work` (search-records.md,
  "Works found outside the searches"). By DOI only; tries and checks show DOIs.
  The records that it may be confused with are named (`lookalikes`, #1001).
  `titles_asked_for`: a query of phrases of `TITLE_WORDS` 5 or more words that
  stand in a found title gets the hint, in the try and before the add.
- *Shown first* (`what_speaks_against`): the first `add_search` adds nothing
  when the query is a title, or when searches of the review overlap: one that
  found a fifth of the records read (`OVERLAP_SHARE`, by `found_by`), or has
  half of all the terms of the two at the same provider (`overlaps`). The same
  call again adds; it costs no request. Once per asker, search and overlapping
  search.
- *The titles of a try* (`spread_over_ranks`): `TITLES_SHOWN` 10, evenly from
  the first to the last record of the page, with rank, `new` or `in the review`.
- *Turns* (`turn`): one provider's page a turn, first come first served
  (`queue`); a remembered try needs none. Who waits longer than `TURN_WAIT` 5 s
  hears in how many seconds to come back (`seconds_left`). A try that is
  turned away half-way tells what has answered; an add is turned away whole.
- *A try* is the search without a limit, ended by the guard once the provider
  has announced its total (`first_total_known`), so with one page (`FirstPage`);
  with a limit S2 would ask another endpoint. An answer of one page is cached
  under the add's key; a longer one's first page is asked for again.
- *Bounds* (`RequestGuard`, asked by the limiter at every request,
  ratelimit.nw `sec:ratelimit-guard`): `REQUESTS_A_RUN` 100 a quota group and
  run, a quarter of a declared daily quota, nothing once half of it is used
  or a service reports fewer than `REPORTED_KEPT` 500 left. `add_search`:
  refused when it surely brings more new records than there is `room` for
  (before fetching), or does (before saving), or needs more requests than are
  left; asked in `plan` and again in `carry_out`, and with no room left nothing
  is requested. Surely new: a provider's hits above the session's size, or the
  papers of its first page that the session lacks. Papers that another process
  added are read from the file when they would decide (`take_up_others`, under
  the desk's turn, so one read serves all that wait, and paced;
  they join `SearchDesk.added`); while that rests or fails, the hits of its
  searches are taken off (`unseen_hits`). With no room left a try says so
  (`is_full`, `room_text`), to blind readers too. Room: `NEW_RECORDS_MOST` 2,000 a
  search (`--max-new-records`) and as many a run, from a server's start
  (`--max-new-records-total`, default: the bound for one search), single works
  counted too; no bound where a person is asked. The
  numbers are judgement. The guideline names the desk's own
  (`searching_guideline(groups, desk)`; a version and the sizes have the
  defaults), and a refusal (`TooManyNew`) says not to change a query for a
  bound but to ask the author, by `add_note` if the reader has it
  (`how_to_tell`).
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
- *What a blind reader gets*: `try_query`, `add_search` and `add_work` whole
  ("the review has it", and which search found how many of a page, are no
  verdicts); `list_searches`, the overlapping searches and the news of others'
  (one function, `search_line`) without how far the screening had
  come, the reasons and the notes on retired searches; `check_search` without
  which the known studies are. Proof: the sweeps, with `SEARCH_SECRETS`
  planted, and `test_what_a_blind_searcher_is_told_does_not_follow_the_verdicts`.
- *Safety*: a query is one line of at most `QUERY_MAX` 4,000 printable
  characters, sent as one parameter; names only of registered providers that
  are available; the fields and the years from a short list each; a DOI by its
  pattern. Whatever stands in a query leaves the computer.

**Sizes** (characters a request, counted 2026-12-23, `group_size`): a paper's
reader 6,400 with its default (700 more for a question, which has
`list_labels`, #929), `review` +4,600, `propose` 1,800, `decide`
+1,000; the synthesis 10,500 to 10,800, `propose` +2,100; an agent of the
server 7,400 with `read`, `review` +3,200, `propose` +2,400, `decide` +1,400;
`search` +3,100 and `search-add` +2,200 everywhere (2026-12-24, #953).
No counter of tokens is installed.
