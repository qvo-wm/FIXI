"""Check a chat model's rewrites with the same rules as the 30B model's (runs on the lab: needs the sandbox).  python prop/judge_results.py SET FILES.json OUT"""
import sys, os, json; os.environ["AIM"] = "lmcc"; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prop.rewrite import judge_files
tag, rep, out = sys.argv[1:4]; D = os.environ["FIXI"] + "/data/prop"; R = json.load(open(rep)); C = {c["id"]: c for c in json.load(open(f"{D}/{tag}.json"))}; F = {f["id"]: f for f in json.load(open(f"{D}/fresh_{tag}.0.json"))}; V = {}
for nm, (cid, files) in sorted(R.items()):
    c = {**C[cid], **F[cid]}; why, f = judge_files(c, files) if set(files) == set(c["files"]) else ("missing or extra files", None); V[cid] = {"orig": c["files"], **({"combined#0": f} if f else {})}; print(f"{nm:32s} {why}")
for c in C.values(): V.setdefault(c["id"], {"orig": c["files"]})      # a codebase without a rewrite counts as not improved
json.dump(V, open(f"{D}/rewrites_{out}.0.json", "w")); print("JUDGED", len(R), "returned;", sum(len(v) > 1 for v in V.values()), "valid and changed, of", len(V))
