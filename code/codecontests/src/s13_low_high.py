"""Low vs high LM-CC: does the same program become easier for readers when its LM-CC is lower?
No GPU; reads versions_test.jsonl and reader_*.jsonl of one or more runs (default: the main and held-out runs, pooled).

For every test program with two valid variants from the 14B generator, bon_low is the one with the lowest LM-CC and
bon_high the one with the highest. Both pass every test, so they differ only in how the code is written.
  1. Accuracy on bon_low vs bon_high, per reader and task, paired by program (bootstrap 95% CI).
  2. The same split by the size of the LM-CC gap: a real effect should grow with the gap.
  3. Effect per 10 LM-CC points, two ways:
       within a program  : accuracy difference / LM-CC difference of its two variants (what rewriting can change);
       between programs  : slope of accuracy on LM-CC across the originals of different programs (what LM-CC predicts).
     If LM-CC were a lever, the within-program effect would be close to the between-program one.
  4. The largest effect the data allows: the upper end of the 95% CI of the pooled accuracy difference.
Usage: python s13_low_high.py [DATA_DIR ...]      Output: FIXI_HOME/low_high.md, low_high.json, fig_low_high.png"""
import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np

from common import HOME, read_jsonl

TASKS = {"op": "output prediction", "bf": "bug fixing"}
B = 10000


