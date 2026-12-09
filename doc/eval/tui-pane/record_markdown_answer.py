"""Record a model's answer to a question about a paper, as the TUI's pane gets it.

Usage: python record_markdown_answer.py OUT.json [MODEL]

Not run by the tests: it makes real requests to a model (default
anthropic/claude-sonnet-5-5) and costs a few cents. It has been run
once, on 2026-12-09 (issue #619, with scholar at 9395ad8, llm 0.38 and
anthropic/claude-sonnet-5-5); its output is
tests/data/anthropic/markdown_answer-2026-12-09.json, which the tests
of the review TUI's pane (tui.nw, sec:tui-model) render as Markdown.
Run it with scholar's Python from a checkout, with the user's key known
to llm, and SCHOLAR_CACHE_DIR/SCHOLAR_DATA_DIR pointing at scratch
directories: it imports scholar, but saves no session and reads no
cache.

It asks one question about an invented paper through scholar's own
`PaperConversation`, the class the pane asks through, with scholar's
system prompt and tools, so the answer has the form the pane shows:
whatever Markdown the model chooses to write. The question does not ask
for Markdown. The paper is made up (four pages of an invented study,
with headings, as a PDF's text layer gives them) and holds no personal
data; OUT.json keeps the model's id, the versions, the question, the
tool calls the model made and the answer's text.
"""

import json
import sys
from datetime import datetime
from importlib.metadata import version

TITLE = "Injection flaws in code written with an assistant"
QUESTION = "What did the study find, and how strong is the evidence?"


def paragraphs(topic, count):
    """Invented sentences of one part of the paper."""
    return " ".join(
        f"In task {n} of the {topic} part, a made-up group of twenty "
        f"students wrote a login form with an assistant, and {n % 7} of "
        "the programs let a crafted input reach the database query."
        for n in range(1, count + 1)
    )


def paper_text():
    """The invented paper, page by page, ended by form feeds."""
    pages = [
        f"{TITLE}\nA. Author\n\nAbstract\nA made-up study of how often "
        "code written with an assistant has injection flaws.\n"
        f"1 Introduction\n{paragraphs('introduction', 8)}\n",
        f"2 Method\n{paragraphs('method', 10)}\n",
        f"3 Results\n{paragraphs('results', 12)}\nThe authors call the "
        "result preliminary: one course, one term, no control group.\n",
        f"4 Discussion\n{paragraphs('discussion', 8)}\nReferences\n"
        "[1] B. Example. Assistants and security. 2025.\n",
    ]
    return "\f".join(pages) + "\f"


def main():
    import llm

    from scholar.llmtools import PaperConversation
    from scholar.review import ReviewDecision, ReviewSession
    from scholar.scholar import Paper
    from scholar.textsearch import judge_full_text

    out = sys.argv[1]
    model_id = sys.argv[2] if len(sys.argv) > 2 else "anthropic/claude-sonnet-5-5"
    model = llm.get_model(model_id)
    session = ReviewSession(
        query="q", providers=["p"], timestamp=datetime(2026, 12, 9),
        research_context="Does writing code with an assistant make it "
        "less secure?",
    )
    decision = ReviewDecision(
        paper=Paper(title=TITLE, authors=["A. Author"], year=2026,
                    doi="10.5555/markdown-answer",
                    abstract="A made-up study of injection flaws."),
        provider="p",
    )
    session.decisions.append(decision)
    conversation = PaperConversation(
        session, decision, model,
        full_text=judge_full_text(paper_text(), TITLE),
    )
    answer = conversation.ask(QUESTION)
    calls = [dict(c) for c in conversation.tools.calls]
    with open(out, "w", encoding="utf-8") as file:
        json.dump(
            {
                "model": model.model_id,
                "llm": version("llm"),
                "question": QUESTION,
                "tool_calls": calls,
                "answer": answer.text,
            },
            file,
            indent=2,
        )
    print(f"Recorded an answer of {len(answer.text)} characters in {out}")


if __name__ == "__main__":
    main()
