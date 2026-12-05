"""Ask OpenAlex what it records of some works' references.

Usage: python refs.py FLAT.json OUT.json DOI [DOI ...]

FLAT.json is flat.py's list of the broad session's records.  For the
given DOIs (the targets that a cited-by step did not reach), asks
OpenAlex in one request for each work's publication date and the works
it references, then in one more request for the DOIs of those
references, and prints per work the date, the number of references
OpenAlex holds and how many of them are kept records of the broad
session.  A work whose references OpenAlex has not parsed cannot be
reached from any seed by a cited-by step in OpenAlex.  Writes the two
answers to OUT.json, as received, so that the figures can be read again
without asking.

Two live requests to api.openalex.org, without a key or a contact
address.  Added on 2026-12-04 for #440.
"""
import json
import sys

import requests

if len(sys.argv) < 4:
    sys.exit(__doc__)
FLAT, OUT = sys.argv[1:3]
DOIS = [d.lower() for d in sys.argv[3:]]
API = 'https://api.openalex.org/works'
HEADERS = {'User-Agent': 'scholar-methods-check'}

kept = {r['doi'] for r in json.load(open(FLAT))
        if r['status'] == 'kept' and r['doi']}
works = requests.get(API, headers=HEADERS, timeout=60, params={
    'filter': 'doi:' + '|'.join(DOIS),
    'select': 'id,doi,publication_date,referenced_works_count,'
              'referenced_works',
    'per-page': 50}).json()
cited = sorted({w for r in works['results'] for w in r['referenced_works']})
refs = {'results': []}
if cited:
    refs = requests.get(API, headers=HEADERS, timeout=60, params={
        'filter': 'openalex:' + '|'.join(c.rsplit('/', 1)[-1]
                                         for c in cited),
        'select': 'id,doi', 'per-page': 200}).json()
json.dump(dict(works=works, references=refs), open(OUT, 'w'), indent=1)

doi_of = {r['id']: (r['doi'] or '').lower().removeprefix('https://doi.org/')
          for r in refs['results']}
found = set()
for r in works['results']:
    doi = (r['doi'] or '').lower().removeprefix('https://doi.org/')
    found.add(doi)
    ref_dois = [doi_of.get(w, '') for w in r['referenced_works']]
    print(f"{doi}: published {r['publication_date']}, "
          f"{r['referenced_works_count']} references in OpenAlex, "
          f"{sum(1 for d in ref_dois if d in kept)} of them kept in the "
          f"broad session")
for doi in DOIS:
    if doi not in found:
        print(f'{doi}: not in OpenAlex')
