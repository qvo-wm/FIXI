"""Step 8: build every version of each TEST program that the readers will see, plus the bug-fixing mutants.
Methods (all gated: if a rewrite fails the checker, the original is used):
  orig          M0  the original program
  m1_readable   M1  base 1.5B model, prompted to make the code readable
  m2_lmcc       M2  base 1.5B model, prompted to lower LM-CC (the metric explained in the prompt)
  base_fixi     base 1.5B model with FIXI's own prompt (the untrained starting point)
  fixi_sft      M3  the trained FIXI rewriter (best checkpoint, from s7)
  fixi_dpo      M4  FIXI after DPO (from s6b)
  bon_low       best-of-4 by LM-CC: the 14B generator's valid variant with the LOWEST LM-CC
  bon_high      control: the same generator's valid variant with the HIGHEST LM-CC
Output: data/versions_test.jsonl rows {id, method, code, rewritten, lmcc, mutants:[code], op_inputs:[{input,output}]}"""
import ast
import hashlib
import json
import os
import random
from multiprocessing import Pool

from common import DATA, STATEMENT_CHARS, append_jsonl, black_format, read_jsonl, run_program, same_output

PROMPTS = {
    "m1_readable": ("Rewrite this Python program to make it more readable for a human programmer: clear names and a simple structure. "
                    "Keep the exact input/output behaviour. Return only the code.\n\n"
                    "Problem:\n{statement}\n\nProgram:\n```python\n{code}\n```"),
    "m2_lmcc": ("Rewrite this Python program to lower its LM-CC (language-model cognitive complexity). LM-CC counts the regions "
                "of code that a code language model finds hard to predict, and how deeply those regions are nested. Lower it by "
                "writing predictable, conventional code: common idioms, descriptive names, flat control flow, and fewer, simpler "
                "blocks. Keep the exact input/output behaviour. Return only the code.\n\n"
                "Problem:\n{statement}\n\nProgram:\n```python\n{code}\n```"),
}
N_MUTANTS, N_OP_INPUTS = 3, 5


# ---------------------------------------------------------------- mutants (one small AST change each)
SWAP_CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
SWAP_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}
SWAP_BOOL = {ast.And: ast.Or, ast.Or: ast.And}


def mutation_sites(tree):
    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            sites += [("cmp", node, i) for i, op in enumerate(node.ops) if type(op) in SWAP_CMP]
        elif isinstance(node, ast.BinOp) and type(node.op) in SWAP_BIN:
            sites.append(("bin", node, None))
        elif isinstance(node, ast.BoolOp):
            sites.append(("bool", node, None))
        elif isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= 10:
            sites.append(("const", node, None))
    return sites


def make_mutant(code, k):
    tree = ast.parse(code)
    kind, node, i = mutation_sites(tree)[k]
    if kind == "cmp":
        node.ops[i] = SWAP_CMP[type(node.ops[i])]()
    elif kind == "bin":
        node.op = SWAP_BIN[type(node.op)]()
    elif kind == "bool":
        node.op = SWAP_BOOL[type(node.op)]()
    else:
        node.value = node.value + 1
    return black_format(ast.unparse(tree))


def all_tests(p):
    return p["tests"] + [{"input": d["input"], "output": d["output"]} for d in p["diff"]]


def mutants_for(args):
    """Up to 3 mutants that fail at least one test but not more than 90% of them (a real, findable bug)."""
    pid, method, code, tests = args
    n_sites = len(mutation_sites(ast.parse(code)))
    order = list(range(n_sites))
    random.Random(hashlib.md5(code.encode()).hexdigest()).shuffle(order)  # same code -> same mutants
    found = []
    for k in order[:25]:
        m = make_mutant(code, k)
        if not m or m.strip() == code.strip() or m in found:
            continue
        fails = 0
        for t in tests:
            st, out, _ = run_program(m, t["input"], 3.0)
            fails += st != "ok" or not same_output(out, t["output"])
        if 1 <= fails <= 0.9 * len(tests):
            found.append(m)
        if len(found) == N_MUTANTS:
            break
    return (pid, code), found


