"""The first-run experience must fail closed without real credentials or GPUs."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.main import app
from model_training.guided import evidence
from model_training.eval import paired
from tests.conftest import build_test_service, FakeHfApi


class PilotHub(FakeHfApi):
    def snapshot_download(self, *args, **kwargs):
        assert kwargs["revision"] == "c" * 40
        super().snapshot_download(*args, **kwargs)
        path = Path(kwargs["local_dir"]) / "report.json"
        report = json.loads(path.read_text())
        ids = [f"intent-{i:03}" for i in range(64, 96)]
        report.update(paired(dict.fromkeys(ids, 0), dict.fromkeys(ids, 1)))
        path.write_text(json.dumps(report))


@pytest.fixture
def quick(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    svc, api = build_test_service(tmp_path, PilotHub())
    monkeypatch.setattr("model_training.cli.main._svc", lambda: svc)
    return svc, api


def test_demo_never_connects(quick, monkeypatch):
    monkeypatch.setattr("model_training.cli.main._svc", lambda: pytest.fail("accessed service"))
    result = CliRunner().invoke(app, ["demo", "--json"])
    assert [trial["better"] for trial in json.loads(result.stdout)["runs"]] == [23, 20]


def test_quick_rejects_automated_payment(quick):
    svc, api = quick
    result = CliRunner().invoke(app, ["quick", "--paid"], input="yes\n")
    assert result.exit_code and "interactive terminal" in result.output
    assert not api.created_repos


def test_quick_approval(quick, monkeypatch, tmp_path):
    svc, api = quick
    runner = CliRunner()
    # Only the command's terminal check is stubbed. Click handles the hidden prompt and confirm.
    monkeypatch.setattr("model_training.cli.quick.is_terminal", lambda: True)
    secret = "hf_fakequick123456789"
    preview = runner.invoke(app, ["quick"], input=secret + "\n")
    assert preview.exit_code == 0 and "Quote only" in preview.output
    assert secret not in preview.output and not svc.auth.env_file.exists()
    args = ["quick", "--paid"]
    declined = runner.invoke(app, args, input="n\n")
    assert declined.exit_code == 0 and "No job submitted" in declined.output
    assert runner.invoke(app, args + ["--budget", "0.1"], input="y\n").exit_code
    assert not api.created_repos
    for _ in range(2):
        result = runner.invoke(app, args, input="y\n")
        assert result.exit_code == 0, result.output
        assert "100.0%" in result.output and "https://huggingface.co/tester/mt-intent-" in result.output
    assert len(api.submitted_jobs) == 1
    run = svc.list_runs()[0]
    output = runner.invoke(app, ["jobs", "evidence", run.run_id, "--json"])
    assert json.loads(output.stdout)["adapter_revision"] == "c" * 40
    assert secret not in output.stdout and secret not in Path(run.receipt_path).read_text()
    api.private = False
    with pytest.raises(ValueError, match="private"):
        svc.export_run(run.run_id)
    Path(run.report_path).write_text("{}")
    with pytest.raises(ValueError, match="digest"):
        evidence(svc, run.run_id)


def test_cancel_waits_for_provider(quick):
    svc, api = quick
    svc.auth_set("hf_fakequick123456789", persist="memory")
    plan = svc.plan_job(preset_id="qwen-small-intent")
    run = svc.submit_job(
        preset_id=plan.preset_id, plan_id=plan.plan_id, paid=True, idempotency_key=plan.plan_id
    )
    api.stage = "RUNNING"
    assert svc.cancel_run(run.run_id).stage == "RUNNING"
    assert api.canceled_jobs == [run.job_id]
    api.stage = "CANCELED"
    assert svc.get_run(run.run_id).stage == "CANCELED"


@pytest.mark.parametrize("drift", ["price", "visibility"])
def test_drift_during_upload(quick, drift):
    svc, api = quick
    svc.auth_set("hf_fakequick123456789", persist="memory")
    plan = svc.plan_job(preset_id="qwen-small-intent")
    upload = api.upload_file

    def changed(**kw):
        if drift == "price":
            rates = api.list_jobs_hardware()
            rates[0].unit_cost_usd += 0.01
            api.list_jobs_hardware = lambda: rates
        else:
            api.private = False
        return upload(**kw)

    api.upload_file = changed
    with pytest.raises(ValueError, match="price changed|private"):
        svc.submit_job(
            preset_id=plan.preset_id, plan_id=plan.plan_id, paid=True, idempotency_key=plan.plan_id
        )
    assert not api.submitted_jobs
    assert svc.list_runs()[0].stage == "FAILED_BEFORE_SUBMIT"
