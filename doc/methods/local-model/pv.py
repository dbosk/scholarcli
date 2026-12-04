"""Recompute Scholar's prompt versions for the options a run may have used.

Usage: python pv.py SESSION.json [VERSION ...] [--counts 1,5,10,20]

Run with the interpreter of the Scholar checkout whose build made the
decisions (uv run --project <checkout> python pv.py ...): the version is
a hash of that build's prompt template (llm_review's
classification_prompt_version), so another build may give other values.

Reads the research context of SESSION.json (a copy of the session) and
prints nothing of it.  For every combination of the options that the
evaluation's runs could differ in (the vocabulary seeded with -t: none or
the four audit categories; the examples: confirmed, none or
including-unreviewed; the batch size: 1 to 100), it computes the version
and prints each combination whose version is one of the VERSIONs given,
so that a stored llm_prompt_version can be traced to its options.  Then
it prints the version of a run without -t and without --no-examples at
each batch size of --counts.  Writes nothing.
"""

import argparse
import json
import pathlib

from scholar.llm_review import AUDIT_CATEGORIES, classification_prompt_version

EXAMPLE_MODES = ("confirmed", "none", "including-unreviewed")


def version(research_context, vocabulary, examples, count):
    """The prompt version of one combination of options."""
    return classification_prompt_version(
        research_context=research_context,
        vocabulary=vocabulary,
        allow_new_tags=False,
        examples=examples,
        use_fulltext=False,
        max_quotes=3,
        count=count,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", type=pathlib.Path,
                    help="a copy of the session (its research context is used)")
    ap.add_argument("versions", nargs="*", metavar="VERSION",
                    help="stored prompt versions to trace to their options")
    ap.add_argument("--counts", default="1,5,10,20",
                    help="batch sizes to print the default options' versions for")
    args = ap.parse_args()
    research_context = json.loads(args.session.read_text()).get("research_context")
    wanted = set(args.versions)
    for vocabulary in (None, set(AUDIT_CATEGORIES)):
        for examples in EXAMPLE_MODES:
            for count in range(1, 101):
                v = version(research_context, vocabulary, examples, count)
                if v in wanted:
                    seeded = sorted(vocabulary) if vocabulary else None
                    print(f"MATCH {v}: -t {seeded}, examples {examples}, -n {count}")
    for count in (int(c) for c in args.counts.split(",")):
        print(f"no -t, examples confirmed, -n {count}: "
              f"{version(research_context, None, 'confirmed', count)}")


if __name__ == "__main__":
    main()
