#!/bin/bash
#SBATCH -J fixi_setup -N1 -n1 -c8 --mem=24G -t 01:30:00 -w gu01 -o /sciclone/scr10/qvo/fixi/logs/setup.log
source /sciclone/scr10/qvo/fixi/code/scripts/env.sh; cd $FIXI; export UV_LINK_MODE=copy
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh; }
uv --version
bash code/scripts/dl_models.sh QuantTrio/Qwen3-Coder-30B-A3B-Instruct-AWQ@c58857a7f41c0920f73d1b56678640f9c02017d7 &
[ -x venv/bin/vllm ] || { uv venv -q --python 3.12 venv && uv pip install -q --python venv/bin/python -r code/configs/requirements.lock; }; venv/bin/python -c "import vllm; print('VENV_OK', vllm.__version__)"
wait; echo "EXIT 0"
