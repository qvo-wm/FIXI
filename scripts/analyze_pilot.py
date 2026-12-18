"""Go/no-go report from merged pilot results. python analyze_pilot.py data/raw/P_main.json data/raw/variants_P.json"""
import sys, os, json, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from fixi_lib.stats import *
R = json.load(open(sys.argv[1])); V = json.load(open(sys.argv[2])); print(report(R)); C = cube(R)
g = np.array(split_gain(C)); print("per-codebase gain of best rewrite (points):", np.round(100 * np.sort(g)).astype(int).tolist())
# same statistic when attempts are shuffled between versions: what selection luck alone gives
r = np.random.default_rng(1); null = []
for _ in range(40):
    cells = collections.defaultdict(list)
    for x in R:
        if x["variant"] not in CONTROLS: cells[x["cb"], x["tid"]].append(x)
    S = []
    for xs in cells.values():
        f = np.concatenate([x["res"] for x in xs]); r.shuffle(f); i = 0
        for x in xs: S.append({**x, "res": list(f[i:i + len(x["res"])])}); i += len(x["res"])
    null.append(np.mean(split_gain(cube(S), 40)))
print(f"same statistic with no real differences: mean {100*np.mean(null):+.1f}, 95th percentile {100*np.percentile(null, 95):+.1f} points")
n = lambda f: sum(len([l for l in s.splitlines() if l.strip()]) for s in f.values())
for v in sorted({v for m in V.values() for v in m} - {"orig"}): print(f"  {v:12s} median length vs original {np.median([n(m[v]) / n(m['orig']) for m in V.values() if v in m]):.2f}x")
