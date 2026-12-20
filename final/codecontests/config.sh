# Settings shared by every script in scripts/. Each can be overridden from the environment.
# Defaults keep everything under ~/fixi. On a shared server, point FIXI_RUNS_DIR and HF_HOME at a large local disk;
# on the W&M lab machines we used FIXI_RUNS_DIR=/scratch/$USER/fixi-runs and HF_HOME=/scratch/$USER/hf.

FIXI_CC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export FIXI_SRC="$FIXI_CC/src"
export FIXI_HOME="${FIXI_HOME:-$HOME/fixi}"                # working data: $FIXI_HOME/data, data_large, data_heldout
export FIXI_RUNS_DIR="${FIXI_RUNS_DIR:-$FIXI_HOME/runs}"   # LoRA checkpoints
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"      # models + CodeContests (about 90 GB in all)
export LMCC_DIR="${LMCC_DIR:-$FIXI_HOME/lm-cc}"            # the LM-CC authors' code
export PY_TRAIN="${PY_TRAIN:-$FIXI_HOME/envs/fixi/bin/python}"   # Python 3.11: checker, LM-CC, training, statistics
export PY_VLLM="${PY_VLLM:-$FIXI_HOME/envs/vllm/bin/python}"     # Python 3.12 + vLLM: generator and readers
export FIXI_TEST_PY="${FIXI_TEST_PY:-$PY_TRAIN}"           # programs under test always run with this interpreter
# Llama-3.1-8B is gated on Hugging Face: accept its licence, then `huggingface-cli login` (or set HF_TOKEN)
[ -z "$HF_TOKEN" ] && [ -f "$HOME/.cache/huggingface/token" ] && export HF_TOKEN="$(cat "$HOME/.cache/huggingface/token")"
mkdir -p "$FIXI_HOME" "$FIXI_RUNS_DIR"

# The three frozen readers: Hugging Face id and short tag (the tag names data*/reader_<tag>.jsonl)
READERS=("Qwen/Qwen2.5-Coder-7B-Instruct qwen7b"
         "${LLAMA_ID:-meta-llama/Llama-3.1-8B-Instruct} llama8b"   # LLAMA_ID: e.g. an ungated copy
         "deepseek-ai/deepseek-coder-6.7b-instruct deepseek67b")

log() { echo "== $* ($(date))"; }

# GPU steps can fail on a shared machine (another job takes the memory). Every step resumes where it stopped,
# so retry up to 3 times, 5 minutes apart.
retry() { for a in 1 2 3; do "$@" && return 0; echo "!! attempt $a failed: $* ($(date))"; sleep 300; done; return 1; }

# Python warnings from parsing model-written code are noise; hide them.
quiet() { "$@" 2>&1 | grep -v -E "SyntaxWarning|^<unknown>"; return "${PIPESTATUS[0]}"; }

# Steps 5-11 (with DPO, 6b, after 7) for the current FIXI_RUN, shared by the pilot and the main run.
train_and_evaluate() {
  log "s5 build SFT"
  "$PY_TRAIN" s5_build_sft.py 1.0 | tee "$FIXI_HOME/s5_${FIXI_RUN:-small}.txt"
  local n; n=$(grep -oE "[0-9]+ SFT examples" "$FIXI_HOME/s5_${FIXI_RUN:-small}.txt" | grep -oE "^[0-9]+")
  if [ "$n" -lt 80 ]; then log "fewer than 80 examples with delta 1.0: using delta 0"; "$PY_TRAIN" s5_build_sft.py 0; fi
  log "s6 train";    retry "$PY_TRAIN" s6_train.py
  log "s7 select";   retry "$PY_TRAIN" s7_select.py
  log "s6b DPO";     retry "$PY_TRAIN" s6b_dpo.py
  log "s8 versions"; retry "$PY_TRAIN" s8_versions.py
  read_and_analyse
}

# Steps 9-11: every reader on every version of the test programs, then the statistics.
read_and_analyse() {
  for r in "${READERS[@]}"; do log "s9 reader $r"; retry "$PY_VLLM" s9_readers.py $r; done
  log "s10 stats";    "$PY_TRAIN" s10_stats.py > /dev/null
  log "s11 analysis"; "$PY_TRAIN" s11_analysis.py > /dev/null
}
