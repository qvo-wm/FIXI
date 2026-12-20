# Does LM-CC reflect how hard code is for an LLM?

Check: our LM-CC of the 200 CodeContests originals vs the CodeContests study's scores: max difference 0.000, Spearman 1.000.

## Versions

| Set | version | programs | mean LM-CC | mean code tokens | acc qwen25c_7b | reasoning tok qwen25c_7b | cut off qwen25c_7b | acc qwen3_8b | reasoning tok qwen3_8b | cut off qwen3_8b | acc r1_7b | reasoning tok r1_7b | cut off r1_7b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cc | gen_combined | 154 | 36.6 | 347 | 0.334 | 872 | 10.1% | 0.657 | 4799 | 29.5% | 0.161 | 3771 | 22.6% |
| cc | gen_control | 150 | 29.0 | 256 | 0.327 | 954 | 11.7% | 0.618 | 4988 | 32.8% | 0.185 | 3987 | 24.0% |
| cc | gen_helper | 165 | 42.5 | 382 | 0.321 | 847 | 7.9% | 0.636 | 4834 | 31.5% | 0.145 | 3770 | 19.8% |
| cc | gen_names | 183 | 31.9 | 267 | 0.298 | 936 | 10.4% | 0.626 | 4917 | 32.0% | 0.161 | 3739 | 20.2% |
| cc | llm_high | 175 | 31.0 | 256 | 0.291 | 992 | 12.0% | 0.603 | 5040 | 34.1% | 0.154 | 3814 | 21.1% |
| cc | llm_low | 149 | 30.9 | 285 | 0.346 | 876 | 9.1% | 0.701 | 4335 | 24.8% | 0.200 | 3225 | 15.4% |
| cc | orig | 200 | 33.4 | 284 | 0.312 | 948 | 10.5% | 0.610 | 5048 | 34.0% | 0.149 | 3955 | 23.0% |
| cc | random | 194 | 36.2 | 410 | 0.291 | 1001 | 12.1% | 0.591 | 4997 | 33.0% | 0.121 | 4056 | 22.0% |
| cc | short | 194 | 35.0 | 272 | 0.291 | 967 | 9.3% | 0.603 | 5020 | 32.7% | 0.156 | 3892 | 22.3% |
| crux | norm | 799 | 5.7 | 50 | 0.616 | 283 | 1.1% | 0.867 | 1931 | 3.9% | 0.397 | 1198 | 2.0% |
| crux | random | 798 | 5.9 | 72 | 0.620 | 297 | 1.0% | 0.869 | 1918 | 3.3% | 0.336 | 1236 | 2.1% |
| crux | short | 798 | 5.8 | 48 | 0.599 | 293 | 0.4% | 0.877 | 2028 | 4.0% | 0.348 | 1309 | 3.0% |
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

