"""Run the full local replay protocol on miniature random weights with the Hub offline."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from model_training.backends.workers.bundler import bundle_worker
from model_training.cli.specialize.challenge import suite
from model_training.cli.specialize.replay import challenge_report, session

BUILD = """
from training_worker import tiny, smoke, base_model
import json, torch
from pathlib import Path
from peft import PeftModel

torch.manual_seed(42)
model, tok = tiny()
model.save_pretrained("base")
tok.save_pretrained("base")
smoke("adapter")
p = Path("adapter/report.json")
config = json.loads(p.read_text())
config.update(model=str(Path("base").resolve()), revision="local")
p.write_text(json.dumps(config))
base, tok = base_model(config)
inputs = tok("approve delta", return_tensors="pt").input_ids
with torch.inference_mode():
    original = base.eval()(inputs).logits
    tuned = PeftModel.from_pretrained(base, "adapter").eval()
    with tuned.disable_adapter():
        torch.testing.assert_close(tuned(inputs).logits, original)
    assert not torch.equal(tuned(inputs).logits, original)
"""


def main(python):
    os.environ.update(HF_HUB_OFFLINE="1", OMP_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "adapter"
        (Path(tmp) / "training_worker.py").write_text(bundle_worker())
        subprocess.run([python, "-c", BUILD], cwd=tmp, check=True)
        rows = suite()
        with session(folder, worker_python=python) as infer:
            request = {"one": "approve delta"}
            initial = infer(request)
            response = infer({r["id"]: r["prompt"] for r in rows}, control=True)
            assert infer(request)["outputs"] == initial["outputs"]
        report, path = challenge_report(folder, rows, response)
        assert path.exists() and report["paired"]["n"] == 24
        print("Local adapter switching, repeated replay and router challenge passed.")


if __name__ == "__main__":
    main(str(Path(sys.argv[1]).absolute()))
