"""Step 6b: DPO after SFT (the proposal's second training stage), then rewrite the VAL and TEST programs with it.
Run after s7_select.py, which picks the SFT checkpoint that DPO starts from.

Pairs, for each TRAIN program: its versions are the original and every valid variant with an LM-CC score (identical code
counted once). A lower-LM-CC version is preferred over a higher-LM-CC one when the gap is more than DELTA (1.0, the SFT
threshold of s5), at most CAP pairs per program, largest gaps first. The prompt is FIXI_PROMPT on the original, as at test time.
Training: the LoRA adapter continues from the chosen SFT checkpoint; the reference model is that SFT model, its log-probs
computed once before training. 1 epoch, lr 2e-5, beta 0.1, batch 1 x 8 accumulation: the settings of the PyPI study
(../../pypi_study/prop/train.py), fixed before training. No checkpoint selection: the model after one epoch is used.
Outputs: data/dpo.jsonl, RUNS/fixi-dpo (adapter), data/dpo_report.json (val), rows with method "fixi_dpo" in rewrites_test.jsonl.
Held-out run: FIXI_DPO_CKPT=<adapter> skips the pairs and the training and only rewrites the test programs."""
import json
import math
import os
import random
import time

from common import DATA, FIXI_PROMPT, RUNS, STATEMENT_CHARS, append_jsonl, read_jsonl

BASE = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
MAX_LEN = 3072                 # same as s6
DELTA, CAP = 1.0, 10
CFG = dict(lr=2e-5, epochs=1, beta=0.1, accum=8, seed=0, delta=DELTA, cap=CAP)
OUT = os.environ.get("FIXI_DPO_OUT", os.path.join(RUNS, "fixi-dpo"))


def build_pairs():
    """-> list of {id, prompt, chosen, rejected, lo, hi}; deterministic."""
    scores = {(r["id"], r["style"]): r["lmcc"] for r in read_jsonl(os.path.join(DATA, "lmcc.jsonl")) if r["lmcc"] is not None}
    variants = {}
    for c in read_jsonl(os.path.join(DATA, "candidates.jsonl")):
        if c["valid"] and (c["id"], c["style"]) in scores:
            variants.setdefault(c["id"], []).append((scores[(c["id"], c["style"])], c["code"]))
    pairs = []
    for p in read_jsonl(os.path.join(DATA, "programs_train.jsonl")):
        if (p["id"], "orig") not in scores:
            continue
        seen, vs = set(), []
        for s, code in [(scores[(p["id"], "orig")], p["code"])] + sorted(variants.get(p["id"], [])):
            if code.strip() not in seen:
                seen.add(code.strip()); vs.append((s, code))
        vs.sort(key=lambda x: x[0])
        cand = [(h[0] - l[0], l, h) for i, l in enumerate(vs) for h in vs[i + 1:] if h[0] - l[0] > DELTA]
        cand.sort(key=lambda z: -z[0])
        prompt = FIXI_PROMPT.format(statement=p["statement"][:STATEMENT_CHARS], code=p["code"])
        ans = lambda code: "```python\n" + code.rstrip("\n") + "\n```"
        pairs += [{"id": p["id"], "prompt": prompt, "chosen": ans(l[1]), "rejected": ans(h[1]), "lo": l[0], "hi": h[0]}
                  for _, l, h in cand[:CAP]]
    return pairs


