#!/bin/bash
# Study 2: FIXI on CodeContests, end to end (about 6 h on one 48 GB GPU, plus downloads).
#   main run:  1,500 training programs, SFT then DPO, evaluated on 72 test programs    -> $FIXI_HOME/data_large/
#   held-out:  300 unseen programs rewritten by the main run's models (Tables 1-2)       -> $FIXI_HOME/data_heldout/
#   low vs high LM-CC rewrite of each program (last rows of Table 2)                     -> $FIXI_HOME/low_high.md
# Settings and paths are in config.sh (FIXI_HOME defaults to ~/fixi). Every step resumes where it stopped.
set -e
source "$(dirname "$0")/config.sh"
bash "$FIXI_CC/scripts/setup_envs.sh"
bash "$FIXI_CC/scripts/download_models.sh"
bash "$FIXI_CC/scripts/run_main.sh"
bash "$FIXI_CC/scripts/run_heldout.sh"
cd "$FIXI_SRC" && "$PY_TRAIN" s13_low_high.py > /dev/null
log "done: $FIXI_HOME/data_heldout/analysis.md, $FIXI_HOME/low_high.md"
