#!/bin/bash
# Per-host setup: same pinned package versions everywhere, both models, all inside /scratch/qvo/fixi
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/env.sh"; cd $FIXI
( [ -x venv/bin/vllm ] || { uv venv -q --python 3.12 venv && uv pip install -q --python venv/bin/python -r "$D/../configs/requirements.lock"; }; echo VENV_OK ) &
bash "$D/dl_models.sh" QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ@c58857a7f41c0920f73d1b56678640f9c02017d7 Qwen/Qwen2.5-Coder-7B-Instruct@c03e6d358207e414f1eca0bb1891e29f1db0e242 &
wait; echo "EXIT 0"
