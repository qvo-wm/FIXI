"""Step 5 (CPU): does LM-CC reflect how hard code is for an LLM?

Unit = one version of one program; y = accuracy (mean over inputs and samples) and reasoning tokens (mean over samples,
log scale), per model. LM-CC main setting = CodeLlama, tau 0.67, alpha 0.8.
  1. Between programs (one version per program: CRUXEval norm, CodeContests orig): Spearman of each metric with accuracy and
     reasoning tokens, plain and partial on code tokens; regression y ~ log(code tokens) + LM-CC.
  2. Within a program (all its versions): fixed-effects regression of y on LM-CC, with and without log(code tokens),
     errors clustered by program.
  3. Length-matched pairs: versions of one program whose code tokens differ by < 5% and LM-CC by >= 3 points.
  4. Robustness: 1-2 with LM-CC at tau 0.5 / 1.0, alpha 0.5 / 1.0, and Qwen2.5-Coder-1.5B as the entropy model
     (from s3b's features_qwen15.jsonl: s3's qwen15 LM-CC is invalid, see s3b).
  5. Truncation (added before the reasoning models' results were analysed): answers that hit the token cap count as wrong
     (pre-stated). Since long code may be cut off more often, we also report the cut-off rate per version, the LM-CC effect
     on the cut-off rate, and 1-2 with accuracy over finished answers only. Extra reporting; the criteria do not change.
Effects are per 1 SD of the LM-CC variable across the dataset's programs (one version each), so datasets and settings
compare; accuracy in percentage points, reasoning tokens in % change. (Changed from "per 10 points" after the first pass:
CRUXEval's mean LM-CC is 5.7, so 10 points was far outside its range. The criteria below use only signs and p-values.)
Criteria, fixed before the results: LM-CC "reflects difficulty" only if (a) between programs it predicts accuracy beyond
code length (partial on tokens, p < 0.05, and its regression coefficient negative and significant), (b) within a program a
lower LM-CC goes with higher accuracy or fewer reasoning tokens with length controlled (p < 0.05), and (c) the length-matched
pairs agree in sign. Everything is reported per model and dataset; no result is dropped.
Output: WORK/../results/analysis.md, analysis.json"""
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from lv_common import CC_DATA, WORK, read_jsonl

OUT = os.environ.get("LV_RESULTS", os.path.join(os.path.dirname(WORK), "results"))
MAIN = "codellama_t0.67_lmcc"
BASELINES = ["codellama_tokens", "lines", "cyclomatic", "codellama_ent_total", "codellama_ent_mean"]


def partial_spearman(x, y, z):
    x, y, z = (stats.rankdata(v) for v in (x, y, z))
    rx = x - np.polyval(np.polyfit(z, x, 1), z); ry = y - np.polyval(np.polyfit(z, y, 1), z)
    r = float(np.corrcoef(rx, ry)[0, 1]); n = len(x)
    t = r * np.sqrt((n - 3) / max(1e-12, 1 - r * r))
    return r, float(2 * stats.t.sf(abs(t), n - 3))


def fe_slope(d, y, x, ctrl=None, sd=1.0):
    """Within-program slope of y on x (per sd units of x), program fixed effects by demeaning, errors clustered by program."""
    d = d.dropna(subset=[y, x] + ([ctrl] if ctrl else []))
    d = d[d.groupby("prog")[x].transform("nunique") > 1]
    if d["prog"].nunique() < 10:
        return None
    cols = [x] + ([ctrl] if ctrl else [])
    dm = d[[y] + cols].sub(d.groupby("prog")[[y] + cols].transform("mean"))
    res = sm.OLS(dm[y], dm[cols]).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["prog"])[0]})
    b, se = float(res.params[x]), float(res.bse[x])
    return {"eff": sd * b, "lo": sd * (b - 1.96 * se), "hi": sd * (b + 1.96 * se), "p": float(res.pvalues[x]), "sd": sd,
            "programs": int(d["prog"].nunique()), "versions": len(d)}


