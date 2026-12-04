"""Score the gemma4-vs-Sonnet evaluation.

Usage: python score.py EXPORT.jsonl [JUDGEMENTS.jsonl] [--weights kept=415,discarded=492]

Reads build_export.py's EXPORT.jsonl and judge.py's JUDGEMENTS.jsonl and
prints the report on standard output; writes nothing.  Without
JUDGEMENTS.jsonl only the figures that need no judge are reported.
--weights takes STRATUM=COUNT pairs separated by commas, written either
as --weights SPEC or as --weights=SPEC (the evaluation's Part A used
kept=415,discarded=492, the strata's sizes in its session).

Reports per condition (e.g. gemma4-n1, gemma4-n10, sonnet-n10), and per
part within it (A: unreviewed Sonnet decisions, B: human decisions): verdict agreement and Cohen's kappa between the models; each
model's accuracy against the human verdicts (where present) and against
the judge; the judge's own accuracy against the humans; tag ratings and
preferences; papers where a model gave no usable verdict.

Subgroups: per stratum (when rows carry one), per source of the human
verdict (human vs reviewed LLM decision), and with vs without abstract.
A stratified sample over-represents small strata, so --weights gives each
stratum's share of the population and the main rates are also reported
weighted: rate = sum over strata of weight * rate in stratum.
"""

import argparse
import collections
import json
import pathlib

VERDICTS = ("kept", "discarded")


def kappa(pairs):
    """Cohen's kappa for a list of (x, y) labels from VERDICTS."""
    pairs = [(x, y) for x, y in pairs if x in VERDICTS and y in VERDICTS]
    n = len(pairs)
    if n == 0:
        return None, 0
    po = sum(x == y for x, y in pairs) / n
    pe = sum(
        (sum(x == v for x, _ in pairs) / n) * (sum(y == v for _, y in pairs) / n)
        for v in VERDICTS
    )
    return (None if pe == 1 else (po - pe) / (1 - pe)), n


def acc(pairs):
    pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
    return (sum(x == y for x, y in pairs) / len(pairs), len(pairs)) if pairs else (None, 0)


def pct(v):
    return "n/a" if v is None else f"{100 * v:.0f}%"


def report(title, rows, judged):
    print(f"\n=== {title}: {len(rows)} papers ===")
    s = [r["sonnet"].get("verdict") for r in rows]
    g = [(r.get("gemma") or {}).get("verdict") for r in rows]
    bad_g = sum(v not in VERDICTS for v in g)
    bad_s = sum(v not in VERDICTS for v in s)
    print(f"No usable verdict: Sonnet {bad_s}, gemma4 {bad_g}")

    a, n = acc(list(zip(s, g)))
    k, _ = kappa(list(zip(s, g)))
    print(f"Sonnet vs gemma4 verdict agreement: {pct(a)} (n={n}), kappa {k if k is None else round(k, 2)}")
    conf = collections.Counter(zip(s, g))
    print("  confusion (Sonnet, gemma4):", dict(conf))

    humans = [(r.get("human") or {}).get("verdict") for r in rows]
    if any(humans):
        for name, preds in (("Sonnet", s), ("gemma4", g)):
            a, n = acc(list(zip(preds, humans)))
            k, _ = kappa(list(zip(preds, humans)))
            print(f"{name} vs human: accuracy {pct(a)} (n={n}), kappa {k if k is None else round(k, 2)}")

    js = [judged.get((r["id"], r.get("condition"))) for r in rows]
    have = [(r, j) for r, j in zip(rows, js) if j]
    if not have:
        print("No judgements yet.")
        return
    print(f"Judged: {len(have)}")
    tally = {m: collections.Counter() for m in ("Sonnet", "gemma4")}
    pref = collections.Counter()
    for r, j in have:
        jj = j["judgement"]
        sa = j["sonnet_is_a"]
        side = {"Sonnet": "a" if sa else "b", "gemma4": "b" if sa else "a"}
        for m in tally:
            tally[m]["verdict_ok"] += bool(jj[f"{side[m]}_verdict_correct"])
            cat = jj[f"{side[m]}_category_correct"]
            if cat in ("yes", "no"):
                tally[m]["cat_n"] += 1
                tally[m]["cat_ok"] += cat == "yes"
            tally[m]["tags_" + jj[f"{side[m]}_tags"]] += 1
        p = jj["preferred"]
        pref["tie" if p == "tie" else ("Sonnet" if (p == "A") == sa else "gemma4")] += 1
    for m, t in tally.items():
        cat = f", category correct {pct(t['cat_ok'] / t['cat_n'])} (n={t['cat_n']})" if t["cat_n"] else ""
        print(
            f"Judge says {m} verdict correct: {pct(t['verdict_ok'] / len(have))}{cat}; "
            f"tags good/partial/poor: {t['tags_good']}/{t['tags_partial']}/{t['tags_poor']}"
        )
    print("Judge prefers:", dict(pref))
    tin = sum((j.get("usage") or {}).get("input") or 0 for _, j in have)
    tout = sum((j.get("usage") or {}).get("output") or 0 for _, j in have)
    print(f"Judge tokens: {tin} in, {tout} out, {sum(j['seconds'] for _, j in have):.0f} s")
    jh = [(j["judgement"]["own_verdict"], (r.get("human") or {}).get("verdict")) for r, j in have]
    if any(h for _, h in jh):
        a, n = acc(jh)
        print(f"Judge's own verdict vs human: {pct(a)} (n={n})")


