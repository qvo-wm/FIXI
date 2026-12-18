#!/bin/bash
# dl_models.sh repo@sha ...   parallel, pinned downloads
source "$(dirname "$0")/env.sh"
for a in "$@"; do ( uvx -q --from huggingface_hub hf download "${a%@*}" --revision "${a#*@}" --exclude "*.py" --exclude "*.bin" >/dev/null && echo "DL_OK ${a%@*}" || echo "DL_FAIL ${a%@*}" ) & done; wait; echo DL_END
