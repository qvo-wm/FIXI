"""Time LoRA classifier training steps on real pilot inputs. python bench_clf.py REPO SHA BATCH ACCUM"""
import sys, os, json, time, glob, random; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from peft import LoraConfig, get_peft_model
from fixi_lib.edits import show
from fixi_lib.llm import FIXI
repo, sha, B = sys.argv[1], sys.argv[2], int(sys.argv[3]); p = f"{FIXI}/hf/hub/models--{repo.replace('/', '--')}/snapshots/{sha}"
cb = {c["id"]: c for c in json.load(open(FIXI + "/data/cb_P.json"))}; T = json.load(open(FIXI + "/data/tasks_P.json")); random.Random(0).shuffle(T)
tok = AutoTokenizer.from_pretrained(p); tok.padding_side = "right"
X = [tok(show(cb[t["cb"]]["files"]) + "\n\nChange request:\n" + t["request"], truncation=True, max_length=8192)["input_ids"] for t in T]
L = sorted(map(len, X)); print(f"{repo}: {len(X)} examples, tokens median {L[len(L)//2]}, p90 {L[int(.9*len(L))]}, max {L[-1]}, mean {sum(L)/len(L):.0f}")
t = time.time(); m = AutoModelForSequenceClassification.from_pretrained(p, num_labels=1, dtype=torch.bfloat16).cuda(); m.config.pad_token_id = tok.pad_token_id
m = get_peft_model(m, LoraConfig(task_type="SEQ_CLS", r=16, lora_alpha=32, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"])); m.gradient_checkpointing_enable(); m.enable_input_require_grads(); print(f"load {time.time()-t:.0f}s")
opt = torch.optim.AdamW([q for q in m.parameters() if q.requires_grad], lr=1e-4)
def batch(i): return {k: v.cuda() for k, v in tok.pad({"input_ids": X[i:i + B]}, return_tensors="pt").items()}
def run(train, secs):
    n = k = 0; t0 = None; i = 0
    while True:
        if i + B > len(X): i = 0
        b = batch(i); i += B
        with torch.set_grad_enabled(train): out = m(**b).logits.squeeze(-1).float()
        if train: torch.nn.functional.binary_cross_entropy_with_logits(out, torch.full_like(out, .3)).backward(); opt.step(); opt.zero_grad()
        torch.cuda.synchronize(); k += 1
        if k == 3: t0 = time.time()                      # skip warm-up
        elif k > 3: n += B
        if t0 and time.time() - t0 > secs: return n / (time.time() - t0)
m.train(); a = run(True, 35); m.eval(); e = run(False, 10)
print(f"train {a:.2f} examples/s, predict {e:.2f} examples/s, peak GPU {torch.cuda.max_memory_allocated()/2**30:.1f} GB")
