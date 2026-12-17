"""Supervised LoRA fine-tuning for SK-NOVA on a dedicated GPU runner.

Input JSONL format: one JSON object per line with a non-empty "text" field.
This script trains an adapter, not a foundation model from scratch.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
)


def load_texts(path: Path) -> list[str]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            text = item.get("text") if isinstance(item, dict) else None
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Line {line_number} must contain a non-empty 'text' field")
            rows.append(text.strip())
    if not rows:
        raise ValueError("Training dataset is empty")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=os.getenv("NOVA_BASE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct"))
    parser.add_argument("--data", default=os.getenv("NOVA_TRAIN_FILE", "training/data/train.jsonl"))
    parser.add_argument("--output", default=os.getenv("NOVA_OUTPUT_DIR", "artifacts/sk-nova-lora"))
    parser.add_argument("--epochs", type=float, default=float(os.getenv("NOVA_EPOCHS", "1")))
    parser.add_argument("--max-length", type=int, default=int(os.getenv("NOVA_MAX_LENGTH", "512")))
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required. Run this on a GPU-enabled cloud/self-hosted runner; phone and CPU training are not supported.")
    if not torch.cuda.is_bf16_supported():
        compute_dtype = torch.float16
    else:
        compute_dtype = torch.bfloat16

    texts = load_texts(Path(args.data))
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=quant,
        device_map="auto",
        trust_remote_code=False,
    )
    model = prepare_model_for_kbit_training(model)
    model = get_peft_model(model, LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules="all-linear",
    ))
    model.print_trainable_parameters()

    dataset = Dataset.from_dict({"text": texts})
    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=args.max_length)
    tokenized = dataset.map(tokenize, batched=True, remove_columns=["text"])
    training_args = TrainingArguments(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        learning_rate=2e-4,
        logging_steps=5,
        save_strategy="epoch",
        fp16=compute_dtype == torch.float16,
        bf16=compute_dtype == torch.bfloat16,
        gradient_checkpointing=True,
        optim="paged_adamw_8bit",
        report_to="none",
        remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized,
        data_collator=DataCollatorForLanguageModeling(tokenizer, mlm=False),
    )
    trainer.train()
    Path(args.output).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)

    hf_token = os.getenv("HF_TOKEN")
    if hf_token:
        model.push_to_hub("sk-nova-lora", token=hf_token)
        tokenizer.push_to_hub("sk-nova-lora", token=hf_token)
    print(f"Training complete. LoRA adapter saved to: {args.output}")


if __name__ == "__main__":
    main()
