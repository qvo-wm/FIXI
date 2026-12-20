"""Step 1 (GPU, vLLM env): Qwen3-Coder-30B-A3B (AWQ) writes a 'predictable' and a 'convoluted' rewrite of each selected
CodeContests program, 2 samples each, so every program gets versions spread over LM-CC. Behaviour is checked later (s2).
Programs: CodeContests test programs of the teammate's main (72) and held-out (300) runs that have >= 2 valid generator
variants; 200 drawn with seed 0. Output: WORK/cc_programs.jsonl, WORK/llm_rewrites_raw.jsonl"""
import os
import random

from lv_common import CC_DATA, WORK, extract_code, read_jsonl, write_jsonl

MODEL = "QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ"
REV = "c58857a7f41c0920f73d1b56678640f9c02017d7"     # pinned in fixi/pipeline/config.py
N_PROGRAMS = 200
PROMPTS = {
    "llm_low": ("Rewrite this Python program so that it is as easy as possible for a language model to read and predict: "
                "conventional idioms, clear descriptive names, flat and simple control flow. Keep the same algorithm."),
    "llm_high": ("Rewrite this Python program so that it is harder for a reader to follow: unconventional but valid idioms, "
                 "deeper nesting, less obvious control flow and terse names. Keep the same algorithm and time complexity, "
                 "and do not add dead code, comments or randomness."),
}
RULES = ("The new program must read the same input from stdin and print exactly the same output. Do not import new modules. "
         "Do not add comments or docstrings. Return only the complete program in one ```python code block.")


def select_programs():
    progs = []
    for run in ("data_large", "data_heldout"):
        valid = {}
        for c in read_jsonl(os.path.join(CC_DATA, run, "candidates.jsonl")):
            if c["valid"]:
                valid.setdefault(c["id"], []).append(c)
        for p in read_jsonl(os.path.join(CC_DATA, run, "programs_test.jsonl")):
            if len(valid.get(p["id"], [])) >= 2:
                progs.append({**p, "run": run, "key": f"{run}:{p['id']}",
                              "variants": [{"style": c["style"], "code": c["code"]} for c in valid[p["id"]]]})
    progs.sort(key=lambda p: p["key"])
    random.Random(0).shuffle(progs)
    return progs[:N_PROGRAMS]


def main():
    out_p = os.path.join(WORK, "cc_programs.jsonl")
    progs = read_jsonl(out_p) or select_programs()
    if not os.path.exists(out_p):
        write_jsonl(out_p, progs)
    print(len(progs), "programs", flush=True)
    out = os.path.join(WORK, "llm_rewrites_raw.jsonl")
    done = {(r["key"], r["kind"]) for r in read_jsonl(out)}
    from vllm import LLM, SamplingParams
    llm = LLM(MODEL, revision=REV, max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", 0.85)), seed=0)
    tok = llm.get_tokenizer()
    jobs = [(p["key"], k, tok.apply_chat_template([{"role": "user", "content": f"{instr} {RULES}\n\nProblem:\n{p['statement'][:3000]}\n\n"
                                                    f"Program:\n```python\n{p['code']}\n```"}], tokenize=False, add_generation_prompt=True))
            for p in progs for k, instr in PROMPTS.items() if (p["key"], k) not in done]
    print(len(jobs), "rewrite prompts", flush=True)
    if not jobs:
        return
    outs = llm.generate([j[2] for j in jobs], SamplingParams(n=2, temperature=0.7, top_p=0.95, max_tokens=2048, seed=0), use_tqdm=False)
    rows = [{"key": key, "kind": kind, "sample": i, "code": extract_code(o.text) or "", "finish": o.finish_reason}
            for (key, kind, _), r in zip(jobs, outs) for i, o in enumerate(r.outputs)]
    write_jsonl(out, rows, mode="a")
    print("REWRITES DONE", len(rows), flush=True)


if __name__ == "__main__":
    main()
