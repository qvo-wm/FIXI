"""Second trial. Rule fixed in advance: go if at least half of the codebases have a valid rewrite whose code-only LM-CC is more than 5% lower.
trial_old = first prompts, trial_aim = LM-CC prompts (both Qwen, 16 tries per codebase), trial_gpt = ChatGPT replies.  python prop/trial2_report.py SCORES.json..."""
import sys, json, numpy as np
for nm, f in [(f.split("scores_code_")[-1].removesuffix(".json"), f) for f in sys.argv[1:]]:
    S = json.load(open(f)); r = lambda c, k, q="lmcc": 100 * (S[c][k][q] / S[c]["orig"][q] - 1); n = len(S); print(f"\n{nm}: {sum(len(v) - 1 for v in S.values())} valid rewrites, {n} codebases")
    for s in ("names", "control", "decompose", "combined"):
        R = [(c, k) for c in S for k in S[c] if k.split("#")[0] == s]; d = [r(*x) for x in R]
        if d: print(f"  {s:10s} {len(d):3d} rewrites, {len({c for c, _ in R}):2d} codebases | lower {np.mean([x < 0 for x in d]):4.0%}  more than 5% lower {np.mean([x < -5 for x in d]):4.0%} | typical score {np.median(d):+5.1f}%  length {np.median([r(c, k, 'toks') for c, k in R]):+5.1f}%")
    B = {c: min([r(c, k) for k in S[c] if k != "orig"], default=0) for c in S}; w = sum(x < -5 for x in B.values()); print(f"  best rewrite per codebase: typical {np.median(list(B.values())):+.1f}%;  more than 5% lower for {w}/{n} codebases;  DECISION {'GO' if 2 * w >= n else 'NO-GO'}")
    print("  SFT examples more than 5% lower:", sum(r(c, k) < -5 for c in S for k in S[c]), "| pairs differing by more than 5%:", sum(abs(r(c, a) - r(c, b)) > 5 for c in S for a in S[c] for b in S[c] if a < b))
