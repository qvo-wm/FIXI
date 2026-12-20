#!/bin/bash
# fix_part.sh i/n : corrected requests, then the same evidence check as before
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code SHARD=$1; k=${1%/*}
curl -s -m 3 -H "Authorization: Bearer $(cat key)" http://127.0.0.1:18431/v1/models | grep -q teacher || bash code/big/serve_big.sh 0.92 16 || { echo EXIT; exit 1; }
venv/bin/python code/big/fixreq.py data/big/final.json data/big/fix_$k.json && SHARD=0/1 venv/bin/python code/big/calib.py data/big/fix_$k.json ~/fixi_xfer/fixed_$k.json
echo EXIT; sleep 100000
