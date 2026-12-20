"""Step 4 (GPU, vLLM env): output prediction on every version, by one model.
Usage: python s4_solve.py MODEL_TAG      (qwen3_8b | r1_7b | qwen25c_7b)
Records per sample: correct, reasoning tokens (up to and including </think>; for the non-reasoning model, all output tokens),
output tokens, finish reason. A sample cut off by the token cap counts as wrong (flagged by finish == "length").
Output: WORK/solve_<tag>.jsonl
Sharding (added to split one model over two GPUs; no effect on the answers, as every request has its own fixed seed):
LV_SHARD=i[,j...]/n keeps the prompts whose crc32(prog|version|k) % n is in {i, j, ...} and writes WORK/solve_<tag>.s<i-j>.jsonl. Prompts already in
any solve_<tag>*.jsonl are skipped."""
import os
import sys
import zlib

from lv_common import WORK, cc_answer, crux_answer, crux_correct, read_jsonl, same_output, split_thinking, write_jsonl

MODELS = {
    # tag: (hf id, sampling, samples, max new tokens, thinking)
    "qwen3_8b": ("Qwen/Qwen3-8B", dict(temperature=0.6, top_p=0.95, top_k=20), 2, 8192, True),
    "r1_7b": ("deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", dict(temperature=0.6, top_p=0.95), 2, 8192, True),
    "qwen25c_7b": ("Qwen/Qwen2.5-Coder-7B-Instruct", dict(temperature=0.0), 1, 2048, False),
}
CRUX_PROMPT = ("You are given a Python function and an input to it. Work out what the function returns for this input.\n\n"
               "```python\n{code}\n```\n\nInput: f({inp})\n\n"
               "Give the returned value as a Python literal between [ANSWER] and [/ANSWER], for example [ANSWER]'abc'[/ANSWER].")
CC_PROMPT = ("Here is a Python program and the input it receives on stdin. What exactly does the program print?\n\n"
             "Program:\n```python\n{code}\n```\n\nInput:\n```\n{inp}\n```\n\n"
             "You may reason first. Then give the exact printed output in a final ```output code block.")  # as the teammate's s9


def main():
    tag = sys.argv[1]
    hf, sampling, n, max_new, thinking = MODELS[tag]
    shard = os.environ.get("LV_SHARD")
    parts, sn = (shard.split("/")[0], int(shard.split("/")[1])) if shard else ("0", 1)
    si = {int(x) for x in parts.split(",")}
    out = os.path.join(WORK, f"solve_{tag}.s{parts.replace(',', '-')}.jsonl" if shard else f"solve_{tag}.jsonl")
    done = {(r["set"], r["prog"], r["version"], r["k"]) for f in sorted(os.listdir(WORK))
            if f == f"solve_{tag}.jsonl" or (f.startswith(f"solve_{tag}.s") and f.endswith(".jsonl"))
            for r in read_jsonl(os.path.join(WORK, f))}
    from vllm import LLM, SamplingParams
    from huggingface_hub import snapshot_download
    rev = os.path.basename(snapshot_download(hf, allow_patterns=["config.json"]))
    llm = LLM(hf, revision=rev, dtype="bfloat16", max_model_len=max_new + 4096,
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", 0.85)), enable_prefix_caching=True, seed=0)
    tok = llm.get_tokenizer()
    end_think = tok.convert_tokens_to_ids("</think>") if thinking else None
    jobs = []
    for v in read_jsonl(os.path.join(WORK, "versions.jsonl")):
        for k, t in enumerate(v["inputs"]):
            if (v["set"], v["prog"], v["version"], k) in done:
                continue
            if zlib.crc32(f"{v['prog']}|{v['version']}|{k}".encode()) % sn not in si:
                continue
            msg = (CRUX_PROMPT.format(code=v["code"], inp=t["input"]) if v["set"] == "crux"
                   else CC_PROMPT.format(code=v["code"], inp=t["input"]))
            prompt = tok.apply_chat_template([{"role": "user", "content": msg}], tokenize=False, add_generation_prompt=True)
            jobs.append((v, k, t["output"], prompt))
    jobs.sort(key=lambda j: j[3])
    print(f"{tag} ({hf}@{rev}){' shard ' + shard if shard else ''}: {len(jobs)} prompts x {n} samples", flush=True)
    sp = SamplingParams(n=n, max_tokens=max_new, seed=0, **sampling)
    CH = 1024
    for i in range(0, len(jobs), CH):
        chunk = jobs[i:i + CH]
        res = llm.generate([j[3] for j in chunk], sp, use_tqdm=False)
        rows = []
        for (v, k, gold, _), r in zip(chunk, res):
            for s, o in enumerate(r.outputs):
                ids = list(o.token_ids)
                if thinking:
                    rt = ids.index(end_think) + 1 if end_think in ids else len(ids)
                    reasoning, answer = split_thinking(o.text)
                    if end_think not in ids:
                        answer = ""                       # never finished thinking: no answer
                else:
                    rt, answer = len(ids), o.text
                if v["set"] == "crux":
                    pred = crux_answer(answer); ok = crux_correct(pred, gold)
                else:
                    pred = cc_answer(answer); ok = pred is not None and same_output(pred, gold)
                rows.append({"set": v["set"], "prog": v["prog"], "version": v["version"], "k": k, "model": tag, "sample": s,
                             "correct": bool(ok), "reasoning_tokens": rt, "output_tokens": len(ids), "finish": o.finish_reason,
                             "answer": (pred or "")[-200:]})
        write_jsonl(out, rows, mode="a")
        print(f"{tag}: {min(i + CH, len(jobs))}/{len(jobs)}", flush=True)
    print("SOLVE DONE", tag, flush=True)


if __name__ == "__main__":
    main()
