import pytest
from model_training.catalog import profiles, resolve
from model_training.recipes import RecipeRegistry
from model_training.core.config import RECIPES_DIR


def test_unvalidated_scout_profiles_are_discoverable_but_not_trainable():
    registry = RecipeRegistry(RECIPES_DIR)
    for model in ("qwen3-4b", "qwen3-8b", "qwen3-14b", "qwen25-coder-7b"):
        assert profiles(registry)[model].methods == []
        with pytest.raises(ValueError, match="Unsupported"):
            resolve(registry, model, "peft", "lora")
