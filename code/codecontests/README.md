# FIXI on CodeContests

This folder is the FIXI study on CodeContests programs, the dataset named in the proposal (run by Md Nahid Siddique). The study on PyPI packages is in `../pypi_study/`, the LM-CC validity study in `../lmcc_validity/`, and the final report of the whole project in `../../report/`.

**Question:** if a small model learns to rewrite code so that its LM-CC (an LLM-oriented difficulty score) goes down, do other LLMs then understand the code better?

**Answer:** the model learns the rewriting, but the rewritten code is not easier for other LLMs. Full results: **[RESULTS.md](RESULTS.md)**.

| | Result (300 held-out programs) |
|---|---|
| Valid rewrites | FIXI 42%, prompting 14–20% |
| LM-CC | FIXI 32.62 → 31.38, prompting about 32.3 |
| Reader accuracy, FIXI vs original | no change: odds ratio 0.99 (output prediction), 0.94 (bug fixing) |
| Low vs high LM-CC rewrite | no significant difference: odds ratio 1.05 and 1.10 |

**Rerun with DPO (December 19, 2026).** The same data, rerun with the proposal's second training stage (SFT then DPO, `src/s6b_dpo.py`) and a direct low vs high LM-CC comparison (`src/s13_low_high.py`). DPO broke behaviour (10% valid rewrites, against 39% for SFT); no method changed reader accuracy significantly. Notes and tables: `results/rerun_2026-12-19/NOTES.md`, `large_final/`, `heldout_final/` (with `low_high.md`).

## How it works

1. **Select** CodeContests programs (12–60 lines) that pass their official tests.
2. **Generate** 4 rewrites per program with Qwen2.5-Coder-14B.
3. **Check** each rewrite: same behaviour on all tests and on extra inputs.
4. **Score** valid rewrites with LM-CC.
5. **Train** FIXI (Qwen2.5-Coder-1.5B, LoRA) on each program's lowest-LM-CC rewrite.
6. **Evaluate**: three reader models (Qwen-7B, Llama-8B, DeepSeek-6.7B) predict outputs and fix bugs on the original and on 6 rewritten versions.

## Folder layout

| Path | Contents |
|---|---|
| `RESULTS.md` | Results and conclusions |
| `src/` | One script per pipeline step (`s1_select.py` … `s11_analysis.py`, plus `s12_seeds.py` and `s7b_sweep.py`) |
| `scripts/` | Setup and the four stages: `run_pilot.sh`, `run_main.sh`, `run_heldout.sh`, `run_extras.sh` |
| `config.sh` | All paths and settings |
| `results/` | Tables and figures for each run: `small` (pilot), `large` (main), `heldout` |
| `data/` | All data (gzipped JSON lines): programs, rewrites, LM-CC scores, training set, reader answers |

## Running it

Needs Linux, one NVIDIA GPU with about 40 GB of free memory, conda, and about 100 GB of disk. For Llama-3.1-8B, accept its licence on Hugging Face and run `huggingface-cli login`.

```bash
cd code/codecontests
bash scripts/setup_envs.sh        # Python environments + LM-CC code
bash scripts/download_models.sh   # dataset and models
bash scripts/run_pilot.sh         # pilot run, about 2.5 h
bash scripts/run_main.sh          # main run, about 3 h
bash scripts/run_heldout.sh       # 300 held-out programs, about 2 h
bash scripts/run_extras.sh        # seed and epoch checks, about 1 h
```

Paths default to `~/fixi`; change them in `config.sh` or with environment variables. Each step resumes where it stopped.

To recompute the statistics without a GPU, use the provided data:

```bash
mkdir -p ~/fixi/data_heldout
for f in data/heldout/*.gz; do gunzip -c "$f" > ~/fixi/data_heldout/$(basename "${f%.gz}"); done
cd src && FIXI_RUN=heldout python s10_stats.py && FIXI_RUN=heldout python s11_analysis.py
```

## Using the trained model

The trained LoRA adapter (74 MB) is not stored in git. `scripts/run_main.sh` trains it again (about 10 minutes of training), or ask the authors for a copy. Load it with:

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
tok = AutoTokenizer.from_pretrained(base)
model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(base), "path/to/fixi-sft-main-epoch1")
# The prompt is FIXI_PROMPT in src/common.py. Check each rewrite with src/s3_check.py before using it.
```
