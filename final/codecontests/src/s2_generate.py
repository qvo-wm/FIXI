"""Step 2: the generator (Qwen2.5-Coder-14B-Instruct, FP8 in vLLM) writes 4 variants per program, one per style.
Resumable: (id, style) pairs already in data/candidates_raw.jsonl are skipped.
Run in the vLLM env:  $PY_VLLM s2_generate.py [splits]"""
import json
import os
import sys

from common import DATA, GEN_TEMPLATE, STATEMENT_CHARS, STYLES, append_jsonl, extract_code, read_jsonl

GEN_MODEL = "Qwen/Qwen2.5-Coder-14B-Instruct"
OUT = os.path.join(DATA, "candidates_raw.jsonl")
SPLITS = sys.argv[1:] or ["train", "test"]
CHUNK = 256


def main():
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    tok = AutoTokenizer.from_pretrained(GEN_MODEL)
    done = {(c["id"], c["style"]) for c in read_jsonl(OUT)}
    jobs = []
    for split in SPLITS:
        for p in read_jsonl(os.path.join(DATA, f"programs_{split}.jsonl")):
            for style, instruction in STYLES.items():
                if (p["id"], style) in done:
                    continue
                msg = GEN_TEMPLATE.format(statement=p["statement"][:STATEMENT_CHARS], code=p["code"], instruction=instruction)
                prompt = tok.apply_chat_template([{"role": "user", "content": msg}], tokenize=False, add_generation_prompt=True)
                jobs.append((p["id"], style, prompt))
    print(f"{len(jobs)} generations to do ({len(done)} already done)", flush=True)
    if not jobs:
        return

    llm = LLM(GEN_MODEL, quantization="fp8", max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", 0.6)),
              enable_prefix_caching=True, seed=0)
    sp = SamplingParams(temperature=0.7, top_p=0.95, max_tokens=2048, seed=0)
    for i in range(0, len(jobs), CHUNK):
        chunk = jobs[i:i + CHUNK]
        outs = llm.generate([j[2] for j in chunk], sp, use_tqdm=False)
        rows = []
        for (pid, style, _), o in zip(chunk, outs):
            text = o.outputs[0].text
            rows.append({"id": pid, "style": style, "raw": text, "code": extract_code(text),
                         "finish": o.outputs[0].finish_reason})
        append_jsonl(OUT, rows)
        print(f"done {min(i + CHUNK, len(jobs))}/{len(jobs)}", flush=True)


if __name__ == "__main__":
    main()
