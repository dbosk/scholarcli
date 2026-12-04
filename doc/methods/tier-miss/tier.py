"""Compare miss.py's class A with the tier of Scholar's own screen sheet.

Usage: python tier.py ROWS.json SHEET.tsv OUT.json

ROWS.json is miss.py's output.  SHEET.tsv is the screen sheet of the
broad session's first tier, written by

  scholar sessions export BROAD -f screen-sheet --top 100 -o SHEET

(the tab-separated sheet has a column `title`).  Writes OUT.json, the
rows of ROWS.json with the field `tier1_scholar`: whether the row's
normalised title (as miss.py normalises it) is a title of the sheet.
Prints the rows per class and field, and every row of class A that is
not in the sheet or of class B that is.  Reads only its two inputs.

The comparison is by title, as the analysis made it on 2026-12-04: the
narrowed session's id of a record need not be the id of its copy in
the broad session (three of the 14 records of class A differ), while
the titles agree.  Added for the section "What a tier and its sample
did not find" of the methods part, to repeat that comparison.
"""
import csv
import json
import sys
from collections import Counter

if len(sys.argv) != 4:
    sys.exit(__doc__)
ROWS, SHEET, OUT = sys.argv[1:]


def norm(t):
    return ''.join(ch for ch in (t or '').lower() if ch.isalnum())[:70]


csv.field_size_limit(10**9)
with open(SHEET, newline='') as f:
    titles = {norm(r['title']) for r in csv.DictReader(f, delimiter='\t')}
print('screen sheet:', len(titles), 'distinct titles')

rows = json.load(open(ROWS))
for row in rows:
    row['tier1_scholar'] = norm(row['title']) in titles
print('rows per class and tier1_scholar:', sorted(
    Counter((r['cls'], r['tier1_scholar']) for r in rows).items()))
for row in rows:
    if (row['cls'] == 'A') != row['tier1_scholar']:
        print('disagrees:', row['cls'], row['tier1_scholar'], row.get('best'))
json.dump(rows, open(OUT, 'w'), indent=1, default=str)
