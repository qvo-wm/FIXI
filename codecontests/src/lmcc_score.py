"""LM-CC scoring, using the authors' own implementation (github.com/xchen121/lm-cc at commit c38a26a,
cloned to LMCC_DIR, default FIXI_HOME/lm-cc; ../scripts/setup_envs.sh does this).
Settings from their code: entropy model CodeLlama-7b-hf, temperature 1.0, float32,
boundary threshold tau = 0.67 (absolute entropy, nats), alpha = 0.8."""
import os
import sys

import torch

from common import HOME, lmcc_input

sys.path.insert(0, os.path.join(os.path.expanduser(os.environ.get("LMCC_DIR", os.path.join(HOME, "lm-cc"))), "scripts"))
from lm_cc.lm_cc import (CodeBlockProcessor, TokenEntropyCalculator,  # noqa: E402
                         get_code_with_boundaries, get_lmcc)

ENTROPY_MODEL = "codellama/CodeLlama-7b-hf"
TAU = 0.67


class Scorer:
    def __init__(self, dtype=torch.float32):
        self.calc = TokenEntropyCalculator(model_name=ENTROPY_MODEL, float_type=dtype, device_map={"": 0})
        self.proc = CodeBlockProcessor()

    def __call__(self, code):
        """LM-CC of one program (lower = easier for an LM). None if the block splitter fails."""
        try:
            tokens, ent = self.calc.get_question_entropy(lmcc_input(code))
            text, _, se = get_code_with_boundaries(tokens, ent, threshold=TAU)
            tree = self.proc.parse_code_blocks(text, tokens=tokens, start_end_tokens=se)
            return float(get_lmcc(tree))
        except Exception as e:  # noqa: BLE001
            print("lmcc failed:", repr(e)[:120], flush=True)
            return None
