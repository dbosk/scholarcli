"""Print every current search cell of a session by query label and provider.

Usage: python cells.py SESSION.json QLABELS.tsv

Reads a Scholar session file (read only; work on a copy) and QLABELS.tsv,
one line per query: its label, a tab, the query as stored in the session
(miss.py takes the same file; its header says how it was written).
Prints one line per current search (retired ones left out): label,
provider, filters and the outcome in the words of `scholar sessions
show` (a count, "N of M", "failed (reason)", "N, incomplete (reason)").
Then, per provider that failed or fell short
anywhere, the labels with a failed and with an incomplete cell, and the
number of queries with either; a cell is incomplete when it stopped
with an error after some records, or when it holds fewer records than
the total the database reported, with no error.  Last, the first tier
(the records at a place of at most 100 in a current answer ordered by
relevance, as `--top 100` takes it) by status, and the kept records
outside it.  Writes nothing.

Added on 2026-12-04 for #440, to check the corrected figures of the
report on the broad session: Semantic Scholar's failed and incomplete
cells, and the sizes of the OpenAlex answers that held the class-B
studies; the summary's count of incomplete cells and the tier added on
2026-12-05 (the report's 252 keeps of the tier against the session's
253).
"""
import json
import sys
from collections import Counter, defaultdict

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
    if total is not None and hits is not None and total > hits:
        return 'incomplete', count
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


def filters_key(f):
    """The filters as a record's found_by names them (y:..|in:..)."""
    return '|'.join(p + f[k] for p, k in (('y:', 'year'), ('in:', 'search_in'))
                    if f.get(k))


relevance = {(r['query'], r['provider'], filters_key(r.get('filters') or {}))
             for r in d['search_records']
             if r.get('order') == 'relevance' and not r.get('retired')}


def in_tier(z):
    return any((f['query'], f['provider'], f['filters']) in relevance
               and f.get('rank') is not None and f['rank'] <= 100
               for f in z.get('found_by') or [])


tier = [z for z in d['decisions'] if in_tier(z)]
print(f'\nfirst tier: {len(tier):,} records, '
      f'{sorted(Counter(z["status"] for z in tier).items())}')
for z in d['decisions']:
    if z['status'] == 'kept' and not in_tier(z):
        best = min((f['rank'] for f in z.get('found_by') or []
                    if f.get('rank') is not None), default=None)
        print(f"kept outside the tier: {z['paper_id']} by {z.get('source')}, "
              f"best place {best}, queries "
              f"{sorted({lab.get(f['query'], '?') for f in z.get('found_by') or []})}: "
              f"{(z['paper'].get('title') or '')[:60]}")
