# Study 1: FIXI reproduced on 244 PyPI packages

The proposal's method, end to end, on small Python packages. Qwen3-Coder-30B (and ChatGPT) write candidate rewrites. The
rewrites are checked against recorded behaviour and scored with code-only LM-CC. Qwen2.5-Coder-1.5B is then trained with
QLoRA SFT, DPO and an extended SFT. Five methods rewrite 60 test packages, and two solvers (Qwen2.5-Coder-7B,
Granite 3.3 8B) do feature addition, output prediction and bug fixing on every version. Report: Section 4 of
`../../report/fixi_final_report.pdf`.

Run every command from this folder (`final/pypi/`). Steps already done are skipped, so a run can be stopped and restarted.

## What is here

| Path | Contents |
|---|---|
| `pipeline/` | The whole method from one config file: `python -m pipeline.run CONFIG.toml` (steps prepare → report) |
| `prop/` | Steps of the method: rewriting, LM-CC scoring (`score_code.py`), training (`train.py`), generation, tasks, solvers, report; `make_kit.py` + `kit/` make ChatGPT rewrite kits |
| `fixi_lib/` | Model client, behaviour checks, sandbox (bubblewrap), statistics |
| `configs/` | `dec2026_fresh.toml` (the report's codebases and split, from scratch), `proposal_dec2026.toml` (the exact December run, needs the local `data/` and `chatgpt/`), `example.toml` (template for new data), `dec2026_codebases.json` (the 244 codebases: wheel, version, file hashes, split), `pypi_sample.json` (13,000 PyPI projects for collecting new codebases), `requirements.lock` |
| `scripts/refetch.py` | Rebuilds the exact 244 codebases from PyPI, hash-checked |
| `scripts/collect.py` | Collects new codebases from PyPI |
| `results/` | The December results quoted in the report: `prop_rq1.txt` (Table 3), `prop_rq2_qwen7b.txt`, `prop_rq3_granite8b.txt` (Table 4), `prop_trial*_report.txt` (trials), `prop_report.md` (notes). `earlier_studies/`: result files of the exploratory studies of Section 7 (their code is not included) |
| `test_*.py` | Unit tests, no GPU: `python -m pytest -q` (38 tests) |
| `data/`, `chatgpt/` | **Not in git, local only.** The December data and the ChatGPT kits with ChatGPT's rewrites (cannot be regenerated). Needed only by `proposal_dec2026.toml` |

## 1. Set up (once per machine)

Needs Linux, one NVIDIA GPU with 48 GB (32 GB works with a smaller `teacher` in the config), about 120 GB of disk for
models, Python 3.12, [uv](https://docs.astral.sh/uv/), bubblewrap (`bwrap`, with user namespaces allowed) and `/dev/shm`.
Model-written code only ever runs inside the bubblewrap sandbox (`fixi_lib/sandbox.py`), with no network.

```bash
uv venv --python 3.12 venv && uv pip install --python venv/bin/python -r configs/requirements.lock
source venv/bin/activate
export FIXI=$PWD/work            # holds the local model server's key; any writable folder
export HF_HOME=$FIXI/hf          # optional: keep model downloads there too
# The LM-CC authors' code, pinned to the commit we used (the lm_cc package is in its scripts/ folder):
git clone https://github.com/xchen121/lm-cc lm-cc && git -C lm-cc checkout c38a26afdfc29ee517d734c6b677a4d6c65ec59b
python -m pytest -q              # 38 tests, no GPU needed
```

No model needs a Hugging Face login. Each downloads by itself, at the revision pinned in `pipeline/config.py`, the first
time a step needs it.

## 2. Get the data (choose one)

**A. The same 244 codebases and split as the report (recommended).**
```bash
python scripts/refetch.py        # about 5 minutes; downloads 244 pinned PyPI wheels and checks every file's SHA-256
```
Then use `configs/dec2026_fresh.toml`, which already points at `data/dec2026/` and at `lm-cc/scripts`.

**B. New codebases from PyPI.**
```bash
python scripts/collect.py configs/pypi_sample.json data/new/codebases.jsonl 3000 3600   # try 3000 projects, stop after 3600 s
```
It keeps one module or small package of 100–400 non-blank lines per project, under a permissive licence, standard library
only. It parses the code and never runs it. Copy `configs/example.toml`, set `codebases = ["../data/new/codebases.jsonl"]`
and leave `split_file` empty for a seeded random split.

**C. Your own code.** Copy `configs/example.toml` and point `[data] codebases` at a folder (one sub-folder per codebase,
or one `.py` file per codebase) or at a `.json`/`.jsonl` file of `{"id": ..., "files": {path: source}}` records. Code
should be pure Python that runs with no network and no extra packages, at most `max_lines` (default 400) long.

In every case the `prepare` step has the teacher write the recorded behaviour (probes), keeping only results that stay the
same on three runs, and drops codebases whose behaviour is too thin to check. Without `feature_tasks` in the config, it also
writes feature tasks for the test codebases.

## 3. Optional: rewrites from a chat model such as ChatGPT

In December, ChatGPT rewrote each training codebase once (27 of the 132 SFT codebases come from it). Only training code
ever goes to the chat model.
```bash
python -m pipeline.run CONFIG.toml prepare
python -m pipeline.kit CONFIG.toml                 # writes <workdir>/kits/rewrite_kit_<k>.zip and prints config lines
```
Upload each zip with: *"Unpack this zip, read README.md, and follow it from start to finish. Rewrite every codebase without
stopping to ask me questions. Check each one with check.py, then give me results.zip to download."* Save each answer as
`<workdir>/kits/results_kit_<k>.zip`, paste the printed `[rewrite] extra` lines into the config, and run
`--force rewrite` if `rewrite` already ran. Without this step the method runs on the teacher's rewrites alone.

## 4. Run

```bash
python -m pipeline.run configs/dec2026_fresh.toml           # all steps
python -m pipeline.run configs/dec2026_fresh.toml --list    # which steps are done
python -m pipeline.run --help                               # what each step does and writes
```
Steps: prepare, rewrite, score, pairs, train, generate, check, tasks, useful, report. Each step starts and stops its own
model server on 127.0.0.1:18431. Results: `<workdir>/report.txt`; compare with `results/prop_rq1.txt`,
`prop_rq2_qwen7b.txt` and `prop_rq3_granite8b.txt`.

| Steps (one 48 GB GPU) | Time |
|---|---|
| prepare, rewrite, score | 6–8 h |
| train | 2–3 h |
| generate, check, tasks | under 1 h |
| useful | 6–8 h, mostly Granite |
| **Total** | **about 15–20 h** |

**Expect close, not identical, numbers.** The codebases and split are identical, but probes, feature tasks, rewrites and
solver attempts are sampled again by the same pinned models. December's feature tasks came from an earlier phase of the
project (`results/prop_report.md`).

**The exact December inputs.** `configs/proposal_dec2026.toml` reads the local `data/raw/prop/` files and the ChatGPT
results in `chatgpt/`. They are not in git; keep this folder's `data/` and `chatgpt/` if you need them.

## 5. Retrain only

Change `[pairs]` or `[train]` in the config, then redo from that step on:
```bash
python -m pipeline.run CONFIG.toml --force pairs train generate check tasks useful report
```
Defaults (`pipeline/config.py`): QLoRA r16, SFT 2 epochs at 2e-4, DPO 1 epoch at 2e-5 with beta 0.1, `maxlen` 12288.
Adapters go to `<workdir>/models/sft`, `sft_dpo` and `sft_ext`. Another student: `[models] student = "org/name@revision"`.

## Rules for an AI agent running this

- Do not edit `prop/`, `fixi_lib/` or the checks to make numbers look better; change only the config. Report failures and
  negative results as they are.
- Never run model-written code outside `fixi_lib/sandbox.py`. Never send validation or test codebases to an outside model;
  `pipeline.kit` only packs training code.
- A rewrite that passes every check is not proven equivalent. Read a sample of accepted rewrites and list wrong ones in
  `[rewrite] exclude` as `[[codebase id, version key, source]]`.
- On a shared GPU machine, check `nvidia-smi` first. If training runs out of memory, lower `[train] maxlen`; if the teacher
  does not fit, lower `[serve] teacher_gpu_fraction` or pick a smaller `teacher`.
