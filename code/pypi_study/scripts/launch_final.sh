#!/bin/bash
# launch_final.sh HOST INDEX HASH : copy, verify, start. Stops at the first failure.
set -euo pipefail; D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; h=$1 i=$2
"$D/lab.sh" push $h; "$D/lab.sh" put $h data/raw/clf_F_compact.json data
"$D/lab.sh" run $h "cd /scratch/qvo/fixi; tmux kill-session -t fixi_srv 2>/dev/null; tmux kill-session -t fixi_final 2>/dev/null; rm -f logs/final.log; . code/scripts/env.sh; o=\$(venv/bin/python code/scripts/expand.py); echo \$o; case \"\$o\" in *$3*) sleep 4; tmux new-session -d -s fixi_final 'bash code/scripts/final_jobs.sh $i $i/5 > logs/final.log 2>&1; echo EXIT >> logs/final.log'; echo STARTED fold $i;; *) echo HASH_MISMATCH;; esac"
