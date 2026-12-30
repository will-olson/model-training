"""Resolve independent model and task manifests into worker settings."""

from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ModelProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    repo: str = Field(pattern=r"^[\w.-]+/[\w.-]+$")
    gated: bool = False
    architecture: Literal["causal_lm", "vision_lm"] = "causal_lm"
    target_modules: list[str] = Field(default=["q_proj", "v_proj"], min_length=1)
    lora_r: int = Field(default=8, ge=1, le=256)
    lora_alpha: int = Field(default=16, ge=1)
    template: Literal["task", "chat"] = "task"
    methods: list[Literal["lora", "qlora", "dpo"]] = ["lora", "qlora", "dpo"]


class LoraOverride(BaseModel):
    """Explicit, model-specific targets; the worker validates the loaded model."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    r: int = Field(ge=1, le=256, strict=True)
    alpha: int = Field(ge=1, le=1024, strict=True)
    target_modules: list[str] = Field(min_length=1, max_length=64)

    @field_validator("target_modules")
    @classmethod
    def valid_targets(cls, targets):
        import re

        if len(set(targets)) != len(targets) or any(
            not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", target)
            or re.search(r"hf_[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}", target)
            for target in targets
        ):
            raise ValueError("Targets must be unique module names, not patterns, paths, or credentials")
        return targets


STRATEGIES = {
    "lora": {"objective": "sft", "adaptation": "lora", "quantization": "none"},
    "qlora": {"objective": "sft", "adaptation": "lora", "quantization": "nf4"},
    "dpo": {"objective": "dpo", "adaptation": "lora", "quantization": "none"},
}
BACKENDS = {"peft": ["lora", "qlora", "dpo"], "trl": ["lora", "dpo"]}


def profiles(registry):
    result = {
        r.key: ModelProfile(id=r.key, repo=r.repo, gated=r.gated)
        for r in registry.list(trainable_only=True)
        if not r.default_model
    }
    for path in sorted((registry.recipes_dir.parent / "catalog/models").glob("*.yaml")):
        profile = ModelProfile.model_validate(yaml.safe_load(path.read_text()))
        if profile.id in result or profile.id != path.stem:
            raise ValueError(f"Conflicting model ID in {path}")
        result[profile.id] = profile
    return result


def resolve(registry, model_id, backend, method):
    profile = profiles(registry).get(model_id)
    if not profile or method not in BACKENDS.get(backend, []) or method not in profile.methods:
        raise ValueError(f"Unsupported model/backend/method: {model_id}/{backend}/{method}")
    return profile, {
        **profile.model_dump(exclude={"id", "repo", "gated"}),
        **STRATEGIES[method],
        "model_id": model_id,
    }
