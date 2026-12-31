"""Warm-start lecture-advisor from a compatible private LoRA adapter.

The source is always a LoRA adapter on a pinned base model, never a standalone
base. Resolution validates the base, adapter artifacts, and lineage before a
paid plan can be sealed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from model_training.eval import canonical, digest


def _load_source(svc, source: str):
    """Resolve a local run/export path or a Hub adapter repo into config + files.

    Returns (config, folder, record, adapter_revision). ``adapter_revision`` is
    the adapter repository commit, which is distinct from the base model
    revision stored inside report.json.
    """
    path = Path(source).expanduser()
    if path.is_dir():
        config_path = path / "report.json"
        if not config_path.is_file():
            raise ValueError("Local adapter export is missing report.json.")
        config = json.loads(config_path.read_text(encoding="utf-8"))
        return config, path, None, None
    record = svc.store.get(source)
    if record and record.adapter_path and Path(record.adapter_path).is_dir():
        folder = Path(record.adapter_path)
        config = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        return config, folder, record, record.config.get("adapter_revision")
    # Hub repo: fetch only the adapter config/report for validation.
    token, _ = svc.auth.resolve_token()
    if not token:
        raise PermissionError("Authenticate to read the source adapter.")
    api = svc.auth.get_api(token)
    try:
        info = api.repo_info(source, repo_type="model")
        if info.private is not True:
            raise ValueError("Source adapter repository must be private.")
        from huggingface_hub import hf_hub_download

        folder = Path(
            hf_hub_download(source, "adapter_config.json", revision=info.sha, token=token)
        ).parent
        for filename in ("adapter_model.safetensors", "report.json"):
            hf_hub_download(source, filename, revision=info.sha, token=token)
        adapter_revision = info.sha
    except Exception as exc:
        raise ValueError(f"Cannot read source adapter: {exc}") from None
    config = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    return config, folder, None, adapter_revision


def resolve_init_adapter(svc, plan, source: str):
    """Validate a warm-start source and attach lineage to the plan manifest."""
    if plan.manifest.get("settings", {}).get("architecture") == "vision_lm":
        raise ValueError(
            "Warm-start (init_adapter) is not supported for vision_lm models. "
            "Remove the warm-start adapter or choose a causal_lm model."
        )
    config, folder, record, adapter_revision = _load_source(svc, source)
    base = config.get("model") or config.get("manifest", {}).get("model_repo")
    revision = config.get("revision") or config.get("manifest", {}).get("revision")
    if base != plan.model_repo:
        raise ValueError(
            f"Adapter base {base} does not match plan model {plan.model_repo}."
        )
    if revision != plan.manifest.get("revision"):
        raise ValueError("Adapter base revision differs from the planned base revision.")
    settings = config.get("manifest", {}).get("settings", config)
    if settings.get("template") != plan.manifest.get("settings", {}).get("template"):
        raise ValueError("Adapter prompt template differs from the lecture-advisor plan.")
    for name in ("adapter_config.json", "adapter_model.safetensors"):
        if not (folder / name).is_file():
            raise ValueError(f"Source adapter is missing {name}.")
    adapter_sha = digest(
        b"".join((folder / name).read_bytes() for name in ("adapter_config.json", "adapter_model.safetensors"))
    )
    plan.manifest["init_adapter"] = {
        "repo": source if not Path(source).is_dir() else None,
        "run_id": record.run_id if record else None,
        "revision": adapter_revision or config.get("adapter_revision"),
        "sha256": adapter_sha,
        "base_model": base,
        "base_revision": revision,
        "lora_r": config.get("lora_r"),
        "lora_alpha": config.get("lora_alpha"),
        "target_modules": config.get("target_modules"),
        "local_path": str(folder) if Path(source).is_dir() else None,
    }
    plan.manifest["init_adapter_sha256"] = adapter_sha
    plan.plan_id = digest(canonical(plan.manifest).encode())
    return plan