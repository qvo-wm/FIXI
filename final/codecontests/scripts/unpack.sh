#!/bin/bash
# Copy saved data into $FIXI_HOME (data/, data_large/, data_heldout/), ungzipped. Files already there are kept.
#   bash scripts/unpack.sh inputs      steps 1-4 of the main and held-out runs (programs, generator rewrites, LM-CC):
#                                      what the December 19 rerun started from
#   bash scripts/unpack.sh rerun       inputs + the rerun's rewrites, versions and reader answers (SFT + DPO): enough
#                                      to recompute its statistics without a GPU
#   bash scripts/unpack.sh first_run   every saved file of the first run (SFT only), pilot included
set -e
source "$(dirname "$0")/../config.sh"
D="$FIXI_CC/data"
put() {  # put SRC_DIR DEST_DIR [name patterns...]
  local src=$1 dst=$2; shift 2; mkdir -p "$dst"
  for pat in "$@"; do for f in "$src"/$pat; do [ -e "$f" ] || continue
    local b; b=$(basename "${f%.gz}")
    if [ -e "$dst/$b" ]; then echo "kept existing $dst/$b"; continue; fi
    case $f in *.gz) gunzip -c "$f" > "$dst/$b";; *) cp "$f" "$dst/$b";; esac
  done; done
}
INPUTS=("programs_*.jsonl.gz" "candidates.jsonl.gz" "candidates_raw.jsonl.gz" "lmcc.jsonl.gz")
case ${1:-} in
  inputs|rerun)
    put "$D/first_run/large" "$FIXI_HOME/data_large" "${INPUTS[@]}"
    put "$D/first_run/heldout" "$FIXI_HOME/data_heldout" "${INPUTS[@]}"
    if [ "$1" = rerun ]; then
      put "$D/rerun/large" "$FIXI_HOME/data_large" "*"
      put "$D/rerun/heldout" "$FIXI_HOME/data_heldout" "*"
    fi;;
  first_run)
    put "$D/first_run/small" "$FIXI_HOME/data" "*"
    put "$D/first_run/large" "$FIXI_HOME/data_large" "*"
    put "$D/first_run/heldout" "$FIXI_HOME/data_heldout" "*";;
  *) echo "usage: bash scripts/unpack.sh inputs|rerun|first_run"; exit 1;;
esac
echo "unpacked '$1' into $FIXI_HOME"
