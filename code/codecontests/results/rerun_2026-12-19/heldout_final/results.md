# FIXI results (test programs)

## Versions

| Method | rewritten (passed V) | mean LM-CC | bug-fix mutants |
|---|---|---|---|
| M0 original | 0/300 | 32.62 | 842 |
| M1 readability prompt | 61/300 | 32.30 | 841 |
| M2 LM-CC prompt | 42/300 | 32.23 | 841 |
| base 1.5B, FIXI prompt | 60/300 | 32.29 | 839 |
| M3 FIXI (SFT) | 117/300 | 31.55 | 838 |
| M4 FIXI (SFT+DPO) | 29/300 | 31.91 | 839 |
| best-of-4, lowest LM-CC | 294/300 | 29.30 | 825 |
| best-of-4, highest LM-CC | 272/300 | 42.88 | 835 |

## Output prediction: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.130 | | | | 300 |
| M1 readability prompt | 0.132 | +0.002 | [-0.007, +0.011] | 1.000 | 300 |
| M2 LM-CC prompt | 0.134 | +0.004 | [-0.003, +0.012] | 1.000 | 300 |
| base 1.5B, FIXI prompt | 0.132 | +0.002 | [-0.007, +0.010] | 1.000 | 300 |
| M3 FIXI (SFT) | 0.130 | -0.000 | [-0.013, +0.013] | 1.000 | 300 |
| M4 FIXI (SFT+DPO) | 0.135 | +0.005 | [-0.003, +0.013] | 1.000 | 300 |
| best-of-4, lowest LM-CC | 0.136 | +0.006 | [-0.011, +0.024] | 1.000 | 300 |
| best-of-4, highest LM-CC | 0.124 | -0.006 | [-0.024, +0.012] | 1.000 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.136 | +0.012 | [-0.006, +0.032] | 1.000 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.251 (p = 8.29e-36, n = 2400 versions)

## Bug fixing: reader `deepseek67b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.201 | | | | 293 |
| M1 readability prompt | 0.206 | +0.003 | [-0.009, +0.016] | 1.000 | 291 |
| M2 LM-CC prompt | 0.205 | +0.006 | [-0.010, +0.022] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.206 | +0.003 | [-0.016, +0.022] | 1.000 | 291 |
| M3 FIXI (SFT) | 0.212 | +0.013 | [-0.010, +0.036] | 1.000 | 291 |
| M4 FIXI (SFT+DPO) | 0.207 | +0.005 | [-0.006, +0.016] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.227 | +0.029 | [-0.006, +0.064] | 1.000 | 288 |
| best-of-4, highest LM-CC | 0.224 | +0.024 | [-0.012, +0.058] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.229 | +0.009 | [-0.030, +0.047] | 1.000 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.261 (p = 1.39e-37, n = 2327 versions)

## Output prediction: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.188 | | | | 300 |
| M1 readability prompt | 0.197 | +0.009 | [-0.003, +0.023] | 1.000 | 300 |
| M2 LM-CC prompt | 0.194 | +0.006 | [-0.004, +0.017] | 1.000 | 300 |
| base 1.5B, FIXI prompt | 0.189 | +0.001 | [-0.009, +0.013] | 1.000 | 300 |
| M3 FIXI (SFT) | 0.188 | +0.001 | [-0.016, +0.017] | 1.000 | 300 |
| M4 FIXI (SFT+DPO) | 0.184 | -0.003 | [-0.009, +0.003] | 1.000 | 300 |
| best-of-4, lowest LM-CC | 0.203 | +0.016 | [-0.008, +0.040] | 1.000 | 300 |
| best-of-4, highest LM-CC | 0.197 | +0.009 | [-0.015, +0.033] | 1.000 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.203 | +0.007 | [-0.016, +0.030] | 1.000 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.215 (p = 1.91e-26, n = 2400 versions)

## Bug fixing: reader `llama8b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.262 | | | | 293 |
| M1 readability prompt | 0.259 | -0.001 | [-0.015, +0.015] | 1.000 | 291 |
| M2 LM-CC prompt | 0.272 | +0.010 | [-0.006, +0.026] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.250 | -0.010 | [-0.025, +0.005] | 1.000 | 291 |
| M3 FIXI (SFT) | 0.269 | +0.009 | [-0.015, +0.033] | 1.000 | 291 |
| M4 FIXI (SFT+DPO) | 0.257 | -0.003 | [-0.014, +0.007] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.272 | +0.014 | [-0.024, +0.052] | 1.000 | 288 |
| best-of-4, highest LM-CC | 0.264 | +0.002 | [-0.039, +0.044] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.274 | +0.012 | [-0.030, +0.054] | 1.000 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.162 (p = 4.47e-15, n = 2327 versions)

## Output prediction: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.330 | | | | 300 |
| M1 readability prompt | 0.337 | +0.007 | [-0.003, +0.017] | 1.000 | 300 |
| M2 LM-CC prompt | 0.335 | +0.005 | [-0.004, +0.015] | 1.000 | 300 |
| base 1.5B, FIXI prompt | 0.326 | -0.004 | [-0.014, +0.006] | 1.000 | 300 |
| M3 FIXI (SFT) | 0.319 | -0.010 | [-0.026, +0.005] | 1.000 | 300 |
| M4 FIXI (SFT+DPO) | 0.333 | +0.003 | [-0.003, +0.011] | 1.000 | 300 |
| best-of-4, lowest LM-CC | 0.312 | -0.018 | [-0.040, +0.004] | 1.000 | 300 |
| best-of-4, highest LM-CC | 0.317 | -0.012 | [-0.036, +0.011] | 1.000 | 300 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.312 | -0.005 | [-0.030, +0.020] | 1.000 | 300 |

Spearman(LM-CC of the version, accuracy) = -0.327 (p = 5.33e-61, n = 2400 versions)

## Bug fixing: reader `qwen7b`

| Method | accuracy | vs original | 95% CI | p (Holm) | programs |
|---|---|---|---|---|---|
| M0 original | 0.307 | | | | 293 |
| M1 readability prompt | 0.301 | -0.005 | [-0.021, +0.011] | 1.000 | 291 |
| M2 LM-CC prompt | 0.305 | -0.003 | [-0.018, +0.009] | 1.000 | 292 |
| base 1.5B, FIXI prompt | 0.304 | -0.002 | [-0.018, +0.014] | 1.000 | 291 |
| M3 FIXI (SFT) | 0.315 | +0.008 | [-0.013, +0.029] | 1.000 | 291 |
| M4 FIXI (SFT+DPO) | 0.302 | -0.003 | [-0.014, +0.006] | 1.000 | 291 |
| best-of-4, lowest LM-CC | 0.318 | +0.020 | [-0.015, +0.056] | 1.000 | 288 |
| best-of-4, highest LM-CC | 0.283 | -0.025 | [-0.063, +0.013] | 1.000 | 289 |
| best-of-4, lowest LM-CC vs best-of-4, highest LM-CC | 0.316 | +0.036 | [-0.001, +0.073] | 0.514 | 286 |

Spearman(LM-CC of the version, accuracy) = -0.258 (p = 8.45e-37, n = 2327 versions)
