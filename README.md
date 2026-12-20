# FIXI: Learning to Reduce LLM-Oriented Code Difficulty

Deep Learning course project, Fall 2026, William & Mary. Md Nahid Siddique & Quan Vo.

FIXI proposed to train a small model that rewrites code so that LM-CC, a code-difficulty score designed for LLMs, goes down
while behaviour is preserved, and then to test whether the rewritten code is easier for other LLMs.

**Final report: [`report/fixi_final_report.pdf`](report/fixi_final_report.pdf)** (LaTeX source: `report/fixi_final_report.tex`).

## Findings

1. **A small rewriter can learn to keep code correct, but barely lowers LM-CC.** On CodeContests, SFT of Qwen2.5-Coder-1.5B
   gave 39–42% valid rewrites against 14–20% for prompting, and lowered LM-CC by about 3%. On PyPI packages it lowered code-only
   LM-CC by under 1%. DPO broke behaviour on both datasets.
2. **No rewriting method helped any reader model.** Four 6.7–8B models (Qwen2.5-Coder-7B, Granite 3.3 8B, Llama-3.1-8B,
   DeepSeek-Coder-6.7B) were no better at feature addition, output prediction or bug fixing on rewritten code. Even the
   lowest-LM-CC rewrite of a program, against the highest-LM-CC rewrite of the same program, changed accuracy by a few points at most.
3. **LM-CC mostly measures length.** The paper's headline correlations do not reproduce from its own released outputs. Across
   programs, LM-CC predicts difficulty only as well as code length does. Within a program, versions with lower LM-CC are not
   answered more accurately.

## Repository layout

| Path | Contents |
|---|---|
| `report/` | Final report of the whole project (LaTeX, PDF, figures; `figures/make_fig_lmcc.py` makes the new figure) |
| **`final/`** | **Everything needed to rerun the report**, one folder per study, each with its own README: `pypi/` (Study 1), `codecontests/` (Study 2, SFT + DPO), `lmcc_validity/` (Study 3). Start with `final/README.md` |
| `code/` | Older working copies of the same studies (plus the exploratory studies' code). Not needed by `final/`; to be removed |

## Building the report

```bash
cd report
pdflatex fixi_final_report && pdflatex fixi_final_report
```
