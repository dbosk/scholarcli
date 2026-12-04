"""What a cited-by step from the broad run's keeps reaches, by seed set.

Usage: python chain.py FLAT.json NARROW.json ANSWERS.json [ANSWERS.json ...]

FLAT.json is flat.py's list of the broad session's records, NARROW.json
the narrowed session (read only; work on a copy), and each ANSWERS.json
fetch.py's cited-by answers from one provider; several are united.
Reads only; prints:

- per answers file, the seeds asked, the answers that failed or fell
  short, the seeds with no citing work, and the median and largest
  number of works in an answer;
- the targets: the narrowed session's kept records that one of its
  queries returned (records added by hand have no query) and that have
  no kept copy in the broad session, looked up by DOI and by normalised
  title; their class is B when a copy is in the broad session, else D
  (in the case six records of five studies: the class-D study and its
  data record, which the narrowed run kept as the study's data
  artifact; no answer returned the data record);
- per seed set (every seed; the seeds published in 2026; the seeds
  tagged supports-claim; the seeds tagged cited-newest), the works its
  answers return that the broad run did not screen (absent there, or
  pending), of any year and published in 2026 or later, and the targets
  reached.

Works are counted once: by normalised title, else by DOI.  A work
counts as screened when the broad run screened one of its copies, and
as published in 2026 or later when one of its copies says so; a work
none of whose copies has a year is counted apart, not as recent.  An
untitled work or record is matched by DOI only.  Added on 2026-12-04
for #440, from the
measurement's analysis script, with the seed sets and the year fixed
(the analysis compared the year as text, so a missing year counted as
recent).
"""
import json
import re
import statistics
import sys
from collections import Counter, defaultdict

if len(sys.argv) < 4:
    sys.exit(__doc__)
FLAT, NARROW = sys.argv[1:3]
FILES = sys.argv[3:]


def nt(title):
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())


broad = json.load(open(FLAT))
by_doi = {r['doi']: r for r in broad if r['doi']}
by_title = {}
for r in broad:
    if nt(r['title']):
        by_title.setdefault(nt(r['title']), r)


def in_broad(doi, title):
    """A copy in the broad session by DOI, else by title; an untitled work
    matches by DOI only."""
    return (by_doi.get((doi or '').lower())
            or (by_title.get(nt(title)) if nt(title) else None))


answers = defaultdict(list)
for f in FILES:
    one = json.load(open(f))
    sizes = [len(a['works']) for a in one.values()]
    failed = sum(1 for a in one.values()
                 if a['error'] and not a['works'] and not a['incomplete'])
    short = sum(1 for a in one.values()
                if a['error'] and (a['works'] or a['incomplete']))
    print(f'{f}: {len(one)} seeds, {failed} failed, {short} incomplete, '
          f'{sum(1 for s in sizes if s == 0)} with no citing work, '
          f'median {statistics.median(sizes)}, largest {max(sizes)}; '
          f'errors {sorted(Counter(a["error"] for a in one.values() if a["error"]).items())}')
    for seed, a in one.items():
        answers[seed].append(a)

targets = []
for z in json.load(open(NARROW))['decisions']:
    if z['status'] != 'kept' or not z.get('found_by'):
        continue
    p = z['paper']
    copy = in_broad(p.get('doi'), p.get('title'))
    if copy and copy['status'] == 'kept':
        continue
    targets.append(dict(doi=(p.get('doi') or '').lower(), t=nt(p.get('title')),
                        title=p.get('title') or '', cls='B' if copy else 'D'))
print(f'\ntargets: {len(targets)} records')
for t in targets:
    print(f"  {t['cls']} {t['doi'] or '-'} {t['title'][:70]}")

seed_rows = {r['doi']: r for r in broad if r['status'] == 'kept' and r['doi']}
sets = [('every seed', lambda r: True),
        ('published in 2026', lambda r: str(r['year']) == '2026'),
        ('tagged supports-claim', lambda r: 'supports-claim' in r['tags']),
        ('tagged cited-newest', lambda r: 'cited-newest' in r['tags'])]
print()
for name, chosen in sets:
    seeds = [s for s in answers if s in seed_rows and chosen(seed_rows[s])]
    works = defaultdict(list)
    reached = defaultdict(set)
    for s in seeds:
        for a in answers[s]:
            for w in a['works']:
                works[nt(w['title']) or (w['doi'] or '').lower()].append(w)
                for t in targets:
                    if ((t['doi'] and (w['doi'] or '').lower() == t['doi'])
                            or (t['t'] and nt(w['title']) == t['t'])):
                        reached[t['title']].add(s)

    def screened(copies):
        """Whether the broad run screened a copy of the work."""
        return any((c := in_broad(w['doi'], w['title'])) is not None
                   and c['status'] != 'pending' for w in copies)

    todo = [copies for copies in works.values() if not screened(copies)]
    recent = [c for c in todo
              if any(w['year'] is not None and int(w['year']) >= 2026
                     for w in c)]
    no_year = sum(1 for c in todo if all(w['year'] is None for w in c))
    print(f'{name}: {len(seeds)} seeds; {len(works)} works returned; '
          f'not screened in the broad run {len(todo)}, of them 2026 or '
          f'later {len(recent)} (no year {no_year}); targets reached '
          f'{len(reached)}')
    for title, via in sorted(reached.items()):
        print(f'    {title[:60]} (from {len(via)} seeds)')
