#!/bin/bash
# Robustness checks (no readers): two more training seeds on the main run's data, and a 20-epoch sweep on the
# pilot's data. Needs run_pilot.sh and run_main.sh first. About 1 h.
set -e
source "$(dirname "$0")/../config.sh"
cd "$FIXI_SRC"
log "seeds 1 and 2 (main data)"; FIXI_RUN=large "$PY_TRAIN" s12_seeds.py 1 2   # -> data_large/seeds_report.json
log "20-epoch sweep (pilot data)"; FIXI_RUN= "$PY_TRAIN" s7b_sweep.py           # -> data/sweep_report.json
log "extras done"
