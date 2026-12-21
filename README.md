# FIXI: Learning to Reduce LLM-Oriented Code Difficulty

Deep Learning course project, Fall 2026, William & Mary. Md Nahid Siddique & Quan Vo.

FIXI trains a small model (Qwen2.5-Coder-1.5B) to rewrite code so that LM-CC, a published measure of how hard code is
for LLMs, goes down while the code keeps its behaviour. Frozen reader LLMs then test whether the rewrites help them
predict outputs, fix bugs and add features. A third study tests whether LM-CC tracks difficulty for LLMs at all.
The report is [`report/fixi_final_report.pdf`](report/fixi_final_report.pdf).

| Folder | Study |
|---|---|
| `codecontests/` | FIXI on competitive-programming solutions from CodeContests |
| `lmcc_validity/` | Does LM-CC reflect how hard code is for an LLM? |
| `pypi/` | FIXI on 244 small Python libraries from PyPI |
| `report/` | The report (LaTeX and PDF) and the scripts that draw its figures |

## Analyze the saved outputs (no GPU, a few minutes)

Needs Python 3.11 or newer with numpy, scipy, pandas, statsmodels and matplotlib, and git.

```bash
export FIXI_HOME=/tmp/fixi       # working folder (default: ~/fixi)
bash codecontests/analyze.sh
bash lmcc_validity/analyze.sh
bash pypi/analyze.sh
```

## Run the experiments from scratch

Needs Linux with one 48 GB NVIDIA GPU, conda (or mamba), [uv](https://docs.astral.sh/uv/), git,
[bubblewrap](https://github.com/containers/bubblewrap) (`bwrap`), about 250 GB of disk, and internet access to
Hugging Face, PyPI and GitHub. Models download by themselves at pinned revisions.

```bash
export FIXI_HOME=/path/to/a/large/disk/fixi        # environments, data and outputs (default: ~/fixi)
export HF_HOME=$FIXI_HOME/hf                       # model downloads
export LLAMA_ID=unsloth/Llama-3.1-8B-Instruct      # ungated copy of Llama-3.1-8B, so no Hugging Face login is needed

bash codecontests/run_all.sh     # about 6 h
bash lmcc_validity/run_all.sh    # about a day; run codecontests first
bash pypi/run_all.sh             # about 15-20 h
```

Each script sets up its own environments. Every step saves its output and skips finished work, so after a failure just
run the same script again. Models sample again, so numbers will be close to, but not identical with, the report.

Model-written code runs in a sandbox without network in `pypi` and `lmcc_validity`. The `codecontests` checker only
limits CPU time, memory, file size and processes, so run it on a machine where that is acceptable.

## Rebuild the report

```bash
python report/figures/make_fig_cc.py
python report/figures/make_fig_lmcc.py
cd report && pdflatex fixi_final_report && pdflatex fixi_final_report
```

The figure scripts read their data from `$FIXI_HOME`, after `analyze.sh` or a full run.
