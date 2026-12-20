#!/bin/bash
# gather.sh PATTERN MIN_PER_HOST HOST... : each host copies its results into the shared home folder. One connection at a time, spaced out.
D="$(cd "$(dirname "$0")" && pwd)"; pat=$1 need=$2; shift 2; todo="$*"
for try in $(seq 12); do left=""
 for h in $todo; do
  o=$("$D/lab.sh" run $h "mkdir -p ~/fixi_xfer; chmod 700 ~/fixi_xfer; cd /scratch/qvo/fixi/results && n=\$(ls $pat 2>/dev/null | wc -l) && cp $pat ~/fixi_xfer/ 2>/dev/null; echo \"COPIED \$n | \$(tail -1 ../logs/final.log | cut -c1-90)\"" 2>/dev/null | grep COPIED)
  n=$(echo "$o" | sed -n 's/^COPIED \([0-9]*\).*/\1/p'); echo "$(date +%H:%M) $h ${o:-no connection}"
  [ "${n:-0}" -ge $need ] || left="$left $h"; sleep 8
 done
 todo=$left; [ -z "$todo" ] && { echo ALL_GATHERED; exit 0; }; sleep ${GAP:-60}
done; echo "MISSING:$todo"
