"""QLoRA training of Qwen2.5-Coder-1.5B-Instruct as the rewriter: SFT, then DPO from the SFT adapter (the proposal's Module 3).
Settings fixed before training; no tuning on test codebases.
python prop/train.py sft DATA.json KEY OUTDIR                 (KEY: sft or sft_ext)
python prop/train.py dpo DATA.json SFT_ADAPTER OUTDIR"""
import sys, os, json, math, random, time
import torch, torch.nn.functional as F
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, get_linear_schedule_with_warmup
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi"); SHA = "2e1fd397ee46e1388853d2af2c993145b0f1098a"
BASE = f"{FIXI}/hf/hub/models--Qwen--Qwen2.5-Coder-1.5B-Instruct/snapshots/{SHA}"
CFG = dict(maxlen=12288, lora_r=16, lora_alpha=32, lora_dropout=0.05, accum=8, sft_lr=2e-4, sft_epochs=2, dpo_lr=2e-5, dpo_epochs=1, beta=0.1, seed=0)
def tok_model(adapter=None, trainable=True):
    tok = AutoTokenizer.from_pretrained(BASE)
    m = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0}, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True))
    m = prepare_model_for_kbit_training(m, use_gradient_checkpointing=True)
    m = PeftModel.from_pretrained(m, adapter, is_trainable=trainable) if adapter else get_peft_model(m, LoraConfig(task_type="CAUSAL_LM", r=CFG["lora_r"], lora_alpha=CFG["lora_alpha"], lora_dropout=CFG["lora_dropout"], target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    return tok, m
def encode(tok, prompt, answer):
    p = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True); a = answer + tok.eos_token
    pi, ai = tok(p, add_special_tokens=False)["input_ids"], tok(a, add_special_tokens=False)["input_ids"]; return pi + ai, len(pi)
def answer_logps(m, ids, start, chunk=1024):
    """log-probability of each answer token; logits only for the answer, converted to float a chunk at a time to save memory"""
    x = torch.tensor([ids], device="cuda"); lg = m(input_ids=x, logits_to_keep=len(ids) - start + 1).logits[0, :-1]; y = x[0, start:]
    return torch.cat([torch.log_softmax(lg[i:i + chunk].float(), -1).gather(-1, y[i:i + chunk, None])[:, 0] for i in range(0, len(y), chunk)])
def logp(m, ids, start): return answer_logps(m, ids, start).sum()
def loop(m, n, step, lr, epochs, out, log):
    P = [q for q in m.parameters() if q.requires_grad]; opt = torch.optim.AdamW(P, lr=lr, weight_decay=0.0); T = epochs * math.ceil(n / CFG["accum"]); sch = get_linear_schedule_with_warmup(opt, max(1, T // 20), T); m.train(); t0 = time.time(); k = 0
    for ep in range(epochs):
        order = list(range(n)); random.Random(CFG["seed"] + ep).shuffle(order); run = []
        for i, j in enumerate(order):
            loss, info = step(j); (loss / CFG["accum"]).backward(); run.append(info)
            if (i + 1) % CFG["accum"] == 0 or i + 1 == n:
                torch.nn.utils.clip_grad_norm_(P, 1.0); opt.step(); sch.step(); opt.zero_grad(); k += 1
                if k % 5 == 0 or i + 1 == n: print(f"epoch {ep + 1} step {k}/{T} " + log(run) + f" {time.time() - t0:.0f}s", flush=True); run = []
    m.save_pretrained(out); json.dump(CFG, open(f"{out}/train_config.json", "w")); print("SAVED", out, flush=True)
def sft(examples, out):
    """examples: [{"prompt", "answer"}]"""
    tok, m = tok_model(); E = [encode(tok, d["prompt"], d["answer"]) for d in examples]; keep = [e for e in E if len(e[0]) <= CFG["maxlen"]]; print(f"SFT on {len(keep)} of {len(E)} examples (longer ones dropped)", flush=True)
    def step(j):
        ids, s = keep[j]; l = -answer_logps(m, ids, s).mean(); return l, l.item()
    loop(m, len(keep), step, CFG["sft_lr"], CFG["sft_epochs"], out, lambda r: f"loss {sum(r) / len(r):.4f}")
def dpo(pairs, adapter, out):
    """pairs: [{"prompt", "chosen", "rejected"}]; starts from the SFT adapter, which is also the reference"""
    tok, m = tok_model(adapter); E = []
    for d in pairs:
        c, s = encode(tok, d["prompt"], d["chosen"]); r, s2 = encode(tok, d["prompt"], d["rejected"])
        if max(len(c), len(r)) <= CFG["maxlen"]: E.append([c, s, r, s2])
    print(f"DPO on {len(E)} of {len(pairs)} pairs; reference = the SFT model", flush=True); m.eval()
    with torch.no_grad(): ref = [(logp(m, c, s).item(), logp(m, r, s2).item()) for c, s, r, s2 in E]
    def step(j):
        c, s, r, s2 = E[j]; z = CFG["beta"] * ((logp(m, c, s) - ref[j][0]) - (logp(m, r, s2) - ref[j][1])); return -F.logsigmoid(z), (z.item() > 0, z.item())
    loop(m, len(E), step, CFG["dpo_lr"], CFG["dpo_epochs"], out, lambda r: f"pair accuracy {sum(a for a, _ in r) / len(r):.2f} margin {sum(b for _, b in r) / len(r):+.3f}")
if __name__ == "__main__":
    mode, data = sys.argv[1], json.load(open(sys.argv[2])); n = int(os.environ.get("SMOKE", 0))
    if n: data = {k: sorted(v, key=lambda d: len(d["prompt"]))[-n:] for k, v in data.items()}; CFG["accum"] = 2   # quick check on the longest examples
    random.seed(CFG["seed"]); torch.manual_seed(CFG["seed"])
    sft(data[sys.argv[3]], sys.argv[4]) if mode == "sft" else dpo(data["dpo"], sys.argv[3], sys.argv[4])
