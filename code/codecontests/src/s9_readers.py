"""Step 9: frozen reader models try two tasks on every version of every test program.
  Output prediction (OP): given code + one input, predict the exact output (5 inputs per program, greedy, 1 try).
  Bug fixing (BF): given the statement + a mutant with one injected bug, return a fixed program;
                   success = the fix passes all official tests and matches the original on the extra inputs.
Run in the vLLM env:  $PY_VLLM s9_readers.py <reader_hf_id> <tag>
Output: data/reader_<tag>.jsonl rows {id, method, task, k, ok}"""
import os
import re
import sys
from multiprocessing import Pool

from common import DATA, append_jsonl, extract_code, read_jsonl, run_program, same_output

READER, TAG = sys.argv[1], sys.argv[2]
OUT = os.path.join(DATA, f"reader_{TAG}.jsonl")

OP_PROMPT = ("Here is a Python program and the input it receives on stdin. What exactly does the program print?\n\n"
             "Program:\n```python\n{code}\n```\n\nInput:\n```\n{inp}\n```\n\n"
             "You may reason briefly first. Then give the exact printed output in a final ```output code block.")
BF_PROMPT = ("The Python program below is meant to solve this problem, but it contains exactly one bug. "
             "Find and fix it. Return the complete corrected program in one ```python code block.\n\n"
             "Problem:\n{statement}\n\nProgram:\n```python\n{code}\n```")


def last_block(text):
    blocks = re.findall(r"```[a-zA-Z]*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else text.strip().splitlines()[-1] if text.strip() else ""


def passes(args):
    code, tests = args
    for t in tests:
        st, out, _ = run_program(code, t["input"], 3.0)
        if st != "ok" or not same_output(out, t["output"]):
            return False
    return True


def main():
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    rows = read_jsonl(os.environ.get("FIXI_VERSIONS", os.path.join(DATA, "versions_test.jsonl")))
    done = {(r["id"], r["method"], r["task"], r["k"]) for r in read_jsonl(OUT)}
    tok = AutoTokenizer.from_pretrained(READER)
    chat = lambda m: tok.apply_chat_template([{"role": "user", "content": m}], tokenize=False, add_generation_prompt=True)

    jobs = []  # (key, prompt, payload)
    for r in rows:
        for k, t in enumerate(r["op_inputs"]):
            key = (r["id"], r["method"], "op", k)
            if key not in done:
                jobs.append((key, chat(OP_PROMPT.format(code=r["code"], inp=t["input"])), t["output"]))
        for k, m in enumerate(r["mutants"]):
            key = (r["id"], r["method"], "bf", k)
            if key not in done:
                jobs.append((key, chat(BF_PROMPT.format(statement=r["statement"], code=m)), r["tests"]))
    jobs.sort(key=lambda j: j[1])  # identical prompts land in the same chunk, so each is generated once
    print(f"{READER}: {len(jobs)} prompts, {len(set(j[1] for j in jobs))} distinct", flush=True)
    if not jobs:
        return

    pool = Pool(12)  # created before vLLM starts, so workers are forked without any GPU state
    llm = LLM(READER, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", 0.55)),
              enable_prefix_caching=True, seed=0)
    sp = SamplingParams(temperature=0.0, max_tokens=2048)
    CH = 512
    for i in range(0, len(jobs), CH):
        chunk = jobs[i:i + CH]
        # versions that fell back to the original repeat the same prompt; greedy decoding gives the same answer,
        # so each distinct prompt is generated once and its answer reused
        uniq = list(dict.fromkeys(j[1] for j in chunk))
        gen = {p: o.outputs[0] for p, o in zip(uniq, llm.generate(uniq, sp, use_tqdm=False))}
        texts = [gen[j[1]].text for j in chunk]
        finish = [gen[j[1]].finish_reason for j in chunk]
        bf_idx = [n for n, j in enumerate(chunk) if j[0][2] == "bf"]
        bf_ok = pool.map(passes, [(extract_code(texts[n]), chunk[n][2]) for n in bf_idx], chunksize=2)
        bf_res = dict(zip(bf_idx, bf_ok))
        res = []
        for n, (key, _, payload) in enumerate(chunk):
            ok = bf_res[n] if key[2] == "bf" else same_output(last_block(texts[n]), payload)
            res.append({"id": key[0], "method": key[1], "task": key[2], "k": key[3], "ok": bool(ok),
                        "finish": finish[n], "answer": texts[n][-1500:]})  # kept for error analysis
        append_jsonl(OUT, res)
        print(f"done {min(i + CH, len(jobs))}/{len(jobs)}", flush=True)
    pool.close()


if __name__ == "__main__":
    main()
