# Does LM-CC reflect how hard code is for a language model?

A follow-up to the FIXI studies (`../pypi_study/`, `../codecontests/`). FIXI tried to lower LM-CC (Xie et al., 2026) by
rewriting code. This study asks whether LM-CC tracks difficulty for LLMs at all, beyond code length.

**Answer: no, not beyond code length.** Full write-up: **[results/REPORT.md](results/REPORT.md)**.

- The authors' own script on their released outputs gives partial r = −0.63 for program repair (paper: −0.93) and nothing
  significant for translation or execution reasoning. Their bin search finds "significant" results in shuffled data 8–12% of the time.
- Output prediction by Qwen2.5-Coder-7B, DeepSeek-R1-Distill-Qwen-7B and Qwen3-8B on CRUXEval (799 functions × 3 versions) and
  200 CodeContests programs (about 8 checked versions each): across programs, LM-CC adds nothing once length is fixed. Within a
  program, lower-LM-CC versions are never answered more accurately.

## Layout

| Path | Contents |
|---|---|
| `results/REPORT.md` | The write-up |
| `results/step0_paper_check.md` | Step 0: the paper's released outputs re-analysed |
| `results/final/` | All results for the three models (`analysis.md`, `.json`); `x1_llm_rewrite_pairs.md` is the exploratory comparison |
| `results/interim_*` | Earlier passes with fewer models, kept for the record |
| `scripts/` | `step0_paper_check.py`, `lv_common.py` (sandbox, renaming, answer parsing), `s1_rewrite.py` → `s2_build.py` → `s3_features.py` (+ `s3b_qwen15.py`) → `s4_solve.py` → `s5_analyze.py`, `x1_llm_rewrite_pairs.py` |
| `data/cruxeval/test.jsonl` | CRUXEval (MIT licence) |
| `data/outputs/` | Every saved output, gzipped: program versions, LM-CC and baseline features, all model answers |
| `logs_lab/` | Run logs and launch scripts from the lab machines |

## Rerunning

The analysis needs no GPU (Python 3 with numpy, scipy, pandas, statsmodels):

```bash
cd code/lmcc_validity
mkdir -p work && for f in data/outputs/*.gz; do gunzip -c "$f" > work/$(basename "${f%.gz}"); done
cd scripts && LV_WORK=../work LV_CRUX=../data/cruxeval/test.jsonl LV_RESULTS=../results/rerun python3 s5_analyze.py
LV_WORK=../work python3 x1_llm_rewrite_pairs.py
```

This reproduces `results/final/analysis.json` to about 1e-14. (One check, against the CodeContests study's LM-CC scores,
needs that study's lab data and is skipped elsewhere.)

Step 0: `git clone https://github.com/xchen121/lm-cc external/lm-cc && git -C external/lm-cc checkout c38a26a`, then
`python3 scripts/step0_paper_check.py external/lm-cc results/`.

The GPU steps (`s1`–`s4`) ran on single 24–32 GB GPUs with vLLM; `logs_lab/*.sh` show the exact launches. Paths default to the
lab and are set with `LV_WORK`, `LV_CC_DATA` (the CodeContests study's data), `LV_CRUX`, `LV_LMCC_DIR` and `LV_TEST_PY`.
