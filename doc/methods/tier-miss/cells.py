"""Print every current search cell of a session by query label and provider.

Usage: python cells.py SESSION.json QLABELS.tsv

Reads a Scholar session file (read only; work on a copy) and QLABELS.tsv,
one line per query: its label, a tab, the query as stored in the session
(miss.py takes the same file).  Prints one line per current search
(retired ones left out): label, provider, filters and the outcome in the
words of `scholar sessions show` (a count, "N of M", "failed (reason)",
"N, incomplete (reason)").  Then, per provider that failed or fell short
anywhere, the labels with a failed and with an incomplete cell, and the
number of queries with either.  Writes nothing.

Added on 2026-12-04 for #440, to check the corrected figures of the
report on the broad session: Semantic Scholar's failed and incomplete
cells, and the sizes of the OpenAlex answers that held the class-B
studies.
"""
import json
import sys
from collections import defaultdict

if len(sys.argv) != 3:
    sys.exit(__doc__)
SESSION, QLABELS = sys.argv[1:]

lab = {}
for line in open(QLABELS):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 2:
        lab[p[1]] = p[0]

d = json.load(open(SESSION))


def outcome(r):
    """The cell as Scholar's hits_label words it, without the retries."""
    hits, error, total = r.get('hits'), r.get('error'), r.get('total')
    count = f'{hits:,}' if hits is not None else '?'
    if total is not None and hits is not None and total != hits:
        count += f' of {total:,}'
    if error and not hits:
        return 'failed', f'failed ({error})'
    if error:
        return 'incomplete', f'{count}, incomplete ({error})'
    return 'ok', count


failed = defaultdict(set)
short = defaultdict(set)
for r in sorted(d['search_records'],
                key=lambda r: (lab.get(r['query'], '?'), r['provider'])):
    if r.get('retired'):
        continue
    label = lab.get(r['query'], '?')
    kind, text = outcome(r)
    print(f"{label}\t{r['provider']}\t{json.dumps(r.get('filters'))}\t{text}")
    if kind == 'failed':
        failed[r['provider']].add(label)
    elif kind == 'incomplete':
        short[r['provider']].add(label)

print()
for prov in sorted(set(failed) | set(short)):
    print(f'{prov}: failed {len(failed[prov])} {sorted(failed[prov])}; '
          f'incomplete {len(short[prov])} {sorted(short[prov])}; '
          f'queries with either {len(failed[prov] | short[prov])}')
