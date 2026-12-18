"""Paired comparison of package versions. Rules fixed before any step-4 result existed:
 - main number: mean over tasks of (pass rate on VERSION - pass rate on orig), in points
 - 95% interval: bootstrap over packages (10,000 draws); only tasks with at least 6 finished attempts on both versions count
 - step 4 passes only if messy - orig <= -5 and the interval excludes 0
python compare.py TASKS.json RUNS.jsonl..."""
import sys, json, collections, numpy as np
C = json.load(open(sys.argv[1])); P = {f["id"]: c["project"] for c in C for f in c["feats"]}; R = {}
for p in sys.argv[2:]:
    for l in open(p):
        if l.endswith("\n"): r = json.loads(l); R[(r["task"], r["ver"], r["k"])] = r
T = collections.defaultdict(lambda: collections.defaultdict(list))
for (t, v, k), r in R.items(): T[t][v].append(r)
vers = sorted({v for t in T.values() for v in t}, key=lambda v: (v != "orig", v)); need = 6; rng = np.random.default_rng(0)
print(len(R), "runs;", " ".join(f"{v}: {sum(r['ok'] for t in T.values() for r in t[v])}/{sum(len(t[v]) for t in T.values())}" for v in vers))
def boot(d):                                      # d: {task: value}
    g = collections.defaultdict(list)
    for t, x in d.items(): g[P[t]].append(x)
    s = np.array([(sum(x), len(x)) for x in g.values()], float); i = rng.integers(0, len(s), (10000, len(s))); b = s[i].sum(1); b = b[:, 0] / b[:, 1]; return np.mean(list(d.values())), *np.percentile(b, [2.5, 97.5])
for v in vers[1:]:
    K = [t for t in T if len(T[t]["orig"]) >= need and len(T[t][v]) >= need]; m = lambda t, v, f: np.mean([f(r) for r in T[t][v]])
    print(f"\n== {v} minus orig: {len(K)} tasks, {len({P[t] for t in K})} packages")
    for nm, f, sc, u in (("PASS RATE (main)", lambda r: r["ok"], 100, "points"), ("hidden-test share", lambda r: r["hid"][0] / r["hid"][1], 100, "points"), ("broke visible tests", lambda r: r["vis"][0] < r["vis"][1], 100, "points"), ("steps", lambda r: r["turns"], 1, ""), ("output tokens", lambda r: r["ct"], 1, ""), ("input tokens", lambda r: r["pt"], 1, ""), ("files opened", lambda r: len(set(r["read"])), 1, ""), ("step of first edit", lambda r: r["first_edit"] or r["turns"], 1, ""), ("ran out of steps/context", lambda r: r["end"] in ("turns", "context"), 100, "points")):
        a, lo, hi = boot({t: sc * (m(t, v, f) - m(t, "orig", f)) for t in K}); print(f"  {nm:26s} orig {sc*np.mean([m(t,'orig',f) for t in K]):9.1f}  {v} {sc*np.mean([m(t,v,f) for t in K]):9.1f}  diff {a:+8.1f} [{lo:+.1f}, {hi:+.1f}] {u}")
    d = {t: 100 * (m(t, v, lambda r: r["ok"]) - m(t, "orig", lambda r: r["ok"])) for t in K}; g = collections.defaultdict(list); [g[P[t]].append(x) for t, x in d.items()]
    print("  per package:", " ".join(f"{k}:{np.mean(x):+.0f}" for k, x in sorted(g.items(), key=lambda z: np.mean(z[1]))))
    a, lo, hi = boot(d)
    if v == "messy": print("  DECISION:", "PASS - structure matters" if a <= -5 and hi < 0 else "NO-GO - bar not met")
