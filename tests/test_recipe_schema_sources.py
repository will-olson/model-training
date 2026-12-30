import json
from pathlib import Path

import jsonschema
import pytest
import yaml
from pydantic import ValidationError

from model_training.core.models import RecipeSpec


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["qwen", "api-request"])
def test_manifest_and_model_match_recipe_schema(name):
    raw = yaml.safe_load((ROOT / "recipes" / name / "recipe.yaml").read_text())
    schema = json.loads((ROOT / "schemas" / "recipe.schema.json").read_text())
    jsonschema.validate(raw, schema)
    RecipeSpec.model_validate(raw)


@pytest.mark.parametrize("source,valid", [
    ({"repo": "example/model"}, True),
    ({"default_model": "qwen"}, True),
    ({}, False),
    ({"repo": ""}, False),
    ({"repo": "  "}, False),
    ({"default_model": None}, False),
    ({"default_model": "  "}, False),
    ({"default_model": "Bad Model"}, False),
    ({"repo": "example/model", "default_model": "qwen"}, True),
])
def test_recipe_requires_repo_or_default_model(source, valid):
    data = {"key": "sample", "name": "Sample", "logo": "task.svg", "domain": "test",
            "metric": "json", "task": "test", "goal": "test", "note": "test", **source}
    schema = json.loads((ROOT / "schemas" / "recipe.schema.json").read_text())
    if valid:
        jsonschema.validate(data, schema)
        RecipeSpec.model_validate(data)
    else:
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(data, schema)
        with pytest.raises(ValidationError):
            RecipeSpec.model_validate(data)
