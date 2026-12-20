#!/bin/bash
# Held-out evaluation: 300 programs from CodeContests train shards 20-29 (never used for training),
# rewritten by the main run's chosen checkpoint (no new training). Needs run_main.sh first.
# Writes $FIXI_HOME/data_heldout/. About 2 h on one 48 GB GPU.
set -e
source "$(dirname "$0")/../config.sh"
cd "$FIXI_SRC"
best=$("$PY_TRAIN" -c "import json; print(json.load(open('$FIXI_HOME/data_large/select_report.json'))['best'])")
CKPT="$FIXI_RUNS_DIR/large/fixi-sft/$best"
export FIXI_RUN=heldout FIXI_BS=16
log "held-out s1 select";   FIXI_WANT=0,0,300 FIXI_TEST_GLOB="train-0002[0-9]-*" quiet "$PY_TRAIN" s1_select.py
log "held-out s2 generate"; retry "$PY_VLLM" s2_generate.py test
log "held-out s3 check";    quiet "$PY_TRAIN" s3_check.py
log "held-out s4 LM-CC";    retry "$PY_TRAIN" s4_lmcc.py
log "held-out s7 rewrite with $CKPT"; FIXI_CKPT="$CKPT" retry "$PY_TRAIN" s7_select.py
log "held-out s6b rewrite with the main run's DPO adapter"; FIXI_DPO_CKPT="$FIXI_RUNS_DIR/large/fixi-dpo" retry "$PY_TRAIN" s6b_dpo.py
log "held-out s8 versions"; retry "$PY_TRAIN" s8_versions.py
read_and_analyse
log "held-out done: $FIXI_HOME/data_heldout/results.md, analysis.md"
