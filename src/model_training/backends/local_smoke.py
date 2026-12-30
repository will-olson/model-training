"""Offline local CPU smoke test and local base-vs-adapter comparison runner."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from model_training.backends.workers.bundler import bundle_worker
from model_training.core.config import REPO_ROOT, TRAIN_REQUIREMENTS


def run_local_smoke(output_dir: str | Path) -> dict[str, Any]:
    """Run an offline miniature Qwen3 LoRA update/save/reload/generate check on CPU."""
    target = Path(output_dir).expanduser().resolve()
    if target.exists():
        raise FileExistsError(f"Smoke output path already exists: {target}. Pass a fresh folder.")

    script = bundle_worker(backend="peft", method="lora")
    with tempfile.TemporaryDirectory() as tmp_dir:
        worker_file = Path(tmp_dir) / "smoke_worker.py"
        worker_file.write_text(script, encoding="utf-8")
        proc = subprocess.run(
            [
                "uv",
                "run",
                "--no-project",
                "--python",
                "3.12",
                "--with-requirements",
                str(TRAIN_REQUIREMENTS),
                "python",
                str(worker_file),
                "smoke",
                str(target),
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
    if proc.returncode != 0:
        raise RuntimeError(f"Smoke test failed:\n{proc.stderr or proc.stdout}")

    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    return {"status": "passed", "output_dir": str(target), "stdout": proc.stdout.strip()}


def run_local_compare(adapter_dir: str | Path, prompt: str) -> dict[str, Any]:
    """Compare pinned base model vs. exported LoRA adapter locally on a single prompt."""
    folder = Path(adapter_dir).expanduser().resolve()
    report_file = folder / "report.json"
    if not report_file.is_file():
        raise FileNotFoundError(f"Missing report.json in adapter folder: {folder}")

    report = json.loads(report_file.read_text(encoding="utf-8"))
    method = report.get("method", "lora")
    extra = ["--with", "bitsandbytes==0.48.2"] if method == "qlora" else []
    script = bundle_worker(backend="peft", method=method)

    with tempfile.TemporaryDirectory() as tmp_dir:
        worker_file = Path(tmp_dir) / "compare_worker.py"
        worker_file.write_text(script, encoding="utf-8")
        proc = subprocess.run(
            [
                "uv",
                "run",
                *extra,
                "--no-project",
                "--python",
                "3.12",
                "--with-requirements",
                str(TRAIN_REQUIREMENTS),
                "python",
                str(worker_file),
                "compare",
                str(folder),
                prompt,
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
    if proc.returncode != 0:
        raise RuntimeError(f"Local comparison failed:\n{proc.stderr or proc.stdout}")

    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    return {"prompt": prompt, "raw_output": proc.stdout.strip()}
