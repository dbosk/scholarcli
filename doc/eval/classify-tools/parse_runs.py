"""Collect the measurements of every run into runs.jsonl.

Usage: python parse_runs.py SAMPLE.json FULLTEXTS.json SCRATCH LOGDIR OUT.jsonl

One line per paper and arm. Arm A is the stored old decision (from the
sample; no measurements). Arms B and C come from the run logs (tokens
per model call, tool calls and the characters each returned, wall
time, exit status) and from the decision in the arm's session copy
(verdict, tags, reason, confidence, the tools' record of what was
read).

Cost in US dollars, Sonnet 5.5: $2 per million input and $10 per million
output tokens. ESTIMATE with prompt caching (5-minute TTL): a model
call reads the previous call's whole input from the cache (0.1 x input
price) and writes its new part (1.25 x input price):
    cost_in = sum_k [0.1 p I_{k-1} + 1.25 p (I_k - I_{k-1})],  I_0 = 0,
with I_k the input tokens of call k and p the input price.
"""

import json
import re
import sys
from pathlib import Path

PRICE_IN = 2.0 / 1e6
PRICE_OUT = 10.0 / 1e6
CACHE_READ = 0.1
CACHE_WRITE = 1.25

MODEL_CALL = re.compile(r"model call (\d+): ([\d,]+) in, ([\d,]+) out")
TOOL_CALL = re.compile(r"^\s+tool call (\d+)/\d+: (\w+)\((.*)\)$")
TOOL_RESULT = re.compile(r"^\s+([\d,]+) characters(.*)$")
TOKENS_LINE = re.compile(r"tokens: (\d+) in,? (\d+) out")


def number(text: str) -> int:
    return int(text.replace(",", ""))


def cost(tokens_in: int, tokens_out: int) -> float:
    return tokens_in * PRICE_IN + tokens_out * PRICE_OUT


def cached_cost(calls: list[tuple[int, int]]) -> float:
    total, previous = 0.0, 0
    for tokens_in, tokens_out in calls:
        total += CACHE_READ * PRICE_IN * previous
        total += CACHE_WRITE * PRICE_IN * max(tokens_in - previous, 0)
        total += PRICE_OUT * tokens_out
        previous = tokens_in
    return total


READING_TOOLS = ("outline", "read_section", "read_passage", "search_text")
QUOTE = re.compile(r'["\u201c]([^"\u201c\u201d]{20,})["\u201d]')
TEXT_READ = re.compile(r"^Turns: .*text read: ([\d,]+) characters \((\d+) percent\)",
                       re.MULTILINE)


def normal(text: str) -> str:
    """Lower case, letters and digits only, single spaces."""
    return " ".join(re.sub(r"[^0-9a-z]+", " ", text.lower()).split())


def quote_sources(reason: str, abstract: str, full_text: str | None) -> dict:
    """Quotes in a reason (20+ characters) and where they are found."""
    quotes = QUOTE.findall(reason or "")
    abstract_n = normal(abstract or "")
    full_n = normal(full_text) if full_text else ""
    found = {"quotes": len(quotes), "in_abstract": 0,
             "in_full_text_only": 0, "found_nowhere": 0}
    for quote in quotes:
        q = normal(quote)
        if q and q in abstract_n:
            found["in_abstract"] += 1
        elif q and full_n and q in full_n:
            found["in_full_text_only"] += 1
        else:
            found["found_nowhere"] += 1
    return found


def merged_length(spans) -> int:
    return sum(end - start for start, end in spans or [])


def parse_log(path: Path) -> dict:
    header_line, _, rest = path.read_text().partition("\n")
    header = json.loads(header_line)
    stdout, _, stderr = rest.partition("\n--- stderr ---\n")
    calls, tools = [], []
    result_due = False
    for line in stdout.splitlines():
        if m := MODEL_CALL.search(line):
            calls.append((number(m[2]), number(m[3])))
            result_due = False
        elif m := TOOL_CALL.match(line):
            tools.append({"tool": m[2], "arguments": m[3]})
            result_due = True
        elif result_due:
            # The line after a tool call: "N characters", or the error
            # text the tool returned (e.g. "The full text cannot be read").
            if m := TOOL_RESULT.match(line):
                tools[-1]["returned"] = number(m[1])
                if m[2].strip():
                    tools[-1]["note"] = m[2].strip()
            else:
                tools[-1]["returned"] = 0
                tools[-1]["error"] = line.strip()
            result_due = False
    totals = TOKENS_LINE.findall(stdout.replace(",", ""))
    if not calls and totals:
        tokens_in, tokens_out = map(int, totals[-1])
        calls = [(tokens_in, tokens_out)]
    title = header["paper_id"] + ":"
    problems = [
        line.strip()
        for line in (stdout + "\n" + stderr).splitlines()
        if re.search(r"refus|fail|error|cut short|left pending: [1-9]", line, re.I)
        and "current searches of this session failed" not in line
        and not line.startswith(title)
        and not line.strip().startswith("tool call")
    ]
    return {"header": header, "calls": calls, "tools": tools,
            "problems": problems}


