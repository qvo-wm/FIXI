#!/bin/bash
# wait_run.sh SESSION LOG cmd... : in tmux, wait for the server (max 5 min) then run
s=$1 l=$2; shift 2; D="$(cd "$(dirname "$0")" && pwd)"
tmux new-session -d -s "$s" "cd /scratch/qvo/fixi; . $D/env.sh; for i in \$(seq 150); do curl -sf -o /dev/null -H \"Authorization: Bearer \$(cat key)\" localhost:18431/v1/models && break; sleep 2; done; $* > $l 2>&1; echo \"EXIT \$?\" >> $l"
