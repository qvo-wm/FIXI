#!/bin/bash
# One-time setup: two Python environments and the LM-CC authors' code. Needs conda (or mamba) and git.
set -e
source "$(dirname "$0")/../config.sh"
mkdir -p "$FIXI_HOME/envs"
[ -x "$PY_TRAIN" ] || conda create -y -q -p "$FIXI_HOME/envs/fixi" python=3.11
"$PY_TRAIN" -m pip install -q -r "$FIXI_CC/requirements-train.txt"
[ -x "$PY_VLLM" ] || conda create -y -q -p "$FIXI_HOME/envs/vllm" python=3.12
"$PY_VLLM" -m pip install -q -r "$FIXI_CC/requirements-vllm.txt"
# LM-CC, pinned to the commit we used
[ -d "$LMCC_DIR" ] || git clone -q https://github.com/xchen121/lm-cc "$LMCC_DIR"
git -C "$LMCC_DIR" checkout -q c38a26afdfc29ee517d734c6b677a4d6c65ec59b
"$PY_TRAIN" -c "import torch, transformers, peft, tree_sitter; print('train env OK', torch.__version__, torch.cuda.is_available())"
"$PY_VLLM" -c "import vllm; print('vllm env OK', vllm.__version__)"
