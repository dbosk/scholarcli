"""How often an interval for the share of a whole rest holds it (#889).

A rest is cut into groups of ranks, a simple random sample without
replacement is drawn from each, and the groups' shares, weighted by the
groups' sizes, estimate the share of the whole rest. Three intervals for
that estimate are compared:

  recovery   `scholar.llm_review.recovered_interval`, the method of
             variance estimates recovery from the groups' modified Wilson
             intervals, which `sessions tier-sample --report` prints
  score      the score interval for a weighted sum of proportions, from
             the restricted maximum likelihood estimate (Escudeiro,
             Freitas and Afreixo 2017, section 3.2)
  adjusted   the adjusted Wald interval, 2/k successes and 2/k failures
             added to each of the k samples (Price and Bonett 2004, as
             variant-1 in Escudeiro, Freitas and Afreixo, Table 3)

For each rest and sample size the script prints the share of the
simulated samples whose interval held the true share, and in brackets
the shares of samples whose interval lay wholly above and wholly below
it: an interval below the truth says that less is left than there is.
Then the smallest coverage of each method over all the rows.

The second part is about the number of bearing records left among those
not drawn, in one group and in a whole rest, some of whose groups are
drawn whole. Two intervals are compared:

  left    `scholar.llm_review.bearing_left`, which the report prints: all
          the bearing records by the interval of the share, less those
          found in the sample
  scaled  the interval of the share times the records not drawn

In some rows drawn records are set aside at random, as records excluded
without a judgement of the work are.

Run from a checkout with the modules tangled (a few minutes):

    PYTHONPATH=src python doc/eval/rank-sample/measure.py [REPETITIONS]
"""
import math
import random
import sys

from scholar.llm_review import (
    WILSON_Z_95 as Z, bearing_left, modified_wilson_interval,
    recovered_interval,
)

# Sizes of the groups, and records that bear in each.
LARGE = (5000, 12000, 40000, 20000)
SMALL = (300, 1000, 30000, 10000)
DEEP = (300, 700, 1000, 48000)
EVEN = (4000, 4000, 4000, 4000)
RESTS = [
    (LARGE, (1350, 2040, 1000, 500)), (LARGE, (250, 240, 200, 40)),
    (LARGE, (1350, 600, 40, 0)),
    (SMALL, (81, 170, 750, 100)), (SMALL, (30, 50, 300, 300)),
    (SMALL, (90, 100, 15, 5)),
    (DEEP, (75, 84, 25, 120)), (DEEP, (75, 84, 25, 400)),
    (DEEP, (75, 84, 25, 1600)), (DEEP, (6, 7, 2, 120)),
    (EVEN, (1080, 680, 100, 100)), (EVEN, (80, 40, 20, 20)),
    (EVEN, (10, 10, 10, 10)),
    ((200, 150, 100, 300), (20, 15, 10, 30)),
]
SIZES = (20, 60, 200)
# Groups: records, bearing ones, drawn, of these set aside.
GROUPS = [
    (80, 20, 60, 0), (100, 27, 60, 0), (120, 30, 60, 0), (200, 54, 60, 0),
    (200, 54, 150, 0), (200, 6, 60, 0), (200, 2, 60, 0), (300, 30, 200, 0),
    (700, 119, 60, 0), (700, 119, 200, 0), (5000, 125, 60, 0),
    (80, 20, 60, 20), (200, 54, 60, 20), (200, 54, 150, 50),
    (5000, 125, 60, 20),
]
# Rests: sizes of the groups, bearing in each, drawn from each (a group
# of no more records is drawn whole), set aside in each.
LEFT = [
    ((200, 700, 5000, 2000), (54, 119, 125, 50), 60, 0),
    ((200, 700, 5000, 2000), (54, 119, 125, 50), 200, 0),
    ((200, 700, 1000, 48000), (54, 119, 25, 120), 60, 0),
    ((200, 700, 1000, 48000), (54, 119, 25, 120), 200, 0),
    ((200, 150, 100, 300), (20, 15, 10, 30), 60, 0),
    ((80, 90, 100, 120), (20, 15, 5, 2), 60, 0),
    ((50, 300, 2000, 40), (15, 51, 50, 2), 60, 0),
    ((50, 60, 80, 40), (15, 10, 8, 2), 60, 0),
    ((200, 700, 5000, 2000), (54, 119, 125, 50), 60, 15),
    ((80, 90, 100, 120), (20, 15, 5, 2), 60, 15),
    ((50, 300, 2000, 40), (15, 51, 50, 2), 60, 15),
]


def recovery(samples):
    return recovered_interval([
        (w, x / n, modified_wilson_interval(x, n)) for w, n, x in samples])


def score(samples):
    estimate = sum(w * x / n for w, n, x in samples)

    def restricted(c):
        total = 0.0
        for w, n, x in samples:
            a = n + w * c
            root = math.sqrt(max(0.0, a * a - 4 * w * x * c))
            total += w * (2 * x / (a + root) if a > 0
                          else (a - root) / (2 * w * c))
        return total

    def bound(sign):
        low, high = 0.0, 1.0
        while high * abs(estimate - restricted(sign * high)) < Z * Z:
            high *= 2
        for _ in range(60):
            middle = (low + high) / 2
            if middle * abs(estimate - restricted(sign * middle)) < Z * Z:
                low = middle
            else:
                high = middle
        return restricted(sign * high)

    return (bound(1) if estimate > 0 else 0.0,
            bound(-1) if estimate < 1 else 1.0)


