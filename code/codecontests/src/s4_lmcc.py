"""Step 4: LM-CC for every original program and every VALID variant (invalid ones are never scored).
Output: data/lmcc.jsonl rows {id, style, lmcc}; style "orig" = the original program. Resumable."""
import os

from common import DATA, append_jsonl, read_jsonl
from lmcc_score import Scorer

OUT = os.path.join(DATA, "lmcc.jsonl")


def main():
    done = {(r["id"], r["style"]) for r in read_jsonl(OUT)}
    todo = []
    for split in ("train", "val", "test"):
        for p in read_jsonl(os.path.join(DATA, f"programs_{split}.jsonl")):
            todo.append((p["id"], "orig", p["code"]))
    for c in read_jsonl(os.path.join(DATA, "candidates.jsonl")):
        if c["valid"]:
            todo.append((c["id"], c["style"], c["code"]))
    todo = [t for t in todo if (t[0], t[1]) not in done]
    print(len(todo), "programs to score", flush=True)
    if not todo:
        return
    score = Scorer()
    batch = []
    for i, (pid, style, code) in enumerate(todo):
        batch.append({"id": pid, "style": style, "lmcc": score(code)})
        if len(batch) == 50:
            append_jsonl(OUT, batch); batch = []
            print(f"scored {i + 1}/{len(todo)}", flush=True)
    append_jsonl(OUT, batch)


if __name__ == "__main__":
    main()
