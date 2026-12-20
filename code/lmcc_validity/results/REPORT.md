# Does LM-CC reflect how hard code is for a language model?

Study of the LM-CC metric (Xie et al., "Rethinking Code Complexity Through the Lens of Large Language Models", ICML 2026,
arXiv 2602.07882v2; code github.com/xchen121/lm-cc @ c38a26a). December 2026. Local open models only.

## 1. The question

LM-CC splits code into blocks wherever CodeLlama-7B is uncertain about the next token (entropy at or above τ = 0.67), builds a
tree of nested blocks, and adds up its branches and depth: LM-CC = 0.8 · total branches + 0.2 · depth sum. The paper claims that
code with lower LM-CC is easier for language models, beyond what code length explains (partial Spearman r of −0.92 to −0.97),
and that rewriting code to lower LM-CC improves model performance.

We tested this in two ways:

- **Step 0.** Re-analyse the authors' own released outputs with their own code.
- **Steps 1-5.** Give models code with different LM-CC and measure accuracy and reasoning length. We compare different programs
  and, more importantly, different versions of the same program, where the task and answer stay the same.

## 2. Step 0: the paper's own outputs

Details: `step0_paper_check.md`.

- **The headline numbers do not reproduce.** The authors' script, run unchanged on their released DeepSeek-V3 outputs, gives a
  partial r of −0.63 for program repair, where the paper reports −0.93. For code translation (paper −0.97) and execution
  reasoning (paper −0.92) it finds no significant correlation.
- **The procedure inflates correlations.** It averages programs into about 10 bins, tries several bin sizes and keeps the
  strongest significant negative correlation. With LM-CC randomly shuffled (carrying no information), it still reports a
  "significant" correlation in 8-12% of runs, with a median r of about −0.78.
- **Per program, LM-CC is code length.** Without bins, LM-CC correlates with the score as much as line count does (−0.25 vs
  −0.26, −0.16 vs −0.15, −0.34 vs −0.34). Controlling for length leaves −0.08, −0.05, −0.05, none significant. Plain total token
  entropy does better than LM-CC on all three datasets.
- **The execution reasoning data is thin.** It holds 162 programs, each repeated 3 times with identical code; 77% are solved
  every time.
- **The paper's rewriting gains are small and untested.** Lowering LM-CC by 4-5 points raised pass@1 by 2.8, 4.3 and 0.9
  percentage points on small subsets, with no statistical test reported.

## 3. Design of the new experiment

Criteria, written into `scripts/s5_analyze.py` before any results: LM-CC reflects difficulty only if
(a) across programs it predicts accuracy beyond code length,
(b) within a program, a version with lower LM-CC is answered better or with less reasoning, code length held fixed, and
(c) versions of the same program with nearly equal length but different LM-CC agree with (b).

**Task.** Output prediction: given code and an input, say what it returns or prints. The answer is checked exactly.

**Data.**

| Dataset | Programs | Versions per program | Questions |
|---|---|---|---|
| CRUXEval (short Python functions) | 799 | 3: original (normalised), short variable names, meaningless variable names | 2,395 |
| CodeContests (competition programs, from the CodeContests study) | 200 | about 8: original, 4 rule-based rewrites from that study, an LLM "predictable" and an LLM "convoluted" rewrite (Qwen3-Coder-30B), short and meaningless names | 3,122 (2 inputs each) |

Every version was run in a sandbox and kept only if it behaves exactly like the original (same outputs on the official tests
and extra inputs, no new imports, not much slower).

**Models.**

| Model | Mode | Answers per question | Output limit |
|---|---|---|---|
| Qwen2.5-Coder-7B-Instruct | no reasoning, greedy | 1 | 2,048 tokens |
| DeepSeek-R1-Distill-Qwen-7B | reasons first | 2 (temperature 0.6) | 8,192 tokens |
| Qwen3-8B | reasons first | 2 (temperature 0.6) | 8,192 tokens |

An answer that hits the limit before finishing counts as wrong. "Reasoning tokens" are the tokens before the final answer
(for Qwen2.5-Coder, the whole answer).

