"""Go/no-go statistics. Data: list of dict(cb, variant, tid, res=[...]). Codebase is the independent unit."""
import numpy as np, collections
CONTROLS = {"tangled", "stripped", "format"}

def cube(R):
    """{cb: (variants, tids, pass-rate matrix V x T)} using only tasks run on every variant."""
    d = collections.defaultdict(dict)
    for r in R: d[r["cb"]][(r["variant"], r["tid"])] = (np.mean([x == "pass" for x in r["res"]]) if r["res"] else np.nan, len(r["res"]))
    out = {}
    for cb, m in d.items():
        vs = sorted({v for v, _ in m}); ts = [t for t in sorted({t for _, t in m}) if all(m.get((v, t), (np.nan, 0))[0] == m.get((v, t), (np.nan, 0))[0] for v in vs)]
        if "orig" in vs and len(ts) >= 2: out[cb] = (vs, ts, np.array([[m[v, t][0] for t in ts] for v in vs]))
    return out

def boot(x, B=4000, seed=0):
    x = np.asarray(x, float); r = np.random.default_rng(seed); b = x[r.integers(0, len(x), (B, len(x)))].mean(1)
    return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)

def paired(C, v):
    return [m[vs.index(v)].mean() - m[vs.index("orig")].mean() for vs, ts, m in C.values() if v in vs]

def split_gain(C, splits=200, seed=0, pool=None):
    """Pick the best version on half the tasks (original included), score it on the other half, minus original."""
    r = np.random.default_rng(seed); g = []
    for vs, ts, m in C.values():
        idx = [i for i, v in enumerate(vs) if v == "orig" or (v not in CONTROLS if pool is None else v in pool)]
        M = m[idx]; o = [vs[i] for i in idx].index("orig"); n = len(ts); z = []
        for _ in range(splits):
            p = r.permutation(n); A, B = p[: n // 2], p[n // 2:]; s = M[:, A].mean(1)
            s = s + np.where(np.arange(len(s)) == o, 1e-9, 0); z.append(M[s.argmax(), B].mean() - M[o, B].mean())
        g.append(np.mean(z))
    return g

def between_var(C, R, perms=300, seed=0):
    """Is the spread between versions of one codebase larger than sampling noise? Permutes attempts across versions within each task.
    Needs equal attempts per cell inside a codebase. Returns observed variance, mean null variance, p."""
    r = np.random.default_rng(seed); d = {(x["cb"], x["variant"], x["tid"]): [y == "pass" for y in x["res"]] for x in R}
    X = []
    for cb, (vs, ts, _) in C.items():
        vv = [v for v in vs if v not in CONTROLS]
        if len(vv) > 1: X.append(np.array([[d[cb, v, t] for t in ts] for v in vv], float))     # V x T x N
    st = lambda XS: np.mean([x.mean((1, 2)).var(ddof=1) for x in XS])
    def shuf(x):
        V, T, N = x.shape; return r.permuted(x.transpose(1, 0, 2).reshape(T, V * N), axis=1).reshape(T, V, N).transpose(1, 0, 2)
    obs = st(X); null = np.array([st([shuf(x) for x in X]) for _ in range(perms)])
    return obs, float(null.mean()), (1 + int((null >= obs).sum())) / (1 + perms)

def report(R):
    C = cube(R); L = [f"codebases {len(C)}, tasks {sum(len(c[1]) for c in C.values())}, attempts {sum(len(r['res']) for r in R)}"]
    f = lambda t: f"{100*t[0]:+.1f} [{100*t[1]:+.1f}, {100*t[2]:+.1f}]"
    L.append("original pass rate %.1f%%" % (100 * np.mean([m[vs.index('orig')].mean() for vs, _, m in C.values()])))
    for v in sorted({v for vs, _, _ in C.values() for v in vs} - {"orig"}): p = paired(C, v); L.append(f"  {v:12s} vs original: {f(boot(p))} points, {len(p)} codebases")
    L.append(f"best rewrite, chosen on half the tasks, scored on the rest: {f(boot(split_gain(C)))} points")
    o, n, p = between_var(C, R); L.append(f"spread between versions: sd {100*o**.5:.1f} points observed vs {100*n**.5:.1f} from noise alone, p={p:.3f}")
    return "\n".join(L)
