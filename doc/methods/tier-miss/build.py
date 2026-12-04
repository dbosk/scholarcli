"""Build the chain session from the broad one, before its cited-by round.

Usage: python build.py BROAD.json ANSWERS.json OUT.json SEEDS.txt

Reads the broad session (read only; work on a copy) and fetch.py's
OpenAlex answers.  Writes OUT.json, a session with the broad session's
query, research context and searches, and as decisions: the seeds, the
broad session's kept records of 2026 with a DOI; and every record the
broad run screened (kept or discarded) that a seed's answer returns, so
that the cited-by round adds only works the broad run never screened.
Samples and earlier chaining rounds are left out.  Writes SEEDS.txt, the
seeds' paper ids one per line, and prints the counts.

The round itself was then run by Scholar on a copy of OUT.json:

  scholar sessions chain insecure-code-newer-chain --direction citations \\
    -p openalex --paper-id ... (one per line of SEEDS.txt)

Added on 2026-12-04 for #440, cleaned from the script of the
measurement; the session name is the case's.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
BROAD, ANSWERS, OUT, SEEDS = sys.argv[1:]


def nt(title):
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())


d = json.load(open(BROAD))
answers = json.load(open(ANSWERS))
decisions = d['decisions']
seeds = [z for z in decisions
         if z['status'] == 'kept' and (z['paper'] or {}).get('doi')
         and str(z['paper'].get('year')) == '2026']
by_doi, by_title = {}, {}
for z in decisions:
    p = z.get('paper') or {}
    if p.get('doi'):
        by_doi[p['doi'].lower()] = z
    by_title.setdefault(nt(p.get('title')), z)
keep = {id(z): z for z in seeds}
for s in seeds:
    for w in answers[s['paper']['doi'].lower()]['works']:
        z = by_doi.get((w['doi'] or '').lower()) or by_title.get(nt(w['title']))
        if z is not None and z['status'] != 'pending':
            keep[id(z)] = z
d['name'] = 'insecure-code-newer-chain'
d['decisions'] = list(keep.values())
d['llm_samples'] = []
d['tier_samples'] = []
d['snowball_rounds'] = []
json.dump(d, open(OUT, 'w'))
open(SEEDS, 'w').write('\n'.join(z['paper_id'] for z in seeds) + '\n')
print(len(seeds), 'seeds;', len(d['decisions']), 'decisions',
      sorted(Counter(z['status'] for z in d['decisions']).items()))