**Metrics.** LM-CC exactly as the authors compute it (our scores of the 200 CodeContests originals match the CodeContests
study's to 3 × 10⁻¹⁴), plus five variants: τ = 0.5 and 1.0, α = 0.5 and 1.0, and Qwen2.5-Coder-1.5B as the entropy model.
Baselines: code tokens, lines, cyclomatic complexity, total and mean token entropy.

**Analysis.** Effects are per 1 standard deviation of LM-CC (2.9 points on CRUXEval, 16.9 on CodeContests). Between programs:
Spearman and partial Spearman on code tokens, and regression on LM-CC and log tokens. Within programs: program fixed effects
with errors clustered by program, with and without log tokens. Pairs: versions whose token counts differ by under 5% and whose
LM-CC differs by at least 3 points.

## 4. Results

Full tables: `final/analysis.md` (and `.json`). Every question was answered the planned number of times by every model
(5,517 / 11,034 / 11,034 answers; none missing or duplicated).

### 4.1 The pre-stated criteria

| Dataset / model | (a) across programs, beyond length | (b) within a program, length fixed | (c) equal-length versions agree |
|---|---|---|---|
| CRUXEval / Qwen2.5-Coder-7B | not met | not met | not testable (1 pair) |
| CRUXEval / R1-Distill-7B | not met | not met | not testable (1 pair) |
| CRUXEval / Qwen3-8B | not met | not met | not testable (1 pair) |
| CodeContests / Qwen2.5-Coder-7B | not met | not met | not met |
| CodeContests / R1-Distill-7B | not met | not met | met by sign only |
| CodeContests / Qwen3-8B | not met | **met** (reasoning length, p = 0.027) | met by sign only |

"Met by sign only": both differences point the expected way but are tiny and not significant (accuracy +0.2 and +0.7
points, reasoning −2.0% and −2.3%). Criterion (b) was tested 12 times (6 cells × accuracy and reasoning); one result at
p = 0.027 would not survive a correction for that (0.05 / 12 = 0.004).

### 4.2 Across different programs, LM-CC is a stand-in for length

On CodeContests, programs with higher LM-CC are clearly harder. With code length taken into account, nothing is left.
Effects are per 1 SD of LM-CC (16.9 points):

| Model | accuracy, raw | accuracy, length fixed | reasoning, raw | reasoning, length fixed |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | −10.0 points (p = 0.001) | −0.4 (p = 0.94) | +3% (p = 0.31) | −8% (p = 0.12) |
| R1-Distill-7B | −4.8 (p < 0.001) | −0.7 (p = 0.77) | +39% (p < 0.001) | +3% (p = 0.76) |
| Qwen3-8B | −12.7 (p < 0.001) | −2.9 (p = 0.63) | +28% (p < 0.001) | −1% (p = 0.93) |

On CRUXEval the length-adjusted effect points the *other* way for every model. At the same length, one SD more LM-CC
(2.9 points) goes with 5-7 points higher accuracy (p = 0.009-0.033) and 14-19% less reasoning (p ≤ 0.007), which is the
opposite of the paper's claim. All six LM-CC variants agree.

### 4.3 Within the same program: no effect on accuracy, a small one on reasoning length

This is the cleanest test: same task, same answer, only the code's form changes. Per 1 SD of LM-CC (16.9 points on
CodeContests), with code length fixed:

| Model | accuracy | reasoning tokens |
|---|---|---|
| Qwen2.5-Coder-7B | −0.2 points [−4.0, +3.7] | −3.4% [−7.8, +1.3] |
| R1-Distill-7B | −0.3 [−3.1, +2.5] | +6.4% [−0.7, +14.0], p = 0.08 |
| Qwen3-8B | −0.6 [−2.8, +1.6] | +4.7% [+0.5, +9.0], p = 0.027 |

- **Accuracy:** no model answers lower-LM-CC versions better. The intervals rule out effects larger than about 3-4 points
  per 17 LM-CC points.
- **Reasoning:** for the two reasoning models, higher-LM-CC versions take about 5% more reasoning per 17 points. The
  effect is small and only borderline significant. The six LM-CC variants agree, but they are nearly the same measure
  (correlated 0.97), so that is not independent confirmation.
