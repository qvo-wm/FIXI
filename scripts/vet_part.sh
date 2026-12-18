#!/bin/bash
# vet_part.sh NAME A:B  (CPU only)
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code; mkdir -p data/big
bash code/big/testenv.sh || { echo EXIT; exit 1; }
[ "$(hostname -s)" = isc2357-06 ] || cp ~/fixi_xfer/scan2.jsonl data/big/
nice -n 5 testpy/bin/python3 code/big/vet.py data/big/scan2.jsonl data/big/vet2_$1.jsonl 13 $2
nice -n 5 testpy/bin/python3 code/big/tasks.py data/big/vet2_$1.jsonl data/big/tasks2_$1.json 13
cp data/big/tasks2_$1.json ~/fixi_xfer/; echo EXIT
