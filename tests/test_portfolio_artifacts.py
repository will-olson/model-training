from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from model_training.experiments import Experiment, Gate, sweep
from tests.conftest import build_test_service


ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO = ROOT / "codex" / "artifacts" / "job-portfolio"


@pytest.mark.parametrize(
    "task",
    ["stripe-invoices", "reconciliation", "contract-renewal", "api-snippets"],
)
def test_portfolio_sweeps_are_valid_offline_previews(task, tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    service, api = build_test_service(tmp_path)
    directory = PORTFOLIO / task
    spec = Experiment.model_validate(yaml.safe_load((directory / "sweep.yaml").read_text()))
    assert spec.recipe_key == task
    assert (directory / "README.md").is_file()
    result = sweep(service, spec)
    assert result["live"] is False
    assert result["within_budget"] is True
    assert len(result["plans"]) == len(spec.candidates)
    assert not api.submitted_jobs


def test_stripe_pilot_sweep_uses_selection_not_locked_test(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    service, api = build_test_service(tmp_path)
    path = PORTFOLIO / "stripe-invoices" / "pilot-sweep.yaml"
    spec = Experiment.model_validate(yaml.safe_load(path.read_text()))
    result = sweep(service, spec)
    assert result["within_budget"] is True
    assert not result["live"]
    assert all(plan["train_rows"] == 1200 and plan["eval_rows"] == 160 for plan in result["plans"])
    assert not api.submitted_jobs


def test_sweep_gate_cannot_accept_row_only_report():
    gate = Gate()
    assert gate.assess(SimpleNamespace(n=100, candidate=1, gain=1, worse=0)) == "inconclusive"
    assert gate.assess(SimpleNamespace(n=100, candidate=.5, gain=0, worse=0)) == "rejected"
