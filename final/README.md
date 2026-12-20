# FIXI: everything needed to rerun the final report

This folder holds all the code, data and results behind `../report/fixi_final_report.pdf`. Nothing here depends on
`../code/`, which holds the older working copies and can be deleted.

| Folder | Study | Report section | Rerun without a GPU | Rerun with a GPU |
|---|---|---|---|---|
| `pypi/` | 1. FIXI reproduced on 244 PyPI packages (SFT, DPO, extended SFT; solvers Qwen2.5-Coder-7B and Granite 3.3 8B) | 4 | `python -m pytest -q` (tests only; the results come from the GPU run) | `python -m pipeline.run configs/dec2026_fresh.toml` (about 15–20 h) |
| `codecontests/` | 2. FIXI on CodeContests, first run (SFT) and rerun with SFT + DPO; readers Qwen2.5-Coder-7B, Llama-3.1-8B, DeepSeek-Coder-6.7B | 5 | `bash scripts/stats_only.sh rerun` (minutes) | `bash scripts/rerun_dpo.sh` (about 4.5 h) |
| `lmcc_validity/` | 3. Does LM-CC reflect difficulty for LLMs? Re-analysis of the paper's outputs and a new experiment with three models | 6 | `bash run_analysis.sh` (2 minutes) | see its README (Qwen3-8B alone took about 17 GPU-hours) |

Each folder's `README.md` explains setup, every step, and the settings. Run commands from inside that folder.
The earlier exploratory studies (Section 7) are not rerunnable from here; their result files are in
`pypi/results/earlier_studies/`.

## Where each number in the report comes from

| Report | File |
|---|---|
| Table 3 (Study 1, RQ1) | `pypi/results/prop_rq1.txt` |
| Table 4 (Study 1, RQ2 and RQ3) | `pypi/results/prop_rq2_qwen7b.txt`, `pypi/results/prop_rq3_granite8b.txt` |
| Study 1 trials and training data | `pypi/results/prop_trial_gpt_report.txt`, `prop_trial2_report.txt`, `prop_report.md` |
| Tables 5 and 6 (Study 2) | `codecontests/results/first_run/RESULTS.md`; `codecontests/results/rerun/heldout/analysis.md` |
| Study 2, low vs high LM-CC; Figures 1 and 2 | `codecontests/results/rerun/heldout/low_high.md`, `fig_forest.png`, `fig_between_within.png` |
| Study 2, DPO and checkpoint choice | `codecontests/results/rerun/NOTES.md`, `results/rerun/large/analysis.md` |
| Table 7 (Step 0) | `lmcc_validity/results/step0_paper_check.md` |
| Study 3 results; Figure 3 | `lmcc_validity/results/final/analysis.md` and `.json` (Figure 3: `../report/figures/make_fig_lmcc.py`) |
| Study 3, "predictable" vs "convoluted" | `lmcc_validity/results/final/x1_llm_rewrite_pairs.md` |
| Section 7 (earlier studies) | `pypi/results/earlier_studies/` |

## Common requirements

- Linux with one NVIDIA GPU for the GPU runs (48 GB cards were used; 24–32 GB suffice for Study 3), Python 3.11/3.12,
  and the pinned package lists in each folder (`pypi/configs/requirements.lock`, `codecontests/requirements-*.txt`).
- The LM-CC authors' code, github.com/xchen121/lm-cc at commit c38a26a (each README says where to clone it).
- Models download from Hugging Face at pinned revisions. Only Llama-3.1-8B is gated; `unsloth/Llama-3.1-8B-Instruct` is an
  ungated copy.
- Running model-written code: Studies 1 and 3 use a bubblewrap (`bwrap`) sandbox with no network. Study 2's checker
  (`codecontests/src/common.py`) only sets CPU, memory, file-size and process limits, so run it on a machine where that is
  acceptable.

## Not in git

Trained adapters (rerun them), model weights (downloaded), and in `pypi/` the local `data/` and `chatgpt/` folders (the
December inputs and ChatGPT's rewrites, kept on the machine that ran them).
