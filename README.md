# FIXI: Learning to Reduce LLM-Oriented Code Difficulty

Deep Learning course project, Fall 2026, William & Mary. Md Nahid Siddique & Quan Vo.

FIXI trains a small model (Qwen2.5-Coder-1.5B) to rewrite code so that LM-CC, a published measure of how hard code is
for LLMs, goes down while the code keeps its behaviour. Frozen reader LLMs then test whether the rewrites help them
predict outputs, fix bugs and add features. A third study tests whether LM-CC tracks difficulty for LLMs at all.
The report is [`report/fixi_final_report.pdf`](report/fixi_final_report.pdf).

This repository holds only the code needed to run every experiment again.

| Folder | Study |
|---|---|
| `codecontests/` | FIXI on competitive-programming solutions from CodeContests |
| `lmcc_validity/` | Does LM-CC reflect how hard code is for an LLM? |
| `pypi/` | FIXI on 244 small Python libraries from PyPI |
| `report/` | The report (LaTeX and PDF) and the scripts that draw its figures |

## Requirements

- Linux with one NVIDIA GPU with 48 GB of memory.
- conda (or mamba), [uv](https://docs.astral.sh/uv/), git, and [bubblewrap](https://github.com/containers/bubblewrap)
  (`bwrap`) with unprivileged user namespaces allowed.
- About 250 GB of disk, and internet access to Hugging Face, PyPI and GitHub.

Every model downloads by itself at a pinned revision. No Hugging Face login is needed if you use the ungated copy of
Llama-3.1-8B shown below.

## Run everything

```bash
export FIXI_HOME=/path/to/a/large/disk/fixi        # environments, data and outputs (default: ~/fixi)
export HF_HOME=$FIXI_HOME/hf                       # model downloads (default: ~/.cache/huggingface)
export LLAMA_ID=unsloth/Llama-3.1-8B-Instruct      # ungated copy of Llama-3.1-8B

bash codecontests/run_all.sh     # about 6 h
bash lmcc_validity/run_all.sh    # about a day of GPU time, mostly Qwen3-8B; needs codecontests first
bash pypi/run_all.sh             # about 15-20 h; independent of the other two
```

Each script sets up its own Python environments the first time. Every step saves its output and skips work already done,
so after a failure (for example, another job taking the GPU) just run the same script again.

Models sample again on a rerun, so expect numbers close to, but not identical with, the report.
Model-written code runs in a bubblewrap sandbox without network in `pypi` and `lmcc_validity`. The `codecontests`
checker only limits CPU time, memory, file size and processes, so run it on a machine where that is acceptable.

## Where the results appear

| In the report | Output |
|---|---|
| Table 1 and Table 2 (competitive programming) | `$FIXI_HOME/data_heldout/analysis.md` and `results.md` |
| Table 2, lowest vs highest LM-CC rewrite | `$FIXI_HOME/low_high.md` |
| Table 1 (libraries), RQ2 and RQ3 on libraries | `pypi/runs/dec2026_fresh/report.txt` |
| Table 3 (the LM-CC paper's own data) | `$FIXI_HOME/lmcc/results/step0/step0_paper_check.md` |
| Section 5, controlled experiment | `$FIXI_HOME/lmcc/results/analysis.md` and `analysis.json` |
| Section 5, easy- vs hard-to-follow rewrites | `$FIXI_HOME/lmcc/results/x1_llm_rewrite_pairs.txt` |

## Rebuild the report

```bash
python report/figures/make_fig_cc.py      # Figure 2, from $FIXI_HOME/data_heldout
python report/figures/make_fig_lmcc.py    # Figure 3, from $FIXI_HOME/lmcc/results/analysis.json
cd report && pdflatex fixi_final_report && pdflatex fixi_final_report
```
