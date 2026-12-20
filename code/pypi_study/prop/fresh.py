"""Hidden check inputs for a set, written by the 30B model exactly as for the training codebases.  python prop/fresh.py SET"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from prop.rewrite import add_fresh, FRESH, P
from fixi_lib.llm import LLM, FIXI
tag = sys.argv[1]; D = f"{FIXI}/data/prop"; C = json.load(open(f"{D}/{tag}.json")); G = LLM("teacher", f"{D}/cache.jsonl", conc=48).batch([P.probes(c["files"]) + FRESH for c in C], n=2, temp=0.7, mt=4096)
C = list(ThreadPoolExecutor(12).map(lambda x: add_fresh(x[0], x[1]["out"]), zip(C, G))); json.dump([{k: c[k] for k in ("id", "fresh_scripts", "fresh")} for c in C], open(f"{D}/fresh_{tag}.0.json", "w"))
print("FRESH", tag, len(C), "codebases; fewest inputs", min(len(c["fresh"]) for c in C))
