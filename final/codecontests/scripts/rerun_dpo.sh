#!/bin/bash
# The December 19 rerun (SFT + DPO), as run on our lab: start from the saved steps 1-4, so s1-s4 are skipped,
# then train, evaluate the main run (72 programs) and the held-out run (300 programs), and compare low vs high LM-CC.
# About 4.5 h on one 48 GB GPU (December 19: 01:47-06:19). Results: $FIXI_HOME/data_large/ and data_heldout/ (results.md, analysis.md), low_high.md.
set -e
source "$(dirname "$0")/../config.sh"
bash "$FIXI_CC/scripts/unpack.sh" inputs
bash "$FIXI_CC/scripts/run_main.sh"
bash "$FIXI_CC/scripts/run_heldout.sh"
cd "$FIXI_SRC" && "$PY_TRAIN" s13_low_high.py
log "rerun done"
