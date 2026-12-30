"""Check real cached tokenizer/config files without loading weights. Run in the training environment."""

import json
from pathlib import Path
import sys

import yaml

from model_training.backends.workers.prompts import configure_prompt, encode_prompt


def check_rows(tok, rows, limit):
    """Apply the same prompt and answer token limits as the training worker."""
    longest = answer = 0
    for row in rows:
        n = len(encode_prompt(tok, row["prompt"]))
        m = len(tok.encode(row["target"], add_special_tokens=False)) + 1
        if not n or n + m > 1024 or m > min(256, limit):
            raise ValueError(f"Dataset row exceeds context or generation limit (prompt={n}, answer={m})")
        longest = max(longest, n + m)
        answer = max(answer, m)
    if not rows:
        raise ValueError("Dataset is empty")
    return longest, answer


def check(model_id, folder):
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    config = AutoConfig.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config, trust_remote_code=False)
    targets = {
        name.split(".")[-1] for name, layer in model.named_modules() if isinstance(layer, torch.nn.Linear)
    }
    profile_path = Path("catalog/models") / f"{model_id}.yaml"
    profile = yaml.safe_load(profile_path.read_text()) if profile_path.exists() else {}
    if "repo" not in profile:
        model_recipe = Path("recipes") / model_id / "recipe.yaml"
        if model_recipe.is_file():
            profile["repo"] = yaml.safe_load(model_recipe.read_text()).get("repo", "")
    required = set(profile.get("target_modules", ["q_proj", "v_proj"]))
    if not required <= targets or tok.eos_token_id is None:
        raise ValueError(f"{model_id}: missing LoRA target or EOS token")
    for path in sorted(Path("recipes").glob("*/recipe.yaml")):
        spec = yaml.safe_load(path.read_text())
        for preset in spec["presets"]:
            if preset.get("model_id") != model_id:
                continue
            configure_prompt(tok, {
                "model": profile.get("repo", ""),
                "template": preset.get("template") or profile.get("template", "task"),
            })
            dataset = Path(preset.get("dataset") or spec.get("default_dataset", "data.jsonl"))
            if not dataset.is_absolute():
                candidate = path.parent / dataset
                dataset = candidate if candidate.is_file() else dataset
            sources = {dataset, *path.parent.rglob("*locked*.jsonl")}
            for source in sorted(sources):
                rows = [json.loads(line) for line in source.read_text().splitlines() if line.strip()]
                longest, answer = check_rows(tok, rows, spec.get("generation_limit", 128))
                print(preset["id"], str(source), len(rows), longest, answer, flush=True)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        check(*arg.split("=", 1))
