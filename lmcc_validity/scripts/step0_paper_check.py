"""Step 0: re-analyse the LM-CC paper's own released outputs (github.com/xchen121/lm-cc @ c38a26a). No GPU.

For each dataset (program repair, code translation, execution reasoning):
  A. the authors' procedure, as in scripts/utils/correlation.py: sort by the metric, average into bins, try every bin size
     from n/20 to n/8, keep the strongest negative significant partial Spearman (covariate = median lines per bin);
  B. the same with one fixed binning (10 equal bins), no search;
  C. per program, no bins: Spearman, and partial Spearman controlling for lines / tokens;
  D. per program: does LM-CC add anything to a regression of the score on log(lines)?
  E. the procedure of A applied to shuffled LM-CC values (no real relation): how often does it still report a result?
  F. simple metrics through the same lenses: lines, CodeLlama tokens, total and mean token entropy, cyclomatic (AST).
Execution reasoning has each program 3 times with identical code; C-D-F average the copies (one row per program).
Usage: python step0_paper_check.py LMCC_REPO OUT_DIR"""
import ast
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

REPO, OUT = sys.argv[1], sys.argv[2]
FILE = "block_trees-CodeLlama-7b-hf-1.0-thres-0.67.json"
SETS = {
    "program repair (xCodeEval)": ("results/xcodeeval/apr", "python_test_filtered_results.json"),
    "code translation (xCodeEval)": ("results/xcodeeval/code_translation", "python2c_test_filtered_results.json"),
    "execution reasoning (HumanEval)": ("results/humaneval-ier", "results_score.json"),
}


# ---------------------------------------------------------------- LM-CC exactly as the authors' utils.py / metrics.py
def depth_sum(n, d=1):
    return 0 if not n else d + sum(depth_sum(c, d + 1) for c in n.get("children", []))


def block_cnt(n):
    return 0 if not n else 1 + sum(block_cnt(c) for c in n.get("children", []))


def lmcc(tree):
    return depth_sum(tree) * 0.2 + (block_cnt(tree) - 1) * 0.8


def loc(code):
    return len([l for l in code.splitlines() if l.strip()])


def cyclomatic(code):
    """McCabe-style: 1 + decision points (if/for/while/except/with-comprehension ifs/bool ops/ternaries)."""
    try:
        t = ast.parse(code)
    except SyntaxError:
        return np.nan
    n = 1
    for x in ast.walk(t):
        if isinstance(x, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.AsyncFor)):
            n += 1
        elif isinstance(x, ast.BoolOp):
            n += len(x.values) - 1
        elif isinstance(x, ast.comprehension):
            n += 1 + len(x.ifs)
    return n


# ---------------------------------------------------------------- statistics
def partial_spearman(x, y, z):
    """Spearman partial correlation of x and y given z (ranks, residuals, Pearson), p from t with n-3 df (as pingouin)."""
    x, y, z = (stats.rankdata(v) for v in (x, y, z))
    rx = x - np.polyval(np.polyfit(z, x, 1), z); ry = y - np.polyval(np.polyfit(z, y, 1), z)
    r = float(np.corrcoef(rx, ry)[0, 1]); n = len(x)
    if not np.isfinite(r) or abs(r) >= 1:
        return r, 0.0 if abs(r) >= 1 else np.nan
    t = r * np.sqrt((n - 3) / (1 - r * r))
    return r, float(2 * stats.t.sf(abs(t), n - 3))


def bins(score, metric, cov, size):
    """The authors' group_by_metric: sorted by metric, consecutive groups of `size` (last one may be short and is dropped)."""
    i = np.argsort(metric, kind="stable"); s, m, c = score[i], metric[i], cov[i]
    out = [(s[a:a + size].mean(), np.median(m[a:a + size]), np.median(c[a:a + size])) for a in range(0, len(s), size)
           if len(s[a:a + size]) >= size]
    return np.array(out)


def binned(score, metric, cov, size, partial=True):
    g = bins(score, metric, cov, size)
    if len(g) < 3:
        return np.nan, np.nan, len(g)
    if partial:
        r, p = partial_spearman(g[:, 1], g[:, 0], g[:, 2])
    else:
        r, p = stats.spearmanr(g[:, 1], g[:, 0])
    return r, p, len(g)