def boot(x, seed=0):
    x = np.asarray(x, float)
    m = np.random.default_rng(seed).choice(x, (B, len(x))).mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def boot_ratio(d, g, seed=0):
    """sum(d) / sum(g) per 10 LM-CC points, with programs resampled."""
    d, g = np.asarray(d, float), np.asarray(g, float)
    idx = np.random.default_rng(seed).integers(0, len(d), (B, len(d)))
    r = d[idx].sum(1) / g[idx].sum(1) * 10
    return float(d.sum() / g.sum() * 10), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def boot_slope(x, y, seed=0):
    """OLS slope of y on x per 10 LM-CC points, with programs resampled."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    idx = np.random.default_rng(seed).integers(0, len(x), (B, len(x)))
    xs, ys = x[idx], y[idx]
    xc = xs - xs.mean(1, keepdims=True)
    s = (xc * (ys - ys.mean(1, keepdims=True))).sum(1) / (xc ** 2).sum(1) * 10
    return float(np.polyfit(x, y, 1)[0] * 10), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


def pct(t):
    return f"{100 * t[0]:+.1f} [{100 * t[1]:+.1f}, {100 * t[2]:+.1f}]"


def main():
    dirs = sys.argv[1:] or [d for d in (os.path.join(HOME, "data_large"), os.path.join(HOME, "data_heldout")) if os.path.isdir(d)]
    # acc[(run, pid, method, reader, task)] = mean ok; lm[(run, pid, method)] = LM-CC
    acc, lm, real = defaultdict(list), {}, {}
    readers = set()
    for d in dirs:
        run = os.path.basename(d.rstrip("/"))
        for v in read_jsonl(os.path.join(d, "versions_test.jsonl")):
            lm[(run, v["id"], v["method"])] = v["lmcc"]; real[(run, v["id"], v["method"])] = v["rewritten"]
        for f in sorted(glob.glob(os.path.join(d, "reader_*.jsonl"))):
            reader = os.path.basename(f)[7:-6]; readers.add(reader)
            for r in read_jsonl(f):
                acc[(run, r["id"], r["method"], reader, r["task"])].append(r["ok"])
    acc = {k: float(np.mean(v)) for k, v in acc.items()}
    readers = sorted(readers)
    progs = sorted({(run, pid) for run, pid, m in lm if m == "orig"})
    pair = [(run, pid) for run, pid in progs
            if real.get((run, pid, "bon_low")) and real.get((run, pid, "bon_high"))
            and lm.get((run, pid, "bon_low")) is not None and lm.get((run, pid, "bon_high")) is not None
            and lm[(run, pid, "bon_high")] > lm[(run, pid, "bon_low")]]
    gap = {k: lm[(*k, "bon_high")] - lm[(*k, "bon_low")] for k in pair}
    lo_mean = np.mean([lm[(*k, "bon_low")] for k in pair]); hi_mean = np.mean([lm[(*k, "bon_high")] for k in pair])

    md = ["# Low vs high LM-CC: same program, two correct versions\n",
          f"Runs pooled: {', '.join(os.path.basename(d) for d in dirs)}. Programs with two valid generator variants: **{len(pair)}** "
          f"of {len(progs)}. Mean LM-CC {lo_mean:.1f} (low) vs {hi_mean:.1f} (high); median gap {np.median(list(gap.values())):.1f} points.\n",
          "Differences are accuracy(low) − accuracy(high), in percentage points, paired by program, with 95% bootstrap CIs. "
          "Positive = the low-LM-CC version is easier.\n"]
    js = {"programs": len(pair), "lmcc_low": lo_mean, "lmcc_high": hi_mean, "median_gap": float(np.median(list(gap.values())))}

    # 1. per reader and pooled
    md += ["## 1. Accuracy on the two versions\n", "| Task | reader | accuracy low | accuracy high | difference (points) |", "|---|---|---|---|---|"]
    js["by_reader"] = {}
    diffs = {}
    for task, tname in TASKS.items():
        for reader in readers + ["all readers"]:
            rs = readers if reader == "all readers" else [reader]
            a = [(np.mean([acc[(*k, "bon_low", r, task)] for r in rs]), np.mean([acc[(*k, "bon_high", r, task)] for r in rs]))
                 for k in pair if all((*k, m, r, task) in acc for m in ("bon_low", "bon_high") for r in rs)]
            if len(a) < 5:
                continue
            d = [x - y for x, y in a]
            ci = boot(d)
            if reader == "all readers":
                diffs[task] = ([k for k in pair if all((*k, m, r, task) in acc for m in ("bon_low", "bon_high") for r in rs)], d)
            js["by_reader"][f"{task}/{reader}"] = {"n": len(a), "low": float(np.mean([x for x, _ in a])), "high": float(np.mean([y for _, y in a])), "diff": ci}
            md.append(f"| {tname} | {reader} | {np.mean([x for x, _ in a]):.3f} | {np.mean([y for _, y in a]):.3f} | {pct(ci)} |")

    # 2. by size of the gap
    md += ["\n## 2. By size of the LM-CC gap (all readers)\n", "| Task | gap third | programs | gap range | difference (points) |", "|---|---|---|---|---|"]
    js["by_gap"] = {}
    for task, (ks, d) in diffs.items():
        g = np.array([gap[k] for k in ks]); d = np.array(d)
        cuts = np.quantile(g, [1 / 3, 2 / 3])
        for name, sel in (("small", g <= cuts[0]), ("middle", (g > cuts[0]) & (g <= cuts[1])), ("large", g > cuts[1])):
            ci = boot(d[sel])
            js["by_gap"][f"{task}/{name}"] = {"n": int(sel.sum()), "gap": [float(g[sel].min()), float(g[sel].max())], "diff": ci}
            md.append(f"| {TASKS[task]} | {name} | {sel.sum()} | {g[sel].min():.1f}–{g[sel].max():.1f} | {pct(ci)} |")

    # 3. within vs between, per 10 LM-CC points
    md += ["\n## 3. Accuracy change per 10 LM-CC points: rewriting a program vs comparing programs\n",
           "Within: (accuracy low − accuracy high) / (LM-CC high − LM-CC low), pooled over programs. Between: OLS slope of accuracy on "
           "LM-CC across the original programs, sign flipped so both read as 'gain per 10 points lower'. All readers averaged.\n",
           "| Task | within a program (rewriting) | between programs (different code) |", "|---|---|---|"]
    js["per10"] = {}
    for task, (ks, d) in diffs.items():
        w = boot_ratio(d, [gap[k] for k in ks])
        ob = [(lm[(*k, "orig")], np.mean([acc[(*k, "orig", r, task)] for r in readers])) for k in progs
              if lm.get((*k, "orig")) is not None and all((*k, "orig", r, task) in acc for r in readers)]
        b = boot_slope([x for x, _ in ob], [y for _, y in ob])
        b = (-b[0], -b[2], -b[1])
        js["per10"][task] = {"within": w, "between": b, "n_between": len(ob)}
        md.append(f"| {TASKS[task]} | {pct(w)} | {pct(b)} |")

    # 4. bound
    md += ["\n## 4. How large could the effect be?\n"]
    for task, (ks, d) in diffs.items():
        m, lo, hi = boot(d)
        md.append(f"- {TASKS[task]}: lowering LM-CC by {np.median([gap[k] for k in ks]):.1f} points (the median gap) changes accuracy by "
                  f"{100 * m:+.1f} points; the data rule out a gain larger than {100 * hi:+.1f} points (95% CI upper end).")
    js["note"] = "A non-significant difference is not proof of no effect; section 4 gives the largest effect still consistent with the data."

    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(diffs), figsize=(5 * len(diffs), 3.2), squeeze=False)
    for ax, (task, v) in zip(axes[0], js["per10"].items()):
        for y, (name, t) in enumerate((("within a program\n(rewriting)", v["within"]), ("between programs\n(different code)", v["between"]))):
            ax.errorbar(100 * t[0], y, xerr=[[100 * (t[0] - t[1])], [100 * (t[2] - t[0])]], fmt="o", capsize=4, color=f"C{y}")
        ax.axvline(0, color="gray", lw=.8); ax.set_yticks([0, 1]); ax.set_yticklabels(["within a program\n(rewriting)", "between programs\n(different code)"])
        ax.set_ylim(-.6, 1.6); ax.invert_yaxis()
        ax.set_xlabel("accuracy gain per 10 LM-CC points lower (points, 95% CI)"); ax.set_title(TASKS[task])
    fig.tight_layout(); fig.savefig(os.path.join(HOME, "fig_low_high.png"), dpi=150); plt.close(fig)
    open(os.path.join(HOME, "low_high.md"), "w").write("\n".join(md) + "\n")
    json.dump(js, open(os.path.join(HOME, "low_high.json"), "w"), indent=2)
    print("\n".join(md))


if __name__ == "__main__":
    main()
