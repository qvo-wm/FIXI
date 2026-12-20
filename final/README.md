# FIXI: everything needed to rerun the final report

This folder holds all the code, data and results behind `../report/fixi_final_report.pdf`. Nothing here depends on
`../code/`, which holds the older working copies and can be deleted.

| Folder | Study | Report section | Rerun without a GPU | Rerun with a GPU |
|---|---|---|---|---|
| `pypi/` | FIXI on 244 Python libraries from PyPI (readers Qwen2.5-Coder-7B and Granite 3.3 8B) | 3-4 | `python -m pytest -q` (tests only; the results come from the GPU run) | `python -m pipeline.run configs/dec2026_fresh.toml` (about 15–20 h) |
| `codecontests/` | FIXI on competitive programming (CodeContests), first run (SFT) and rerun with SFT + DPO; readers Qwen2.5-Coder-7B, Llama-3.1-8B, DeepSeek-Coder-6.7B | 3-4 | `bash scripts/stats_only.sh rerun` (minutes) | `bash scripts/rerun_dpo.sh` (about 4.5 h) |
| `lmcc_validity/` | Does LM-CC reflect difficulty for LLMs? Re-analysis of the paper's outputs and a controlled experiment with three models | 5 | `bash run_analysis.sh` (2 minutes) | see its README (Qwen3-8B alone took about 17 GPU-hours) |

Each folder's `README.md` explains setup, every step, and the settings. Run commands from inside that folder.
The earlier exploratory studies are not rerunnable from here; their result files are in `pypi/results/earlier_studies/`.

## Where each number in the report comes from

| Report | File |
|---|---|
| Table 1, libraries | `pypi/results/prop_rq1.txt` |
| Table 1, competitive programming; Table 2 | `codecontests/results/rerun/heldout/analysis.md` (sections 1 and 2; Table 2 averages the three readers) |
| RQ2/RQ3 on libraries | `pypi/results/prop_rq2_qwen7b.txt`, `pypi/results/prop_rq3_granite8b.txt` |
| Lowest vs highest LM-CC rewrite | `codecontests/results/rerun/heldout/low_high.md` |
| DPO behaviour, training details | `codecontests/results/rerun/NOTES.md`, `pypi/results/prop_report.md` |
| Figure 1 | `codecontests/results/rerun/heldout/fig_between_within.png` |
| Table 3 | `lmcc_validity/results/step0_paper_check.md` |
| Figure 2 and the controlled experiment | `lmcc_validity/results/final/analysis.md`, `.json` (figure: `../report/figures/make_fig_lmcc.py`) |
| Easy-to-follow vs hard-to-follow rewrites | `lmcc_validity/results/final/x1_llm_rewrite_pairs.md` (called "predictable" and "convoluted" there) |
| Earlier pilot (Discussion) | `pypi/results/earlier_studies/` |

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
