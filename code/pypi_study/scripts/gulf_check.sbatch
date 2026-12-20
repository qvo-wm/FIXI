#!/bin/bash
#SBATCH -J fixi_check -N1 -n1 -c8 --mem=20G -t 00:15:00 -w gu06 --array=0-1 -o /sciclone/scr10/qvo/fixi/logs/boxcheck_%a.log
source /sciclone/scr10/qvo/fixi/code/scripts/env.sh; cd $FIXI; export PYTHONPATH=$FIXI/code; i=$SLURM_ARRAY_TASK_ID
venv/bin/python -c "import json,sys; i=int(sys.argv[1]); json.dump(json.load(open('data/big/final3.json'))[i::2], open(f'data/big/chk{i}.json','w'))" $i
venv/bin/python code/big/boxcheck.py data/big/chk$i.json 8; echo EXIT
