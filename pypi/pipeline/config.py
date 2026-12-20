"""Run settings: one TOML file per run. Only [data] has to change for new data; every other value has a default here."""
import os, json, gzip, copy, tomllib

DEFAULTS = {
    "data": {
        "codebases": [],          # files (.json list or .jsonl) or folders; see README "Using your own data"
        "split_file": "",         # optional {"train": [ids], "val": [ids], "test": [ids]}
        "test": 0.25, "val": 0.15, "seed": 0,   # used when there is no split_file: a count, or a fraction of the codebases
        "feature_tasks": [],      # optional files of recorded feature tasks; without them the teacher writes tasks
        "max_lines": 400,         # longer codebases are skipped (whole code goes in one prompt)
        "min_probes": 15, "min_coverage": 0.7,   # codebases whose recorded behaviour is too thin are skipped
    },
    "run": {"workdir": "runs/example"},
    "models": {
        "teacher": "QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ@c58857a7f41c0920f73d1b56678640f9c02017d7",
        "student": "Qwen/Qwen2.5-Coder-1.5B-Instruct@2e1fd397ee46e1388853d2af2c993145b0f1098a",
        "scorer": "codellama/CodeLlama-7b-hf@6c284d1468fe6c413cf56183e69b194dcfa27fe6",
        "solvers": ["Qwen/Qwen2.5-Coder-7B-Instruct@c03e6d358207e414f1eca0bb1891e29f1db0e242",
                    "ibm-granite/granite-3.3-8b-instruct@51dd4bc2ade4059a6bd87649d68aa11e4fb2529b"],
        "lmcc_code": "lmcc",      # folder holding the LM-CC authors' code (the lm_cc package)
    },
    "rewrite": {
        "prompt_sets": ["proposal", "lmcc"],   # proposal: the proposal's edit kinds; lmcc: prompts that aim at a lower LM-CC
        "tries": 4, "temperature": 0.8,
        "extra": [],              # rewrites made by another model, checked with the same rules: [{results = "folder or .zip", ids = "optional .ids.json"}]
        "exclude": [],            # [[codebase id, version key, source]] versions found wrong by hand
    },
    "pairs": {"gap": 0.05, "cap": 10},
    "train": {
        "models": ["sft", "sft_dpo", "sft_ext"],
        "maxlen": 12288, "lora_r": 16, "lora_alpha": 32, "lora_dropout": 0.05, "accum": 8,
        "sft_lr": 2e-4, "sft_epochs": 2, "dpo_lr": 2e-5, "dpo_epochs": 1, "beta": 0.1, "seed": 0,
    },
    "eval": {"split": "test", "baselines": ["readable", "lmcc_prompt"], "samples": 4, "predict_per_codebase": 8, "bugs_per_version": 3},
    "serve": {"port": 18431, "teacher_gpu_fraction": 0.9, "teacher_max_seqs": 24, "teacher_max_len": 48000,
              "solver_gpu_mib": 26000, "solver_max_len": 20480, "student_gpu_fraction": 0.45},
}

def merge(a, b):
    o = copy.deepcopy(a)
    for k, v in b.items():
        if k not in o: raise KeyError(f"unknown setting: {k}")
        o[k] = merge(o[k], v) if isinstance(o[k], dict) else v
    return o

def load(path):
    """Settings with defaults filled in; relative paths are taken from the config file's folder."""
    with open(path, "rb") as f: c = merge(DEFAULTS, tomllib.load(f))
    here = os.path.dirname(os.path.abspath(path)); ab = lambda p: p if not p or os.path.isabs(p) else os.path.normpath(os.path.join(here, p))
    d = c["data"]; d["codebases"] = [ab(p) for p in ([d["codebases"]] if isinstance(d["codebases"], str) else d["codebases"])]
    d["feature_tasks"] = [ab(p) for p in ([d["feature_tasks"]] if isinstance(d["feature_tasks"], str) else d["feature_tasks"])]; d["split_file"] = ab(d["split_file"])
    c["run"]["workdir"] = ab(c["run"]["workdir"]); c["models"]["lmcc_code"] = ab(c["models"]["lmcc_code"])
    c["rewrite"]["extra"] = [{"results": ab(e["results"]), "ids": ab(e.get("ids", ""))} for e in c["rewrite"]["extra"]]
    if not d["codebases"]: raise ValueError("[data] codebases is empty: point it at your code")
    c["_path"] = os.path.abspath(path); return c

def short(spec):
    """'org/Name-7B@rev' -> 'name-7b' (a solver's name in file names and on its server)"""
    return spec.split("@")[0].split("/")[-1].lower()

class Paths:
    """Every file a run writes, all under the workdir."""
    def __init__(self, cfg): self.w = cfg["run"]["workdir"]; os.makedirs(self.w, exist_ok=True)
    def __call__(self, *p): return os.path.join(self.w, *p)

def exists(p): return os.path.exists(p) or os.path.exists(p + ".gz")
def jopen(p):
    """Open a JSON file, or its gzipped copy (saved runs keep large files as .json.gz)."""
    return open(p) if os.path.exists(p) or not os.path.exists(p + ".gz") else gzip.open(p + ".gz", "rt")
def jload(p):
    with jopen(p) as f: return json.load(f)
def jsave(o, p):
    tmp = p + ".tmp"; json.dump(o, open(tmp, "w")); os.replace(tmp, p)    # a crashed step leaves no half-written output
