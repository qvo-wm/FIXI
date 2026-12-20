# Does LM-CC reflect how hard code is for an LLM?

Check: our LM-CC of the 200 CodeContests originals vs the CodeContests study's scores: max difference 0.000, Spearman 1.000.

## Versions

| Set | version | programs | mean LM-CC | mean code tokens | acc qwen25c_7b | reasoning tok qwen25c_7b |
|---|---|---|---|---|---|---|
| cc | gen_combined | 154 | 36.6 | 347 | 0.334 | 872 |
| cc | gen_control | 150 | 29.0 | 256 | 0.327 | 954 |
| cc | gen_helper | 165 | 42.5 | 382 | 0.321 | 847 |
| cc | gen_names | 183 | 31.9 | 267 | 0.298 | 936 |
| cc | llm_high | 175 | 31.0 | 256 | 0.291 | 992 |
| cc | llm_low | 149 | 30.9 | 285 | 0.346 | 876 |
| cc | orig | 200 | 33.4 | 284 | 0.312 | 948 |
| cc | random | 194 | 36.2 | 410 | 0.291 | 1001 |
| cc | short | 194 | 35.0 | 272 | 0.291 | 967 |
| crux | norm | 799 | 5.7 | 50 | 0.616 | 283 |
| crux | random | 798 | 5.9 | 72 | 0.620 | 297 |
| crux | short | 798 | 5.8 | 48 | 0.599 | 293 |
Check: LM-CC with Qwen2.5-Coder-1.5B vs CodeLlama as the entropy model, Spearman over all versions: CodeContests 0.97, CRUXEval 0.98.


## CRUXEval, qwen25c_7b

