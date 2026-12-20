"""Step 11: deeper analysis of one run (FIXI_RUN = "", "large" or "heldout"). Writes data*/analysis.md, analysis.json, fig_*.png
  1. Rewriting quality per method: how often the rewrite passed V, LM-CC change, code length change, FIXI failure reasons.
  2. Item-level logistic models (GEE, clustered by program): odds ratio of a correct answer for each method vs the original,
     per reader and pooled over readers (reader as a fixed effect).
  3. Dose-response: across rewritten versions, does a bigger LM-CC drop go with a bigger accuracy gain? (Spearman)
  4. Where does FIXI help? FIXI - original by thirds of original LM-CC, length and difficulty.
  5. Rewrite styles on the training data: validity, LM-CC change, and how often each style wins.
  6. Examples: original vs FIXI rewrite with the largest LM-CC drop."""
import glob
import json
import os
import statistics as st
from collections import Counter, defaultdict

import numpy as np

from common import DATA, read_jsonl

LABEL = {"orig": "M0 original", "m1_readable": "M1 readability prompt", "m2_lmcc": "M2 LM-CC prompt",
         "base_fixi": "base 1.5B, FIXI prompt", "fixi_sft": "M3 FIXI (SFT)", "fixi_dpo": "M4 FIXI (SFT+DPO)", "bon_low": "best-of-4 low LM-CC",
         "bon_high": "best-of-4 high LM-CC"}
ORDER = list(LABEL)
TASKS = {"op": "output prediction", "bf": "bug fixing"}


def nlines(code):
    return len([l for l in code.splitlines() if l.strip()])


