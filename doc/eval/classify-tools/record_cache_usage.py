"""Record what llm and llm-anthropic report for a call with the prompt cache.

Usage: python record_cache_usage.py OUT.json [MODEL]

Not run by the tests: it makes real requests to an Anthropic model
(default anthropic/claude-sonnet-5-5) and costs a fraction of a cent.
It was run once, on 2026-12-09 (llm 0.38, llm-anthropic 0.31); its
output is tests/data/anthropic/cache_usage-2026-12-09.json, which the
tests replay.
Run it with scholar's Python, with the user's Anthropic key known to
llm, and SCHOLAR_CACHE_DIR/SCHOLAR_DATA_DIR pointing at scratch
directories (scholar itself is not imported).

It asks one question of a made-up text, in a chain with one trivial
tool (`paragraph`, which returns a paragraph of the text), then a
follow-up in the same conversation, all with llm-anthropic's `cache`
option, as scholar.llmtools does. The model is told to call the tool,
so the question takes two model calls: the second, which sends the
first call's input again with the tool call and its result after it,
should read the cache inside the chain, as a classification with tools
does, and the follow-up should read the whole conversation. The text is
long enough to pass the smallest cacheable prefix (512 tokens on Sonnet
5.5), so the first call should write the cache. OUT.json gets, for each
call,
what `response.usage()` returns (input, output and the details the
plugin passes through: with `cache` on, the provider's whole usage but
input and output tokens), so that the tests
of the counting (llmtools.nw, sec:llmtools-prompt-cache) can be checked
against, or replaced by, a recording. The prompt is invented and holds
no personal data; the answers are not kept.
"""

import json
import sys
from importlib.metadata import version

import llm

TEXT = " ".join(
    f"Paragraph {n}: a made-up study measured how often generated code "
    f"contained an injection flaw in task {n}, and found it in {n % 7} of "
    "twenty programs; the authors call the result preliminary."
    for n in range(1, 41)
)


def paragraph(number: int) -> str:
    """Return paragraph `number` (1 to 40) of the text."""
    return TEXT.split(" Paragraph ")[number - 1]


def record(response, step: str) -> dict:
    """What llm reports for one call."""
    usage = response.usage()
    return {"step": step, "tool_calls": len(response.tool_calls()),
            "input": usage.input, "output": usage.output,
            "details": usage.details}


def ask(conversation, text: str, step: str) -> list[dict]:
    """One turn as a chain with the tool; a record of each model call."""
    chain = conversation.chain(
        text,
        system="Answer from the text only.",
        tools=[paragraph],
        options={"cache": True},
    )
    calls = []
    for response in chain.responses():
        response.text()
        calls.append(record(response, step))
    return calls


def main():
    out = sys.argv[1]
    model_id = sys.argv[2] if len(sys.argv) > 2 else "anthropic/claude-sonnet-5-5"
    model = llm.get_model(model_id)
    conversation = model.conversation()
    calls = ask(
        conversation,
        f"{TEXT}\n\nFirst call the paragraph tool for paragraph 7, then "
        "say in one line whether its task had a flaw.",
        "question with a tool call",
    )
    calls += ask(
        conversation,
        "And in which tasks was no flaw found? One line, no tool calls.",
        "follow-up",
    )
    with open(out, "w", encoding="utf-8") as file:
        json.dump(
            {
                "model": model.model_id,
                "llm": version("llm"),
                "llm-anthropic": version("llm-anthropic"),
                "calls": calls,
            },
            file,
            indent=2,
        )
    print(f"Recorded {len(calls)} calls in {out}")


if __name__ == "__main__":
    main()
