# FIXI: rewriting code for LLMs, and predicting how hard a change is

## Findings
0. **Reproduction of the proposal (main result, December 2026): negative.** Qwen2.5-Coder-1.5B was trained with SFT and DPO, as proposed, to lower LM-CC while keeping behaviour. On 60 unseen codebases it lowered code-only LM-CC by only 0.5-0.9% on average: SFT mostly copied its input, and DPO often broke behaviour. Neither Qwen2.5-Coder-7B nor Granite 3.3 8B did clearly better on the rewrites (feature addition, bug fixing, output prediction). Full report: `results/prop_report.md`; code in `prop/`.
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

## Larger-codebase check (step 4)
Script-made messy versions of larger packages lowered the 7B agent's pass rate by 5.5 points [-10.8, -0.4] (1,856 runs). See `results/step4_report.txt`, `big/`.

## Steps (scripts/)
`collect.py` -> `dedup.py` -> `author_range.sh` (`author.py`, `topup.py`) -> `build_set.py` -> `solve.py` -> `build_final.py` -> `hidden.py`, `train_clf.py`, `lmcc_score.py` -> `final_eval.py` -> `fit_probe.py` -> `predict_difficulty.py`. Rewriting pilot: `rewrite_teacher.py`, `solve.py`, `analyze_pilot.py`, `explore_pilot.py`. `lab.sh` runs commands on and copies files to lab hosts. LM-CC uses the authors' code (github.com/xchen121/lm-cc, commit c38a26a), not included here.

Tests: `python3 -m pytest -q`

## Using the predictor
On a machine with about 17 GB of free GPU memory, with `HF_HOME` set (`source scripts/env.sh` on the lab hosts):

    python scripts/predict_difficulty.py models/difficulty_probe.npz --code a.py b.py --request "Add an optional parameter ..."

It prints the predicted pass rate for Qwen2.5-Coder-7B. It was trained on codebases of roughly 100-400 lines, so treat results on anything much larger as untested.
