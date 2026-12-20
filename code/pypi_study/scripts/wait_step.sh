#!/bin/bash
# wait_step.sh LOG HOST... : polls every 4 minutes, survives dropped connections
D="$(cd "$(dirname "$0")" && pwd)"; log=$1; shift; todo="$*"
for i in $(seq 90); do left=""; for h in $todo; do "$D/lab.sh" run $h "grep -q ^EXIT /scratch/qvo/fixi/logs/$log && echo FIN_OK" 2>/dev/null | grep -q FIN_OK || left="$left $h"; sleep 2; done; todo=$left; [ -z "$todo" ] && { echo ALL_DONE; exit 0; }; sleep 240; done; echo "NOT DONE: $todo"
