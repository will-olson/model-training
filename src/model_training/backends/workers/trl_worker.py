"""Scalable TRL (SFTTrainer / DPOTrainer) remote worker with batched LoRA and paired evaluation."""

from __future__ import annotations

import json
import os
from pathlib import Path

# __EMBED_EVALUATION__
# __EMBED_PROMPTS__
# __EMBED_LORA_TARGETS__
if __package__:
    from model_training.eval import digest, evaluate, load_rows, paired
    from model_training.backends.workers.lora_targets import validate_lora_targets
    from model_training.backends.workers.prompts import configure_prompt, encode_prompt, format_prompt


def generate(model, tok, prompt: str, limit: int = 128) -> str:
    import torch

    ids = encode_prompt(tok, prompt)
    model.eval()
    with torch.inference_mode():
        x = torch.tensor([ids], device=model.device)
        y = model.generate(
            input_ids=x,
            attention_mask=torch.ones_like(x),
            max_new_tokens=limit,
            do_sample=False,
            pad_token_id=tok.eos_token_id,
        )
    return tok.decode(y[0, len(ids) :], skip_special_tokens=True).strip()


def check_lengths(rows, tok, answer_limit: int = 128, maxlen: int = 1024) -> None:
    """Reject oversized examples before TRL can silently truncate them."""
    if tok.eos_token_id is None or not 1 <= answer_limit <= 256:
        raise ValueError("Tokenizer needs an EOS token and an answer limit between 1 and 256")
    for row in rows:
        head = encode_prompt(tok, row["prompt"])
        for field in ("target", "rejected"):
            if field not in row:
                continue
            tail = tok.encode(row[field], add_special_tokens=False) + [tok.eos_token_id]
            if not head or len(head) + len(tail) > maxlen or len(tail) > answer_limit:
                raise ValueError(f"Example exceeds context ({maxlen}) or answer ({answer_limit}) token limit")


def remote(local=None) -> None:
    import peft
    import torch
    import transformers
    import trl
    from datasets import Dataset
    from huggingface_hub import HfApi
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import DPOConfig, DPOTrainer, SFTConfig, SFTTrainer

    config = json.loads(os.environ["AP_CONFIG"])
    torch.manual_seed(config.get("seed", 42))
    gpu = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    if not local and not gpu:
        raise RuntimeError("TRL worker requires a BF16-capable CUDA GPU")

    data_path = Path(local or "/mnt/training/data.jsonl")
    if digest(data_path.read_bytes()) != config["data_sha256"]:
        raise ValueError("Training dataset checksum mismatch")
    method = config.get("method", "lora")
    if method not in ("lora", "dpo"):
        raise ValueError("Unsupported TRL method")
    rows = load_rows(data_path, config["metric"], method=method)

    opts: dict = {"revision": config["revision"], "trust_remote_code": False}
    tok = AutoTokenizer.from_pretrained(config["model"], **opts)
    configure_prompt(tok, config)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    check_lengths(rows, tok, answer_limit=max(128, int(config.get("limit", 128))))

    model = AutoModelForCausalLM.from_pretrained(
        config["model"],
        **opts,
        use_safetensors=True,
        dtype=torch.bfloat16 if gpu else torch.float32,
    ).to("cuda" if gpu else "cpu")
    validate_lora_targets(model, config)

    def assess(net):
        pred = {
            r["id"]: generate(net, tok, r["prompt"], config.get("limit", 128))
            for r in rows
            if r["split"] == "eval"
        }
        return evaluate(rows, pred, config["metric"])

    print("Measuring baseline", flush=True)
    base_flags = assess(model)

    train_rows = [r for r in rows if r["split"] == "train"]
    out_dir = Path("result")
    out_dir.mkdir(parents=True, exist_ok=True)
    peft_cfg = LoraConfig(
        r=int(config.get("lora_r", 16)),
        lora_alpha=int(config.get("lora_alpha", 32)),
        lora_dropout=0.0 if method == "dpo" else 0.05,
        target_modules=config.get("target_modules", ["q_proj", "v_proj"]),
        task_type="CAUSAL_LM",
    )
    report_to = "trackio" if config.get("trackio_project") else "none"

    if method == "dpo":
        ds = Dataset.from_list(
            [
                {
                    "prompt": format_prompt(tok, r["prompt"]),
                    "chosen": r["target"],
                    "rejected": r["rejected"],
                }
                for r in train_rows
            ]
        )
        trainer = DPOTrainer(
            model=model,
            args=DPOConfig(
                output_dir=str(out_dir / "work"),
                num_train_epochs=int(config["epochs"]),
                per_device_train_batch_size=int(config.get("batch_size", 2)),
                gradient_accumulation_steps=int(config.get("grad_accum", 4)),
                learning_rate=float(config.get("lr", 5e-5)),
                bf16=gpu,
                use_cpu=not gpu,
                seed=config.get("seed", 42),
                logging_steps=1,
                save_strategy="no",
                report_to=report_to,
                max_length=1024,
            ),
            train_dataset=ds,
            processing_class=tok,
            peft_config=peft_cfg,
        )
    else:
        ds = Dataset.from_list(
            [
                {"prompt": format_prompt(tok, r["prompt"]), "completion": r["target"] + (tok.eos_token or "")}
                for r in train_rows
            ]
        )
        trainer = SFTTrainer(
            model=model,
            args=SFTConfig(
                output_dir=str(out_dir / "work"),
                num_train_epochs=int(config["epochs"]),
                per_device_train_batch_size=int(config.get("batch_size", 2)),
                gradient_accumulation_steps=int(config.get("grad_accum", 4)),
                learning_rate=float(config.get("lr", 2e-4)),
                bf16=gpu,
                use_cpu=not gpu,
                seed=config.get("seed", 42),
                logging_steps=1,
                save_strategy="no",
                report_to=report_to,
                max_length=1024,
                completion_only_loss=True,
            ),
            train_dataset=ds,
            processing_class=tok,
            peft_config=peft_cfg,
        )

    trainer.train()
    losses = [
        round(float(entry["loss"]), 5)
        for entry in trainer.state.log_history
        if "loss" in entry
    ]

    print("Measuring fine-tuned adapter", flush=True)
    result = paired(base_flags, assess(trainer.model))
    if config["metric"] == "grounded":
        result["warning"] += " Grounded checks are lexical diagnostics, not proof of factual correctness."
    result.update(
        config,
        loss=losses,
        versions={
            "torch": torch.__version__,
            "peft": peft.__version__,
            "transformers": transformers.__version__,
            "trl": trl.__version__,
        },
        seed=config.get("seed", 42),
        train_rows=len(train_rows),
    )

    trainer.model.save_pretrained(str(out_dir), safe_serialization=True, save_embedding_layers=False)
    result["artifacts"] = {name: digest((out_dir / name).read_bytes())
                           for name in ("adapter_config.json", "adapter_model.safetensors")}
    (out_dir / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    if local:
        return
    api = HfApi()
    if not api.repo_info(config["output"]).private:
        raise RuntimeError("Private destination repository is required")
    api.upload_folder(
        repo_id=config["output"],
        folder_path=str(out_dir),
        allow_patterns=["adapter_config.json", "adapter_model.safetensors", "report.json"],
    )
    print(f"Complete n={result['n']} gain={result['gain']:+.4f}", flush=True)


if __name__ == "__main__":
    import sys
    remote(sys.argv[2] if sys.argv[1:2] == ["local"] else None)
