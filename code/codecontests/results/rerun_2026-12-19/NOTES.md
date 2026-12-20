# Rerun of the CodeContests study with SFT+DPO (2026-12-19, isc2357-06)

Finished 2026-12-19 06:19. Final tables and figures: `large_final/` (main run, 72 test programs) and `heldout_final/` (300 programs, plus `low_high.md`).
Full outputs on the lab in `/scratch/qvo/fixi/cc` (`data_large/`, then `data_heldout/`); log `logs/run_all.log`.

## Setup
- Teammate's data kept as is (commit d9e9ef1): steps 1-4 skipped. Step 5 rebuilt the same 888 SFT examples (identical to the shipped `sft.jsonl`).
- Teammate's code plus a DPO step (`src/s6b_dpo.py`) and the focused low vs high LM-CC report (`src/s13_low_high.py`).
- Training env as in `requirements-train.txt` (torch 2.14.1, transformers 4.57.1); vLLM 0.35.0 for readers.
- Llama reader: `unsloth/Llama-3.1-8B-Instruct` (ungated copy; the original is gated and the lab has no HF login).

## SFT (main run)
| Checkpoint | val valid | val mean gated LM-CC (orig 39.21) |
|---|---|---|
| base | 24% | 38.76 |
| checkpoint-100 (epoch 1) | 54% | 38.09 |
| **checkpoint-200 (epoch 2), chosen** | 48% | 37.92 |
| checkpoint-300 (epoch 3) | 36% | 37.93 |

The teammate's run chose checkpoint-100 (50% / 38.01). It is a near-tie, and the choice flips with small GPU differences; the rule (lowest gated LM-CC) was kept.
Test (72 programs): SFT 30/72 valid (42%; teammate 50%), base model 15/72 (21%).

## DPO
- Pairs: 8,349 from 1,430 training programs (lower vs higher LM-CC valid versions, the original included; gap > 1.0; at most 10 per program). Median gap 7.8.
- Training: from checkpoint-200, reference = that SFT model, 1 epoch, lr 2e-5, beta 0.1 (settings of the PyPI study, fixed before training). 41 min. Final pair accuracy 0.97, margin +13.1.
- **Result: DPO breaks behaviour.** Val: 4% valid (gated mean LM-CC 39.04). Test: 7/72 valid (62 fail tests, 2 do not parse, 1 too slow).
- Why: rewrites shrink to 17.2 lines on average (SFT 31.0, originals 35.0). Shorter code has lower LM-CC, and both sides of every pair are correct programs, so nothing in the DPO data penalises a change in behaviour. The model rewrites the logic itself (e.g. replaces branches with a wrong formula). The same happened on the PyPI data (34/60 broken).

## Low vs high LM-CC on the teammate's shipped outputs (s13, main + held-out pooled, 336 programs)
Two valid rewrites of the same program, LM-CC 29.0 vs 44.1 (median gap 13.7):
- Output prediction: +0.9 points [-0.3, +2.0] for the low-LM-CC version; bug fixing: +2.4 [-0.0, +4.8].
- Per 10 LM-CC points: within a program +0.6 / +1.6 points; between different programs +3.3 / +3.8 points.
- The largest third of gaps (18-52 points) gives +2.6 [+0.7, +4.5] for output prediction: small but not zero.

## Final results (main + held-out)

Rewrites passing the checker: main 72 / held-out 300 programs.

| Rewriter | main | held-out | teammate (main / held-out) |
|---|---|---|---|
| FIXI (SFT) | 30/72 (42%) | 117/300 (39%) | 50% / 42% |
| FIXI (SFT+DPO) | 7/72 (10%) | 29/300 (10%) | – |
| Untrained 1.5B | 15/72 (21%) | 60/300 (20%) | 21% / 20% |

Reader accuracy vs the original, held-out set, three readers pooled (GEE odds ratio, 95% CI); none significant:

| Version | Output prediction | Bug fixing |
|---|---|---|
| FIXI (SFT) | 0.98 [0.93, 1.04] | 1.06 [0.98, 1.14] |
| FIXI (SFT+DPO) | 1.01 [0.99, 1.03] | 0.99 [0.96, 1.03] |
| Readability prompt | 1.04 [0.99, 1.08] | 0.99 [0.95, 1.04] |
| LM-CC prompt | 1.03 [0.99, 1.07] | 1.03 [0.98, 1.07] |
| Low vs high LM-CC variant | 1.03 [0.94, 1.12] | 1.10 [0.97, 1.25] |

The main run gives the same picture (`large_final/analysis.md`): no rewriting method changes reader accuracy significantly.

## Low vs high LM-CC, rerun outputs (`heldout_final/low_high.md`, main + held-out pooled, 336 programs)
- Accuracy, low − high LM-CC version (median gap 13.7 points): output prediction +0.6 points [−0.8, +1.9]; bug fixing +2.7 [+0.2, +5.3].
- Per 10 LM-CC points: within a program +0.4 (output prediction) / +1.8 (bug fixing) points; between different programs +3.4 / +3.5.
- Only the largest third of gaps (18–52 points) shows a clear gain in output prediction: +2.9 [+0.4, +5.3].
- Reading: lowering LM-CC by rewriting has at most a small effect (a few points at most), much smaller than LM-CC's difference between programs suggests.
