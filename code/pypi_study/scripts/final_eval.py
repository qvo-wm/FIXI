"""Final classifier comparison. python final_eval.py clf_F.json HID_DIR CLF_DIR lmcc.json   Scored on new codebases only (fold >= 0).
Fixed in advance: main method = solver hidden-state probe averaged over all layers; main metric = rank correlation within each fold, averaged."""
import sys, json, glob, re, ast, collections, warnings, os; warnings.filterwarnings("ignore"); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.stats import spearmanr, rankdata
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from fixi_lib.probe import oof_ridge
from joblib import Parallel, delayed
D = json.load(open(sys.argv[1]))
if len(sys.argv) > 5:
    X_ = json.load(open(sys.argv[5]))
    for d in D: d["teacher"], d["res"] = X_[d["tid"]]
y = np.array([d["y"] for d in D]); fo = np.array([d["fold"] for d in D]); cb = np.array([d["cb"] for d in D]); ti = {d["tid"]: i for i, d in enumerate(D)}; te = fo >= 0; K = range(5)
blocks = {c: re.findall(r"```python\n(.*?)\n```", d["code"], re.S) for d in D for c in [d["cb"]]}
def cf(s):
    W = list(ast.walk(ast.parse(s))); fn = sum(isinstance(n, ast.FunctionDef) for n in W); br = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension, ast.Assert)) + (len(n.values) - 1 if isinstance(n, ast.BoolOp) else 0) for n in W)
    return np.array([len(s), s.count("\n") + 1, fn, br + fn, sum(isinstance(n, ast.ClassDef) for n in W)], float)
cfs = {c: np.log1p(sum(cf(b) for b in bs)) for c, bs in blocks.items()}; C = np.array([cfs[c] for c in cb]); lm = json.load(open(sys.argv[4])); LM = np.log1p(np.array([[lm.get(c, np.nan)] for c in cb], float)); LM = np.where(np.isnan(LM), np.nanmedian(LM), LM)
Q = np.array([[np.log(len(d["request"])), d["request"].count("`"), len(re.findall(r"rais|error", d["request"], re.I)), d["request"].count("\n"), len(re.findall(r"\bnew\b", d["request"]))] for d in D], float)
R = lambda F, sub=None: oof_ridge(F, y, fo, cb, sub)
RL = lambda h, sub=None: np.mean(Parallel(n_jobs=7)(delayed(oof_ridge)(h[:, l], y, fo, cb, sub) for l in range(h.shape[1])), 0)
P = collections.OrderedDict(); P["always guess the average"] = np.array([y[fo != k].mean() for k in fo])
P["code length"] = R(C[:, :1]); P["cyclomatic complexity"] = R(C[:, 3:4]); P["LM-CC (proposal's metric)"] = R(LM); P["all code measures + LM-CC"] = R(np.c_[C, LM]); P["request length and wording"] = R(Q)
o = np.full(len(y), np.nan); r_ = np.array([d["request"] for d in D]); F = np.c_[C, LM, Q]; o2 = o.copy()
for k in K:
    v = TfidfVectorizer(min_df=3, sublinear_tf=True, max_features=3000).fit(r_[fo != k]); Z = v.transform(r_).toarray(); f = np.where(fo == k, 0, 1); o[fo == k] = oof_ridge(Z, y, np.where(fo == k, 0, -1), cb)[fo == k]
    o2[fo == k] = RandomForestRegressor(400, min_samples_leaf=8, max_features=.4, random_state=0, n_jobs=4).fit(F[fo != k], y[fo != k]).predict(F[fo == k])
P["request words (tf-idf)"] = o; P["all simple features (forest)"] = o2.clip(.01, .99)
H = {}
def hid(nm, fld):
    S = [np.load(f) for f in glob.glob(f"{sys.argv[2]}/**/hid_F_{nm}_{fld}.s*.npz", recursive=True)]; seen = {}
    for z in S: seen.update({t: x for t, x in zip(z["tid"], z["last"])})
    if len(seen) < len(D): print("missing", nm, fld, len(seen), "/", len(D)); return None
    return np.array([seen[d["tid"]] for d in D]), list(S[0]["layers"])
for nm, fld, lab in (("solver7b", "p_code", "PROBE solver state, code only"), ("solver7b", "p_req", "PROBE solver state, request only"), ("small1b", "prompt", "PROBE 1.5B model's state, code + request"), ("solver7b", "prompt", "PROBE solver state, code + request [main]")):
    h = hid(nm, fld)
    if h: H[lab] = h; P[lab] = RL(h[0])
for md, nm in (("code", "FINE-TUNED 1.5B, code only"), ("req", "FINE-TUNED 1.5B, request only"), ("both", "FINE-TUNED 1.5B, code + request")):
    got = {}
    for f in glob.glob(f"{sys.argv[3]}/**/clf_F_{md}_f*.json", recursive=True): got.update(json.load(open(f))["pred"])
    if len(got) == te.sum(): P[nm] = np.array([got.get(d["tid"], np.nan) for d in D])
    elif got: print("incomplete", nm, len(got), "/", te.sum())
