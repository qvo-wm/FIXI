"""Step 3 (GPU, training env): metrics for every distinct code in versions.jsonl.
  LM-CC with the authors' code (github.com/xchen121/lm-cc @ c38a26a, LV_LMCC_DIR/scripts): entropy model CodeLlama-7b-hf,
  float32, tau 0.67, alpha 0.8 (the main setting); its two parts (total branch, depth sum) so any alpha can be recomputed;
  the same at tau 0.5 and 1.0; and with Qwen2.5-Coder-1.5B as the entropy model (tau 0.67).
  NOTE: the qwen15_t0.67_* LM-CC columns written here are invalid (constant 0.2: the authors' code reads only Llama-style
  tokens); s3b_qwen15.py recomputes them correctly and s5 uses those. qwen15 tokens/entropies here are also superseded.
  Baselines: CodeLlama tokens, total and mean token entropy, non-blank lines, cyclomatic complexity (AST count).
The code is passed as the teammate's lmcc_score does: decorator lines dropped, black-formatted.
Output: WORK/features.jsonl {code_hash, ...}"""
import ast
import hashlib
import os
import sys

import torch

from lv_common import WORK, black_format, read_jsonl, write_jsonl

sys.path.insert(0, os.path.join(os.environ.get("LV_LMCC_DIR", "/scratch/qvo/fixi/cc/lm-cc"), "scripts"))
from lm_cc.lm_cc import (CodeBlockProcessor, TokenEntropyCalculator, get_code_with_boundaries,  # noqa: E402
                         get_depth_sum, get_total_branch)

MODELS = {"codellama": "codellama/CodeLlama-7b-hf", "qwen15": "Qwen/Qwen2.5-Coder-1.5B-Instruct"}
TAUS = {"codellama": (0.5, 0.67, 1.0), "qwen15": (0.67,)}


def h(code):
    return hashlib.sha1(code.encode()).hexdigest()


def lmcc_input(code):
    if "@" in code:
        code = "\n".join(l for l in code.split("\n") if not l.strip().startswith("@"))
    return black_format(code) or code


def cyclomatic(code):
    n = 1
    for x in ast.walk(ast.parse(code)):
        if isinstance(x, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.AsyncFor)):
            n += 1
        elif isinstance(x, ast.BoolOp):
            n += len(x.values) - 1
        elif isinstance(x, ast.comprehension):
            n += 1 + len(x.ifs)
    return n


def main():
    codes = {}
    for v in read_jsonl(os.path.join(WORK, "versions.jsonl")):
        codes.setdefault(h(v["code"]), v["code"])
    out = os.path.join(WORK, "features.jsonl")
    done = {r["code_hash"] for r in read_jsonl(out)}
    todo = [(k, c) for k, c in codes.items() if k not in done]
    print(len(codes), "distinct codes,", len(todo), "to score", flush=True)
    if not todo:
        return
    proc = CodeBlockProcessor()
    feats = {k: {"code_hash": k, "lines": len([l for l in c.splitlines() if l.strip()]), "cyclomatic": cyclomatic(c)} for k, c in todo}
    for tag, name in MODELS.items():
        calc = TokenEntropyCalculator(model_name=name, float_type=torch.float32, device_map={"": 0})
        for i, (k, c) in enumerate(todo):
            try:
                tokens, ent = calc.get_question_entropy(lmcc_input(c))
            except Exception as e:  # noqa: BLE001
                print("entropy failed", k, repr(e)[:100], flush=True); continue
            f = feats[k]
            f[f"{tag}_tokens"] = len(tokens); f[f"{tag}_ent_total"] = float(sum(ent)); f[f"{tag}_ent_mean"] = float(sum(ent) / max(1, len(ent)))
            for tau in TAUS[tag]:
                try:
                    text, _, se = get_code_with_boundaries(tokens, ent, threshold=tau)
                    tree = proc.parse_code_blocks(text, tokens=tokens, start_end_tokens=se)
                    br, ds = get_total_branch(tree), get_depth_sum(tree, depth=1)
                    f[f"{tag}_t{tau}_branch"], f[f"{tag}_t{tau}_depth"] = br, ds
                    f[f"{tag}_t{tau}_lmcc"] = 0.8 * br + 0.2 * ds
                except Exception as e:  # noqa: BLE001
                    print("tree failed", tag, tau, k, repr(e)[:100], flush=True)
            if (i + 1) % 500 == 0:
                print(tag, i + 1, "/", len(todo), flush=True)
        del calc
        torch.cuda.empty_cache()
    write_jsonl(out, list(feats.values()), mode="a")
    print("FEATURES DONE", len(feats), flush=True)


if __name__ == "__main__":
    main()
