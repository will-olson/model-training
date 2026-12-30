import tempfile, torch
from pathlib import Path
from practicum.worker import train, tiny
from practicum.evaluation import load_rows

torch.manual_seed(42)
torch.set_num_threads(1)
rows = load_rows("kits/llama/preferences.jsonl", "exact")
with tempfile.TemporaryDirectory() as d:
    model, tok = tiny()
    # Use words with distinct tokens in the miniature vocabulary.
    for i, r in enumerate(rows):
        r["target"] = "yes" if i % 2 else "no"
        r["rejected"] = "no" if i % 2 else "yes"
    result = train(
        model, tok, rows, dict(epochs=1, metric="exact", method="dpo", limit=2), Path(d) / "adapter"
    )
    assert len(result["loss"]) == 32 and len(set(result["loss"])) > 1
    print("DPO miniature passed")
