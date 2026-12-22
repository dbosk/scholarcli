"""Recount the figures of sec:measured-open from the reviews' own files.

Most figures are counted here; a few are printed as the review's own
outputs give them (facts3.txt and facts2.txt, written by its facts.py on
the session, and the GNU time lines of the import logs).

Usage: python recount.py DIR

DIR is studying/literature-search/ of dbosk/introagents, with the
working directory study-techniques-runs/ beside the files in git (it is
not in git, for size).  Reads only, and never the sessions: the figures
come from the queries file, the review's own fact files, the agents'
verdict files, their usage reports and the published tables.  Prints
each figure with the file it comes from.  Needs scholar importable, for
the intervals and the share of the whole rest.  Written on 2026-12-22
for #891.
"""
import collections
import csv
import glob
import json
import os
import re
import subprocess
import sys

from scholar.llm_review import modified_wilson_interval, stratified_estimate

if len(sys.argv) != 2:
    sys.exit(__doc__)
D = sys.argv[1]
V2 = os.path.join(D, 'study-techniques-runs', 'v2')
AG = os.path.join(V2, 'agents')
csv.field_size_limit(10**9)
CAT = {'supports-claim', 'qualifies-claim', 'adjacent-subtopic',
       'off-topic-false-hit'}


def interval(k, n):
    low, high = modified_wilson_interval(k, n)
    return f'{k} of {n}, {100 * k / n:.1f} % ({100 * low:.1f} to {100 * high:.1f} %)'


def tsv_rows(path):
    """The verdict rows of a file: id, status, tags, reason[, confidence]."""
    rows = {}
    for line in open(path, encoding='utf8'):
        if line.strip() and not line.startswith('#'):
            p = line.rstrip('\n').split('\t')
            rows[p[0]] = p
    return rows


def run_rows(run, sheet):
    rows = {}
    for f in sorted(glob.glob(os.path.join(AG, run, sheet, 'out-*.tsv'))):
        rows.update(tsv_rows(f))
    return rows


def category(row):
    tags = set(row[2].split(','))
    if 'bears-on-claim' in tags:
        return 'bears-excluded'
    if 'no-abstract' in tags:
        return 'no-abstract'
    return next(iter(tags & CAT), '?')


print('== The first 16 queries (study-techniques-queries.sh --print)')
first = 'S1 S2 S3 S4 S5 S6 S7 S8 M1 M2 C1 C2 R1 R2 R3 R4'.split()
out = subprocess.run(['bash', os.path.join(D, 'study-techniques-queries.sh'),
                      '--print', *first], capture_output=True, text=True).stdout
queries = dict(re.findall(r'^(\w+): (.*)$', out, re.M))
ways = {'testing': r'test|retriev|quiz', 'spacing': r'spac|distributed|massed|massing|cram|lag effect|relearning',
        'mixing': r'interleav|blocked|mixed practice|shuffled|mixing|cumulative',
        'explaining': r'explanation|explaining|elaborative', 'highlighting': r'highlight|underlin|marking',
        'rereading': r're-?reading|restudy|repeated reading', 'summarising': r'summar'}
named = [q for q in first if any(re.search(p, queries[q], re.I) for p in ways.values())]
print(f'{len(queries)} queries, {len(named)} name an expected way; none:',
      [q for q in first if q not in named])

print('== Records (v2/facts3.txt, the review\'s facts.py on the session)')
print(open(os.path.join(V2, 'facts3.txt'), encoding='utf8').read().strip())
print('== The eighth query (v2/o8: O8.err, O8n.err, hold.ids)')
saved = re.findall(r'\((\d+)\s+papers', re.sub(r'\s+', ' ',
                   open(os.path.join(V2, 'o8', 'O8n.err')).read()))
