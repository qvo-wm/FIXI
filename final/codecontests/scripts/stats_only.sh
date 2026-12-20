#!/bin/bash
# Recompute the statistics from saved reader answers, no GPU:  bash scripts/stats_only.sh rerun|first_run
# Needs Python 3 with numpy, scipy, pandas, statsmodels, matplotlib (PY_TRAIN, or python3 if that env does not exist).
set -e
source "$(dirname "$0")/../config.sh"
[ -x "$PY_TRAIN" ] || PY_TRAIN=python3
which=${1:-rerun}
bash "$FIXI_CC/scripts/unpack.sh" "$which"
cd "$FIXI_SRC"
for run in large heldout; do
  log "s10 + s11, $run"
  FIXI_RUN=$run "$PY_TRAIN" s10_stats.py > /dev/null
  FIXI_RUN=$run "$PY_TRAIN" s11_analysis.py > /dev/null
done
log "s13 low vs high"; "$PY_TRAIN" s13_low_high.py > /dev/null
log "done: $FIXI_HOME/data_large/, data_heldout/ (results.md, analysis.md), $FIXI_HOME/low_high.md"
