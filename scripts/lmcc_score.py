"""LM-CC with the authors' released code (github.com/xchen121/lm-cc @ c38a26a), CodeLlama-7B in fp16. Sum over files. python lmcc_score.py TAG..."""
import sys, os, json, time; sys.path.insert(0, os.environ.get("FIXI", "/scratch/qvo/fixi") + "/lmcc")
import torch; from lm_cc import get_code_lmcc, CodeBlockProcessor, TokenEntropyCalculator
FIXI = os.environ["FIXI"]; t0 = time.time(); torch.cuda.set_per_process_memory_fraction(min(1.0, float(os.environ.get("CAP", 16)) * 2**30 / torch.cuda.get_device_properties(0).total_memory))
import glob; p = glob.glob(f"{FIXI}/hf/hub/models--codellama--CodeLlama-7b-hf/snapshots/*")[0]
calc = TokenEntropyCalculator(model_name=p, device_map="cuda", float_type=torch.float16); proc = CodeBlockProcessor(); OUT = f"{FIXI}/results/lmcc_{'_'.join(sys.argv[1:])}.json"; out = json.load(open(OUT)) if os.path.exists(OUT) else {}
for tag in sys.argv[1:]:
    for c in json.load(open(f"{FIXI}/data/cb_{tag}.json")):
        if c["id"] in out: continue
        try: out[c["id"]] = sum(get_code_lmcc(s, calculator=calc, processor=proc) for s in c["files"].values() if s.strip())
        except Exception as e: print("fail", c["id"], type(e).__name__, str(e)[:120])
json.dump(out, open(OUT, "w")); v = sorted(out.values()); print(len(v), "scored", f"{time.time()-t0:.0f}s; median {v[len(v)//2]:.0f}, range {v[0]:.0f}-{v[-1]:.0f}")
