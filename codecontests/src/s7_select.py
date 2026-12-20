"""Step 7: pick the best checkpoint, then rewrite the TEST programs with it.
For the base model and every checkpoint: rewrite each VAL program (greedy), run the checker V on the rewrite,
and apply the gate (if V fails, keep the original). Score = mean LM-CC of the gated programs (lower is better).
Outputs: data/select_report.json, data/rewrites_{val,test}.jsonl"""
import glob
import json
import os

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from common import DATA, FIXI_PROMPT, RUNS, STATEMENT_CHARS, append_jsonl, extract_code, read_jsonl
from s3_check import check

BASE = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
tok = AutoTokenizer.from_pretrained(BASE, padding_side="left")


def rewrite_all(adapter, progs, bs=int(os.environ.get("FIXI_BS", 8)), template=FIXI_PROMPT):
    model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0})
    if adapter:
        model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    outs = []
    for i in range(0, len(progs), bs):
        chunk = progs[i:i + bs]
        texts = [tok.apply_chat_template([{"role": "user", "content": template.format(
            statement=p["statement"][:STATEMENT_CHARS], code=p["code"])}], tokenize=False, add_generation_prompt=True)
            for p in chunk]
        enc = tok(texts, return_tensors="pt", padding=True).to(model.device)
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=1536, do_sample=False, pad_token_id=tok.pad_token_id)
        for p, g in zip(chunk, gen[:, enc["input_ids"].shape[1]:]):
            n_new = int((g != tok.pad_token_id).sum())
            outs.append({"id": p["id"], "raw": tok.decode(g, skip_special_tokens=True),
                         "finish": "length" if n_new >= 1536 else "stop"})
    del model
    torch.cuda.empty_cache()
    return outs


def gate(progs, outs, tag):
    rows = []
    for p, o in zip(progs, outs):
        r = check((p, {"style": tag, "code": extract_code(o["raw"]), "finish": o["finish"]}))
        rows.append({"id": p["id"], "method": tag, "valid": r["valid"], "reason": r["reason"],
                     "rewrite": r["code"], "gated": r["code"] if r["valid"] else p["code"]})
    return rows


def rewrite_test(path, test):
    test_rows = gate(test, rewrite_all(path, test), "fixi_sft") + gate(test, rewrite_all(None, test), "base")
    out = os.path.join(DATA, "rewrites_test.jsonl")
    if os.path.exists(out):
        os.remove(out)
    append_jsonl(out, test_rows)
    print("test rewrites:", {m: f"{sum(r['valid'] for r in test_rows if r['method']==m)}/{len(test)} valid" for m in ("fixi_sft", "base")})


def main():
    val = read_jsonl(os.path.join(DATA, "programs_val.jsonl"))
    test = read_jsonl(os.path.join(DATA, "programs_test.jsonl"))
    if os.environ.get("FIXI_CKPT"):  # held-out run: reuse an already selected checkpoint, no selection here
        json.dump({"best": os.environ["FIXI_CKPT"], "fixed": True}, open(os.path.join(DATA, "select_report.json"), "w"))
        rewrite_test(os.environ["FIXI_CKPT"], test)
        return
    ckpts = sorted(glob.glob(os.path.join(RUNS, "fixi-sft", "checkpoint-*")), key=lambda s: int(s.rsplit("-", 1)[1]))
    cands = [("base", None)] + [(os.path.basename(c), c) for c in ckpts]

    gated = {name: gate(val, rewrite_all(path, val), name) for name, path in cands}

    from lmcc_score import Scorer  # load the scorer only after the rewriters are freed
    score = Scorer()
    orig = {p["id"]: score(p["code"]) for p in val}
    orig_code = {p["id"]: p["code"] for p in val}
    report = {}
    for name, rows in gated.items():
        pairs = []
        for r in rows:
            o = orig[r["id"]]
            s = o if r["gated"] == orig_code[r["id"]] else score(r["gated"])  # gate fell back -> same score
            r["gated_lmcc"] = s
            if o is not None and s is not None:
                pairs.append((o, s))
        report[name] = {
            "valid_rate": sum(r["valid"] for r in rows) / len(rows),
            "mean_orig_lmcc": sum(o for o, _ in pairs) / len(pairs),
            "mean_gated_lmcc": sum(s for _, s in pairs) / len(pairs),
            "share_improved": sum(s < o for o, s in pairs) / len(pairs),
        }
        print(name, json.dumps(report[name]), flush=True)
    trained = [n for n in report if n != "base"]
    best = min(trained, key=lambda n: (report[n]["mean_gated_lmcc"], -report[n]["valid_rate"]))
    report["best"] = best
    json.dump(report, open(os.path.join(DATA, "select_report.json"), "w"), indent=2)
    print("BEST CHECKPOINT:", best, flush=True)

    out = os.path.join(DATA, "rewrites_val.jsonl")
    if os.path.exists(out):
        os.remove(out)
    append_jsonl(out, [r for rows in gated.values() for r in rows])

    del score
    torch.cuda.empty_cache()
    rewrite_test(dict(cands)[best], test)


if __name__ == "__main__":
    main()
