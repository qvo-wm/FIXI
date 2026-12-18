import numpy as np
from sklearn.model_selection import GroupKFold
AL = np.logspace(0, 6, 13) / 1e4
def fit(A, t):
    mu = A.mean(0); U, s, Vt = np.linalg.svd(A - mu, full_matrices=False); z = U.T @ (t - t.mean()); return lambda X, l: ((X - mu) @ Vt.T) @ (s * z / (s**2 + l)) + t.mean()
def oof_ridge(F, y, fold, cb, sub=None):
    """Grouped out-of-fold ridge; strength chosen inside training codebases. sub: optional mask limiting training rows."""
    F = np.asarray(F, np.float32); o = np.full(len(y), np.nan)
    for k in sorted(set(fold) - {-1}):
        tr = (fold != k) & (sub if sub is not None else True); a = F[tr]; mu, sd = a.mean(0), a.std(0) + 1e-3; n = a.shape[1]**.5; A = (a - mu) / sd / n; t, g = y[tr], cb[tr]; E = np.zeros(len(AL))
        for i, j in GroupKFold(4).split(A, t, g): f = fit(A[i], t[i]); E += [((f(A[j], l) - t[j])**2).sum() for l in AL]
        o[fold == k] = fit(A, t)((F[fold == k] - mu) / sd / n, AL[E.argmin()])
    return o.clip(.01, .99)
