#!/bin/bash
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code; mkdir -p data/big
bash code/big/testenv.sh || { echo "EXIT 1"; exit 1; }
testpy/bin/python3 code/big/scan.py 0 13000 data/big/scan.jsonl
testpy/bin/python3 code/big/vet.py data/big/scan.jsonl data/big/vet.jsonl 13
echo "EXIT 0"
