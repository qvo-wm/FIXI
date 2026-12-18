#!/bin/bash
# Main run: 1,500 train (shards 0-15) / 50 val / test programs from the CodeContests test split.
# Up to 10 epochs with early stopping. Writes $FIXI_HOME/data_large/. About 3 h on one 48 GB GPU.
set -e
source "$(dirname "$0")/../config.sh"
cd "$FIXI_SRC"
export FIXI_RUN=large
mkdir -p "$FIXI_HOME/data_large"
echo '{"epochs": 10, "early_stopping": true}' > "$FIXI_HOME/data_large/train_config.json"
log "main s1 select";   FIXI_WANT=1500,50,165 FIXI_TRAIN_GLOB="train-000[01][0-9]-*" quiet "$PY_TRAIN" s1_select.py
log "main s2 generate"; retry "$PY_VLLM" s2_generate.py train test
log "main s3 check";    quiet "$PY_TRAIN" s3_check.py
log "main s4 LM-CC";    retry "$PY_TRAIN" s4_lmcc.py
train_and_evaluate
log "main run done: $FIXI_HOME/data_large/results.md, analysis.md"