- **Size in practice:** the CodeContests study's rewrites lowered LM-CC by about 15 points, which predicts about 4% less
  reasoning and no accuracy change. The paper's own rewrites lowered it by 4-5 points, which predicts about 1-2%.
- **Without fixing length** (the "raw" rows), R1-Distill shows a clearer within-program effect (−4.1 points, +11%
  reasoning), because the versions with higher LM-CC are also longer.
- **CRUXEval:** renaming changes LM-CC very little (5.7 / 5.8 / 5.9 on average), and no within-program effect appears
  for any model.

### 4.4 Answers cut off at the token limit

Qwen3-8B hit the 8,192-token limit on 32% of CodeContests answers, R1-Distill on 21% and Qwen2.5-Coder (2,048 limit) on
10%. When Qwen3-8B finished, it was right about 90% of the time, so its accuracy mostly measures whether it finished.
LM-CC does not predict which answers get cut off once length is fixed, and leaving cut-off answers out gives the same
conclusions (`final/analysis.md`, section 5 of each model).

### 4.5 An extra comparison, not planned in advance

On the 133 CodeContests programs with both LLM rewrites (`final/x1_llm_rewrite_pairs.md`):

- The "predictable" versions need 8-11% less reasoning than the "convoluted" ones for all three models.
- For Qwen3-8B they are also answered more accurately (+4.7 points [+1.5, +8.1]).
- Yet LM-CC rates them as slightly *more* complex (30.2 vs 29.1), and they are longer (276 vs 239 tokens).

So rewriting can make code easier for these models, but LM-CC does not capture what changed.

## 5. Conclusion

LM-CC does not reflect how hard code is for a language model in any way that code length does not already capture:

- **The paper's evidence does not hold up.** Its headline correlations do not reproduce from its own released outputs.
  Its binning procedure finds "significant" correlations even in shuffled data. Per program, LM-CC tracks line count.
- **Across programs, LM-CC adds nothing beyond length**, and on CRUXEval it points the wrong way.
- **Within a program, lowering LM-CC does not make answers more accurate** for any of three models. For the two reasoning
  models it may shorten reasoning slightly (about 5% per 17 points, borderline significant).
- **What does help is not what LM-CC measures.** LLM rewrites aimed at being easy to follow reduce reasoning by about 10%
  and, for one model, raise accuracy, while LM-CC rates them as no simpler.

This agrees with the CodeContests study: rewriting programs to lower LM-CC did not change reader accuracy significantly.

## 6. Limits

- **One task.** Output prediction only. The paper also used program repair, translation and summarisation; we did not test
  those here.
- **Small models.** All three are 7-8B open models. The paper's main model is DeepSeek-V3 (671B).
- **Short programs.** CodeContests programs here average about 23 lines; CRUXEval functions are shorter still.
- **The token limit cuts off many answers.** A higher limit would give Qwen3-8B fewer cut-off answers and a cleaner
  reasoning-length measure.
- **Multiple tests.** The one criterion met (p = 0.027) would not survive a correction for the 12 tests of criterion (b).
- **The LLM rewrites are a selected sample.** They exist only where the rewrite passed the behaviour checks, so the extra
  comparison uses only programs with both versions.

## 7. Files

- `step0_paper_check.md`, `.json`: Step 0.
- `final/analysis.md`, `.json`: all results, three models. `final/x1_llm_rewrite_pairs.md`: the extra comparison.
- `interim_qwen25c_7b/`, `interim_2models/`: earlier passes, kept for the record.
- `../scripts/`: `step0_paper_check.py`, `lv_common.py` (sandbox, renaming, answer parsing), `s1_rewrite.py`,
  `s2_build.py`, `s3_features.py`, `s3b_qwen15.py` (corrected Qwen-1.5B LM-CC), `s4_solve.py`, `s5_analyze.py`,
  `x1_llm_rewrite_pairs.py`.
- `../work/`: all versions, features and model answers (copied from the lab, 20 MB). `../logs_lab/`: run logs and launch scripts.
- Rerun the analysis from the saved answers: `cd ../scripts && LV_WORK=../work python3 s5_analyze.py` (matches `final/` to about 1e-12;
  the check against the CodeContests study's LM-CC needs the lab data and is skipped elsewhere).
