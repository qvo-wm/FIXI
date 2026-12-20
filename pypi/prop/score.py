"""Step 4. LM-CC (authors' released code, CodeLlama-7B, default settings) for every version, summed over files; plus controls that change only layout or documentation.
python prop/score.py SET.SHARD"""
import sys, os, ast, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi"); sys.path.insert(0, FIXI + "/lmcc")
from fixi_lib import mech as M
def controls(files):
    nodoc = {p: ast.unparse(ast.fix_missing_locations(M._Strip().visit(ast.parse(s)))) + "\n" for p, s in files.items()}
    sp = {}
    for p, s in files.items():                          # blank lines only, never inside a multi-line string
        inside = {l for n in ast.walk(ast.parse(s)) if isinstance(n, (ast.Constant, ast.JoinedStr)) and getattr(n, "end_lineno", 0) > n.lineno for l in range(n.lineno, n.end_lineno + 1)}
        sp[p] = "\n".join(l for i, l in enumerate(s.splitlines(), 1) if l.strip() or i in inside) + "\n"
    return {"c_blanklines": sp, "c_nocomments": M.formatting_only(files), "c_nodocs": nodoc}
if __name__ == "__main__":
    import torch, glob, hashlib; from lm_cc import get_code_lmcc, CodeBlockProcessor, TokenEntropyCalculator
    tag = sys.argv[1]; D = f"{FIXI}/data/prop"; V = json.load(open(f"{D}/rewrites_{tag}.json")); t0 = time.time()
    calc = TokenEntropyCalculator(model_name=glob.glob(f"{FIXI}/hf/hub/models--codellama--CodeLlama-7b-hf/snapshots/*")[0], device_map="cuda", float_type=torch.float16); proc = CodeBlockProcessor(); memo = {}; O = {}
    def f(s):
        h = hashlib.sha256(s.encode()).hexdigest()
        if h not in memo: memo[h] = get_code_lmcc(s, calculator=calc, processor=proc)
        return memo[h]
    for cid, v in V.items():
        for nm, fs in {**v, **controls(v["orig"])}.items():
            try: O.setdefault(cid, {})[nm] = dict(lmcc=sum(f(s) for s in fs.values() if s.strip()), lines=sum(1 for s in fs.values() for l in s.splitlines() if l.strip()), chars=sum(map(len, fs.values())), toks=sum(len(calc.tokenizer(s).input_ids) for s in fs.values()))
            except Exception as e: print("fail", cid, nm, type(e).__name__, str(e)[:100], flush=True)
    c = next(iter(V)); memo.clear(); again = sum(f(s) for s in V[c]["orig"].values() if s.strip()); print("repeat score", O[c]["orig"]["lmcc"], again)
    json.dump(O, open(f"{D}/scores_{tag}.json", "w")); print(f"SCORES_DONE {sum(map(len, O.values()))} versions in {time.time()-t0:.0f}s")
