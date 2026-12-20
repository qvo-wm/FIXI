#!/bin/bash
# prop_rest.sh SHARD REV : both prompt sets with the 30B model on this shard of the remaining training codebases, then code-only LM-CC
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code ALL=1 SHARD=$1; i=${1%/*}; X=~/fixi_xfer
( [ -d lmcc/lm_cc ] || cp -r $X/lmcc_code lmcc; venv/bin/python -c "import tree_sitter" 2>/dev/null || uv pip install -q --python venv/bin/python tree_sitter==0.25.2 tree_sitter_python==0.21.0
  [ -d hf/hub/models--codellama--CodeLlama-7b-hf ] || bash code/scripts/dl_models.sh codellama/CodeLlama-7b-hf@$2 ) > logs/prop_setup.log 2>&1 & setup=$!
bash code/big/serve_big.sh 0.90 24 || { echo EXIT; exit 1; }
OUT=_old venv/bin/python code/prop/rewrite.py rest || echo FAILED; AIM=lmcc OUT=_aim venv/bin/python code/prop/rewrite.py rest || echo FAILED
cp data/prop/rewrites_rest_*.$i.json data/prop/fresh_rest_*.$i.json $X/
kill $(cat tmp/vllm_lab.pid); for k in $(seq 40); do [ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -lt 3000 ] && break; sleep 2; done; wait $setup
for t in old aim; do venv/bin/python code/prop/score_code.py rest_$t.$i > logs/prop_code_$t.log 2>&1 || echo FAILED; tail -1 logs/prop_code_$t.log; done; cp data/prop/scores_code_rest_*.$i.json $X/; echo EXIT
