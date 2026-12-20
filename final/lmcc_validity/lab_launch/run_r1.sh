#!/bin/bash
# R1-Distill-Qwen-7B solver on isc2358-14, in parallel with Qwen3-8B on isc2358-13.
cd /home/qvo/lmcc_validity/scripts
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false GPU_UTIL=0.85
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "$used" -lt 2000 ] || { echo "GPU busy ($used MiB), not starting"; exit 1; }
echo "== s4 r1_7b ($(date))"
/scratch/qvo/fixi/venv/bin/python s4_solve.py r1_7b && echo "R1 RUN DONE ($(date))"
