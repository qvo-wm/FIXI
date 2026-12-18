"""Check every method's single rewrite with the same rules; an invalid rewrite falls back to the original code (counted as not preserved).
python prop/judge_gen.py SET METHOD..."""
import sys, os, json; os.environ["AIM"] = "lmcc"; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from prop.rewrite import judge
from fixi_lib.llm import FIXI
tag = sys.argv[1]; D = f"{FIXI}/data/prop"; C = {c["id"]: c for c in json.load(open(f"{D}/{tag}.json"))}; F = {f["id"]: f for f in json.load(open(f"{D}/fresh_{tag}.0.json"))}; V = {c: {"orig": C[c]["files"]} for c in C}; why = {}
for m in sys.argv[2:]:
    G = json.load(open(f"{D}/gen_{tag}_{m}.json")); R = list(ThreadPoolExecutor(12).map(lambda c: (c, *judge({**C[c], **F[c]}, G[c]["text"], G[c]["fin"])), C))
    for c, w, f in R:
        why.setdefault(m, {})[c] = w
        if f: V[c][m] = f
    print(f"{m:14s}", {w: sum(x == w for x in why[m].values()) for w in sorted(set(why[m].values()))})
json.dump(V, open(f"{D}/rewrites_{tag}_eval.0.json", "w")); json.dump(why, open(f"{D}/why_{tag}_eval.json", "w"))
