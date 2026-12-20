"""Compare out-of-fold predictions. python eval_clf.py DATA.json RESULT_GLOB_DIR TAG [extra_features.json]"""
import sys, json, glob, re, ast, collections, warnings; warnings.filterwarnings("ignore")
import numpy as np
from scipy.stats import spearmanr, rankdata
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
D = json.load(open(sys.argv[1])); tag = sys.argv[3]; X = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
y = np.array([d["y"] for d in D]); fo = np.array([d["fold"] for d in D]); cb = np.array([d["cb"] for d in D]); tid = [d["tid"] for d in D]
src = lambda d: "\n\n".join(re.findall(r"```python\n(.*?)\n```", d["code"], re.S))
def codef(s):
    t = ast.parse(s) if s else ast.parse(""); W = list(ast.walk(t)); fn = [n for n in W if isinstance(n, ast.FunctionDef)]
    br = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension, ast.Assert)) + (len(n.values) - 1 if isinstance(n, ast.BoolOp) else 0) for n in W)
    return [len(s), s.count("\n") + 1, len(fn), br + len(fn), (br + len(fn)) / max(1, len(fn)), sum(isinstance(n, ast.ClassDef) for n in W)]
def safe(d):
    f = [codef(b) for b in re.findall(r"```python\n(.*?)\n```", d["code"], re.S)]; f = np.array(f or [[0]*6]); return np.r_[f[:, :4].sum(0), f[:, 4].max(), f[:, 5].sum()]
C = np.log1p(np.array([safe(d) for d in D], float)); Q = np.array([[np.log(len(d["request"])), d["request"].count("`"), len(re.findall(r"rais|error", d["request"], re.I)), d["request"].count("\n"), len(re.findall(r"\bnew\b", d["request"]))] for d in D], float)
def oof(F, mk=lambda: make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 4, 12)))):
    o = np.zeros(len(y))
    for k in set(fo): m = mk().fit(F[fo != k], y[fo != k]); o[fo == k] = m.predict(F[fo == k])
    return o.clip(.01, .99)
def tfidf():
    o = np.zeros(len(y)); r = np.array([d["request"] for d in D])
    for k in set(fo): v = TfidfVectorizer(min_df=3, sublinear_tf=True).fit(r[fo != k]); o[fo == k] = RidgeCV(np.logspace(-1, 3, 9)).fit(v.transform(r[fo != k]), y[fo != k]).predict(v.transform(r[fo == k]))
    return o.clip(.01, .99)
P = {"constant (training mean)": np.array([y[fo != k].mean() for k in fo]), "code length": oof(C[:, :1]), "cyclomatic complexity": oof(C[:, 3:4])}
for k, v in X.items(): P[k] = oof(np.array([[v[c]] for c in cb], float))
P.update({"all code features": oof(C), "request length": oof(Q[:, :1]), "request features": oof(Q), "request words (tf-idf)": tfidf(), "code + request features (forest)": oof(np.c_[C, Q], lambda: RandomForestRegressor(400, min_samples_leaf=5, random_state=0, n_jobs=2))})
for mode, nm in (("req", "MODEL request only"), ("code", "MODEL code only"), ("both", "MODEL code + request")):
    runs = collections.defaultdict(list)
    for f in glob.glob(f"{sys.argv[2]}/**/clf_{tag}_{mode}_f*.json", recursive=True):
        r = json.load(open(f)); 
        for t, p in r["pred"].items(): runs[t].append(p)
    if all(t in runs for t in tid): P[nm] = np.array([np.mean(runs[t]) for t in tid])
    elif runs: print(nm, "incomplete", len(runs), "/", len(tid))
P["(reference) teacher success rate"] = oof(np.array([[d["teacher"]] for d in D], float))
def wr(p, I):
    """Mean within-codebase rank correlation."""
    z = []
    for c in I:
        m = cb == c
        if m.sum() >= 4 and y[m].std() > 0: z.append(spearmanr(p[m], y[m])[0] if p[m].std() > 1e-9 else 0)
    return np.mean(z)
U = np.unique(cb); r = np.random.default_rng(0); ix = {c: np.flatnonzero(cb == c) for c in U}; B = [np.concatenate([ix[c] for c in r.choice(U, len(U))]) for _ in range(1000)]
def mets(p, i=slice(None)):
    q, t = np.clip(p[i], .01, .99), y[i]; h = t >= .5; rk = rankdata(q); auc = (rk[h].sum() - h.sum() * (h.sum() + 1) / 2) / max(1, h.sum() * (~h).sum())
    return spearmanr(q, t)[0] if q.std() > 1e-9 else 0., auc, ((q - t) ** 2).mean()
base = P["constant (training mean)"]; print(f"{len(y)} tasks, {len(U)} codebases, mean pass rate {y.mean():.3f}, sd {y.std():.3f}")
print(f"{'':36s} rank corr [95% CI]      AUC    error cut vs constant [95% CI]   within-codebase")
for k, p in P.items():
    a = mets(p); b = [mets(p, i) for i in B]; b0 = [mets(base, i)[2] for i in B]; cut = [100 * (1 - u[2] / v) for u, v in zip(b, b0)]; lo, hi = np.percentile([u[0] for u in b], [2.5, 97.5])
    print(f"{k:36s} {a[0]:+.2f} [{lo:+.2f}, {hi:+.2f}]   {a[1]:.2f}   {100*(1-a[2]/mets(base)[2]):+5.1f}% [{np.percentile(cut,2.5):+.1f}, {np.percentile(cut,97.5):+.1f}]   {wr(p, U):+.2f}")
if "MODEL code + request" in P:
    for o in ("MODEL request only", "code + request features (forest)"):
        if o in P: d = [mets(P["MODEL code + request"], i)[0] - mets(P[o], i)[0] for i in B]; print(f"rank corr, code+request model minus {o}: {mets(P['MODEL code + request'])[0]-mets(P[o])[0]:+.2f} [{np.percentile(d,2.5):+.2f}, {np.percentile(d,97.5):+.2f}]")