held8 = sum(1 for l in open(os.path.join(V2, 'o8', 'hold.ids')) if l.strip())
facts = open(os.path.join(V2, 'facts3.txt'), encoding='utf8').read()
before = int(re.search(r'records (\d+)', facts)[1])
print('records after O8:', saved, '; new:', int(saved[-1]) - before,
      '; held for IEEE:', held8)
print('== Known studies (v2/facts2.txt)')
for line in open(os.path.join(V2, 'facts2.txt'), encoding='utf8'):
    if line.startswith('10.'):
        doi = line.split()[0]
        opened = sorted({q for q, _ in re.findall(r"\('(\w+)', '(\w+)'\)",
                                                 line.split('other:')[0])})
        print(doi, 'open queries:', opened)

print('== Trial (agents/runs-trial1, runs-trial2)')
sheets = ['new-014', 'old-027']
t56 = {i: r for s in sheets for i, r in run_rows('runs-trial1/s56', s).items()}
t55 = {i: r for s in sheets for i, r in run_rows('runs-trial1/s55', s).items()}
r56 = {i: r for s in sheets for i, r in run_rows('runs-trial2/s56', s).items()}
pairs = [(t56[i], t55[i]) for i in t56]
print('records', len(pairs), '; keep or discard agreed:',
      interval(sum(a[1] == b[1] for a, b in pairs), len(pairs)))
print('category agreed', sum(category(a) == category(b) for a, b in pairs),
      '; disagreements', sum(category(a) != category(b) for a, b in pairs))
print('keeps 5.6', sum(a[1] == 'kept' for a, _ in pairs), '5.5',
      sum(b[1] == 'kept' for _, b in pairs), '5.6 with the rules',
      sum(r[1] == 'kept' for r in r56.values()), 'of', len(r56))
key = json.load(open(os.path.join(AG, 'blind-key.json')))
verdicts = {'5.6': t56, '5.5': t55}
for name, path, col in (('orchestrating agent', 'rulings-main.txt', 1),
                        ('independent judge', 'rulings-independent.tsv', 2)):
    rulings = {}
    for line in open(os.path.join(AG, path), encoding='utf8'):
        p = line.rstrip('\n').split('\t' if '\t' in line else ' ')
        if len(p) > col:
            rulings[p[0]] = p[col]
    missed, doubtful = collections.Counter(), collections.Counter()
    for n, (a, b, rid) in key.items():
        r = rulings.get(n)
        if r not in ('A', 'B'):
            continue
        win, lose = (a, b) if r == 'A' else (b, a)
        w, lo = verdicts[win][rid][1], verdicts[lose][rid][1]
        missed[lose] += w == 'kept' and lo == 'discarded'
        doubtful[lose] += w == 'discarded' and lo == 'kept'
    print(f'{name}: discarded but should be kept {dict(missed)}; '
          f'kept but should not {dict(doubtful)}')
writing = [i for i, r in r56.items() if r[1] == 'discarded'
           and t56[i][1] == 'kept' and t55[i][1] == 'kept'
           and re.search('writ|summar', r[3], re.I)]
print('kept by both models, discarded with the rules for writing:', writing)

print('== Usage reports (result.json of every kept run)')
models = collections.Counter()
for f in glob.glob(os.path.join(V2, '**', 'result.json'), recursive=True):
    j = json.load(open(f))
    j = j[-1] if isinstance(j, list) else j
    models[tuple(sorted(j.get('modelUsage') or {}))] += 1
print(dict(models))

print('== Rounds (agents/import)')
for f in ('all.tsv', 'rest.tsv', 'round2-now.tsv', 'nl-now.tsv', 'held.tsv'):
    rows = tsv_rows(os.path.join(AG, 'import', f))
    print(f, len(rows), dict(collections.Counter(r[1] for r in rows.values())))
for f in sorted(glob.glob(os.path.join(AG, 'import', '*import.err'))):
    times = [l.strip() for l in open(f) if 'Elapsed' in l or 'Maximum resident' in l]
    print(os.path.basename(f), times)
