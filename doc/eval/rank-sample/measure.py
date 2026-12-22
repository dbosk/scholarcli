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

Run from a checkout with the modules tangled (a few minutes):

    PYTHONPATH=src python doc/eval/rank-sample/measure.py [REPETITIONS]
"""
import math
import random
import sys

from scholar.llm_review import (
    WILSON_Z_95 as Z, modified_wilson_interval, recovered_interval,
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


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10000)
