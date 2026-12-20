#!/bin/bash
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/env.sh"; cd $FIXI; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
nice -n 5 venv/bin/python -W ignore "$D/final_eval.py" data/clf_F.json ~/fixi_xfer ~/fixi_xfer data/lmcc.json data/extra_F.json
