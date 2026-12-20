#!/bin/bash
# LM-CC validity study, reasoning models, on isc2358-13 (isc2357-06's GPU is held by another user's job).
set -e
cd /home/qvo/lmcc_validity/scripts
VLLM=/scratch/qvo/fixi/venv/bin/python
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false GPU_UTIL=0.85
log() { echo "== $* ($(date))"; }
gpu_free() { until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2000 ]; do log "waiting for GPU memory"; sleep 60; done; }
for m in qwen3_8b r1_7b; do gpu_free; log "s4 $m"; $VLLM s4_solve.py $m; sleep 30; done
log "LV2 ALL DONE"
