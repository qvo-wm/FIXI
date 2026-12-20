"""Step 3b: LM-CC with Qwen2.5-Coder-1.5B as the entropy model, done right.

Why: the authors' code (lm_cc.get_code_with_boundaries / get_question_entropy) assumes a Llama SentencePiece tokenizer:
newline is the token "<0x0A>", a space is "\u2581", and token 0 is a BOS marker that it skips. Qwen's byte-level BPE writes
newline as "Ċ" and space as "Ġ" and adds no BOS, so fed directly the code never sees a line break, finds no block
boundary, and every program scores 0.8*0 + 0.2*1 = 0.2 (what s3 produced). The authors' tree code uses only token
positions, never token text, so we adapt the input instead of their code:
  1. prepend <|endoftext|>, so their "skip token 0" drops it and not the first code token; the entropy math (softmax at
     temperature 1, natural log, probabilities clipped at 1e-10, distribution at position i-1 for token i) is theirs;
  2. decode each token to text and write newline/space the Llama way, so their code reads it unchanged;
  3. Qwen merges a newline with what follows ("\n    ", "\n\n"): split such tokens at newlines so lines line up as with
     CodeLlama, where a newline is its own token; the token's entropy goes on its last piece (CodeLlama puts the
     uncertainty about the next line's indentation on the next line's first token), the other pieces get 0.
Two modes:
  prep  (train env, has black): WORK/lmcc_inputs.jsonl {code_hash, text}, the exact input s3 gave CodeLlama.
  score (any env with torch, transformers, tree_sitter): WORK/features_qwen15.jsonl {code_hash, qwen15_*}; s5 uses these
        in place of the qwen15_* columns of features.jsonl.
Usage: s3b_qwen15.py prep | score"""
import os
import sys

from lv_common import WORK, read_jsonl, write_jsonl

MODEL = os.environ.get("LV_QWEN15", "Qwen/Qwen2.5-Coder-1.5B-Instruct")   # a local snapshot folder works too
TAU = 0.67


def prep():
    import hashlib
    from s3_features import lmcc_input
    seen, out = set(), []
    for v in read_jsonl(os.path.join(WORK, "versions.jsonl")):
        k = hashlib.sha1(v["code"].encode()).hexdigest()
        if k not in seen:
            seen.add(k); out.append({"code_hash": k, "text": lmcc_input(v["code"])})
    write_jsonl(os.path.join(WORK, "lmcc_inputs.jsonl"), out)
    print(len(out), "inputs written")


def qwen_tokens_entropy(model, tok, text):
    import numpy as np
    import torch
    ids = [tok.convert_tokens_to_ids("<|endoftext|>")] + tok(text, add_special_tokens=False)["input_ids"]
    with torch.no_grad():
        logits = model(torch.tensor([ids], device=model.device)).logits[0].float().cpu().numpy()
    z = logits - logits.max(-1, keepdims=True)
    probs = np.exp(z) / np.exp(z).sum(-1, keepdims=True)
    ent = -(probs * np.log(np.clip(probs, 1e-10, 1.0))).sum(-1)
    tokens, ents = [], []
    for i in range(1, len(ids)):
        piece = tok.decode([ids[i]])
        e = float(ent[i - 1])
        parts = []
        while "\n" in piece:                      # split at newlines, keep each "\n" as its own piece
            j = piece.index("\n")
            if j:
                parts.append(piece[:j])
            parts.append("\n"); piece = piece[j + 1:]
        if piece or not parts:
            parts.append(piece)
        for n, p in enumerate(parts):
            tokens.append(p.replace("\n", "<0x0A>").replace(" ", "\u2581"))
            ents.append(e if n == len(parts) - 1 else 0.0)
    return tokens, ents, len(ids) - 1     # like theirs: code tokens only (marker dropped), entropy of each from the position before


def score():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    sys.path.insert(0, os.path.join(os.environ.get("LV_LMCC_DIR", "/scratch/qvo/fixi/cc/lm-cc"), "scripts"))
    from lm_cc.lm_cc import CodeBlockProcessor, get_code_with_boundaries, get_depth_sum, get_total_branch
    inputs = read_jsonl(os.path.join(WORK, "lmcc_inputs.jsonl"))
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32, device_map={"": 0}).eval()
    proc, out, failed = CodeBlockProcessor(), [], 0
    for i, r in enumerate(inputs):
        tokens, ents, n = qwen_tokens_entropy(model, tok, r["text"])
        f = {"code_hash": r["code_hash"], "qwen15_tokens": n, "qwen15_ent_total": float(sum(ents))}
        try:
            text, _, se = get_code_with_boundaries(tokens, ents, threshold=TAU)
            tree = proc.parse_code_blocks(text, tokens=tokens, start_end_tokens=se)
            br, ds = get_total_branch(tree), get_depth_sum(tree, depth=1)
            f.update({"qwen15_t0.67_branch": br, "qwen15_t0.67_depth": ds, "qwen15_t0.67_lmcc": 0.8 * br + 0.2 * ds})
        except Exception as e:  # noqa: BLE001
            failed += 1; print("tree failed", r["code_hash"], repr(e)[:120], flush=True)
        out.append(f)
        if (i + 1) % 500 == 0:
            print(i + 1, "/", len(inputs), flush=True)
    write_jsonl(os.path.join(WORK, "features_qwen15.jsonl"), out)
    print("QWEN15 DONE", len(out), "failed", failed, flush=True)


if __name__ == "__main__":
    {"prep": prep, "score": score}[sys.argv[1]]()
