"""Run the whole method on the data named in a config file.

    python -m pipeline.run CONFIG.toml                 every step, skipping the ones already done
    python -m pipeline.run CONFIG.toml rewrite score   only these steps
    python -m pipeline.run CONFIG.toml --force pairs   redo a step even if its output exists
    python -m pipeline.run CONFIG.toml --list          show the steps and which are done

Steps (outputs in the workdir):
  prepare   load the code, record behaviour (probes), skip thin codebases, split, feature tasks  -> codebases.json split.json feature_tasks.json
  rewrite   teacher writes hidden check inputs and candidate rewrites of the training code   -> fresh.json rewrites_<set>.json
  score     code-only LM-CC of every training version                                        -> scores_<set>.json
  pairs     SFT examples and DPO pairs                                                       -> pairs.json
  train     QLoRA SFT, DPO and extended SFT of the student                                   -> models/<name>/
  generate  every method rewrites the evaluation code once                                   -> gen_<method>.json
  check     same checks for every method, then code-only LM-CC                               -> eval_versions.json eval_why.json eval_scores.json
  tasks     feature, output-prediction and bug-fixing tasks on every evaluation version      -> tasks.json
  useful    each solver attempts every task                                                  -> useful_<solver>.json
  report    RQ1-RQ3 tables                                                                   -> report.txt
Needs one NVIDIA GPU (48 GB for the default 30B teacher), vLLM, and bubblewrap or Singularity for running code safely."""
import os, sys, io, json, time, subprocess, contextlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from concurrent.futures import ThreadPoolExecutor
from pipeline import config as CF, data as DA, models as MO
from pipeline.config import jload, jsave, short

def teacher(cfg, P):
    s = cfg["serve"]
    return MO.server(cfg["models"]["teacher"], "teacher", s["port"], s["teacher_gpu_fraction"], s["teacher_max_len"], P("logs", "teacher.log"), ["--max-num-seqs", str(s["teacher_max_seqs"])])

def gpu(cfg, *args):
    """GPU work that loads a model in-process runs in its own process, so its memory is freed when it ends."""
    MO.wait_free(); subprocess.run([sys.executable, "-m", "pipeline.gpu", cfg["_path"], *args], check=True, cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT})

def llm(P, name, conc):
    from fixi_lib.llm import LLM
    return LLM(name, P(f"cache_{name}.jsonl"), conc=conc)

def eval_codebases(cfg, P):
    C = {c["id"]: c for c in jload(P("codebases.json"))}; F = jload(P("fresh.json"))
    return {i: {**C[i], **F[i]} for i in jload(P("split.json"))[cfg["eval"]["split"]]}

# ---- steps: each returns report lines ----
def prepare(cfg, P):
    C, rep = DA.load(cfg); feat = [t for f in cfg["data"]["feature_tasks"] for t in jload(f)]; ex = ThreadPoolExecutor(12)
    need_probes = any(not c.get("probes") for c in C)
    with (teacher(cfg, P) if need_probes else contextlib.nullcontext()):
        C = DA.add_probes(llm(P, "teacher", 96), C, ex) if need_probes else C
    keep = [c for c in C if DA.enough(cfg, c)]; rep.append(f"{len(keep)} of {len(C)} have enough recorded behaviour (>= {cfg['data']['min_probes']} probes, coverage >= {cfg['data']['min_coverage']})")
    S = DA.split(cfg, [c["id"] for c in keep]); have = {t["cb"] for t in feat}; no_tasks = [c for c in keep if c["id"] in S[cfg["eval"]["split"]] and c["id"] not in have]
    if no_tasks:
        with teacher(cfg, P): feat += DA.add_tasks(llm(P, "teacher", 96), no_tasks, ex)
    jsave(keep, P("codebases.json")); jsave(S, P("split.json")); jsave(feat, P("feature_tasks.json"))
    return rep + [f"split: {', '.join(f'{k} {len(v)}' for k, v in S.items())}; feature tasks on {cfg['eval']['split']}: {sum(t['cb'] in S[cfg['eval']['split']] for t in feat)}"]

