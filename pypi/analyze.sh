#!/bin/bash
# Tables from the saved run in data/run (no GPU, under a minute):  bash pypi/analyze.sh  ->  data/run/report.txt
# Needs Python 3.11+ with numpy (the venv of run_all.sh, or python3).
set -e
cd "$(dirname "$0")"
PY=python3; [ -x venv/bin/python ] && PY=venv/bin/python
"$PY" -m pipeline.run configs/saved.toml report > /dev/null
echo "done: $PWD/data/run/report.txt"
