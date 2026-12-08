"""Write summary.md from runs.jsonl: cost, full texts, agreement, errors.

Usage: python summarize.py RUNS.jsonl SUMMARY.md
"""

import itertools
import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = ("supports-claim", "qualifies-claim", "adjacent-subtopic",
              "off-topic-false-hit")


def category(tags):
    found = [t for t in tags or [] if t in CATEGORIES]
    return found[-1] if found else None


def row(name, values, digits=0):
    fmt = f"{{:,.{digits}f}}"
    return (f"| {name} | {fmt.format(st.mean(values))} | "
            f"{fmt.format(st.median(values))} | {fmt.format(min(values))} | "
            f"{fmt.format(max(values))} | {fmt.format(sum(values))} |")


FOLLOW_UP_QUESTION_TOKENS = 100  # assumed length of a follow-up question
PRICE_IN = 2.0 / 1e6


def follow_up_first_call(calls) -> tuple[float, float]:
    """ESTIMATE: input cost of a follow-up's first model call, without and
    with the cache, when asked within 5 minutes of the classification.

    Its input is the last call's input I_K, that call's output O_K and the
    question q; with the cache, I_K is read (0.1x) and O_K + q written
    (1.25x).
    """
    last_in, last_out = calls[-1]["in"], calls[-1]["out"]
    fresh = last_out + FOLLOW_UP_QUESTION_TOKENS
    plain = PRICE_IN * (last_in + fresh)
    cached = PRICE_IN * (0.1 * last_in + 1.25 * fresh)
    return plain, cached


