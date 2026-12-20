# FIXI results (test programs)

## Versions

| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |
|---|---|---|---|
| M0 original | 0/72 | 39.57 | 172 |
| M1 readability prompt | 14/72 | 39.69 | 171 |
| M2 LM-CC prompt | 16/72 | 39.35 | 172 |
| base 1.5B, FIXI prompt | 15/72 | 39.80 | 171 |
| M3 FIXI (SFT) | 30/72 | 38.56 | 169 |
| M4 FIXI (SFT+DPO) | 7/72 | 38.97 | 170 |
| best-of-4, lowest LM-CC | 72/72 | 35.03 | 173 |
| best-of-4, highest LM-CC | 64/72 | 47.25 | 175 |

## Output prediction: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.086 | | | | 72 |
| M1 readability prompt | 0.092 | +0.006 | [+0.000, +0.014] | 1.000 | 72 |
| M2 LM-CC prompt | 0.092 | +0.006 | [-0.011, +0.019] | 1.000 | 72 |
| base 1.5B, FIXI prompt | 0.092 | +0.006 | [+0.000, +0.014] | 1.000 | 72 |
| M3 FIXI (SFT) | 0.092 | +0.006 | [-0.008, +0.019] | 1.000 | 72 |
| M4 FIXI (SFT+DPO) | 0.083 | -0.003 | [-0.008, +0.000] | 1.000 | 72 |
| best-of-4, lowest LM-CC | 0.075 | -0.011 | [-0.033, +0.011] | 1.000 | 72 |
| best-of-4, highest LM-CC | 0.064 | -0.022 | [-0.047, +0.000] | 0.790 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.075 | +0.011 | [-0.017, +0.042] | 1.000 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.259 (p = 2.69e-10, n = 576 versions)

## Bug fixing: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.153 | | | | 61 |
| M1 readability prompt | 0.137 | -0.016 | [-0.049, +0.005] | 1.000 | 61 |
| M2 LM-CC prompt | 0.169 | +0.016 | [-0.011, +0.044] | 1.000 | 61 |
| base 1.5B, FIXI prompt | 0.120 | -0.033 | [-0.082, +0.005] | 0.971 | 61 |
| M3 FIXI (SFT) | 0.150 | -0.006 | [-0.064, +0.047] | 1.000 | 60 |
| M4 FIXI (SFT+DPO) | 0.153 | -0.000 | [-0.016, +0.016] | 1.000 | 61 |
| best-of-4, lowest LM-CC | 0.194 | +0.041 | [-0.025, +0.107] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.156 | +0.003 | [-0.066, +0.074] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.194 | +0.038 | [-0.041, +0.117] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.201 (p = 7.18e-06, n = 492 versions)

## Output prediction: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.128 | | | | 72 |
| M1 readability prompt | 0.119 | -0.008 | [-0.025, +0.003] | 1.000 | 72 |
| M2 LM-CC prompt | 0.122 | -0.006 | [-0.019, +0.008] | 1.000 | 72 |
| base 1.5B, FIXI prompt | 0.119 | -0.008 | [-0.031, +0.006] | 1.000 | 72 |
| M3 FIXI (SFT) | 0.128 | +0.000 | [-0.028, +0.031] | 1.000 | 72 |
| M4 FIXI (SFT+DPO) | 0.131 | +0.003 | [-0.006, +0.014] | 1.000 | 72 |
| best-of-4, lowest LM-CC | 0.108 | -0.019 | [-0.044, +0.003] | 0.252 | 72 |
| best-of-4, highest LM-CC | 0.114 | -0.014 | [-0.050, +0.019] | 1.000 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.108 | -0.006 | [-0.044, +0.033] | 1.000 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.239 (p = 6.41e-09, n = 576 versions)

## Bug fixing: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.232 | | | | 61 |
| M1 readability prompt | 0.243 | +0.011 | [-0.022, +0.055] | 1.000 | 61 |
| M2 LM-CC prompt | 0.216 | -0.016 | [-0.066, +0.027] | 1.000 | 61 |
| base 1.5B, FIXI prompt | 0.205 | -0.027 | [-0.071, +0.005] | 0.916 | 61 |
| M3 FIXI (SFT) | 0.208 | -0.028 | [-0.089, +0.028] | 1.000 | 60 |
| M4 FIXI (SFT+DPO) | 0.260 | +0.027 | [+0.000, +0.066] | 0.820 | 61 |
| best-of-4, lowest LM-CC | 0.246 | +0.014 | [-0.077, +0.104] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.235 | +0.003 | [-0.087, +0.093] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.246 | +0.011 | [-0.093, +0.115] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.092 (p = 0.0411, n = 492 versions)

## Output prediction: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.172 | | | | 72 |
| M1 readability prompt | 0.186 | +0.014 | [-0.003, +0.036] | 0.615 | 72 |
| M2 LM-CC prompt | 0.172 | +0.000 | [-0.017, +0.017] | 1.000 | 72 |
| base 1.5B, FIXI prompt | 0.189 | +0.017 | [+0.000, +0.039] | 0.283 | 72 |
| M3 FIXI (SFT) | 0.192 | +0.019 | [-0.008, +0.053] | 0.911 | 72 |
| M4 FIXI (SFT+DPO) | 0.172 | +0.000 | [-0.008, +0.008] | 1.000 | 72 |
| best-of-4, lowest LM-CC | 0.225 | +0.053 | [+0.014, +0.097] | 0.204 | 72 |
| best-of-4, highest LM-CC | 0.189 | +0.017 | [-0.022, +0.056] | 0.911 | 72 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.225 | +0.036 | [-0.008, +0.083] | 0.911 | 72 |

Spearman(LM-CC of the version, accuracy) = -0.249 (p = 1.47e-09, n = 576 versions)

## Bug fixing: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.219 | | | | 61 |
| M1 readability prompt | 0.208 | -0.011 | [-0.033, +0.011] | 1.000 | 61 |
| M2 LM-CC prompt | 0.219 | +0.000 | [-0.033, +0.027] | 1.000 | 61 |
| base 1.5B, FIXI prompt | 0.202 | -0.016 | [-0.060, +0.016] | 1.000 | 61 |
| M3 FIXI (SFT) | 0.200 | -0.022 | [-0.067, +0.017] | 1.000 | 60 |
| M4 FIXI (SFT+DPO) | 0.219 | +0.000 | [+0.000, +0.000] | 1.000 | 61 |
| best-of-4, lowest LM-CC | 0.202 | -0.016 | [-0.104, +0.066] | 1.000 | 61 |
| best-of-4, highest LM-CC | 0.158 | -0.060 | [-0.150, +0.027] | 1.000 | 61 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.202 | +0.044 | [-0.038, +0.128] | 1.000 | 61 |

Spearman(LM-CC of the version, accuracy) = -0.149 (p = 0.000914, n = 492 versions)
