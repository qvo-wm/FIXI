#!/bin/bash
# Pilot run: 400 train / 30 val / 60 test programs (CodeContests test split), 3 epochs. Writes $FIXI_HOME/data/.
# About 2.5 h on one 48 GB GPU. Every step resumes where it stopped.
set -e
source "$(dirname "$0")/../config.sh"
cd "$FIXI_SRC"
export FIXI_RUN=""
log "pilot s1 select";   quiet "$PY_TRAIN" s1_select.py
log "pilot s2 generate"; retry "$PY_VLLM" s2_generate.py train test
log "pilot s3 check";    quiet "$PY_TRAIN" s3_check.py
log "pilot s4 LM-CC";    retry "$PY_TRAIN" s4_lmcc.py
train_and_evaluate
log "pilot done: $FIXI_HOME/data/results.md, analysis.md"
