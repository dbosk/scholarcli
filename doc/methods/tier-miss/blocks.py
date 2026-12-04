"""Which groups of the broad queries does each class-D record fail?

Usage: python blocks.py QUERIES.sh NARROW.json ROWS.json DBLOCKS.json

QUERIES.sh defines each group of words as a shell variable,
NAME='( ... OR ... )', and each query as Q[LABEL]="$NAME AND $NAME ...".
NARROW.json is the narrowed session (read only), ROWS.json the output of
miss.py.  Writes DBLOCKS.json, one row per record of class D (not in the
broad session), and prints the counts.

The test is a plain case-insensitive match of each word or phrase of a
group, at word boundaries, against the record's stored title and
abstract.  The databases stem, split words and index more than the
stored text, each in its own way, so this approximates what they match;
`scholar sessions explain-miss` asks the database itself, for each work
against each search.  `nq` lists the narrowed queries whose answers held the record.

Written for the case of section "What a tier and its sample did not
find" of the methods part: BROAD names its broad queries and LANGUAGE
three Portuguese and Spanish words for security and vulnerability,
matched anywhere in the lower-cased title and abstract (so also as the
start of a longer word), which `lang_pt` records.  The sessions and the query file are not published
here.
"""
import json
import re
import sys
from collections import Counter

if len(sys.argv) != 5:
    sys.exit(__doc__)
QUERIES, NARROW, ROWS, OUT = sys.argv[1:]

BROAD = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'U1', 'R1', 'R2',
         'C1', 'C2', 'C3', 'C4', 'CR1', 'CR2']
LANGUAGE = r'segurança|seguridad|vulnerabilidad'

src = open(QUERIES).read()
blocks = dict(re.findall(r"^([A-Z0-9]+)='(\(.*\))'\s*$", src, re.M))
queries = dict(re.findall(r'^Q\[([A-Z0-9]+)\]="(.*)"\s*$', src, re.M))


def expanded(query):
    """The query as sent: every $NAME replaced by its group."""
    return ' '.join(re.sub(r'\$([A-Z0-9]+)',
                           lambda m: blocks[m.group(1)], query).split())


label_of = {expanded(q): label for label, q in queries.items()}


def terms(block):
    return [t.strip('"') for t in re.findall(r'"[^"]+"|[^\s()]+', block)
            if t != 'OR']


def hit(block, text):
    for t in terms(blocks[block]):
        if re.search(r'(?<![A-Za-z0-9])' + re.escape(t.lower())
                     + r'(?![A-Za-z0-9])', text):
            return True
    return False


a = json.load(open(NARROW))
by = {x['paper_id']: x for x in a['decisions']}
rows = json.load(open(ROWS))
out = []
fail_count = Counter()
none_ok = 0
for r in rows:
    if r['cls'] != 'D':
        continue
    x = by[r['id']]
    p = x['paper']
    text = ((p.get('title') or '') + ' ' + (p.get('abstract') or '')).lower()
    res = {}
    passes = []
    for q in BROAD:
        bl = re.findall(r'\$([A-Z0-9]+)', queries[q])
        failed = [b for b in bl if not hit(b, text)]
        res[q] = failed
        if not failed:
            passes.append(q)
    fail_count[tuple(res['S1'])] += 1
    if not passes:
        none_ok += 1
    nq = sorted({label_of.get(' '.join(f['query'].split()), '?')
                 for f in x.get('found_by') or []})
    out.append(dict(id=r['id'], title=r['title'], status=r['status'],
                    year=r['year'],
                    noabs=not (p.get('abstract') or '').strip(),
                    passes=passes, failS1=res['S1'], failS3=res['S3'],
                    failS4=res['S4'],
                    lang_pt=bool(re.search(LANGUAGE, text)), nq=nq))
json.dump(out, open(OUT, 'w'), indent=1)
print('D records', len(out), 'pass no broad query by text:', none_ok)
print('S1 failing groups:', fail_count.most_common())
print('pass some broad query by text:', sum(1 for o in out if o['passes']))
print('no abstract:', sum(o['noabs'] for o in out))
print('abstract in Portuguese or Spanish:', sum(o['lang_pt'] for o in out))
print('narrowed queries:', Counter(tuple(o['nq']) for o in out).most_common())
