"""Predict how likely Qwen2.5-Coder-7B is to complete a change. Needs a GPU with ~17 GB free.
  python predict_difficulty.py PROBE.npz --code a.py [b.py ...] --request "text"      or      --selftest"""
import sys, os, json, argparse; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch; from transformers import AutoTokenizer, AutoModelForCausalLM; from fixi_lib import prompts as P
a = argparse.ArgumentParser(); a.add_argument("probe"); a.add_argument("--code", nargs="+"); a.add_argument("--request"); a.add_argument("--selftest", action="store_true"); a = a.parse_args()
M, SHA = "Qwen/Qwen2.5-Coder-7B-Instruct", "c03e6d358207e414f1eca0bb1891e29f1db0e242"; Z = np.load(a.probe); loc = f"{os.environ.get('HF_HOME', '')}/hub/models--{M.replace('/', '--')}/snapshots/{SHA}"; kw = {} if os.path.isdir(loc) else {"revision": SHA}; src = loc if os.path.isdir(loc) else M
tok = AutoTokenizer.from_pretrained(src, **kw); m = AutoModelForCausalLM.from_pretrained(src, dtype=torch.bfloat16, **kw).cuda().eval()
def score(prompt):
    x = tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
    with torch.no_grad(): h = m.model(**x, output_hidden_states=True).hidden_states
    H = np.array([h[l][0, -1].float().cpu().numpy() for l in Z["layers"]]); return float(((H * Z["W"]).sum(1) + Z["b"]).clip(.01, .99).mean())
if a.selftest:
    F = os.environ["FIXI"]; D = {d["tid"]: d for d in json.load(open(F + "/data/clf_F.json"))}; c = json.load(open(F + "/results/probe_check.json"))
    for t, p in ((c["tid"], c["pred"]), (c["tid2"], c["pred2"])): q = score(D[t]["prompt"]); print(t, "expected", round(p, 4), "got", round(q, 4), "OK" if abs(p - q) < .01 else "MISMATCH")
else:
    files = {os.path.basename(f): open(f).read() for f in a.code}; s = score(P.solve(files, a.request, "defs")); print(f"predicted pass rate {s:.2f}; easier than {100*np.mean(Z['train_pred'] < s):.0f}% of the reference tasks")
