"""Re-run the hidden tests of failed runs and show why they failed.  python review.py TASKS.json RUNS.jsonl MAXN [full]"""
import sys, os, json, re, random, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import box as B
C = {c["id"]: c for c in json.load(open(sys.argv[1]))}; R = [json.loads(l) for l in open(sys.argv[2])]; n = int(sys.argv[3]); seen = set(); P = []
for r in random.Random(1).sample([r for r in R if not r["ok"]], k=sum(not r["ok"] for r in R)):
    if r["task"] not in seen: seen.add(r["task"]); P.append(r)
def show(r):
    c = C[r["cb"]]; f = next(f for f in c["feats"] if f["id"] == r["task"]); d = B.newdir()
    try:
        src = {p: s for p, s in (c["src"] if r["ver"] == "orig" else c["versions"][r["ver"]]).items()}; B.write({**c["other"], **c["vis"], **f["hidden"], **src, **r["changed"]}, d)
        rc, o = B.box(["/py/bin/python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/dev/null", "--rootdir", "/w", "--tb=short", "-W", "ignore", *f["hidden_ids"]], d, os.path.dirname(c["top"]), 90, dep=B.depdir(c))
        e = re.findall(r"^E\s+(.*)$", o, re.M); return r, f, [x[:170] for x in dict.fromkeys(e)][:7]
    finally: B.rmdir(d)
for r, f, e in ThreadPoolExecutor(6).map(show, P[:n]):
    print(f"\n##### {C[r['cb']]['project']} {f['kind']} {f['name']} size {f['size']} | hid {r['hid']} vis {r['vis']} end={r['end']} turns={r['turns']} edits={len(r['edits'])}"); print("\n".join("  E " + x for x in e))
    if len(sys.argv) > 4: print("  REQ " + f["request"][:1100].replace("\n", "\n      "))
