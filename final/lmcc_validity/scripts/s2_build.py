"""Step 2 (CPU): build every version the solvers will see, and check behaviour in the sandbox.

CRUXEval (800 functions, one input each): norm = the function after an AST round trip + black (shared formatting);
  short / random = norm with its own names renamed (a, b, c... / meaningless letters). A version is kept only if it returns
  the same value as norm on the input, and a function only if norm returns the gold output.
CodeContests (200 programs from s1): orig (teammate's cleaned program), the 14B generator's valid variants (checked by the
  teammate's checker), llm_low / llm_high (first sample that passes), short / random renames of orig. Our check: parses,
  no new imports, same output as the original on every official test and every extra input, time <= 2x original + 0.5 s.
Output: WORK/versions_{crux,cc}.jsonl, joined in WORK/versions.jsonl {set, prog, version, code, inputs}; build_report_*.json"""
import ast
import json
import os
from collections import Counter
from multiprocessing import Pool

from lv_common import CRUX, WORK, normalise, read_jsonl, rename, run_sandboxed, same_output, write_jsonl

SAFE = {"sys", "math", "collections", "itertools", "functools", "heapq", "bisect", "string", "re", "operator", "fractions",
        "decimal", "copy", "array", "typing", "statistics", "io", "random", "cmath", "numbers", "dataclasses", "enum", "os"}
N_OP = 2   # output-prediction inputs per CodeContests program


def imports(code):
    out = set()
    for n in ast.walk(ast.parse(code)):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module.split(".")[0])
    return out


# ---------------------------------------------------------------- CRUXEval
def crux_value(code, inp):
    st, out, _ = run_sandboxed(code, main_script=f"from main import f\nprint(repr(f({inp})))", timeout=5)
    return out.strip() if st == "ok" else None


def crux_one(r):
    norm = normalise(r["code"])
    if not norm:
        return [], "norm_failed"
    ref = crux_value(norm, r["input"])
    try:
        ok = ref is not None and ast.literal_eval(ref) == ast.literal_eval(r["output"])
    except Exception:
        ok = False
    if not ok:
        return [], "norm_wrong"
    vs = [("norm", norm)]
    for scheme in ("short", "random"):
        c = rename(norm, scheme)
        if c and c.strip() != norm.strip() and crux_value(c, r["input"]) == ref:
            vs.append((scheme, c))
    return [{"set": "crux", "prog": r["id"], "version": v, "code": c, "inputs": [{"input": r["input"], "output": r["output"]}]}
            for v, c in vs], "ok"


# ---------------------------------------------------------------- CodeContests
def cc_check(p, code):
    try:
        if not imports(code) <= (imports(p["code"]) | SAFE):
            return "imports"
    except SyntaxError:
        return "parse"
    for t, t0 in zip(p["tests"], p["times"]):
        st, out, _ = run_sandboxed(code, t["input"], 2 * t0 + 0.5)
        if st != "ok" or not same_output(out, t["output"]):
            return "slow" if st == "timeout" else "tests"
    for t in p["diff"]:
        st, out, _ = run_sandboxed(code, t["input"], 2 * t["t"] + 0.5)
        if st != "ok" or not same_output(out, t["output"]):
            return "slow" if st == "timeout" else "differential"
    return "ok"


def op_inputs(p):
    """As the teammate's s8: small tests with short outputs, shuffled by program id, here the first N_OP."""
    import random
    tests = p["tests"] + [{"input": d["input"], "output": d["output"]} for d in p["diff"]]
    ok = [t for t in tests if len(t["input"]) <= 300 and 0 < len(t["output"].strip()) <= 100]
    random.Random(p["id"]).shuffle(ok)
    return ok[:N_OP]


def cc_one(args):
    p, llm = args
    inputs = op_inputs(p)
    if not inputs:
        return [], {"no_inputs": 1}
    vs, why = [("orig", p["code"])], Counter()
    vs += [(f"gen_{v['style']}", v["code"]) for v in p["variants"]]
    for kind in ("llm_low", "llm_high"):
        for s in sorted((r for r in llm if r["kind"] == kind), key=lambda r: r["sample"]):
            c = normalise(s["code"]) if s["code"] and s["finish"] != "length" else None
            res = "parse" if not c else ("unchanged" if c.strip() == p["code"].strip() else cc_check(p, c))
            why[f"{kind}:{res}"] += 1
            if res == "ok":
                vs.append((kind, c)); break
    for scheme in ("short", "random"):
        c = rename(p["code"], scheme)
        res = "none" if not c else cc_check(p, c)
        why[f"{scheme}:{res}"] += 1
        if res == "ok":
            vs.append((scheme, c))
    seen, out = set(), []
    for v, c in vs:                      # identical code counted once
        if c.strip() not in seen:
            seen.add(c.strip())
            out.append({"set": "cc", "prog": p["key"], "version": v, "code": c, "inputs": inputs})
    return out, why


def main():
    """Usage: python s2_build.py [crux] [cc]   (default both). Each part writes its own file; versions.jsonl joins them."""
    import sys
    parts = sys.argv[1:] or ["crux", "cc"]
    with Pool(int(os.environ.get("LV_PROCS", 8))) as pool:
        if "crux" in parts:
            res = pool.map(crux_one, read_jsonl(CRUX), chunksize=4)
            rep = {"crux": dict(Counter(w for _, w in res)), "versions": dict(Counter(v["version"] for vs, _ in res for v in vs))}
            write_jsonl(os.path.join(WORK, "versions_crux.jsonl"), [v for vs, _ in res for v in vs])
            json.dump(rep, open(os.path.join(WORK, "build_report_crux.json"), "w"), indent=2); print(json.dumps(rep), flush=True)
        if "cc" in parts:
            progs = read_jsonl(os.path.join(WORK, "cc_programs.jsonl"))
            llm = {}
            for r in read_jsonl(os.path.join(WORK, "llm_rewrites_raw.jsonl")):
                llm.setdefault(r["key"], []).append(r)
            res = pool.map(cc_one, [(p, llm.get(p["key"], [])) for p in progs], chunksize=1)
            why = Counter()
            for _, w in res:
                why.update(w)
            rep = {"checks": dict(why), "versions": dict(Counter(v["version"] for vs, _ in res for v in vs))}
            write_jsonl(os.path.join(WORK, "versions_cc.jsonl"), [v for vs, _ in res for v in vs])
            json.dump(rep, open(os.path.join(WORK, "build_report_cc.json"), "w"), indent=2); print(json.dumps(rep), flush=True)
    rows = read_jsonl(os.path.join(WORK, "versions_crux.jsonl")) + read_jsonl(os.path.join(WORK, "versions_cc.jsonl"))
    write_jsonl(os.path.join(WORK, "versions.jsonl"), rows)
    print(len(rows), "versions written")


if __name__ == "__main__":
    main()
