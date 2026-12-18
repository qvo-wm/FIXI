"""Keep requesting different tasks until each codebase has GOAL good ones. python topup.py IN.json OUT_TAG ; IN = {"cbs": [...], "tasks": [...]}"""
import sys, os, json, time, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib.llm import LLM, FIXI
from fixi_lib.tasks import round_
GOAL, ROUNDS = 8, 4; t0 = time.time(); sh, ns = (int(x) for x in os.environ.get("SHARD", "0/1").split("/"))

def load(a):
    """IN.json, or 'chunks:PREFIX' to join cb_PREFIX*.json and tasks_PREFIX*.json written by author.py on this host"""
    if not a.startswith("chunks:"): return json.load(open(a))
    import glob; P = a[7:]; D = {"cbs": [], "tasks": []}
    for f in sorted(glob.glob(f"{FIXI}/data/cb_{P}*.json")):
        D["cbs"] += json.load(open(f)); D["tasks"] += [{**t, "good": True} for t in json.load(open(f.replace("/cb_", "/tasks_")))]
    return D
D = load(sys.argv[1]); cbs = D["cbs"][sh::ns]; ids = {c["id"] for c in cbs}; T = [t for t in D["tasks"] if t["cb"] in ids]
llm = LLM("teacher", FIXI + "/data/cache_teacher.jsonl", conc=96); pool = ThreadPoolExecutor(8)
def count(): return collections.Counter(t["cb"] for t in T if t.get("good"))
for r in range(ROUNDS):
    n = count(); todo = [c for c in cbs if n[c["id"]] < GOAL]
    if not todo: break
    avoid = collections.defaultdict(list)
    for t in T: avoid[t["cb"]].append(" ".join(t["request"].split())[:110])
    new = round_(llm, pool, todo, {k: v[-24:] for k, v in avoid.items()}); m = collections.Counter(t["cb"] for t in T)
    for t in new: t["tid"] = f"{t['cb'][:6]}_{r+1}_{m[t['cb']]}"; m[t["cb"]] += 1
    T += new; n = count()
    print(f"round {r+1}: {len(todo)} codebases, {len(new)} tasks, {sum(t['good'] for t in new)} good; with >=6: {sum(n[c['id']] >= 6 for c in cbs)}/{len(cbs)}; {time.time()-t0:.0f}s", flush=True)
json.dump({"cbs": cbs, "tasks": [t for t in T if t.get("good")]}, open(f"{FIXI}/data/pool_{sys.argv[2]}.s{sh}.json", "w"))
