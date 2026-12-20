"""What the rewriting dataset would look like. Written before any score was seen.  python prop/trial_report.py SCORES.json REWRITES.json [N_TRAIN]
Noise threshold for pairs: the 90th percentile of the score change from removing blank lines only, which cannot change difficulty for a reader."""
import sys, json, itertools, numpy as np
S = json.load(open(sys.argv[1])); V = json.load(open(sys.argv[2])); ST = ["names", "control", "decompose", "combined"]; n = len(V)
rel = lambda c, k, f="lmcc": 100 * (S[c][k][f] / S[c]["orig"][f] - 1)
med = lambda x: f"{np.median(x):+6.1f}%" if len(x) else "   -  "
print(f"{n} codebases; original LM-CC median {np.median([S[c]['orig']['lmcc'] for c in S]):.0f}")
print(f"{'version':14s} {'have':>5s} {'lower LM-CC':>12s} {'LM-CC change':>13s} {'length change':>14s} {'LM-CC per token':>16s}")
for k in ST + ["c_blanklines", "c_nocomments", "c_nodocs"]:
    C = [c for c in S if k in S[c]]; d = [rel(c, k) for c in C]; per = [100 * ((1 + rel(c, k) / 100) / (1 + rel(c, k, "toks") / 100) - 1) for c in C]
    print(f"{k:14s} {len(C):5d} {sum(x < 0 for x in d):9d}/{len(C):<3d}{med(d):>12s} {med([rel(c, k, 'toks') for c in C]):>14s} {med(per):>16s}")
thr = np.percentile([abs(rel(c, "c_blanklines")) for c in S if "c_blanklines" in S[c]], 90); print(f"noise threshold: {thr:.1f}% of the original score")
R = [(c, k) for c in S for k in ST if k in S[c]]; a = np.array([rel(c, k) for c, k in R]); b = np.array([rel(c, k, "toks") for c, k in R]); rk = lambda x: np.argsort(np.argsort(x))
print(f"rank correlation between length change and score change, all rewrites: {np.corrcoef(rk(a), rk(b))[0, 1]:.2f}")
sft = [(c, k) for c, k in R if rel(c, k) < 0]; sftt = [(c, k) for c, k in R if rel(c, k) < -thr]
pairs = [(c, x, y) for c in S for x, y in itertools.combinations([k for k in ["orig"] + ST if k in S[c]], 2) if abs(rel(c, x) - rel(c, y)) > thr]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 300
for nm, L in (("valid rewrites", R), ("SFT examples (score lower than original)", sft), ("SFT examples beyond noise", sftt), ("DPO pairs beyond noise", pairs)): print(f"{nm:42s} {len(L):4d} from {len({x[0] for x in L})} codebases -> about {len(L) * N // n} from {N}")
json.dump(dict(thr=thr), open(sys.argv[1].replace("scores_", "thr_"), "w"))
