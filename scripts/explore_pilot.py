"""Exploratory (not pre-planned): where does difficulty vary, and do versions help specific tasks?"""
import sys, os, json, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from fixi_lib.stats import cube, boot, CONTROLS
R = json.load(open(sys.argv[1])); r = np.random.default_rng(0)
d = collections.defaultdict(lambda: collections.defaultdict(dict))
for x in R: d[x["cb"]][x["tid"]][x["variant"]] = np.array([y == "pass" for y in x["res"]], float)
def gain(shuffle):
    out = []
    for cb, ts in d.items():
        z = []
        for t, vs in ts.items():
            vv = ["orig"] + [v for v in vs if v not in CONTROLS | {"orig"}]; M = np.array([vs[v] for v in vv])
            for _ in range(20):
                X = r.permutation(M.ravel()).reshape(M.shape) if shuffle else r.permuted(M, axis=1)
                a, b = X[:, :8].mean(1), X[:, 8:].mean(1); a[0] += 1e-9; z.append(b[a.argmax()] - b[0])
        out.append(np.mean(z))
    return out
f = lambda t: f"{100*t[0]:+.1f} [{100*t[1]:+.1f}, {100*t[2]:+.1f}]"
print("best version PER TASK, chosen on 8 attempts, scored on the other 8:", f(boot(gain(False))), "| shuffled:", f(boot(gain(True))))
# variance components of pass rate, sampling noise removed
tv, vv, iv, cvm = [], [], [], []
for cb, (vs, ts, m) in cube(R).items():
    keep = [i for i, v in enumerate(vs) if v not in CONTROLS]; m = m[keep]
    if len(m) < 3: continue
    noise = (m * (1 - m)).mean() / 15; V, T = m.shape; row, col, g = m.mean(1), m.mean(0), m.mean()
    inter = ((m - row[:, None] - col + g) ** 2).sum() / ((V - 1) * (T - 1)); iv.append(inter - noise); tv.append(col.var(ddof=1) - inter / V); vv.append(row.var(ddof=1) - inter / T); cvm.append(g)
s = lambda x: 100 * max(0, np.mean(x)) ** .5
print(f"true sd in points: between tasks {s(tv):.1f}, version effect shared across tasks {s(vv):.1f}, version effect on one task {s(iv):.1f}; sd of codebase means {100*np.std(cvm, ddof=1):.1f}; {len(tv)} codebases")
