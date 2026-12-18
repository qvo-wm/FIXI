#!/bin/bash
# author_range.sh START END : write tasks in resumable chunks of 12 codebases, then top up. Assumes the teacher server is starting.
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/env.sh"; cd $FIXI; export CB=codebases_new.jsonl TAG=${TAG:-N}
for ((a=$1; a<$2; a+=12)); do b=$((a+12)); (( b > $2 )) && b=$2
 [ -s data/tasks_all_${TAG}${a}_${b}.json ] || venv/bin/python -W ignore -u "$D/author.py" $a $b 2>&1 | grep -E "good|probes done|Error"
done
venv/bin/python -W ignore -u "$D/topup.py" chunks:$TAG $TAG 2>&1 | grep -E "^round|Error"
