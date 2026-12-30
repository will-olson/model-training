from types import SimpleNamespace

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
