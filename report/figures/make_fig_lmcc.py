"""Figure for the final report: LM-CC validity study, CodeContests, effect of 1 SD more LM-CC (16.9 points).
Reads the analysis.json written by lmcc_validity/run_all.sh.
    python make_fig_lmcc.py [ANALYSIS_JSON]      (default: $FIXI_HOME/lmcc/results/analysis.json; FIXI_HOME defaults to ~/fixi)"""
import json, os, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("FIXI_HOME", os.path.expanduser("~/fixi")), "lmcc", "results", "analysis.json")))
MODELS = [("cc/qwen25c_7b", "Qwen2.5-Coder-7B"), ("cc/r1_7b", "R1-Distill-Qwen-7B"), ("cc/qwen3_8b", "Qwen3-8B")]
EST = [("different programs", lambda m: A["between"][m]["per_sd_raw"], "#257de0", "o"),
       ("different programs, same length", lambda m: A["between"][m]["per_sd_given_length"], "#f47230", "s"),
       ("versions of the same program", lambda m: A["within"][m], "#00b894", "D")]
def get(e, m, key):
    d = e(m)[key]; d = d.get("given_length", d) if "eff" not in d else d
    if key == "acc": return [100 * d[k] for k in ("eff", "lo", "hi")]
    return [100 * (np.exp(d[k]) - 1) for k in ("eff", "lo", "hi")]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
for ax, key, xl in ((axes[0], "acc", "change in accuracy (points)"), (axes[1], "log_rtok", "change in reasoning tokens (%)")):
    ax.axvline(0, color="#999999", lw=1, zorder=0)
    for i, (m, name) in enumerate(MODELS):
        for j, (lab, e, c, mk) in enumerate(EST):
            y = i + (1 - j) * 0.22
            eff, lo, hi = get(e, m, key)
            ax.plot([lo, hi], [y, y], color=c, lw=2, solid_capstyle="round")
            ax.plot(eff, y, mk, color=c, ms=6, mec="white", mew=1.2, label=lab if i == 0 else None)
    ax.set_yticks(range(len(MODELS))); ax.set_yticklabels([n for _, n in MODELS]); ax.invert_yaxis()
    ax.set_xlabel(xl); ax.grid(axis="x", color="#e5e5e5", lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(colors="#444444"); [s.set_color("#999999") for s in ax.spines.values()]
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 1.02))
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(os.path.join(HERE, "fig_lmcc_effects.pdf"))
