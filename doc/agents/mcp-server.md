# The MCP server

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## The MCP server (#893)

`scholar mcp SESSION` (cli.nw `sec:mcp-command`; mcpserver.nw, chapter
`mcpserver-module`) serves `ReaderTools` (llmtools.nw
`sec:llmtools-reader`) to agents over streamable HTTP on 127.0.0.1. It
defines no tool of its own: a missing one goes into llmtools.nw.

**Agents are told apart by the argument `agent`, not by a protocol
session.** The protocol's revision 2026-07-28 has no sessions, Claude Code
(from 2.1.323) speaks it, and the subagents of one Claude Code session
share its connection. `offered_tool` adds `agent` to every schema (never
required), `SharedSession.call` takes it off. Without a name a call has a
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
that is not offered is told and logged like any. Reading changes nothing in the session.

**Scope**: the kept papers; `--limit PATTERN` (`command_limit`), `--ids
FILE` (`parse_screen_sheet`: a sheet or a list), both: the pattern selects
among the listed. There is no `--pending`: `--limit '~s pending'`.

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
Ctrl-C does something, ending it with the verdicts in the journal, exit 1.
At the stop `PatternPool.stop` ends the pattern processes, so that searches
end soon; "Stopped." comes when no call runs. A Ctrl-C during that wait ends
the process at once (`os._exit`, everything saved by then).

**The terminal**: a line per call on stderr (`ToolCall.line`), `--log
FILE` JSON lines with the whole answer (new file mode 0600). Whatever an
agent wrote is made `utils.printable` before it is printed (escapes
shown, never obeyed): `call_text` for every watcher, the whole line here,
JSON's escapes in the log. Anything new that prints an agent's words does
the same. `FileWatch`
says once per save that another process saved the session; there is no
reload.

**Deciding (`--decide`, `sec:mcp-decide`).** Off by default; without it
`record_decision` is not listed and a call is the protocol's unknown tool.
`DecidingTools(ReaderTools)` (llmtools.nw) has the tool, one paper a call;
`VerdictRecorder.record` checks and stores.
- *Checks*: `cli.agent_verdict_line` writes the verdict as a line of a
  verdicts file and has `parse_verdicts_file` read it;
  `cli.agent_verdict_problems` says what `check_verdicts` found, the
  checks of `sessions decide` and `sessions screen` (decision-checks.md,
  "One function"): what `--strict` refuses is refused. The test
  `test_what_is_refused_is_what_decide_refuses` gives each bad line to
  both. Quotes may also be of the full text. All problems are told at once,
  framed. A paper held twice is refused.
- *Who*: `agent` is required and is the screener's name (`agent_by`), or
  `--by NAME` for all. It is a claim, not a proof: all agents share the
  token. A key per person is planned, so the check of a request's key stays
  in one function (`may_ask`), the agent's name in one (`agent_name`), and
  the name stored in one (`VerdictRecorder.screener`). Batch: the sheet's id, else `mcp-<time>`.
- *The last verdict of a screener in a run is the whole verdict*: its
  labels are those of the last call and those from before the screener's
  first (`before_this_run`; `before` in the verdict and in the journal;
  `cli.record_verdicts(before=)`). `sessions decide` still adds. The answer
  is read back from the record (`stored_verdict`).
- *What was read*: `text_evidence`, the text's sha256, stored as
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

**Durability (`agentjournal.py`, tangled from mcpserver.nw).** A verdict is
appended to `<session>.json.agents-<time>-<random>.jsonl` and fsynced
before it is put in the session and before the agent is told; the journal
is emptied after a save that has it (`AgentJournal.clear`) and deleted at an
orderly stop. The server holds the journal's lock (`file_lock`), which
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
"The verdict that loses is kept"). On a paper that two servers, or a server
and `sessions decide`, decided, the later save stands and the other verdict
is in the paper's history. A verdict put in from a left journal goes beside
a decision that a human or a later screener made since (`put_verdict`).
Known: a DOI-less copy decided here while another process folds it comes back
as a record of its own with the verdict; `sessions reconcile` folds it again.

**Saving**: after 100 verdicts, 600 s after the first unsaved, SIGUSR1, and
at the stop, in the thread of `VerdictRecorder.saving`; the first after
`keep_copy_before_run(..., "pre-mcp")`. A save reads the file once. A
refused save deletes the copy that
`refused_save` made (the journal is smaller and has it all), is told, and
tried again after 600 s; at the stop the journal stays, exit 1. After a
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
