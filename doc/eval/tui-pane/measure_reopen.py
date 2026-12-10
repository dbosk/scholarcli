"""Time to draw the review TUI pane's log holding N long answers.

Usage: python measure_reopen.py [N]

Issue #619 (the review of PR #626, NIT-9): opening the model's pane
again draws every answer kept so far, and an answer is rendered as
Markdown by Textual's Markdown widget, which parses and mounts a block
widget per paragraph and list item. This script times drawing a log of
N answers of about 690 words each (three parts, each a bold line, a
list of two items and a paragraph), with the pane's own `line_widgets`,
against the same texts as one plain Static each, three times each, on
a headless terminal of 100 by 50.

Run it with scholar's Python from a checkout, with SCHOLAR_CACHE_DIR
and SCHOLAR_DATA_DIR pointing at scratch directories: it imports
scholar, but reads and writes nothing of scholar's. It makes no
requests. Run twice on 2026-12-09 (Textual 8.2.8): 20 answers took 2.1 to
3.1 s as Markdown and 0.13 to 0.16 s plain; 5 answers 0.45 to 0.54 s and 0.1
to 0.3 s; 1 answer 0.18 to 0.26 s and 0.07 to 0.08 s.
"""
import asyncio
import sys
import time

from rich.text import Text
from textual.app import App
from textual.containers import VerticalScroll
from textual.widgets import Static

from scholar.tui import line_widgets

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
PARAGRAPH = " ".join(["word"] * 75)
ANSWER = "\n\n".join(
    [f"**Part {i}**\n\n- {PARAGRAPH}\n- {PARAGRAPH}\n\n{PARAGRAPH}"
     for i in range(3)])
WORDS = len(ANSWER.split())
BLOCKS_PER_ANSWER = 12  # paragraphs: 3 parts of a bold line, 2 items, 1


class Pane(App):
    def __init__(self, markdown):
        super().__init__()
        self.markdown = markdown

    def compose(self):
        with VerticalScroll():
            for _ in range(N):
                if self.markdown:
                    yield from line_widgets(ANSWER, "answer")
                else:
                    yield Static(Text(ANSWER))


async def drawn(markdown):
    """Seconds from starting the app until every answer is drawn."""
    app = Pane(markdown)
    start = time.perf_counter()
    async with app.run_test(size=(100, 50)) as pilot:
        while markdown and (len(app.query("MarkdownParagraph"))
                            < N * BLOCKS_PER_ANSWER):
            await pilot.pause()
        await pilot.pause()
        return time.perf_counter() - start


print(f"{N} answers of {WORDS} words")
for markdown in (True, False):
    times = [asyncio.run(drawn(markdown)) for _ in range(3)]
    print("markdown" if markdown else "plain", [round(t, 2) for t in times])