sample = json.load(open(os.path.join(AG, 'rest', 'sample.json')))
rest = tsv_rows(os.path.join(AG, 'import', 'rest.tsv'))
bands = []
for group, drawn in sample.items():
    got = [rest[i] for i in drawn['ids'] if i in rest]
    kept = sum(r[1] == 'kept' for r in got)
    bands.append((drawn['population'], len(got), kept))
    print(group, 'of', drawn['population'], ':', interval(kept, len(got)))
whole = stratified_estimate(bands)
print(f'whole rest: {whole.population} records, {100 * whole.rate:.1f} % kept, '
      f'about {whole.rate * whole.population:.0f}')

print('== Themes')
declared = [l.split('\t')[0] for l in open(os.path.join(V2, 'themes.tsv'), encoding='utf8') if l.strip()]
merged = {}
for line in open(os.path.join(AG, 'map.tsv'), encoding='utf8'):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 2:
        merged[p[0]] = p[1]
themes, kept_ids = collections.Counter(), set()
for f in ('all.tsv', 'rest.tsv', 'round2-now.tsv'):
    for r in tsv_rows(os.path.join(AG, 'import', f)).values():
        if r[1] == 'kept':
            kept_ids.add(r[0])
            themes.update({merged.get(t, t) for t in r[2].split(',') if t and t not in CAT})
print('declared', len(declared), '; kept in rounds 1 to 3', len(kept_ids), '; themes', len(themes),
      '; on one record', sum(v == 1 for v in themes.values()))
kept = {r['id']: r for r in csv.DictReader(open(os.path.join(
    D, 'study-techniques-protocol', 'kept-records.tsv'), encoding='utf8'), delimiter='\t')}
all_themes = collections.Counter(t.strip() for r in kept.values() for t in r['themes'].split(',') if t.strip())
print('all kept', len(kept), '; themes', len(all_themes), '; on one record',
      sum(v == 1 for v in all_themes.values()))
NOT_THEMES = {'dataset-record', 'computable-data', 'no-abstract-nor-fulltext'}
for f in ('ai-offloading-themes.tsv', 'ai-practice-labels-themes.tsv'):
    names = [l.split('\t')[0] for l in open(os.path.join(D, f), encoding='utf8') if l.strip()]
    print(f, len(names), 'lines;', sum(n not in NOT_THEMES for n in names),
          'theme names (criteria and default labels left out)')
for f in ('ai-offloading-report.md', 'ai-practice-report.md'):
    lines = open(os.path.join(D, f), encoding='utf8').read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith('| Theme'))
    rows = []
    for l in lines[start + 2:]:
        if not l.startswith('|'):
            break
        rows.append(l.split('|')[1].strip())
    print(f, 'table of themes:', sum(r.strip('()').lower() != 'no theme' for r in rows),
          'rows besides "no theme"')

print('== Findings (study-techniques-protocol/review-findings.tsv)')
rows = list(csv.DictReader(open(os.path.join(D, 'study-techniques-protocol', 'review-findings.tsv'),
                                encoding='utf8'), delimiter='\t'))
print(len(rows), 'findings from', len({r['id'] for r in rows}), 'reviews')
print('direction', dict(collections.Counter(r['direction'] for r in rows)))
compared = collections.Counter(r['compared'] for r in rows)
print('compared', dict(compared))
for c in ('nothing', 'passive', 'other-way'):
    s = [r for r in rows if r['compared'] == c]
    print(f'better against {c}: {sum(r["direction"] == "better" for r in s)} of {len(s)}')
print('delay', dict(collections.Counter(r['delay'] for r in rows)))
directions = collections.defaultdict(set)
for r in rows:
    directions[r['id']].add(r['direction'])
by = collections.Counter((kept[i]['decision'] if i in kept else '?', d == {'better'})
                         for i, d in directions.items())
print('(category, only gains): reviews', dict(by))
