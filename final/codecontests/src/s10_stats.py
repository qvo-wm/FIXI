"""Step 10: results tables. For each reader and task, compare every method with the original (paired by program):
mean accuracy, difference vs original with a 95% bootstrap CI, Wilcoxon signed-rank p-value, Holm-corrected.
Also: bon_low vs bon_high (same generator, same validity, only the LM-CC ranking differs).
Output: data/results.md and data/results.json"""
import glob
import json
import os
from collections import defaultdict

import numpy as np
from scipy.stats import spearmanr, wilcoxon

from common import DATA, read_jsonl

ORDER = ["orig", "m1_readable", "m2_lmcc", "base_fixi", "fixi_sft", "fixi_dpo", "bon_low", "bon_high"]
LABEL = {"orig": "M0 original", "m1_readable": "M1 readability prompt", "m2_lmcc": "M2 LM-CC prompt",
         "base_fixi": "base 1.5B, FIXI prompt", "fixi_sft": "M3 FIXI (SFT)", "fixi_dpo": "M4 FIXI (SFT+DPO)", "bon_low": "best-of-4, lowest LM-CC",
         "bon_high": "best-of-4, highest LM-CC"}


def boot_ci(d, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    means = rng.choice(d, size=(n, len(d)), replace=True).mean(1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def holm(ps):
    order = np.argsort(ps)
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def paired(acc, a, b):
    ids = sorted(set(acc[a]) & set(acc[b]))
    x = np.array([acc[a][i] for i in ids]); y = np.array([acc[b][i] for i in ids])
    d = x - y
    p = float(wilcoxon(x, y, zero_method="wilcox").pvalue) if np.any(d != 0) else 1.0
    lo, hi = boot_ci(d) if len(d) else (0.0, 0.0)
    return {"n": len(ids), "mean_a": float(x.mean()), "mean_b": float(y.mean()), "diff": float(d.mean()), "ci": [lo, hi], "p": p}


def main():
    versions = read_jsonl(os.path.join(DATA, "versions_test.jsonl"))
    lm = {(v["id"], v["method"]): v["lmcc"] for v in versions}
    methods = [m for m in ORDER if any(v["method"] == m for v in versions)]
    md = ["# FIXI results (test programs)\n", "## Versions\n", "| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |", "|---|---|---|---|"]
    for m in methods:
        vs = [v for v in versions if v["method"] == m]
        ls = [v["lmcc"] for v in vs if v["lmcc"] is not None]
        md.append(f"| {LABEL[m]} | {sum(v['rewritten'] for v in vs)}/{len(vs)} | {np.mean(ls):.2f} | {sum(len(v['mutants']) for v in vs)} |")
    results = {}
    for f in sorted(glob.glob(os.path.join(DATA, "reader_*.jsonl"))):
        tag = os.path.basename(f)[7:-6]
        rows = read_jsonl(f)
        for task, tname in (("op", "Output prediction"), ("bf", "Bug fixing")):
            per = defaultdict(lambda: defaultdict(list))
            for r in rows:
                if r["task"] == task:
                    per[r["method"]][r["id"]].append(r["ok"])
            acc = {m: {i: float(np.mean(v)) for i, v in per[m].items()} for m in methods}
            comps = [(m, "orig") for m in methods if m != "orig"] + [("bon_low", "bon_high")]
            comps = [c for c in comps if acc[c[0]] and acc[c[1]]]
            res = {f"{a} vs {b}": paired(acc, a, b) for a, b in comps}
            for k, padj in zip(res, holm([r["p"] for r in res.values()])):
                res[k]["p_holm"] = padj
            # does LM-CC track difficulty for this reader? (all versions pooled)
            xs = [(lm[(i, m)], a) for m in methods for i, a in acc[m].items() if lm.get((i, m)) is not None]
            rho = spearmanr([x for x, _ in xs], [y for _, y in xs]) if len(xs) > 3 else None
            results[f"{tag}/{task}"] = {"comparisons": res, "spearman_lmcc_vs_acc": None if rho is None else
                                        {"rho": float(rho.statistic), "p": float(rho.pvalue), "n": len(xs)}}
            md += [f"\n## {tname}: reader `{tag}`\n", "| Method | accuracy | vs original | 95% CI | p (Holm) | programs |", "|---|---|---|---|---|---|"]
            md.append(f"| {LABEL['orig']} | {np.mean(list(acc['orig'].values())):.3f} | | | | {len(acc['orig'])} |")
            for k, r in res.items():
                a, b = k.split(" vs ")
                name = LABEL[a] if b == "orig" else f"{LABEL[a]} vs {LABEL[b]}"
                md.append(f"| {name} | {r['mean_a']:.3f} | {r['diff']:+.3f} | [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}] | {r['p_holm']:.3f} | {r['n']} |")
            if rho is not None:
                md.append(f"\nSpearman(LM-CC of the version, accuracy) = {rho.statistic:+.3f} (p = {rho.pvalue:.3g}, n = {len(xs)} versions)")
    open(os.path.join(DATA, "results.md"), "w").write("\n".join(md) + "\n")
    json.dump(results, open(os.path.join(DATA, "results.json"), "w"), indent=2)
    print("\n".join(md))


if __name__ == "__main__":
    main()
