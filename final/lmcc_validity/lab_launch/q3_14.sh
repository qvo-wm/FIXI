#!/bin/bash
# isc2358-14: once R1-Distill (pid 3625043) has finished, run Qwen3-8B shard 2 of 3.
cd /home/qvo/lmcc_validity/scripts
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false
while kill -0 3625043 2>/dev/null; do sleep 60; done
grep -aq "SOLVE DONE r1_7b" /home/qvo/lmcc_validity/logs/run_r1.log || { echo "R1 did not finish cleanly; not starting"; exit 1; }
until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2000 ]; do sleep 10; done
echo "== Qwen3-8B shard 2/3 ($(date))"
LV_SHARD=2/3 GPU_UTIL=0.92 /scratch/qvo/fixi/venv/bin/python s4_solve.py qwen3_8b && echo "Q3 SHARD2 DONE ($(date))"
