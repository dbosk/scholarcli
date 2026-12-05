"""Write a session's records as a short list, for the chaining scripts.

Usage: python flat.py SESSION.json FLAT.json

Reads a Scholar session file (read only; work on a copy) and writes
FLAT.json, one row per decision: paper id, DOI (lower case), title,
year, status and tags.  The broad session of the case is 430 MB and
takes about 4 GB of memory to load; the row list is about 10 MB, so
fetch.py, chain.py, refs.py and chained.py read it instead.  Prints the
number of rows by status.

Added on 2026-12-04 for #440 (the chaining case of section "What a tier
and its sample did not find"); the analysis it replaces read a list of
the same fields.
"""
import json
import sys
from collections import Counter

if len(sys.argv) != 3:
    sys.exit(__doc__)
SESSION, OUT = sys.argv[1:]

rows = []
for z in json.load(open(SESSION))['decisions']:
    p = z.get('paper') or {}
    rows.append(dict(id=z['paper_id'],
                     doi=(p.get('doi') or '').lower() or None,
                     title=p.get('title'), year=p.get('year'),
                     status=z['status'], tags=z.get('tags') or []))
json.dump(rows, open(OUT, 'w'))
print(len(rows), 'rows', sorted(Counter(r['status'] for r in rows).items()))
