"""What the named queries found when OpenAlex matched the full text.

Usage: python fulltext.py FULLTEXT.json NARROW.json FLAT.json QLABELS.tsv

FULLTEXT.json is the session of the named queries sent to OpenAlex
without `--in title-abstract` (so that it matches the full text),
NARROW.json the narrowed session (title and abstract), both Scholar
session files, read only (work on copies); FLAT.json is flat.py's list
of the broad session's records and QLABELS.tsv the labels of the
queries (as for miss.py, whose header says how it was written).  Reads
only; prints:

- each full-text search, its records and the total OpenAlex reported,
  and the places below its last one that did not arrive;
  the records of all of N2 and of the first 100 places of N1 and N3;
  the records of the session, the distinct works (copies joined by DOI
  or normalised title), the records screened and those only counted;
  the records tagged with the exclusion no-recent-model, by source;
  and the records of the narrowed session that one of its queries
  returned, for comparison;
- the works the narrowed session holds only because they were added by
  hand (kept, no query returned them; in the case the five studies that
  citation chaining found): whether a title-and-abstract answer of the
  narrowed session returned another copy, their places in each
  full-text answer, whether their stored abstract or title names a
  model of the list (a word match for the names of the narrowed run's
  query, RECENT_NAMES below),
  and the classifier's and the agent's reasons in the full-text session
  (Scholar keeps the classifier's reason beside the agent's decision,
  not its verdict);
- the places in the full-text answers of the narrowed session's keeps
  that a query returned;
- the keeps of the full-text session: their place in N1 and N2, whether
  the narrowed session kept them, and their status in the broad one.

A place is the work's rank in OpenAlex's answer as Scholar recorded it
(1 is the first); where OpenAlex reported a record that did not arrive,
later places are one higher than the row in Scholar's CSV export.
Added on 2026-12-04 for #440.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
FULLTEXT, NARROW, FLAT, QLABELS = sys.argv[1:]
# The names of the narrowed run's query, every phrase of its group RECENT
# (insecure-code-newer-queries.sh in dbosk/introagents at c7a7de9): Opus
# 4.8, 5 and 5.5, Fable 5, 5.1 and 5.2, GPT-6, 6.1 and 6.2, in the
# spellings it lists; the release notes it follows name no Opus 4.9 or
# 5.1 to 5.4.  A phrase matches case-insensitively at word boundaries
# and not when a version number goes on ("Opus 5" does not match "Opus
# 5.1", "GPT-6" does not match "GPT-6.3"; "Opus 5.5" is its own phrase).
RECENT_NAMES = (
    'Opus 4.8', 'Opus-4.8', 'opus-4-8', 'Claude 4.8 Opus', 'Opus 5', 'Opus-5',
    'claude-opus-5', 'Claude 5 Opus', 'Opus 5.5', 'Opus-5.5', 'opus-5-5',
    'Claude 5.5 Opus', 'Fable 5', 'Fable-5', 'claude-fable-5', 'Claude 5 Fable',
    'Fable 5.1', 'Fable-5.1', 'fable-5-1', 'Claude 5.1 Fable', 'Fable 5.2',
    'Fable-5.2', 'fable-5-2', 'Claude 5.2 Fable', 'GPT-6', 'GPT6', 'GPT 6',
    'gpt-6', 'GPT-6.1', 'GPT6.1', 'GPT 6.1', 'gpt-6.1', 'GPT-6.2', 'GPT6.2',
    'GPT 6.2', 'gpt-6.2')
RECENT = re.compile(
    r'(?<!\w)(?:'
    + '|'.join(re.escape(n) for n in sorted(set(RECENT_NAMES), key=len,
                                            reverse=True))
    + r')(?![\w]|[.-]\d)', re.IGNORECASE)

lab = {}
for line in open(QLABELS):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 2:
        lab[p[1]] = p[0]


def nt(title):
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())


def keys(p):
    return [k for k in ((p.get('doi') or '').lower(), 't:' + nt(p.get('title')))
            if k and k != 't:']


def places(z):
    out = {}
    for f in z.get('found_by') or []:
        label = lab.get(f['query'], '?')
        out[label] = min(out.get(label, f['rank']), f['rank'])
    return out


ft = json.load(open(FULLTEXT))
na = json.load(open(NARROW))
broad = json.load(open(FLAT))
b_keys = {}
for r in broad:
    for k in keys(r):
        b_keys.setdefault(k, r)

print('full-text searches:')
for r in ft['search_records']:
    print(f"  {lab.get(r['query'], '?')} {r['provider']} "
          f"{json.dumps(r['filters'])}: {r['hits']:,} of {r['total']:,}"
          f"{', ' + r['error'] if r['error'] else ''}")
dec = ft['decisions']
ranks = {}
for z in dec:
    for f in z.get('found_by') or []:
        ranks.setdefault(lab.get(f['query'], '?'), set()).add(f['rank'])
for label, got in sorted(ranks.items()):
    gaps = sorted(set(range(1, max(got) + 1)) - got)
    print(f'  {label}: last place {max(got):,}, {len(got):,} records; '
          f'places that did not arrive: {gaps[:20]}'
          f'{" ..." if len(gaps) > 20 else ""}')
parent = {}


def find(x):
    while parent.setdefault(x, x) != x:
        x = parent[x]
    return x


for z in dec:
    ks = keys(z['paper']) or [z['paper_id']]
    for k in ks[1:]:
        parent[find(k)] = find(ks[0])
works = {find((keys(z['paper']) or [z['paper_id']])[0]) for z in dec}
screened = sum(1 for z in dec if z['status'] != 'pending')
print(f'  {len(dec):,} records, {len(works):,} distinct works; screened '
      f'{screened}, counted only {len(dec) - screened:,}; screened by '
      f'verdict and source {sorted(Counter((z["status"], z["source"]) for z in dec if z["status"] != "pending").items())}')
tier = [z for z in dec if 'N2' in places(z) or places(z).get('N1', 10**9) <= 100
        or places(z).get('N3', 10**9) <= 100]
print(f'  all of N2 and the first 100 places of N1 and N3: {len(tier)} records, '
      f'{sum(1 for z in tier if z["status"] != "pending")} of them screened')
nrm = [z for z in dec if 'no-recent-model' in z['tags']]
print(f'  tagged no-recent-model: {len(nrm)}, by status and source '
      f'{sorted(Counter((z["status"], z["source"]) for z in nrm).items())}: '
      f'{", ".join(z["paper"].get("doi") or z["paper_id"] for z in nrm)}')
queried = [z for z in na['decisions'] if z.get('found_by')]
print(f'  narrowed session: {len(queried)} records returned by its queries')

ft_by = {}
for z in dec:
    for k in keys(z['paper']):
        ft_by.setdefault(k, z)


def in_ft(p):
    return next((ft_by[k] for k in keys(p) if k in ft_by), None)


q_keys = {k for z in queried for k in keys(z['paper'])}
print('\nadded by hand to the narrowed session:')
for z in na['decisions']:
    if z['status'] != 'kept' or z.get('found_by'):
        continue
    p = z['paper']
    f = in_ft(p)
    print(f"  {p.get('doi')}: in a title-and-abstract answer "
          f"{any(k in q_keys for k in keys(p))}; full-text places "
          f"{places(f) if f else 'none'}; abstract or title names a listed "
          f"model: narrowed {bool(RECENT.search((p.get('abstract') or '') + ' ' + (p.get('title') or '')))}"
          f", full text {bool(f and RECENT.search((f['paper'].get('abstract') or '') + ' ' + (f['paper'].get('title') or '')))}")
    if f:
        print(f"    classifier: {f.get('llm_reason')}")
        print(f"    final: {f['status']} {f['tags']} by {f['source']}")

print("\nthe narrowed session's keeps returned by a query, in the full text:")
for z in queried:
    if z['status'] == 'kept':
        f = in_ft(z['paper'])
        print(f"  {(z['paper'].get('title') or '')[:50]}: "
              f"{places(f) if f else 'none'}")

print('\nkeeps of the full-text session:')
n_keys = {k: z for z in na['decisions'] for k in keys(z['paper'])}
beyond = 0
for z in dec:
    if z['status'] != 'kept':
        continue
    pl = places(z)
    n = next((n_keys[k] for k in keys(z['paper']) if k in n_keys), None)
    b = next((b_keys[k] for k in keys(z['paper']) if k in b_keys), None)
    if pl.get('N1', 10**9) > 100:
        beyond += 1
    print(f"  {z['paper'].get('doi') or z['paper_id']}: {pl}; narrowed "
          f"{'absent' if n is None else n['status'] + (' by a query' if n.get('found_by') else ' by hand')}"
          f"; broad {'absent' if b is None else b['status']}")
print(f'  beyond place 100 of N1 (or not in N1): {beyond}')
