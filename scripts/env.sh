# source on the lab host: keeps every cache inside $FIXI
if [ -d /sciclone/scr10/qvo/fixi ]; then export FIXI=/sciclone/scr10/qvo/fixi PATH=/usr/local/slurm/bin:$PATH; else export FIXI=/scratch/qvo/fixi; fi
export PATH=$HOME/.local/bin:$PATH
export UV_CACHE_DIR=$FIXI/cache/uv UV_PYTHON_INSTALL_DIR=$FIXI/py HF_HOME=$FIXI/hf XDG_CACHE_HOME=$FIXI/cache TMPDIR=$FIXI/tmp
export HF_HUB_DISABLE_TELEMETRY=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 TOKENIZERS_PARALLELISM=false
mkdir -p $FIXI/{cache,tmp,logs,data,results}
