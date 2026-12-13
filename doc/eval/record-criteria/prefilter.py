"""Tell whether #678 can change the audit table of one session file.

Usage: python -I prefilter.py COPY_OF_SESSION_FILE NAME

Pass a copy of the session, since the file given is read.  A cheap scan of the JSON, without Scholar, so that measure.sh need only
run the sessions it names.  Prints NAME and two counts:

ranking  discards without a category that hold one of Scholar's notes
         and a record criterion (note rows that may now be about the
         record), or whose criterion is dataset-record;
lending  decisions that hold a record criterion that is not their
         criterion (lent as a stray note under --theme before, not now).

The vocabularies are copied from review.nw as of #678.
"""
import json
import sys

CATEGORIES = {"supports-claim", "qualifies-claim", "adjacent-subtopic",
              "off-topic-false-hit"}
NOTES = {"duplicate-record-of-cited-source",
         "duplicate-reprint-of-cited-source", "extended-tech-report",
         "earlier-version-of-cited-source", "superseded-by-journal-version",
         "thesis-of-cited-source", "erratum-to-cited-source",
         "recorded-not-cited", "no-abstract-title-only"}
RECORD = {"no-abstract", "insufficient-information", "dataset-record",
          "no-abstract-title-only"}

data = json.load(open(sys.argv[1]))
ranking = lending = 0
for decision in data.get("decisions", []):
    tags = decision.get("tags") or []
    if not RECORD & set(tags):
        continue
    discard = decision.get("status") == "discarded"
    category = CATEGORIES & set(tags)
    note = NOTES & set(tags)
    criterion = None
    if discard and not category and not note:
        rest = [t for t in tags if t != "bears-on-claim"]
        criterion = rest[-1] if rest else None
    if discard and not category and (note or criterion == "dataset-record"):
        ranking += 1
    if any(t in RECORD and t != criterion for t in tags):
        lending += 1
print(sys.argv[2], ranking, lending)
