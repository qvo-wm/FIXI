"""Join labels into data/raw/clf_F.json. New codebases get folds 0-4; pilot codebases get fold -1 (training only)."""
import sys, json, glob, random; sys.path.insert(0, ".")
from fixi_lib.edits import show
from fixi_lib import prompts as P
R = "data/raw/"; D = []; ids = []
for tag, fs in (("P", [R + "main/P_main.json"]), ("F1", glob.glob(R + "lab/lab_F1.s*.json")), ("F2", glob.glob(R + "lab/lab_F2.s*.json"))):
    cb = {c["id"]: c for c in json.load(open(f"{R}cb_{tag}.json"))}; T = {t["tid"]: t for t in json.load(open(f"{R}tasks_{tag}.json"))}; L = [r for f in fs for r in json.load(open(f)) if r["variant"] == "orig"]
    assert {r["tid"] for r in L} == set(T) and all(len(r["res"]) == 16 for r in L), (tag, len(L), len(T), [len(r["res"]) for r in L if len(r["res"]) != 16][:5])
    if tag != "P": ids += sorted({r["cb"] for r in L})
    for r in L:
        c, t = cb[r["cb"]], T[r["tid"]]; code = show(c["files"])
        D.append(dict(cb=r["cb"], tid=r["tid"], src=tag, rank=c["rank"], code=code, request=t["request"], y=sum(x == "pass" for x in r["res"]) / 16, res=[x == "pass" for x in r["res"]], teacher=t["teacher_pass"],
            prompt=P.solve(c["files"], t["request"], "defs"), p_code=f"Here is a small Python codebase.\n\n{code}\n\nMake a change requested by a user.", p_req=f"Make this change to a small Python codebase:\n{t['request']}"))
assert len(ids) == len(set(ids)); random.Random(0).shuffle(ids); f = {c: i % 5 for i, c in enumerate(ids)}
for d in D: d["fold"] = f.get(d["cb"], -1)
assert len({d["tid"] for d in D}) == len(D); json.dump(D, open(R + "clf_F.json", "w")); new = [d for d in D if d["fold"] >= 0]
print(len(D), "examples;", len(new), "scored, from", len(ids), "codebases; mean pass", round(sum(d["y"] for d in new) / len(new), 3), "per fold", [sum(d["fold"] == k for d in D) for k in range(5)])
