"""Tally the chain session's classification and its agent review.

Usage: python chained.py FLAT.json NARROW.json BEFORE.json REVIEWED.json

FLAT.json is flat.py's list of the broad session's records, NARROW.json
the narrowed session, BEFORE.json the chain session after `scholar llm
classify` and REVIEWED.json the same session after the agent's review
(Scholar session files, read only; work on copies).  Reads only; prints:

- the round: its seeds, and the records it added, those whose paper id
  the broad run did not screen;
- the classifier's verdicts on the added records, by verdict and
  category, and how many of them have no stored abstract;
- where the classifier's keeps stand: their years, pending or absent in
  the broad session (by id, DOI or normalised title), kept in the
  narrowed one;
- the review: the records the agent decided (`agent_batch` set), its
  verdicts by category and exclusion, the changes from the classifier's
  verdicts, and whether its reason says it read the full text;
- the confirmed keeps whose agent reason names a model of the narrowed
  question's list (a word match for the names of the narrowed run's
  query, RECENT_NAMES below),
  with their place in the two other sessions.

Added on 2026-12-04 for #440.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
FLAT, NARROW, BEFORE, REVIEWED = sys.argv[1:]
CATEGORIES = ('supports-claim', 'qualifies-claim', 'adjacent-subtopic',
              'off-topic-false-hit')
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


def nt(title):
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())


def category(z):
    return next((t for t in z['tags'] if t in CATEGORIES), '-')


broad = json.load(open(FLAT))
b_id = {r['id']: r for r in broad}
b_doi = {r['doi']: r for r in broad if r['doi']}
b_title = {}
for r in broad:
    if nt(r['title']):
        b_title.setdefault(nt(r['title']), r)


def in_broad(z):
    """A copy in the broad session by id, DOI or title; untitled records
    do not match each other by title."""
    p = z['paper']
    return (b_id.get(z['paper_id']) or b_doi.get((p.get('doi') or '').lower())
            or (b_title.get(nt(p.get('title'))) if nt(p.get('title')) else None))


narrow = json.load(open(NARROW))['decisions']
n_keys = {}
for z in narrow:
    for k in ((z['paper'].get('doi') or '').lower(), nt(z['paper'].get('title'))):
        if k:
            n_keys.setdefault(k, z)


def in_narrow(z):
    p = z['paper']
    return (n_keys.get((p.get('doi') or '').lower())
            or n_keys.get(nt(p.get('title'))))


before = json.load(open(BEFORE))
after = {z['paper_id']: z for z in json.load(open(REVIEWED))['decisions']}
rounds = before['snowball_rounds']
print('rounds', len(rounds), '; seeds', len(rounds[0]['source_papers']))
added = [z for z in before['decisions']
         if b_id.get(z['paper_id'], {}).get('status', 'pending') == 'pending'
         and z['paper_id'] not in rounds[0]['source_papers']]
print('decisions', len(before['decisions']), '; added by the round', len(added),
      'records,', len({nt(z['paper'].get('title')) or z['paper_id'] for z in added}),
      'distinct works by normalised title')
for t, n in sorted(Counter(nt(z['paper'].get('title')) for z in added).items()):
    if t and n > 1:
        print(f'  {n} records of one work:', ', '.join(
            z['paper'].get('doi') or z['paper_id'] for z in added
            if nt(z['paper'].get('title')) == t))
print('classified', sorted(Counter((z['status'], category(z), z['source'])
                                   for z in added).items()))
print('no stored abstract', sum(1 for z in added
                                if not (z['paper'].get('abstract') or '').strip()))

keeps = [z for z in added if z['status'] == 'kept']
print('\nclassifier keeps', len(keeps), '; years',
      sorted(Counter(z['paper'].get('year') for z in keeps).items()))
where = Counter()
for z in keeps:
    n = in_narrow(z)
    b = in_broad(z)
    if n is not None and n['status'] == 'kept' and n.get('found_by'):
        where['kept in the narrowed run'] += 1
    elif b is not None:
        where['broad: ' + b['status']] += 1
    else:
        where['in neither'] += 1
print('where', sorted(where.items()))

reviewed = [after[z['paper_id']] for z in added
            if after[z['paper_id']].get('agent_batch')]
print('\nreviewed by the agent', len(reviewed))
print('verdicts', sorted(Counter((z['status'], category(z))
                                 for z in reviewed).items()))
print('exclusions', sorted(Counter(
    t for z in reviewed if z['status'] == 'discarded'
    for t in z['tags'] if t not in CATEGORIES).items()))
was = {z['paper_id']: z for z in added}
print('changed', sorted(Counter(
    ('status' if z['status'] != was[z['paper_id']]['status'] else
     'category' if category(z) != category(was[z['paper_id']]) else 'same',
     was[z['paper_id']]['status'], z['status'])
    for z in reviewed).items()))
print('reasons begin', sorted(Counter(
    ' '.join((z.get('agent_reason') or '').split()[:2]).rstrip('.;,')
    for z in reviewed).items()))

print('\nthe targets (kept in the narrowed run by a query, no kept copy in the '
      'broad run) in the chain session:')
for z in narrow:
    if z['status'] != 'kept' or not z.get('found_by'):
        continue
    b = in_broad(z)
    if b is not None and b['status'] == 'kept':
        continue
    p = z['paper']
    c = next((c for c in before['decisions']
              if (p.get('doi') and (c['paper'].get('doi') or '').lower()
                  == p['doi'].lower())
              or (nt(p.get('title')) and nt(c['paper'].get('title'))
                  == nt(p.get('title')))), None)
    if c is None:
        print(f"  {p.get('doi')}: not in the chain session")
        continue
    r = after[c['paper_id']]
    print(f"  {p.get('doi')}: classifier {c['status']} {category(c)}; review "
          f"{r['status']} {r['tags']} by {r['source']}: "
          f"{' '.join((r.get('agent_reason') or '').split()[:24])}")

print('\nconfirmed keeps naming a listed model in the agent reason:')
for z in reviewed:
    if z['status'] != 'kept':
        continue
    names = sorted({m.group(0) for m in RECENT.finditer(z.get('agent_reason') or '')})
    if not names:
        continue
    n, b = in_narrow(z), in_broad(z)
    print(f"  {z['paper'].get('doi')}: {', '.join(names)}; narrowed: "
          f"{'none' if n is None else n['status'] + (' (by a query)' if n.get('found_by') else ' (added by hand)')}; "
          f"broad: {'absent' if b is None else b['status']}")
    abstract = z['paper'].get('abstract') or ''
    print(f"    stored abstract names a listed model: {bool(RECENT.search(abstract))}")
