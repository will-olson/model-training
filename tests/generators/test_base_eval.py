import json
from pathlib import Path

from generators.base_eval import main, score_rows


def _write_challenge(path: Path) -> None:
    rows = [
        {"id": "a", "split": "eval", "prompt": "p1", "target": '{"queue":"billing-ops","sla_hours":12}'},
        {"id": "b", "split": "eval", "prompt": "p2", "target": '{"queue":"identity-ops","sla_hours":6}'},
    ]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_dry_run_scores_challenge_only(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    _write_challenge(ds)
    code = main([
        "--task", "support-escalation",
        "--dataset", str(ds),
        "--model", "meta-llama/Llama-3.2-3B-Instruct",
        "--dry-run",
        "--json",
    ])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["metric"] == "json"
    assert out["n"] == 2
    assert out["score"] == 1.0
    assert out["splits"] == ["eval"]
    assert out["inference_ran"] is False


def test_key_order_does_not_fail_json_metric() -> None:
    rows = [{"id": "a", "target": '{"b": 2, "a": 1}'}]
    result = score_rows(rows, {"a": '{"a": 1, "b": 2}'})
    assert result["score"] == 1.0


def test_missing_predictions_fail(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    _write_challenge(ds)
    preds = tmp_path / "preds.json"
    preds.write_text(json.dumps({"a": '{"queue":"billing-ops","sla_hours":12}'}), encoding="utf-8")
    code = main([
        "--task", "support-escalation",
        "--dataset", str(ds),
        "--model", "meta-llama/Llama-3.2-3B-Instruct",
        "--predictions", str(preds),
        "--json",
    ])
    assert code == 1
    out = json.loads(capsys.readouterr().out)
    assert out["missing_predictions"] == 1
    assert out["passed"] == 1


def test_true_is_not_one() -> None:
    rows = [{"id": "a", "target": '{"needs_human": true}'}]
    result = score_rows(rows, {"a": '{"needs_human": 1}'})
    assert result["score"] == 0.0


def test_duplicate_rows_and_unknown_ids_fail():
    import pytest

    rows = [{"id": "a", "target": "{}"}, {"id": "a", "target": "{}"}]
    with pytest.raises(ValueError, match="Duplicate dataset IDs"):
        score_rows(rows, {"a": "{}"})
    with pytest.raises(ValueError, match="unknown IDs"):
        score_rows(rows[:1], {"a": "{}", "b": "{}"})


def test_duplicate_prediction_keys_and_unknown_ids_fail(tmp_path, capsys):
    ds = tmp_path / "challenge.jsonl"
    _write_challenge(ds)
    preds = tmp_path / "predictions.json"
    args = ["--task", "support-escalation", "--dataset", str(ds), "--model", "unverified", "--predictions", str(preds), "--json"]
    preds.write_text('{"a":"x","a":"y"}')
    assert main(args) == 2
    assert "Duplicate JSON keys" in json.loads(capsys.readouterr().out)["error"]
    preds.write_text('{"unknown":"x"}')
    assert main(args) == 2
    assert "unknown IDs" in json.loads(capsys.readouterr().out)["error"]
