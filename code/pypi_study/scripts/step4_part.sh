#!/bin/bash
# step4_part.sh SHARDS/20 CONC : waits for all messy versions, then runs orig and messy interleaved
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code SHARD=$1 CONC=$2 K0=100; X=~/fixi_xfer
bash code/big/serve_big.sh 0.92 $(( $2 + 2 )) || { echo EXIT; exit 1; }
until [ -s $X/messy_0.json ] && [ -s $X/messy_1.json ] && [ -s $X/messy_2.json ] && [ -s $X/messy_3.json ]; do sleep 5; done; sleep 10
venv/bin/python - <<P
import json, os
C = sorted([c for i in range(4) for c in json.load(open(os.path.expanduser(f"~/fixi_xfer/messy_{i}.json")))], key=lambda c: c["id"])
for c in C: c["feats"] = [f for f in c["feats"] if f["name"] not in c["messy"]["bad"]]
json.dump(C, open("data/big/step4.json", "w")); print("STEP4", len(C), "packages", sum(len(c["feats"]) for c in C), "tasks; moved files", sum(c["messy"]["merged"] for c in C), "of", sum(len(c["src"]) for c in C))
P
venv/bin/python code/big/agent.py data/big/step4.json results/step4_$(hostname -s).jsonl 8 orig,messy
cp results/step4_$(hostname -s).jsonl $X/; kill $(cat tmp/vllm_lab.pid); echo EXIT
