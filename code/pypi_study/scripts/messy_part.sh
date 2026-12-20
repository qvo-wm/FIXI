#!/bin/bash
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code SHARD=$1; k=${1%/*}; cp ~/fixi_xfer/final3.json data/big/
testpy/bin/python3 code/big/messy.py data/big/final3.json ~/fixi_xfer/messy_$k.json 12; echo EXIT
