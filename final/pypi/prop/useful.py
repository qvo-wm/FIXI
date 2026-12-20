"""RQ2/RQ3: a frozen solver model attempts every usefulness task on every version of each test codebase (N samples, temperature 0.7, whole-file replies).
python prop/useful.py MODEL SET REWRITES.json OUT [N]      MODEL is the name the local server gives the solver"""
import sys, os, re, json, time, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import prompts as P, check as K
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")
from fixi_lib.edits import APPLY, EditError
PRED = """Here is a small Python codebase.

{code}

What does `{name}()` return when this code runs?

```python
{probe}
```

Reply with the exact return value as a single Python literal in one Python code block, and nothing else."""
BUG = """Here is a small Python codebase.

{code}

Bug report: after running

```python
{probe}
```

`{name}()` returns {got}, but it should return {want} (values are shown as type:value). Find and fix the bug. Keep all other behaviour unchanged. {fmt}"""
def literal(text):
    m = re.findall(r"```[a-zA-Z]*\s*\n(.*?)\n\s*```", text, re.S); s = (m[-1] if m else text).strip()
    try: compile(s, "x", "eval"); return s
    except (SyntaxError, ValueError): return None
def jobs(T, C, V, sid):
    for c, vs in V.items():
        for v, f in vs.items():
            for t in (t for t in T["feature"] if t["cb"] == c): yield ("feature", c, v, t["tid"]), P.solve(f, t["request"], "whole"), (f, t)
            for k, t in enumerate(T["predict"][c]): yield ("predict", c, v, k), PRED.format(code=P.show(f), name=t["name"], probe=t["probe"]), (f, t)
            for k, t in enumerate(T["bugfix"][c].get(v, [])): yield ("bugfix", c, v, k), BUG.format(code=P.show(t["files"]), probe=t["probe"], name=t["name"], got=t["got"], want=t["want"], fmt=P.fmt("whole", t["files"])), (t["files"], t)
def grade(kind, c, x, out, fin):
    f, t = x
    if kind == "predict":
        s = literal(out); return "pass" if s and K.meets(f, f"def probe_1():\n    return ({s})\n", {"probe_1": t["want"]}) else "wrong"
    try: e = APPLY["whole"](f, out)
    except EditError: return "len" if fin == "length" else "format"
    if kind == "feature":
        if not K.meets(e, t["tests"], t["want"]): return "tests"
        return "pass" if K.regress(e, c["probe_scripts"], c["probes"], set(t["keep_probes"]))[0] == 1 else "regress"
    return "pass" if K.regress(e, c["probe_scripts"], c["probes"])[0] == 1 else "wrong"
def attempt(llm, C, T, V, N=4):
    """The served solver attempts every task on every version, N samples each -> [{"kind", "cb", "version", "task", "res": [outcome per sample]}]"""
    J = list(jobs(T, C, V, 0)); G = llm.batch([p for _, p, _ in J], n=N, temp=0.7, mt=6000)
    with ThreadPoolExecutor(12) as ex: return list(ex.map(lambda z: dict(zip(("kind", "cb", "version", "task"), z[0][0]), res=[grade(z[0][0][0], C[z[0][0][1]], z[0][2], o, fi) for o, fi in zip(z[1]["out"], z[1]["fin"])]), zip(J, G)))
if __name__ == "__main__":
    from fixi_lib.llm import LLM
    model, tag, vf, out = sys.argv[1:5]; N = int(sys.argv[5]) if len(sys.argv) > 5 else 4; D = f"{FIXI}/data/prop"; sh, ns = (int(x) for x in os.environ.get("SHARD", "0/1").split("/"))
    C = {c["id"]: c for c in json.load(open(f"{D}/{tag}.json"))}; T = json.load(open(f"{D}/tasks_{tag}.json")); V = json.load(open(vf)); V = {c: V[c] for c in sorted(V)[sh::ns]}
    J = list(jobs(T, C, V, sh)); t0 = time.time(); print(len(J), "prompts x", N, flush=True)
    G = LLM(model, f"{D}/cache_{model}.jsonl", conc=96).batch([p for _, p, _ in J], n=N, temp=0.7, mt=6000)
    R = list(ThreadPoolExecutor(12).map(lambda z: dict(zip(("kind", "cb", "version", "task"), z[0][0]), res=[grade(z[0][0][0], C[z[0][0][1]], z[0][2], o, fi) for o, fi in zip(z[1]["out"], z[1]["fin"])]), zip(J, G)))
    json.dump(R, open(f"{FIXI}/results/{out}.s{sh}.json", "w")); print("graded", round(time.time() - t0), "s")
    for k in ("feature", "predict", "bugfix"):
        for v in sorted({r["version"] for r in R}):
            q = [x for r in R if r["kind"] == k and r["version"] == v for x in r["res"]]; print(f"{k:8s} {v:14s} pass {sum(x == 'pass' for x in q) / max(1, len(q)):.3f} n={len(q)}")
