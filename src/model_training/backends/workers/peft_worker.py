"""Self-contained completion-only PEFT (LoRA / QLoRA / DPO) worker and offline CPU smoke test."""

from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

# __EMBED_EVALUATION__
# __EMBED_PROMPTS__
# __EMBED_LORA_TARGETS__
if __package__:
    from model_training.eval import digest, evaluate, load_rows, paired
    from model_training.backends.workers.lora_targets import validate_lora_targets
    from model_training.backends.workers.prompts import configure_prompt, encode_prompt


def encode(tok, prompt: str) -> list[int]:
    return encode_prompt(tok, prompt)


def batches(rows, tok, maxlen: int = 1024, answer_limit: int = 128):
    examples = []
    if tok.eos_token_id is None:
        raise ValueError("Tokenizer needs an EOS token")
    if not 1 <= answer_limit <= 256:
        raise ValueError("Answer token limit must be between 1 and 256")
    for row in rows:
        head = encode(tok, row["prompt"])
        tail = tok.encode(row["target"], add_special_tokens=False) + [tok.eos_token_id]
        if not head or len(head) + len(tail) > maxlen or len(tail) > answer_limit:
            raise ValueError(f"Example exceeds context ({maxlen}) or answer ({answer_limit}) token limit")
        if row["split"] == "train":
            examples.append((head + tail, [-100] * len(head) + tail))
    return examples


def generate(model, tok, prompt: str, limit: int = 128) -> str:
    import torch

    ids = encode(tok, prompt)
    if len(ids) > 1024:
        raise ValueError("Prompt exceeds 1024 tokens")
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


