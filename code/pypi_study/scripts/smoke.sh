#!/bin/bash
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code
bash code/big/serve_big.sh 0.92 16 || { echo EXIT; exit 1; }
venv/bin/python code/big/requests_.py data/big/tasks_a.json data/big/req_a.json
CONC=12 venv/bin/python code/big/agent.py data/big/req_a.json results/smoke.jsonl 2
echo EXIT
