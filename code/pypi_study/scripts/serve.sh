#!/bin/bash
# serve.sh NAME MODEL NEED_MIB MAXLEN [extra vllm args]  - starts only if free >= NEED + 3 GiB margin. Local only, API key protected.
set -euo pipefail
source "$(dirname "$0")/env.sh"; cd $FIXI
name=$1 model=$2 need=$3 maxlen=$4; shift 4
read total free < <(nvidia-smi --query-gpu=memory.total,memory.free --format=csv,noheader,nounits | head -1 | tr -d ,)
if (( free < need + 3072 )); then echo "GUARD_REFUSED free=$free need=$need+3072"; exit 3; fi
[ -s key ] || (umask 077; head -c 24 /dev/urandom | base64 | tr -d '/+=' > key)
export VLLM_API_KEY=$(cat key) HF_HUB_OFFLINE=1
# MODEL is repo@sha, resolved to its pinned local snapshot
repo=${model%@*}; snap=$HF_HOME/hub/models--${repo//\//--}/snapshots/${model#*@}; [ -d "$snap" ] || { echo "NO_SNAPSHOT $snap"; exit 4; }
util=$(awk "BEGIN{printf \"%.3f\", $need/$total}")
exec venv/bin/vllm serve "$snap" --served-model-name "$name" --host 127.0.0.1 --port 18431 --gpu-memory-utilization $util --max-model-len $maxlen --enable-prefix-caching "$@"
