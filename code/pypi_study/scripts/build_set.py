"""build_set.py TAG POOL.json... : labelling set (original code only) from topped-up pools"""
import sys, json, random, collections
tag, fs = sys.argv[1], sys.argv[2:]; cb, T, seen = [], [], set()
for f in fs:
    D = json.load(open(f)); n = collections.Counter(t["cb"] for t in D["tasks"])
    for c in D["cbs"]:
        if n[c["id"]] >= 3 and c["id"] not in seen: seen.add(c["id"]); cb.append(c); ts = sorted((t for t in D["tasks"] if t["cb"] == c["id"]), key=lambda t: t["tid"]); random.Random(c["id"]).shuffle(ts); T += ts[:10]
T = [{k: v for k, v in t.items() if k not in ("reference", "fails")} for t in T]   # keep uploads small
assert len({t["tid"] for t in T}) == len(T), "duplicate task ids"
for n, o in (("cb", cb), ("tasks", T), ("variants", {c["id"]: {"orig": c["files"]} for c in cb}), ("pilot_ids", [c["id"] for c in sorted(cb, key=lambda c: -c["loc"])])): json.dump(o, open(f"data/raw/{n}_{tag}.json", "w"))
print(tag, len(cb), "codebases", len(T), "tasks")
