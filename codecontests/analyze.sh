#!/bin/bash
# Statistics from the saved outputs in data/ (no GPU, a few minutes):  bash codecontests/analyze.sh
# Unpacks data/large and data/heldout into $FIXI_HOME/data_large and data_heldout, then runs steps 10, 11 and 13.
# Files already in $FIXI_HOME are kept, so this also re-analyses outputs of your own run_all.sh.
# Needs Python 3 with numpy, scipy, pandas, statsmodels, matplotlib (PY_TRAIN, or python3 if that env does not exist).
set -e
source "$(dirname "$0")/config.sh"
[ -x "$PY_TRAIN" ] || PY_TRAIN=python3
for run in large heldout; do
  mkdir -p "$FIXI_HOME/data_$run"
  for f in "$FIXI_CC/data/$run"/*; do
    b=$(basename "${f%.gz}"); t="$FIXI_HOME/data_$run/$b"
    [ -e "$t" ] && continue
    case $f in *.gz) gunzip -c "$f" > "$t";; *) cp "$f" "$t";; esac
  done
done
cd "$FIXI_SRC"
for run in large heldout; do
  log "s10 + s11, $run"
  FIXI_RUN=$run "$PY_TRAIN" s10_stats.py > /dev/null
  FIXI_RUN=$run "$PY_TRAIN" s11_analysis.py > /dev/null
done
log "s13 low vs high"; "$PY_TRAIN" s13_low_high.py > /dev/null
log "done: $FIXI_HOME/data_large/ and data_heldout/ (results.md, analysis.md), $FIXI_HOME/low_high.md"
