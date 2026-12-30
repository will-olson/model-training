from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from model_training.eval import digest
from model_training.cli.main import app
from model_training.eval import portfolio, portfolio_code


def test_isolated_functional_comparison_is_paired_and_private(monkeypatch):
    rows = [
        {"id": "api-snippets-eval-000", "split": "eval"},
        {"id": "api-snippets-eval-001", "split": "eval"},
    ]
    prepared = {
        "test": rows,
        "manifest": {"metric": "python", "test_sha256": "a" * 64},
        "manifest_sha256": "b" * 64,
        "train": [],
        "test_groups": {
            rows[0]["id"]: {"family": "pagination", "groups": ["pagination"]},
            rows[1]["id"]: {"family": "guard", "groups": ["guard"]},
        },
    }
    calls = []

    def evaluate(code, spec, *, image):
        calls.append((code, spec.contract, image))
        return SimpleNamespace(passed=code == "pass")

    monkeypatch.setattr(portfolio_code, "evaluate_code", evaluate)
    baseline = {rows[0]["id"]: "fail", rows[1]["id"]: "pass"}
    candidate = {rows[0]["id"]: "pass", rows[1]["id"]: "fail"}
    result = portfolio_code.compare_predictions(prepared, baseline, candidate, image="trusted")
    assert (result["baseline"], result["candidate"], result["gain"]) == (0.5, 0.5, 0)
    assert result["better"] == result["worse"] == 1
    assert {g["group_sha256"] for g in result["groups"]} == {digest(b"pagination"), digest(b"guard")}
    assert "by_id" not in result
    assert calls == [
        ("fail", "portfolio_cursor_v1", "trusted"), ("pass", "portfolio_cursor_v1", "trusted"),
        ("pass", "portfolio_guard_v1", "trusted"), ("fail", "portfolio_guard_v1", "trusted"),
    ]
    with pytest.raises(ValueError, match="exactly"):
        portfolio_code.compare_predictions(prepared, {}, candidate, image="trusted")


def test_code_run_keeps_predictions_in_memory(monkeypatch):
    prepared = {"input": "verified"}
    predictions = {"baseline": {"id": "private baseline"}, "candidate": {"id": "private candidate"}}
    monkeypatch.setattr(portfolio, "prepare", lambda *args: prepared)
    monkeypatch.setattr(portfolio, "infer", lambda *args, **kwargs: (predictions, {"revision": "a" * 40}))
    calls = []

    def compare(data, before, after, *, image, metadata):
        calls.append((data, before, after, image, metadata))
        return {"n": 1, "candidate": 1}

    monkeypatch.setattr(portfolio_code, "compare_predictions", compare)
    result = CliRunner().invoke(app, [
        "eval", "heldout-code-run", "--manifest", "manifest.json", "--train", "train.jsonl",
        "--test", "test.jsonl", "--train-groups", "train-groups.json",
        "--test-groups", "test-groups.json", "--adapter", "adapter", "--image", "image",
    ])
    assert result.exit_code == 0, result.output
    assert "private baseline" not in result.output and "private candidate" not in result.output
    assert calls == [(prepared, predictions["baseline"], predictions["candidate"], "image", {"revision": "a" * 40})]
