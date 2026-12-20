# Study 3: Does LM-CC reflect how hard code is for a language model?

After both rewriting studies came out negative, this study tests LM-CC itself (Xie et al., 2026; code
github.com/xchen121/lm-cc @ c38a26a). Report: Section 6 of `../../report/fixi_final_report.pdf`; full write-up
`results/REPORT.md`.

- **Step 0:** the authors' own script and our re-analysis on their released outputs.
- **New experiment:** output prediction on CRUXEval (799 functions × 3 versions) and 200 CodeContests programs (about 8
  checked versions each) by Qwen2.5-Coder-7B, DeepSeek-R1-Distill-Qwen-7B and Qwen3-8B. Versions include an LLM
  "predictable" rewrite (asked to be as easy as possible for a language model to read) and an LLM "convoluted" one (asked to
  be harder to follow, same algorithm), both by Qwen3-Coder-30B; prompts in `scripts/s1_rewrite.py`.

## What is here

| Path | Contents |
|---|---|
| `scripts/step0_paper_check.py` | Step 0 |
| `scripts/lv_common.py` | Paths, sandbox, renaming, answer parsing |
| `scripts/s1_rewrite.py` → `s2_build.py` → `s3_features.py` (+ `s3b_qwen15.py`) → `s4_solve.py` → `s5_analyze.py` | LLM rewrites → checked versions → LM-CC and baseline features → model answers → analysis (criteria written in `s5_analyze.py` before any result) |
| `scripts/x1_llm_rewrite_pairs.py` | The exploratory "predictable" vs "convoluted" comparison |
| `run_analysis.sh` | Recomputes every number from the saved answers |
| `data/cruxeval/test.jsonl` | CRUXEval (MIT licence) |
| `data/outputs/` | Every saved output, gzipped: programs, versions, features, all model answers |
| `results/` | `REPORT.md`, `step0_paper_check.md/.json`, `final/analysis.md/.json`, `final/x1_llm_rewrite_pairs.md` |
| `lab_launch/` | The launch scripts used on the lab machines (exact environment variables and shard settings) |

## Recompute the results (no GPU, about 2 minutes)

```bash
cd final/lmcc_validity
bash run_analysis.sh       # -> results/rerun/analysis.md, analysis.json, x1_llm_rewrite_pairs.txt
```
Needs Python 3 with numpy, scipy, pandas and statsmodels. We checked it: `results/rerun/analysis.json` matches
`results/final/analysis.json` to about 1e-14. One extra check compares our LM-CC scores with the CodeContests study's.
It runs only if `LV_CC_DATA` names that study's unpacked data: `FIXI_HOME=$PWD/../codecontests/work bash
../codecontests/scripts/unpack.sh inputs`, then `LV_CC_DATA=$PWD/../codecontests/work bash run_analysis.sh`.

## Step 0

```bash
git clone https://github.com/xchen121/lm-cc external/lm-cc && git -C external/lm-cc checkout c38a26a
python3 scripts/step0_paper_check.py external/lm-cc results/step0_rerun
```
The authors' own script, unchanged, is `external/lm-cc/scripts/correlations.sh`. It needs numpy, scipy, pandas, pingouin,
complexipy, radon and black.

## Rerun the experiment (GPU)

Single 24–32 GB GPUs with vLLM; R1-Distill and Qwen3-8B take most of the time (Qwen3-8B about 17 GPU-hours).
`lab_launch/*.sh` show the exact launches. The scripts read these environment variables:

| Variable | Meaning |
|---|---|
| `LV_WORK` | Working folder for every output (default: a lab path; set it) |
| `LV_CC_DATA` | The CodeContests study's data folder holding `data_large/` and `data_heldout/` (`../codecontests/scripts/unpack.sh inputs` makes it) |
| `LV_CRUX` | `data/cruxeval/test.jsonl` |
| `LV_LMCC_DIR` | Clone of the LM-CC authors' code (c38a26a) |
| `LV_TEST_PY` | Python used inside the sandbox to run programs (the CodeContests training env works) |
| `LV_SHARD` | `i/n`: run shard i of n in `s4_solve.py` |

Order: `s1_rewrite.py` (vLLM env) → `s2_build.py` → `s3_features.py` and `s3b_qwen15.py` (training env, GPU) →
`s4_solve.py MODEL` for `qwen25c_7b`, `r1_7b`, `qwen3_8b` (vLLM env) → `s5_analyze.py`, `x1_llm_rewrite_pairs.py`.
Sampling is seeded, but new runs on other GPUs will give close, not identical, answers.
