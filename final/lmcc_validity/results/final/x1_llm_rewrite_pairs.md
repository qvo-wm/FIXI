# Exploratory: LLM "predictable" vs "convoluted" rewrites (not a pre-stated test)

Added after the version table showed llm_low with higher accuracy than llm_high at the same mean LM-CC. Script:
`scripts/x1_llm_rewrite_pairs.py`. CodeContests programs with all three versions (orig, llm_low, llm_high): **133**.
Paired by program; 95% bootstrap CIs; differences are first minus second.

Mean LM-CC: orig 30.8, llm_low 30.2, llm_high 29.1. Mean code tokens: orig 261, llm_low 276, llm_high 239.
So by LM-CC the "convoluted" rewrites are slightly *simpler* than the "predictable" ones, and they are shorter.

| Model | comparison | accuracy (points) | reasoning tokens |
|---|---|---|---|
| Qwen2.5-Coder-7B | predictable − convoluted | +1.1 [−4.9, +7.5] | −7.7% [−12.3, −2.9] |
| Qwen2.5-Coder-7B | predictable − original | −3.0 [−8.3, +2.3] | −3.0% [−8.3, +2.9] |
| Qwen2.5-Coder-7B | original − convoluted | +4.1 [−1.9, +10.2] | −4.9% [−10.5, +0.9] |
| R1-Distill-7B | predictable − convoluted | +2.1 [−2.1, +6.4] | −9.2% [−16.5, −1.5] |
| R1-Distill-7B | predictable − original | +2.1 [−2.3, +6.4] | −9.6% [−16.6, −2.3] |
| R1-Distill-7B | original − convoluted | +0.0 [−4.1, +4.1] | +0.4% [−7.0, +8.1] |
| Qwen3-8B | predictable − convoluted | **+4.7 [+1.5, +8.1]** | −10.8% [−16.1, −5.5] |
| Qwen3-8B | predictable − original | +1.5 [−1.7, +4.9] | −8.2% [−13.9, −2.2] |
| Qwen3-8B | original − convoluted | +3.2 [−0.4, +6.8] | −2.8% [−7.8, +2.8] |

Reading: the large accuracy gap in the version table (0.346 vs 0.291; 0.200 vs 0.154) was mostly selection: the two kinds
of rewrite survived the checks on different programs. On the same programs accuracy differences are small and, except
for Qwen3-8B (predictable vs convoluted, +4.7 points), not significant, but the "predictable" rewrites need 8-11% fewer
reasoning tokens, although they are longer and LM-CC rates
them as no simpler. Whatever made them easier, LM-CC does not register it.
