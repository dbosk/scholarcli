"""How many papers the samples of two groups share, by stream (#651).

Two pools of made-up paper ids (5,268 of them, the size of the
session of the issue, sorted), the first 700 and the first 4,970, so
that the smaller pool lies inside the larger one at the same places,
and 60 drawn from each, for 2,000 seeds: once
with both draws taking their keys from the one stream
`random.Random(seed)`, and once with a stream per group
(`scholar.llm_review.draw_stream`). Independent draws are expected to
share 700 * 60/700 * 60/4970, about 0.72 papers.

Run from a checkout with the modules tangled:

    PYTHONPATH=src python doc/eval/group-streams/measure.py
"""
import random

from scholar.llm_review import draw_stream, smallest_keys

ids = sorted(f"doi:10.5555/{n:05d}" for n in range(5268))
first, second = ids[:700], ids[:4970]
size, seeds = 60, range(2000)

for name, streams in (
    ("one stream", lambda seed: (random.Random(seed), random.Random(seed))),
    ("a stream per group", lambda seed: (draw_stream(seed, "counter"),
                                         draw_stream(seed, "support"))),
):
    shared = 0
    for seed in seeds:
        a, b = streams(seed)
        shared += len(set(smallest_keys(first, a, size))
                      & set(smallest_keys(second, b, size)))
    print(f"{name}: {shared / len(seeds):.2f} shared on average")
print(f"independent, expected: {700 * size / 700 * size / 4970:.2f}")
