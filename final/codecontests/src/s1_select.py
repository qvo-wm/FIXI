"""Step 1: pick CodeContests problems with one Python 3 solution that passes its tests on this machine.
Output: data/programs_{train,val,test}.jsonl
Each program keeps: statement, cleaned code, official tests, extra (differential) inputs with the original's
outputs, and the original's run time per test."""
import glob
import os
import random
from multiprocessing import Pool

import pyarrow.parquet as pq

from common import DATA, SAFE_MODULES, append_jsonl, clean, run_program, same_output, top_imports

HF = os.path.join(os.path.expanduser(os.environ.get("HF_HOME", "~/.cache/huggingface")),
                  "hub", "datasets--deepmind--code_contests", "snapshots")
# programs to keep per split; the large run sets FIXI_WANT="1500,50,165"
WANT = dict(zip(("train", "val", "test"), map(int, os.environ.get("FIXI_WANT", "400,30,60").split(","))))
TRAIN_GLOB = os.environ.get("FIXI_TRAIN_GLOB", "train-0000[0-3]-*")
# the held-out run draws its "test" programs from train shards FIXI never saw (FIXI_TEST_GLOB="train-0002[0-9]-*")
TEST_GLOB = os.environ.get("FIXI_TEST_GLOB", "test-*")
MAX_OFFICIAL, MAX_DIFF = 8, 8
MAX_INPUT = 100_000            # skip huge tests (bytes)
MIN_LINES, MAX_LINES = 12, 60
ORIG_TIMEOUT = 5.0
ORIG_OK_MODULES = SAFE_MODULES | {"os"}
PYTHON3 = 3


def shard_files(split):
    pat = {"train": TRAIN_GLOB, "val": "valid-*", "test": TEST_GLOB}[split]
    return sorted(glob.glob(f"{HF}/*/data/{pat}.parquet"))


def tests_of(t):
    return [{"input": i, "output": o} for i, o in zip(t["input"], t["output"]) if len(i) <= MAX_INPUT]


def slim(r):
    """Keep only what we need so rows are cheap to send to worker processes."""
    for k, n in (("public_tests", MAX_OFFICIAL), ("private_tests", MAX_OFFICIAL), ("generated_tests", MAX_DIFF * 2)):
        r[k] = {"input": r[k]["input"][:n], "output": r[k]["output"][:n]}
    py3 = [(l, s) for l, s in zip(r["solutions"]["language"], r["solutions"]["solution"]) if l == PYTHON3][:40]
    r["solutions"] = {"language": [l for l, _ in py3], "solution": [s for _, s in py3]}
    return r


def try_problem(args):
    split, row = args
    if row["input_file"] or row["output_file"]:
        return None
    official = (tests_of(row["public_tests"]) + tests_of(row["private_tests"]))[:MAX_OFFICIAL]
    extra = tests_of(row["generated_tests"])[:MAX_DIFF]
    if len(official) < 2:
        return None
    sols = [s for l, s in zip(row["solutions"]["language"], row["solutions"]["solution"]) if l == PYTHON3]
    rng = random.Random(row["name"])
    rng.shuffle(sols)
    tried = 0
    for raw in sols:
        code = clean(raw)
        if not code:
            continue
        n = len([l for l in code.splitlines() if l.strip()])
        if not (MIN_LINES <= n <= MAX_LINES):
            continue
        try:
            if not top_imports(code) <= ORIG_OK_MODULES:
                continue
        except SyntaxError:
            continue
        tried += 1
        if tried > 3:
            break
        times, ok = [], True
        for t in official:
            st, out, dt = run_program(code, t["input"], ORIG_TIMEOUT)
            if st != "ok" or not same_output(out, t["output"]):
                ok = False
                break
            times.append(dt)
        if not ok:
            continue
        diff = []
        for t in extra:
            st, out, dt = run_program(code, t["input"], ORIG_TIMEOUT)
            if st == "ok":
                diff.append({"input": t["input"], "output": out, "t": dt})
        return {
            "id": f"{split}/{row['name'].split('.')[0].strip().replace(' ', '_')}",
            "split": split, "name": row["name"], "difficulty": int(row["difficulty"]),
            "statement": row["description"], "code": code, "lines": n,
            "tests": official, "times": times, "diff": diff,
        }
    return None


def main():
    for split, want in WANT.items():
        out = os.path.join(DATA, f"programs_{split}.jsonl")
        if os.path.exists(out) or want == 0:
            print(split, "exists or not wanted, skipping"); continue
        rows = []
        for f in shard_files(split):
            tbl = pq.read_table(f, columns=["name", "description", "public_tests", "private_tests", "generated_tests",
                                            "solutions", "difficulty", "input_file", "output_file"])
            rows += tbl.to_pylist()
        rows = [r for r in rows if len(r["description"]) <= 4000]
        random.Random(0).shuffle(rows)
        rows = [slim(r) for r in rows[: want * 3]]
        kept = []
        with Pool(12) as pool:
            for r in pool.imap_unordered(try_problem, [(split, row) for row in rows], chunksize=2):
                if r:
                    kept.append(r)
                    if len(kept) >= want:
                        pool.terminate(); break
        append_jsonl(out, kept)
        print(f"{split}: kept {len(kept)} of {len(rows)} tried")


if __name__ == "__main__":
    main()
