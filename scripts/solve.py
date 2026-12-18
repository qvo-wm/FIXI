"""Frozen solver attempts every task on every version. python solve.py MODEL TAG KIND N OUT [variants,comma] [max_tasks]"""
import sys, os, json, time, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import prompts as P, check as K
from fixi_lib.llm import LLM, FIXI
from fixi_lib.edits import APPLY, EditError
sh, ns = (int(x) for x in os.environ.get("SHARD", "0/1").split("/"))
model, tag, kind, N, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
only = set(sys.argv[6].split(",")) if len(sys.argv) > 6 and sys.argv[6] != "all" else None; mt = int(sys.argv[7]) if len(sys.argv) > 7 else 99
cbs = {c["id"]: c for c in json.load(open(f"{FIXI}/data/cb_{tag}.json"))}; ids = json.load(open(f"{FIXI}/data/pilot_ids_{tag}.json")); V = json.load(open(f"{FIXI}/data/variants_{tag}.json"))
by = collections.defaultdict(list)
for t in json.load(open(f"{FIXI}/data/tasks_{tag}.json")): by[t["cb"]].append(t)
jobs = [(i, v, f, t) for i in ids[sh::ns] for t in by[i][:mt] for v, f in V[i].items() if not only or v in only]
llm = LLM(model, f"{FIXI}/data/cache_{model}.jsonl", conc=96); pool = ThreadPoolExecutor(8); t0 = time.time()
gen = llm.batch([P.solve(f, t["request"], kind) for _, _, f, t in jobs], n=N, temp=0.7, mt={"whole": 6000}.get(kind, 2500))
def judge(x):
    (i, v, f, t), g = x; c = cbs[i]; r = []
    for o, fin in zip(g["out"], g["fin"]):
        try: e = APPLY[kind](f, o)
        except EditError as er: r.append("len" if fin == "length" else str(er)); continue
        if not K.meets(e, t["tests"], t["want"]): r.append("tests"); continue
        frac, _ = K.regress(e, c["probe_scripts"], c["probes"], set(t["keep_probes"])); r.append("pass" if frac == 1 else "regress")
    return dict(cb=i, variant=v, tid=t["tid"], res=r, pt=g["pt"], ct=g["ct"], err=g.get("err"))
R = list(pool.map(judge, zip(jobs, gen)))
json.dump(R, open(f"{FIXI}/results/{out}.s{sh}.json", "w"))
print("graded in total s", round(time.time() - t0)); tot = collections.Counter(x for r in R for x in r["res"]); n = sum(tot.values()); print({k: round(v / n, 3) for k, v in tot.most_common()}, "n", n)
for v in sorted({r["variant"] for r in R}):
    q = [x for r in R if r["variant"] == v for x in r["res"]]; print(f"{v:12s} pass {sum(x == 'pass' for x in q) / len(q):.3f} n={len(q)}")
