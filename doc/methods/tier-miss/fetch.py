"""Ask a provider for the works that cite each kept record of a session.

Usage: python fetch.py FLAT.json PROVIDER ANSWERS.json

FLAT.json is flat.py's list of the broad session's records; every kept
record with a DOI is a seed (220 in the case).  PROVIDER is a Scholar
provider name (openalex or s2 in the case).  For each seed, asks the
provider for every citing work, with no limit, through Scholar's own
chaining call (the one behind `scholar sessions chain --direction
citations`), and writes ANSWERS.json: per seed DOI the error (null when
the answer is complete), the total the provider reported, whether the
answer fell short, and the works (DOI, title, year, id, the first 3,000
characters of the abstract).  The file is rewritten after every seed, so
an interrupted run keeps what it has.  Prints one line per seed.

This makes live requests, at Scholar's pace for the provider.  Run it
with Scholar importable (PYTHONPATH=src from a checkout) and with
SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch directories.  In
the case Semantic Scholar was asked without a key (`env -u S2_API_KEY`),
since the key was throttled on the citation endpoints (#441).

Added on 2026-12-04 for #440, cleaned from the script of the
measurement (oa.json, s2.json and s2-anon.json were written by it).
"""
import json
import sys

from scholar import providers

if len(sys.argv) != 4:
    sys.exit(__doc__)
FLAT, PROVIDER, OUT = sys.argv[1:]

seeds = sorted({r['doi'] for r in json.load(open(FLAT))
                if r['status'] == 'kept' and r['doi']})
provider = providers.get_provider(PROVIDER)
if provider is None:
    sys.exit(f'no provider {PROVIDER!r}')
providers.start_chain_run([provider])
answers = {}
for i, doi in enumerate(seeds):
    answer = providers.chain_answer(provider, doi, 'citations')
    answers[doi] = dict(
        error=answer.error, total=answer.total, incomplete=answer.incomplete,
        works=[dict(doi=p.doi, title=p.title, year=p.year, id=p.id,
                    abstract=(p.abstract or '')[:3000])
               for p in answer.papers])
    print(i, doi, len(answer.papers), answer.error, flush=True)
    json.dump(answers, open(OUT, 'w'))
