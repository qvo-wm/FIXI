import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib.llm import FIXI
from fixi_lib import prompts as P
from fixi_lib.edits import show
Z = json.load(open(f"{FIXI}/data/clf_F_compact.json"))
for d in Z["D"]:
    f = Z["files"][d["cb"]]; c = show(f); d.update(code=c, prompt=P.solve(f, d["request"], "defs"), p_code=f"Here is a small Python codebase.\n\n{c}\n\nMake a change requested by a user.", p_req=f"Make this change to a small Python codebase:\n{d['request']}")
json.dump(Z["D"], open(f"{FIXI}/data/clf_F.json", "w")); import hashlib; print("expanded", len(Z["D"]), hashlib.sha256("".join(d["prompt"] + d["p_code"] + d["p_req"] for d in Z["D"]).encode()).hexdigest()[:12])