def authors_search(score, metric, cov, partial=True):
    """get_grouped_partial_corr: best |r| among bin sizes n//20..n//8 with 8 < groups < 12, r < 0, p < 0.05."""
    n = len(score); best = None
    for size in range(max(1, n // 20), max(1, n // 8) + 1):
        r, p, g = binned(score, metric, cov, size, partial)
        if 8 < g < 12 and np.isfinite(r) and r < 0 and p < 0.05 and (best is None or abs(r) > abs(best[0])):
            best = (r, p, size, g)
    return best


def fmt(r, p=None):
    if r is None or not np.isfinite(r):
        return "–"
    return f"{r:+.2f}" + ("" if p is None else (" (p<.001)" if p < 0.001 else f" (p={p:.3f})"))


def main():
    os.makedirs(OUT, exist_ok=True)
    md = ["# Step 0: the LM-CC paper's own outputs, re-analysed\n",
          "Data: the authors' released task scores and CodeLlama-7B block trees (github.com/xchen121/lm-cc @ c38a26a). "
          "LM-CC recomputed with their code (alpha 0.8, tau 0.67). Score = pass@1 of their task model.\n"]
    js = {}
    rng = np.random.default_rng(0)
    for name, (d, res) in SETS.items():
        trees = json.load(open(os.path.join(REPO, d, "entropy", FILE)))
        R = json.load(open(os.path.join(REPO, d, res)))
        rows = []
        for t in trees:
            r = R[t["task_id"]]
            sc = r["pass@1"] if isinstance(r, dict) else r
            ent = np.array(t["entropies"], float)
            rows.append({"id": t["task_id"], "prog": t["task_id"].split("__")[0], "score": float(sc), "lmcc": lmcc(t["block_tree"]),
                         "loc": loc(t["code"]), "tokens": len(t["tokens"]), "ent_total": float(ent.sum()),
                         "ent_mean": float(ent.mean()), "cyclomatic": cyclomatic(t["code"]), "code": t["code"]})
        df = pd.DataFrame(rows)
        # A, B on the rows as the authors used them
        S, M, L = df["score"].values, df["lmcc"].values, df["loc"].values.astype(float)
        a = authors_search(S, M, L)
        a0 = authors_search(S, M, L, partial=False)
        b = binned(S, M, L, len(S) // 10)
        # C, D, F per program
        dup = len(df) - df["prog"].nunique()
        same_code = all(g["code"].nunique() == 1 for _, g in df.groupby("prog"))
        P = df.groupby("prog").agg({"score": "mean", "lmcc": "first", "loc": "first", "tokens": "first", "ent_total": "first",
                                    "ent_mean": "first", "cyclomatic": "first"}).reset_index()
        n = len(P)
        metrics = ["lmcc", "loc", "tokens", "ent_total", "ent_mean", "cyclomatic"]
        per = {}
        for m in metrics:
            x = P[m].values.astype(float); y = P["score"].values
            ok = np.isfinite(x)
            r0 = stats.spearmanr(x[ok], y[ok])
            rl = partial_spearman(x[ok], y[ok], P["loc"].values[ok].astype(float)) if m != "loc" else (np.nan, np.nan)
            rt = partial_spearman(x[ok], y[ok], P["tokens"].values[ok].astype(float)) if m != "tokens" else (np.nan, np.nan)
            srch = authors_search(df["score"].values, df[m].values.astype(float), df["loc"].values.astype(float), partial=(m != "loc"))
            per[m] = {"spearman": [float(r0.statistic), float(r0.pvalue)], "partial_loc": list(rl), "partial_tokens": list(rt),
                      "authors_procedure": None if srch is None else [srch[0], srch[1]]}
        # D: does LM-CC add to log(lines)? OLS on the per-program score (fraction), HC3 errors
        X0 = sm.add_constant(np.log(P[["loc"]].astype(float)))
        X1 = X0.assign(lmcc_z=(P["lmcc"] - P["lmcc"].mean()) / P["lmcc"].std())
        m0 = sm.OLS(P["score"], X0).fit(); m1 = sm.OLS(P["score"], X1).fit(cov_type="HC3")
        beta, pb = float(m1.params["lmcc_z"]), float(m1.pvalues["lmcc_z"])
        X2 = sm.add_constant(pd.DataFrame({"logtok": np.log(P["tokens"].astype(float)),
                                           "lmcc_z": (P["lmcc"] - P["lmcc"].mean()) / P["lmcc"].std()}))
        m2 = sm.OLS(P["score"], X2).fit(cov_type="HC3")
        # E: null calibration of the authors' procedure (shuffled LM-CC, same scores and lines)
        hits, rs = 0, []
        for _ in range(500):
            res_ = authors_search(S, rng.permutation(M), L)
            if res_:
                hits += 1; rs.append(res_[0])
        js[name] = {"rows": len(df), "programs": n, "duplicate_rows": dup, "copies_identical_code": same_code,
                    "share_score_1": float((P["score"] == 1).mean()), "mean_score": float(P["score"].mean()),
                    "A_authors": None if a is None else {"r": a[0], "p": a[1], "bin_size": a[2], "groups": a[3]},
                    "A_authors_zero_order": None if a0 is None else {"r": a0[0], "p": a0[1]},
                    "B_fixed_10_bins": {"r": b[0], "p": b[1]}, "per_program": per,
                    "D_ols_lmcc_given_loglines": {"beta_per_sd": beta, "p": pb, "r2_lines": float(m0.rsquared), "r2_lines_lmcc": float(m1.rsquared)},
                    "D_ols_lmcc_given_logtokens": {"beta_per_sd": float(m2.params["lmcc_z"]), "p": float(m2.pvalues["lmcc_z"])},
                    "E_null": {"share_reporting_result": hits / 500, "median_r_when_reported": float(np.median(rs)) if rs else None}}
        j = js[name]
        md += [f"## {name}\n",
               f"- Rows {len(df)}, programs {n}" + (f" ({dup} duplicate rows; copies have identical code: {same_code})" if dup else "") +
               f". Mean score {j['mean_score']:.2f}; programs with score 1.0: {j['share_score_1']:.0%}.",
               f"- **A. Authors' procedure** (searched bins, partial on lines): r = {fmt(*(a[:2])) if a else '– (none qualifies)'}"
               + (f", bin size {a[2]}, {a[3]} groups" if a else "") + f"; zero-order {fmt(*(a0[:2])) if a0 else '–'}.",
               f"- **B. One fixed binning** (10 equal bins, partial on lines): r = {fmt(b[0], b[1])}.",
               f"- **E. Shuffled LM-CC** through procedure A: a 'significant' result in {hits / 500:.0%} of 500 shuffles"
               + (f" (median reported r {np.median(rs):+.2f})." if rs else "."),
               f"- **D. Regression per program:** score ~ log(lines) + LM-CC: LM-CC coefficient {beta:+.3f} per SD (p = {pb:.3f}); "
               f"R² {m0.rsquared:.3f} → {m1.rsquared:.3f}. With log(tokens) instead: {m2.params['lmcc_z']:+.3f} (p = {m2.pvalues['lmcc_z']:.3f}).\n",
               "**C/F. Per program (no bins), Spearman with the score:**\n",
               "| Metric | plain | partial on lines | partial on tokens | authors' procedure |", "|---|---|---|---|---|"]
        for m in metrics:
            q = per[m]
            md.append(f"| {m} | {fmt(*q['spearman'])} | {fmt(*q['partial_loc'])} | {fmt(*q['partial_tokens'])} | "
                      f"{fmt(*q['authors_procedure']) if q['authors_procedure'] else '–'} |")
        md.append("")
    md += ["## Reading guide\n",
           "- Negative r = higher metric, lower score (harder). 'partial' removes the part explained by length.",
           "- The authors' procedure only reports a correlation when it is negative and p < 0.05, after trying many bin sizes; "
           "E shows how often that happens when LM-CC carries no information at all.",
           "- Per-program numbers (C, D) use every program as one data point, which is the usual way to test a metric."]
    open(os.path.join(OUT, "step0_paper_check.md"), "w").write("\n".join(md) + "\n")
    json.dump(js, open(os.path.join(OUT, "step0_paper_check.json"), "w"), indent=2, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
