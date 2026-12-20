#!/bin/bash
# step2_part.sh NAME : vetted packages -> tasks -> requests -> request check, on this machine
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code; n=$1
[ "$2" = skip ] || testpy/bin/python3 code/big/tasks.py data/big/vet3_$n.jsonl data/big/tasks3_$n.json 14
curl -s -m 3 -H "Authorization: Bearer $(cat key)" http://127.0.0.1:18431/v1/models | grep -q teacher || bash code/big/serve_big.sh 0.92 16 || { echo EXIT; exit 1; }
venv/bin/python code/big/requests_.py data/big/tasks3_$n.json data/big/req3_$n.json
venv/bin/python code/big/calib.py data/big/req3_$n.json data/big/cal3_$n.json
cp data/big/cal3_$n.json ~/fixi_xfer/; echo EXIT; sleep 100000
