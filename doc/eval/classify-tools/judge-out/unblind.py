"""Map a blind judge's grades (letters A/B/C) back to the arms via the key."""
import json, sys, collections
judge_file, key_file = sys.argv[1], sys.argv[2]
key = json.load(open(key_file))
tot = collections.Counter(); n = 0; amb = 0
misses = collections.defaultdict(list); best = collections.Counter()
for line in open(judge_file):
    j = json.loads(line); n += 1; amb += bool(j.get("ambiguous"))
    k = key[j["id"]]
    arm_of = {L: (k[L] if isinstance(k.get(L), str) else k.get("letters", {}).get(L)) for L in "ABC"}
    for L in "ABC":
        arm = arm_of[L]
        tot[(arm, "verdict")] += bool(j[L]["verdict_ok"])
        tot[(arm, "category")] += bool(j[L]["category_ok"])
        tot[(arm, "false")] += bool(j[L].get("false_claims"))
        if not j[L]["verdict_ok"]:
            misses[arm].append(j["id"] + ("*" if j.get("ambiguous") else ""))
    for L in j.get("best", []):
        best[arm_of[L]] += 1
arms = sorted({a for a, _ in tot})
print(f"{judge_file}: {n} papers, {amb} ambiguous (* below)")
for a in arms:
    print(f"  {a:12} verdict ok {tot[(a,'verdict')]}/{n}  category ok {tot[(a,'category')]}/{n}  "
          f"false/unsupported claims {tot[(a,'false')]}  best {best[a]}  verdict misses {misses[a]}")