**1. Between programs** (799 programs, version `norm`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.03 (p=0.345) | +0.10 (p=0.004) | +0.28 (p<.001) | -0.11 (p=0.001) |
| codellama_tokens | -0.11 (p=0.002) | – | +0.40 (p<.001) | – |
| lines | -0.05 (p=0.196) | +0.09 (p=0.008) | +0.30 (p<.001) | -0.11 (p=0.002) |
| cyclomatic | +0.00 (p=0.996) | +0.09 (p=0.009) | +0.18 (p<.001) | -0.11 (p=0.002) |
| codellama_ent_total | -0.10 (p=0.004) | -0.02 (p=0.556) | +0.34 (p<.001) | +0.00 (p=0.948) |
| codellama_ent_mean | +0.07 (p=0.036) | -0.01 (p=0.679) | -0.32 (p<.001) | -0.01 (p=0.873) |

| Per 1 SD of LM-CC (2.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -2.0 pts [-5.4, +1.4], p=0.253 | +23.2% [+14.6, +32.5], p=1.9e-08 |
| between programs, given length | +6.7 pts [+0.5, +12.8], p=0.0333 | -18.7% [-28.0, -8.1], p=0.000879 |
| within a program, raw | -0.7 pts [-10.7, +9.3], p=0.889 | +9.5% [-5.6, +27.1], p=0.231 |
| within a program, given length | -1.8 pts [-12.9, +9.3], p=0.751 | +12.1% [-5.0, +32.4], p=0.177 |

**3. Length-matched pairs**: only 1 programs have a pair (tokens within 5%, LM-CC 3+ apart): too few to test.

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 2.9 | +6.7 pts [+0.5, +12.8], p=0.0333 | -1.8 pts [-12.9, +9.3], p=0.751 | +12.1% [-5.0, +32.4], p=0.177 |
| codellama_t0.5_lmcc | 3.0 | +6.1 pts [+0.1, +12.2], p=0.0474 | +1.1 pts [-11.6, +13.9], p=0.861 | +7.9% [-7.1, +25.3], p=0.318 |
| codellama_t1.0_lmcc | 2.7 | +5.9 pts [-0.1, +11.9], p=0.053 | -2.1 pts [-10.4, +6.2], p=0.62 | +25.4% [+8.7, +44.7], p=0.0019 |
| codellama_t0.67_a0.5 | 4.2 | +5.9 pts [+0.0, +11.7], p=0.049 | -0.6 pts [-10.9, +9.8], p=0.912 | +10.5% [-5.1, +28.7], p=0.2 |
| codellama_t0.67_a1.0 | 2.1 | +7.6 pts [+1.2, +14.1], p=0.021 | -3.7 pts [-15.7, +8.4], p=0.55 | +14.5% [-5.0, +38.0], p=0.155 |
| qwen15_t0.67_lmcc | 2.8 | +8.1 pts [+2.0, +14.1], p=0.0093 | +1.7 pts [-7.4, +10.8], p=0.718 | +18.8% [-0.5, +41.9], p=0.0572 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: not testable.

## CodeContests, qwen25c_7b

**1. Between programs** (200 programs, version `orig`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.30 (p<.001) | -0.08 (p=0.263) | +0.14 (p=0.051) | +0.01 (p=0.867) |
| codellama_tokens | -0.31 (p<.001) | – | +0.15 (p=0.029) | – |
| lines | -0.25 (p<.001) | +0.09 (p=0.203) | +0.12 (p=0.100) | -0.07 (p=0.348) |
| cyclomatic | -0.20 (p=0.004) | +0.05 (p=0.459) | +0.08 (p=0.286) | -0.06 (p=0.373) |
| codellama_ent_total | -0.35 (p<.001) | -0.16 (p=0.022) | +0.16 (p=0.020) | +0.06 (p=0.396) |
| codellama_ent_mean | +0.09 (p=0.197) | -0.13 (p=0.062) | -0.07 (p=0.325) | +0.03 (p=0.653) |

| Per 1 SD of LM-CC (16.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -10.0 pts [-15.9, -4.0], p=0.001 | +3.3% [-3.0, +10.1], p=0.311 |
| between programs, given length | -0.4 pts [-12.0, +11.1], p=0.94 | -7.9% [-16.9, +2.2], p=0.12 |
| within a program, raw | -1.2 pts [-3.6, +1.2], p=0.326 | -0.5% [-3.6, +2.8], p=0.78 |
| within a program, given length | -0.2 pts [-4.0, +3.7], p=0.932 | -3.4% [-7.8, +1.3], p=0.155 |

**3. Length-matched pairs** (133 programs, median LM-CC gap 5.4): accuracy low − high +0.9 pts [-3.7, +5.5]; reasoning tokens +6.3% [+1.3, +11.2].

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 16.9 | -0.4 pts [-12.0, +11.1], p=0.94 | -0.2 pts [-4.0, +3.7], p=0.932 | -3.4% [-7.8, +1.3], p=0.155 |
| codellama_t0.5_lmcc | 17.8 | +0.6 pts [-10.8, +12.0], p=0.914 | +0.5 pts [-3.2, +4.3], p=0.777 | -4.3% [-8.9, +0.5], p=0.0762 |
| codellama_t1.0_lmcc | 14.9 | -3.2 pts [-13.9, +7.5], p=0.557 | -0.8 pts [-4.4, +2.8], p=0.656 | -1.1% [-5.4, +3.4], p=0.635 |
| codellama_t0.67_a0.5 | 26.8 | +0.4 pts [-10.8, +11.7], p=0.938 | -0.4 pts [-4.3, +3.5], p=0.856 | -2.9% [-7.5, +1.8], p=0.223 |
| codellama_t0.67_a1.0 | 10.6 | -2.4 pts [-13.9, +9.1], p=0.685 | +0.2 pts [-3.3, +3.7], p=0.913 | -3.8% [-8.0, +0.5], p=0.0854 |
| qwen15_t0.67_lmcc | 16.7 | +1.3 pts [-10.4, +13.0], p=0.823 | -0.8 pts [-4.8, +3.2], p=0.696 | +0.7% [-4.4, +6.1], p=0.787 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: not met.

## Summary of the pre-stated criteria

| Dataset / model | (a) between, beyond length | (b) within, length controlled | (c) length-matched pairs |
|---|---|---|---|
| crux/qwen25c_7b | not met | not met | not testable |
| cc/qwen25c_7b | not met | not met | not met |
