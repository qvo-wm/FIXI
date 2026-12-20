"""Last-token hidden states of a frozen model before it answers. python hidden.py TAG REPO SHA NAME FIELD [SHARD/N]
FIELD: prompt (code + request, the solver's exact prompt) | p_code | p_req"""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch, numpy as np
from transformers import AutoTokenizer, AutoModelForCausalLM
from fixi_lib.llm import FIXI
tag, repo, sha, name, field = sys.argv[1:6]; sh, ns = (int(x) for x in (sys.argv[6] if len(sys.argv) > 6 else "0/1").split("/")); t0 = time.time()
torch.cuda.set_per_process_memory_fraction(min(1.0, 22 * 2**30 / torch.cuda.get_device_properties(0).total_memory))
p = f"{FIXI}/hf/hub/models--{repo.replace('/', '--')}/snapshots/{sha}"; tok = AutoTokenizer.from_pretrained(p)
D = json.load(open(f"{FIXI}/data/clf_{tag}.json"))[sh::ns]; m = AutoModelForCausalLM.from_pretrained(p, dtype=torch.bfloat16).cuda().eval()
n = m.config.num_hidden_layers; layers = sorted({round(n * f) for f in (.25, .4, .5, .6, .75, .9, 1)}); out, memo = [], {}
with torch.no_grad():
    for d in D:
        s = d[field]
        if s not in memo:
            x = tok.apply_chat_template([{"role": "user", "content": s}], add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
            o = m.model(**x, output_hidden_states=True); memo[s] = torch.stack([o.hidden_states[l][0, -1] for l in layers]).float().cpu().numpy().astype(np.float16)
        out.append(memo[s])
np.savez_compressed(f"{FIXI}/results/hid_{tag}_{name}_{field}.s{sh}.npz", last=np.array(out), layers=layers, tid=[d["tid"] for d in D]); print("HID", name, field, len(D), "examples", layers, f"{time.time()-t0:.0f}s")
