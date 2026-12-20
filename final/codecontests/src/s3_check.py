"""Step 3: the checker V. A variant is valid only if ALL of these hold:
  1. it parses (after the same cleaning as the original),
  2. it imports nothing beyond the original's imports + a safe standard-library list,
  3. it passes every official test,
  4. it prints the same output as the original on the extra (differential) inputs,
  5. it is not much slower: time <= 2 x original + 0.5 s on every test.
Output: data/candidates.jsonl (one row per variant, with valid=True/False and the reason)."""
import os
from collections import Counter
from multiprocessing import Pool

from common import DATA, SAFE_MODULES, append_jsonl, clean, read_jsonl, run_program, same_output, top_imports

RAW = os.path.join(DATA, "candidates_raw.jsonl")
OUT = os.path.join(DATA, "candidates.jsonl")


def limit(t):
    return 2 * t + 0.5


def check(args):
    p, c = args
    row = {"id": p["id"], "style": c["style"]}
    code = clean(c["code"]) if c.get("finish") != "length" else None
    if not code:
        return {**row, "code": c["code"], "valid": False, "reason": "parse"}
    row["code"] = code
    if code.strip() == p["code"].strip():
        return {**row, "valid": False, "reason": "unchanged"}
    try:
        if not top_imports(code) <= (top_imports(p["code"]) | SAFE_MODULES):
            return {**row, "valid": False, "reason": "imports"}
    except SyntaxError:
        return {**row, "valid": False, "reason": "parse"}
    for t, t0 in zip(p["tests"], p["times"]):
        st, out, dt = run_program(code, t["input"], limit(t0))
        if st != "ok" or not same_output(out, t["output"]):
            return {**row, "valid": False, "reason": "slow" if st == "timeout" else "tests"}
    for t in p["diff"]:
        st, out, dt = run_program(code, t["input"], limit(t["t"]))
        if st != "ok" or not same_output(out, t["output"]):
            return {**row, "valid": False, "reason": "slow" if st == "timeout" else "differential"}
    return {**row, "valid": True, "reason": "ok"}


def main():
    progs = {}
    for split in ("train", "val", "test"):
        progs.update({p["id"]: p for p in read_jsonl(os.path.join(DATA, f"programs_{split}.jsonl"))})
    done = {(c["id"], c["style"]) for c in read_jsonl(OUT)}
    jobs = [(progs[c["id"]], c) for c in read_jsonl(RAW) if (c["id"], c["style"]) not in done]
    print(len(jobs), "variants to check", flush=True)
    batch = []
    with Pool(12) as pool:
        for r in pool.imap_unordered(check, jobs, chunksize=4):
            batch.append(r)
            if len(batch) >= 100:
                append_jsonl(OUT, batch); batch = []
    append_jsonl(OUT, batch)
    rows = read_jsonl(OUT)
    print("reasons:", Counter(r["reason"] for r in rows))
    print("valid by style:", {s: f"{sum(r['valid'] for r in rows if r['style']==s)}/{sum(r['style']==s for r in rows)}"
                              for s in sorted({r['style'] for r in rows})})


if __name__ == "__main__":
    main()