def train(model, tok, rows, config: dict, out: str | Path) -> dict:
    import peft
    import torch
    import transformers
    from peft import LoraConfig, get_peft_model

    validate_lora_targets(model, config)
    model.requires_grad_(False)
    answer_limit = max(128, int(config.get("limit", 128)))
    examples = batches(rows, tok, answer_limit=answer_limit)
    rng = random.Random(config.get("seed", 42))
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=False)

    def assess(net):
        pred = {
            r["id"]: generate(net, tok, r["prompt"], config.get("limit", 128))
            for r in rows
            if r["split"] == "eval"
        }
        return evaluate(rows, pred, config["metric"])

    print("Measuring baseline", flush=True)
    base = assess(model)
    method = config.get("method", "lora")
    if method == "qlora":
        model = peft.prepare_model_for_kbit_training(model, use_gradient_checkpointing=False)
    if method == "dpo":
        rejected = batches(
            [dict(r, target=r["rejected"]) for r in rows if r["split"] == "train"], tok,
            answer_limit=answer_limit,
        )
        examples = list(zip(examples, rejected))

    init_adapter = config.get("init_adapter")
    if init_adapter:
        from peft import PeftModel

        source = init_adapter.get("local_path") or init_adapter.get("repo")
        if not source:
            raise ValueError("Warm-start requires a source adapter path or repo.")
        adapted = PeftModel.from_pretrained(
            model,
            source,
            revision=init_adapter.get("revision"),
            is_trainable=True,
        )
        print(f"Warm-started from {source}", flush=True)
    else:
        adapted = get_peft_model(
            model,
            LoraConfig(
                r=int(config.get("lora_r", 8)),
                lora_alpha=int(config.get("lora_alpha", 16)),
                lora_dropout=0 if method == "dpo" else 0.05,
                target_modules=config.get("target_modules", ["q_proj", "v_proj"]),
                task_type="CAUSAL_LM",
            ),
        )
    opt = torch.optim.AdamW(
        [p for p in adapted.parameters() if p.requires_grad],
        lr=float(config.get("lr", 0.0002)),
    )

    def logp(pair):
        ids, labels = pair
        x = torch.tensor([ids], device=model.device)
        y = torch.tensor([labels[1:]], device=model.device)
        logits = adapted(input_ids=x, use_cache=False).logits[:, :-1].float()
        return -torch.nn.functional.cross_entropy(
            logits.flatten(0, 1), y.flatten(), ignore_index=-100, reduction="sum"
        )

    losses: list[float] = []
    for epoch in range(int(config["epochs"])):
        adapted.train()
        rng.shuffle(examples)
        for ids, labels in examples:
            opt.zero_grad(set_to_none=True)
            if method == "dpo":
                with torch.no_grad(), adapted.disable_adapter():
                    reference = logp(ids) - logp(labels)
                loss = -torch.nn.functional.logsigmoid(0.1 * (logp(ids) - logp(labels) - reference))
            else:
                x = torch.tensor([ids], device=model.device)
                y = torch.tensor([labels], device=model.device)
                loss = adapted(input_ids=x, labels=y, use_cache=False).loss
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite loss encountered")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(adapted.parameters(), 1.0)
            opt.step()
            losses.append(round(loss.item(), 5))
            if len(losses) % 8 == 0:
                print(f"epoch {epoch + 1} step {len(losses)} loss {losses[-1]}", flush=True)

    print("Measuring fine-tuned adapter", flush=True)
    result = paired(base, assess(adapted))
    if config["metric"] == "grounded":
        result["warning"] += " Grounded checks are lexical diagnostics, not proof of factual correctness."
    result.update(
        config,
        loss=losses,
        versions={
            "torch": torch.__version__,
            "peft": peft.__version__,
            "transformers": transformers.__version__,
        },
        seed=config.get("seed", 42),
        train_rows=len(examples),
    )
    adapted.save_pretrained(str(out_dir), safe_serialization=True, save_embedding_layers=False)
    result["artifacts"] = {name: digest((out_dir / name).read_bytes())
                           for name in ("adapter_config.json", "adapter_model.safetensors")}
    (out_dir / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def is_vision(config: dict) -> bool:
    return config.get("architecture") == "vision_lm"


def image_root(config: dict, default: str | Path) -> Path:
    return Path(config.get("image_root") or default)


def check_vision_config(config: dict) -> None:
    if config.get("init_adapter") is not None:
        raise ValueError(
            "Warm-start (init_adapter) is not supported for vision_lm models. "
            "Remove the warm-start adapter or choose a causal_lm model."
        )
    try:
        from PIL import Image  # noqa: F401
    except ImportError as exc:
        raise ValueError(
            "Vision-language training needs Pillow, but PIL could not be imported. "
            "Add Pillow to the training worker dependencies (requirements-train.txt), "
            "or install it locally with: uv sync --extra images"
        ) from exc


def load_image(root: str | Path, row: dict):
    """Open a row image stored relative to the dataset directory."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError(
            "Vision-language training needs Pillow, but PIL could not be imported. "
            "Add Pillow to the training worker dependencies (requirements-train.txt), "
            "or install it locally with: uv sync --extra images"
        ) from exc
    if "image" not in row:
        raise ValueError(f"Vision-language rows need an image: {row['id']}")
    path = Path(root) / row["image"]
    if not path.is_file():
        raise ValueError(f"Missing image for row {row['id']}: {row['image']}")
    with Image.open(path) as image:
        return image.convert("RGB")


def vision_prompt(processor, prompt: str, config: dict) -> str:
    content = [{"type": "image"}, {"type": "text", "text": prompt}]
    if config.get("template", "task") == "chat":
        return processor.apply_chat_template(
            [{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True
        )
    return "<image>\n### Task\n" + prompt + "\n### Answer\n"


def vision_batches(rows, processor, config: dict, root, answer_limit: int = 128, maxlen: int = 4096):
    tok = processor.tokenizer
    if tok.eos_token_id is None:
        raise ValueError("Tokenizer needs an EOS token")
    examples = []
    for row in rows:
        if row["split"] != "train":
            continue
        image = load_image(root, row)
        head = processor(text=[vision_prompt(processor, row["prompt"], config)], images=[image], return_tensors="pt")
        tail = tok.encode(row["target"], add_special_tokens=False) + [tok.eos_token_id]
        head_len = int(head["input_ids"].shape[1])
        if not head_len or head_len + len(tail) > maxlen or len(tail) > answer_limit:
            raise ValueError(f"Example exceeds context ({maxlen}) or answer ({answer_limit}) token limit")
        full = processor(
            text=[vision_prompt(processor, row["prompt"], config) + row["target"] + tok.eos_token],
            images=[image],
            return_tensors="pt",
        )
        ids = full["input_ids"][0].tolist()
        if ids[:head_len] != head["input_ids"][0].tolist():
            raise ValueError(f"Prompt tokens change when the answer is appended: {row['id']}")
        labels = [-100] * head_len + ids[head_len:]
        inputs = {k: v for k, v in full.items()}
        examples.append((inputs, labels))
    return examples


def vision_generate(model, processor, prompt: str, image, config: dict, limit: int = 128) -> str:
    import torch

    inputs = processor(text=[vision_prompt(processor, prompt, config)], images=[image], return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    n = int(inputs["input_ids"].shape[1])
    model.eval()
    with torch.inference_mode():
        y = model.generate(
            **inputs,
            max_new_tokens=limit,
            do_sample=False,
            pad_token_id=processor.tokenizer.eos_token_id,
        )
    return processor.tokenizer.decode(y[0, n:], skip_special_tokens=True).strip()


def train_vision(model, processor, rows, config: dict, out: str | Path, root) -> dict:
    check_vision_config(config)
    import peft
    import torch
    import transformers
    from peft import LoraConfig, get_peft_model

    if config.get("method", "lora") == "dpo":
        raise ValueError("DPO is not supported for vision-language models")
    validate_lora_targets(model, config)
    model.requires_grad_(False)
    answer_limit = max(128, int(config.get("limit", 128)))
    examples = vision_batches(rows, processor, config, root, answer_limit=answer_limit)
    rng = random.Random(config.get("seed", 42))
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=False)

    def assess(net):
        pred = {
            r["id"]: vision_generate(
                net, processor, r["prompt"], load_image(root, r), config, config.get("limit", 128)
            )
            for r in rows
            if r["split"] == "eval"
        }
        return evaluate(rows, pred, config["metric"])

    print("Measuring baseline", flush=True)
    base = assess(model)
    method = config.get("method", "lora")
    if method == "qlora":
        model = peft.prepare_model_for_kbit_training(model, use_gradient_checkpointing=False)
    adapted = get_peft_model(
        model,
        LoraConfig(
            r=int(config.get("lora_r", 8)),
            lora_alpha=int(config.get("lora_alpha", 16)),
            lora_dropout=0.05,
            target_modules=config.get("target_modules", ["q_proj", "v_proj"]),
            task_type="CAUSAL_LM",
        ),
    )
    opt = torch.optim.AdamW([p for p in adapted.parameters() if p.requires_grad], lr=float(config.get("lr", 0.0002)))
    losses: list[float] = []
    for epoch in range(int(config["epochs"])):
        adapted.train()
        rng.shuffle(examples)
        for inputs, labels in examples:
            opt.zero_grad(set_to_none=True)
            moved = {k: v.to(model.device) for k, v in inputs.items()}
            y = torch.tensor([labels], device=model.device)
            loss = adapted(**moved, labels=y, use_cache=False).loss
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite loss encountered")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(adapted.parameters(), 1.0)
            opt.step()
            losses.append(round(loss.item(), 5))

    print("Measuring fine-tuned adapter", flush=True)
    result = paired(base, assess(adapted))
    result.update(
        config,
        loss=losses,
        versions={"torch": torch.__version__, "peft": peft.__version__, "transformers": transformers.__version__},
        seed=config.get("seed", 42),
        train_rows=len(examples),
    )
    adapted.save_pretrained(str(out_dir), safe_serialization=True, save_embedding_layers=False)
    result["artifacts"] = {name: digest((out_dir / name).read_bytes())
                           for name in ("adapter_config.json", "adapter_model.safetensors")}
    (out_dir / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def tiny():
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM

    vocab = {"[UNK]": 0, "[EOS]": 1, "[PAD]": 2}
    for word in "Task Answer approve reject yes no alpha beta gamma delta".split():
        vocab[word] = len(vocab)
    raw = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    raw.pre_tokenizer = pre_tokenizers.Whitespace()
    tok = PreTrainedTokenizerFast(
        tokenizer_object=raw, unk_token="[UNK]", eos_token="[EOS]", pad_token="[PAD]"
    )
    model = Qwen3ForCausalLM(
        Qwen3Config(
            vocab_size=len(tok),
            hidden_size=32,
            intermediate_size=64,
            num_hidden_layers=1,
            num_attention_heads=2,
            num_key_value_heads=2,
            head_dim=16,
            eos_token_id=1,
            pad_token_id=2,
        )
    )
    return model, tok


def smoke(path: str | Path) -> dict:
    import torch
    from peft import PeftModel

    torch.set_num_threads(1)
    torch.manual_seed(42)
    model, tok = tiny()
    rows = [
        {
            "id": str(i),
            "split": "train" if i < 4 else "eval",
            "prompt": s,
            "target": "yes" if "approve" in s else "no",
        }
        for i, s in enumerate(
            [
                "approve alpha",
                "reject beta",
                "approve gamma",
                "reject delta",
                "approve delta",
                "reject alpha",
            ]
        )
    ]
    report = train(
        model,
        tok,
        rows,
        {"metric": "exact", "model": "random miniature Qwen3", "epochs": 4, "limit": 3, "method": "lora"},
        path,
    )
    torch.manual_seed(42)
    reloaded = PeftModel.from_pretrained(tiny()[0], str(path))
    if not any(p.abs().sum().item() > 0 for k, p in reloaded.named_parameters() if "lora_B" in k):
        raise RuntimeError("Adapter weights did not update")
    sample_out = generate(reloaded, tok, "approve delta", 3)
    summary = {
        "status": "passed",
        "output_dir": str(Path(path).resolve()),
        "updates": len(report["loss"]),
        "initial_loss": report["loss"][0],
        "final_loss": report["loss"][-1],
        "sample_generation": sample_out,
    }
    print(json.dumps(summary), flush=True)
    return summary


def base_model(config: dict):
    if is_vision(config):
        check_vision_config(config)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    opts: dict = {"revision": config["revision"], "trust_remote_code": False}
    if is_vision(config):
        from transformers import AutoModelForImageTextToText, AutoProcessor

        processor = AutoProcessor.from_pretrained(config["model"], **opts)
        configure_prompt(processor.tokenizer, config)
        vision_opts = dict(opts)
        if config.get("method") == "qlora":
            raise ValueError("QLoRA is not supported for vision-language models yet")
        model = AutoModelForImageTextToText.from_pretrained(
            config["model"], **vision_opts, use_safetensors=True,
            dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        )
        return model.to("cuda" if torch.cuda.is_available() else "cpu"), processor
    tok = AutoTokenizer.from_pretrained(config["model"], **opts)
    configure_prompt(tok, config)
    if config.get("method") == "qlora":
        from transformers import BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise ValueError("QLoRA requires a CUDA-capable GPU")
        opts.update(
            quantization_config=BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
            ),
            device_map={"": 0},
        )
    model = AutoModelForCausalLM.from_pretrained(
        config["model"],
        **opts,
        use_safetensors=True,
        dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
    )
    if config.get("method") == "qlora":
        return model, tok
    return model.to("cuda" if torch.cuda.is_available() else "cpu"), tok


def remote() -> None:
    import torch
    from huggingface_hub import HfApi

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("Remote PEFT worker requires a BF16-capable CUDA GPU")
    config = json.loads(os.environ["AP_CONFIG"])
    torch.manual_seed(config.get("seed", 42))
    path = Path("/mnt/training/data.jsonl")
    if digest(path.read_bytes()) != config["data_sha256"]:
        raise ValueError("Training dataset checksum mismatch")
    rows = load_rows(path, config["metric"], method=config.get("method", "lora"))
    model, tok = base_model(config)
    out = Path("result")
    if is_vision(config):
        result = train_vision(model, tok, rows, config, out, path.parent)
    else:
        result = train(model, tok, rows, config, out)
    api = HfApi()
    if not api.repo_info(config["output"]).private:
        raise RuntimeError("Private destination repository is required")
    api.upload_folder(
        repo_id=config["output"],
        folder_path=str(out),
        allow_patterns=["adapter_config.json", "adapter_model.safetensors", "report.json"],
    )
    print(f"Complete n={result['n']} gain={result['gain']:+.4f}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        smoke(sys.argv[2])
    elif sys.argv[1:2] == ["local"]:
        import torch
        config = json.loads(os.environ["AP_CONFIG"])
        torch.manual_seed(config.get("seed", 42))
        path = Path(sys.argv[2])
        if digest(path.read_bytes()) != config["data_sha256"]:
            raise ValueError("Training dataset checksum mismatch")
        rows = load_rows(path, config["metric"], method=config["method"])
        model, tok = base_model(config)
        if is_vision(config):
            train_vision(model, tok, rows, config, "result", image_root(config, path.parent))
        else:
            train(model, tok, rows, config, "result")
    elif len(sys.argv) > 1 and sys.argv[1] == "compare":
        from peft import PeftModel

        folder = Path(sys.argv[2])
        config = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        model, tok = base_model(config)
        prompt = sys.argv[3]
        limit = config.get("limit", 128)
        baseline_text = generate(model, tok, prompt, limit)
        adapter_text = generate(PeftModel.from_pretrained(model, str(folder)), tok, prompt, limit)
        print(json.dumps({"prompt": prompt, "baseline": baseline_text, "adapter": adapter_text}), flush=True)
    else:
        remote()
