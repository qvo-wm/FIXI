# FIXI results (test programs)

## Versions

| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |
|---|---|---|---|
| M0 original | 0/300 | 32.62 | 842 |
| M1 readability prompt | 61/300 | 32.30 | 841 |
| M2 LM-CC prompt | 42/300 | 32.23 | 841 |
| base 1.5B, FIXI prompt | 60/300 | 32.29 | 839 |
| M3 FIXI (SFT) | 126/300 | 31.38 | 840 |
| best-of-4, lowest LM-CC | 294/300 | 29.30 | 825 |
| best-of-4, highest LM-CC | 272/300 | 42.88 | 835 |

## Output prediction: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.116 | | | | 300 |
| M1 readability prompt | 0.121 | +0.005 | [-0.006, +0.015] | 0.597 | 300 |
| M2 LM-CC prompt | 0.115 | -0.001 | [-0.009, +0.007] | 0.772 | 300 |
| base 1.5B, FIXI prompt | 0.123 | +0.007 | [-0.003, +0.016] | 0.291 | 300 |
| M3 FIXI (SFT) | 0.108 | -0.008 | [-0.019, +0.003] | 0.597 | 300 |
| best-of-4, lowest LM-CC | 0.141 | +0.025 | [+0.007, +0.044] | 0.067 | 300 |
| best-of-4, highest LM-CC | 0.129 | +0.013 | [-0.005, +0.031] | 0.597 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.141 | +0.012 | [-0.006, +0.031] | 0.551 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.272 (p = 5.81e-37, n = 2100 versions)

## Bug fixing: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.202 | | | | 293 |
| M1 readability prompt | 0.208 | +0.005 | [-0.009, +0.019] | 1.000 | 291 |
| M2 LM-CC prompt | 0.207 | +0.007 | [-0.009, +0.024] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.202 | -0.001 | [-0.018, +0.016] | 1.000 | 291 |
| M3 FIXI (SFT) | 0.196 | -0.007 | [-0.028, +0.015] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.235 | +0.037 | [+0.003, +0.071] | 0.450 | 288 |
| best-of-4, highest LM-CC | 0.224 | +0.024 | [-0.014, +0.062] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.237 | +0.016 | [-0.020, +0.052] | 1.000 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.274 (p = 2.21e-36, n = 2036 versions)

## Output prediction: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.179 | | | | 300 |
| M1 readability prompt | 0.182 | +0.003 | [-0.007, +0.013] | 1.000 | 300 |
| M2 LM-CC prompt | 0.181 | +0.002 | [-0.007, +0.011] | 1.000 | 300 |
| base 1.5B, FIXI prompt | 0.179 | +0.000 | [-0.011, +0.011] | 1.000 | 300 |
| M3 FIXI (SFT) | 0.181 | +0.002 | [-0.012, +0.017] | 1.000 | 300 |
| best-of-4, lowest LM-CC | 0.198 | +0.020 | [-0.003, +0.043] | 0.696 | 300 |
| best-of-4, highest LM-CC | 0.188 | +0.009 | [-0.012, +0.031] | 1.000 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.198 | +0.010 | [-0.011, +0.031] | 1.000 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.200 (p = 2.29e-20, n = 2100 versions)

## Bug fixing: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.270 | | | | 293 |
| M1 readability prompt | 0.266 | -0.002 | [-0.016, +0.011] | 1.000 | 291 |
| M2 LM-CC prompt | 0.279 | +0.007 | [-0.008, +0.023] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.256 | -0.013 | [-0.029, +0.002] | 0.665 | 291 |
| M3 FIXI (SFT) | 0.263 | -0.006 | [-0.029, +0.017] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.273 | +0.006 | [-0.032, +0.045] | 1.000 | 288 |
| best-of-4, highest LM-CC | 0.255 | -0.015 | [-0.058, +0.027] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.274 | +0.020 | [-0.020, +0.059] | 1.000 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.174 (p = 3.06e-15, n = 2036 versions)

## Output prediction: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.323 | | | | 300 |
| M1 readability prompt | 0.332 | +0.009 | [-0.002, +0.021] | 1.000 | 300 |
| M2 LM-CC prompt | 0.327 | +0.004 | [-0.005, +0.013] | 1.000 | 300 |
| base 1.5B, FIXI prompt | 0.319 | -0.004 | [-0.013, +0.005] | 1.000 | 300 |
| M3 FIXI (SFT) | 0.324 | +0.001 | [-0.012, +0.015] | 1.000 | 300 |
| best-of-4, lowest LM-CC | 0.318 | -0.005 | [-0.027, +0.018] | 1.000 | 300 |
| best-of-4, highest LM-CC | 0.317 | -0.006 | [-0.028, +0.015] | 1.000 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.318 | +0.001 | [-0.022, +0.025] | 1.000 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.318 (p = 1.28e-50, n = 2100 versions)

## Bug fixing: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.311 | | | | 293 |
| M1 readability prompt | 0.298 | -0.011 | [-0.026, +0.003] | 1.000 | 291 |
| M2 LM-CC prompt | 0.306 | -0.006 | [-0.021, +0.008] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.308 | -0.002 | [-0.017, +0.013] | 1.000 | 291 |
| M3 FIXI (SFT) | 0.296 | -0.014 | [-0.037, +0.010] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.318 | +0.012 | [-0.022, +0.046] | 1.000 | 288 |
| best-of-4, highest LM-CC | 0.299 | -0.012 | [-0.048, +0.024] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.316 | +0.019 | [-0.019, +0.056] | 1.000 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.246 (p = 1.83e-29, n = 2036 versions)
