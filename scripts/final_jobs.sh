#!/bin/bash
# final_jobs.sh FOLD SHARD/5 : hidden states for a fifth of the data, then one fine-tuning fold
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/env.sh"; cd $FIXI; S7="Qwen/Qwen2.5-Coder-7B-Instruct c03e6d358207e414f1eca0bb1891e29f1db0e242 solver7b"; S1="Qwen/Qwen2.5-Coder-1.5B-Instruct 2e1fd397ee46e1388853d2af2c993145b0f1098a small1b"
f=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits); (( f > 25000 )) || { echo "GUARD_REFUSED $f"; exit 3; }
for j in "$S7 prompt" "$S7 p_req" "$S7 p_code" "$S1 prompt"; do venv/bin/python -W ignore code/scripts/hidden.py F $j $2 2>&1 | grep -E "^HID|Error"; done; echo HID_DONE
bash "$D/run_folds.sh" F "both req code" $1