def main(sample_path, fulltexts_path, scratch, logdir, out_path):
    sample = json.loads(Path(sample_path).read_text())["papers"]
    fulltexts = {
        (f["session"], f["paper_id"]): f
        for f in json.loads(Path(fulltexts_path).read_text())
    }
    copies = {}
    lines = []
    for n, paper in enumerate(sample, 1):
        key = (paper["session"], paper["paper_id"])
        full = fulltexts[key]
        old = paper["old"]
        lines.append({
            "n": n, "arm": "A", "session": key[0], "paper_id": key[1],
            "pilot": paper["pilot"], "full_text": full["usable"],
            "status": old["status"], "tags": old["tags"],
            "reason": old.get("reason", old["llm_reason"]),
            "confidence": old["llm_confidence"], "source": old.get("source"),
            "prompt_version": old["llm_prompt_version"],
        })
        for arm in ("B", "C"):
            log = Path(logdir) / arm / f"{n:02d}.log"
            if not log.exists():
                continue
            if (arm, key[0]) not in copies:
                data = json.loads(
                    (Path(scratch) / f"data{arm}" / "review_sessions"
                     / f"{key[0]}.json").read_text()
                )
                copies[arm, key[0]] = {
                    d["paper_id"]: d for d in data["decisions"]
                }
            decision = copies[arm, key[0]][key[1]]
            parsed = parse_log(log)
            calls = parsed["calls"]
            tokens_in = sum(c[0] for c in calls)
            tokens_out = sum(c[1] for c in calls)
            evidence = decision.get("llm_evidence") or {}
            line = {
                "n": n, "arm": arm, "session": key[0], "paper_id": key[1],
                "pilot": paper["pilot"], "full_text": full["usable"],
                "status": decision.get("status"),
                "tags": decision.get("tags"),
                "reason": decision.get("llm_reason"),
                "confidence": decision.get("llm_confidence"),
                "prompt_version": decision.get("llm_prompt_version"),
                "tokens_in": tokens_in, "tokens_out": tokens_out,
                "model_calls": len(calls),
                "calls": [{"in": i, "out": o} for i, o in calls],
                "tool_calls": len(parsed["tools"]),
                "tools": parsed["tools"],
                "chars_returned": sum(
                    t.get("returned", 0) for t in parsed["tools"]
                ),
                "chars_read_fulltext": merged_length(evidence.get("read")),
                "chars_searched_fulltext": merged_length(
                    evidence.get("searched")
                ),
                "fulltext_unknown": evidence.get("unknown"),
                "seconds": parsed["header"]["seconds"],
                "exit": parsed["header"]["exit"],
                "problems": parsed["problems"],
                "cost_usd": round(cost(tokens_in, tokens_out), 6),
            }
            names = [t["tool"] for t in parsed["tools"]]
            line["tools_called"] = sorted(set(names))
            line["reading_tool_called"] = any(n in READING_TOOLS for n in names)
            stdout = log.read_text()
            if m := TEXT_READ.search(stdout):
                line["text_read_chars_reported"] = number(m[1])
                line["text_read_percent"] = int(m[2])
            text = None
            if full["usable"] and full.get("text_files"):
                text = Path(full["text_files"][0]).read_text(errors="replace")
            line["reason_quotes"] = quote_sources(
                line["reason"], decision["paper"].get("abstract"), text
            )
            if arm == "C":
                line["cost_usd_cached_estimate"] = round(cached_cost(calls), 6)
            lines.append(line)
    Path(out_path).write_text(
        "".join(json.dumps(line) + "\n" for line in lines)
    )
    print(f"{len(lines)} lines")


if __name__ == "__main__":
    main(*sys.argv[1:6])