def train(pairs, sft_ckpt):
    import torch
    import torch.nn.functional as F
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

    random.seed(CFG["seed"]); torch.manual_seed(CFG["seed"])
    tok = AutoTokenizer.from_pretrained(BASE)

    def encode(prompt, completion):  # same encoding as s6_train.py
        p_ids = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=True, add_generation_prompt=True)
        c_ids = tok(completion + "<|im_end|>", add_special_tokens=False)["input_ids"]
        return p_ids + c_ids, len(p_ids)

    E = []
    for d in pairs:
        c, s = encode(d["prompt"], d["chosen"]); r, s2 = encode(d["prompt"], d["rejected"])
        if max(len(c), len(r)) <= MAX_LEN:
            E.append((c, s, r, s2))
    print(f"DPO on {len(E)} of {len(pairs)} pairs (longer ones dropped); start and reference = {sft_ckpt}", flush=True)

    model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0}, attn_implementation="sdpa")
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = PeftModel.from_pretrained(model, sft_ckpt, is_trainable=True)

    def logp(ids, start):
        x = torch.tensor([ids], device=model.device)
        lg = model(input_ids=x, logits_to_keep=len(ids) - start + 1).logits[0, :-1].float()
        return torch.log_softmax(lg, -1).gather(-1, x[0, start:, None])[:, 0].sum()

    model.eval()
    with torch.no_grad():
        ref = [(logp(c, s).item(), logp(r, s2).item()) for c, s, r, s2 in E]
    params = [q for q in model.parameters() if q.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=0.0)
    total = CFG["epochs"] * math.ceil(len(E) / CFG["accum"])
    sch = get_linear_schedule_with_warmup(opt, max(1, total // 20), total)
    model.train(); t0 = time.time(); k = 0; log = []
    for ep in range(CFG["epochs"]):
        order = list(range(len(E))); random.Random(CFG["seed"] + ep).shuffle(order)
        for i, j in enumerate(order):
            c, s, r, s2 = E[j]
            z = CFG["beta"] * ((logp(c, s) - ref[j][0]) - (logp(r, s2) - ref[j][1]))
            (-F.logsigmoid(z) / CFG["accum"]).backward(); log.append(z.item())
            if (i + 1) % CFG["accum"] == 0 or i + 1 == len(E):
                torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sch.step(); opt.zero_grad(); k += 1
                if k % 10 == 0 or i + 1 == len(E):
                    print(f"epoch {ep + 1} step {k}/{total} pair accuracy {sum(x > 0 for x in log) / len(log):.2f} "
                          f"margin {sum(log) / len(log):+.3f} {time.time() - t0:.0f}s", flush=True)
                    log = []
    model.save_pretrained(OUT)
    json.dump({**CFG, "start": sft_ckpt, "pairs": len(E)}, open(os.path.join(OUT, "dpo_config.json"), "w"), indent=2)
    print("DPO DONE", OUT, flush=True)
    del model, opt
    torch.cuda.empty_cache()


def rewrite_test(adapter):
    from s7_select import gate, rewrite_all
    test = read_jsonl(os.path.join(DATA, "programs_test.jsonl"))
    rows = gate(test, rewrite_all(adapter, test), "fixi_dpo")
    path = os.path.join(DATA, "rewrites_test.jsonl")
    keep = [r for r in read_jsonl(path) if r["method"] != "fixi_dpo"]
    if not keep:
        raise SystemExit("rewrites_test.jsonl has no SFT/base rows: run s7_select.py first")
    os.remove(path)
    append_jsonl(path, keep + rows)
    print(f"test rewrites: fixi_dpo {sum(r['valid'] for r in rows)}/{len(test)} valid", flush=True)


def main():
    if os.environ.get("FIXI_DPO_CKPT"):  # held-out run: reuse the main run's DPO adapter
        rewrite_test(os.environ["FIXI_DPO_CKPT"])
        return
    best = json.load(open(os.path.join(DATA, "select_report.json")))["best"]
    sft_ckpt = best if os.path.isabs(best) else os.path.join(RUNS, "fixi-sft", best)
    pairs = build_pairs()
    out = os.path.join(DATA, "dpo.jsonl")
    if os.path.exists(out):
        os.remove(out)
    append_jsonl(out, pairs)
    print(f"{len(pairs)} DPO pairs from {len({p['id'] for p in pairs})} train programs, "
          f"median gap {sorted(p['hi'] - p['lo'] for p in pairs)[len(pairs) // 2]:.2f}", flush=True)
    if not os.path.exists(os.path.join(OUT, "adapter_model.safetensors")):
        train(pairs, sft_ckpt)

    # validation numbers for the record (same measures as s7's select_report), then the test rewrites
    from s7_select import gate, rewrite_all
    val = read_jsonl(os.path.join(DATA, "programs_val.jsonl"))
    rows = gate(val, rewrite_all(OUT, val), "fixi_dpo")
    import torch
    from lmcc_score import Scorer
    score = Scorer()
    pairs_v = []
    for p, r in zip(val, rows):
        o = score(p["code"]); s = o if r["gated"] == p["code"] else score(r["gated"])
        if o is not None and s is not None:
            pairs_v.append((o, s))
    report = {"start": sft_ckpt, "valid_rate": sum(r["valid"] for r in rows) / len(rows),
              "mean_orig_lmcc": sum(o for o, _ in pairs_v) / len(pairs_v),
              "mean_gated_lmcc": sum(s for _, s in pairs_v) / len(pairs_v),
              "share_improved": sum(s < o for o, s in pairs_v) / len(pairs_v)}
    json.dump(report, open(os.path.join(DATA, "dpo_report.json"), "w"), indent=2)
    print("val:", json.dumps(report), flush=True)
    del score
    torch.cuda.empty_cache()
    rewrite_test(OUT)


if __name__ == "__main__":
    main()
