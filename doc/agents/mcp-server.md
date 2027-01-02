# The MCP server

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## The MCP server (#893)

`scholar mcp SESSION` (cli.nw `sec:mcp-command`; mcpserver.nw, chapter
`mcpserver-module`) serves `ReaderTools` (llmtools.nw
`sec:llmtools-reader`) to agents over streamable HTTP on 127.0.0.1. It
defines no tool of its own: a missing one goes into llmtools.nw.

**Which tools: one table, chosen by groups (#911).** `TOOL_TABLE`
(llmtools.nw `sec:llmtools-groups`) has a `ToolRow` for each tool of scholar's
own models and of the agents: group, `writes`, `network`, what it does for a
blind reader (`BLIND_OFFERED`, `BLIND_IN_PART` with `hides`, `BLIND_WITHHELD`),
and why a kind of reader differs (`not_at`, `also_at`, `only_with`). The reason
`IN_THE_PROMPT` holds only for a prompt that has the matter: whoever makes a
turn names the tools whose matter its prompt lacks (`not_in_prompt`), and those
are offered (`list_labels` to a question, not to a classification, whose
versions stand).
`offered_names(owner, limits,
groups, blind)` makes every list from it; there is no other list. **To add a
tool**: a method marked `@model_tool` on `PaperTools`, `SessionTools` or
`ReaderTools`, and a complete row. Without one it is offered to nobody at run
time and `test_every_tool_has_a_complete_row_and_every_row_a_tool` names it; a
tool that writes in `read`/`review` counts as incomplete. The blind sweep takes
its tools from the table; an argument it does not know fails by name
(`ASKED_FOR`). Groups: `read` (always given), `review`, `propose`, `decide`
(brings `propose`), `synthesis`, `search`, `search-add` (brings `search`). The
groups, the places that give them (`TOOL_PLACES`), the
option and the settings are the same for the agents and for scholar's own
models: tool-groups.md. The setting `tools.mcp` can give all but `decide` and
`search-add`.
Without `review` a reader has no list and
no search of all papers, and its descriptions are changed so that none names
a tool it lacks (`ONE_PAPER_WORDINGS`; `test_no_reader_is_told_of_a_tool_it_has_not`
tries every choice of groups).

**Agents are told apart by the argument `agent`, not by a protocol
session.** The protocol's revision 2026-07-28 has no sessions, Claude Code
(from 2.1.323) speaks it, and the subagents of one Claude Code session
share its connection. `offered_tool` adds `agent` to every schema (required
of a tool that writes), `SharedSession.call` takes it off. Without a name a call has a
fresh reader: right answers, but no search goes on. The server is
`stateless_http`, so older clients get no session id either.

**Shared and separate.** `SharedSession`: the session, `decisions` (the
scope, fixed at the start), `keys`, `themes`, `texts` (the full texts
read; unusable ones are looked for again at each call,
`ReaderTools.start_turn`). Each `Reader`: a `ReaderTools` without limits
of reading (each call is a turn; a call stays bounded), a lock (its calls
take turns), a `PatternProcess`. `READERS_KEPT` 64 readers, the longest
idle goes; the records of the last search of `SEARCHES_KEPT` 8. Calls run
in threads (`CALLS_AT_ONCE` 16). A call that its client cancels gives up its
place there at once (anyio's `abandon_on_cancel`), but its thread runs to the
end and holds its agent's reader until then. So `SharedSession.running`
counts the threads, abandoned ones included, and beyond `CALLS_RUNNING` (24)
a call is answered "busy" at once. `PatternPool` bounds the processes of
regular expressions (`PATTERNS_AT_ONCE` 8; an idle one makes room). A reader dropped during a call
ends its pattern process when the call ends (`Reader.drop`). A call of a tool
that is not offered is told and logged like any. Reading changes nothing in the
session, but for the abstracts looked up with `--fetch` (below).

**Scope**: the kept papers; `--limit PATTERN` (`command_limit`), `--ids
FILE` (`parse_screen_sheet`: a sheet or a list), both: the pattern selects
among the listed. An id that a paper had before leads to it, for `--ids`, the
other commands that take ids (`decisions_by_doi_and_id`, said by
`tell_former_names`) and the tools (`SessionTools.former_names`, said by
`told_name`, #943). There is no `--pending`: `--limit '~s pending'`.

**Blind** (`--blind`, needs a scope; `--themes` lists the review's themes,
left out otherwise, `blind_themes`): in the tool classes, see
llm-screening.md "Labels, readers and blindness". `record_decision`
answers every label that `list_labels` does not show in the words for a
label nobody defined, before any other check (`hidden_labels`,
`agent_verdict_problems(hidden=)`), and of a label stored on the paper it
says only that there is one that does not fit. `blind_hints` (cli.nw) tells the user at
the start of labels without a declared kind, which are shown, and of full
texts that more kept than discarded papers in scope have ("Full text: yes"
is a hint). Blind holds only for agents without file or shell tools.
Without `--blind` the scope hides nothing (`label_examples`, `list_labels`:
whole review). `everything_asked` in
test_llmtools.py asks every method for everything and
`session_with_secrets` plants the words; a new tool or a new thing that
tells a verdict goes into both.

**A missing abstract (#844, `sec:mcp-lookups`).** With `--fetch` (the help
promises that no request is made without it) `read_abstract` looks a missing
abstract up: the server's one `LookupOnDemand` (`SharedSession.lookups`;
llm-screening.md "An abstract that a model asks for"), the papers served as
riders. Agents take turns at it; the requests are made outside the recorder's
lock, so a verdict is recorded meanwhile, and only apply and `refresh` (when an
id changed) are under it. **An abstract looked up is saved in the session, also
by a server whose agents only read**; `read_abstract` is announced as a read-only
tool all the same, as the tools are that download a PDF into the cache. Every
save is followed by `refresh` (it may bring in another process's rename), and a
new reader's keys are made from the decisions (`keys_of`), not from `self.keys`. Saved by the recorder's thread at its next look
(`save_lookups`, `looked_up`; in no journal), by a server without one at once
(`save_lookups` in cli.nw): so a server that only reads saves with `--fetch`,
opens the session for that, and its save takes up what others saved. The
terminal tells of each lookup and of the sum at the end. After the stop nothing
is kept. An agent that is refused a verdict for want of a lookup can ask for the
abstract and then decide.

**The library**: `mcp>=2.4,<3`, imported inside the functions that serve
(some two seconds). `Server.streamable_http_app` does the protocol, the
`Host` and `Origin` checks and the body limit (`BODY_MAX`, 1 MiB); ours is
`TokenCheck` around it. The token is new at each start or
`SCHOLAR_MCP_TOKEN` (at least 16 characters); a new one is printed once, as
the variable's value, and in no log. The line for `claude mcp add` names
`${SCHOLAR_MCP_TOKEN}` in single quotes: arguments are readable by every user
(/proc), and Claude Code expands the variable itself (tried with 2.1.356). A
request with two Authorization headers is refused. `Stopping` is our signal
handler around the server's run and the last save: uvicorn raises a SIGTERM
again after it stops, which would end the process before the command has
finished. The first signal stops the server; during the last save only a
Ctrl-C does something, ending it with the verdicts in the journal, exit 1
(`VerdictRecorder.interruptible`, the one place where the handler raises).
At the stop `PatternPool.stop` ends the pattern processes, so that searches
end soon; "Stopped." comes when no call runs. A Ctrl-C during that wait ends
the process at once (`os._exit`, everything saved by then); the wait looks at
it (`Stopping.impatient`), nothing is raised. Once no call runs, SIGINT is
ignored until the process ends, so "Stopped." is the last line and the exit
status is that of an ordinary stop (#909, point 3); only a lookup that no save
has taken yet keeps the usual Ctrl-C, for the last try to save it. So `serve`
run inside another program leaves SIGINT ignored after it.

**The terminal**: a line per call on stderr (`ToolCall.line`), `--log
FILE` JSON lines with the whole answer (new file mode 0600). Whatever an
agent wrote is made `utils.printable` before it is printed (escapes
shown, never obeyed): `call_text` for every watcher, the whole line here,
JSON's escapes in the log. Anything new that prints an agent's words does
the same. `FileWatch`
says once per save that another process saved the session; there is no
reload, but a server whose agents may write takes up the labels (below).

**Sheets or server** is a matter of cost, not advice: 0.009 against 0.020
dollars a paper in one small trial on titles and abstracts. The maintainer
prefers the server for screening too (#911).

**Proposing (`propose`, `sec:mcp-author`, #911).** `define_label(paper, label,
kind, meaning)` and `add_note(text, paper)` of `SessionTools`
(`sec:llmtools-session-writes`): checks and bounds of `keep_proposal`/`keep_note`
(shared with a paper's tools), stored by `apply_writes(agent=, first=, taken=)`,
inside `VerdictRecorder.keeping` (under `writing`: of two at once the second is
told; journal first).
- *Bounds*: per agent for the server's life `LABELS_PER_AGENT` 50,
  `NOTES_PER_AGENT` 50 (told in the guideline; each call is a turn, so the turn
  bounds never bite), and for the review `LABELS_WAITING` 200,
  `NOTES_WAITING` 200, said once on the terminal. Judgement.
- *Kinds*: themes; all with `--propose-criteria`. Else refused, pointing at
  `add_note`.
- *Shown before it is taken* (`show_first`): the first call answers with labels
  of nearly that name and with proposals of others that this agent has not seen
  (`unseen`, by agent), and records nothing; the same call again records. A
  name is put off `PUT_OFF_MOST` 2 times at most; what came after that is told
  with the answer that records it (`news`). An
  answer, no error (`NextStep`; also for a label that is there).
- *The one proposed first stays* is told with every list (times, `proposed_line`).
- *Agents' words are set apart* in one function, `proposed_line` (`set_apart`:
  a JSON string; `shown_name`, review.nw: a label's or an agent's name that is
  no `PLAIN_NAME`, one with a colon or parentheses, say, which `PROPOSED_NAME`
  allows). Anything new that shows an agent's words to another uses it;
  `test_no_name_passes_for_scholars_words` asks every reading tool. A name that
  comes back in those marks is read by one rule (`name_as_meant`), for every
  argument that names something (`NAMES_SOMETHING` in test_llmtools.py; a new
  argument must be put there or in `NAMES_NOTHING`). The
  classifier's and the synthesis's own prompts print names as they are. `label_name_problem` (review.nw) refuses
  what is not printable, for every way of defining and for verdict lines.
- *Near names* (`near_labels`, review.nw `sec:near-labels`: the same words in
  any order, a plural's s and what divides words aside, or the same written
  together): the proposer is
  told once of shown labels with nearly that name; a second call records it.
  Another form of a word (self-tests, self-testing) is not found.
  Not in a paper's conversation (`tells_near_names` False there).
- *Agents hear of each other's proposals* (they read `list_labels` once, at the
  start; a trial made three pairs of one theme in 70 s): each open proposal of
  another once, after the next answer, whole (`proposals_for` in `news`; not
  what the answer itself holds; the newest `PROPOSALS_TOLD` 8 and how many
  more). No tool takes a
  proposal back. Blind agents get neither, with `--themes` either.
- *Rejected and still carried*: `list_labels` says so (`rejected_proposals`);
  `sessions labels S reject` tells the author how many papers carry it and
  prints the command that takes it off, the same with `--untag`
  (`tell_or_take_off`, #919); on the papers it is no theme (#922).
- *A verdict may carry* any proposal the agent is shown (`shown_proposals`),
  but the rules of the kinds are asked without it (`reasons` in
  `agent_verdict_problems`), so it is never a reason. A rejected one is refused
  (`rejected_labels`).
- *Second screen*: may propose, as `llm classify`'s second screens may.
- *Blind*: `own` (by the agent's own name, not `--by`) is what it is shown, with
  `--themes` all open ones without whose. A name it is not shown (defined, or
  proposed or rejected by others) is taken in the same words; the author gets
  the words as a note (`note_instead`) and the terminal says so. Any new
  answer that depends on such a name belongs in `answers_about`
  (test_mcpserver.py), which compares four such names answer by answer.
  Its own entry for such a name is `noted`: the author's answer to the other's
  proposal is not told to it. A label rejected unknown to it is left out of the
  stored verdict (`note_left_out`: terminal and note), its answer unchanged. It
  is never refused for the review's bound (`over_bound` tells the user).
- *Examples* leave out what the asking agent decided in this run (`gave`).
  Scholar's own models are shown decisions of the same run, as before (#583).
- *Losing words*: `merge_label_book` itself writes the note of a proposal that
  another beats (the earlier stands), so no kill can fall between; `llm
  classify`'s too. The agent is told once (`lose`, `beaten_for`). The same note
  when the label is taken as a journal is put in.

**A label renamed or merged while the server runs** (#823): told as
"renamed to X: old" / "merged into X: old" (`label_changes(before, after,
renamed)`), an agent's own proposal stays the agent's under the new name, and
the old name in a call is read as the new one, with one line in the answer. A
blind agent is told neither of a name that it is not shown.

**The author's answers reach the running server (`sec:mcp-author`).** The saver
thread looks at the file's state twice a second (`look_at_the_file`,
`FileWatch`); if another process saved, `read_label_book` reads the four label
fields only (`utils.json_file_members`: no parse of the rest) and
`take_up_label_book` merges them and moves the baseline, without a save. Never
answer a change by saving: two servers would save in turns for ever. Work rests
ten times as long as it took (`REST_AFTER_WORK`). `telling_changes` compares
`label_states` before and after (also around a save's merge); `news` adds one
framed line to each agent's next answer, `change_for` says what a blind one may
know. Decisions and papers are not taken up.

**Deciding (`--decide`, `sec:mcp-decide`).** Off by default; without the group
`decide` `record_decision` is not listed and a call is the protocol's unknown
tool. `ReaderTools.record_decision` (llmtools.nw), one paper a call, goes to its
`recorder` (`AgentWriter`: the agent's name and the `VerdictRecorder`);
`VerdictRecorder.record` checks and stores.
- *Checks* (that a paper holds one category is in the tool's description, from
  `AUDIT_CATEGORIES`, `categories_wording`): `cli.agent_verdict_line` writes the verdict as a line of a
  verdicts file and has `parse_verdicts_file` read it;
  `cli.agent_verdict_problems` says what `check_verdicts` found, the
  checks of `sessions decide` and `sessions screen` (decision-checks.md,
  "One function"): what `--strict` refuses is refused. The test
  `test_what_is_refused_is_what_decide_refuses` gives each bad line to
  both. Quotes may also be of the full text. All problems are told at once,
  framed. A paper held twice is refused. A missing or unknown argument of any
  tool, of scholar's models too, is told in the tool's words
  (`argument_problem`, in `guarded`).
- *Who*: `agent` is required and is the screener's name (`agent_by`), or
  `--by NAME` for all. It is a claim, not a proof: all agents share the
  token. A key per person is planned, so the check of a request's key stays
  in one function (`may_ask`), the agent's name in one (`agent_name`), and
  the name stored in one (`VerdictRecorder.screener`). Batch: the sheet's id, else `mcp-<time>`.
- *The last verdict of a screener in a run is the whole verdict*: its
  labels are those of the last call and those from before the screener's
  first (`before_this_run`; `before` in the verdict and in the journal;
  `cli.record_verdicts(before=)`). `sessions decide` still adds. The answer
  is read back from the record (`stored_verdict`; a screening by kind, name
  and time, #1019).
- *What was read*: `text_evidence`, the text's sha256, and `read`,
  `searched` (also passages that a search over every paper showed), `searches`
  (of this paper's text alone, also without a match) when the agent opened it,
  `quoted_words` when its reason quotes the paper's own text (#542; without them a paper
  without an abstract is refused, decision-checks.md "A verdict on the full
  text"), stored as
  `agent_evidence` (or the screening's `evidence`); `reason_extra_texts`
  looks for the reason's quotes in that text. A scholar of 2026-12-22 or
  older (fc2477e) that saves the session drops `agent_evidence` unsaid.
- *Batch check*: `batch_findings` over a screener's verdicts of the run
  after each one; a new finding is told once, in the answer and on the
  terminal, and the verdict stands; after that the same reason, word for
  word, is refused on a further paper (`repeated_reason`). `check-batches`
  and `reset --batch` work on the stored batch.
- *Blind*: on a paper anybody else decided the one refusal is "not open for
  a decision of yours"; no other check runs, since the label check names
  stored labels.
- *Second screen* (`--second-screen`): `record_declared_screening` (cli.nw,
  shared with `sessions screen`), blind as the server was.

**Searching (`search`, `search-add`, #914, `sec:mcp-searches`).** One
`SearchDesk` for all agents (`SharedSession.searches`; tool-groups.md has the
tools and the bounds), its turns taken one at a time (`TURN_WAIT`). What others
added since an agent's last call, a user's search from another terminal too,
comes once after its next answer (`searches_news`, `SearchDesk.added_by_others`;
`SEARCHES_TOLD` 5, the newest), without the reasons for blind agents;
`SharedSession.news` writes it and the news of the labels
(`VerdictRecorder.news` gives pairs of what to say and the lines). It needs no
recorder. `add_search`
writes to the session's *file* (`save_search` loads it a second time; refused
when the memory is short, tool-groups.md), beside whatever is in
memory and in the journal; the next save of a server that writes merges the new
records into its session, and one that never saves knows them by its desk
(`SearchDesk.added`). They never join the papers served. `list_searches` reads
the records from the file when it has changed (`read_search_records`), so a
search typed elsewhere is there at once; its papers count as new to the review
until a save. No journal: a kill during the search leaves the file as it was,
and the answer comes after the save. A stop ends a search at its next request
(`SearchDesk.stop`), unadded. A call that its client gave up goes on, and its
search may be added. `--fetch` is about PDFs alone; without the groups no
search leaves the computer. The terminal tells of each added search
(`added_search_line`), and `watch.changed()` keeps the save from being told as
another process's.

**Durability (`agentjournal.py`, tangled from mcpserver.nw).** A verdict, a
proposal or a note is
appended to `<session>.json.agents-<time>-<random>.jsonl` and fsynced
before it is put in the session and before the agent is told; the journal
is emptied after a save that has it (`AgentJournal.clear`) and deleted at an
orderly stop. Lines: `{"n", "verdict"}` (unchanged since #893), `{"n",
"proposal"|"note": {"key", "record"}}`, `{"n", "withdrawn"}`; a scholar of #893
counts the middle ones as unreadable and keeps the file. `put_writing` puts one
in, once (`held`). Known: a note dismissed between a kill (after the save,
before the journal was emptied) and the recovery comes back. The server holds the journal's lock (`file_lock`), which
tells a left journal from one in use. A left one is put in by the next
`--decide` server or `sessions recover FILE` (`recover_agent_journal`);
`open_session_argument` names it in every command
(`tell_of_agents_verdicts`), `sessions list` too; `waiting_verdicts` deletes
an empty one that no process holds (never call it in the server's process:
the lock is re-entrant). One whose session is gone is only deleted
(`recover --discard`, which asks). A server that cannot make its journal ends
with exit 1. Putting in twice is
harmless: `put_back` skips what `has_verdict` finds among all the verdicts a
record has had, or a later one of the same screener. `put_verdict` is the
one way in, live and after a kill.

**Never over a human's, and never lost**: refused when given; a save has
`hands_stand`, so a human's verdict that another process saved meanwhile
stands, and the merge keeps the agent's beside it (session-integrity.md,
"The verdict that loses is kept"), also when the human decided another copy
that a process added meanwhile: the agent's copy is as it was before, its
verdict beside it (an agent never decides a paper held twice under one title,
`only_decision`; two titles under one DOI are two papers, named by decision
id, #1027: the journal keeps the last verdict of each title, and
`decision_of` finds a verdict's record by its decision id, else by its title,
so a person's verdict on one, or a kill, costs none on the other;
`put_verdict` and `save_verdicts` ask
`copies_decided_by_hand`). On a paper that two servers, or a server
and `sessions decide`, decided, the later save stands and the other verdict
is in the paper's history. A verdict put in from a left journal goes beside
a decision that a human or a later screener made since (`put_verdict`).
Known: a DOI-less copy decided here while another process folds it comes back
as a record of its own with the verdict; `sessions reconcile` folds it again.

**Saving**: after 100 entries, 600 s after the first unsaved verdict, 60 s
after a proposal or a note (or ten times the last save, if longer), SIGUSR1, and
at the stop, in the thread of `VerdictRecorder.saving`; the first after
`keep_copy_before_run(..., "pre-mcp")`. A save reads the file once. A
refused save deletes the copy that
`refused_save` made (the journal is smaller and has it all), is told, and
tried again after 600 s; at the stop the journal stays, exit 1; also when only
abstracts that were looked up were lost, in no journal (`LookupOnDemand.lost`). After a
save that gave a paper another id or took one away `SharedSession.refresh`
drops the readers and keeps the papers' keys. `record` holds `writing`, a save
too, so agents that decide wait for a save; readers do not.

**An answer is a text, and images after it (#904)**: `SharedSession.call_of`
returns the `ToolCall` (`text`, `failed`, `images`), `call` its text and
whether it is an error; only `call_tool` in `mcp_application` makes MCP
content of it. Only `page_image` has images (llm-screening.md, "Looking at
pages as images"): at most 4 a call, no budget over the calls, numbered from
1 in each call. The terminal's line counts them, the log has their bytes'
number (`image_bytes`), not the image; page and size are in the text. The
pages an agent was shown go into its verdict's `agent_evidence`
(`pages_seen`), kept by reader and paper, and a quote marked `(image, p. N)`
of one of them is not refused.

**Tests**: test_mcpserver.py: the tools called directly and through the
server give the same texts (`CALLS`; a new tool needs a row), the
library's own client in both generations of the protocol, plain HTTP for
the refusals, and the command as a process of its own with real signals.
Measured with `doc/eval/mcp-server/measure.py` (`tab:mcp-measured`).