def adjusted(samples):
    k = len(samples)
    centre = variance = 0.0
    for w, n, x in samples:
        p = (x + 2 / k) / (n + 4 / k)
        centre += w * p
        variance += w * w * p * (1 - p) / (n + 4 / k)
    half = Z * math.sqrt(variance)
    return max(0.0, centre - half), min(1.0, centre + half)


METHODS = (recovery, score, adjusted)


def drawn_bearing(rng, size, bearing, count):
    """How many of `count` records drawn without replacement bear."""
    found = 0
    for left in range(size, size - count, -1):
        if rng.random() * left < bearing - found:
            found += 1
    return found


def left_coverage(sizes, bearing, count, aside, repetitions):
    """The shares of samples whose intervals of the bearing records left
    hold them and lie below them, for `left` and for `scaled`.

    The records set aside are the first of the sample, so whether they
    bear has nothing to do with it; they are not left, and do not count
    as found.
    """
    rng = random.Random(889)
    seen, held = {}, [[0, 0, 0], [0, 0, 0]]
    drawn = [min(count, size) for size in sizes]
    for _ in range(repetitions):
        first = tuple(drawn_bearing(rng, size, k, aside)
                      for size, k in zip(sizes, bearing))
        found = tuple(drawn_bearing(rng, size - aside, k - f, n - aside)
                      for size, k, f, n in zip(sizes, bearing, first, drawn))
        true = sum(bearing) - sum(first) - sum(found)
        if (true, found) not in seen:
            rates = [(x / (n - aside), None if n == size
                      else modified_wilson_interval(x, n - aside))
                     for size, x, n in zip(sizes, found, drawn)]
            rest = [size - n for size, n in zip(sizes, drawn)]
            if len(sizes) == 1:
                [(_, (low, high))] = rates
                everything = [(sizes[0] - aside) * b for b in (low, high)]
                scaled = [rest[0] * b for b in (low, high)]
            else:
                everything = recovered_interval(
                    [(size - aside, *rate)
                     for size, rate in zip(sizes, rates)])
                scaled = recovered_interval(
                    [(n, *rate) for n, rate in zip(rest, rates)])
            seen[true, found] = [
                1 if low > true + 1e-9 else 2 if high < true - 1e-9 else 0
                for low, high in (
                    bearing_left(everything, sum(found), sum(rest)), scaled)]
        for counts, outcome in zip(held, seen[true, found]):
            counts[outcome] += 1
    return [[c / repetitions for c in counts] for counts in held]


def measure_left(repetitions):
    print("bearing records left; sizes; bearing; drawn; set aside: "
          "left, scaled")
    lowest = [1.0, 1.0]
    for sizes, bearing, count, aside in [
            *(((size,), (k,), n, a) for size, k, n, a in GROUPS), *LEFT]:
        results = left_coverage(sizes, bearing, count, aside, repetitions)
        lowest = [min(low, r[0]) for low, r in zip(lowest, results)]
        print(f"{sizes}; {bearing}; {count}; {aside}: " + ", ".join(
            "{:.3f} ({:.3f}, {:.3f})".format(*r) for r in results),
            flush=True)
    print("lowest coverage of left: {:.3f}, of scaled: {:.3f}".format(
        *lowest))


def main(repetitions):
    lowest = {m.__name__: (1.0, "") for m in METHODS}
    print("size of sample; sizes of groups; bearing; true share:",
          ", ".join(m.__name__ for m in METHODS))
    for sizes, bearing in RESTS:
        total, true = sum(sizes), sum(bearing) / sum(sizes)
        for n in SIZES:
            if n >= min(sizes):
                continue
            rng = random.Random(889)
            seen, held = {}, [[0, 0, 0] for _ in METHODS]
            for _ in range(repetitions):
                xs = tuple(drawn_bearing(rng, size, k, n)
                           for size, k in zip(sizes, bearing))
                if xs not in seen:
                    samples = [(s / total, n, x) for s, x in zip(sizes, xs)]
                    seen[xs] = [1 if low > true + 1e-12
                                else 2 if high < true - 1e-12 else 0
                                for low, high in (m(samples)
                                                  for m in METHODS)]
                for counts, outcome in zip(held, seen[xs]):
                    counts[outcome] += 1
            cells = []
            for method, counts in zip(METHODS, held):
                share = [c / repetitions for c in counts]
                cells.append(f"{share[0]:.3f} ({share[1]:.3f}, "
                             f"{share[2]:.3f})")
                lowest[method.__name__] = min(
                    lowest[method.__name__],
                    (share[0], f"{n} of {sizes} with {bearing}"))
            print(f"{n}; {sizes}; {bearing}; {true:.2%}: "
                  + ", ".join(cells), flush=True)
    for name, (share, where) in lowest.items():
        print(f"lowest coverage of {name}: {share:.3f} ({where})")
    print()
    measure_left(repetitions)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10000)
