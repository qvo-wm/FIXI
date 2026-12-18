"""Teacher writes probes and future tasks; everything is validated by execution. python author.py START END"""
import sys, os, json, re, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import prompts as P, check as K
from fixi_lib.llm import LLM, FIXI
from fixi_lib.tasks import round_
from fixi_lib.edits import APPLY, EditError
a, b = int(sys.argv[1]), int(sys.argv[2]); t0 = time.time()
cbs = [json.loads(l) for l in open(FIXI + "/data/" + os.environ.get("CB", "codebases.jsonl"))][a:b]
llm = LLM("teacher", FIXI + "/data/cache_teacher.jsonl", conc=96); pool = ThreadPoolExecutor(8)
# 1. probes
gen = llm.batch([P.probes(c["files"]) for c in cbs], n=2, temp=0.7, mt=4096)
def do_probes(x):
    c, g = x; scripts = []
    for o in g["out"]:
        code = K.code_of(o); pre, fns = K.split_functions(code, "probe", "probe_") if code else (None, [])
        if fns: scripts.append(pre + "\n\n" + "\n\n".join(fns))
    r0, cov = K.probe_results(c["files"], scripts, 0, True); r1, _ = K.probe_results(c["files"], scripts, 1); r2, _ = K.probe_results(c["files"], scripts, 2)
    want = {k: v for k, v in r0.items() if v not in ("OPAQUE", "ABORT") and not re.match(r"EXC:(NameError|ImportError|ModuleNotFoundError|UnboundLocalError)", v) and r1.get(k) == v == r2.get(k)}
    ex = K.exec_lines(c["files"]); c.update(probe_scripts=scripts, probes=want, coverage=round(len(cov & ex) / max(1, len(ex)), 3)); return c
cbs = list(pool.map(do_probes, zip(cbs, gen)))
print("probes done", round(time.time() - t0), "s; median coverage", sorted(c["coverage"] for c in cbs)[len(cbs) // 2], "; cov>=.7 and >=15 probes:", sum(c["coverage"] >= .7 and len(c["probes"]) >= 15 for c in cbs), "/", len(cbs), flush=True)
cbs = [c for c in cbs if c["coverage"] >= .7 and len(c["probes"]) >= 15]
T = round_(llm, pool, cbs, {})
for i, t in enumerate(T): t["tid"] = f"{t['cb'][:6]}_{i}"
good = [t for t in T if t["good"]]; tag = os.environ.get("TAG", "") + f"{a}_{b}"
print("tasks", len(T), "good", len(good), "; total s", round(time.time() - t0))
json.dump(cbs, open(f"{FIXI}/data/cb_{tag}.json", "w")); json.dump(good, open(f"{FIXI}/data/tasks_{tag}.json", "w")); json.dump(T, open(f"{FIXI}/data/tasks_all_{tag}.json", "w"))
