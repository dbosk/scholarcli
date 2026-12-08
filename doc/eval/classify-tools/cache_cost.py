"""What Anthropic's prompt cache would have saved or cost the evaluation.

Usage: python cache_cost.py RUNS.jsonl [RUNS.jsonl ...] [--read X]

Reads the per-call input and output tokens that parse_runs.py collected
(arm B: the classifier without tools; arm C: with tools) and prices
every paper twice: as it ran, without the cache, and as it would have
cost with llm-anthropic's `cache` option on. Offline; it sends nothing.

The rules, from Anthropic's prompt caching documentation
(https://platform.claude.com/docs/en/build-with-claude/prompt-caching):

- an entry is written only at a request's cache breakpoint, and a read
  finds only entries that earlier requests wrote;
- a write costs 1.25 times the input price (5-minute lifetime), a read
  0.05 times on Claude Sonnet 5.5 and Opus 5.5 (0.1 times on most other
  models: pass --read 0.1);
- a prefix shorter than the model's minimum (512 tokens on Sonnet 5.5)
  is not cached;
- an entry lives 5 minutes from the start of the request that last
  wrote or read it.

llm-anthropic 0.31 with `cache` puts the breakpoint on the last block of
the last message, so a model call writes its whole input as one entry
and the next call of the same conversation, whose request begins with
that input, reads it and writes only what was added (the model's tool
calls and the tool results). Across papers nothing is shared: each
paper's first entry ends after the paper's own text. So, with I_k the
input tokens of call k of a paper and p the input price:

    call 1:  1.25 p I_1
    call k:  r p I_{k-1} + 1.25 p (I_k - I_{k-1})

The script checks the two conditions this needs: every paper's first
call is at least the minimum, and every paper took less than the
lifetime from its first call to its last (its wall time).
"""

import argparse
import json
from pathlib import Path

PRICE_IN = 2.0 / 1e6  # Claude Sonnet 5.5, US dollars per input token
PRICE_OUT = 10.0 / 1e6
WRITE = 1.25
MINIMUM = 512
LIFETIME_SECONDS = 300


def paper_cost(calls, read, cached):
    """Input and output cost of one paper's model calls, in dollars."""
    cost_in = cost_out = 0.0
    entry = 0
    for call in calls:
        tokens_in, tokens_out = call["in"], call["out"]
        cost_out += PRICE_OUT * tokens_out
        if not cached or tokens_in < MINIMUM:
            cost_in += PRICE_IN * tokens_in
            continue
        cost_in += read * PRICE_IN * entry
        cost_in += WRITE * PRICE_IN * (tokens_in - entry)
        entry = tokens_in
    return cost_in, cost_out


def summary(rows, read):
    """One table row's numbers for the papers of one arm."""
    plain_in = plain_out = cached_in = 0.0
    for row in rows:
        cost_in, cost_out = paper_cost(row["calls"], read, cached=False)
        plain_in, plain_out = plain_in + cost_in, plain_out + cost_out
        cached_in += paper_cost(row["calls"], read, cached=True)[0]
    papers = len(rows)
    return {
        "papers": papers,
        "one call": sum(len(row["calls"]) == 1 for row in rows),
        "input, no cache": plain_in,
        "input, cache": cached_in,
        "change": (cached_in - plain_in) / plain_in if plain_in else 0.0,
        "per paper, no cache": (plain_in + plain_out) / papers,
        "per paper, cache": (cached_in + plain_out) / papers,
        "smallest first call": min(row["calls"][0]["in"] for row in rows),
        "longest paper (s)": max(row.get("seconds") or 0 for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--read", type=float, default=0.05,
                        help="price of a cache read, times the input price")
    options = parser.parse_args()
    print(f"Cache read {options.read} x, write {WRITE} x the input price; "
          f"${PRICE_IN * 1e6:g}/${PRICE_OUT * 1e6:g} per million tokens.")
    print()
    print("| runs | arm | papers | one call | input, no cache | input, cache "
          "| change | per paper, no cache | per paper, cache "
          "| smallest first call | longest paper (s) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for path in options.runs:
        rows = [json.loads(line) for line in path.read_text().splitlines()
                if line.strip()]
        for arm in ("B", "C"):
            measured = [r for r in rows if r["arm"] == arm and r.get("calls")]
            if not measured:
                continue
            s = summary(measured, options.read)
            print(f"| {path} | {arm} | {s['papers']} | {s['one call']} "
                  f"| ${s['input, no cache']:.4f} | ${s['input, cache']:.4f} "
                  f"| {100 * s['change']:+.1f}% "
                  f"| ${s['per paper, no cache']:.4f} "
                  f"| ${s['per paper, cache']:.4f} "
                  f"| {s['smallest first call']} "
                  f"| {s['longest paper (s)']:.1f} |")
            if s["smallest first call"] < MINIMUM:
                print(f"  (a first call under {MINIMUM} tokens is not cached)")
            if s["longest paper (s)"] >= LIFETIME_SECONDS:
                print("  WARNING: a paper took longer than the cache's "
                      "lifetime; the estimate assumes every read hits")


if __name__ == "__main__":
    main()
