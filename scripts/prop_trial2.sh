#!/bin/bash
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code ALL=1
bash code/big/serve_big.sh 0.90 64 || { echo EXIT; exit 1; }
OUT=_old venv/bin/python code/prop/rewrite.py trial; AIM=lmcc OUT=_aim venv/bin/python code/prop/rewrite.py trial
kill $(cat tmp/vllm_lab.pid); for k in $(seq 40); do [ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -lt 3000 ] && break; sleep 2; done
for t in trial_aim.0 trial_old.0; do venv/bin/python code/prop/score_code.py $t > logs/prop_code_$t.log 2>&1 & done; wait; tail -qn1 logs/prop_code_trial_*.log; echo EXIT
