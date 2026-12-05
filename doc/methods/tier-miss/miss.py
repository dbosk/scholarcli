"""Sort every record of a narrowed session by where it stood in a broad one.

Usage: python miss.py BROAD.json NARROW.json QLABELS.tsv ROWS.json

Reads two Scholar session files (read only; work on copies) and
QLABELS.tsv, one line per query: its label, a tab, the query as stored in
the sessions.  Writes ROWS.json, one row per decision of NARROW, and
prints the counts on standard output.

In the case QLABELS.tsv was written from the shell file of the queries,
security/literature-search/insecure-code-newer-queries.sh in
dbosk/introagents at commit c7a7de9, whose option --print writes each
query as "LABEL: query":

    bash insecure-code-newer-queries.sh --print S1 S2 S3 S4 S5 S6 U1 \\
        C1 C2 C3 C4 R1 CR1 R2 CR2 N1 N2 N3 NU1 NC1 NR1 \\
      | sed -n 's/^\\([A-Z0-9]*\\): /\\1\\t/p' > QLABELS.tsv

(GNU sed); cells.py and fulltext.py read the same file.

Each record of NARROW is looked up in BROAD by paper id, by DOI and by
its normalised title, and all copies found are merged before it is
classified (counted apart, one work lands in two classes):

  A  best place <= 100 in a relevance-ordered answer of a current
     search of BROAD (the first tier of `--top 100`);
  B  in BROAD with a relevance place, but none <= 100;
  C  in BROAD only through answers not ordered by relevance;
  D  not in BROAD.

`in_sample` says whether a copy was drawn into BROAD's first recorded
sample of the rest (`tier_samples[0]`).  The second half looks at the
C records again for searches that were retired (capped OpenAlex answers
replaced by per-year splits).

Written for the case of section "What a tier and its sample did not
find" of the methods part; the labels S1, S2, S4 and R2 were split by
year in that case, so they get the year as suffix.  The sessions are not
published.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
BROAD, NARROW, QLABELS, OUT = sys.argv[1:]

a = json.load(open(NARROW))
b = json.load(open(BROAD))

lab = {}
for line in open(QLABELS):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 2:
        lab[p[1]] = p[0]


def qlabel(q, filters):
    l = lab.get(q, '?')
    y = re.search(r'y:([0-9-]+)', filters or '')
    y = y.group(1) if y else None
    if l in ('S1', 'S2', 'S4', 'R2') and y in ('2025', '2026'):
        l += '-' + y
    return l


def filters_key(fl):
    if fl.get('search_in'):
        return 'y:%s|in:%s' % (fl.get('year'), fl.get('search_in'))
    return 'y:%s' % fl.get('year')


# current searches and their order
cur = {}
for r in b['search_records']:
    if r.get('retired'):
        continue
    fl = r.get('filters') or {}
    cur[(r['query'], r['provider'], filters_key(fl))] = r.get('order')


def norm(t):
    return ''.join(ch for ch in (t or '').lower() if ch.isalnum())[:70]


def doi(x):
    return (x['paper'].get('doi') or '').lower()


idx = {}
for x in b['decisions']:
    idx.setdefault(x['paper_id'], []).append(x)
    if doi(x):
        idx.setdefault('doi:' + doi(x), []).append(x)
    idx.setdefault('t:' + norm(x['paper'].get('title')), []).append(x)

tier = b['tier_samples'][0]
sample_papers = set(tier["papers"])
REST = int(tier['rest'])

rows = []
for x in a['decisions']:
    cand = list(idx.get(x['paper_id'], [])) \
        + (list(idx.get('doi:' + doi(x), [])) if doi(x) else []) \
        + list(idx.get('t:' + norm(x['paper'].get('title')), []))
    seen = set(); m = []
    for y in cand:
        if id(y) not in seen:
            seen.add(id(y)); m.append(y)
    row = dict(id=x['paper_id'], title=(x['paper'].get('title') or '')[:90],
               status=x['status'], year=x['paper'].get('year'),
               tags=[t for t in x.get('tags') or []])
    if not m:
        row['cls'] = 'D'
    else:
        y = m[0]
        for z in m:
            if z['status'] != 'pending':
                y = z
        ranks = []
        unordered = []
        for f in [f for z in m for f in (z.get('found_by') or [])]:
            key = (f['query'], f['provider'], f.get('filters'))
            if key not in cur:
                continue  # retired search
            o = cur[key]
            l = qlabel(f['query'], f.get('filters'))
            if o == 'relevance' and f.get('rank'):
                ranks.append((f['rank'], l, f['provider']))
            else:
                unordered.append((l, f['provider']))
        ranks.sort()
        row['broad_status'] = y['status']
        row['broad_tags'] = y.get('tags') or []
        row['best'] = ranks[0] if ranks else None
        row['ranks'] = ranks[:6]
        row['unordered'] = sorted(set(unordered))
        row['in_sample'] = any(z['paper_id'] in sample_papers for z in m)
        row['copies'] = len(m)
        if ranks and ranks[0][0] <= 100:
            row['cls'] = 'A'
        elif ranks:
            row['cls'] = 'B'
        else:
            row['cls'] = 'C'
    rows.append(row)

c = Counter(r['cls'] for r in rows)
ck = Counter(r['cls'] for r in rows if r['status'] == 'kept')
print('all', c, 'kept', ck, 'REST', REST)
bs = sorted(r['best'][0] for r in rows if r['cls'] == 'B')
print('B best places: n', len(bs), 'lowest', bs[:5],
      'median', bs[len(bs) // 2] if bs else None)
print('B in rest sample:', sum(r['in_sample'] for r in rows if r['cls'] == 'B'))
print('expected B in sample of', len(sample_papers), ':',
      round(len(sample_papers) * len(bs) / REST, 3))
print('C unordered sources:', Counter(
    tuple(sorted(set(p for _, p in r['unordered'])))
    for r in rows if r['cls'] == 'C'))
print('D years', Counter(r['year'] for r in rows if r['cls'] == 'D'))

# --- refinement: searches that were retired (capped OpenAlex) ---
ret = {}
for r in b['search_records']:
    if r.get('retired'):
        fl = r.get('filters') or {}
        ret[(r['query'], r['provider'], filters_key(fl))] = r
for row in rows:
    if row['cls'] != 'C':
        continue
    ms = [x for x in b['decisions'] if x['paper_id'] == row['id']
          or norm(x['paper'].get('title')) == norm(row['title'])]
    if not ms:
        continue
    fb = [f for x in ms for f in (x.get('found_by') or [])]
    cur_hits = [f for f in fb
                if (f['query'], f['provider'], f.get('filters')) in cur]
    ret_hits = [f for f in fb
                if (f['query'], f['provider'], f.get('filters')) in ret]
    row['retired_only'] = not cur_hits
    row['retired_hits'] = sorted(
        (f.get('rank'), qlabel(f['query'], f.get('filters')), f['provider'])
        for f in ret_hits)[:4]
    row['other_route'] = not fb
print('C split: retired-only',
      sum(1 for r in rows if r['cls'] == 'C' and r.get('retired_only')),
      'no found_by (other route)',
      sum(1 for r in rows if r['cls'] == 'C' and r.get('other_route')),
      's2/unordered',
      sum(1 for r in rows if r['cls'] == 'C' and not r.get('retired_only')))
qs = Counter(l for r in rows if r['cls'] == 'B' for (_, l, _) in r['ranks'])
print('B by query (in the six best places):', qs)
json.dump(rows, open(OUT, 'w'), indent=1, default=str)
