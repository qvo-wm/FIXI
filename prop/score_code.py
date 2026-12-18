"""LM-CC with comments and docstrings removed from every version first, so documentation can neither help nor hurt.  python prop/score_code.py SET.SHARD"""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prop.score import controls, FIXI
def score_versions(V, scorer):
    """{id: {version: files}} -> {id: {version: {"lmcc", "toks"}}}: code-only LM-CC summed over files. scorer: local CodeLlama folder"""
    import torch; from lm_cc import get_code_lmcc, CodeBlockProcessor, TokenEntropyCalculator
    calc = TokenEntropyCalculator(model_name=scorer, device_map="cuda", float_type=torch.float16); proc = CodeBlockProcessor(); O = {}
    for cid, v in V.items():
        for nm, fs in v.items(): z = controls(fs)["c_nodocs"]; O.setdefault(cid, {})[nm] = dict(lmcc=sum(get_code_lmcc(s, calculator=calc, processor=proc) for s in z.values() if s.strip()), toks=sum(len(calc.tokenizer(s).input_ids) for s in z.values()))
    return O
if __name__ == "__main__":
  import torch, glob; from lm_cc import get_code_lmcc, CodeBlockProcessor, TokenEntropyCalculator
  tag = sys.argv[1]; D = f"{FIXI}/data/prop"; V = json.load(open(f"{D}/rewrites_{tag}.json")); t0 = time.time(); O = {}
  calc = TokenEntropyCalculator(model_name=glob.glob(f"{FIXI}/hf/hub/models--codellama--CodeLlama-7b-hf/snapshots/*")[0], device_map="cuda", float_type=torch.float16); proc = CodeBlockProcessor()
  for cid, v in V.items():
      for nm, fs in v.items(): z = controls(fs)["c_nodocs"]; O.setdefault(cid, {})[nm] = dict(lmcc=sum(get_code_lmcc(s, calculator=calc, processor=proc) for s in z.values() if s.strip()), toks=sum(len(calc.tokenizer(s).input_ids) for s in z.values()))
  json.dump(O, open(f"{D}/scores_code_{tag}.json", "w")); print(f"CODE_SCORES_DONE {time.time()-t0:.0f}s")
