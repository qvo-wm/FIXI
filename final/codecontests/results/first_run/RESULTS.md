# FIXI on CodeContests: results

## Summary

1. **Training works for rewriting.** After fine-tuning, the 1.5B model keeps programs correct twice as often as prompting: 42–50% of its rewrites pass the checker, against 14–20% for the prompts and the untrained model. It also lowers LM-CC more.
2. **The rewrites do not help other LLMs.** Three reader models were no better at predicting outputs or fixing bugs on FIXI's rewrites than on the original code.
3. **Even a large LM-CC drop barely helps.** Two correct rewrites of the same program, one with low LM-CC (29.3) and one with high LM-CC (42.9), give almost the same reader accuracy: at most about 1 point apart, and not significant.
4. **LM-CC describes difficulty but is not a lever.** Programs with higher LM-CC are harder for readers. Lowering one program's LM-CC by rewriting does not make that program easier.

## 1. Setup

| Part | Choice |
|---|---|
| Programs | CodeContests problems with a Python 3 solution of 12–60 lines that passes its official tests |
| Generator | Qwen2.5-Coder-14B-Instruct writes 4 rewrites per program (styles: better names, simpler control flow, helper functions, all combined) |
| Checker | A rewrite is **valid** if it passes all official tests, gives the same output as the original on 8 extra inputs, adds no imports, and is not much slower |
| LM-CC | The authors' code and settings (CodeLlama-7B entropy model, τ = 0.67, α = 0.8), on valid code only |
| FIXI | Qwen2.5-Coder-1.5B-Instruct with LoRA, trained on each program's lowest-LM-CC valid rewrite. The checkpoint is chosen on validation programs. |
| Gate | If a rewrite is not valid, the original program is used |
| Readers | Qwen2.5-Coder-7B, Llama-3.1-8B, DeepSeek-Coder-6.7B (greedy, one try) |
| Tasks | **Output prediction:** given code and an input, predict the exact output. **Bug fixing:** given code with one planted bug, return a fixed program that passes all tests. |
| Statistics | Logistic regression (GEE) clustered by program, reported as odds ratios (OR) vs the original. OR > 1 means the readers did better. |

Each test program is shown to the readers in 7 versions:

| Version | How it is made |
|---|---|
| Original | unchanged |
| Readability prompt | untrained 1.5B model asked to make the code readable |
| LM-CC prompt | untrained 1.5B model told what LM-CC is and asked to lower it |
| Base model | untrained 1.5B model with FIXI's prompt |
| **FIXI** | the trained 1.5B model |
| Low LM-CC | the generator's valid rewrite with the lowest LM-CC (the best a perfect rewriter could pick) |
| High LM-CC | the generator's valid rewrite with the highest LM-CC (control) |

| Run | Training programs | Test programs | Training examples | Folder |
|---|---|---|---|---|
| Pilot | 400 | 60 (CodeContests test) | 224 | `results/small/` |
| Main | 1,500 | 72 (CodeContests test) | 888 | `results/large/` |
| Held-out | uses the main model | **300** (unused training shards) | – | `results/heldout/` |

Most numbers below are from the held-out run, the largest test set.

## 2. Results

### 2.1 FIXI is the best rewriter, short of the oracle

| Version | Valid | Mean LM-CC (lower = easier) |
|---|---|---|
| Original | – | 32.62 |
| Readability prompt | 20% | 32.30 |
| LM-CC prompt | 14% | 32.23 |
| Base model | 20% | 32.29 |
| **FIXI** | **42%** | **31.38** |
| Low LM-CC (oracle) | 98% | 29.30 |
| High LM-CC (control) | 91% | 42.88 |

The main run shows the same: FIXI is 50% valid and lowers LM-CC from 39.57 to 37.87.

### 2.2 Readers do not benefit

Odds ratio vs the original, three readers pooled (95% CI):

| Version | Output prediction | Bug fixing |
|---|---|---|
| Readability prompt | 1.04 [1.00, 1.08] | 0.98 [0.93, 1.03] |
| LM-CC prompt | 1.01 [0.98, 1.05] | 1.02 [0.98, 1.07] |
| Base model | 1.01 [0.97, 1.04] | 0.97 [0.93, 1.01] |
| **FIXI** | **0.99 [0.94, 1.04]** | **0.94 [0.87, 1.02]** |
| Low LM-CC (oracle) | 1.09 [1.00, 1.18] | 1.09 [0.97, 1.22] |
| High LM-CC (control) | 1.03 [0.96, 1.11] | 0.99 [0.87, 1.13] |
| **Low vs high LM-CC** | **1.05 [0.97, 1.14], p = 0.19** | **1.10 [0.97, 1.24], p = 0.14** |

![Change in accuracy for each version, with 95% CIs](results/heldout/fig_forest.png)

- **FIXI:** no effect for any reader, in any run.
- **Low vs high LM-CC:** the direct test of LM-CC is not significant. Combining the main and held-out runs gives OR 1.07 (p = 0.08), which means at most about one accuracy point.
- **Weaker readers:** the only nominal gain is for the weakest reader, DeepSeek, on the low-LM-CC oracle (OR 1.25, p = 0.006). It does not survive correction for multiple tests. It is a hypothesis for future work, not a finding.
- **Baseline accuracy on the original programs:** Qwen 32% / 31%, Llama 18% / 27%, DeepSeek 12% / 20% (output prediction / bug fixing).

### 2.3 LM-CC works between programs, not within one

| Spearman correlation of LM-CC with accuracy | Between programs | Within a program (its versions) |
|---|---|---|
| Output prediction | **−0.34** (p < 10⁻⁹) | −0.03 (p = 0.21) |
| Bug fixing | **−0.29** (p < 10⁻⁶) | +0.01 (p = 0.67) |

![LM-CC vs accuracy, between and within programs](results/heldout/fig_between_within.png)

Across different programs, higher LM-CC means harder code, as the LM-CC paper reports. Across versions of the same program, LM-CC and accuracy are unrelated. This explains why lowering LM-CC does not help.

### 2.4 Robustness

- **Other runs agree.** In the pilot and main runs, no FIXI effect is significant, and low vs high LM-CC is not significant either.
- **Seeds.** Retraining with 3 seeds gives 38–51% valid rewrites, always above the untrained model (21%).
- **Epochs.** More training does not help. In the main run, epoch 1 was best and early stopping ended training at epoch 3. A 20-epoch test on the pilot data showed no gain from longer training.

  ![Valid rewrites and LM-CC change by epoch](results/small/fig_epochs.png)
- **Answer parsing.** We read samples of wrong answers. They are real mistakes, or the model refusing or repeating itself, not correct answers in the wrong format.

## 3. Conclusion

A small model can be trained to rewrite programs into correct versions with lower LM-CC, and it does this better than prompting. But lower LM-CC does not make code easier for 7–8B models: not FIXI's rewrites, and not even the lowest-LM-CC rewrite of a strong generator. LM-CC is useful for comparing programs, not as a target for rewriting.

**Limits:**
- Readers are 6.7–8B models.
- Two tasks only; feature addition was not run.
- Short competitive-programming code.
- Greedy decoding, one attempt.
- CodeContests may appear in the readers' pre-training data. This affects all versions equally.

## 4. Details

| File | Contents |
|---|---|
| `results/<run>/results.md` | Accuracy per reader and task, with paired tests and Holm correction |
| `results/<run>/analysis.md` | Pooled odds ratios, accuracy per reader, subgroups, rewrite styles, examples, error analysis (per-reader odds ratios are in `analysis.json`) |
| `results/large/seeds_report.json`, `results/small/sweep_report.json` | Seed and epoch checks |
