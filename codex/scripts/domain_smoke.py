"""Exercise one real domain pair per preset against miniature architecture fixtures."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from model_training.backends.workers.bundler import bundle_worker
from model_training.catalog import resolve
from model_training.recipes import RecipeRegistry

ARCH = {
    "qwen": "qwen3",
    "qwen-small": "qwen3",
    "orchestrator": "qwen3",
    "liquid": "lfm2",
    "llama": "llama",
    "nemotron": "llama",
    "mistral": "mistral",
}

RUNNER = """
from worker import tiny, train, load_rows, configure_prompt
from transformers import AutoConfig, AutoModelForCausalLM
import json, torch
from pathlib import Path
torch.set_num_threads(1)
torch.manual_seed(42)
_, tok = tiny()
tok.chat_template = "{% for message in messages %}{{ message['role'] }}: {{ message['content'] }}{% endfor %}{% if add_generation_prompt %}assistant:{% endif %}{% if enable_thinking is defined and enable_thinking %}think{% endif %}"
for case in json.loads(Path('cases.json').read_text()):
    name, arch, dataset, settings = case
    configure_prompt(tok, settings)
    config = AutoConfig.for_model(arch, vocab_size=len(tok), hidden_size=32, intermediate_size=64,
        num_hidden_layers=2, num_attention_heads=2, num_key_value_heads=2, head_dim=16,
        eos_token_id=1, pad_token_id=2, layer_types=['conv','full_attention'] if arch=='lfm2' else None)
    model = AutoModelForCausalLM.from_config(config)
    rows = load_rows(dataset, settings['metric'])
    report = train(model, tok, [rows[0],rows[-1]], settings, name)
    assert len(report['loss']) == 1 and report['n'] == 1
    assert (Path(name) / 'adapter_model.safetensors').stat().st_size > 0
    print(name, arch, 'verified', flush=True)
"""


def main(python):
    registry = RecipeRegistry()
    cases = []
    for task in registry.list(trainable_only=True):
        for preset in task.presets:
            if not preset.model_id:
                continue
            profile, settings = resolve(registry, preset.model_id, preset.backend, preset.method)
            settings.update(epochs=1, metric=task.metric, method=preset.method, limit=3,
                            template=preset.template or settings["template"], model=profile.repo)
            cases.append([preset.id, ARCH[preset.model_id],
                          str(registry.dataset_path(task.key, preset.method, preset.dataset)), settings])
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "worker.py").write_text(bundle_worker())
        (Path(tmp) / "cases.json").write_text(json.dumps(cases))
        subprocess.run(
            [str(Path(python).absolute()), "-c", RUNNER],
            cwd=tmp,
            check=True,
            env=dict(os.environ, HF_HUB_OFFLINE="1", CUDA_VISIBLE_DEVICES=""),
        )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else sys.executable)
