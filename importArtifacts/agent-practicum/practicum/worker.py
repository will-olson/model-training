"""Train, evaluate and save a completion-only LoRA adapter in one process."""

import os, sys, time, shutil

if __package__:
    from .evaluation import *


def encode(tok, prompt):
    return tok.encode("### Task\n" + prompt + "\n### Answer\n", add_special_tokens=False)


def batches(rows, tok, maxlen=1024):
    examples = []
    if tok.eos_token_id is None:
        raise ValueError("Tokenizer needs an EOS")
    for row in rows:
        head = encode(tok, row["prompt"])
        tail = tok.encode(row["target"], add_special_tokens=False) + [tok.eos_token_id]
        if not head or len(head) + len(tail) > maxlen or len(tail) > 128:
            raise ValueError("Example exceeds context or answer limit")
        if row["split"] == "train":
            examples.append((head + tail, [-100] * len(head) + tail))
    return examples


def generate(model, tok, prompt, limit=128):
    import torch

    ids = encode(tok, prompt)
    if len(ids) > 1024:
        raise ValueError("Prompt too long")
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


def train(model, tok, rows, config, out):
    import torch, peft, transformers
    from peft import get_peft_model, LoraConfig

    model.requires_grad_(False)
    examples = batches(rows, tok)
    rng = random.Random(42)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)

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
            [dict(r, target=r["rejected"]) for r in rows if r["split"] == "train"], tok
        )
        examples = list(zip(examples, rejected))
    adapted = get_peft_model(
        model,
        LoraConfig(
            r=8,
            lora_alpha=16,
            lora_dropout=0 if method == "dpo" else 0.05,
            target_modules=["q_proj", "v_proj"],
            task_type="CAUSAL_LM",
        ),
    )
    opt = torch.optim.AdamW([p for p in adapted.parameters() if p.requires_grad], lr=0.0002)

    def logp(pair):
        ids, labels = pair
        x = torch.tensor([ids], device=model.device)
        y = torch.tensor([labels[1:]], device=model.device)
        logits = adapted(input_ids=x, use_cache=False).logits[:, :-1].float()
        return -torch.nn.functional.cross_entropy(
            logits.flatten(0, 1), y.flatten(), ignore_index=-100, reduction="sum"
        )

    losses = []
    for epoch in range(config["epochs"]):
        adapted.train()
        rng.shuffle(examples)
        for ids, labels in examples:
            opt.zero_grad(set_to_none=True)
            if method == "dpo":
                # Each example contains a chosen pair and a rejected pair.
                with torch.no_grad(), adapted.disable_adapter():
                    reference = logp(ids) - logp(labels)
                loss = -torch.nn.functional.logsigmoid(0.1 * (logp(ids) - logp(labels) - reference))
            else:
                x = torch.tensor([ids], device=model.device)
                y = torch.tensor([labels], device=model.device)
                loss = adapted(input_ids=x, labels=y, use_cache=False).loss
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(adapted.parameters(), 1.0)
            opt.step()
            losses.append(round(loss.item(), 5))
            if len(losses) % 8 == 0:
                print("step", len(losses), "loss", losses[-1], flush=True)
    result = paired(base, assess(adapted))
    result.update(
        config,
        loss=losses,
        versions=dict(
            torch=torch.__version__, peft=peft.__version__, transformers=transformers.__version__
        ),
        seed=42,
        train_rows=len(examples),
    )
    adapted.save_pretrained(str(out), safe_serialization=True, save_embedding_layers=False)
    (out / "report.json").write_text(json.dumps(result, indent=2))
    return result


def tiny():
    import torch
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import Qwen3Config, Qwen3ForCausalLM, PreTrainedTokenizerFast

    v = {"[UNK]": 0, "[EOS]": 1, "[PAD]": 2}
    for word in "Task Answer approve reject yes no alpha beta gamma delta".split():
        v[word] = len(v)
    raw = Tokenizer(models.WordLevel(v, unk_token="[UNK]"))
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


def smoke(path):
    import torch
    from peft import PeftModel

    torch.set_num_threads(1)
    torch.manual_seed(42)
    model, tok = tiny()
    rows = [
        dict(
            id=str(i),
            split="train" if i < 4 else "eval",
            prompt=s,
            target="yes" if "approve" in s else "no",
        )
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
        dict(metric="exact", model="random miniature Qwen3", epochs=4, limit=3),
        path,
    )
    torch.manual_seed(42)
    reloaded = PeftModel.from_pretrained(tiny()[0], str(path))
    if not any(p.abs().sum().item() > 0 for k, p in reloaded.named_parameters() if "lora_B" in k):
        raise RuntimeError("Adapter did not update")
    generate(reloaded, tok, "approve delta", 3)
    print(
        "CPU smoke passed. Adapter updated, saved, reloaded and generated.",
        len(report["loss"]),
        "updates",
    )


def base_model(config):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    opts = dict(revision=config["revision"], trust_remote_code=False)
    tok = AutoTokenizer.from_pretrained(config["model"], **opts)
    if config.get("method") == "qlora":
        from transformers import BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise ValueError("QLoRA comparison requires CUDA")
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


def remote():
    import torch
    from huggingface_hub import HfApi

    torch.manual_seed(42)
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("Need BF16 GPU")
    config = json.loads(os.environ["AP_CONFIG"])
    path = Path("/mnt/training/data.jsonl")
    if digest(path.read_bytes()) != config["data_sha256"]:
        raise ValueError("Training file changed")
    rows = load_rows(path, config["metric"])
    model, tok = base_model(config)
    out = Path("result")
    result = train(model, tok, rows, config, out)
    api = HfApi()
    if not api.repo_info(config["output"]).private:
        raise RuntimeError("Private destination required")
    api.upload_folder(
        repo_id=config["output"],
        folder_path=str(out),
        allow_patterns=["adapter_config.json", "adapter_model.safetensors", "report.json"],
    )
    print("Complete", result["n"], result["gain"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        smoke(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "compare":
        from peft import PeftModel

        folder = Path(sys.argv[2])
        config = json.loads((folder / "report.json").read_text())
        model, tok = base_model(config)
        prompt = sys.argv[3]
        print("Baseline:", generate(model, tok, prompt))
        print("Adapter:", generate(PeftModel.from_pretrained(model, str(folder)), tok, prompt))
    else:
        remote()
