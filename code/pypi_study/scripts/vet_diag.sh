#!/bin/bash
# vet_diag.sh NAME A:B : retry only packages that did not pass, and list the real reasons
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code
cp data/big/vet2_$1.jsonl data/big/vet3_$1.jsonl
testpy/bin/python3 code/big/vet.py data/big/scan2.jsonl data/big/vet3_$1.jsonl 24 $2
echo EXIT
