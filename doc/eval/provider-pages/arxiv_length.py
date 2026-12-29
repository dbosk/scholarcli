"""From which length of query on does arXiv fail to build a full page? (#934)

Usage, with the Python of scholar's environment (the checkout's modules
tangled, or an installed scholar):

    python doc/eval/provider-pages/arxiv_length.py [--show] [LENGTH ...]

For each LENGTH (default 250, 500, 750 and 1000 characters) a Boolean query of
about that length is asked for its first 100 results, and once more for 50
where the 100 fail with a server error: at most two requests for each length.
Three pages of 50 that fail in a row end the script: then arXiv is down, and
the measurement says nothing about the queries.
They go through scholar's arXiv client, which waits three seconds between two.
The script ends at any other failure. --show prints the queries and sends
nothing.

Each line has the characters, the terms, the page asked for, the HTTP status,
the seconds, and for an answer the total, the entries and those without a date.
"""

import argparse
import sys

import arxiv

from scholar import network, providers

TERMS = (
    ["program comprehension", "code review", "static analysis",
     "software testing", "program repair", "code generation", "fuzzing",
     "code search", "refactoring", "technical debt", "code completion",
     "bug localization", "test generation", "mutation testing",
     "symbolic execution", "vulnerability detection", "code summarization",
     "program synthesis", "type inference", "software maintenance",
     "code clones", "pair programming", "defect prediction", "API misuse",
     "continuous integration", "software architecture"],
    ["large language model", "machine learning", "deep learning",
     "neural network", "empirical study", "user study", "benchmark",
     "transformer", "controlled experiment", "case study", "open source",
     "developer productivity", "reinforcement learning", "survey",
     "graph neural network", "pretrained model", "prompt engineering",
     "replication", "active learning", "natural language", "attention",
     "knowledge graph", "human evaluation", "ablation study",
     "transfer learning", "information retrieval"],
)


def query_of(length: int) -> tuple[str, int]:
    """A query of about `length` characters, and the number of its terms."""
    for count in range(1, len(TERMS[0]) + 1):
        query = " AND ".join(
            "(" + " OR ".join(f'"{term}"' for term in terms[:count]) + ")"
            for terms in TERMS)
        if len(query) >= length:
            break
    return query, 2 * count


def ask(client, query: str, size: int) -> tuple[str, bool]:
    """What arXiv did with a page of `size`; and whether it failed with 5xx."""
    client.page_size = size
    search = arxiv.Search(query=query, max_results=size,
                          sort_by=arxiv.SortCriterion.Relevance)
    answers = []
    client._session.hooks["response"] = [lambda r, **_: answers.append(r)]
    page, stopped = None, ""
    try:
        page = client.page(search, 0)
    except arxiv.HTTPError as failure:
        if failure.status < 500:
            stopped = f"HTTP {failure.status}"
    except Exception as failure:  # its own text can quote the URL
        stopped = network.request_failure_reason(failure)
    if stopped:
        sys.exit(f"{stopped}: stopped")
    told = (f"HTTP {answers[-1].status_code}, "
            f"{answers[-1].elapsed.total_seconds():.1f} s")
    if page is None:
        return told, True
    undated = sum(entry is None for entry in page.entries.values())
    return (f"{told}, total {page.total}, {page.places} entries, "
            f"{undated} without a date"), False


def main() -> int:
    """Ask for each length and print a line for each request."""
    parser = argparse.ArgumentParser(
        description=__doc__.partition("\n")[0])
    parser.add_argument("lengths", nargs="*", type=int,
                        default=[250, 500, 750, 1000])
    parser.add_argument("--show", action="store_true")
    options = parser.parse_args()
    client = providers.get_provider("arxiv")._client
    down = 0  # so many pages of 50 failed in a row
    for length in options.lengths:
        query, terms = query_of(length)
        if options.show:
            print(len(query), terms, query)
            continue
        for size in (100, 50):
            told, failed = ask(client, query, size)
            print(f"{len(query):5} characters, {terms:2} terms, page of "
                  f"{size:3}: {told}", flush=True)
            if not failed:
                down = 0
                break
        else:
            down += 1
            if down == 3:
                sys.exit("arXiv fails whatever it is asked: stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