def op_inputs(p):
    """Up to 5 small test inputs with short outputs, the same for every method of this program."""
    ok = [t for t in all_tests(p) if len(t["input"]) <= 300 and 0 < len(t["output"].strip()) <= 100]
    random.Random(p["id"]).shuffle(ok)
    return ok[:N_OP_INPUTS]


# ---------------------------------------------------------------- rewrites from the base model (M1, M2)
def prompt_rewrites(test):
    from s7_select import gate, rewrite_all
    out = {}
    for method, tmpl in PROMPTS.items():
        outs = rewrite_all(None, test, template=tmpl)
        out[method] = {r["id"]: r for r in gate(test, outs, method)}
    return out


def main():
    test = read_jsonl(os.path.join(DATA, "programs_test.jsonl"))
    byid = {p["id"]: p for p in test}
    versions = {}  # (id, method) -> (code, rewritten)

    for p in test:
        versions[(p["id"], "orig")] = (p["code"], False)

    for r in read_jsonl(os.path.join(DATA, "rewrites_test.jsonl")):
        name = {"fixi_sft": "fixi_sft", "fixi_dpo": "fixi_dpo", "base": "base_fixi"}[r["method"]]
        versions[(r["id"], name)] = (r["gated"], r["valid"])

    for method, rows in prompt_rewrites(test).items():
        for pid, r in rows.items():
            versions[(pid, method)] = (r["gated"], r["valid"])

    scores = {(r["id"], r["style"]): r["lmcc"] for r in read_jsonl(os.path.join(DATA, "lmcc.jsonl")) if r["lmcc"] is not None}
    valid = {}
    for c in read_jsonl(os.path.join(DATA, "candidates.jsonl")):
        if c["valid"] and c["id"] in byid and (c["id"], c["style"]) in scores:
            valid.setdefault(c["id"], []).append(c)
    for p in test:
        vs = sorted(valid.get(p["id"], []), key=lambda c: scores[(c["id"], c["style"])])
        versions[(p["id"], "bon_low")] = (vs[0]["code"], True) if vs else (p["code"], False)
        versions[(p["id"], "bon_high")] = (vs[-1]["code"], True) if len(vs) >= 2 else (p["code"], False)

    # LM-CC of every version (original's score reused when the gate fell back)
    from lmcc_score import Scorer
    score = Scorer()
    cache = {}
    lm = {}
    for key, (code, _) in versions.items():
        if code not in cache:
            cache[code] = scores.get((key[0], "orig")) if code == byid[key[0]]["code"] else score(code)
        lm[key] = cache[code]
    del score

    uniq = {(pid, code): m for (pid, m), (code, _) in versions.items()}
    jobs = [(pid, m, code, all_tests(byid[pid])) for (pid, code), m in uniq.items()]
    with Pool(12) as pool:
        muts = dict(pool.map(mutants_for, jobs, chunksize=2))

    out = os.path.join(DATA, "versions_test.jsonl")
    if os.path.exists(out):
        os.remove(out)
    rows = []
    for (pid, m), (code, rewritten) in versions.items():
        p = byid[pid]
        rows.append({"id": pid, "method": m, "code": code, "rewritten": rewritten, "lmcc": lm[(pid, m)],
                     "statement": p["statement"][:STATEMENT_CHARS], "mutants": muts[(pid, code)],
                     "op_inputs": op_inputs(p), "tests": all_tests(p)})
    append_jsonl(out, rows)
    methods = sorted({m for _, m in versions})
    for m in methods:
        rs = [r for r in rows if r["method"] == m]
        ls = [r["lmcc"] for r in rs if r["lmcc"] is not None]
        print(f"{m:12s} rewritten {sum(r['rewritten'] for r in rs):3d}/{len(rs)}  mean LM-CC {sum(ls)/len(ls):6.2f}  "
              f"mutants {sum(len(r['mutants']) for r in rs)}", flush=True)


if __name__ == "__main__":
    main()
