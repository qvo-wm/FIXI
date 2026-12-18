#!/bin/bash
# agent_lab.sh TASKS OUT N VERS SHARD CONC : uses the model server already running here, or starts one
source "$(dirname "$0")/env.sh"; cd $FIXI; export PYTHONPATH=$FIXI/code SHARD=$5 CONC=$6
curl -s -m 3 -H "Authorization: Bearer $(cat key)" http://127.0.0.1:18431/v1/models | grep -q teacher || bash code/big/serve_big.sh 0.92 $(( $6 + 2 )) || { echo EXIT; exit 1; }
venv/bin/python code/big/agent.py $1 $2 $3 $4; echo EXIT; sleep 100000
