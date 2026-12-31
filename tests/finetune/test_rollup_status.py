from types import SimpleNamespace

import pytest

from model_training.cli.finetune import value


def test_rollup_classifies_active_and_canceled_runs_and_keeps_dataset_hash(monkeypatch):
    stages = ["RUNNING", "SCHEDULING", "FAILED", "TIMEOUT", "CANCELED", "COMPLETED"]
    records = [SimpleNamespace(run_id=str(i), model_repo="org/model", stage=stage,
                               estimated_max_compute_usd=1.0,
                               config={"manifest": {"data_sha256": "digest"}})
               for i, stage in enumerate(stages)]
    monkeypatch.setattr(value, "identify", lambda rec: (SimpleNamespace(key="support"), "quick"))
    monkeypatch.setattr(value, "ledger", lambda svc, rec: {})
    result = value.task_rollup(SimpleNamespace(list_runs=lambda **kw: records))
    assert result["attempts"] == 6
    assert result["completed"] == 1
    assert result["failed"] == 2
    assert result["canceled"] == 1
    assert result["missing_bills"] == 6
    assert result["investment_usd"] is None
    assert all(row["data_sha256"] == "digest" for row in result["runs"])
    assert result["investment_is_partial"]
    assert result["dataset_versions"][0]["attempts"] == 6


def test_itemized_investment_requires_a_real_bill():
    costs = {"data_cost": 2, "evaluation_cost": 3, "review_cost": 4, "serving_cost": 1}
    assert value.calculate(costs, None)["investment_usd"] is None
    assert value.calculate(dict(costs, billed=5, other_cost=1), None)["investment_usd"] == 16


def test_investment_context_and_overlapping_benefits(tmp_path, monkeypatch):
    records = [SimpleNamespace(run_id=str(i), model_repo="org/model", stage="COMPLETED",
                               estimated_max_compute_usd=1,
                               config={"manifest": {"data_sha256": "same"}})
               for i in range(2)]
    monkeypatch.setattr(value, "identify", lambda rec: (SimpleNamespace(key="support"), "quick"))
    monkeypatch.setattr(value, "directory", lambda svc, rec: tmp_path)
    with pytest.raises(ValueError, match="end must not precede"):
        value.ledger(None, records[0], period_start="2026-02-01", period_end="2026-01-01")
    monkeypatch.setattr(value, "ledger", lambda svc, rec: {"billed": 1, "realized": 5})
    result = value.task_rollup(SimpleNamespace(list_runs=lambda **kw: records))
    assert result["realized_usd"] is None
    assert result["reported_benefit_entries"] == 2
    assert not value.calculate({"billed": 1, "realized": 5}, None)["benefit_context_complete"]
