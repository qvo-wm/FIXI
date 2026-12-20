# FIXI results (test programs)

## Versions

| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |
|---|---|---|---|
| M0 original | 0/72 | 39.57 | 172 |
| M1 readability prompt | 14/72 | 39.69 | 171 |
| M2 LM-CC prompt | 16/72 | 39.35 | 172 |
| base 1.5B, FIXI prompt | 15/72 | 39.80 | 171 |
| M3 FIXI (SFT) | 36/72 | 37.87 | 174 |
| best-of-4, lowest LM-CC | 72/72 | 35.03 | 173 |
| best-of-4, highest LM-CC | 64/72 | 47.25 | 175 |

## Output prediction: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.092 | | | | 72 |
| M1 readability prompt | 0.089 | -0.003 | [-0.008, +0.000] | 1.000 | 72 |
| M2 LM-CC prompt | 0.089 | -0.003 | [-0.014, +0.008] | 1.000 | 72 |
| base 1.5B, FIXI prompt | 0.089 | -0.003 | [-0.008, +0.000] | 1.000 | 72 |
| M3 FIXI (SFT) | 0.078 | -0.014 | [-0.033, +0.000] | 0.717 | 72 |
| best-of-4, lowest LM-CC | 0.072 | -0.019 | [-0.044, +0.003] | 0.743 | 72 |
| best-of-4, highest LM-CC | 0.078 | -0.014 | [-0.036, +0.006] | 1.000 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.072 | -0.006 | [-0.033, +0.017] | 1.000 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.245 (p = 2.58e-08, n = 504 versions)

## Bug fixing: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.158 | | | | 61 |
| M1 readability prompt | 0.150 | -0.008 | [-0.046, +0.025] | 1.000 | 61 |
| M2 LM-CC prompt | 0.164 | +0.005 | [-0.033, +0.044] | 1.000 | 61 |
| base 1.5B, FIXI prompt | 0.120 | -0.038 | [-0.088, +0.000] | 0.717 | 61 |
| M3 FIXI (SFT) | 0.142 | -0.016 | [-0.066, +0.027] | 1.000 | 61 |
| best-of-4, lowest LM-CC | 0.183 | +0.025 | [-0.052, +0.101] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.169 | +0.011 | [-0.060, +0.082] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.183 | +0.014 | [-0.074, +0.101] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.175 (p = 0.000264, n = 432 versions)

## Output prediction: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.103 | | | | 72 |
| M1 readability prompt | 0.119 | +0.017 | [-0.008, +0.044] | 0.714 | 72 |
| M2 LM-CC prompt | 0.119 | +0.017 | [-0.017, +0.053] | 0.914 | 72 |
| base 1.5B, FIXI prompt | 0.128 | +0.025 | [+0.000, +0.053] | 0.158 | 72 |
| M3 FIXI (SFT) | 0.114 | +0.011 | [-0.011, +0.036] | 0.819 | 72 |
| best-of-4, lowest LM-CC | 0.128 | +0.025 | [-0.008, +0.061] | 0.714 | 72 |
| best-of-4, highest LM-CC | 0.106 | +0.003 | [-0.039, +0.042] | 0.914 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.128 | +0.022 | [-0.017, +0.061] | 0.914 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.228 (p = 2.28e-07, n = 504 versions)

## Bug fixing: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.251 | | | | 61 |
| M1 readability prompt | 0.251 | +0.000 | [-0.033, +0.027] | 1.000 | 61 |
| M2 LM-CC prompt | 0.221 | -0.030 | [-0.085, +0.022] | 1.000 | 61 |
| base 1.5B, FIXI prompt | 0.240 | -0.011 | [-0.066, +0.038] | 1.000 | 61 |
| M3 FIXI (SFT) | 0.224 | -0.027 | [-0.060, +0.005] | 0.922 | 61 |
| best-of-4, lowest LM-CC | 0.279 | +0.027 | [-0.055, +0.112] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.262 | +0.011 | [-0.074, +0.096] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.279 | +0.016 | [-0.071, +0.104] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.044 (p = 0.359, n = 432 versions)

## Output prediction: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.206 | | | | 72 |
| M1 readability prompt | 0.194 | -0.011 | [-0.036, +0.017] | 1.000 | 72 |
| M2 LM-CC prompt | 0.161 | -0.044 | [-0.072, -0.019] | 0.054 | 72 |
| base 1.5B, FIXI prompt | 0.194 | -0.011 | [-0.036, +0.017] | 1.000 | 72 |
| M3 FIXI (SFT) | 0.203 | -0.003 | [-0.039, +0.033] | 1.000 | 72 |
| best-of-4, lowest LM-CC | 0.208 | +0.003 | [-0.031, +0.036] | 1.000 | 72 |
| best-of-4, highest LM-CC | 0.183 | -0.022 | [-0.064, +0.014] | 1.000 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.208 | +0.025 | [-0.014, +0.067] | 1.000 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.249 (p = 1.53e-08, n = 504 versions)

## Bug fixing: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.210 | | | | 61 |
| M1 readability prompt | 0.240 | +0.030 | [-0.025, +0.079] | 0.866 | 61 |
| M2 LM-CC prompt | 0.251 | +0.041 | [-0.005, +0.085] | 0.547 | 61 |
| base 1.5B, FIXI prompt | 0.230 | +0.019 | [-0.030, +0.063] | 1.000 | 61 |
| M3 FIXI (SFT) | 0.210 | -0.000 | [-0.066, +0.063] | 1.000 | 61 |
| best-of-4, lowest LM-CC | 0.221 | +0.011 | [-0.055, +0.077] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.202 | -0.008 | [-0.093, +0.077] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.221 | +0.019 | [-0.060, +0.104] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.131 (p = 0.00659, n = 432 versions)
