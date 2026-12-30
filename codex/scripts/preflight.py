"""Check real cached tokenizer/config files without loading weights. Run in the training environment."""

import json
from pathlib import Path
import sys

import torch
import yaml
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer


def check(model_id, folder):
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    config = AutoConfig.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config, trust_remote_code=False)
    targets = {
        name.split(".")[-1] for name, layer in model.named_modules() if isinstance(layer, torch.nn.Linear)
    }
    assert {"q_proj", "v_proj"} <= targets and tok.eos_token_id is not None
    for path in sorted(Path("recipes").glob("*/recipe.yaml")):
        spec = yaml.safe_load(path.read_text())
        for preset in spec["presets"]:
            if preset.get("model_id") != model_id:
                continue
            lengths = []
            for line in (path.parent / "data.jsonl").read_text().splitlines():
                row = json.loads(line)
                prompt = "### Task\n" + row["prompt"] + "\n### Answer\n"
                n = len(tok.encode(prompt, add_special_tokens=False))
                m = len(tok.encode(row["target"], add_special_tokens=False)) + 1
                lengths.append((n + m, m))
                assert n + m <= 1024 and m <= spec["generation_limit"], (preset["id"], n, m)
            print(
                preset["id"], len(lengths), max(x for x, y in lengths), max(y for x, y in lengths), flush=True
            )


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        check(*arg.split("=", 1))
