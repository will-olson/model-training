"""Reproduce the CPU pilot from a local snapshot of Qwen/Qwen3-0.6B."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

from model_training.backends.workers.bundler import bundle_worker
from model_training.eval import canonical, digest, load_rows

REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
WEIGHTS = "f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    sha = hashlib.sha256()
    with (args.snapshot / "model.safetensors").open("rb") as reader:
        for part in iter(lambda: reader.read(1024 * 1024), b""):
            sha.update(part)
    if sha.hexdigest() != WEIGHTS:
        raise ValueError("Expected Qwen3-0.6B weights at " + REVISION)
    args.output.mkdir(parents=True, exist_ok=False)
    rows = load_rows("recipes/intent/data.jsonl", "exact")
    data = ("\n".join(map(canonical, rows)) + "\n").encode()
    worker = bundle_worker().encode()
    (args.output / "input.jsonl").write_bytes(data)
    (args.output / "worker.py").write_bytes(worker)
    config = dict(
        model=str(args.snapshot.resolve()),
        revision=REVISION,
        metric="exact",
        method="lora",
        epochs=2,
        limit=6,
        recipe="intent",
        seed=args.seed,
        data_sha256=digest(data),
        worker_sha256=digest(worker),
    )
    env = dict(
        os.environ,
        AP_CONFIG=canonical(config),
        HF_HUB_OFFLINE="1",
        CUDA_VISIBLE_DEVICES="",
        OMP_NUM_THREADS="2",
    )
    subprocess.run(
        [str(Path(args.python).absolute()), "worker.py", "local", "input.jsonl"],
        cwd=args.output,
        env=env,
        check=True,
    )


if __name__ == "__main__":
    main()
