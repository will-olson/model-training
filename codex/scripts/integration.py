"""Exercise the exact workers with miniature random weights, no Hub requests."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from model_training.backends.workers.bundler import bundle_worker


def main(python):
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        env = dict(os.environ, HF_HUB_OFFLINE="1", OMP_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="")
        worker = root / "worker.py"
        worker.write_text(bundle_worker())
        subprocess.run([python, worker, "smoke", root / "smoke"], env=env, check=True)
        subprocess.run(
            [
                python,
                "-c",
                "from worker import tiny; m,t=tiny(); m.save_pretrained('base'); t.save_pretrained('base')",
            ],
            env=env,
            cwd=root,
            check=True,
        )
        data = root / "data.jsonl"
        data.write_text(
            "".join(
                json.dumps(
                    dict(
                        id=str(i),
                        prompt="approve " + word,
                        target="yes",
                        rejected="no",
                        split="train" if i < 2 else "eval",
                    )
                )
                + "\n"
                for i, word in enumerate(["alpha", "beta", "gamma"])
            )
        )
        for backend in ("trl", "peft"):
            for method in ("lora", "dpo"):
                work = root / (backend + method)
                work.mkdir()
                worker.write_text(bundle_worker(backend=backend, method=method))
                env["AP_CONFIG"] = json.dumps(
                    dict(
                        model=str(root / "base"),
                        revision="local",
                        metric="exact",
                        method=method,
                        limit=3,
                        epochs=1,
                        grad_accum=1,
                        data_sha256=hashlib.sha256(data.read_bytes()).hexdigest(),
                    )
                )
                subprocess.run([python, worker, "local", data], env=env, cwd=work, check=True)
                report = json.loads((work / "result/report.json").read_text())
                assert report["loss"] and report["n"] == 1
                for name, checksum in report["artifacts"].items():
                    assert hashlib.sha256((work / "result" / name).read_bytes()).hexdigest() == checksum
                print(backend, method, "verified", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
