"""Teacher writes rewrites in each style; keep the FIRST candidate that preserves all recorded behaviour. python rewrite_teacher.py TAG NCB"""
import sys, os, json, time, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import prompts as P, check as K, mech as M
from fixi_lib.llm import LLM, FIXI
from fixi_lib.edits import APPLY, EditError
tag, ncb = sys.argv[1], int(sys.argv[2]); N = 4; sh, ns = (int(x) for x in os.environ.get("SHARD", "0/1").split("/"))
cbs = json.load(open(f"{FIXI}/data/cb_{tag}.json")); tasks = json.load(open(f"{FIXI}/data/tasks_{tag}.json"))
cnt = collections.Counter(t["cb"] for t in tasks); cbs = [c for c in cbs if cnt[c["id"]] >= 6][:ncb][sh::ns]
llm = LLM("teacher", FIXI + "/data/cache_teacher.jsonl", conc=96); pool = ThreadPoolExecutor(8)
styles = list(P.STYLES) + list(P.BAD); jobs = [(c, s) for c in cbs for s in styles]
gen = llm.batch([P.rewrite(c["files"], s) for c, s in jobs], n=N, temp=0.8, mt=6500)
def ok(c, f):
    got, _ = K.probe_results(f, c["probe_scripts"]); return all(got.get(k) == v for k, v in c["probes"].items())
def judge(x):
    (c, s), g = x; st = []; pick = None
    for o in g["out"]:
        try: f = APPLY["whole"](c["files"], o)
        except EditError as e: st.append(str(e)); continue
        if M.formatting_only(f) == M.formatting_only(c["files"]): st.append("noop"); continue
        good = ok(c, f); st.append("ok" if good else "behaviour")
        if good and pick is None: pick = f
    return c["id"], s, st, pick
V = {c["id"]: {"orig": c["files"]} for c in cbs}; stat = collections.defaultdict(collections.Counter)
for cid, s, st, pick in pool.map(judge, zip(jobs, gen)):
    stat[s].update(st)
    if pick: V[cid][s] = pick
for c in cbs:
    for nm, fn in (("format", M.formatting_only), ("stripped", M.stripped)):
        f = fn(c["files"]); good = ok(c, f); stat[nm]["ok" if good else "behaviour"] += 1
        if good: V[c["id"]][nm] = f
for s, k in stat.items(): print(f"{s:12s} {dict(k)}  codebases with a valid version: {sum(s in v for v in V.values())}/{len(cbs)}")
json.dump(V, open(f"{FIXI}/data/variants_{tag}.s{sh}.json", "w")); json.dump([c["id"] for c in cbs], open(f"{FIXI}/data/pilot_ids_{tag}.s{sh}.json", "w"))
