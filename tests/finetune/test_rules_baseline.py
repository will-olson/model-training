import json
from model_training.cli.finetune.baselines import reconcile_rules


def test_missing_values_take_precedence_and_use_reference_field_names():
    record = {"invoice": {"id": "A", "amount": None, "currency": "USD"},
              "payment": {"invoice_id": "B", "amount": 100, "currency": "USD"}}
    row = {"split": "eval", "prompt": "Record: " + json.dumps(record),
           "target": json.dumps({"decision": "insufficient", "fields": ["amount"]})}
    assert reconcile_rules([row])["correct"] == 1
    record["invoice"]["amount"] = 100
    row["prompt"] = "Record: " + json.dumps(record)
    row["target"] = json.dumps({"decision": "mismatch", "fields": ["invoice_id"]})
    assert reconcile_rules([row])["correct"] == 1


def test_reconcile_legacy_prompt_remains_bound_to_original_contract(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from model_training.cli.finetune import verify
    from model_training.cli.finetune.catalog import task_for

    task = task_for("reconcile")
    manifest = {"data_sha256": "data", "model_repo": "org/model", "revision": "rev",
                "worker_sha256": "worker", "settings": {"seed": 42, "limit": 64, "template": "chat"}}
    monkeypatch.setattr(verify, "for_task", lambda task: SimpleNamespace(contract_extras=lambda task: {}))
    monkeypatch.setattr(verify, "identify", lambda record: (task, "pilot"))
    monkeypatch.setattr(verify, "directory", lambda svc, record: tmp_path)
    monkeypatch.setattr(verify, "fingerprint", lambda manifest: "plan")
    monkeypatch.setattr(verify, "read", lambda path: json.loads(path.read_text()))
    plans = tmp_path / "finetune-plans"
    plans.mkdir()
    frozen = verify.contract(task, manifest, "plan")
    assert "decision (match" in frozen["prompts"]["explicit"]
    frozen["prompts"]["explicit"] = "\nExtract invoice references, amounts in minor units, currency and evidence spans. Ambiguity requires review."
    (plans / "plan.json").write_text(json.dumps(frozen))
    svc = SimpleNamespace(store=SimpleNamespace(runs_dir=tmp_path))
    record = SimpleNamespace(config={"plan_id": "plan", "manifest": manifest})
    assert verify.bound(svc, record)[2] == frozen
    frozen["seed"] = 9
    (plans / "plan.json").write_text(json.dumps(frozen))
    import pytest
    with pytest.raises(ValueError, match="contract changed"):
        verify.bound(svc, record)


def test_retrieval_evidence_is_returned_only_for_the_audited_hash():
    from model_training.cli.finetune.baselines import known_selection_retrieval

    audited = "26bc0fcbb38391b356bc94e418b75ef526f4ee0e6be43d396a61def32ab00a0e"
    report = known_selection_retrieval(audited)
    assert report["correct"] == report["n"] == 160
    assert report["train"] == 1200
    report["correct"] = 0
    assert known_selection_retrieval(audited)["correct"] == 160
    assert known_selection_retrieval("0" * 64) is None


def test_known_support_selection_evidence_records_repeated_ticket_texts():
    from model_training.cli.finetune.baselines import known_selection_retrieval

    report = known_selection_retrieval("26bc0fcbb38391b356bc94e418b75ef526f4ee0e6be43d396a61def32ab00a0e")
    assert report["unique_ticket_texts"] == 16
    assert report["selection_ticket_overlap"] == 160
