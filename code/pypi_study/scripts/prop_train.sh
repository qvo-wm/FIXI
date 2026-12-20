#!/bin/bash
# prop_train.sh JOB : sft_dpo (SFT as proposed, then DPO) | sft_ext | fresh (hidden inputs for test and val) | base (prompted 1.5B baselines on test)
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code HF_HUB_OFFLINE=1; X=~/fixi_xfer; mkdir -p models
need() { venv/bin/python -c "import bitsandbytes" 2>/dev/null || uv pip install -q --python venv/bin/python --no-deps bitsandbytes==0.51.0; [ -d hf/hub/models--Qwen--Qwen2.5-Coder-1.5B-Instruct/snapshots/2e1fd397ee46e1388853d2af2c993145b0f1098a ] || HF_HUB_OFFLINE=0 bash code/scripts/dl_models.sh Qwen/Qwen2.5-Coder-1.5B-Instruct@2e1fd397ee46e1388853d2af2c993145b0f1098a; }
case $1 in
sft_dpo) venv/bin/python code/prop/train.py sft data/prop/train_all.json sft models/sft && venv/bin/python code/prop/train.py dpo data/prop/train_all.json models/sft models/sft_dpo && cp -r models/sft models/sft_dpo $X/ ;;
sft_ext) need; venv/bin/python code/prop/train.py sft data/prop/train_all.json sft_ext models/sft_ext && cp -r models/sft_ext $X/ ;;
fresh) bash code/big/serve_big.sh 0.90 24 || exit 1; for s in test val; do venv/bin/python code/prop/fresh.py $s && cp data/prop/fresh_$s.0.json $X/; done; kill $(cat tmp/vllm_lab.pid) ;;
base) need; for m in readable lmcc_prompt; do MEM=0.85 venv/bin/python code/prop/infer.py test $m 2>&1 | grep -E "^GEN|Error" ; done; cp data/prop/gen_test_*.json $X/ ;;
esac; echo EXIT $?
