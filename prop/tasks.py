"""Usefulness tasks for RQ2 on the test codebases, fixed before any trained model is tested.
- feature: the 506 recorded feature-addition tasks (their checks use only the public interface, so they apply to every version)
- predict: what does a recorded probe return? at most 8 per codebase, the same items for every version
- bugfix: per version, up to 3 single-operator mutants that change 1-50% of the recorded probes; the report shows one failing probe
python prop/tasks.py SET REWRITES.json   -> data/prop/tasks_SET.json"""
import sys, os, ast, json, random, hashlib; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import check as K
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")
def seed(*a): return int(hashlib.sha256(json.dumps(a).encode()).hexdigest()[:8], 16)
def probe_source(c, key):
    i, name = key.split(":"); pre, fns = K.split_functions(c["probe_scripts"][int(i)], "probe_"); f = next((f for f in fns if f.startswith(f"def {name}(")), None)
    return None if f is None or pre is None else (pre + "\n\n" + f).strip()
def predict_items(c, n=8):
    ok = [k for k, v in c["probes"].items() if not v.startswith(("EXC:", "NoneType")) and len(v) <= 120]; random.Random(seed(c["id"], "predict")).shuffle(ok); out = []
    for k in ok:
        s = probe_source(c, k)
        if s and len(out) < n: out.append(dict(key=k, probe=s, name=k.split(":")[1], want=c["probes"][k]))
    return out
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.And: ast.Or, ast.Or: ast.And, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
def sites(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare): yield from ((n, "ops", j) for j, o in enumerate(n.ops) if type(o) in SWAP)
        elif isinstance(n, (ast.BinOp, ast.BoolOp)) and type(n.op) in SWAP: yield (n, "op", None)
        elif isinstance(n, ast.Constant) and type(n.value) is int and not isinstance(n.value, bool): yield (n, "int", None)
def mutate(src, k):
    t = ast.parse(src); n, kind, j = list(sites(t))[k]
    if kind == "ops": n.ops[j] = SWAP[type(n.ops[j])]()
    elif kind == "op": n.op = SWAP[type(n.op)]()
    else: n.value += 1
    return ast.unparse(t) + "\n"
def mutants(c, files, want, n=3, tries=24):
    cand = [(p, k) for p in sorted(files) for k in range(len(list(sites(ast.parse(files[p])))))]; random.Random(seed(c["id"], sorted(files.items()))).shuffle(cand); out = []
    for p, k in cand[:tries]:
        m = {**files, p: mutate(files[p], k)}; got, _ = K.probe_results(m, c["probe_scripts"]); bad = sorted(x for x in want if got.get(x) != want[x])
        if 0 < len(bad) <= len(want) // 2:
            show = next((x for x in bad if probe_source(c, x) and not got.get(x, "").startswith(("OPAQUE", "ABORT"))), None)
            if show: out.append(dict(files=m, probe=probe_source(c, show), name=show.split(":")[1], want=want[show], got=got.get(show, "no result")))
        if len(out) == n: break
    return out
def build_tasks(C, V, feature, n_predict=8, n_bugs=3):
    """C: {id: codebase}; V: {id: {version: files}}; feature: recorded feature tasks (kept if their codebase is in C)"""
    jobs = [(c, v, f) for c in C for v, f in V[c].items()]
    with ThreadPoolExecutor(12) as ex: M = dict(zip([(c, v) for c, v, _ in jobs], ex.map(lambda x: mutants(C[x[0]], x[2], C[x[0]]["probes"], n_bugs), jobs)))
    return dict(feature=[t for t in feature if t["cb"] in C and t.get("good", True)], predict={c: predict_items(C[c], n_predict) for c in C}, bugfix={c: {v: M[c, v] for v in V[c]} for c in C})
if __name__ == "__main__":
    tag = sys.argv[1]; D = f"{FIXI}/data/prop"; C = {c["id"]: c for c in json.load(open(f"{D}/{tag}.json"))}; V = json.load(open(sys.argv[2]))
    T = build_tasks(C, V, [t for f in ("tasks_F1", "tasks_F2") for t in json.load(open(f"{FIXI}/data/{f}.json"))]); feat = T["feature"]
    json.dump(T, open(f"{D}/tasks_{tag}.json", "w")); import collections
    print("feature", len(feat), "| predict", sum(map(len, T["predict"].values())), "| bugfix per version:", {v: sum(len(T["bugfix"][c].get(v, [])) for c in C) for v in sorted({v for c in C for v in V[c]})})
