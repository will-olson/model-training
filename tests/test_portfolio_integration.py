import json
from pathlib import Path

import pytest

from codex.scripts import portfolio_evaluation_manifest
from typer.testing import CliRunner

from model_training.cli.main import app
from model_training.eval.portfolio import prepare, score


ROOT = Path(__file__).resolve().parents[1]
STRIPE = ROOT / "recipes" / "stripe-invoices"


def test_stripe_locked_test_is_compatible_with_portfolio_evaluator():
    prepared = prepare(
        STRIPE / "stripe-v1-eval-manifest.json",
        STRIPE / "stripe-v1-locked.jsonl",
        STRIPE / "stripe-v1-training.jsonl",
        STRIPE / "stripe-v1-locked-groups.json",
        STRIPE / "stripe-v1-training-groups.json",
    )
    targets = {row["id"]: row["target"] for row in prepared["test"]}
    report = score(prepared, dict.fromkeys(targets, "{}"), targets)
    assert report["n"] == 200
    assert report["candidate"] == 1
    assert report["gain"] == 1
    assert report["groups"]
    assert report["stripe_diagnostics"]["candidate"] == {
        "json_object_rate": 1.0, "schema_valid_rate": 1.0, "action_accuracy": 1.0
    }
    assert "by_id" not in report
    assert "stripe-v1-locked" not in json.dumps(report)


def test_stripe_duplicate_keys_do_not_pass_strict_scoring():
    prepared = prepare(
        STRIPE / "stripe-v1-eval-manifest.json",
        STRIPE / "stripe-v1-locked.jsonl",
        STRIPE / "stripe-v1-training.jsonl",
        STRIPE / "stripe-v1-locked-groups.json",
        STRIPE / "stripe-v1-training-groups.json",
    )
    targets = {row["id"]: row["target"] for row in prepared["test"]}
    row_id = next(key for key, value in targets.items() if json.loads(value)["action"] == "none")
    candidate = dict(targets)
    candidate[row_id] = '{"action":"delete","action":"none"}'
    report = score(prepared, targets, candidate)
    assert report["worse"] == 1
    assert report["stripe_diagnostics"]["candidate"]["schema_valid_rate"] < 1


def test_frozen_evaluation_sidecars_are_reproducible(tmp_path, monkeypatch):
    for name in ("stripe-v1-subgroups.json", "stripe-v1-training.jsonl", "stripe-v1-locked.jsonl"):
        (tmp_path / name).write_bytes((STRIPE / name).read_bytes())
    monkeypatch.setattr(portfolio_evaluation_manifest, "DIRECTORY", tmp_path)
    portfolio_evaluation_manifest.build()
    for name in ("stripe-v1-eval-manifest.json", "stripe-v1-training-groups.json",
                 "stripe-v1-locked-groups.json"):
        assert (tmp_path / name).read_bytes() == (STRIPE / name).read_bytes()


def test_forged_family_labels_cannot_hide_repeated_stripe_request(tmp_path):
    names = ("stripe-v1-eval-manifest.json", "stripe-v1-training.jsonl", "stripe-v1-locked.jsonl",
             "stripe-v1-training-groups.json", "stripe-v1-locked-groups.json")
    for name in names:
        (tmp_path / name).write_bytes((STRIPE / name).read_bytes())
    train = [json.loads(line) for line in (tmp_path / names[1]).read_text().splitlines()]
    locked = [json.loads(line) for line in (tmp_path / names[2]).read_text().splitlines()]
    locked[0]["prompt"] = train[0]["prompt"].replace("in_", "in_different")
    (tmp_path / names[2]).write_text("".join(json.dumps(row) + "\n" for row in locked))
    from model_training.eval import digest
    manifest = json.loads((tmp_path / names[0]).read_text())
    manifest["test_sha256"] = digest((tmp_path / names[2]).read_bytes())
    (tmp_path / names[0]).write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="templates overlap"):
        prepare(*(tmp_path / names[i] for i in (0, 2, 1, 4, 3)))


def test_real_stripe_fixture_scores_through_cli(tmp_path):
    rows = [json.loads(line) for line in (STRIPE / "stripe-v1-locked.jsonl").read_text().splitlines()]
    candidate = tmp_path / "candidate.json"
    baseline = tmp_path / "baseline.json"
    candidate.write_text(json.dumps({row["id"]: row["target"] for row in rows}))
    baseline.write_text(json.dumps({row["id"]: "{}" for row in rows}))
    result = CliRunner().invoke(app, [
        "eval", "heldout-score",
        "--manifest", str(STRIPE / "stripe-v1-eval-manifest.json"),
        "--train", str(STRIPE / "stripe-v1-training.jsonl"),
        "--test", str(STRIPE / "stripe-v1-locked.jsonl"),
        "--train-groups", str(STRIPE / "stripe-v1-training-groups.json"),
        "--test-groups", str(STRIPE / "stripe-v1-locked-groups.json"),
        "--baseline", str(baseline), "--candidate", str(candidate),
    ])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["n"] == 200 and report["candidate"] == 1
    assert report["stripe_diagnostics"]["candidate"]["schema_valid_rate"] == 1
    assert "stripe-v1-locked" not in result.stdout
