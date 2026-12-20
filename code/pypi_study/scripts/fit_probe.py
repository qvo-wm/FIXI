"""Fit the final difficulty predictor (one ridge per layer, averaged) on all labelled data. Cross-validated accuracy is in results/classifier_report.txt."""
import sys, os, json, glob; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np; from sklearn.model_selection import GroupKFold; from fixi_lib.probe import AL, fit; from fixi_lib.llm import FIXI
D = json.load(open(FIXI + "/data/clf_F.json")); y = np.array([d["y"] for d in D]); cb = np.array([d["cb"] for d in D]); S = {}
for f in glob.glob(os.path.expanduser("~/fixi_xfer/hid_F_solver7b_prompt.s*.npz")): z = np.load(f); S.update(zip(z["tid"], z["last"])); layers = z["layers"]
H = np.array([S[d["tid"]] for d in D], np.float32); n = H.shape[2]**.5; W, b = [], []
for l in range(len(layers)):
    F = H[:, l]; mu, sd = F.mean(0), F.std(0) + 1e-3; A = (F - mu) / sd / n; E = np.zeros(len(AL))
    for i, j in GroupKFold(4).split(A, y, cb): f = fit(A[i], y[i]); E += [((f(A[j], a) - y[j])**2).sum() for a in AL]
    g = fit(A, y); a = AL[E.argmin()]; c = g(np.zeros((1, A.shape[1])), a)[0]; U, s, Vt = np.linalg.svd(A - A.mean(0), full_matrices=False); w = Vt.T @ (s * (U.T @ (y - y.mean())) / (s**2 + a)) / sd / n; W.append(w); b.append(c - mu @ w)
W, b = np.array(W), np.array(b); p = (np.einsum("nld,ld->nl", H, W) + b).clip(.01, .99).mean(1)
np.savez_compressed(FIXI + "/results/difficulty_probe.npz", W=W.astype(np.float32), b=b, layers=layers, train_pred=np.sort(p)); json.dump({"tid": D[0]["tid"], "pred": float(p[0]), "tid2": D[99]["tid"], "pred2": float(p[99])}, open(FIXI + "/results/probe_check.json", "w")); print("fitted on", len(D), "tasks; check", D[0]["tid"], round(float(p[0]), 4), D[99]["tid"], round(float(p[99]), 4))
