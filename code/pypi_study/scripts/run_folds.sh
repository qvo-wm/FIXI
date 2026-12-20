#!/bin/bash
# run_folds.sh TAG "MODES" "FOLDS" [train args] ; memory-guarded, skips finished runs
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/env.sh"; cd $FIXI; tag=$1 modes=$2 folds=$3; shift 3
for k in $folds; do for m in $modes; do
 f=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits); (( f > 16000 )) || { echo "GUARD_REFUSED $f"; continue; }
 venv/bin/python -W ignore -u "$D/train_clf.py" $tag $m $k "$@" 2>&1 | grep -E "epoch|Error"
done; done
