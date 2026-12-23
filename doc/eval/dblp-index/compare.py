"""Compare DBLP's text index with an exact filter over all titles (#94).

Usage, with the Python of scholar's environment (the checkout's modules
tangled, or an installed scholar):

    python doc/eval/dblp-index/compare.py [--show] [QUERY ...]

Without a QUERY, those of the table `tab:dblp-index` in the providers
chapter are asked. For each query it prints the number of works found by
the index alone, by the index and the filter together (what a search
does) and by the filter alone, and the seconds of the last. The last two
must be equal; the exit status is 1 when they are not.

Each query is three requests to https://sparql.dblp.org, one of which
reads all titles, so ask few: the service asks not to be scripted at
length. The requests go through scholar's DBLP provider, and so are paced
like its searches. A count the service did not finish is printed as "-".
--show prints the SPARQL and sends nothing.

The table was made on 2026-12-23 with the same patterns, several counts
in one request to spare the service, which changes none of the numbers.
The Greek letters are there because a filter that ignores case (REGEX's
flag "i") finds more of them than the index, which lowers them.
"""

import sys
import time

from scholar import providers

QUERIES = [
    '"literate programming"', "e-learning", "k-anonymity", '"don\'t"',
    '"802.11"', "C++", "C#", ".NET", "c", "the", "attack", "phish*", "caf*",
    "cafe*", "naive", "naïve", "Schrödinger",
    "Überwachung OR Straße OR "
    "обучение",
    '"e learning" AND C++', '"side channel*" AND (AES OR RSA) NOT survey',
    "\u03b5 OR \u03bc OR \u03c6 OR \u03b8",
    '(novice* OR student*) AND programming AND '
    '(misconception* OR "mental model*")',
]


def counts(query: str) -> dict[str, str]:
    """The SPARQL of the three counts of `query`."""
    condition = providers.dblp_condition(query)
    index = providers.title_candidates(condition)
    test = f"FILTER({providers.title_filter(condition)})"
    return {
        name: providers.DBLP_PREFIXES
        + "SELECT (COUNT(DISTINCT ?work) AS ?total) WHERE { "
        + f"{pattern} ?work dblp:title ?title }}"
        for name, pattern in (
            ("index", index), ("both", f"{index} {test}"), ("filter", test)
        )
    }


def main(arguments: list[str]) -> int:
    """Ask, print a line for each query, and compare."""
    show = "--show" in arguments
    dblp = providers.get_provider("dblp")
    differing = 0
    for query in [a for a in arguments if a != "--show"] or QUERIES:
        found, seconds = {}, 0.0
        for name, sparql in counts(query).items():
            if show:
                print(f"# {query}: {name}\n{sparql}\n")
                continue
            started = time.monotonic()
            try:
                found[name] = dblp._ask(sparql)[1]
            except providers.DBLPQueryFailed as failure:
                print(f"{query}: {name}: {failure}", file=sys.stderr)
                found[name] = None
            seconds = time.monotonic() - started
        if show:
            continue
        print(query, *("-" if found[name] is None else found[name]
                       for name in ("index", "both", "filter")),
              f"{seconds:.1f}s", sep="\t", flush=True)
        differing += None not in found.values() and (
            found["both"] != found["filter"])
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
