#!/bin/bash
#SBATCH -J fixi_step1 -N1 -n1 -c14 --mem=60G -t 02:00:00 -w gu02 -o /sciclone/scr10/qvo/fixi/logs/step1.log
source /sciclone/scr10/qvo/fixi/code/scripts/env.sh; cd $FIXI; export PYTHONPATH=$FIXI/code; mkdir -p data/big
bash code/big/testenv.sh || exit 1
N=${N:-3000}
testpy/bin/python3 code/big/scan.py ${A:-0} $N data/big/scan_${A:-0}.jsonl
testpy/bin/python3 code/big/vet.py data/big/scan_${A:-0}.jsonl data/big/vet_${A:-0}.jsonl 12
echo "EXIT 0"
