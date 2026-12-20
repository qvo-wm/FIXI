#!/bin/bash
# await.sh HOST LOG [max_s] : block until LOG ends with EXIT, then print its tail (traceback noise removed)
D="$(cd "$(dirname "$0")" && pwd)"; m=${3:-600}
"$D/lab.sh" run "$1" "cd /scratch/qvo/fixi; for i in \$(seq $((m/2))); do grep -qs '^EXIT' $2 && break; sleep 2; done; grep -v '^    \|\^\^' $2 | tail -25 | cut -c1-600; grep -aE 'ERROR|GUARD|NO_SNAP' logs/server.log | tail -3 | cut -c1-300; nvidia-smi --query-gpu=memory.free --format=csv,noheader"
