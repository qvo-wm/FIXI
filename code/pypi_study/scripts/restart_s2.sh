#!/bin/bash
# restart_s2.sh NAME [skip] : restart only our own step-2 session on this machine
cd /scratch/qvo/fixi
for s in fixi_smoke fixi_s2; do p=$(tmux list-panes -t $s -F '#{pane_pid}' 2>/dev/null); tmux kill-session -t $s 2>/dev/null; [ -n "$p" ] && pkill -P $p 2>/dev/null; done; sleep 4
rm -f logs/step2.log; tmux new-session -d -s fixi_s2 "bash code/scripts/step2_part.sh $1 $2 > logs/step2.log 2>&1"; sleep 6
echo "GPU free $(nvidia-smi --query-gpu=memory.free --format=csv,noheader)"; ps -u qvo -o pid,etime,args | grep -E "requests_|calib|vllm serve|tasks.py" | grep -v grep | cut -c1-110 | head -6; tail -2 logs/step2.log