**5. Truncation** (0.8% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | -1.0 pts [-2.1, -0.0], p=0.048 | -1.5 pts [-6.1, +3.1], p=0.526 |
| accuracy, finished answers only | +6.1 pts [-0.1, +12.2], p=0.0534 | -2.7 pts [-13.9, +8.5], p=0.639 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: not testable.

## CRUXEval, qwen3_8b

**1. Between programs** (799 programs, version `norm`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.02 (p=0.521) | +0.07 (p=0.039) | +0.19 (p<.001) | -0.13 (p<.001) |
| codellama_tokens | -0.07 (p=0.034) | – | +0.31 (p<.001) | – |
| lines | -0.03 (p=0.324) | +0.06 (p=0.091) | +0.20 (p<.001) | -0.14 (p<.001) |
| cyclomatic | +0.01 (p=0.869) | +0.07 (p=0.041) | +0.10 (p=0.004) | -0.14 (p<.001) |
| codellama_ent_total | -0.06 (p=0.071) | -0.00 (p=0.959) | +0.26 (p<.001) | +0.00 (p=0.940) |
| codellama_ent_mean | +0.06 (p=0.068) | +0.01 (p=0.783) | -0.24 (p<.001) | +0.00 (p=0.982) |

| Per 1 SD of LM-CC (2.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -0.1 pts [-2.1, +2.0], p=0.94 | +19.2% [+12.4, +26.3], p=3.43e-09 |
| between programs, given length | +4.9 pts [+1.2, +8.6], p=0.00906 | -13.7% [-22.3, -4.2], p=0.0057 |
| within a program, raw | +0.5 pts [-5.6, +6.7], p=0.865 | -2.1% [-9.0, +5.2], p=0.559 |
| within a program, given length | +3.4 pts [-3.2, +10.0], p=0.309 | +3.0% [-4.9, +11.6], p=0.466 |

**3. Length-matched pairs**: only 1 programs have a pair (tokens within 5%, LM-CC 3+ apart): too few to test.

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 2.9 | +4.9 pts [+1.2, +8.6], p=0.00906 | +3.4 pts [-3.2, +10.0], p=0.309 | +3.0% [-4.9, +11.6], p=0.466 |
| codellama_t0.5_lmcc | 3.0 | +4.0 pts [+0.4, +7.7], p=0.0299 | -0.0 pts [-5.5, +5.4], p=0.99 | -3.9% [-10.4, +3.1], p=0.267 |
| codellama_t1.0_lmcc | 2.7 | +3.4 pts [-0.1, +7.0], p=0.0599 | -0.2 pts [-3.8, +3.4], p=0.93 | +0.5% [-5.1, +6.5], p=0.863 |
| codellama_t0.67_a0.5 | 4.2 | +4.7 pts [+1.2, +8.1], p=0.00781 | +2.5 pts [-3.6, +8.7], p=0.417 | +3.1% [-4.5, +11.2], p=0.438 |
| codellama_t0.67_a1.0 | 2.1 | +5.0 pts [+1.0, +9.0], p=0.0138 | +4.7 pts [-2.5, +12.0], p=0.201 | +2.9% [-5.5, +12.1], p=0.514 |
| qwen15_t0.67_lmcc | 2.8 | +3.7 pts [+0.0, +7.3], p=0.0491 | -2.3 pts [-7.5, +2.8], p=0.377 | +4.8% [-1.5, +11.5], p=0.138 |

**5. Truncation** (3.7% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | -2.8 pts [-4.7, -0.9], p=0.00382 | -3.0 pts [-7.2, +1.1], p=0.151 |
| accuracy, finished answers only | +2.2 pts [-1.2, +5.6], p=0.212 | +0.1 pts [-7.4, +7.7], p=0.974 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: not testable.

## CRUXEval, r1_7b

**1. Between programs** (799 programs, version `norm`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.02 (p=0.587) | +0.08 (p=0.020) | +0.15 (p<.001) | -0.12 (p<.001) |
| codellama_tokens | -0.08 (p=0.030) | – | +0.26 (p<.001) | – |
| lines | -0.04 (p=0.270) | +0.05 (p=0.121) | +0.16 (p<.001) | -0.14 (p<.001) |
| cyclomatic | +0.02 (p=0.526) | +0.10 (p=0.007) | +0.10 (p=0.005) | -0.10 (p=0.006) |
| codellama_ent_total | -0.01 (p=0.693) | +0.09 (p=0.008) | +0.21 (p<.001) | -0.01 (p=0.693) |
| codellama_ent_mean | +0.11 (p=0.002) | +0.08 (p=0.029) | -0.20 (p<.001) | +0.01 (p=0.883) |

| Per 1 SD of LM-CC (2.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -0.7 pts [-3.6, +2.2], p=0.622 | +13.8% [+7.1, +20.9], p=2.88e-05 |
| between programs, given length | +5.9 pts [+0.7, +11.1], p=0.026 | -14.0% [-23.0, -4.0], p=0.00733 |
| within a program, raw | -4.5 pts [-11.6, +2.5], p=0.206 | -2.7% [-12.4, +8.0], p=0.607 |
| within a program, given length | +0.8 pts [-6.3, +7.9], p=0.831 | -3.0% [-13.2, +8.6], p=0.6 |

**3. Length-matched pairs**: only 1 programs have a pair (tokens within 5%, LM-CC 3+ apart): too few to test.

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 2.9 | +5.9 pts [+0.7, +11.1], p=0.026 | +0.8 pts [-6.3, +7.9], p=0.831 | -3.0% [-13.2, +8.6], p=0.6 |
| codellama_t0.5_lmcc | 3.0 | +6.0 pts [+0.7, +11.2], p=0.0253 | -2.3 pts [-12.4, +7.9], p=0.66 | -3.8% [-15.2, +9.2], p=0.549 |
| codellama_t1.0_lmcc | 2.7 | +5.7 pts [+0.6, +10.7], p=0.0287 | -2.5 pts [-10.1, +5.1], p=0.515 | +0.5% [-10.6, +13.0], p=0.93 |
| codellama_t0.67_a0.5 | 4.2 | +5.7 pts [+0.8, +10.6], p=0.0227 | +0.4 pts [-6.5, +7.4], p=0.907 | -2.9% [-12.7, +8.0], p=0.586 |
| codellama_t0.67_a1.0 | 2.1 | +5.8 pts [+0.3, +11.3], p=0.0375 | +1.3 pts [-6.0, +8.7], p=0.722 | -3.0% [-14.0, +9.5], p=0.627 |
| qwen15_t0.67_lmcc | 2.8 | +4.8 pts [-0.3, +10.0], p=0.0666 | -2.8 pts [-10.1, +4.5], p=0.45 | -1.5% [-10.5, +8.3], p=0.749 |

**5. Truncation** (2.4% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | -0.6 pts [-1.9, +0.6], p=0.308 | -3.0 pts [-6.2, +0.3], p=0.076 |
| accuracy, finished answers only | +6.0 pts [+0.7, +11.2], p=0.025 | +0.7 pts [-6.5, +7.9], p=0.844 |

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

**5. Truncation** (10.4% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | -0.4 pts [-5.4, +4.5], p=0.867 | -0.9 pts [-3.6, +1.8], p=0.497 |
| accuracy, finished answers only | +0.3 pts [-11.8, +12.5], p=0.956 | -1.2 pts [-5.6, +3.1], p=0.575 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: not met.

## CodeContests, qwen3_8b

**1. Between programs** (200 programs, version `orig`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.35 (p<.001) | -0.08 (p=0.257) | +0.41 (p<.001) | +0.08 (p=0.276) |
| codellama_tokens | -0.37 (p<.001) | – | +0.43 (p<.001) | – |
| lines | -0.32 (p<.001) | +0.06 (p=0.433) | +0.37 (p<.001) | -0.08 (p=0.252) |
| cyclomatic | -0.24 (p<.001) | +0.07 (p=0.341) | +0.29 (p<.001) | -0.06 (p=0.367) |
| codellama_ent_total | -0.37 (p<.001) | -0.08 (p=0.246) | +0.43 (p<.001) | +0.10 (p=0.153) |
| codellama_ent_mean | +0.20 (p=0.004) | -0.03 (p=0.635) | -0.24 (p<.001) | +0.04 (p=0.611) |

| Per 1 SD of LM-CC (16.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -12.7 pts [-18.7, -6.6], p=3.98e-05 | +28.2% [+14.7, +43.3], p=1.25e-05 |
| between programs, given length | -2.9 pts [-14.3, +8.6], p=0.625 | -1.0% [-19.7, +22.2], p=0.928 |
| within a program, raw | -0.6 pts [-2.4, +1.1], p=0.492 | +4.0% [+0.4, +7.8], p=0.0283 |
| within a program, given length | -0.6 pts [-2.8, +1.6], p=0.592 | +4.7% [+0.5, +9.0], p=0.0274 |

**3. Length-matched pairs** (133 programs, median LM-CC gap 5.4): accuracy low − high +0.7 pts [-2.5, +4.1]; reasoning tokens -2.3% [-6.7, +1.9].

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 16.9 | -2.9 pts [-14.3, +8.6], p=0.625 | -0.6 pts [-2.8, +1.6], p=0.592 | +4.7% [+0.5, +9.0], p=0.0274 |
| codellama_t0.5_lmcc | 17.8 | -2.4 pts [-13.8, +9.0], p=0.678 | -0.1 pts [-2.3, +2.0], p=0.892 | +4.1% [+0.0, +8.3], p=0.0494 |
| codellama_t1.0_lmcc | 14.9 | -2.2 pts [-13.2, +8.8], p=0.695 | -1.1 pts [-3.3, +1.2], p=0.355 | +4.9% [+0.7, +9.4], p=0.0222 |
| codellama_t0.67_a0.5 | 26.8 | -1.9 pts [-12.8, +9.0], p=0.734 | -0.6 pts [-2.8, +1.6], p=0.616 | +4.4% [+0.2, +8.9], p=0.0408 |
| codellama_t0.67_a1.0 | 10.6 | -4.7 pts [-16.9, +7.5], p=0.451 | -0.6 pts [-2.7, +1.5], p=0.571 | +4.7% [+0.8, +8.7], p=0.0183 |
| qwen15_t0.67_lmcc | 16.7 | +1.0 pts [-10.2, +12.2], p=0.866 | -0.8 pts [-3.4, +1.9], p=0.575 | +6.6% [+1.2, +12.4], p=0.0171 |

**5. Truncation** (31.8% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | +2.9 pts [-8.2, +14.0], p=0.61 | +1.2 pts [-1.0, +3.4], p=0.277 |
| accuracy, finished answers only | -0.4 pts [-7.3, +6.5], p=0.903 | +0.4 pts [-2.3, +3.1], p=0.794 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: **met**; (c) length-matched pairs agree: **met**.

## CodeContests, r1_7b

**1. Between programs** (200 programs, version `orig`). Spearman with accuracy / with log reasoning tokens; partial = controlling code tokens.

| Metric | acc: plain | acc: partial | reasoning: plain | reasoning: partial |
|---|---|---|---|---|
| codellama_t0.67_lmcc | -0.21 (p=0.003) | -0.03 (p=0.637) | +0.42 (p<.001) | +0.11 (p=0.126) |
| codellama_tokens | -0.22 (p=0.002) | – | +0.43 (p<.001) | – |
| lines | -0.19 (p=0.008) | +0.05 (p=0.481) | +0.38 (p<.001) | -0.05 (p=0.452) |
| cyclomatic | -0.09 (p=0.187) | +0.12 (p=0.099) | +0.30 (p<.001) | -0.05 (p=0.485) |
| codellama_ent_total | -0.24 (p<.001) | -0.10 (p=0.161) | +0.43 (p<.001) | +0.12 (p=0.094) |
| codellama_ent_mean | +0.07 (p=0.342) | -0.09 (p=0.206) | -0.25 (p<.001) | +0.01 (p=0.863) |

| Per 1 SD of LM-CC (16.9 points) | accuracy | reasoning tokens (% change) |
|---|---|---|
| between programs, raw | -4.8 pts [-7.5, -2.1], p=0.000465 | +38.8% [+23.6, +55.9], p=3.23e-08 |
| between programs, given length | -0.7 pts [-5.1, +3.7], p=0.766 | +3.0% [-15.0, +24.9], p=0.762 |
| within a program, raw | -4.1 pts [-6.4, -1.7], p=0.000602 | +11.4% [+5.5, +17.6], p=0.000103 |
| within a program, given length | -0.3 pts [-3.1, +2.5], p=0.839 | +6.4% [-0.7, +14.0], p=0.0806 |

**3. Length-matched pairs** (133 programs, median LM-CC gap 5.4): accuracy low − high +0.2 pts [-2.5, +3.1]; reasoning tokens -2.0% [-7.9, +3.7].

**4. Robustness** (per 1 SD of each setting, given length):

| LM-CC setting | SD (points) | between: accuracy | within: accuracy | within: reasoning tokens |
|---|---|---|---|---|
| codellama_t0.67_lmcc | 16.9 | -0.7 pts [-5.1, +3.7], p=0.766 | -0.3 pts [-3.1, +2.5], p=0.839 | +6.4% [-0.7, +14.0], p=0.0806 |
| codellama_t0.5_lmcc | 17.8 | -0.5 pts [-4.8, +3.9], p=0.836 | +0.3 pts [-2.4, +2.9], p=0.839 | +4.2% [-2.6, +11.6], p=0.232 |
| codellama_t1.0_lmcc | 14.9 | -2.1 pts [-6.4, +2.2], p=0.334 | -0.4 pts [-3.0, +2.2], p=0.766 | +8.5% [+2.1, +15.3], p=0.00882 |
| codellama_t0.67_a0.5 | 26.8 | -0.3 pts [-4.5, +3.8], p=0.876 | -0.5 pts [-3.2, +2.3], p=0.729 | +7.1% [-0.1, +14.8], p=0.0537 |
| codellama_t0.67_a1.0 | 10.6 | -1.3 pts [-6.1, +3.5], p=0.584 | +0.1 pts [-2.6, +2.8], p=0.947 | +4.5% [-2.0, +11.4], p=0.182 |
| qwen15_t0.67_lmcc | 16.7 | -1.0 pts [-5.7, +3.8], p=0.684 | -2.3 pts [-5.3, +0.7], p=0.14 | +11.2% [+2.5, +20.6], p=0.0103 |

**5. Truncation** (21.3% of answers hit the token cap; per 1 SD of LM-CC, given length):

| | between programs | within a program |
|---|---|---|
| cut-off rate | +1.6 pts [-5.6, +8.8], p=0.663 | +2.6 pts [+0.1, +5.2], p=0.0448 |
| accuracy, finished answers only | -0.6 pts [-5.6, +4.4], p=0.822 | -0.1 pts [-3.3, +3.2], p=0.969 |

**Criteria**: (a) predicts accuracy beyond length between programs: not met; (b) lower LM-CC easier within a program, length controlled: not met; (c) length-matched pairs agree: **met**.

## Summary of the pre-stated criteria

| Dataset / model | (a) between, beyond length | (b) within, length controlled | (c) length-matched pairs |
|---|---|---|---|
| crux/qwen25c_7b | not met | not met | not testable |
| crux/qwen3_8b | not met | not met | not testable |
| crux/r1_7b | not met | not met | not testable |
| cc/qwen25c_7b | not met | not met | not met |
| cc/qwen3_8b | not met | met | met |
| cc/r1_7b | not met | not met | met |