def main(runs_path, out_path):
    runs = [json.loads(l) for l in Path(runs_path).read_text().splitlines()]
    by = {(r["n"], r["arm"]): r for r in runs}
    papers = sorted({r["n"] for r in runs})
    out = ["# Classifier without tools (B) vs with tools (C), old decision (A)",
           "",
           f"{len(papers)} papers (seed 20261208), Sonnet 5.5 "
           "(anthropic/claude-sonnet-5-5) in B and C, both run with "
           "--no-examples --no-enrich, one paper per run. Prices: $2/M input, "
           "$10/M output.", ""]
    for arm in ("B", "C"):
        r = [by[n, arm] for n in papers]
        out += [f"## Arm {arm}: cost and work per paper", "",
                "| measure | mean | median | min | max | total |",
                "|---|---|---|---|---|---|",
                row("input tokens", [x["tokens_in"] for x in r]),
                row("output tokens", [x["tokens_out"] for x in r]),
                row("cost, USD", [x["cost_usd"] for x in r], 4)]
        if arm == "C":
            out.append(row("cost with caching, USD (ESTIMATE)",
                           [x["cost_usd_cached_estimate"] for x in r], 4))
        out += [row("model calls", [x["model_calls"] for x in r], 2),
                row("tool calls", [x["tool_calls"] for x in r], 2),
                row("characters returned by tools",
                    [x["chars_returned"] for x in r]),
                row("characters read by read_passage/read_section",
                    [x["chars_read_fulltext"] for x in r]),
                row("wall time, s", [x["seconds"] for x in r], 1), ""]
        if arm == "C":
            out += ["Model calls per paper: " + ", ".join(
                        f"{k}: {v}" for k, v in sorted(
                            Counter(x["model_calls"] for x in r).items())),
                    "",
                    "Tool calls by tool: " + ", ".join(
                        f"{k}: {v}" for k, v in Counter(
                            t["tool"] for x in r for t in x["tools"]
                        ).most_common()),
                    "", ]
    c_runs = [by[n, "C"] for n in papers]
    plain_cached = [follow_up_first_call(x["calls"]) for x in c_runs]
    out += ["Follow-up ESTIMATE (not measured): a second question to C within "
            "5 minutes. Its first model call's input is the last call's input "
            f"I_K + that call's output O_K + the question (assumed "
            f"{FOLLOW_UP_QUESTION_TOKENS} tokens); with the cache I_K is read "
            "at 0.1x and the rest written at 1.25x. Input cost of that first "
            "call, mean over papers: "
            f"${st.mean(p for p, _ in plain_cached):.4f} without the cache, "
            f"${st.mean(c for _, c in plain_cached):.4f} with it "
            f"({100 * (1 - sum(c for _, c in plain_cached) / sum(p for p, _ in plain_cached)):.0f} "
            "percent less). Further calls of that turn and its output are not "
            "estimated.", ""]
    if "text_read_percent" in c_runs[0]:
        readers = [x for x in c_runs if x["reading_tool_called"]]
        out += ["## How much C read", "",
                f"C called a reading tool (outline, read_section, read_passage, "
                f"search_text) on {len(readers)} of {len(c_runs)} papers; "
                f"read_passage or read_section on "
                f"{sum(any(t in ('read_passage', 'read_section') for t in x['tools_called']) for x in c_runs)}. "
                "Text read is scholar's count of distinct characters of the "
                "full text returned to the model (passages read and search "
                "hits).", "",
                "| paper | verdict | tools | text read, chars | percent of text | cost, USD |",
                "|---|---|---|---|---|---|"]
        for x in readers:
            out.append(f"| {x['n']} | {x['status']} | "
                       f"{', '.join(x['tools_called'])} | "
                       f"{x.get('text_read_chars_reported', 0):,} | "
                       f"{x.get('text_read_percent', 0)} | {x['cost_usd']:.4f} |")
        quoted = sum(x["reason_quotes"]["quotes"] > 0 for x in c_runs)
        out += ["", f"Reasons with a quotation of 20+ characters: {quoted} of "
                f"{len(c_runs)} (full-text-only quotes: "
                f"{sum(x['reason_quotes']['in_full_text_only'] for x in c_runs)}).",
                ""]
    out += ["Caching ESTIMATE (not measured): with I_k the input tokens of "
            "model call k of a paper's turn, I_0 = 0, p = $2/M,",
            "cost_in = sum_k [0.1 p I_{k-1} + 1.25 p (I_k - I_{k-1})]; "
            "output priced as usual. A one-call paper costs more under it "
            "(the whole input is a cache write at 1.25x).", ""]
    have = [n for n in papers if by[n, "A"]["full_text"]]
    out += ["## Full texts", "",
            f"Cached full text usable: {len(have)} of {len(papers)} papers "
            f"(papers {', '.join(map(str, have))}). Characters of full text "
            "the tools arm read on those: "
            + ", ".join(str(by[n, 'C'].get('text_read_chars_reported',
                                            by[n, 'C']['chars_read_fulltext']))
                        for n in have)
            + "; tool calls on those: "
            + ", ".join(str(by[n, 'C']['tool_calls']) for n in have) + ".",
            ""]
    out += ["## Agreement", "",
            "| pair | verdict agrees | category agrees |", "|---|---|---|"]
    for a, b in itertools.combinations("ABC", 2):
        v = sum(by[n, a]["status"] == by[n, b]["status"] for n in papers)
        c = sum(category(by[n, a]["tags"]) == category(by[n, b]["tags"])
                for n in papers)
        out.append(f"| {a}-{b} | {v}/{len(papers)} | {c}/{len(papers)} |")
    out += ["", "Verdicts per arm: " + "; ".join(
        f"{arm}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(
            by[n, arm]["status"] for n in papers).items()))
        for arm in "ABC"), ""]
    out += ["Papers where the arms differ (verdict/category):", ""]
    for n in papers:
        cells = [(by[n, a]["status"], category(by[n, a]["tags"]))
                 for a in "ABC"]
        if len(set(cells)) > 1:
            out.append(f"- {n} {by[n, 'A']['paper_id']}: " + "; ".join(
                f"{a} {s}/{c}" for a, (s, c) in zip("ABC", cells)))
    out += ["", "## Errors and refusals", ""]
    problems = [(r["n"], r["arm"], r["exit"], r["problems"]) for r in runs
                if r["arm"] != "A" and (r["exit"] or r["problems"]
                                        or r["status"] == "pending")]
    out.append("None: every run exited 0, no refusal, no paper left "
               "pending." if not problems else
               "\n".join(f"- {p}" for p in problems))
    Path(out_path).write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
