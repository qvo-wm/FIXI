"""GPU work that loads a model in this process (called by pipeline.run; one process per job so memory is freed afterwards).
    python -m pipeline.gpu CONFIG score VERSIONS.json OUT.json
    python -m pipeline.gpu CONFIG train sft|sft_ext|sft_dpo
    python -m pipeline.gpu CONFIG generate METHOD"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pipeline import config as CF, models as MO
from pipeline.config import jload, jsave

def main(path, cmd, *a):
    cfg = CF.load(path); P = CF.Paths(cfg); m = cfg["models"]
    if cmd == "score":
        sys.path.insert(0, m["lmcc_code"]); from prop.score_code import score_versions
        jsave(score_versions(jload(a[0]), MO.local(m["scorer"])), a[1]); return
    from prop import train as TR
    TR.BASE = MO.local(m["student"]); TR.CFG.update({k: v for k, v in cfg["train"].items() if k in TR.CFG})
    if cmd == "train":
        D = jload(P("pairs.json")); out = P("models", a[0])
        if a[0] == "sft_dpo": TR.dpo(D["dpo"], P("models", "sft"), out)
        else: TR.sft(D[a[0]], out)
    elif cmd == "generate":
        from prop.infer import generate
        C = [c for c in jload(P("codebases.json")) if c["id"] in set(jload(P("split.json"))[cfg["eval"]["split"]])]
        ad = P("models", a[0]) if a[0] in cfg["train"]["models"] else None
        jsave(generate(C, a[0], ad, TR.BASE, cfg["serve"]["student_gpu_fraction"], cfg["train"]["lora_r"]), P(f"gen_{a[0]}.json"))
    else: sys.exit(f"unknown command {cmd}")

if __name__ == "__main__": main(*sys.argv[1:])
