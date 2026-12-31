"""Local execution uses the same portable worker without creating Hub repos."""

import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from model_training.backends.workers.bundler import bundle_worker
from model_training.catalog import resolve
from model_training.core.models import RunRecord
from model_training.eval import canonical, digest, load_rows


def train_local(
    svc, recipe, model_id, revision, dataset, backend, method, epochs, python=None, seed=42, *,
    template_override=None,
):
    import re

    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Supply a pinned 40-character model revision")
    task = svc.registry.get(recipe)
    if task.mode != "trainable":
        raise ValueError("Text training requires a trainable task")
    profile, settings = resolve(svc.registry, model_id or task.default_model or recipe, backend, method)
    if template_override is not None:
        if template_override not in ("task", "chat"):
            raise ValueError("Unsupported prompt template")
        settings.update(template=template_override, template_override=template_override)
    elif any(
        preset.template is not None and preset.template != settings["template"]
        for preset in task.presets if preset.kind == "adapter"
    ):
        print(
            f"No preset selected for local training; using model template '{settings['template']}'. "
            "The local CLI cannot select a preset template.",
            file=sys.stderr,
        )
    dataset_file = svc.registry.dataset_path(recipe, method, dataset)
    rows = load_rows(dataset_file, task.metric, method=method)
    if profile.architecture != "vision_lm" and any("image" in row for row in rows):
        raise ValueError("Text-only worker cannot consume images")
    if profile.architecture == "vision_lm":
        settings["image_root"] = str(Path(dataset_file).resolve().parent)
    code = bundle_worker(backend=backend, method=method)
    data = ("\n".join(map(canonical, rows)) + "\n").encode()
    cfg = dict(
        **settings,
        recipe=recipe,
        limit=task.generation_limit,
        seed=seed,
        model=profile.repo,
        revision=revision,
        metric=task.metric,
        method=method,
        backend=backend,
        epochs=epochs,
        data_sha256=digest(data),
        worker_sha256=digest(code.encode()),
        provider="local",
    )
    now = int(time.time())
    record = RunRecord(
        run_id="local-" + secrets.token_hex(6),
        recipe=recipe,
        model_repo=profile.repo,
        backend=backend,
        method=method,
        metric=task.metric,
        flavor="local",
        stage="RUNNING",
        created_at=now,
        updated_at=now,
        config=cfg,
        timeout_minutes=0,
        admission_usd="0",
    )
    folder = svc.store.run_dir(record.run_id)
    svc.store.upsert(record)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            worker = Path(tmp) / "worker.py"
            worker.write_text(code)
            path = Path(tmp) / "data.jsonl"
            path.write_bytes(data)
            cmd = (
                [str(Path(python).absolute())] if python else ["uv", "run", "--no-project", "--python", "3.12"]
            )
            subprocess.run(
                [*cmd, str(worker), "local", str(path)],
                check=True,
                cwd=folder,
                env=dict(os.environ, AP_CONFIG=canonical(cfg)),
                stdout=sys.stderr,
            )
        result = folder / "result"
        report = json.loads((result / "report.json").read_text())
        if not report["loss"] or report["data_sha256"] != cfg["data_sha256"]:
            raise ValueError("Incomplete training report")
        for name in ("adapter_config.json", "adapter_model.safetensors"):
            if digest((result / name).read_bytes()) != report["artifacts"][name]:
                raise ValueError("Invalid artifact digest")
        record.stage = "COMPLETED"
        record.adapter_path = str(result)
        record.report_path = str(result / "report.json")
    except BaseException:
        record.stage = "FAILED"
        svc.store.upsert(record)
        raise
    return svc.store.upsert(record)
