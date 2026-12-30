"""Tests for declarative recipes, evaluation graders, dataset validation, and worker bundling."""

from __future__ import annotations

import json
import pytest

from model_training.backends.workers.bundler import bundle_worker
from model_training.eval import evaluate, load_rows, normalize, paired, validate_rows
from model_training.recipes import RecipeRegistry


def test_recipe_catalog_and_oracles():
    reg = RecipeRegistry()
    recipes = reg.list()
    assert len(recipes) >= 13
    trainable = reg.list(trainable_only=True)
    assert len(trainable) >= 4
    for spec in recipes:
        rows = load_rows(reg.dataset_path(spec.key), spec.metric)
        oracle = json.loads(reg.oracle_path(spec.key).read_text(encoding="utf-8"))
        flags = evaluate(rows, oracle, spec.metric)
        assert all(flags.values())
        assert set(flags) == set(oracle)
        for row in rows:
            if "image" in row:
                assert (reg.recipe_dir(spec.key) / row["image"]).is_file()
        if spec.mode == "trainable":
            assert len(spec.presets) >= 2
        if spec.preferences_dataset:
            pref_rows = load_rows(reg.dataset_path(spec.key, method="dpo"), spec.metric, method="dpo")
            assert len(pref_rows) > 0


def test_validator_catches_duplicates_secrets_and_bad_dpo():
    reg = RecipeRegistry()
    rows = load_rows(reg.dataset_path("nemotron"), "crm")

    dup = [dict(r) for r in rows]
    dup[-1]["prompt"] = dup[0]["prompt"].upper()
    with pytest.raises(ValueError, match="Duplicate"):
        validate_rows(dup, "crm")

    sec = [dict(r) for r in rows]
    sec[0]["prompt"] = "leak hf_" + "a" * 30
    with pytest.raises(ValueError, match="secret"):
        validate_rows(sec, "crm")

    with pytest.raises(ValueError, match="DPO requires"):
        validate_rows(rows, "crm", method="dpo")

    identical = [dict(r, rejected=r["target"]) if r["split"] == "train" else dict(r) for r in rows]
    with pytest.raises(ValueError, match="Identical preference"):
        validate_rows(identical, "crm", method="dpo")


def test_graders_and_paired_bootstrap():
    assert normalize("x+1", "python") == normalize("x + 1", "python")
    assert normalize('{"b":1,"a":2}', "json") == normalize('{"a": 2, "b": 1}', "json")
    assert normalize("  hello   world ", "exact") == "hello world"

    reg = RecipeRegistry()
    rows = load_rows(reg.dataset_path("nemotron"), "crm")
    assert sum(evaluate(rows, {}, "crm").values()) == 0

    eval_row = next(r for r in rows if r["split"] == "eval")
    wrong = json.loads(eval_row["target"])
    wrong["account"] = "WRONG"
    assert evaluate(rows, {eval_row["id"]: json.dumps(wrong)}, "crm")[eval_row["id"]] == 0

    report = paired({"a": 0, "b": 1, "c": 0}, {"a": 1, "b": 0, "c": 0})
    assert (report["better"], report["worse"], report["tied"]) == (1, 1, 1)
    with pytest.raises(ValueError):
        paired({"a": 0}, {"b": 1})


@pytest.mark.parametrize(
    ("backend", "method", "trackio"),
    [
        ("peft", "lora", False),
        ("peft", "dpo", False),
        ("peft", "qlora", False),
        ("trl", "lora", False),
        ("trl", "dpo", True),
    ],
)
def test_worker_bundler_compiles_cleanly(backend: str, method: str, trackio: bool):
    script = bundle_worker(backend=backend, method=method, trackio=trackio)
    assert "# /// script" in script
    assert "def validate_rows(" in script
    assert "def paired(" in script
    if method == "qlora":
        assert "bitsandbytes==0.48.2" in script
    if backend == "trl":
        assert "SFTTrainer" in script
    if trackio:
        assert "trackio" in script
    compile(script, f"{backend}_{method}", "exec")
