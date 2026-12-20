#!/bin/bash
# isc2358-14: after its shard-2 run ends and isc2358-13 has rebalanced, run shard 1/3.
cd /home/qvo/lmcc_validity/scripts
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false
while pgrep -f "q3_14.sh" >/dev/null; do sleep 30; done
grep -aq "Q3 SHARD2 DONE" /home/qvo/lmcc_validity/logs/q3_14.log || { echo "shard 2 did not finish cleanly; not starting"; exit 1; }
until [ -f /home/qvo/lmcc_validity/work/.rebalanced ]; do sleep 30; done
until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2000 ]; do sleep 10; done
echo "== shard 1/3 ($(date))"
LV_SHARD=1/3 GPU_UTIL=0.92 /scratch/qvo/fixi/venv/bin/python s4_solve.py qwen3_8b && echo "Q3 SHARD1 DONE ($(date))"
