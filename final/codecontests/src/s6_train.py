"""Step 6: SFT with LoRA on Qwen2.5-Coder-1.5B-Instruct (bf16, no 4-bit needed on a 48 GB GPU).
Only completion tokens are scored (prompt labels = -100). Checkpoints: FIXI_RUNS_DIR/<run>/fixi-sft/checkpoint-*"""
import json
import os

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, EarlyStoppingCallback, Trainer, TrainingArguments

from common import DATA, RUNS

BASE = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
MAX_LEN = 3072
OUT = os.environ.get("FIXI_OUT", os.path.join(RUNS, "fixi-sft"))
SFT = os.environ.get("FIXI_SFT", os.path.join(DATA, "sft.jsonl"))
# epochs: 3 by default; a run can override it with data*/train_config.json, e.g. {"epochs": 5}
CFG = os.path.join(DATA, "train_config.json")
CONF = json.load(open(CFG)) if os.path.exists(CFG) else {}
EPOCHS = CONF.get("epochs", 3)
# early stopping (large run): hold out 10% of the SFT examples, stop when their loss has not improved for 2 epochs
EARLY_STOP = CONF.get("early_stopping", False)
EPOCHS = int(os.environ.get("FIXI_EPOCHS", EPOCHS))  # e.g. the epoch sweep

tok = AutoTokenizer.from_pretrained(BASE)


def encode(ex):
    p_ids = tok.apply_chat_template([{"role": "user", "content": ex["prompt"]}], tokenize=True, add_generation_prompt=True)
    c_ids = tok(ex["completion"] + "<|im_end|>", add_special_tokens=False)["input_ids"]
    return {"input_ids": p_ids + c_ids, "labels": [-100] * len(p_ids) + c_ids}


def collate(batch):
    n = max(len(b["input_ids"]) for b in batch)
    pad = tok.pad_token_id
    ids = torch.tensor([b["input_ids"] + [pad] * (n - len(b["input_ids"])) for b in batch])
    labels = torch.tensor([b["labels"] + [-100] * (n - len(b["labels"])) for b in batch])
    mask = torch.tensor([[1] * len(b["input_ids"]) + [0] * (n - len(b["input_ids"])) for b in batch])
    return {"input_ids": ids, "labels": labels, "attention_mask": mask}


def main():
    data = [encode(json.loads(l)) for l in open(SFT)]
    before = len(data)
    data = [d for d in data if len(d["input_ids"]) <= MAX_LEN]
    print(f"{len(data)} examples ({before - len(data)} dropped as too long), up to {EPOCHS} epochs", flush=True)
    eval_data = None
    if EARLY_STOP:
        import random
        random.Random(0).shuffle(data)
        n_eval = max(10, len(data) // 10)
        eval_data, data = data[:n_eval], data[n_eval:]
        print(f"early stopping on: {len(data)} train / {len(eval_data)} held-out examples, patience 2 epochs", flush=True)

    model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0}, attn_implementation="sdpa")
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()

    args = TrainingArguments(
        output_dir=OUT, num_train_epochs=EPOCHS, learning_rate=2e-4,
        per_device_train_batch_size=1, gradient_accumulation_steps=8,
        lr_scheduler_type="cosine", warmup_ratio=0.03, logging_steps=5,
        save_strategy="epoch", seed=int(os.environ.get("FIXI_SEED", 0)), data_seed=int(os.environ.get("FIXI_SEED", 0)), bf16=True, report_to="none",
        remove_unused_columns=False, max_steps=int(os.environ.get("FIXI_MAX_STEPS", -1)),
        **(dict(eval_strategy="epoch", per_device_eval_batch_size=1, load_best_model_at_end=True,
                metric_for_best_model="eval_loss", greater_is_better=False) if eval_data else {}),
    )
    callbacks = [EarlyStoppingCallback(early_stopping_patience=2)] if eval_data else []
    Trainer(model=model, args=args, train_dataset=data, eval_dataset=eval_data, data_collator=collate,
            callbacks=callbacks).train()
    print("TRAINING DONE", flush=True)


if __name__ == "__main__":
    main()
