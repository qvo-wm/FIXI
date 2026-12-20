#!/bin/bash
# Start the 30B agent model on this host's (or this job's) GPU. Waits until it answers.   serve_big.sh MEM_FRACTION MAXSEQS
source "$(dirname "$0")/../scripts/env.sh"; cd $FIXI; export FIXI_PORT=${FIXI_PORT:-18431}
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1); tot=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1); (( free > tot * 94 / 100 )) || { echo "GUARD_REFUSED free=$free"; exit 3; }
[ -s key ] || (umask 077; head -c 24 /dev/urandom | base64 | tr -d '/+=' > key)
M=$HF_HOME/hub/models--QuantTrio--Qwen3-Coder-30B-A3B-Instruct-AWQ/snapshots/c58857a7f41c0920f73d1b56678640f9c02017d7
VLLM_API_KEY=$(cat key) HF_HUB_OFFLINE=1 venv/bin/vllm serve $M --served-model-name teacher --host 127.0.0.1 --port $FIXI_PORT --gpu-memory-utilization $1 --max-model-len 48000 --max-num-seqs $2 --enable-prefix-caching --enable-auto-tool-choice --tool-call-parser qwen3_coder > logs/vllm_${SLURM_JOB_ID:-lab}.log 2>&1 &
echo $! > tmp/vllm_${SLURM_JOB_ID:-lab}.pid
for i in $(seq 240); do curl -s -m 3 -o /dev/null -H "Authorization: Bearer $(cat key)" -w '%{http_code}' http://127.0.0.1:$FIXI_PORT/v1/models | grep -q 200 && { echo "SERVER_UP ${i}x3s"; exit 0; }; kill -0 $(cat tmp/vllm_${SLURM_JOB_ID:-lab}.pid) 2>/dev/null || { echo SERVER_DIED; tail -5 logs/vllm_${SLURM_JOB_ID:-lab}.log; exit 1; }; sleep 3; done; echo SERVER_TIMEOUT; exit 1
