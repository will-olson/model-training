"""Declarative YAML recipe loader and preset resolver."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from model_training.core.config import RECIPES_DIR
from model_training.core.models import JobPreset, RecipeSpec

RECIPE_ORDER = ["qwen", "nemotron", "llama", "liquid", "inkling"]


class RecipeRegistry:
    """Loads and serves declarative recipes from `recipes/<key>/recipe.yaml`."""

    def __init__(self, recipes_dir: Path | None = None) -> None:
        self.recipes_dir = (recipes_dir or RECIPES_DIR).resolve()
        self._cache: dict[str, RecipeSpec] = {}
        self.reload()

    def reload(self) -> None:
        cache = {}
        presets = set()
        if not self.recipes_dir.is_dir():
            return
        for manifest in sorted(self.recipes_dir.glob("*/recipe.yaml")):
            raw = yaml.safe_load(manifest.read_text(encoding="utf-8"))
            if raw.get("default_model"):
                raw.setdefault("repo", raw["default_model"])
            spec = RecipeSpec.model_validate(raw)
            if spec.key != manifest.parent.name or spec.key in cache:
                raise ValueError(f"Conflicting recipe key in {manifest}")
            for preset in spec.presets:
                if preset.id in presets:
                    raise ValueError(f"Duplicate preset {preset.id}")
                presets.add(preset.id)
            cache[spec.key] = spec
        self._cache = cache
        from model_training.catalog import profiles
        models = profiles(self)
        for spec in cache.values():
            for preset in spec.presets:
                if preset.model_id and preset.model_id not in models:
                    raise ValueError(f"Unknown preset model: {preset.model_id}")
            if spec.default_model:
                if spec.default_model not in models:
                    raise ValueError(f"Unknown task model: {spec.default_model}")
                profile = models[spec.default_model]
                spec.repo, spec.gated = profile.repo, profile.gated

    def list(self, trainable_only: bool = False) -> list[RecipeSpec]:
        ordered_keys = [k for k in RECIPE_ORDER if k in self._cache]
        extra_keys = sorted(k for k in self._cache if k not in RECIPE_ORDER)
        items = [self._cache[k] for k in ordered_keys + extra_keys]
        if trainable_only:
            return [r for r in items if r.mode == "trainable"]
        return items

    def get(self, key: str) -> RecipeSpec:
        if key not in self._cache:
            available = ", ".join(r.key for r in self.list())
            raise KeyError(f"Unknown recipe '{key}'. Available recipes: {available}")
        return self._cache[key]

    def get_preset(self, recipe_key: str, preset_id: str) -> JobPreset:
        spec = self.get(recipe_key)
        for preset in spec.presets:
            if preset.id == preset_id:
                return preset
        available = ", ".join(p.id for p in spec.presets) or "(none)"
        raise KeyError(f"Unknown preset '{preset_id}' for '{recipe_key}'. Available: {available}")

    def find_preset(self, preset_id: str) -> tuple[RecipeSpec, JobPreset]:
        for spec in self.list():
            for preset in spec.presets:
                if preset.id == preset_id:
                    return spec, preset
        raise KeyError(f"Unknown preset '{preset_id}'. Run `train recipes list` to inspect presets.")

    def recipe_dir(self, key: str) -> Path:
        self.get(key)
        return self.recipes_dir / key

    def dataset_path(self, key: str, method: str = "lora", explicit: str | Path | None = None) -> Path:
        if explicit:
            p = Path(explicit).expanduser()
            if not p.is_absolute():
                rel_recipe = self.recipes_dir / key / p
                if rel_recipe.exists():
                    return rel_recipe.resolve()
            return p.resolve()
        spec = self.get(key)
        filename = spec.preferences_dataset if (method == "dpo" and spec.preferences_dataset) else spec.default_dataset
        return (self.recipes_dir / key / filename).resolve()

    def oracle_path(self, key: str) -> Path:
        spec = self.get(key)
        return (self.recipes_dir / key / spec.oracle).resolve()

    def load_sample_rows(self, key: str, limit: int = 50) -> list[dict[str, Any]]:
        path = self.dataset_path(key)
        from itertools import islice

        from model_training.eval.validator import iter_rows
        return list(islice(iter_rows(path), max(0, limit)))


_DEFAULT_REGISTRY: RecipeRegistry | None = None


def get_registry() -> RecipeRegistry:
    global _DEFAULT_REGISTRY
    if _DEFAULT_REGISTRY is None:
        _DEFAULT_REGISTRY = RecipeRegistry()
    return _DEFAULT_REGISTRY
