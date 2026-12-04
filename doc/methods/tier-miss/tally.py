"""Print the classes and the reasons of class D from miss.py and blocks.py.

Usage: python tally.py ROWS.json DBLOCKS.json SAMPLE REST

ROWS.json is miss.py's output, DBLOCKS.json blocks.py's; SAMPLE and REST
are the size of the broad session's sample of the rest and the number of
records it was drawn from (60 and 39786 in the case).  Reads only; prints
the classes and their kept records, the places of class B, the
expected numbers in the sample, the reasons of class D and the narrowed
queries that returned its records.  The count of the records naming a
model and the who-gains samples are not among them: the section takes
them from the report and from the who-gains chapter.  Added on
2026-12-04 to check the section's figures against the files of the
analysis.
"""
import json
import statistics
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
rows = json.load(open(sys.argv[1]))
d = json.load(open(sys.argv[2]))
n, rest = int(sys.argv[3]), int(sys.argv[4])

print('records per class:', sorted(Counter(r['cls'] for r in rows).items()))
print('kept per class:', sorted(Counter(
    r['cls'] for r in rows if r['status'] == 'kept').items()))
a = [r for r in rows if r['cls'] == 'A']
print('class A, same verdict in both runs:', sum(
    (r['status'] == 'kept') == (r['broad_status'] == 'kept') for r in a),
    'of', len(a))
print('records merged from two or more copies:', sum(
    1 for r in rows if (r.get('copies') or 0) > 1))
b = [r for r in rows if r['cls'] == 'B']
places = sorted(r['best'][0] for r in b)
print('class B: best places', places[0], 'to', places[-1],
      'median', statistics.median(places))
print('class B: in the sample', sum(r['in_sample'] for r in b),
      'never screened', sum(r['broad_status'] == 'pending' for r in b))
kept_b = [r for r in b if r['status'] == 'kept']
print('class B kept, best places:', sorted(r['best'][0] for r in kept_b))
print('expected in the sample: class B %.3f, kept of class B %.4f'
      % (n * len(b) / rest, n * len(kept_b) / rest))
groups = Counter(g for r in d for g in r['failS1'])
groups.update({'AGENT': sum('AGENT' in r['failS4'] for r in d)})
print('class D:', len(d), 'records; lacking a word of each group:',
      groups.most_common())
print('class D: pass every group of some broad query:',
      sum(1 for r in d if r['passes']))
print('class D: abstract in Portuguese or Spanish', sum(r['lang_pt'] for r in d),
      'no abstract', sum(r['noabs'] for r in d),
      'years', sorted(Counter(r['year'] for r in d).items()))
only = Counter('N3 only' if r['nq'] == ['N3'] else
               'NR1' if 'NR1' in r['nq'] else 'N1, NU1 or NC1' for r in d)
print('class D by narrowed query:', sorted(only.items()))
