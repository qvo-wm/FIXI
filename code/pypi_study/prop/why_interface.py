"""Which public names changed in candidates rejected for that reason"""
import sys, os, json, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prop.rewrite import *; from fixi_lib.llm import LLM, FIXI
D = f"{FIXI}/data/prop"; C = json.load(open(f"{D}/trial.json")); llm = LLM("teacher", f"{D}/cache.jsonl", conc=1); J = [(c, s) for c in C for s in STYLE]; G = llm.batch([ask(c["files"], s) for c, s in J], n=N, temp=0.8, mt=7000); T = collections.Counter(); seen = set()
for (c, s), g in zip(J, G):
    old = interface(c["files"])
    for o, fin in zip(g["out"], g["fin"]):
        try: new = interface(APPLY["whole"](c["files"], o))
        except Exception as e: T["no code: " + fin + " " + str(e)[:50]] += 1; continue
        bad = [k for k, v in old.items() if new.get(k) != v]
        if bad:
            k = bad[0]; kind = "missing" if k not in new else "class bases" if "(" not in str(old[k]) and isinstance(old[k], list) else "parameters"; T[kind] += 1
            if (c["id"], k) not in seen and len(seen) < 14: seen.add((c["id"], k)); print(c["project"], s, k, kind, str(old[k])[:110], "->", str(new.get(k))[:110])
print(dict(T))
