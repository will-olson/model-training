"""Guided Quick tests: navigation, spend boundary, recovery and evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli import recommended
from model_training.cli.main import app
from model_training.core.models import RunRecord
from model_training.eval import load_rows, paired
from model_training.guided import evidence
from tests.conftest import FakeHfApi, build_test_service


class RecommendedHub(FakeHfApi):
    def __init__(self, *, outcome="positive", **kwargs):
        super().__init__(**kwargs)
        self.outcome = outcome
        self.inspects = 0
        self.fail_export = False
        self.status_failures = 0

    def inspect_job(self, *, job_id: str, **kw):
        self.inspects += 1
        if self.status_failures:
            self.status_failures -= 1
            raise ConnectionError("temporary status failure")
        return super().inspect_job(job_id=job_id, **kw)

    def cancel_job(self, *, job_id: str, **kw):
        super().cancel_job(job_id=job_id, **kw)
        self.stage = "CANCELED"

    def list_jobs(self, **kw):
        return []

    def snapshot_download(self, repo_id: str, *, local_dir: str, allow_patterns, **kw):
        if self.fail_export:
            raise ConnectionError("export unavailable")
        super().snapshot_download(repo_id, local_dir=local_dir, allow_patterns=allow_patterns, **kw)
        path = Path(local_dir) / "report.json"
        report = json.loads(path.read_text())
        recipe = report["recipe"]
        metric = report["metric"]
        rows = load_rows(Path("recipes") / recipe / "data.jsonl", metric)
        ids = [row["id"] for row in rows if row["split"] == "eval"]
        baseline = {row_id: 0 for row_id in ids}
        candidate = {row_id: 0 for row_id in ids}
        if self.outcome == "positive":
            candidate = {row_id: 1 for row_id in ids}
            for row_id in ids[:4]:
                baseline[row_id] = 1
                candidate[row_id] = 1
            candidate[ids[4]] = 0
            baseline[ids[4]] = 1
        elif self.outcome == "flat":
            baseline = {row_id: 1 for row_id in ids}
            candidate = dict(baseline)
        elif self.outcome == "negative":
            baseline = {row_id: 1 for row_id in ids}
            candidate = {row_id: 0 for row_id in ids}
        elif self.outcome == "ceiling":
            baseline = {row_id: 1 for row_id in ids}
            candidate = dict(baseline)
        report.update(paired(baseline, candidate))
        path.write_text(json.dumps(report))


@pytest.fixture
def guided(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    monkeypatch.setattr(recommended, "is_terminal", lambda: True)
    monkeypatch.setattr(recommended, "POLL_SECONDS", 0)
    monkeypatch.setattr(recommended.time, "sleep", lambda _seconds: None)
    api = RecommendedHub()
    svc, api = build_test_service(tmp_path, api)
    monkeypatch.setattr("model_training.cli.main._svc", lambda: svc)
    return svc, api


def invoke(args, stdin=""):
    return CliRunner().invoke(app, args, input=stdin)


def test_non_tty_fails_closed_without_prompt_or_submit(guided, monkeypatch):
    svc, api = guided
    monkeypatch.setattr(recommended, "is_terminal", lambda: False)
    result = invoke(["test"], "hf_secret_token_value\ny\n")
    assert result.exit_code != 0
    assert "interactive terminal" in result.output
    assert "train demo --json" in result.output
    assert "jobs plan" in result.output
    assert "Hugging Face token" not in result.output
    assert not api.created_repos and not api.submitted_jobs


def test_offline_home_shows_verified_replay_without_token_or_spend(guided):
    svc, api = guided
    result = invoke(["test"], "\nq\n")
    assert result.exit_code == 0, result.output
    assert "0/32" in result.output and "23/32" in result.output and "20/32" in result.output
    assert "Hugging Face: not connected" in result.output
    assert "Recorded example unavailable" not in result.output
    assert "orchestrator-tool-router-pilot" not in result.output
    assert "Route tool requests" in result.output
    assert "Check payments" in result.output
    assert "Generate read-only SQL" in result.output
    assert "Hugging Face token" not in result.output
    assert not api.submitted_jobs


def test_launch_validates_dotenv_token_without_prompt(guided):
    svc, api = guided
    secret = "hf_guidedcli1234567890"
    svc.auth.env_file.write_text(f"HF_TOKEN={secret}\n", encoding="utf-8")
    result = invoke(["test"], "1\n\n\nq\n")
    assert result.exit_code == 0, result.output
    assert "Hugging Face: connected as tester from dotenv" in result.output
    assert "Hugging Face token" not in result.output
    assert secret not in result.output
    assert "Review one paid job" in result.output
    assert "No job submitted" in result.output
    assert not api.submitted_jobs


def test_replay_failure_never_fabricates_scores(guided, monkeypatch):
    monkeypatch.setattr(recommended, "replay", lambda *_args, **_kwargs: (_ for _ in ()).throw(ValueError("changed")))
    result = invoke(["test"], "q\n")
    assert result.exit_code == 0, result.output
    assert "Recorded example unavailable" in result.output
    assert "23/32" not in result.output
    assert "Route tool requests" in result.output


def test_direct_selection_back_help_and_invalid_input(guided):
    result = invoke(["test"], "9\n?\n2\nb\n3\nb\nq\n")
    assert result.exit_code == 0, result.output
    assert "Invalid selection" in result.output
    assert "Check payments" in result.output
    assert "Generate read-only SQL" in result.output
    assert "mismatch" in result.output.casefold() or "invoice" in result.output.casefold()
    assert "Requires Meta access" in result.output


def test_narrow_terminal_keeps_choices_readable(guided, monkeypatch):
    monkeypatch.setattr(recommended, "width", lambda: 48)
    result = invoke(["test"], "q\n")
    assert result.exit_code == 0, result.output
    assert "NVIDIA Orchestrator 8B" in result.output
    assert "$6.30" in result.output


def test_hidden_token_and_opt_in_storage(guided):
    svc, api = guided
    secret = "hf_guidedcli1234567890"
    declined = invoke(["test"], f"1\n\n{secret}\nn\n\nq\n")
    assert declined.exit_code == 0, declined.output
    assert secret not in declined.output
    assert not svc.auth.env_file.exists()
    assert not api.submitted_jobs
    svc.auth.clear_token()
    saved = invoke(["test"], f"1\n\n{secret}\ny\n\nq\n")
    assert saved.exit_code == 0, saved.output
    assert secret not in saved.output
    assert svc.auth.env_file.exists()


def test_declined_blank_and_repeated_enter_do_not_submit(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    result = invoke(["test"], "1\n\n\n\nq\n")
    assert result.exit_code == 0, result.output
    assert "No job submitted" in result.output
    assert not api.submitted_jobs and not api.created_repos


def test_llama_block_leaves_other_jobs_usable(guided):
    svc, api = guided
    api.gated_blocked = True
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    blocked = invoke(["test"], "3\n\nb\nq\n")
    assert blocked.exit_code == 0, blocked.output
    assert "meta-llama/Llama-3.2-3B-Instruct" in blocked.output
    assert "https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct" in blocked.output
    assert not api.submitted_jobs
    preview = invoke(["test"], "1\nb\nq\n")
    assert preview.exit_code == 0, preview.output
    assert "Look up account a1." in preview.output
    assert "Research and development only" in preview.output


def test_offline_or_over_budget_quote_cannot_launch(guided, monkeypatch):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    original = svc.plan_job

    def offline(**kwargs):
        plan = original(**kwargs)
        plan.quote.live = False
        return plan

    monkeypatch.setattr(svc, "plan_job", offline)
    result = invoke(["test"], "1\n\nq\n")
    assert "Offline estimates cannot authorize a launch" in result.output
    assert not api.submitted_jobs

    def expensive(**kwargs):
        plan = original(**kwargs)
        plan.quote.within_budget = False
        return plan

    monkeypatch.setattr(svc, "plan_job", expensive)
    result = invoke(["test"], "1\n\nq\n")
    assert "admission budget" in result.output
    assert not api.submitted_jobs


def test_missing_revision_and_account_drift_do_not_submit(guided, monkeypatch):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    original = svc.plan_job

    def no_revision(**kwargs):
        plan = original(**kwargs)
        plan.manifest["revision"] = None
        return plan

    monkeypatch.setattr(svc, "plan_job", no_revision)
    result = invoke(["test"], "1\n\nq\n")
    assert "Pinned model revision is missing" in result.output
    assert not api.submitted_jobs

    monkeypatch.setattr(svc, "plan_job", original)
    calls = {"n": 0}

    def drift(**kwargs):
        calls["n"] += 1
        plan = original(**kwargs)
        if calls["n"] > 1:
            plan.manifest["owner"] = "other"
            plan.plan_id = "changed"
        return plan

    monkeypatch.setattr(svc, "plan_job", drift)
    result = invoke(["test"], "1\n\ny\nq\n")
    assert "Plan inputs changed" in result.output
    assert not api.submitted_jobs


def test_approved_run_exports_evidence_once(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    result = invoke(["test"], "2\n\ny\nq\n")
    assert result.exit_code == 0, result.output
    assert len(api.submitted_jobs) == 1
    assert "Check payments" in result.output
    assert "Locked evaluation has not run" in result.output
    assert "Private adapter" in result.output
    run = svc.list_runs()[0]
    assert run.model_repo == "mistralai/Mistral-7B-Instruct-v0.3"
    assert run.metric == "json"
    report = evidence(svc, run.run_id)
    assert report["n"] == 32
    again = invoke(["test"], "r\n1\ny\nq\n")
    assert again.exit_code == 0, again.output
    assert len(api.submitted_jobs) == 1


def test_next_job_opens_preview_only(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    result = invoke(["test"], "1\n\ny\nn\nq\n")
    assert result.exit_code == 0, result.output
    assert len(api.submitted_jobs) == 1
    assert "Check payments" in result.output
    assert "Get live quote" in result.output


@pytest.mark.parametrize("outcome, needle", [
    ("positive", "more correct"),
    ("flat", "unchanged"),
    ("negative", "fewer correct"),
    ("ceiling", "Ceiling result"),
])
def test_result_headlines_for_paired_outcomes(guided, outcome, needle):
    svc, api = guided
    api.outcome = outcome
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    result = invoke(["test"], "1\n\ny\nq\n")
    assert result.exit_code == 0, result.output
    assert needle in result.output
    if outcome == "flat":
        assert "No clear difference." in result.output
    if outcome == "negative":
        assert "regressed" in result.output


def test_tampered_report_hides_scores(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    first = invoke(["test"], "1\n\ny\nq\n")
    assert first.exit_code == 0, first.output
    run = svc.list_runs()[0]
    Path(run.report_path).write_text("{}")
    result = invoke(["test"], "r\n1\nq\n")
    assert "evidence unavailable" in result.output
    assert "more correct" not in result.output.split("evidence unavailable")[-1]


def test_failed_export_recovery_and_detach(guided, monkeypatch):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    api.fail_export = True
    failed = invoke(["test"], "1\n\ny\nq\n")
    assert "Training finished · evidence unavailable" in failed.output
    assert len(api.submitted_jobs) == 1
    api.fail_export = False
    api.stage = "RUNNING"

    def boom(_seconds):
        raise KeyboardInterrupt()

    monkeypatch.setattr(recommended.time, "sleep", boom)
    detached = invoke(["test"], "2\n\ny\n")
    assert "Remote jobs continue until canceled" in detached.output
    assert api.canceled_jobs == []
    run = [item for item in svc.list_runs() if item.preset_id == "mistral-reconciliation-quick"][0]
    assert run.stage == "RUNNING"


def test_status_retry_and_cancel_confirmation(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    api.status_failures = 1
    retried = invoke(["test"], "1\n\ny\nq\n")
    assert retried.exit_code == 0, retried.output
    assert "Status check failed" in retried.output
    assert len(api.submitted_jobs) == 1
    api.stage = "RUNNING"
    run = svc.list_runs()[0]
    run.stage = "RUNNING"
    svc.store.upsert(run)
    declined = invoke(["test"], "r\n1\nn\nn\nq\n")
    assert declined.exit_code == 0, declined.output
    assert not api.canceled_jobs
    accepted = invoke(["test"], "r\n1\nn\ny\nq\n")
    assert accepted.exit_code == 0, accepted.output
    assert api.canceled_jobs
    assert "provider status" in accepted.output


def test_uncertain_submission_syncs_without_new_key(guided):
    svc, api = guided
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    now = 1
    run = RunRecord(
        run_id="mt-tool-router-uncertain",
        recipe="tool-router",
        preset_id="orchestrator-tool-router-quick",
        model_repo="nvidia/Nemotron-Orchestrator-8B",
        stage="submitting",
        idempotency_key="plan-uncertain",
        created_at=now,
        updated_at=now,
    )
    svc.store.upsert(run)
    result = invoke(["test"], "r\n1\nq\n")
    assert result.exit_code == 0, result.output
    assert "jobs list --sync" in result.output
    assert "No unique provider job matched" in result.output
    assert svc.get_run(run.run_id, refresh=False).idempotency_key == "plan-uncertain"
    assert not api.submitted_jobs


def test_existing_commands_remain_compatible(guided, monkeypatch):
    monkeypatch.setattr(recommended, "is_terminal", lambda: False)
    demo = invoke(["demo", "--json"])
    assert demo.exit_code == 0
    help_text = invoke(["--help"]).output
    assert "test" in help_text
    menu = invoke(["menu"], "q\n")
    assert menu.exit_code != 0 and "requires a terminal" in menu.output
