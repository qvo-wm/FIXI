#!/bin/bash
# prop_eval.sh rewrite            : trained rewriters write the test set; check all five methods; code-only LM-CC; usefulness tasks
# prop_eval.sh useful SOLVER i/n  : SOLVER qwen7b | granite8b attempts the usefulness tasks on shard i of n
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code HF_HUB_OFFLINE=1; X=~/fixi_xfer; D=data/prop
case $1 in
rewrite)
  cp $X/fresh_test.0.json $X/fresh_val.0.json $X/gen_test_readable.json $X/gen_test_lmcc_prompt.json $D/ || exit 1
  for m in sft sft_dpo sft_ext; do [ -d models/$m ] || cp -r $X/$m models/; MEM=0.85 venv/bin/python code/prop/infer.py test $m --adapter models/$m 2>&1 | grep -E "^GEN|Error"; done
  venv/bin/python code/prop/judge_gen.py test readable lmcc_prompt sft sft_dpo sft_ext && venv/bin/python code/prop/score_code.py test_eval.0 2>&1 | grep -E "DONE|Error" \
   && venv/bin/python code/prop/tasks.py test $D/rewrites_test_eval.0.json && cp $D/rewrites_test_eval.0.json $D/why_test_eval.json $D/scores_code_test_eval.0.json $D/tasks_test.json $D/gen_test_*.json $X/ ;;
useful)
  cp $X/tasks_test.json $X/rewrites_test_eval.0.json $D/ || exit 1
  case $2 in qwen7b) M=Qwen/Qwen2.5-Coder-7B-Instruct@c03e6d358207e414f1eca0bb1891e29f1db0e242;; granite8b) M=ibm-granite/granite-3.3-8b-instruct@51dd4bc2ade4059a6bd87649d68aa11e4fb2529b;; esac
  snap=hf/hub/models--${M%%/*}--$(echo ${M#*/} | cut -d@ -f1)/snapshots/${M#*@}; [ -d $snap ] || HF_HUB_OFFLINE=0 bash code/scripts/dl_models.sh $M
  nohup bash code/scripts/serve.sh $2 $M 26000 20480 > logs/serve_$2.log 2>&1 & echo $! > tmp/serve_$2.pid
  for k in $(seq 100); do curl -s -H "Authorization: Bearer $(cat key)" 127.0.0.1:18431/v1/models | grep -q $2 && break; grep -qE "GUARD|NO_SNAP|Error" logs/serve_$2.log && { tail -3 logs/serve_$2.log; exit 1; }; sleep 3; done
  SHARD=$3 venv/bin/python code/prop/useful.py $2 test $D/rewrites_test_eval.0.json useful_$2 4; cp results/useful_$2.s${3%/*}.json $X/
  pkill -P $(cat tmp/serve_$2.pid); kill $(cat tmp/serve_$2.pid) 2>/dev/null
  for k in $(seq 60); do [ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -lt 3000 ] && break; sleep 3; done ;;   # let the next server start
esac; echo EXIT $?
