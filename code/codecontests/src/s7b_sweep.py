"""Epoch sweep (extra experiment): train the small run's SFT data for 20 epochs, saving every epoch, and record
validity rate and mean gated LM-CC on the 30 val programs for each epoch. Does not touch the main results.
Output: data/sweep_report.json and a printed table."""
import glob
import json
import os
import subprocess
import sys

from common import DATA, RUNS, read_jsonl
from s7_select import gate, rewrite_all

OUT = os.path.join(RUNS, "sweep20")


def main():
    if not glob.glob(os.path.join(OUT, "checkpoint-*")):
        env = dict(os.environ, FIXI_OUT=OUT, FIXI_EPOCHS="20")
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "s6_train.py")], env=env, check=True)
    val = read_jsonl(os.path.join(DATA, "programs_val.jsonl"))
    ckpts = sorted(glob.glob(os.path.join(OUT, "checkpoint-*")), key=lambda s: int(s.rsplit("-", 1)[1]))
    gated = [gate(val, rewrite_all(c, val), os.path.basename(c)) for c in ckpts]

    from lmcc_score import Scorer
    score = Scorer()
    orig = {p["id"]: score(p["code"]) for p in val}
    code = {p["id"]: p["code"] for p in val}
    report = []
    for epoch, rows in enumerate(gated, 1):
        s = [orig[r["id"]] if r["gated"] == code[r["id"]] else score(r["gated"]) for r in rows]
        s = [x for x in s if x is not None]
        report.append({"epoch": epoch, "valid_rate": sum(r["valid"] for r in rows) / len(rows),
                       "mean_gated_lmcc": sum(s) / len(s),
                       "share_improved": sum(r["valid"] and sc < orig[r["id"]] for r, sc in zip(rows, s)) / len(rows)})
        print(json.dumps(report[-1]), flush=True)
    json.dump({"mean_orig_lmcc": sum(v for v in orig.values() if v is not None) / len(orig), "epochs": report},
              open(os.path.join(DATA, "sweep_report.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