def fmt(x, d=3):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def gee_or(df, methods, reader=None):
    """Odds ratios vs orig from a GEE logistic model clustered by program."""
    import pandas as pd
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    d = df[df["method"].isin(methods)].copy()
    if reader:
        d = d[d["reader"] == reader]
    if d["ok"].nunique() < 2 or len(d) < 50:
        return {}
    d["method"] = pd.Categorical(d["method"], categories=methods)
    formula = "ok ~ C(method)" + ("" if reader else " + C(reader)")
    try:
        res = smf.gee(formula, groups="pid", data=d, family=sm.families.Binomial(),
                      cov_struct=sm.cov_struct.Exchangeable()).fit()
    except Exception as e:  # noqa: BLE001
        print("GEE failed:", e)
        return {}
    out = {}
    ci = res.conf_int()
    for m in methods[1:]:
        k = f"C(method)[T.{m}]"
        if k in res.params:
            out[m] = {"or": float(np.exp(res.params[k])), "lo": float(np.exp(ci.loc[k, 0])),
                      "hi": float(np.exp(ci.loc[k, 1])), "p": float(res.pvalues[k])}
    return out


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    from scipy.stats import spearmanr

    versions = read_jsonl(os.path.join(DATA, "versions_test.jsonl"))
    progs = {p["id"]: p for p in read_jsonl(os.path.join(DATA, "programs_test.jsonl"))}
    V = {(v["id"], v["method"]): v for v in versions}
    methods = [m for m in ORDER if any(v["method"] == m for v in versions)]
    md, js = [f"# FIXI analysis: run `{os.path.basename(DATA)}` ({len(progs)} test programs)\n"], {}

    # ---------------------------------------------------------------- 1. rewriting quality
    md += ["## 1. Rewriting quality\n", "| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |",
           "|---|---|---|---|---|---|"]
    q = {}
    for m in methods:
        vs = [v for v in versions if v["method"] == m]
        d = [v["lmcc"] - V[(v["id"], "orig")]["lmcc"] for v in vs if v["lmcc"] is not None and V[(v["id"], "orig")]["lmcc"] is not None]
        q[m] = {"passed": sum(v["rewritten"] for v in vs) / len(vs), "lmcc": st.mean(v["lmcc"] for v in vs if v["lmcc"] is not None),
                "dmean": st.mean(d), "dmed": st.median(d), "lower": sum(x < 0 for x in d) / len(d), "lines": st.mean(nlines(v["code"]) for v in vs)}
        md.append(f"| {LABEL[m]} | {q[m]['passed']:.0%} | {q[m]['lmcc']:.2f} | {q[m]['dmean']:+.2f} / {q[m]['dmed']:+.2f} | {q[m]['lower']:.0%} | {q[m]['lines']:.1f} |")
    js["quality"] = q
    rw = read_jsonl(os.path.join(DATA, "rewrites_test.jsonl"))
    reasons = Counter(r["reason"] for r in rw if r["method"] == "fixi_sft")
    md.append(f"\nWhy FIXI rewrites were rejected by V (test set): {dict(reasons)}")
    js["fixi_reasons"] = dict(reasons)
    if any(r["method"] == "fixi_dpo" for r in rw):
        js["fixi_dpo_reasons"] = dict(Counter(r["reason"] for r in rw if r["method"] == "fixi_dpo"))
        md.append(f"\nWhy FIXI+DPO rewrites were rejected by V (test set): {js['fixi_dpo_reasons']}")

    # ---------------------------------------------------------------- reader data
    rows = []
    for f in sorted(glob.glob(os.path.join(DATA, "reader_*.jsonl"))):
        reader = os.path.basename(f)[7:-6]
        for r in read_jsonl(f):
            rows.append({"reader": reader, "pid": r["id"], "method": r["method"], "task": r["task"], "ok": int(r["ok"])})
    df = pd.DataFrame(rows)
    readers = sorted(df["reader"].unique()) if len(df) else []

    # ---------------------------------------------------------------- 2. accuracy table + GEE odds ratios
    md += ["\n## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)\n"]
    js["gee"] = {}
    for task, tname in TASKS.items():
        dt = df[df["task"] == task] if len(df) else df
        if not len(dt):
            continue
        md += [f"\n### {tname}\n", "| Method | " + " | ".join(f"acc {r}" for r in readers) + " | OR pooled [95% CI] | p |",
               "|---|" + "---|" * len(readers) + "---|---|"]
        pooled = gee_or(dt, methods)
        js["gee"][task] = {"pooled": pooled, **{r: gee_or(dt, methods, r) for r in readers}}
        for m in methods:
            accs = [dt[(dt["reader"] == r) & (dt["method"] == m)]["ok"].mean() for r in readers]
            o = pooled.get(m)
            ors = f"{o['or']:.2f} [{o['lo']:.2f}, {o['hi']:.2f}] | {o['p']:.3f}" if o else "reference |" if m == "orig" else "n/a | n/a"
            md.append(f"| {LABEL[m]} | " + " | ".join(fmt(a) for a in accs) + f" | {ors} |")
        if "bon_low" in methods and "bon_high" in methods:
            c = gee_or(dt, ["bon_high", "bon_low"])
            if c:
                c = c["bon_low"]
                md.append(f"\nLow vs high LM-CC variant (same generator, both valid): OR {c['or']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}], p = {c['p']:.3f}")
                js["gee"][task]["low_vs_high"] = c

    # ---------------------------------------------------------------- 2b. only programs the method actually changed
    if len(df):
        from scipy.stats import wilcoxon
        md += ["\n## 2b. Only programs the method actually rewrote (the gate kept the rewrite)\n",
               "When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared "
               "with the original only on the programs it changed (paired by program, accuracy averaged over readers).\n",
               "| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |", "|---|---|---|---|---|---|---|"]
        js["changed_only"] = {}
        for task, tname in TASKS.items():
            acc = df[df["task"] == task].groupby(["pid", "method"])["ok"].mean()
            for m in methods:
                if m == "orig":
                    continue
                ids = [p for p in progs if V.get((p, m), {}).get("rewritten") and (p, m) in acc and (p, "orig") in acc]
                if len(ids) < 5:
                    continue
                x = np.array([acc[(p, m)] for p in ids]); y = np.array([acc[(p, "orig")] for p in ids])
                pv = float(wilcoxon(x, y).pvalue) if np.any(x != y) else 1.0
                js["changed_only"][f"{m}/{task}"] = {"n": len(ids), "orig": float(y.mean()), "rewrite": float(x.mean()), "p": pv}
                md.append(f"| {LABEL[m]} | {tname} | {len(ids)} | {y.mean():.3f} | {x.mean():.3f} | {x.mean() - y.mean():+.3f} | {pv:.3f} |")

    # ---------------------------------------------------------------- 3. dose-response
    md += ["\n## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?\n",
           "Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.\n"]
    js["dose"] = {}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (task, tname) in zip(axes, TASKS.items()):
        if not len(df):
            continue
        acc = df[df["task"] == task].groupby(["pid", "method"])["ok"].mean()
        xs, ys = [], []
        for (pid, m), v in V.items():
            if m == "orig" or not v["rewritten"] or v["lmcc"] is None or (pid, m) not in acc or (pid, "orig") not in acc:
                continue
            xs.append(v["lmcc"] - V[(pid, "orig")]["lmcc"]); ys.append(acc[(pid, m)] - acc[(pid, "orig")])
        if len(xs) > 5:
            rho = spearmanr(xs, ys)
            js["dose"][task] = {"rho": float(rho.statistic), "p": float(rho.pvalue), "n": len(xs)}
            md.append(f"- {tname}: Spearman rho = {rho.statistic:+.3f} (p = {rho.pvalue:.3g}, n = {len(xs)} versions)")
            ax.scatter(xs, ys, s=10, alpha=.5)
            ax.axhline(0, color="gray", lw=.8); ax.axvline(0, color="gray", lw=.8)
            ax.set_xlabel("Δ LM-CC (version − original)"); ax.set_ylabel("Δ accuracy"); ax.set_title(f"{tname} (rho = {rho.statistic:+.2f})")
    fig.tight_layout(); fig.savefig(os.path.join(DATA, "fig_dose_response.png"), dpi=150); plt.close(fig)

    # ---------------------------------------------------------------- 3b. between vs within programs
    if len(df):
        md += ["\n## 3b. LM-CC and accuracy: between programs vs within a program\n",
               "Between: one point per program (original version): is a program with higher LM-CC harder? "
               "Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy "
               "(a fixed-effects view): does changing a program's LM-CC change its accuracy?\n",
               "| Task | between programs rho (p, n) | within programs rho (p, n) |", "|---|---|---|"]
        js["between_within"] = {}
        for task, tname in TASKS.items():
            acc = df[df["task"] == task].groupby(["pid", "method"])["ok"].mean()
            bx, by = [], []
            for p in progs:
                if (p, "orig") in acc and V[(p, "orig")]["lmcc"] is not None:
                    bx.append(V[(p, "orig")]["lmcc"]); by.append(acc[(p, "orig")])
            per = defaultdict(list)
            for (p, m), v in V.items():
                if (p, m) in acc and v["lmcc"] is not None:
                    per[p].append((v["lmcc"], acc[(p, m)]))
            wx, wy = [], []
            for p, pts in per.items():
                if len({x for x, _ in pts}) < 2:
                    continue
                mx, my = np.mean([x for x, _ in pts]), np.mean([y for _, y in pts])
                wx += [x - mx for x, _ in pts]; wy += [y - my for _, y in pts]
            b_, w_ = spearmanr(bx, by), spearmanr(wx, wy)
            js["between_within"][task] = {"between": [float(b_.statistic), float(b_.pvalue), len(bx)], "within": [float(w_.statistic), float(w_.pvalue), len(wx)]}
            md.append(f"| {tname} | {b_.statistic:+.3f} (p = {b_.pvalue:.2g}, n = {len(bx)}) | {w_.statistic:+.3f} (p = {w_.pvalue:.2g}, n = {len(wx)}) |")

    # ---------------------------------------------------------------- 4. where does FIXI help
    if "fixi_sft" in methods and len(df):
        md += ["\n## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)\n",
               "| Split by | third | programs | output prediction | bug fixing |", "|---|---|---|---|---|"]
        feats = {"original LM-CC": {p: V[(p, "orig")]["lmcc"] for p in progs},
                 "original length (lines)": {p: nlines(progs[p]["code"]) for p in progs},
                 "difficulty (CodeContests)": {p: progs[p].get("difficulty", 0) for p in progs}}
        js["subgroups"] = {}
        for fname, f in feats.items():
            vals = [x for x in f.values() if x is not None]
            cuts = np.quantile(vals, [1 / 3, 2 / 3])
            for t, (lo, hi, name) in enumerate([(-1e9, cuts[0], "low"), (cuts[0], cuts[1], "mid"), (cuts[1], 1e9, "high")]):
                ids = {p for p, x in f.items() if x is not None and lo < x <= hi} if t else {p for p, x in f.items() if x is not None and x <= hi}
                cells = []
                for task in TASKS:
                    a = df[(df["task"] == task) & (df["pid"].isin(ids))].groupby(["method"])["ok"].mean()
                    cells.append(f"{a.get('fixi_sft', np.nan) - a.get('orig', np.nan):+.3f}")
                md.append(f"| {fname} | {name} | {len(ids)} | {cells[0]} | {cells[1]} |")
                js["subgroups"][f"{fname}/{name}"] = cells

    # ---------------------------------------------------------------- 5. styles (training data)
    cands = read_jsonl(os.path.join(DATA, "candidates.jsonl"))
    sc = {(r["id"], r["style"]): r["lmcc"] for r in read_jsonl(os.path.join(DATA, "lmcc.jsonl")) if r["lmcc"] is not None}
    if cands:
        md += ["\n## 5. Rewrite styles of the 14B generator (all generated variants)\n",
               "| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |", "|---|---|---|---|---|"]
        best = Counter()
        byid = defaultdict(list)
        for c in cands:
            if c["valid"] and (c["id"], c["style"]) in sc:
                byid[c["id"]].append(c)
        for pid, cs in byid.items():
            best[min(cs, key=lambda c: sc[(c["id"], c["style"])])["style"]] += 1
        js["styles"] = {}
        for s in ["names", "control", "helper", "combined"]:
            cs = [c for c in cands if c["style"] == s]
            d = [sc[(c["id"], s)] - sc[(c["id"], "orig")] for c in cs if c["valid"] and (c["id"], s) in sc and (c["id"], "orig") in sc]
            if not cs or not d:
                continue
            js["styles"][s] = {"valid": sum(c["valid"] for c in cs) / len(cs), "dmed": st.median(d), "lower": sum(x < 0 for x in d) / len(d), "best": best[s]}
            md.append(f"| {s} | {js['styles'][s]['valid']:.0%} | {st.median(d):+.2f} | {js['styles'][s]['lower']:.0%} | {best[s]} of {len(byid)} |")

    # ---------------------------------------------------------------- figure: accuracy by method
    if len(df):
        fig, axes = plt.subplots(1, 2, figsize=(12, 4))
        for ax, (task, tname) in zip(axes, TASKS.items()):
            w = 0.8 / max(1, len(readers))
            for i, r in enumerate(readers):
                d = df[(df["task"] == task) & (df["reader"] == r)]
                prog = d.groupby(["method", "pid"])["ok"].mean()
                means, errs = [], []
                for m in methods:
                    x = prog[m].values if m in prog.index.get_level_values(0) else np.array([np.nan])
                    bs = np.random.default_rng(0).choice(x, (2000, len(x))).mean(1)
                    means.append(x.mean()); errs.append([x.mean() - np.percentile(bs, 2.5), np.percentile(bs, 97.5) - x.mean()])
                ax.bar(np.arange(len(methods)) + i * w, means, w, yerr=np.array(errs).T, capsize=2, label=r)
            ax.set_xticks(np.arange(len(methods)) + w * (len(readers) - 1) / 2)
            short = {"orig": "M0\noriginal", "m1_readable": "M1\nreadable", "m2_lmcc": "M2\nLM-CC prompt", "base_fixi": "base\n1.5B",
                     "fixi_sft": "M3\nFIXI", "fixi_dpo": "M4\nFIXI+DPO", "bon_low": "best-of-4\nlow LM-CC", "bon_high": "best-of-4\nhigh LM-CC"}
            ax.set_xticklabels([short[m] for m in methods], fontsize=7)
            ax.set_ylabel("accuracy"); ax.set_title(tname); ax.legend(fontsize=7)
        fig.tight_layout(); fig.savefig(os.path.join(DATA, "fig_accuracy.png"), dpi=150); plt.close(fig)

    # ---------------------------------------------------------------- figure: forest plot of paired differences
    if len(df):
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
        rows_f = [m for m in methods if m != "orig"] + ["low_vs_high"]
        names = [LABEL.get(m, m) for m in rows_f[:-1]] + ["low vs high LM-CC variant"]
        for ax, (task, tname) in zip(axes, TASKS.items()):
            acc = df[df["task"] == task].groupby(["pid", "method"])["ok"].mean()
            for k, m in enumerate(rows_f):
                a_, b_ = ("bon_low", "bon_high") if m == "low_vs_high" else (m, "orig")
                ids = [p for p in progs if (p, a_) in acc and (p, b_) in acc]
                if not ids:
                    continue
                d = np.array([acc[(p, a_)] - acc[(p, b_)] for p in ids])
                bs = np.random.default_rng(0).choice(d, (4000, len(d))).mean(1)
                lo, hi = np.percentile(bs, [2.5, 97.5])
                ax.errorbar(d.mean(), k, xerr=[[d.mean() - lo], [hi - d.mean()]], fmt="o", color="C3" if m == "low_vs_high" else "C0", capsize=3)
            ax.axvline(0, color="gray", lw=.8)
            ax.set_title(f"{tname}: difference in accuracy"); ax.set_xlabel("accuracy difference (95% bootstrap CI), mean over readers")
        axes[0].set_yticks(range(len(rows_f))); axes[0].set_yticklabels(names, fontsize=8); axes[0].invert_yaxis()
        fig.tight_layout(); fig.savefig(os.path.join(DATA, "fig_forest.png"), dpi=150); plt.close(fig)

    # ---------------------------------------------------------------- figure: between vs within
    if len(df):
        acc = df[df["task"] == "op"].groupby(["pid", "method"])["ok"].mean()
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        bx = [V[(p, "orig")]["lmcc"] for p in progs if (p, "orig") in acc and V[(p, "orig")]["lmcc"] is not None]
        by = [acc[(p, "orig")] for p in progs if (p, "orig") in acc and V[(p, "orig")]["lmcc"] is not None]
        axes[0].scatter(bx, by, s=10, alpha=.5)
        z = np.polyfit(bx, by, 1); xx = np.linspace(min(bx), max(bx), 50); axes[0].plot(xx, np.polyval(z, xx), color="C3")
        axes[0].set_xlabel("LM-CC of the original program"); axes[0].set_ylabel("output-prediction accuracy")
        axes[0].set_title(f"Between programs (rho = {spearmanr(bx, by).statistic:+.2f})")
        per = defaultdict(list)
        for (p, m), v in V.items():
            if (p, m) in acc and v["lmcc"] is not None:
                per[p].append((v["lmcc"], acc[(p, m)]))
        wx, wy = [], []
        for p, pts in per.items():
            if len({x for x, _ in pts}) > 1:
                mx, my = np.mean([x for x, _ in pts]), np.mean([y for _, y in pts])
                wx += [x - mx for x, _ in pts]; wy += [y - my for _, y in pts]
        axes[1].scatter(wx, wy, s=8, alpha=.3)
        z = np.polyfit(wx, wy, 1); xx = np.linspace(min(wx), max(wx), 50); axes[1].plot(xx, np.polyval(z, xx), color="C3")
        axes[1].set_xlabel("LM-CC minus the program's mean"); axes[1].set_ylabel("accuracy minus the program's mean")
        axes[1].set_title(f"Within a program, across its versions (rho = {spearmanr(wx, wy).statistic:+.2f})")
        fig.tight_layout(); fig.savefig(os.path.join(DATA, "fig_between_within.png"), dpi=150); plt.close(fig)

    # ---------------------------------------------------------------- 6. examples
    if "fixi_sft" in methods:
        ex = sorted([(V[(p, "fixi_sft")]["lmcc"] - V[(p, "orig")]["lmcc"], p) for p in progs
                     if V[(p, "fixi_sft")]["rewritten"] and V[(p, "fixi_sft")]["lmcc"] is not None and V[(p, "orig")]["lmcc"] is not None])[:2]
        md.append("\n## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)\n")
        for d, p in ex:
            md += [f"### {p}: LM-CC {V[(p, 'orig')]['lmcc']:.1f} → {V[(p, 'fixi_sft')]['lmcc']:.1f}\n",
                   "Original:\n```python\n" + progs[p]["code"].strip() + "\n```", "FIXI:\n```python\n" + V[(p, "fixi_sft")]["code"].strip() + "\n```"]

    # ---------------------------------------------------------------- 7. reader error analysis (needs saved answers)
    raw = []
    for f in sorted(glob.glob(os.path.join(DATA, "reader_*.jsonl"))):
        reader = os.path.basename(f)[7:-6]
        raw += [dict(r, reader=reader) for r in read_jsonl(f) if "answer" in r]
    if raw:
        md += ["\n## 7. Reader error analysis (wrong answers)\n", "| Reader | task | wrong | cut off at the token limit | no final code block |", "|---|---|---|---|---|"]
        js["errors"] = {}
        for reader in sorted({r["reader"] for r in raw}):
            for task in TASKS:
                wrong = [r for r in raw if r["reader"] == reader and r["task"] == task and not r["ok"]]
                if not wrong:
                    continue
                cut = sum(r.get("finish") == "length" for r in wrong) / len(wrong)
                noblock = sum("```" not in r["answer"] for r in wrong) / len(wrong)
                js["errors"][f"{reader}/{task}"] = {"wrong": len(wrong), "cut": cut, "noblock": noblock}
                md.append(f"| {reader} | {TASKS[task]} | {len(wrong)} | {cut:.0%} | {noblock:.0%} |")

    open(os.path.join(DATA, "analysis.md"), "w").write("\n".join(md) + "\n")
    json.dump(js, open(os.path.join(DATA, "analysis.json"), "w"), indent=2, default=float)
    print("\n".join(md[:80]))


if __name__ == "__main__":
    main()
