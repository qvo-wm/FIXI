#!/bin/bash
# Recompute every number of the LM-CC validity study from the saved model answers. No GPU; about 2 minutes.
#   bash run_analysis.sh            ->  results/rerun/analysis.md, analysis.json, x1_llm_rewrite_pairs.txt
# Needs Python 3 with numpy, scipy, pandas, statsmodels. Compare with results/final/.
# Optional: LV_CC_DATA=<FIXI_HOME of ../codecontests, after `bash ../codecontests/scripts/unpack.sh inputs`> also runs the
# check that our LM-CC scores match the CodeContests study's.
set -e
H="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$H/work" "$H/results/rerun"
for f in "$H"/data/outputs/*.gz; do b=$(basename "${f%.gz}"); [ -e "$H/work/$b" ] || gunzip -c "$f" > "$H/work/$b"; done
cd "$H/scripts"
export LV_WORK="$H/work" LV_CRUX="$H/data/cruxeval/test.jsonl" LV_RESULTS="$H/results/rerun" LV_CC_DATA="${LV_CC_DATA:-$H/no_codecontests_data}"
python3 s5_analyze.py > /dev/null
python3 x1_llm_rewrite_pairs.py > "$H/results/rerun/x1_llm_rewrite_pairs.txt"
echo "done: $H/results/rerun/"
