#!/bin/bash
# isc2358-13: once Qwen3-8B (pid 2211736) has written its current batch, restart it on shards 0,1 of 3 (with more KV cache).
cd /home/qvo/lmcc_validity/scripts
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false
L=/home/qvo/lmcc_validity/logs/run_lv2.log
until grep -aq "qwen3_8b: 1024/" $L; do kill -0 2211736 2>/dev/null || { echo "solver ended before its first batch"; exit 1; }; sleep 30; done
echo "== batch 1 written ($(date)); restarting as shards 0,1/3"
kill 2211736; while kill -0 2211736 2>/dev/null; do sleep 5; done
until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2000 ]; do sleep 10; done
LV_SHARD=0,1/3 GPU_UTIL=0.92 /scratch/qvo/fixi/venv/bin/python s4_solve.py qwen3_8b && echo "Q3 SHARD01 DONE ($(date))"
