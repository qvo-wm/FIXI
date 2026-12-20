# Regenerating the data and retraining FIXI

Step-by-step instructions for a person or an AI coding agent. Run every command from this folder (`code/pypi_study/` in the repository, the folder holding this file).
The data and trained models are not in git: this file rebuilds them. `README.md` has the background and `report/` the results of this study; the final report of the whole project is `../../report/`.

## What you get

| Stage | Command | Output (in the run's workdir) |
|---|---|---|
| Codebases | `python scripts/refetch.py` | `data/dec2026/codebases.jsonl`, `split.json` |
| Everything else | `python -m pipeline.run CONFIG.toml` | recorded behaviour, rewrites, LM-CC scores, training pairs, three LoRA adapters, test rewrites, checks, tasks, solver results, `report.txt` |

## 1. Set up (once per machine)

Needs Linux, one NVIDIA GPU with 48 GB (32 GB works if you set a smaller `teacher` in the config), about 120 GB of disk for models, Python 3.12, [uv](https://docs.astral.sh/uv/), and bubblewrap (`bwrap`) or Singularity. Every piece of model-written code runs only inside that sandbox, with no network.

```bash
uv venv --python 3.12 venv && uv pip install --python venv/bin/python -r configs/requirements.lock
source venv/bin/activate
export FIXI=$PWD/work            # holds the local server's key; any writable folder
export HF_HOME=$FIXI/hf          # optional: keep the model downloads there too
# The LM-CC authors' code, pinned to the commit we used (the lm_cc package is in its scripts/ folder):
git clone https://github.com/xchen121/lm-cc lm-cc && git -C lm-cc checkout c38a26afdfc29ee517d734c6b677a4d6c65ec59b
python -m pytest -q test_pipeline.py test_prop.py   # 20 tests, no GPU needed
```

No model needs a Hugging Face login. Each one downloads by itself, at the revision pinned in `pipeline/config.py`, the first time a step needs it.

## 2. Get the data

Choose one.

**A. The same 244 codebases and split as the report (recommended).**
```bash
python scripts/refetch.py        # about 5 minutes; downloads 244 pinned PyPI wheels and checks every file's SHA-256
```
Use `configs/dec2026_fresh.toml`, which already points at `data/dec2026/` and at `lm-cc/scripts`. The list it reads, `configs/dec2026_codebases.json`, holds each codebase's project, version, wheel address, file hashes and split.

**B. New codebases from PyPI.**
```bash
python scripts/collect.py configs/pypi_sample.json data/new/codebases.jsonl 3000 3600   # try 3000 projects, stop after 3600 s
```
`configs/pypi_sample.json` lists 13,000 popular projects (download ranks 2,000 to 15,000); a fifth argument starts further down the list. The collector keeps one module or small package of 100 to 400 non-blank lines per project, under a permissive licence, using the standard library only. It parses the code and never runs it. Copy `configs/example.toml`, set `codebases = ["../data/new/codebases.jsonl"]` and leave `split_file` empty for a seeded random split.

**C. Your own code.** Copy `configs/example.toml` and point `[data] codebases` at a folder (one sub-folder per codebase) or at a `.json`/`.jsonl` file of `{"id": ..., "files": {path: source}}` records. Codebases should be pure Python that runs with no network and no extra packages.

In every case the `prepare` step has the teacher model write the recorded behaviour (probes), keeping only results that stay the same on three runs, and drops codebases whose behaviour is too thin to check. When the config gives no `feature_tasks`, it also writes the feature tasks for the test codebases.

## 3. Optional: rewrites from a chat model such as ChatGPT

In December, ChatGPT rewrote each training codebase once. This added the training examples behind 27 of the 132 SFT codebases. Only training code ever goes to the chat model.
```bash
python -m pipeline.run CONFIG.toml prepare
python -m pipeline.kit CONFIG.toml                 # writes <workdir>/kits/rewrite_kit_<k>.zip and prints config lines
```
Upload each zip to the chat model with this message: *"Unpack this zip, read README.md, and follow it from start to finish. Rewrite every codebase without stopping to ask me questions. Check each one with check.py, then give me results.zip to download."* Save each answer as `<workdir>/kits/results_kit_<k>.zip` and paste the printed `[rewrite] extra` lines into the config. If `rewrite` has already run, run it again with `--force rewrite`; earlier teacher calls are cached. Skip this step and the method still runs on the teacher's rewrites alone.

## 4. Run

```bash
python -m pipeline.run configs/dec2026_fresh.toml           # all steps; safe to stop and restart, finished steps are skipped
python -m pipeline.run configs/dec2026_fresh.toml --list    # which steps are done
```
The steps are prepare, rewrite, score, pairs, train, generate, check, tasks, useful and report; `--help` describes each. Each step starts and stops its own model server on 127.0.0.1 port 18431. Results are in `<workdir>/report.txt`. Compare them with `results/prop_rq1.txt`, `results/prop_rq2_qwen7b.txt` and `results/prop_rq3_granite8b.txt`.

**Time on one 48 GB GPU (estimated from the December timings):**

| Steps | Time |
|---|---|
| prepare, rewrite, score | 6 to 8 h |
| train | 2 to 3 h |
| generate, check, tasks | under 1 h |
| useful | 6 to 8 h, mostly Granite |
| **Total** | **roughly 15 to 20 h** |

A 15-codebase test run finished in about 15 minutes.

**Expect close, not identical, numbers.** The codebases and split are identical, but probes, feature tasks, rewrites and solver attempts are sampled again by the same pinned models. December's feature tasks came from an earlier phase of the project, and `results/prop_report.md` says how they were made.

## 5. Retrain only

Change `[pairs]` or `[train]` in the config, then redo from that step on:
```bash
python -m pipeline.run CONFIG.toml --force pairs train generate check tasks useful report
```
Training settings and their defaults (QLoRA r16, SFT 2 epochs at 2e-4, DPO 1 epoch at 2e-5 with beta 0.1, `maxlen` 12288) are in `pipeline/config.py`. Adapters are saved in `<workdir>/models/sft`, `sft_dpo` and `sft_ext`. To try another student, set `[models] student = "org/name@revision"` and redo `train` onward.

## Rules for an AI agent running this

- Do not edit `prop/`, `fixi_lib/` or the checks to make numbers look better; change only the config. Report failures and negative results as they are.
- Never run model-written code outside `fixi_lib/sandbox.py` or `fixi_lib/box.py`. Never send validation or test codebases to an outside model; `pipeline.kit` only packs training code.
- A rewrite that passes every check is not proven equivalent. Read a sample of the accepted rewrites, and list wrong ones in `[rewrite] exclude` as `[[codebase id, version key, source]]`.
- On a shared GPU machine, check `nvidia-smi` first. The pipeline waits for the GPU memory to free after it stops each server, but it cannot share the GPU with other people's jobs.
- If training runs out of memory, lower `[train] maxlen`. If the teacher does not fit, lower `[serve] teacher_gpu_fraction` or pick a smaller `teacher`.
- `scripts/prop_*.sh`, `scripts/lab.sh` and the `*.sbatch` files are the per-machine scripts of the original run on our lab and cluster. They are kept for the record, and `pipeline/` does the same work on any machine.