def rewrite(cfg, P):
    from prop import rewrite as RW
    C = jload(P("codebases.json")); S = jload(P("split.json")); ex = ThreadPoolExecutor(12); rep = []; r = cfg["rewrite"]
    use = [c for c in C if c["id"] in set(S["train"]) | set(S["val"]) | set(S["test"])]
    with teacher(cfg, P):
        L = llm(P, "teacher", 48); F = {c["id"]: c for c in RW.fresh_for(L, use, ex)}
        jsave({i: {k: c[k] for k in ("fresh_scripts", "fresh")} for i, c in F.items()}, P("fresh.json")); train = [F[i] for i in S["train"]]
        for ps in r["prompt_sets"]:
            V, lines = RW.rewrite_set(L, train, ps == "lmcc", ex, r["tries"], r["temperature"]); jsave(V, P(f"rewrites_{ps}.json")); rep += [f"[{ps}] " + l for l in lines]
    for k, e in enumerate(r["extra"]):        # rewrites made elsewhere, checked with the same rules
        got = DA.read_extra(e["results"], e["ids"]); V = {}
        for i in S["train"]:
            c, f = F[i], got.get(i); why, ok = RW.judge_files(c, f, True) if f and set(f) == set(c["files"]) else ("missing or extra files" if f else "none returned", None)
            V[i] = {"orig": c["files"], **({"combined#0": ok} if ok else {})}
        jsave(V, P(f"rewrites_extra{k + 1}.json")); rep.append(f"[extra{k + 1}] {sum(len(v) > 1 for v in V.values())} of {len(V)} training codebases have a valid rewrite from {os.path.basename(e['results'])}")
    return rep

def sources(cfg): return cfg["rewrite"]["prompt_sets"] + [f"extra{k + 1}" for k in range(len(cfg["rewrite"]["extra"]))]

def score(cfg, P):
    for s in sources(cfg):
        if not os.path.exists(P(f"scores_{s}.json")): gpu(cfg, "score", P(f"rewrites_{s}.json"), P(f"scores_{s}.json"))
    return [f"scored {s}" for s in sources(cfg)]

def pairs(cfg, P):
    from prop.data import collect_items, build
    V = collect_items([(jload(P(f"rewrites_{s}.json")), jload(P(f"scores_{s}.json")), s) for s in sources(cfg)], cfg["rewrite"]["exclude"])
    D, st = build(V, cfg["pairs"]["gap"], cfg["pairs"]["cap"]); jsave(D, P("pairs.json"))
    return [f"{dict(st)}; " + ", ".join(f"{k}: {len(v)} from {len({d['cb'] for d in v})} codebases" for k, v in D.items())]

def train(cfg, P):
    order = [m for m in ("sft", "sft_ext", "sft_dpo") if m in cfg["train"]["models"]]
    if "sft_dpo" in order and "sft" not in order: order.insert(0, "sft")
    for m in order:
        if not os.path.exists(P("models", m, "adapter_config.json")): gpu(cfg, "train", m)
    return [f"trained {', '.join(order)}"]

def methods(cfg): return cfg["eval"]["baselines"] + cfg["train"]["models"]

def generate(cfg, P):
    for m in methods(cfg):
        if not os.path.exists(P(f"gen_{m}.json")): gpu(cfg, "generate", m)
    return [f"generated {', '.join(methods(cfg))}"]

def check(cfg, P):
    from prop.judge_gen import judge_methods
    C = eval_codebases(cfg, P); V, why = judge_methods(C, {m: jload(P(f"gen_{m}.json")) for m in methods(cfg)})
    jsave(V, P("eval_versions.json")); jsave(why, P("eval_why.json")); gpu(cfg, "score", P("eval_versions.json"), P("eval_scores.json"))
    return [f"{m}: {sum(w == 'ok' for w in why[m].values())} of {len(C)} valid" for m in methods(cfg)]

