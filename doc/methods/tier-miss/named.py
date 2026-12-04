"""Count the records, works and verdicts of a session screened whole.

Usage: python named.py SESSION.json

Reads a Scholar session file (read only; work on a copy) and prints its
searches (records and reported total per query and provider, failed or
not), its records, the distinct works (copies joined by DOI or
normalised title), the records by verdict and source, and the kept
records with their tags.  Writes nothing.

Added on 2026-12-04 for #440, to check the figures of the second case
(the named search of the who-gains review) that can be checked without
the broad session of that review; the trace against the broad session
needs that session and is the chapter's.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 2:
    sys.exit(__doc__)
d = json.load(open(sys.argv[1]))


def nt(title):
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())


for r in d['search_records']:
    print(f"  {r['provider']}: {r['hits']} of {r['total']}"
          f"{', failed: ' + r['error'] if r['error'] else ''}"
          f"{' (retired)' if r.get('retired') else ''}  {r['query'][:50]}...")
parent = {}


def find(x):
    while parent.setdefault(x, x) != x:
        x = parent[x]
    return x


dec = d['decisions']
for z in dec:
    p = z['paper']
    ks = [k for k in ((p.get('doi') or '').lower(), 't:' + nt(p.get('title')))
          if k and k != 't:'] or [z['paper_id']]
    for k in ks[1:]:
        parent[find(k)] = find(ks[0])
    z['_work'] = ks[0]
print(f"{len(d['search_records'])} searches; {len(dec)} records, "
      f"{len({find(z['_work']) for z in dec})} distinct works")
print('verdicts', sorted(Counter((z['status'], z['source']) for z in dec).items()))
for z in dec:
    if z['status'] == 'kept':
        print('kept:', z['paper_id'], z['tags'], (z['paper'].get('title') or '')[:70])
