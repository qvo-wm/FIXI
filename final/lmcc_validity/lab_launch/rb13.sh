#!/bin/bash
# isc2358-13: at the next saved batch of the shard-0,1 run, stop it (solver and its vLLM worker) and continue with shard 0/3 only;
# isc2358-14 then takes shard 1/3 (rb14.sh waits for the marker below). Already-saved prompts are skipped by s4.
cd /home/qvo/lmcc_validity/scripts
export LV_WORK=/home/qvo/lmcc_validity/work HF_HOME=/home/qvo/lmcc_validity/hf CUDA_VISIBLE_DEVICES=0 TOKENIZERS_PARALLELISM=false
L=/home/qvo/lmcc_validity/logs/q3_13.log; S=2241739
until grep -aq "qwen3_8b: [0-9]*/3050" $L; do kill -0 $S 2>/dev/null || { echo "solver ended"; break; }; sleep 15; done
echo "== batch saved ($(date)); stopping shard-0,1 run"
pkill -P $S; kill $S 2>/dev/null; sleep 20; pkill -9 -P $S 2>/dev/null; kill -9 $S 2>/dev/null
for p in $(pgrep -u qvo -f "VLLM::EngineCore"); do kill -9 $p; done
touch /home/qvo/lmcc_validity/work/.rebalanced
until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2000 ]; do sleep 10; done
echo "== shard 0/3 ($(date))"
LV_SHARD=0/3 GPU_UTIL=0.92 /scratch/qvo/fixi/venv/bin/python s4_solve.py qwen3_8b && echo "Q3 SHARD0 DONE ($(date))"