def tasks(cfg, P):
    from prop.tasks import build_tasks
    T = build_tasks(eval_codebases(cfg, P), jload(P("eval_versions.json")), jload(P("feature_tasks.json")), cfg["eval"]["predict_per_codebase"], cfg["eval"]["bugs_per_version"])
    jsave(T, P("tasks.json")); return [f"feature {len(T['feature'])}, predict {sum(map(len, T['predict'].values()))}, bugfix {sum(len(x) for v in T['bugfix'].values() for x in v.values())}"]

def useful(cfg, P):
    from prop.useful import attempt
    C = eval_codebases(cfg, P); T = jload(P("tasks.json")); V = jload(P("eval_versions.json")); s = cfg["serve"]; rep = []
    for spec in cfg["models"]["solvers"]:
        n = short(spec); out = P(f"useful_{n}.json")
        if os.path.exists(out): continue
        with MO.server(spec, n, s["port"], s["solver_gpu_mib"] / MO.gpu_mib()[1], s["solver_max_len"], P("logs", f"{n}.log")):
            R = attempt(llm(P, n, 96), C, T, V, cfg["eval"]["samples"])
        jsave(R, out); rep.append(f"{n}: {len(R)} task-version records")
    return rep

def report(cfg, P):
    from prop.report import rq1, rq2
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print(f"Run: {cfg['_path']}\nEvaluation split: {cfg['eval']['split']}\n"); rq1(jload(P("eval_scores.json")), jload(P("eval_why.json")), methods(cfg))
        for spec in cfg["models"]["solvers"]: rq2(jload(P(f"useful_{short(spec)}.json")), short(spec))
    open(P("report.txt"), "w").write(buf.getvalue()); return buf.getvalue().splitlines()

STEPS = {"prepare": (prepare, ["codebases.json", "split.json", "feature_tasks.json"]), "rewrite": (rewrite, ["fresh.json"]), "score": (score, []), "pairs": (pairs, ["pairs.json"]),
         "train": (train, []), "generate": (generate, []), "check": (check, ["eval_scores.json"]), "tasks": (tasks, ["tasks.json"]), "useful": (useful, []), "report": (report, ["report.txt"])}

def outputs(cfg, step):
    """Files that show a step is done (steps with per-item outputs list them from the config)."""
    return {"rewrite": ["fresh.json"] + [f"rewrites_{s}.json" for s in sources(cfg)], "score": [f"scores_{s}.json" for s in sources(cfg)],
            "train": [f"models/{m}/adapter_config.json" for m in cfg["train"]["models"]], "generate": [f"gen_{m}.json" for m in methods(cfg)],
            "useful": [f"useful_{short(s)}.json" for s in cfg["models"]["solvers"]]}.get(step, STEPS[step][1])

def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    cfg = CF.load(argv[0]); P = CF.Paths(cfg); os.makedirs(P("logs"), exist_ok=True); force = "--force" in argv
    want = [a for a in argv[1:] if not a.startswith("--")] or list(STEPS); bad = [a for a in want if a not in STEPS]
    if bad: sys.exit(f"unknown step(s) {bad}; steps are {list(STEPS)}")
    sys.path.insert(0, cfg["models"]["lmcc_code"])
    if "--list" in argv:
        for s in STEPS: print(f"{s:9s} {'done' if all(os.path.exists(P(o)) for o in outputs(cfg, s)) else '-'}")
        return
    for s in want:
        if not force and all(os.path.exists(P(o)) for o in outputs(cfg, s)): print(f"[{s}] already done"); continue
        t0 = time.time(); print(f"[{s}] running", flush=True); rep = STEPS[s][0](cfg, P)
        with open(P("logs", "steps.log"), "a") as f: f.write(f"{time.strftime('%F %T')} {s} {time.time() - t0:.0f}s\n" + "".join(f"  {l}\n" for l in rep))
        print("".join(f"  {l}\n" for l in rep) + f"[{s}] done in {time.time() - t0:.0f}s", flush=True)

if __name__ == "__main__": main(sys.argv[1:])
