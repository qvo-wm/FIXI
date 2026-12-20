# Low vs high LM-CC: same program, two correct versions

Runs pooled: data_large, data_heldout. Programs with two valid generator variants: **336** of 372. Mean LM-CC 29.0 (low) vs 44.1 (high); median gap 13.7 points.

Differences are accuracy(low) − accuracy(high), in percentage points, paired by program, with 95% bootstrap CIs. Positive = the low-LM-CC version is easier.

## 1. Accuracy on the two versions

| Task | reader | accuracy low | accuracy high | difference (points) |
|---|---|---|---|---|
| output prediction | deepseek67b | 0.125 | 0.118 | +0.7 [-1.1, +2.6] |
| output prediction | llama8b | 0.191 | 0.185 | +0.6 [-1.6, +2.9] |
| output prediction | qwen7b | 0.303 | 0.299 | +0.4 [-2.0, +2.8] |
| output prediction | all readers | 0.206 | 0.201 | +0.6 [-0.8, +1.9] |
| bug fixing | deepseek67b | 0.237 | 0.217 | +2.1 [-1.7, +5.9] |
| bug fixing | llama8b | 0.282 | 0.261 | +2.1 [-2.0, +6.3] |
| bug fixing | qwen7b | 0.306 | 0.267 | +3.9 [+0.3, +7.7] |
| bug fixing | all readers | 0.275 | 0.248 | +2.7 [+0.2, +5.3] |

## 2. By size of the LM-CC gap (all readers)

| Task | gap third | programs | gap range | difference (points) |
|---|---|---|---|---|
| output prediction | small | 112 | 0.2–10.6 | -1.2 [-3.0, +0.7] |
| output prediction | middle | 112 | 10.6–17.6 | +0.0 [-2.5, +2.6] |
| output prediction | large | 112 | 17.8–52.2 | +2.9 [+0.4, +5.3] |
| bug fixing | small | 105 | 0.2–10.2 | +1.2 [-3.3, +5.8] |
| bug fixing | middle | 105 | 10.2–17.2 | +2.8 [-1.2, +6.7] |
| bug fixing | large | 103 | 17.4–52.2 | +4.2 [-0.2, +8.8] |

## 3. Accuracy change per 10 LM-CC points: rewriting a program vs comparing programs

Within: (accuracy low − accuracy high) / (LM-CC high − LM-CC low), pooled over programs. Between: OLS slope of accuracy on LM-CC across the original programs, sign flipped so both read as 'gain per 10 points lower'. All readers averaged.

| Task | within a program (rewriting) | between programs (different code) |
|---|---|---|
| output prediction | +0.4 [-0.5, +1.3] | +3.4 [+2.1, +4.6] |
| bug fixing | +1.8 [+0.1, +3.6] | +3.5 [+2.0, +5.0] |

## 4. How large could the effect be?

- output prediction: lowering LM-CC by 13.7 points (the median gap) changes accuracy by +0.6 points; the data rule out a gain larger than +1.9 points (95% CI upper end).
- bug fixing: lowering LM-CC by 13.2 points (the median gap) changes accuracy by +2.7 points; the data rule out a gain larger than +5.3 points (95% CI upper end).
