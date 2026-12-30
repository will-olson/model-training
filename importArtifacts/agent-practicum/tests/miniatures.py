import transformers as t, torch
from practicum.worker import tiny, train
from practicum.evaluation import load_rows
from pathlib import Path
import json, tempfile

torch.set_num_threads(1)
for k in ["qwen", "nemotron", "llama", "liquid"]:
    torch.manual_seed(42)
    model, tok = tiny()
    if k in ("nemotron", "llama"):
        model = t.LlamaForCausalLM(
            t.LlamaConfig(
                vocab_size=len(tok),
                hidden_size=32,
                intermediate_size=64,
                num_hidden_layers=1,
                num_attention_heads=2,
                num_key_value_heads=2,
                eos_token_id=1,
                pad_token_id=2,
            )
        )
    if k == "liquid":
        model = t.Lfm2ForCausalLM(
            t.Lfm2Config(
                vocab_size=len(tok),
                hidden_size=32,
                intermediate_size=64,
                num_hidden_layers=2,
                num_attention_heads=2,
                num_key_value_heads=2,
                eos_token_id=1,
                pad_token_id=2,
                layer_types=["conv", "full_attention"],
            )
        )
    metric = json.loads((Path("kits") / k / "profile.json").read_text())["metric"]
    rows = load_rows(Path("kits") / k / "data.jsonl", metric)
    with tempfile.TemporaryDirectory() as d:
        result = train(
            model, tok, rows, dict(epochs=1, metric=metric, limit=2), Path(d) / "adapter"
        )
        print(k, len(result["loss"]), result["n"])
