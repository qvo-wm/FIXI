#!/bin/bash
# Study 1: FIXI on 244 small Python libraries from PyPI, end to end (about 15-20 h on one 48 GB GPU).
# Needs Linux, an NVIDIA GPU, uv, and bubblewrap (bwrap). Every step resumes where it stopped: rerun this script after a failure.
# Results: runs/dec2026_fresh/report.txt (Table 1 libraries, RQ2 and RQ3 on libraries).
set -e
cd "$(dirname "$0")"
[ -x venv/bin/python ] || { uv venv --python 3.12 venv && uv pip install --python venv/bin/python -r configs/requirements.lock; }
source venv/bin/activate
export FIXI=$PWD/work; mkdir -p "$FIXI"                     # holds the local model server's key
[ -d lm-cc ] || git clone -q https://github.com/xchen121/lm-cc lm-cc
git -C lm-cc checkout -q c38a26afdfc29ee517d734c6b677a4d6c65ec59b
[ -f data/dec2026/split.json ] || python scripts/refetch.py  # downloads the 244 pinned wheels, checks every file's SHA-256
python -m pipeline.run configs/dec2026_fresh.toml
echo "done: $PWD/runs/dec2026_fresh/report.txt"
