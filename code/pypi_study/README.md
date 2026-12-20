# FIXI on PyPI packages: rewriting code for LLMs, and predicting how hard a change is

This folder is the FIXI study on 244 small PyPI packages (the proposal reproduction and the earlier pilot, difficulty predictor and larger-codebase studies). Run every command below from this folder. The CodeContests study is in `../codecontests/`, the LM-CC validity study in `../lmcc_validity/`, and the final report of the whole project in `../../report/`.

## Findings
0. **Reproduction of the proposal (main result, December 2026): negative.** Qwen2.5-Coder-1.5B was trained with SFT and DPO, as proposed, to lower LM-CC while keeping behaviour. On 60 unseen codebases it lowered code-only LM-CC by only 0.5-0.9% on average: SFT mostly copied its input, and DPO often broke behaviour. Neither Qwen2.5-Coder-7B nor Granite 3.3 8B did clearly better on the rewrites (feature addition, bug fixing, output prediction). Report of this study: `report/fixi_report.docx`, `report/fixi_report.tex` (PDF: `report/fixi_report.pdf`); both are generated from `report/content.py` by `report/build_docx.js` and `report/build_tex.py`. Notes: `results/prop_report.md`; code in `prop/`.
1. **Rewriting pilot: no measurable benefit at this scale.** 35 codebases (100-400 lines), 272 tasks, 32,192 attempts. The best rewrite, chosen on half the tasks, changed the pass rate on the other half by -0.3 points (95% CI -1.6 to +1.2). See `results/pilot_report.txt` and `results/pilot_explore.txt` (exploratory).
2. **Difficulty predictor: works, but mostly reads the request, not the code.** 1,756 tasks, 209 unseen codebases. Rank correlation 0.43 (0.38 to 0.49), against 0.14 for LM-CC. See `results/classifier_report.txt`.

## Method
- Codebases: small pure-Python modules or packages from PyPI (ranks 2,000-15,000, permissive licences), near-duplicates removed.
- Tasks: change requests and check calls written by Qwen3-Coder-30B. Expected results are what at least 60% of five independent solutions agree on.
- Label: share of 16 attempts by Qwen2.5-Coder-7B that pass the checks and keep existing behaviour.
- Predictor: ridge regression on the solver's last-token hidden state, averaged over seven layers, before it writes anything.
- Evaluation: five folds split by codebase. Main method, layer averaging and metric were fixed before scoring the new codebases. Pilot codebases are used for training only.

## Limits
Model-written tasks that the teacher could solve; small codebases shown in full; single-shot edits; one solver; only Qwen-family predictors tested.

## Running the method on your own data
**To regenerate the data and retrain from scratch, follow `REPRODUCE.md`** (setup, the exact 244 codebases from PyPI, optional ChatGPT kits, run times, retraining only).

Everything runs from one config file, and only its `[data]` section has to change.
```bash
cp configs/example.toml configs/my_run.toml      # edit [data]: where your code is, and how to split it
python -m pipeline.run configs/my_run.toml        # every step; steps already done are skipped
python -m pipeline.run configs/my_run.toml --list # which steps are done
python -m pipeline.run configs/my_run.toml --force pairs train   # redo some steps (e.g. after changing [pairs] or [train])
```
**Your code** (`[data] codebases`) can be any mix of:
- a folder: each sub-folder is one codebase (all its `.py` files, with tests left out), and each top-level `.py` file is a one-file codebase;
- a `.jsonl` file (one record per line) or a `.json` list of records: `{"id": "mylib", "files": {"mylib/__init__.py": "...", "mylib/core.py": "..."}}`.

Codebases should be pure Python that runs without network or extra packages, short enough to show in one prompt (`max_lines`, default 400).

**Recorded behaviour.** Rewrites are checked against "probes": calls into the public interface whose results are recorded. Records may bring their own (`probe_scripts`: a list of Python sources defining `probe_*()` functions; `probes`: `{"<script index>:<function>": result}`, recorded by `fixi_lib.check.probe_results`). Otherwise the teacher writes them, keeping only calls that give the same result on three runs. Codebases with too little recorded behaviour (`min_probes`, `min_coverage`) are skipped.

**Feature tasks** (optional, `[data] feature_tasks`): a list of `{"cb": codebase id, "tid", "request", "tests", "want", "keep_probes"}` in the format written by `fixi_lib/tasks.py`. Test codebases without any get tasks from the teacher.

**What runs**, in order (`python -m pipeline.run --help` lists the outputs):
1. **prepare:** load, record behaviour, split, feature tasks.
2. **rewrite:** the teacher writes hidden check inputs and candidate rewrites. Rewrites made elsewhere, such as ChatGPT kits from `prop/make_kit.py`, can be added in `[rewrite] extra`.
3. **score:** code-only LM-CC.
4. **pairs:** SFT examples and DPO pairs.
5. **train:** QLoRA SFT, DPO and extended SFT.
6. **generate:** each method rewrites the test code.
7. **check:** the same checks for every method.
8. **tasks:** feature addition, output prediction and planted bugs.
9. **useful:** each solver attempts the tasks.
10. **report:** `report.txt` in the workdir.

**Needs:** Linux with one NVIDIA GPU (48 GB for the default 30B teacher; 32 GB is enough with a smaller teacher), Python 3.11+ with the packages in `configs/requirements.lock` (vLLM, transformers, peft, bitsandbytes), bubblewrap or Singularity (generated code only ever runs inside it), and the LM-CC authors' code (github.com/xchen121/lm-cc at commit c38a26a; `[models] lmcc_code` names its `scripts/` folder). Models are downloaded from Hugging Face at the pinned revisions on first use.

`configs/proposal_dec2026.toml` is the December 2026 run on our 244 PyPI codebases. That run itself used the per-machine scripts in `scripts/prop_*.sh` (they still work with `prop/`, but are tied to our lab).

## Larger-codebase check (step 4)
Script-made messy versions of larger packages lowered the 7B agent's pass rate by 5.5 points [-10.8, -0.4] (1,856 runs). See `results/step4_report.txt`, `big/`.

## Steps (scripts/)
`collect.py` -> `dedup.py` -> `author_range.sh` (`author.py`, `topup.py`) -> `build_set.py` -> `solve.py` -> `build_final.py` -> `hidden.py`, `train_clf.py`, `lmcc_score.py` -> `final_eval.py` -> `fit_probe.py` -> `predict_difficulty.py`. Rewriting pilot: `rewrite_teacher.py`, `solve.py`, `analyze_pilot.py`, `explore_pilot.py`. `lab.sh` runs commands on and copies files to lab hosts. LM-CC uses the authors' code (github.com/xchen121/lm-cc, commit c38a26a), not included here.

Tests: `python3 -m pytest -q`

## Using the predictor
On a machine with about 17 GB of free GPU memory, with `HF_HOME` set (`source scripts/env.sh` on the lab hosts):

    python scripts/predict_difficulty.py models/difficulty_probe.npz --code a.py b.py --request "Add an optional parameter ..."

It prints the predicted pass rate for Qwen2.5-Coder-7B. It was trained on codebases of roughly 100-400 lines, so treat results on anything much larger as untested.
