#!/bin/bash
# prop_trial.sh SET SHARD : rewrites, then LM-CC scores, on this host
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code SHARD=$2; i=${2%/*}
bash code/big/serve_big.sh 0.90 64 || { echo EXIT; exit 1; }
venv/bin/python code/prop/rewrite.py $1; kill $(cat tmp/vllm_lab.pid); for k in $(seq 40); do [ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -lt 3000 ] && break; sleep 2; done
venv/bin/python code/prop/score.py $1.$i; echo EXIT
