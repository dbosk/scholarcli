"""Measure `scholar mcp` with one agent and with several at once (#893).

Run it against a running server of a synthetic session (see
../textsearch-speed/make_session.py for the session):

    scholar mcp synth --limit '~s kept | ~s pending' > server.out &
    python measure.py "$(sed -n 1s/.*at\\ //p server.out)" TOKEN [AGENTS]

Each agent asks what a reading agent asks, one call after the other: the
list of papers, a search of every paper by words, one by a regular
expression that runs in a process of its own, and for each of ten papers
its outline, a search in it, and two passages. The script prints, for one
agent alone and for AGENTS (4) at once, how long each kind of call took
(median and longest) and the whole run, and what a fifth agent's short
reads take while the others search every paper.
"""
import statistics
import sys
import threading
import time

import requests

VERSION = "2026-07-28"


def ask(url, token, tool, **arguments):
    """The seconds one call took."""
    meta = {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {
            "name": "measure", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    started = time.monotonic()
    reply = requests.post(url, json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": tool, "arguments": arguments, "_meta": meta},
    }, headers={
        "Authorization": f"Bearer {token}", "MCP-Protocol-Version": VERSION,
        "Accept": "application/json, text/event-stream",
        "Mcp-Method": "tools/call", "Mcp-Name": tool,
    }, timeout=600)
    reply.raise_for_status()
    if '"isError":true' in reply.text.replace(" ", ""):
        raise RuntimeError(f"{tool}: {reply.text[:300]}")
    return time.monotonic() - started


def read(url, token, agent, times):
    """One agent's reading; adds its seconds to `times` by kind of call."""
    def call(kind, tool, **arguments):
        times.setdefault(kind, []).append(
            ask(url, token, tool, agent=agent, **arguments))

    number = int(agent.rsplit("-", 1)[1])
    call("list papers", "list_papers")
    call("search all, words", "search_text",
         query=f"feedback AND (benchmark OR accuracy) AND student* "
               f"AND \"{('analysis', 'method', 'tool', 'static')[number % 4]}\"")
    call("search all, pattern", "search_text",
         patterns=[r"(?:\w+\s+){2}teaching"], near=None)
    for index in range(10):
        paper = f"10.5555/synth-{number * 10 + index}"
        call("outline", "outline", paper=paper)
        call("search one", "search_text", query="feedback AND error",
             paper=paper)
        for start in (0, 20_000):
            call("passage", "read_passage", paper=paper, start=start)


def run(url, token, agents):
    """The seconds of each kind of call, and of the whole."""
    times = {}
    started = time.monotonic()
    threads = [threading.Thread(target=read, args=(url, token, name, times))
               for name in agents]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return times, time.monotonic() - started


def main():
    url, token = sys.argv[1:3]
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    read(url, token, "warm-0", {})  # the texts are read from disk once
    alone, whole = run(url, token, ["alone-0"])
    together, all_of_them = run(
        url, token, [f"agent-{n}" for n in range(count)])
    print(f"{'call':22}{'alone':>16}{f'{count} at once':>18}")
    for kind, seconds in alone.items():
        cells = [
            f"{statistics.median(s):.2f} ({max(s):.2f})"
            for s in (seconds, together[kind])]
        print(f"{kind:22}{cells[0]:>16}{cells[1]:>18}")
    print(f"{'whole run':22}{whole:>16.2f}{all_of_them:>18.2f}")

    searching = [threading.Thread(target=ask, args=(url, token, "search_text"),
                                  kwargs={"query": f"static AND tool{n % 2}*",
                                          "agent": f"search-{n}"})
                 for n in range(count)]
    for thread in searching:
        thread.start()
    short = []
    while any(thread.is_alive() for thread in searching):
        short.append(ask(url, token, "read_passage", agent="reader-0",
                         paper="10.5555/synth-5", start=0, length=2000))
    if short:
        print(f"a short read during {count} searches: median "
              f"{statistics.median(short):.2f} s, longest {max(short):.2f} s, "
              f"{len(short)} reads")


if __name__ == "__main__":
    main()
