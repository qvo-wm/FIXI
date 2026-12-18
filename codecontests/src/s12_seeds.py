"""Robustness: retrain FIXI with other seeds (same data, same settings, same early stopping) and check that
the checkpoint chosen on val gives similar validity and LM-CC on the test programs. No readers (too costly).
Usage: FIXI_RUN=large python s12_seeds.py 1 2      Output: data_large/seeds_report.json"""
import glob
import json
import os
import subprocess
import sys

from common import DATA, RUNS, read_jsonl
from s7_select import gate, rewrite_all


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs)


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [1, 2]
    val = read_jsonl(os.path.join(DATA, "programs_val.jsonl"))
    test = read_jsonl(os.path.join(DATA, "programs_test.jsonl"))
    rewrites = {}
    for seed in seeds:
        out = os.path.join(RUNS, f"fixi-sft-seed{seed}")
        if not glob.glob(os.path.join(out, "checkpoint-*")):
            subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "s6_train.py")], env=dict(os.environ, FIXI_OUT=out, FIXI_SEED=str(seed)), check=True)
        ckpts = sorted(glob.glob(os.path.join(out, "checkpoint-*")), key=lambda s: int(s.rsplit("-", 1)[1]))
        rewrites[seed] = {"ckpts": ckpts, "val": [gate(val, rewrite_all(c, val), os.path.basename(c)) for c in ckpts]}

    from lmcc_score import Scorer
    score = Scorer()
    cache = {}

    def sc(code):
        if code not in cache:
            cache[code] = score(code)
        return cache[code]

    report = {}
    for seed, r in rewrites.items():
        vals = [mean(sc(x["gated"]) for x in rows) for rows in r["val"]]
        k = min(range(len(vals)), key=vals.__getitem__)
        best = r["ckpts"][k]
        rows = gate(test, rewrite_all(best, test), f"seed{seed}")
        report[seed] = {"best": os.path.basename(best), "epochs_trained": len(r["ckpts"]), "val_mean_gated_lmcc": vals[k],
                        "test_valid_rate": sum(x["valid"] for x in rows) / len(rows),
                        "test_mean_gated_lmcc": mean(sc(x["gated"]) for x in rows),
                        "test_mean_orig_lmcc": mean(sc(p["code"]) for p in test)}
        print(seed, json.dumps(report[seed]), flush=True)
    seed0 = [x for x in read_jsonl(os.path.join(DATA, "rewrites_test.jsonl")) if x["method"] == "fixi_sft"]
    if seed0:
        report[0] = {"test_valid_rate": sum(x["valid"] for x in seed0) / len(seed0),
                     "test_mean_gated_lmcc": mean(sc(x["gated"]) for x in seed0)}
        print(0, json.dumps(report[0]), flush=True)
    json.dump(report, open(os.path.join(DATA, "seeds_report.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
