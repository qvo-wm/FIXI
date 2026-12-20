# Study 2: FIXI on CodeContests

The proposal's method on its own dataset. Qwen2.5-Coder-14B writes 4 rewrites per CodeContests program, and a checker keeps
the ones that behave identically. LM-CC scores them. Qwen2.5-Coder-1.5B is trained with LoRA, SFT and then DPO. Three
frozen readers (Qwen2.5-Coder-7B, Llama-3.1-8B, DeepSeek-Coder-6.7B) do output prediction and bug fixing on seven versions
of each test program. Report: Sections 3-4 of `../../report/fixi_final_report.pdf`.

Two runs share this code and data:
- **First run** (SFT only): pilot, main (72 test programs) and held-out (300 programs). Results in `results/first_run/`.
- **Rerun with DPO** (December 19, 2026): the first run's steps 1–4 kept as they were, then SFT, DPO, evaluation and a
  direct low vs high LM-CC comparison. Results in `results/rerun/`. This is the run the report's tables call "Rerun with DPO".

## What is here

| Path | Contents |
|---|---|
| `src/` | One script per step: `s1_select` → `s2_generate` → `s3_check` → `s4_lmcc` → `s5_build_sft` → `s6_train` → `s7_select` → `s6b_dpo` → `s8_versions` → `s9_readers` → `s10_stats` → `s11_analysis`; `s13_low_high` (low vs high LM-CC); `s12_seeds`, `s7b_sweep` (seed and epoch checks); `common.py` (paths, prompts, checker), `lmcc_score.py` |
| `scripts/` | `setup_envs.sh`, `download_models.sh`; full runs `run_pilot.sh`, `run_main.sh`, `run_heldout.sh`, `run_extras.sh`; `rerun_dpo.sh` (the December 19 rerun); `stats_only.sh` (statistics from saved answers, no GPU); `unpack.sh` (saved data → working folders) |
| `config.sh` | Every path and setting; each can be overridden from the environment |
| `data/first_run/{small,large,heldout}/` | Saved first-run data, gzipped: programs, generator rewrites, LM-CC scores, SFT set, rewrites, versions, reader answers |
| `data/rerun/{large,heldout}/` | Saved rerun outputs, gzipped: rewrites (SFT, DPO, prompts), versions, reader answers, checkpoint and DPO reports |
| `results/first_run/` | `RESULTS.md` (first-run write-up), tables and figures per run |
| `results/rerun/` | `NOTES.md` (rerun write-up), `large/`, `heldout/` (tables, figures, `low_high.md`), the run log |

The trained adapters (SFT about 74 MB, DPO 71 MB) are not in git; `rerun_dpo.sh` trains them again.

## Recompute the statistics without a GPU (minutes)

```bash
cd final/codecontests
FIXI_HOME=$PWD/work bash scripts/stats_only.sh rerun       # or: first_run
```
Needs Python 3 with numpy, scipy, pandas, statsmodels and matplotlib. Writes `work/data_large/` and `work/data_heldout/`
(`results.md`, `analysis.md`, figures) and `work/low_high.md`, to compare with `results/rerun/`. We checked this on the
rerun: every reported number matches exactly. Only three Wilcoxon p-values in the small "changed programs only" table of
the main run can differ, depending on the scipy version.

## Rerun the experiments (GPU)

Needs Linux, one NVIDIA GPU with about 40 GB free (we used 48 GB cards), conda (or mamba), and about 100 GB of disk.

```bash
cd final/codecontests
bash scripts/setup_envs.sh        # Python environments (training: requirements-train.txt; vLLM: requirements-vllm.txt) + LM-CC code
bash scripts/download_models.sh   # CodeContests and the models
```
Llama-3.1-8B is gated on Hugging Face: accept its licence and log in, or use an ungated copy with
`export LLAMA_ID=unsloth/Llama-3.1-8B-Instruct` (what the rerun used).

**The December 19 rerun (SFT + DPO, as in the report):**
```bash
bash scripts/rerun_dpo.sh         # about 4.5 h: unpacks the saved steps 1-4, then main run, held-out run, s13
```

**Everything from scratch (first run's design, DPO included):**
```bash
bash scripts/run_pilot.sh         # pilot, about 2.5 h
bash scripts/run_main.sh          # main run, about 3 h (+ DPO)
bash scripts/run_heldout.sh       # 300 held-out programs, about 2 h
bash scripts/run_extras.sh        # seed and epoch checks, about 1 h
(source config.sh && cd src && "$PY_TRAIN" s13_low_high.py)   # low vs high LM-CC over the main and held-out runs
```
From scratch, steps 1–4 sample new programs and rewrites, so numbers will be close to, not identical with, the report.

Paths default to `~/fixi` (`FIXI_HOME`); checkpoints go to `FIXI_RUNS_DIR`, models to `HF_HOME`. On a shared machine put
both on a large local disk. Every step resumes where it stopped, and GPU steps retry 3 times.

## Settings that matter

- Valid rewrite: passes all official tests, same output as the original on 8 extra inputs, no new imports, not much slower.
- LM-CC: the authors' code at commit c38a26a, CodeLlama-7B, τ = 0.67, α = 0.8.
- SFT: each training program's lowest-LM-CC valid rewrite, gap > 1.0; checkpoint chosen by gated LM-CC on validation.
- DPO (`s6b_dpo.py`): lower vs higher LM-CC valid versions (the original included), gap > 1.0, at most 10 pairs per
  program; from the chosen SFT checkpoint, reference = that model, 1 epoch, lr 2e-5, beta 0.1.
- Statistics: GEE logistic regression clustered by program (odds ratios), paired bootstrap for low vs high LM-CC.