def rates(rows, judged):
    """Per-row indicators: models agree; judge says Sonnet / gemma4 verdict correct."""
    out = {"agree": [], "judge_sonnet_ok": [], "judge_gemma_ok": []}
    for r in rows:
        sv, gv = r["sonnet"].get("verdict"), (r.get("gemma") or {}).get("verdict")
        if sv in VERDICTS and gv in VERDICTS:
            out["agree"].append(sv == gv)
        j = judged.get((r["id"], r.get("condition")))
        if j:
            jj, sa = j["judgement"], j["sonnet_is_a"]
            out["judge_sonnet_ok"].append(bool(jj["a_verdict_correct" if sa else "b_verdict_correct"]))
            out["judge_gemma_ok"].append(bool(jj["b_verdict_correct" if sa else "a_verdict_correct"]))
    return {k: (sum(v) / len(v) if v else None, len(v)) for k, v in out.items()}


def weighted(title, rows, judged, weights):
    """Rates per stratum and weighted by the strata's population shares."""
    strata = sorted({r.get("stratum") for r in rows if r.get("stratum")})
    if not strata:
        return
    per = {st: rates([r for r in rows if r.get("stratum") == st], judged) for st in strata}
    print(f"\n--- {title}: per stratum ---")
    for st in strata:
        print(f"  {st}: " + ", ".join(f"{k} {pct(v)} (n={n})" for k, (v, n) in per[st].items()))
    if weights and all(st in weights for st in strata):
        total = sum(weights[st] for st in strata)
        line = []
        for k in ("agree", "judge_sonnet_ok", "judge_gemma_ok"):
            if all(per[st][k][0] is not None for st in strata):
                line.append(f"{k} {pct(sum(weights[st] / total * per[st][k][0] for st in strata))}")
        print(f"  weighted ({', '.join(f'{st}={weights[st]}' for st in strata)}): " + ", ".join(line))


def subgroups(title, rows, judged):
    """With vs without abstract, and per source of the human verdict."""
    def has_abstract(r):
        return bool((r.get("abstract") or "").strip())
    groups = {
        "with abstract": [r for r in rows if has_abstract(r)],
        "without abstract": [r for r in rows if not has_abstract(r)],
    }
    for src in sorted({(r.get("human") or {}).get("source") for r in rows} - {None}):
        groups[f"human source={src}"] = [r for r in rows if (r.get("human") or {}).get("source") == src]
    for name, grp in groups.items():
        if grp and len(grp) < len(rows):
            report(f"{title}, {name}", grp, judged)


def cross_conditions(rows):
    """Agreement between the second screeners of every pair of conditions, per part."""
    by = collections.defaultdict(dict)
    for r in rows:
        by[(r.get("part"), r.get("condition"))][r["id"]] = (r.get("gemma") or {}).get("verdict")
    keys = sorted(by, key=str)
    lines = []
    for i, (pa, ca) in enumerate(keys):
        for pb, cb in keys[i + 1:]:
            if pa != pb:
                continue
            common = set(by[(pa, ca)]) & set(by[(pb, cb)])
            pairs = [(by[(pa, ca)][x], by[(pb, cb)][x]) for x in common]
            a, n = acc([(x, y) for x, y in pairs if x in VERDICTS and y in VERDICTS])
            k, _ = kappa(pairs)
            lines.append(f"  part {pa}: {ca} vs {cb}: agreement {pct(a)} (n={n}), kappa {k if k is None else round(k, 2)}")
    if lines:
        print("\n=== Second screener, condition vs condition ===")
        print("\n".join(lines))


def parse_weights(spec):
    """Parse STRATUM=COUNT,STRATUM=COUNT into a dict, for --weights."""
    weights = {}
    for part in spec.split(","):
        stratum, sep, count = part.partition("=")
        if not (sep and stratum.strip()):
            raise argparse.ArgumentTypeError(f"not STRATUM=COUNT: {part!r}")
        try:
            weights[stratum.strip()] = float(count)
        except ValueError:
            raise argparse.ArgumentTypeError(f"not a number: {count!r}")
    return weights


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=pathlib.Path, help="build_export.py's EXPORT.jsonl")
    ap.add_argument("judgements", type=pathlib.Path, nargs="?",
                    help="judge.py's JUDGEMENTS.jsonl (optional)")
    ap.add_argument("--weights", type=parse_weights, default={},
                    metavar="STRATUM=COUNT,...",
                    help="each stratum's size in the population, e.g. kept=415,discarded=492")
    args = ap.parse_args()
    weights = args.weights
    rows = [json.loads(l) for l in args.export.read_text().splitlines() if l.strip()]
    judged = {}
    if args.judgements is not None:
        if not args.judgements.exists():
            ap.error(f"no such file: {args.judgements}")
        for l in args.judgements.read_text().splitlines():
            if l.strip():
                j = json.loads(l)
                judged[(j["id"], j.get("condition"))] = j
    for cond in sorted({r.get("condition") for r in rows}, key=str):
        crows = [r for r in rows if r.get("condition") == cond]
        name = cond or "(no condition)"
        parts = sorted({r.get("part") for r in crows if r.get("part")})
        groups = [(f"{name}, part {p}", [r for r in crows if r.get("part") == p]) for p in parts] if len(parts) > 1 else [(name, crows)]
        if len(parts) > 1:
            report(name, crows, judged)
        for gname, grows in groups:
            report(gname, grows, judged)
            weighted(gname, grows, judged, weights)
            subgroups(gname, grows, judged)
    cross_conditions(rows)


if __name__ == "__main__":
    main()
