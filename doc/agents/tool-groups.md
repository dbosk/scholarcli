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
| `llm ask --read-only` | takes `propose` away; since #913 the two writing tools are not offered (before, offered and refused at each call) |
| `--no-tools`, and `--full-text`/`--grep` in classify | refuse a typed `--tool-groups`; a setting says nothing about such a run |
| `--allow-new-tags` | agrees with any choice; without `propose` a new theme has no meaning told |
| `--second-screen`, `llm ask --without-decision`, `--by` and the review sample while a verdict of the session is hidden from the asker | take `review` away (`hidden_from_blind`): a reason or a note on another paper may tell the verdict (`OTHERS_MAY_TELL`) |
| `--no-examples` | takes `review` away: it shows decided papers |
| `--confirmed-examples-only`, `--exclude-tag` | agree with `review`: the scope and the labels follow them |
| `scholar mcp --decide` | adds `decide` to the choice |

`tools.mcp` refuses `decide` (`option_only`): agents record only when the
command line says so. `tools.tui` may hold it: there it is the tool that
proposes, and the person records. The conftest unsets `SCHOLAR_TOOLS_*` by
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

**Sizes** (characters a request, counted 2026-12-23, `group_size`): a paper's
reader 6,400 with its default, `review` +4,600, `propose` 1,800, `decide`
+1,000; the synthesis 10,500 to 10,800, `propose` +2,100; an agent of the
server 7,400 with `read`, `review` +3,200, `propose` +2,400, `decide` +1,400.
No counter of tokens is installed.
