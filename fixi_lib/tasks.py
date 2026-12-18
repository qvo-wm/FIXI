"""One round of task writing: requests + check calls from the teacher, expected results from agreement between blind solutions."""
import re, collections
from . import prompts as P, check as K
from .edits import APPLY, EditError
NS = 5
BLOCK = re.compile(r"###\s*REQUEST\s*\n(.*?)\n###\s*CHECKS\s*\n```(?:python)?\n(.*?)\n```", re.S)

def judge(c, t, g):
    sol = []; t["fails"] = []
    for o in g["out"]:
        try: f = APPLY["defs"](c["files"], o)
        except EditError as e: t["fails"].append(str(e)); continue
        a, b = (K.run(f, t["tests"], "probes", seed=s) for s in (0, 1))
        if a["ok"] and b["ok"]: sol.append((f, {k: v for k, v in a["res"].items() if b["res"].get(k) == v}))
        else: t["fails"].append("crash")
    t["want"] = K.consensus([r for _, r in sol]) if len(sol) >= 3 else {}
    base = K.run(c["files"], t["tests"], "probes")["res"]
    t["informative"] = K.informative(t["want"], base)
    ok = [f for f, r in sol if t["want"] and all(r.get(k) == v for k, v in t["want"].items())]
    t["teacher_pass"] = len(ok); t["keep_probes"] = []
    if ok:
        got = [K.probe_results(f, c["probe_scripts"])[0] for f in ok]
        t["keep_probes"] = sorted(k for k, v in c["probes"].items() if sum(r.get(k) == v for r in got) * 2 > len(got)); t["reference"] = ok[0]
    t["good"] = ok != [] and len(ok) >= 2 and t["informative"] and len(t["keep_probes"]) >= .6 * len(c["probes"])
    return t

def round_(llm, pool, cbs, avoid, n=2, per=7):
    gen = llm.batch([P.tasks(c["files"], per, avoid.get(c["id"], [])) for c in cbs], n=n, temp=0.9, mt=7000); T = []
    for c, g in zip(cbs, gen):
        for o in g["out"]:
            for m in BLOCK.finditer(o):
                pre, fns = K.split_functions(m.group(2), "probe", "probe_")
                if pre is not None and len(fns) >= 4: T.append(dict(cb=c["id"], request=m.group(1).strip(), tests=pre + "\n\n" + "\n\n".join(fns)))
    by = {c["id"]: c for c in cbs}
    gen = llm.batch([P.solve(by[t["cb"]]["files"], t["request"], "defs") for t in T], n=NS, temp=0.7, mt=3000)
    return list(pool.map(lambda x: judge(by[x[0]["cb"]], *x), zip(T, gen)))
