#!/bin/bash
# Every number of this study from the saved outputs in data/outputs (no GPU, a few minutes):  bash lmcc_validity/analyze.sh
# Unpacks them into $FIXI_HOME/lmcc/work (files already there are kept, so this also re-analyses your own run_all.sh),
# then runs step 0 (needs git, to fetch the LM-CC authors' code and released outputs), s5 and x1.
# Run codecontests/analyze.sh first to also check our LM-CC scores against the CodeContests study's (skipped otherwise).
# Needs Python 3 with numpy, scipy, pandas, statsmodels (PY_TRAIN, or python3 if that env does not exist).
set -e
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/../codecontests/config.sh"
[ -x "$PY_TRAIN" ] || PY_TRAIN=python3
export LV_WORK="$FIXI_HOME/lmcc/work" LV_RESULTS="$FIXI_HOME/lmcc/results" LV_CC_DATA="$FIXI_HOME" LV_CRUX="$H/data/cruxeval/test.jsonl"
mkdir -p "$LV_WORK" "$LV_RESULTS"
for f in "$H"/data/outputs/*.gz; do b=$(basename "${f%.gz}"); [ -e "$LV_WORK/$b" ] || gunzip -c "$f" > "$LV_WORK/$b"; done
if [ ! -d "$LMCC_DIR/.git" ]; then git clone -q https://github.com/xchen121/lm-cc "$LMCC_DIR"; git -C "$LMCC_DIR" checkout -q c38a26afdfc29ee517d734c6b677a4d6c65ec59b; fi
cd "$H/scripts"
log "step 0";      "$PY_TRAIN" step0_paper_check.py "$LMCC_DIR" "$LV_RESULTS/step0" > /dev/null
log "s5 analysis"; "$PY_TRAIN" s5_analyze.py > /dev/null
"$PY_TRAIN" x1_llm_rewrite_pairs.py > "$LV_RESULTS/x1_llm_rewrite_pairs.txt"
log "done: $LV_RESULTS/ (step0/, analysis.md, analysis.json, x1_llm_rewrite_pairs.txt)"
