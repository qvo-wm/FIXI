#!/bin/bash
# start_server.sh args-for-serve.sh ; replaces only our own tmux session "fixi_srv"
tmux kill-session -t fixi_srv 2>/dev/null && sleep 4
D="$(cd "$(dirname "$0")" && pwd)"; tmux new-session -d -s fixi_srv "bash $D/serve.sh $* > /scratch/qvo/fixi/logs/server.log 2>&1"
