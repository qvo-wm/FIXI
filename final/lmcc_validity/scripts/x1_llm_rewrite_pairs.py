"""Exploratory (not pre-stated, added after seeing the version table): LLM "predictable" (llm_low) vs "convoluted" (llm_high)
rewrites vs the original, on the CodeContests programs that have all three, per model; paired bootstrap 95% CIs."""
import json, hashlib, collections
import numpy as np
import os
W = os.environ.get("LV_WORK", "/home/qvo/lmcc_validity/work")
F = {r["code_hash"]: r for r in map(json.loads, open(f"{W}/features.jsonl"))}
V = {(v["prog"], v["version"]): v for v in map(json.loads, open(f"{W}/versions.jsonl")) if v["set"] == "cc"}
lm = {k: F[hashlib.sha1(v["code"].encode()).hexdigest()]["codellama_t0.67_lmcc"] for k, v in V.items()}
tk = {k: F[hashlib.sha1(v["code"].encode()).hexdigest()]["codellama_tokens"] for k, v in V.items()}
progs = sorted({p for p, ver in V if (p, "llm_low") in V and (p, "llm_high") in V})
print("programs with orig, llm_low and llm_high:", len(progs))
print("mean LM-CC orig %.1f low %.1f high %.1f | tokens orig %.0f low %.0f high %.0f" % tuple(
    [np.mean([d[(p, x)] for p in progs]) for d in (lm, tk) for x in ("orig", "llm_low", "llm_high")]))
rng = np.random.default_rng(0)
import glob
for m in ("qwen25c_7b", "r1_7b", "qwen3_8b"):
    acc = collections.defaultdict(list); rt = collections.defaultdict(list)
    for r in (json.loads(l) for f in sorted(glob.glob(f"{W}/solve_{m}*.jsonl")) for l in open(f)):
        if r["set"] == "cc":
            acc[(r["prog"], r["version"])].append(r["correct"]); rt[(r["prog"], r["version"])].append(r["reasoning_tokens"])
    for a, b in (("llm_low", "llm_high"), ("llm_low", "orig"), ("orig", "llm_high")):
        d = np.array([np.mean(acc[(p, a)]) - np.mean(acc[(p, b)]) for p in progs])
        lr = np.array([np.log(np.mean(rt[(p, a)])) - np.log(np.mean(rt[(p, b)])) for p in progs])
        bs = rng.choice(len(progs), (10000, len(progs)))
        ci = np.percentile(d[bs].mean(1), [2.5, 97.5]); cr = np.percentile(lr[bs].mean(1), [2.5, 97.5])
        print(f"{m:11s} {a:8s} - {b:8s}: accuracy {100*d.mean():+.1f} pts [{100*ci[0]:+.1f}, {100*ci[1]:+.1f}]; "
              f"reasoning {100*(np.exp(lr.mean())-1):+.1f}% [{100*(np.exp(cr[0])-1):+.1f}, {100*(np.exp(cr[1])-1):+.1f}]")
