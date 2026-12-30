"""Tests for HFJobsProvider admission, privacy, idempotency, lifecycle, and Course runner."""

from __future__ import annotations

from pathlib import Path
import pytest

from model_training.backends.course import build_course_plan, drive_course, parse_metrics, summarize_report
from tests.conftest import FakeHfApi, build_test_service


def test_job_admission_privacy_idempotency_and_lifecycle(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)

    svc, fake = build_test_service(tmp_path)
    svc.auth_set("hf_testtoken1234567890", persist="memory", verify=True)

    # Preview without --paid must never launch
    with pytest.raises(PermissionError):
        svc.submit_job(preset_id="nemotron-lora-crm", paid=False)
    assert not fake.submitted_jobs

    # Budget too low rejected before creating any repos
    with pytest.raises(ValueError, match="exceeds admission budget"):
        svc.submit_job(preset_id="nemotron-lora-crm", minutes=60, budget_usd=1.0, paid=True)
    assert not fake.created_repos

    # Vision/eval-only recipe refused
    with pytest.raises(ValueError, match="evaluation-only"):
        svc.submit_job(recipe_key="inkling", paid=True)

    # Non-private repo rejected before running job
    approval = svc.plan_job(preset_id="nemotron-lora-crm").plan_id
    fake.private = False
    with pytest.raises(RuntimeError, match="Expected private"):
        svc.submit_job(preset_id="nemotron-lora-crm", paid=True, plan_id=approval, idempotency_key="private-test")
    assert not fake.submitted_jobs
    fake.private = True

    # Valid submission with idempotency key
    rec1 = svc.submit_job(
        preset_id="nemotron-lora-crm",
        budget_usd=5.0,
        paid=True,
        plan_id=approval, idempotency_key="crm-idemp-1",
    )
    assert rec1.stage == "submitted"
    assert rec1.job_id == "job-1"
    assert "hf_testtoken1234567890" not in Path(rec1.receipt_path).read_text(encoding="utf-8")
    assert fake.submitted_jobs[0]["volumes"][0].read_only is True
    assert fake.submitted_jobs[0]["attempts"] == 1

    # Retrying with same idempotency key does NOT launch a second paid job
    rec2 = svc.submit_job(
        preset_id="nemotron-lora-crm",
        budget_usd=5.0,
        paid=True,
        plan_id=approval, idempotency_key="crm-idemp-1",
    )
    assert rec2.run_id == rec1.run_id
    assert len(fake.submitted_jobs) == 1

    # Logs must redact leaked HF tokens
    logs = svc.get_logs(rec1.run_id)
    assert all("hf_SuperSecretToken" not in line for line in logs)
    assert any("[redacted]" in line for line in logs)

    # Status refresh & export
    refreshed = svc.get_run(rec1.run_id, refresh=True)
    assert refreshed.stage == "COMPLETED"
    exported = svc.export_run(rec1.run_id)
    assert exported.adapter_path and Path(exported.adapter_path).is_dir()
    assert exported.report_path and Path(exported.report_path).is_file()
    report = svc.load_report(rec1.run_id)
    assert report.gain == 0.5

    # Cancel records job cancellation
    canceled = svc.cancel_run(rec1.run_id)
    assert canceled.stage == "CANCELED"
    assert fake.canceled_jobs == ["job-1"]


def test_course_plan_drive_resume_and_failure():
    assert len(build_course_plan("me/test", 1)) == 2
    assert len(build_course_plan("me/test", 4)) == 9

    fake = FakeHfApi()
    fake.logs = ["[compare] async - base: +0.10 [+0.04, +0.16]"]
    doc = {"steps": build_course_plan("me/test", 7), "prefix": "me/test", "sha": "a" * 40}
    drive_course(fake, doc, lambda: None, token="hf_secret", pause=lambda _s: None)
    assert len(fake.submitted_jobs) == 13
    assert "+10.00" in doc["steps"][-1]["results"][0]

    # Idempotent re-drive does not launch extra jobs
    drive_course(fake, doc, lambda: None, token="hf_secret", pause=lambda _s: None)
    assert len(fake.submitted_jobs) == 13

    # Uncertain submission fails fast without launching
    bad = {"steps": build_course_plan("me/test", 1), "prefix": "me/test", "sha": "a" * 40}
    bad["steps"][0]["state"] = "submitting"
    with pytest.raises(RuntimeError):
        drive_course(FakeHfApi(), bad, lambda: None, token="hf_secret", pause=lambda _s: None)

    assert "Inspect" in summarize_report([])[0]
    assert not parse_metrics(["unrelated"])
    assert "unproven" in summarize_report(["async - base: +0.01 [-0.04, +0.05]"])[1]
