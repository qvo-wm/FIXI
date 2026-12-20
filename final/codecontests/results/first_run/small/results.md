# FIXI results (test programs)

## Versions

| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |
|---|---|---|---|
| M0 original | 0/60 | 39.28 | 139 |
| M1 readability prompt | 11/60 | 39.45 | 138 |
| M2 LM-CC prompt | 15/60 | 39.07 | 139 |
| base 1.5B, FIXI prompt | 14/60 | 39.54 | 136 |
| M3 FIXI (SFT) | 29/60 | 38.18 | 137 |
| best-of-4, lowest LM-CC | 60/60 | 33.75 | 138 |
| best-of-4, highest LM-CC | 57/60 | 48.06 | 142 |

## Output prediction: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.063 | | | | 60 |
| M1 readability prompt | 0.073 | +0.010 | [+0.000, +0.023] | 0.500 | 60 |
| M2 LM-CC prompt | 0.077 | +0.013 | [+0.003, +0.027] | 0.319 | 60 |
| base 1.5B, FIXI prompt | 0.070 | +0.007 | [+0.000, +0.017] | 0.786 | 60 |
| M3 FIXI (SFT) | 0.080 | +0.017 | [-0.003, +0.043] | 0.824 | 60 |
| best-of-4, lowest LM-CC | 0.067 | +0.003 | [-0.023, +0.033] | 1.000 | 60 |
| best-of-4, highest LM-CC | 0.063 | +0.000 | [-0.030, +0.030] | 1.000 | 60 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.067 | +0.003 | [-0.017, +0.027] | 1.000 | 60 |

Spearman(LM-CC of the version, accuracy) = -0.225 (p = 3.12e-06, n = 420 versions)

## Bug fixing: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.156 | | | | 49 |
| M1 readability prompt | 0.180 | +0.024 | [-0.014, +0.075] | 1.000 | 49 |
| M2 LM-CC prompt | 0.156 | +0.000 | [-0.034, +0.034] | 1.000 | 49 |
| base 1.5B, FIXI prompt | 0.122 | -0.034 | [-0.088, +0.007] | 1.000 | 49 |
| M3 FIXI (SFT) | 0.150 | -0.007 | [-0.061, +0.048] | 1.000 | 49 |
| best-of-4, lowest LM-CC | 0.197 | +0.041 | [-0.041, +0.129] | 1.000 | 49 |
| best-of-4, highest LM-CC | 0.150 | -0.007 | [-0.088, +0.068] | 1.000 | 49 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.197 | +0.048 | [-0.041, +0.143] | 1.000 | 49 |

Spearman(LM-CC of the version, accuracy) = -0.106 (p = 0.0482, n = 345 versions)

## Output prediction: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.127 | | | | 60 |
| M1 readability prompt | 0.113 | -0.013 | [-0.047, +0.023] | 1.000 | 60 |
| M2 LM-CC prompt | 0.113 | -0.013 | [-0.040, +0.017] | 1.000 | 60 |
| base 1.5B, FIXI prompt | 0.103 | -0.023 | [-0.057, +0.007] | 1.000 | 60 |
| M3 FIXI (SFT) | 0.117 | -0.010 | [-0.040, +0.027] | 1.000 | 60 |
| best-of-4, lowest LM-CC | 0.113 | -0.013 | [-0.050, +0.023] | 1.000 | 60 |
| best-of-4, highest LM-CC | 0.123 | -0.003 | [-0.040, +0.033] | 1.000 | 60 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.113 | -0.010 | [-0.047, +0.027] | 1.000 | 60 |

Spearman(LM-CC of the version, accuracy) = -0.226 (p = 3.03e-06, n = 420 versions)

## Bug fixing: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.255 | | | | 49 |
| M1 readability prompt | 0.235 | -0.020 | [-0.071, +0.027] | 1.000 | 49 |
| M2 LM-CC prompt | 0.207 | -0.048 | [-0.116, +0.014] | 0.936 | 49 |
| base 1.5B, FIXI prompt | 0.221 | -0.034 | [-0.095, +0.014] | 1.000 | 49 |
| M3 FIXI (SFT) | 0.224 | -0.031 | [-0.092, +0.031] | 1.000 | 49 |
| best-of-4, lowest LM-CC | 0.282 | +0.027 | [-0.068, +0.129] | 1.000 | 49 |
| best-of-4, highest LM-CC | 0.211 | -0.044 | [-0.156, +0.068] | 1.000 | 49 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.282 | +0.071 | [-0.024, +0.170] | 0.716 | 49 |

Spearman(LM-CC of the version, accuracy) = +0.027 (p = 0.611, n = 345 versions)

## Output prediction: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.200 | | | | 60 |
| M1 readability prompt | 0.190 | -0.010 | [-0.040, +0.020] | 1.000 | 60 |
| M2 LM-CC prompt | 0.187 | -0.013 | [-0.043, +0.017] | 1.000 | 60 |
| base 1.5B, FIXI prompt | 0.177 | -0.023 | [-0.050, +0.003] | 0.761 | 60 |
| M3 FIXI (SFT) | 0.217 | +0.017 | [-0.020, +0.053] | 0.561 | 60 |
| best-of-4, lowest LM-CC | 0.247 | +0.047 | [+0.000, +0.097] | 0.231 | 60 |
| best-of-4, highest LM-CC | 0.190 | -0.010 | [-0.057, +0.037] | 1.000 | 60 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.247 | +0.057 | [+0.007, +0.113] | 0.140 | 60 |

Spearman(LM-CC of the version, accuracy) = -0.221 (p = 4.99e-06, n = 420 versions)

## Bug fixing: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.241 | | | | 49 |
| M1 readability prompt | 0.235 | -0.007 | [-0.041, +0.027] | 1.000 | 49 |
| M2 LM-CC prompt | 0.259 | +0.017 | [-0.041, +0.071] | 1.000 | 49 |
| base 1.5B, FIXI prompt | 0.224 | -0.017 | [-0.065, +0.031] | 1.000 | 49 |
| M3 FIXI (SFT) | 0.204 | -0.037 | [-0.102, +0.027] | 1.000 | 49 |
| best-of-4, lowest LM-CC | 0.231 | -0.010 | [-0.095, +0.075] | 1.000 | 49 |
| best-of-4, highest LM-CC | 0.218 | -0.024 | [-0.116, +0.071] | 1.000 | 49 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.231 | +0.014 | [-0.082, +0.109] | 1.000 | 49 |

Spearman(LM-CC of the version, accuracy) = -0.052 (p = 0.333, n = 345 versions)
