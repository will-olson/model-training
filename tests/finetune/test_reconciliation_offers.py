import json

from model_training.cli.finetune.catalog import describe, identify, task_for
from model_training.cli.finetune.safety import apply
from tests.conftest import build_test_service


def test_structured_and_evidence_are_separate_selectable_task_contracts(tmp_path):
    svc, _ = build_test_service(tmp_path)
    structured = describe(svc, task_for("reconcile"))
    evidence = describe(svc, task_for("reconcile-evidence"))
    assert structured["preset"] == "mistral-reconciliation-quick"
    assert evidence["preset"] == "mistral-reconciliation-messy-quick"
    assert structured["data_sha256"] != evidence["data_sha256"]
    assert "disposition" in evidence["example"]["target"]
    assert identify(type("Record", (), {"preset_id": evidence["preset"]})())[0].key == "reconcile-evidence"


def test_evidence_pack_blocks_false_match():
    row = {"id": "a", "target": json.dumps({"disposition": "review"})}
    output = {"adapter": {"a": json.dumps({"disposition": "match"})}}
    result = apply(task_for("reconcile-evidence"), [row], output, {"decision": "passed"})
    assert result["decision"] == "rejected"
    assert result["reconcile_safety"]["false_matches"] == 1


def test_critical_support_json_key_order_does_not_create_false_miss():
    target = {"queue": "security", "escalation": "security", "reason_code": "takeover"}
    row = {"id": "a", "target": json.dumps(target, separators=(",", ":"))}
    predicted = json.dumps({"reason_code": "takeover", "escalation": "security", "queue": "security"}, indent=2)
    result = apply(task_for("support"), [row], {"adapter": {"a": predicted}}, {"decision": "passed"})
    assert result["support_safety"]["critical_missed"] == 0
    assert result["decision"] == "passed"


def test_evidence_pack_handles_non_object_prediction():
    row = {"id": "a", "target": json.dumps({"disposition": "review"})}
    result = apply(task_for("reconcile-evidence"), [row], {"adapter": {"a": "[]"}}, {"decision": "inconclusive"})
    assert result["decision"] == "inconclusive"
    assert result["reconcile_safety"]["false_matches"] == 0


def test_support_handles_invalid_labels_and_counts_critical_escalation_separately():
    target = {"queue": "security", "escalation": "security"}
    row = {"id": "a", "target": json.dumps(target)}
    outputs = {"adapter": {"a": json.dumps({"queue": [], "escalation": "security"})}}
    result = apply(task_for("support"), [row], outputs, {"decision": "inconclusive"})
    metrics = result["support_safety"]
    assert metrics["critical_missed"] == 0
    assert metrics["joint_correct"] == 0
    assert metrics["field_macro_f1"]["escalation"] == 1


def test_reconciliation_counts_actual_reviews_and_baseline():
    row = {"id": "a", "target": json.dumps({"disposition": "review"})}
    outputs = {"base": {"a": "{}"}, "adapter": {"a": row["target"]}}
    result = apply(task_for("reconcile-evidence"), [row], outputs, {"decision": "passed"})
    assert result["reconcile_safety"]["review_referrals"] == 1
    assert result["reconcile_safety"]["baseline_correct"] == 0


def test_pilot_quote_rejects_unverifiable_portfolio_before_auth(tmp_path, monkeypatch):
    import pytest
    from model_training.cli.finetune import launch

    svc, _ = build_test_service(tmp_path)
    def reject(*args):
        raise ValueError("damaged frozen evaluation pack")
    monkeypatch.setattr(launch, "frozen", reject)
    monkeypatch.setattr(launch, "access", lambda *args: (_ for _ in ()).throw(AssertionError("accessed provider")))
    with pytest.raises(ValueError, match="damaged frozen evaluation pack"):
        launch.quote(svc, task_for("reconcile-evidence"), "pilot", None, interactive=False)


def test_portfolio_contract_pins_manifest_and_detects_edits(tmp_path, monkeypatch):
    import pytest
    from types import SimpleNamespace
    from model_training.cli.finetune import verify
    from model_training.cli.finetune.evaluators import portfolio_adapter

    task = task_for("reconcile-evidence")
    pack = tmp_path / "recipes" / task.recipe
    pack.mkdir(parents=True)
    manifest_file = pack / "eval-manifest.json"
    manifest_file.write_text('{"version": 1}')
    monkeypatch.setattr(portfolio_adapter, "RESOURCE_ROOT", tmp_path)
    manifest = {"data_sha256": "data", "model_repo": "org/model", "revision": "rev",
                "worker_sha256": "worker", "settings": {"seed": 42, "limit": 64, "template": "chat"}}
    approved = verify.contract(task, manifest, "plan")
    assert "evaluation_manifest_sha256" in approved
    plans = tmp_path / "finetune-plans"
    plans.mkdir()
    (plans / "plan.json").write_text(json.dumps(approved))
    monkeypatch.setattr(verify, "identify", lambda record: (task, "pilot"))
    monkeypatch.setattr(verify, "directory", lambda svc, record: tmp_path)
    monkeypatch.setattr(verify, "fingerprint", lambda obj: "plan")
    monkeypatch.setattr(verify, "read", lambda path: json.loads(path.read_text()))
    svc = SimpleNamespace(store=SimpleNamespace(runs_dir=tmp_path))
    record = SimpleNamespace(config={"plan_id": "plan", "manifest": manifest})
    assert verify.bound(svc, record)[2] == approved
    manifest_file.write_text('{"version": 2}')
    with pytest.raises(ValueError, match="contract changed"):
        verify.bound(svc, record)


def test_legacy_portfolio_result_stays_readable_but_cannot_claim_gain(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from model_training.cli.finetune import verify

    task = task_for("reconcile-evidence")
    (tmp_path / "verification.json").write_text("present")
    report = tmp_path / "report.json"
    report.write_text("report")
    approved = {"data": "old", "prompts": {"default": ""}}
    selection = {"selected": "default"}
    frozen = {"contract": approved, "selection": selection, "report_sha256": verify.digest(report.read_bytes()),
              "worker": "worker", "locked_ids": "ids"}
    result = dict(frozen, summary={"decision": "passed", "gain": 0.5})
    monkeypatch.setattr(verify, "directory", lambda svc, record: tmp_path)
    monkeypatch.setattr(verify, "bound", lambda svc, record: (task, tmp_path, approved))
    monkeypatch.setattr(verify, "read", lambda path: result if path.name == "verification.json" else frozen)
    summary = verify.saved(None, SimpleNamespace(report_path=report))
    assert summary["decision"] == "inconclusive"
    assert summary["original_decision"] == "passed"
    assert summary["legacy_unpinned_manifest"] is True


def test_saturated_selection_baseline_is_visible_on_exact_pilot_packs(tmp_path):
    svc, _ = build_test_service(tmp_path)
    for key in ("support", "reconcile-evidence"):
        card = describe(svc, task_for(key), "pilot")
        assert card["retrieval_baseline"]["correct"] == 160
        assert card["retrieval_baseline"]["n"] == 160
    assert "retrieval_baseline" not in describe(svc, task_for("support"), "quick")


def test_saturated_selection_cannot_promote_a_result(tmp_path):
    from model_training.cli.finetune.verify import selection_quality

    svc, _ = build_test_service(tmp_path)
    card = describe(svc, task_for("support"), "pilot")
    result = selection_quality({"decision": "passed"}, {"data": card["data_sha256"]})
    assert result["decision"] == "inconclusive"
    assert result["original_decision"] == "passed"
    assert selection_quality({"decision": "rejected"}, {"data": card["data_sha256"]})["decision"] == "rejected"
