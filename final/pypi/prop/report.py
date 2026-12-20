"""Final comparison on the 60 test codebases, fixed before any result was seen.
RQ1: valid rewrites and code-only LM-CC change vs the original (an invalid rewrite counts as the original: 0 change)
RQ2/3: pass rate per task kind and solver, change vs the original in points, 95% bootstrap over codebases
python prop/report.py SCORES.json WHY.json [USEFUL_RESULTS.json ...]"""
import sys, json, random, statistics as st, collections
M = ["readable", "lmcc_prompt", "sft", "sft_dpo", "sft_ext"]
def boot(xs, n=5000):
    r = random.Random(0); m = sorted(st.mean(r.choices(xs, k=len(xs))) for _ in range(n)); return st.mean(xs), m[int(.025 * n)], m[int(.975 * n)]
def rq1(S, W, methods=None):
    global M; M = methods or M
    print(f"RQ1: code-only LM-CC vs the original, {len(S)} codebases (invalid rewrite = original, 0% change)")
    print(f"{'method':12s} {'valid':>6s} {'lower':>6s} {'>5% lower':>9s}  mean change [95% CI]     median")
    for m in M:
        if m not in W: continue
        ch = [(S[c][m]["lmcc"] / S[c]["orig"]["lmcc"] - 1) * 100 if m in S[c] else 0.0 for c in W[m]]; a, lo, hi = boot(ch)
        print(f"{m:12s} {sum(w == 'ok' for w in W[m].values()):>3d}/{len(W[m])} {sum(x < 0 for x in ch):>6d} {sum(x < -5 for x in ch):>9d}  {a:+6.1f}% [{lo:+.1f}, {hi:+.1f}]   {st.median(ch):+.1f}%")
    for m in M:
        if m in W: print(f"  {m:12s} why invalid: {dict(collections.Counter(w for w in W[m].values() if w != 'ok'))}")
def rq2(R, name, methods=None):
    global M; M = methods or M
    print(f"\n{name}: pass rate on each version, change vs the original in points [95% CI over codebases]")
    for k in ("feature", "predict", "bugfix"):
        P = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in R:
            if r["kind"] == k: P[r["cb"]][r["version"]] += [x == "pass" for x in r["res"]]
        rate = lambda c, v: st.mean(P[c][v]) if P[c][v] else None; cbs = sorted(P)
        o = [rate(c, "orig") for c in cbs if rate(c, "orig") is not None]
        if not o: continue
        print(f"  {k:8s} original {100 * st.mean(o):5.1f}%  ({len(o)} codebases)")
        for m in M:
            d = [(rate(c, m) - rate(c, "orig")) * 100 for c in cbs if rate(c, m) is not None and rate(c, "orig") is not None]
            if d: a, lo, hi = boot(d); print(f"  {'':8s} {m:12s} {a:+5.1f} [{lo:+.1f}, {hi:+.1f}]  ({len(d)} codebases)")
if __name__ == "__main__":
    rq1(json.load(open(sys.argv[1])), json.load(open(sys.argv[2])))
    for f in sys.argv[3:]: rq2(json.load(open(f)), f.split("/")[-1].removesuffix(".json"))
