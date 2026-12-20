"""Step 5: build the SFT training set. For each TRAIN program, the target is its lowest-LM-CC valid variant,
kept only if it beats the original by more than DELTA (so the model is not trained on noise-level changes).
Output: data/sft.jsonl rows {id, prompt, completion, orig_lmcc, best_lmcc, style}.
Usage: python s5_build_sft.py [DELTA]"""
import os
import statistics
import sys
from collections import Counter

from common import DATA, FIXI_PROMPT, STATEMENT_CHARS, append_jsonl, read_jsonl

DELTA = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0


def main():
    scores = {(r["id"], r["style"]): r["lmcc"] for r in read_jsonl(os.path.join(DATA, "lmcc.jsonl")) if r["lmcc"] is not None}
    cands = [c for c in read_jsonl(os.path.join(DATA, "candidates.jsonl")) if c["valid"]]
    by_id = {}
    for c in cands:
        if (c["id"], c["style"]) in scores:
            by_id.setdefault(c["id"], []).append(c)

    rows, gaps, styles = [], [], Counter()
    progs = read_jsonl(os.path.join(DATA, "programs_train.jsonl"))
    for p in progs:
        orig = scores.get((p["id"], "orig"))
        valid = by_id.get(p["id"], [])
        if orig is None or not valid:
            continue
        best = min(valid, key=lambda c: scores[(c["id"], c["style"])])
        b = scores[(best["id"], best["style"])]
        gaps.append(orig - b)
        if orig - b > DELTA:
            styles[best["style"]] += 1
            rows.append({
                "id": p["id"], "style": best["style"], "orig_lmcc": orig, "best_lmcc": b,
                "prompt": FIXI_PROMPT.format(statement=p["statement"][:STATEMENT_CHARS], code=p["code"]),
                "completion": "```python\n" + best["code"].rstrip("\n") + "\n```",
            })

    out = os.path.join(DATA, "sft.jsonl")
    if os.path.exists(out):
        os.remove(out)
    append_jsonl(out, rows)
    print(f"train programs: {len(progs)}, with >=1 valid scored variant: {len(gaps)}")
    if gaps:
        print(f"gap (orig - best) median {statistics.median(gaps):.2f}, mean {statistics.mean(gaps):.2f}, "
              f"share > 0: {sum(g > 0 for g in gaps) / len(gaps):.0%}")
    print(f"DELTA = {DELTA}: {len(rows)} SFT examples; winning styles {dict(styles)}")


if __name__ == "__main__":
    main()
