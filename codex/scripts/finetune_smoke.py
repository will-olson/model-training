"""Negative control for v1.2. Run with the training Python, offline miniature weights."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from specialize_smoke import BUILD

from model_training.backends.workers.bundler import bundle_worker
from model_training.cli.finetune.catalog import task_for
from model_training.cli.finetune.verify import assess
from model_training.cli.specialize.replay import worker_session
from model_training.eval import task_locked, task_selection
from model_training.recipes import RecipeRegistry


def main(python):
    os.environ.update(HF_HUB_OFFLINE="1", OMP_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "training_worker.py").write_text(bundle_worker())
        subprocess.run([python, "-c", BUILD], cwd=tmp, check=True)
        adapter = root / "adapter"
        probe = root / "readiness"
        probe.mkdir()
        config = json.loads((adapter / "report.json").read_text())
        (probe / "report.json").write_text(json.dumps(dict(config, probe_only=True)))
        with worker_session(probe, worker_python=python) as send:
            assert send({})["device"] == "cpu"
        registry = RecipeRegistry()
        with worker_session(adapter, worker_python=python) as send:
            for key in ("sql", "clauses"):
                task = task_for(key)
                pack = registry.recipe_dir(task.recipe)
                rows = [
                    r
                    for r in task_locked._rows((pack / "pilot.jsonl").read_bytes())
                    if r["split"] == "eval"
                ]
                prompts = {"default": "", "explicit": "\n" + task.instruction}
                outputs = send(
                    {
                        "selection": {
                            k: {r["id"]: r["prompt"] + p for r in rows}
                            for k, p in prompts.items()
                        }
                    }
                )
                selection = task_selection.select(pack, task.pin, outputs["outputs"])
                prepared = task_locked.prepare(pack, task.pin)
                reply = send(
                    {
                        "base": {
                            r["id"]: r["prompt"] + prompts[selection["selected"]]
                            for r in prepared["rows"]
                        }
                    }
                )
                summary, _ = assess(prepared, reply["outputs"], selection)
                assert summary["n"] == 200 and summary["decision"] == "rejected"
                print(key, "unrelated adapter correctly rejected", flush=True)


if __name__ == "__main__":
    main(str(Path(sys.argv[1]).absolute()))
