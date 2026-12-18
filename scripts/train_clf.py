"""Difficulty classifier: predict the solver's pass rate. One fold, held-out codebases. python train_clf.py TAG MODE FOLD [lr epochs seed]
MODE: both | code | req. Reads data/clf_TAG.json: list of {cb, tid, fold, code, request, y}. Final-epoch predictions are the result (fixed in advance)."""
import sys, os, json, time, random; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch, numpy as np
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
from peft import LoraConfig, get_peft_model
from fixi_lib.llm import FIXI
tag, mode, fold = sys.argv[1], sys.argv[2], int(sys.argv[3]); lr, ep, seed = (float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (1e-4, 4, 0)
REPO, SHA, B = "Qwen/Qwen2.5-Coder-1.5B-Instruct", "2e1fd397ee46e1388853d2af2c993145b0f1098a", 4
CAP = 12 * 2**30; torch.cuda.set_per_process_memory_fraction(min(1.0, CAP / torch.cuda.get_device_properties(0).total_memory))   # hard cap: GPUs are shared
random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); t0 = time.time()
p = f"{FIXI}/hf/hub/models--{REPO.replace('/', '--')}/snapshots/{SHA}"; tok = AutoTokenizer.from_pretrained(p); tok.padding_side = "right"
D = json.load(open(f"{FIXI}/data/clf_{tag}.json"))
txt = {"both": lambda d: d["code"] + "\n\nChange request:\n" + d["request"], "code": lambda d: d["code"], "req": lambda d: "Change request:\n" + d["request"]}[mode]
tail = "\n\nWill a language model make this change correctly?"
for d in D: d["ids"] = tok(txt(d))["input_ids"][-6000:] + tok(tail)["input_ids"]
tr, te = [d for d in D if d["fold"] != fold], [d for d in D if d["fold"] == fold]; assert not {d["cb"] for d in tr} & {d["cb"] for d in te}
m = AutoModelForSequenceClassification.from_pretrained(p, num_labels=1, dtype=torch.bfloat16).cuda(); m.config.pad_token_id = tok.pad_token_id
m = get_peft_model(m, LoraConfig(task_type="SEQ_CLS", r=16, lora_alpha=32, lora_dropout=.05, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"])); m.gradient_checkpointing_enable(); m.enable_input_require_grads()
for q in m.parameters():
    if q.requires_grad: q.data = q.data.float()
m.train()   # from_pretrained returns eval mode, which disables gradient checkpointing and dropout
P = [q for q in m.parameters() if q.requires_grad]; opt = torch.optim.AdamW(P, lr=lr, weight_decay=.01); steps = ep * ((len(tr) + B - 1) // B); sch = get_linear_schedule_with_warmup(opt, steps // 10, steps)
def fwd(b):
    x = {k: v.cuda() for k, v in tok.pad({"input_ids": [d["ids"] for d in b]}, return_tensors="pt").items()}
    with torch.autocast("cuda", dtype=torch.bfloat16): return m(**x).logits.squeeze(-1).float()
def predict(S):
    m.eval(); o = {}; S = sorted(S, key=lambda d: len(d["ids"]))
    with torch.no_grad():
        for i in range(0, len(S), 8): o.update({d["tid"]: float(v) for d, v in zip(S[i:i+8], torch.sigmoid(fwd(S[i:i+8])))})
    m.train(); return o
bce = torch.nn.functional.binary_cross_entropy_with_logits; H = []
for e in range(ep):
    random.shuffle(tr); L = []
    for i in range(0, len(tr), B):
        b = tr[i:i + B]; loss = bce(fwd(b), torch.tensor([d["y"] for d in b]).cuda()); loss.backward(); torch.nn.utils.clip_grad_norm_(P, 1.0); opt.step(); sch.step(); opt.zero_grad(); L.append(loss.item())
    o = predict(te); H.append(o); y = np.array([d["y"] for d in te]); q = np.array([o[d["tid"]] for d in te]).clip(1e-4, 1 - 1e-4)
    print(f"{mode} fold {fold} epoch {e+1}: train loss {np.mean(L):.3f}, test loss {-(y*np.log(q)+(1-y)*np.log(1-q)).mean():.3f}, {time.time()-t0:.0f}s, peak {torch.cuda.max_memory_reserved()/2**30:.1f} GB", flush=True)
json.dump({"mode": mode, "fold": fold, "lr": lr, "ep": ep, "seed": seed, "pred": H[-1], "by_epoch": H, "secs": time.time() - t0}, open(f"{FIXI}/results/clf_{tag}_{mode}_f{fold}_lr{lr:g}_e{ep}_s{seed}.json", "w"))
