"""Record what llm and llm-anthropic report for a call with the prompt cache.

Usage: python record_cache_usage.py OUT.json [MODEL]

Not run by the tests: it makes two real requests to an Anthropic model
(default anthropic/claude-sonnet-5-5) and costs a fraction of a cent.
Run it with scholar's Python, with the user's Anthropic key known to
llm, and SCHOLAR_CACHE_DIR/SCHOLAR_DATA_DIR pointing at scratch
directories (scholar itself is not imported).

It asks one question of a made-up text, then a follow-up in the same
conversation, both with llm-anthropic's `cache` option, as
scholar.llmtools does. The text is long enough to pass the smallest
cacheable prefix (512 tokens on Sonnet 5.5), so the first call should
write the cache and the second read it. OUT.json gets, for each call,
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


def record(response) -> dict:
    """What llm reports for one call."""
    usage = response.usage()
    return {"input": usage.input, "output": usage.output,
            "details": usage.details}


def main():
    out = sys.argv[1]
    model_id = sys.argv[2] if len(sys.argv) > 2 else "anthropic/claude-sonnet-5-5"
    model = llm.get_model(model_id)
    conversation = model.conversation()
    calls = []
    first = conversation.prompt(
        f"{TEXT}\n\nIn which tasks was no flaw found? Answer in one line.",
        system="Answer from the text only.",
        cache=True,
    )
    first.text()
    calls.append(record(first))
    second = conversation.prompt(
        "And in which was it found most often? One line.",
        system="Answer from the text only.",
        cache=True,
    )
    second.text()
    calls.append(record(second))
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
