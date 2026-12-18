"""Linear probe on hidden states, grouped out-of-fold; ridge strength picked inside the training folds by codebase. python probe_eval.py DATA.json HID.npz"""
import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore")
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
D = json.load(open(sys.argv[1])); y = np.array([d["y"] for d in D]); fo = np.array([d["fold"] for d in D]); cb = np.array([d["cb"] for d in D])
def ridge(F, al=np.logspace(0, 6, 13)):
    o = np.zeros(len(y)); pick = []
    for k in set(fo):
        a, g, t = F[fo != k], cb[fo != k], y[fo != k]; mu, sd = a.mean(0), a.std(0) + 1e-3; A = (a - mu) / sd / a.shape[1]**.5; E = np.zeros(len(al))
        for i, j in GroupKFold(4).split(A, t, g):
            U, s, Vt = np.linalg.svd(A[i] - A[i].mean(0), full_matrices=False); z = U.T @ (t[i] - t[i].mean()); X = (A[j] - A[i].mean(0)) @ Vt.T
            for n, l in enumerate(al / 1e4): E[n] += ((X @ (s * z / (s**2 + l)) + t[i].mean() - t[j])**2).sum()
        l = al[E.argmin()] / 1e4; pick.append(E.argmin()); U, s, Vt = np.linalg.svd(A - A.mean(0), full_matrices=False); B = (F[fo == k] - mu) / sd / a.shape[1]**.5 - A.mean(0)
        o[fo == k] = B @ Vt.T @ (s * (U.T @ (t - t.mean())) / (s**2 + l)) + t.mean()
    return o.clip(.01, .99)
def wr(p): return np.mean([spearmanr(p[cb == c], y[cb == c])[0] for c in set(cb) if (cb == c).sum() >= 4 and y[cb == c].std() > 0 and p[cb == c].std() > 0])
c0 = np.array([y[fo != k].mean() for k in fo]); r = np.random.default_rng(0); U = np.unique(cb); B = [np.concatenate([np.flatnonzero(cb == c) for c in r.choice(U, len(U))]) for _ in range(500)]
def line(nm, p): b = [spearmanr(p[i], y[i])[0] for i in B]; print(f"{nm:26s} rank corr {spearmanr(p, y)[0]:+.2f} [{np.percentile(b, 2.5):+.2f}, {np.percentile(b, 97.5):+.2f}]  error cut {100*(1-((p-y)**2).mean()/((c0-y)**2).mean()):+.1f}%  within-codebase {wr(p):+.2f}")
for f in sys.argv[2:]:
    Z = np.load(f); assert list(Z["tid"]) == [d["tid"] for d in D]; print(f.split("/")[-1]); S = {}
    for kind in ("last", "mean"):
        S[kind] = [ridge(Z[kind][:, l].astype(np.float32)) for l in range(len(Z["layers"]))]
        for l, p in zip(Z["layers"], S[kind]): line(f"{kind} token, layer {l}", p)
        line(f"{kind} token, all layers avg", np.mean(S[kind], 0))
    line("prompt entropy", ridge(Z["ent"], np.logspace(-2, 4, 13)))