m1, m2 = "PROBE solver state, code + request [main]", "FINE-TUNED 1.5B, code + request"
if m1 in P and m2 in P: P["average of probe and fine-tuned"] = (P[m1] + P[m2]) / 2
P["(reference) teacher success rate"] = R(np.array([[d["teacher"]] for d in D], float))
U = [np.unique(cb[fo == k]) for k in K]; ix = {c: np.flatnonzero(cb == c) for c in np.unique(cb)}; rg = np.random.default_rng(0); Bs = [[np.concatenate([ix[c] for c in rg.choice(u, len(u))]) for u in U] for _ in range(1000)]; full = [np.flatnonzero(fo == k) for k in K]
sp = lambda a, b: 0. if a.std() < 1e-9 or b.std() < 1e-9 else np.corrcoef(rankdata(a), rankdata(b))[0, 1]
def auc(p, t): h = t >= .5; rk = rankdata(p); return (rk[h].sum() - h.sum() * (h.sum() + 1) / 2) / max(1, h.sum() * (~h).sum())
def met(p, I): return np.array([np.mean([sp(p[i], y[i]) for i in I]), np.mean([auc(p[i], y[i]) for i in I]), np.mean(np.concatenate([(p[i] - y[i]) ** 2 for i in I]))])
def wc(p): return np.mean([sp(p[ix[c]], y[ix[c]]) for u in U for c in u if len(ix[c]) >= 4 and y[ix[c]].std() > 0])
base = P["always guess the average"]; b0 = np.array([met(base, b)[2] for b in Bs]); m0 = met(base, full)[2]; BT = {}
X = np.array([d["res"] for d in D], float)[te]; s = [sp(*(lambda Z: (Z[:, :8].mean(1), Z[:, 8:].mean(1)))(rg.permuted(X, axis=1))) for _ in range(20)]; s = np.mean(s)
print(f"{te.sum()} tasks from {sum(map(len, U))} new codebases (+{(~te).sum()} pilot tasks for training only); mean pass rate {y[te].mean():.3f}; best possible rank corr given label noise about {(2*s/(1+s))**.5:.2f}\n")
print(f"{'':44s}{'rank corr [95% CI]':24s}{'AUC':6s}{'error cut [95% CI]':26s}within-codebase")
for k, p in P.items():
    a = met(p, full); b = np.array([met(p, i) for i in Bs]); BT[k] = b[:, 0]; c = 100 * (1 - b[:, 2] / b0); q = np.percentile
    print(f"{k:44s}{a[0]:+.2f} [{q(b[:,0],2.5):+.2f}, {q(b[:,0],97.5):+.2f}]    {a[1]:.2f}  {100*(1-a[2]/m0):+5.1f}% [{q(c,2.5):+5.1f}, {q(c,97.5):+5.1f}]   {wc(p):+.2f}")
# whole-codebase difficulty: predicted vs actual mean pass rate per codebase (>= 5 tasks), correlated within fold
def cbl(p, us): return np.mean([sp(np.array([p[ix[c]].mean() for c in u]), np.array([y[ix[c]].mean() for c in u])) for u in us])
U5 = [np.array([c for c in u if len(ix[c]) >= 5]) for u in U]; rb = np.random.default_rng(1); BU = [[rb.choice(u, len(u)) for u in U5] for _ in range(1000)]
print(f"\nwhole-codebase difficulty ({sum(map(len, U5))} codebases with 5+ tasks): rank corr of predicted and actual mean pass rate")
for k in P:
    if k != "always guess the average": b = [cbl(P[k], u) for u in BU]; print(f"  {k:44s}{cbl(P[k], U5):+.2f} [{np.percentile(b,2.5):+.2f}, {np.percentile(b,97.5):+.2f}]")
if m1 in P:
    print()
    for k in ("LM-CC (proposal's metric)", "all simple features (forest)", "PROBE solver state, request only", "PROBE solver state, code only", "PROBE 1.5B model's state, code + request", m2, "(reference) teacher success rate"):
        if k in P: d = BT[m1] - BT[k]; print(f"main minus {k:44s}{met(P[m1], full)[0]-met(P[k], full)[0]:+.2f} [{np.percentile(d,2.5):+.2f}, {np.percentile(d,97.5):+.2f}]")
    h, L = H[m1]; print("\nby layer (exploratory):", {int(l): round(float(met(R(h[:, i]), full)[0]), 2) for i, l in enumerate(L)})
    AU = np.unique(cb)
    for fr in (.125, .25, .5, 1):
        z = []
        for rep in range(3 if fr < 1 else 1): keep = np.isin(cb, np.random.default_rng(rep).choice(AU, int(len(AU) * fr), replace=False)); z.append(met(RL(h, keep), full)[0])
        print(f"learning curve: ~{int(.8*len(AU)*fr)} training codebases -> rank corr {np.mean(z):+.2f}")
    p = P[m1][te]; t = y[te]; o = np.argsort(p); print("actual pass rate by predicted difficulty, hardest to easiest fifth:", [round(float(t[i].mean()), 2) for i in np.array_split(o, 5)])