def between_slope(d, y, x, ctrl=None, sd=1.0):
    d = d.dropna(subset=[y, x] + ([ctrl] if ctrl else []))
    X = sm.add_constant(d[[x] + ([ctrl] if ctrl else [])])
    res = sm.OLS(d[y], X).fit(cov_type="HC3")
    b, se = float(res.params[x]), float(res.bse[x])
    return {"eff": sd * b, "lo": sd * (b - 1.96 * se), "hi": sd * (b + 1.96 * se), "p": float(res.pvalues[x]), "sd": sd, "programs": len(d)}


def pct(e, unit=" pts"):
    """accuracy effects in percentage points; log reasoning-token effects as % change (exp(b) - 1)."""
    if not e:
        return "n/a"
    t = (lambda v: 100 * v) if unit != "%" else (lambda v: 100 * (np.exp(v) - 1))
    return f"{t(e['eff']):+.1f}{unit} [{t(e['lo']):+.1f}, {t(e['hi']):+.1f}], p={e['p']:.3g}"


def main():
    import hashlib
    os.makedirs(OUT, exist_ok=True)
    feats = {r["code_hash"]: r for r in read_jsonl(os.path.join(WORK, "features.jsonl"))}
    q15 = os.path.join(WORK, "features_qwen15.jsonl")
    for r in feats.values():                       # s3's qwen15 LM-CC is invalid (see s3b); drop it, use s3b's if present
        for k in [k for k in r if k.startswith("qwen15_")]:
            del r[k]
    if os.path.exists(q15):
        for r in read_jsonl(q15):
            feats.get(r["code_hash"], {}).update({k: v for k, v in r.items() if k != "code_hash"})
    V = read_jsonl(os.path.join(WORK, "versions.jsonl"))
    rows = []
    for v in V:
        f = feats.get(hashlib.sha1(v["code"].encode()).hexdigest(), {})
        r = {"set": v["set"], "prog": v["prog"], "version": v["version"], **{k: f.get(k) for k in f if k != "code_hash"}}
        for tau in (0.5, 0.67, 1.0):
            b, dpt = f.get(f"codellama_t{tau}_branch"), f.get(f"codellama_t{tau}_depth")
            if b is not None:
                for a in (0.5, 1.0):
                    r[f"codellama_t{tau}_a{a}"] = a * b + (1 - a) * dpt
        rows.append(r)
    F = pd.DataFrame(rows)
    S = []
    for f in sorted(os.listdir(WORK)):
        if f.startswith("solve_") and f.endswith(".jsonl"):
            S += read_jsonl(os.path.join(WORK, f))
    S = pd.DataFrame(S)
    S["correct_fin"] = S["correct"].astype(float).where(S["finish"] != "length")       # NaN for cut-off answers
    agg = S.groupby(["set", "prog", "version", "model"]).agg(acc=("correct", "mean"), acc_fin=("correct_fin", "mean"), rtok=("reasoning_tokens", "mean"),
                                                              cut=("finish", lambda s: float((s == "length").mean())), n=("correct", "size")).reset_index()
    agg["log_rtok"] = np.log(agg["rtok"].clip(lower=1))
    D = agg.merge(F, on=["set", "prog", "version"], how="left")
    D["log_tok"] = np.log(D["codellama_tokens"].astype(float))
    lmcc_vars = [MAIN, "codellama_t0.5_lmcc", "codellama_t1.0_lmcc", "codellama_t0.67_a0.5", "codellama_t0.67_a1.0", "qwen15_t0.67_lmcc"]

    md, js = ["# Does LM-CC reflect how hard code is for an LLM?\n"], {}
    # 0. our LM-CC vs the CodeContests study's scores of the same programs (same code, same settings: should agree)
    ref = {}
    for run in ("data_large", "data_heldout"):
        if not os.path.exists(os.path.join(CC_DATA, run, "lmcc.jsonl")):   # lab-only reference data; skipped elsewhere
            continue
        for r in read_jsonl(os.path.join(CC_DATA, run, "lmcc.jsonl")):
            if r["style"] == "orig" and r["lmcc"] is not None:
                ref[f"{run}:{r['id']}"] = r["lmcc"]
    o = F[(F["set"] == "cc") & (F["version"] == "orig")]
    pairs = [(ref[p], x) for p, x in zip(o["prog"], o[MAIN]) if p in ref and x is not None]
    if pairs:
        a, b = np.array(pairs).T
        js["check_vs_codecontests_study"] = {"n": len(pairs), "max_abs_diff": float(np.abs(a - b).max()), "spearman": float(stats.spearmanr(a, b).statistic)}
        md.append(f"Check: our LM-CC of the {len(pairs)} CodeContests originals vs the CodeContests study's scores: "
                  f"max difference {np.abs(a - b).max():.3f}, Spearman {stats.spearmanr(a, b).statistic:.3f}.\n")

    # versions overview
    md += ["## Versions\n", "| Set | version | programs | mean LM-CC | mean code tokens | " +
           " | ".join(f"acc {m} | reasoning tok {m} | cut off {m}" for m in sorted(D["model"].unique())) + " |",
           "|---|---|---|---|---|" + "---|---|---|" * D["model"].nunique()]
    for (s, v), g in D.groupby(["set", "version"]):
        cells = []
        for m in sorted(D["model"].unique()):
            gm = g[g["model"] == m]
            cells.append(f"{gm['acc'].mean():.3f} | {gm['rtok'].mean():.0f} | {gm['cut'].mean():.1%}" if len(gm) else "– | – | –")
        first = g.drop_duplicates("prog")
        md.append(f"| {s} | {v} | {first['prog'].nunique()} | {first[MAIN].mean():.1f} | {first['codellama_tokens'].mean():.0f} | " + " | ".join(cells) + " |")

    # 0b. the fixed Qwen-1.5B LM-CC should track CodeLlama's (both are entropy-based block trees of the same code)
    if "qwen15_t0.67_lmcc" in F:
        q = F.drop_duplicates(["set", "prog", "version"]).dropna(subset=[MAIN, "qwen15_t0.67_lmcc"])
        rq = {st: float(stats.spearmanr(g[MAIN], g["qwen15_t0.67_lmcc"]).statistic) for st, g in q.groupby("set")}
        js["check_qwen15_vs_codellama"] = rq
        md.append("Check: LM-CC with Qwen2.5-Coder-1.5B vs CodeLlama as the entropy model, Spearman over all versions: " +
                  ", ".join(f"{'CRUXEval' if k == 'crux' else 'CodeContests'} {v:.2f}" for k, v in rq.items()) + ".\n")

    js["between"], js["within"], js["pairs"], js["robust"], js["verdict"] = {}, {}, {}, {}, {}
    for s, base_version in (("crux", "norm"), ("cc", "orig")):
        for m in sorted(D["model"].unique()):
            d = D[(D["set"] == s) & (D["model"] == m)]
            if not len(d):
                continue
            key = f"{s}/{m}"
            b = d[d["version"] == base_version].dropna(subset=[MAIN])
            sds = {lv: float(b[lv].astype(float).std()) for lv in lmcc_vars if lv in b and b[lv].notna().sum() > 2}
            sd = sds[MAIN]
            # 1. between programs
            tab = {}
            for metric in [MAIN] + BASELINES:
                tab[metric] = {}
                for y in ("acc", "log_rtok"):
                    x = b[metric].astype(float).values; yy = b[y].values
                    r0 = stats.spearmanr(x, yy)
                    rp = partial_spearman(x, yy, b["codellama_tokens"].astype(float).values) if metric != "codellama_tokens" else (np.nan, np.nan)
                    tab[metric][y] = {"spearman": [float(r0.statistic), float(r0.pvalue)], "partial_tokens": list(rp)}
            reg = {y: between_slope(b, y, MAIN, "log_tok", sd) for y in ("acc", "log_rtok")}
            reg_raw = {y: between_slope(b, y, MAIN, None, sd) for y in ("acc", "log_rtok")}
            js["between"][key] = {"n": len(b), "metrics": tab, "per_sd_given_length": reg, "per_sd_raw": reg_raw, "sd": sd}
            # 2. within a program
            w = {y: {"raw": fe_slope(d, y, MAIN, None, sd), "given_length": fe_slope(d, y, MAIN, "log_tok", sd)} for y in ("acc", "log_rtok")}
            js["within"][key] = w
            # 3. length-matched pairs
            diffs = defaultdict(list)
            for p, g in d.groupby("prog"):
                g = g.dropna(subset=[MAIN, "codellama_tokens"]).to_dict("records")
                for i in range(len(g)):
                    for j in range(i + 1, len(g)):
                        lo, hi = sorted((g[i], g[j]), key=lambda r: r[MAIN])
                        if hi[MAIN] - lo[MAIN] >= 3 and abs(hi["codellama_tokens"] - lo["codellama_tokens"]) < 0.05 * max(hi["codellama_tokens"], lo["codellama_tokens"]):
                            diffs["prog"].append(p); diffs["gap"].append(hi[MAIN] - lo[MAIN])
                            diffs["acc"].append(lo["acc"] - hi["acc"]); diffs["log_rtok"].append(lo["log_rtok"] - hi["log_rtok"])
            if diffs["acc"]:
                pp = pd.DataFrame(diffs).groupby("prog").mean()       # one value per program
                res = {"programs": len(pp), "median_gap": float(pp["gap"].median())}
                for y in ("acc", "log_rtok"):
                    x = pp[y].values
                    bs = np.random.default_rng(0).choice(x, (10000, len(x))).mean(1)
                    res[y] = {"mean": float(x.mean()), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)),
                              "p": float(stats.wilcoxon(x).pvalue) if np.any(x != 0) and len(x) > 5 else None}
                js["pairs"][key] = res
            # 4. robustness
            js["robust"][key] = {lv: {"between_acc": between_slope(b.dropna(subset=[lv]), "acc", lv, "log_tok", sds[lv]),
                                      "within_acc": fe_slope(d, "acc", lv, "log_tok", sds[lv]),
                                      "within_rtok": fe_slope(d, "log_rtok", lv, "log_tok", sds[lv])}
                                 for lv in lmcc_vars if lv in sds}
            # 5. truncation
            tr = {"cut_rate": float(d["cut"].mean()),
                  "within_cut": fe_slope(d, "cut", MAIN, "log_tok", sd),
                  "between_cut": between_slope(b, "cut", MAIN, "log_tok", sd),
                  "between_acc_finished": between_slope(b.dropna(subset=["acc_fin"]), "acc_fin", MAIN, "log_tok", sd),
                  "within_acc_finished": fe_slope(d, "acc_fin", MAIN, "log_tok", sd)}
            js.setdefault("truncation", {})[key] = tr
            # criteria, as fixed in the docstring
            pa, ra = tab[MAIN]["acc"]["partial_tokens"], reg["acc"]
            ca = bool(pa[0] < 0 and pa[1] < 0.05 and ra["eff"] < 0 and ra["p"] < 0.05)
            wa, wr = w["acc"]["given_length"], w["log_rtok"]["given_length"]
            cb = bool((wa and wa["eff"] < 0 and wa["p"] < 0.05) or (wr and wr["eff"] > 0 and wr["p"] < 0.05))
            q = js["pairs"].get(key)
            if not q or q["programs"] < 10:
                cc = None
            else:
                cc = bool(q["acc"]["mean"] >= 0 and q["log_rtok"]["mean"] <= 0 and (q["acc"]["mean"] > 0 or q["log_rtok"]["mean"] < 0))
            js["verdict"][key] = {"a_between_beyond_length": ca, "b_within_given_length": cb, "c_length_matched_pairs": cc}

            md += [f"\n## {'CRUXEval' if s == 'crux' else 'CodeContests'}, {m}\n",
                   f"**1. Between programs** ({len(b)} programs, version `{base_version}`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.\n",
                   "| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |", "|---|---|---|---|---|"]
            for metric, t in tab.items():
                f_ = lambda q: "–" if q is None or not np.isfinite(q[0]) else f"{q[0]:+.2f} ({'p<.001' if q[1] < .001 else f'p={q[1]:.3f}'})"
                md.append(f"| {metric} | {f_(t['acc']['spearman'])} | {f_(t['acc']['partial_tokens'])} | {f_(t['log_rtok']['spearman'])} | {f_(t['log_rtok']['partial_tokens'])} |")
            md += ["", f"| Per 1 SD of LM-CC ({sd:.1f} points) | accuracy | reasoning tokens (% change) |", "|---|---|---|",
                   f"| between programs, raw | {pct(reg_raw['acc'])} | {pct(reg_raw['log_rtok'], unit='%')} |",
                   f"| between programs, given length | {pct(reg['acc'])} | {pct(reg['log_rtok'], unit='%')} |",
                   f"| within a program, raw | {pct(w['acc']['raw'])} | {pct(w['log_rtok']['raw'], unit='%')} |",
                   f"| within a program, given length | {pct(w['acc']['given_length'])} | {pct(w['log_rtok']['given_length'], unit='%')} |"]
            if key in js["pairs"] and js["pairs"][key]["programs"] < 10:
                md.append(f"\n**3. Length-matched pairs**: only {js['pairs'][key]['programs']} programs have a pair (tokens within 5%, "
                          "LM-CC 3+ apart): too few to test.")
            elif key not in js["pairs"]:
                md.append("\n**3. Length-matched pairs**: none: too few to test.")
            else:
                q = js["pairs"][key]
                md.append(f"\n**3. Length-matched pairs** ({q['programs']} programs, median LM-CC gap {q['median_gap']:.1f}): "
                          f"accuracy low − high {100 * q['acc']['mean']:+.1f} pts [{100 * q['acc']['lo']:+.1f}, {100 * q['acc']['hi']:+.1f}]; "
                          f"reasoning tokens {100 * q['log_rtok']['mean']:+.1f}% [{100 * q['log_rtok']['lo']:+.1f}, {100 * q['log_rtok']['hi']:+.1f}].")
            md += ["\n**4. Robustness** (per 1 SD of each setting, given length):\n", "| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |", "|---|---|---|---|---|"]
            for lv, r in js["robust"][key].items():
                md.append(f"| {lv} | {sds[lv]:.1f} | {pct(r['between_acc'])} | {pct(r['within_acc'])} | {pct(r['within_rtok'], unit='%')} |")
            if tr["cut_rate"] > 0:
                md += [f"\n**5. Truncation** ({tr['cut_rate']:.1%} of answers hit the token cap; per 1 SD of LM-CC, given length):\n",
                       "| | between programs | within a program |", "|---|---|---|",
                       f"| cut-off rate | {pct(tr['between_cut'])} | {pct(tr['within_cut'])} |",
                       f"| accuracy, finished answers only | {pct(tr['between_acc_finished'])} | {pct(tr['within_acc_finished'])} |"]
            v = js["verdict"][key]
            yn = lambda z: "not testable" if z is None else ("**met**" if z else "not met")
            md.append(f"\n**Criteria**: (a) predicts accuracy beyond length between programs: {yn(v['a_between_beyond_length'])}; "
                      f"(b) lower LM-CC easier within a program, length controlled: {yn(v['b_within_given_length'])}; "
                      f"(c) length-matched pairs agree: {yn(v['c_length_matched_pairs'])}.")
    md += ["\n## Summary of the pre-stated criteria\n", "| Dataset / model | (a) between, beyond length | (b) within, length controlled | (c) length-matched pairs |", "|---|---|---|---|"]
    for key, v in js["verdict"].items():
        yn = lambda z: "not testable" if z is None else ("met" if z else "not met")
        md.append(f"| {key} | {yn(v['a_between_beyond_length'])} | {yn(v['b_within_given_length'])} | {yn(v['c_length_matched_pairs'])} |")
    open(os.path.join(OUT, "analysis.md"), "w").write("\n".join(md) + "\n")
    json.dump(js, open(os.path.join(OUT, "analysis.json"), "w"), indent=2, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
