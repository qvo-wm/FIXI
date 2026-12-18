#!/bin/bash
#SBATCH -J fixi_agent -N1 -n1 -c8 --mem=36G --gpus=1 -p batch -o /sciclone/scr10/qvo/fixi/logs/agent_%j.log
# sbatch -t HH:MM:SS --export=ALL,TASKS=..,OUT=..,N=..,VERS=..,SHARD=i/n,CONC=.. gulf_agent.sbatch
source /sciclone/scr10/qvo/fixi/code/scripts/env.sh; cd $FIXI; export PYTHONPATH=$FIXI/code FIXI_PORT=$((20000 + SLURM_JOB_ID % 20000))
hostname; venv/bin/python -c "
from fixi_lib import box as B
d = B.newdir(); rc, o = B.box(['/py/bin/python3', '-c', 'print(41+1)'], d, timeout=20); B.rmdir(d); print('sandbox', B.backend(), rc, o.strip()[:200]); raise SystemExit(o.strip() != '42')" || { echo NO_SANDBOX; exit 1; }
bash code/big/serve_big.sh 0.93 ${CONC:-12} || exit 1
venv/bin/python code/big/agent.py $TASKS $OUT $N ${VERS:-orig}
kill $(cat tmp/vllm_${SLURM_JOB_ID}.pid); echo "EXIT 0"
