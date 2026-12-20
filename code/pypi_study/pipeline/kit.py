"""Optional: rewrite kits for a chat model (e.g. ChatGPT) from the TRAINING codebases of a run (never test or validation).
    python -m pipeline.kit CONFIG.toml [--per-kit 18]
Needs the prepare step first. Writes <workdir>/kits/rewrite_kit_<k>.zip and .ids.json and prints the [rewrite] extra lines to add.
Give each zip to the chat model with: "Unpack this zip, read README.md, and follow it from start to finish. Rewrite every codebase
without stopping to ask me questions. Check each one with check.py, then give me results.zip to download."
Save each answer as <workdir>/kits/results_kit_<k>.zip, add the printed lines to the config, then run: python -m pipeline.run CONFIG.toml --force rewrite
(the teacher's earlier answers are cached, so only the new rewrites are checked) and the later steps."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pipeline import config as CF
from pipeline.config import jload

def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    cfg = CF.load(argv[0]); P = CF.Paths(cfg); per = int(argv[argv.index("--per-kit") + 1]) if "--per-kit" in argv else 18
    from prop.make_kit import build
    S = jload(P("split.json")); C = [c for c in jload(P("codebases.json")) if c["id"] in set(S["train"])]
    assert not {c["id"] for c in C} & (set(S["val"]) | set(S["test"])), "kits may only hold training codebases"
    C.sort(key=lambda c: sum(map(len, c["files"].values()))); n = max(1, -(-len(C) // per)); out = P("kits"); os.makedirs(out, exist_ok=True); lines = []
    for k in range(n):
        ids = build(C[k::n], f"rewrite_kit_{k + 1}", out)
        lines.append(f'  {{results = "{out}/results_kit_{k + 1}.zip", ids = "{out}/rewrite_kit_{k + 1}.ids.json"}},')
        print(f"{out}/rewrite_kit_{k + 1}.zip: {len(ids)} codebases")
    print("\nAdd to the config once the results are saved:\n[rewrite]\nextra = [\n" + "\n".join(lines) + "\n]")

if __name__ == "__main__": main(sys.argv[1:])
