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
in threads (`CALLS_AT_ONCE` 16). Reading changes nothing in the session.

**Scope**: the kept papers; `--limit PATTERN` (`command_limit`), `--ids
FILE` (`parse_screen_sheet`: a sheet or a list), both: the pattern selects
among the listed. There is no `--pending`: `--limit '~s pending'`.

**Blind** (`--blind`, needs a scope): in the tool classes, see
llm-screening.md "Labels, readers and blindness". `everything_asked` in
test_llmtools.py asks every method for everything and
`session_with_secrets` plants the words; a new tool or a new thing that
tells a verdict goes into both.

**The library**: `mcp>=2.4,<3`, imported inside the functions that serve
(some two seconds). `Server.streamable_http_app` does the protocol, the
`Host` and `Origin` checks and the body limit (`BODY_MAX`, 1 MiB); ours is
`TokenCheck` around it. The token is new at each start or
`SCHOLAR_MCP_TOKEN` (at least 16 characters); it is printed once, in the
line for `claude mcp add`, and in no log. `stopping_on_signals` puts a
handler of ours around the server's run, since uvicorn raises a SIGTERM
again after it stops, which would end the process before the command has
finished.

**The terminal**: a line per call on stderr (`ToolCall.line`), `--log
FILE` JSON lines with the whole answer (new file mode 0600). Whatever an
agent wrote is made `llmtools.printable` before it is printed (escapes
shown, never obeyed): `call_text` for every watcher, the whole line here,
JSON's escapes in the log. Anything new that prints an agent's words does
the same. `FileWatch`
says once per save that another process saved the session; there is no
reload.

**Tests**: test_mcpserver.py: the tools called directly and through the
server give the same texts (`CALLS`; a new tool needs a row), the
library's own client in both generations of the protocol, plain HTTP for
the refusals, and the command as a process of its own with real signals.
Measured with `doc/eval/mcp-server/measure.py` (`tab:mcp-measured`).
