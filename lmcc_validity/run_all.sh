#!/bin/bash
# Study 3: does LM-CC reflect how hard code is for an LLM? (Section 5 of the report)
# Run ../codecontests/run_all.sh first: this study reuses its Python environments, its clone of the LM-CC authors' code,
# and 200 of its test programs. Needs bubblewrap (bwrap). About 25 GPU-hours on one 24-48 GB GPU, mostly Qwen3-8B;
# every step resumes where it stopped.
#   step 0:  the LM-CC paper's released outputs, re-analysed (no GPU)   -> $FIXI_HOME/lmcc/results/step0/
#   s1-s5:   output prediction on CRUXEval and CodeContests versions   -> $FIXI_HOME/lmcc/results/analysis.md, .json
#   x1:      easy-to-follow vs hard-to-follow rewrites                 -> $FIXI_HOME/lmcc/results/x1_llm_rewrite_pairs.txt
set -e
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/../codecontests/config.sh"
export LV_WORK="$FIXI_HOME/lmcc/work" LV_RESULTS="$FIXI_HOME/lmcc/results" LV_CC_DATA="$FIXI_HOME" \
       LV_CRUX="$H/data/cruxeval/test.jsonl" LV_LMCC_DIR="$LMCC_DIR" LV_TEST_PY="$PY_TRAIN" TOKENIZERS_PARALLELISM=false
mkdir -p "$LV_WORK" "$LV_RESULTS"
cd "$H/scripts"
log "step 0";                "$PY_TRAIN" step0_paper_check.py "$LMCC_DIR" "$LV_RESULTS/step0"
log "s1 LLM rewrites";        retry "$PY_VLLM" s1_rewrite.py
log "s2 build versions";      "$PY_TRAIN" s2_build.py
log "s3 LM-CC and features";  retry "$PY_TRAIN" s3_features.py
log "s3b Qwen 1.5B LM-CC";    "$PY_TRAIN" s3b_qwen15.py prep && retry "$PY_TRAIN" s3b_qwen15.py score
for m in qwen25c_7b r1_7b qwen3_8b; do log "s4 $m"; retry "$PY_VLLM" s4_solve.py $m; done
log "s5 analysis";            "$PY_TRAIN" s5_analyze.py > /dev/null
"$PY_TRAIN" x1_llm_rewrite_pairs.py > "$LV_RESULTS/x1_llm_rewrite_pairs.txt"
log "done: $LV_RESULTS/"
