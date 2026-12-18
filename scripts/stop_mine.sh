#!/bin/bash
# stop_mine.sh : stop only this project's tmux sessions (names fixi_*) and the processes they started
for s in $(tmux ls -F '#{session_name}' 2>/dev/null | grep '^fixi_'); do p=$(tmux list-panes -t $s -F '#{pane_pid}'); tmux kill-session -t $s; for x in $p; do pkill -P $x 2>/dev/null; done; done; sleep 6
echo "sessions left: $(tmux ls 2>/dev/null | grep -c '^fixi_'), my GPU processes: $(ps -u $USER -o args= | grep -c '[v]llm serve'), GPU free $(nvidia-smi --query-gpu=memory.free --format=csv,noheader)"
