"""Redraw the competitive-programming between/within figure as a vector PDF in the report's style.

    python make_fig_cc.py [DATA_DIR]      (needs matplotlib, numpy, scipy; run from anywhere)

fig_cc_between_within.pdf  from the held-out run of codecontests/run_all.sh (300 held-out programs, SFT + DPO);
                           DATA_DIR defaults to $FIXI_HOME/data_heldout (FIXI_HOME defaults to ~/fixi):
                           output-prediction accuracy averaged over the three readers; the same computation as
                           src/s11_analysis.py, which made the original PNG.
"""
import gzip, json, os, sys
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("FIXI_HOME", os.path.expanduser("~/fixi")), "data_heldout")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})

def rd(f):  # plain .jsonl as the pipeline writes it, or a gzipped copy
    p = os.path.join(D, f)
    return [json.loads(x) for x in (open(p) if os.path.exists(p) else gzip.open(p + ".gz", "rt"))]
V = {(v["id"], v["method"]): v["lmcc"] for v in rd("versions_test.jsonl")}
progs = sorted({p for p, m in V if m == "orig"})
ok = defaultdict(list)
for reader in ("qwen7b", "llama8b", "deepseek67b"):
    for r in rd(f"reader_{reader}.jsonl"):
        if r["task"] == "op":
            ok[(r["id"], r["method"])].append(int(r["ok"]))
acc = {k: float(np.mean(v)) for k, v in ok.items()}

bx = [V[(p, "orig")] for p in progs if (p, "orig") in acc and V.get((p, "orig")) is not None]
by = [acc[(p, "orig")] for p in progs if (p, "orig") in acc and V.get((p, "orig")) is not None]
per = defaultdict(list)
for (p, m), x in V.items():
    if (p, m) in acc and x is not None:
        per[p].append((x, acc[(p, m)]))
wx, wy = [], []
for p, pts in per.items():
    if len({x for x, _ in pts}) > 1:
        mx, my = np.mean([x for x, _ in pts]), np.mean([y for _, y in pts])
        wx += [x - mx for x, _ in pts]; wy += [y - my for _, y in pts]
rb, rw = spearmanr(bx, by).statistic, spearmanr(wx, wy).statistic
print(f"between rho {rb:+.3f} (n={len(bx)}), within rho {rw:+.3f} (n={len(wx)})")

minus = lambda v: f"{v:.2f}".replace("-", "−")
fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.15))
for ax, x, y, title, xl, yl, s, a in [
        (axes[0], bx, by, f"Different programs ($\\rho$ = {minus(rb)})", "LM-CC of the program", "accuracy", 7, 0.55),
        (axes[1], wx, wy, f"Rewrites of the same program ($\\rho$ = {minus(rw)})", "LM-CC minus program average",
         "accuracy minus program average", 4, 0.3)]:
    ax.scatter(x, y, s=s, alpha=a, color="#0072B2", linewidths=0, zorder=2)
    z = np.polyfit(x, y, 1); xx = np.linspace(min(x), max(x), 50)
    ax.plot(xx, np.polyval(z, xx), color="#D55E00", lw=1.4, zorder=3)
    ax.set_title(title, pad=3); ax.set_xlabel(xl); ax.set_ylabel(yl)
    ax.grid(color="#EEEEEE", lw=0.5, zorder=0)
fig.tight_layout(w_pad=1.5)
fig.savefig(os.path.join(HERE, "fig_cc_between_within.pdf")); plt.close(fig)
print("wrote fig_cc_between_within.pdf")
