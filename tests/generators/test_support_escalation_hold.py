import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "out/text/support_escalation/quick_matched.jsonl"


def test_support_escalation_manifest_and_planner_hold():
    from generators.jobs_plan import hold_reason

    manifest = json.loads((DATASET.parent / "manifest.json").read_text())
    assert manifest["eligibility"] == "HOLD"
    assert manifest["hold"] == "HOLD"
    assert "PHRASEBANK-P1" in manifest["hold_reason"]
    assert hold_reason(DATASET)


@pytest.mark.parametrize("bar", ["strict", "relaxed"])
def test_support_escalation_fails_gate(bar):
    from generators.gold_gate import evaluate_family
    from generators.spec_lint import lint_all

    row = evaluate_family("support_escalation", lint_all(sync=False), bar=bar)
    assert row["passed"] is False
    assert "manifest_hold(HOLD)" in row["reasons"]
    if bar == "strict":
        assert any(r.startswith("phrasebank_p1(") for r in row["reasons"])


@pytest.mark.parametrize("action", ["plan", "run"])
def test_support_escalation_cli_refuses(action):
    if not DATASET.exists():
        pytest.skip("generated dataset is not present")
    from typer.testing import CliRunner
    from model_training.cli.main import app

    result = CliRunner().invoke(app, [
        "jobs", action, "--preset", "llama-support-escalation-quick",
        "--dataset", str(DATASET), "--json",
    ])
    assert result.exit_code != 0
    assert "HOLD" in result.stdout + result.stderr
