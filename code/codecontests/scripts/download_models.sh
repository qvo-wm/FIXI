#!/bin/bash
# Downloads the dataset shards and every model into HF_HOME (about 90 GB). Llama-3.1-8B needs an accepted licence.
set -e
source "$(dirname "$0")/../config.sh"
dl() { "$PY_VLLM" -c "import sys; from huggingface_hub import snapshot_download as s
p = s(sys.argv[1], repo_type=sys.argv[2], allow_patterns=sys.argv[3:]); print('downloaded', sys.argv[1], flush=True)" "$@"; }
W='*.json *.safetensors *.txt tokenizer.model'
# CodeContests: shards 0-15 (pilot + main training), 20-29 (held-out programs), valid, test
dl deepmind/code_contests dataset "data/train-0000[0-9]-*" "data/train-0001[0-5]-*" "data/train-0002[0-9]-*" "data/valid-*" "data/test-*" &
dl Qwen/Qwen2.5-Coder-14B-Instruct model $W &              # generator
dl codellama/CodeLlama-7b-hf model $W &                    # LM-CC entropy model
dl Qwen/Qwen2.5-Coder-1.5B-Instruct model $W &             # FIXI student
wait
for r in "${READERS[@]}"; do dl ${r% *} model $W; done     # readers
log "all downloads done"
