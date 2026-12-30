"""Tests for AuthManager token precedence/security/preflight and RunStore SQLite/receipts."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from model_training.core.auth import AuthManager, mask_token, redact_secrets
from model_training.core.models import RunRecord
from model_training.recipes import RecipeRegistry
from model_training.state import RunStore
from tests.conftest import FakeHfApi


def test_redact_and_mask():
    assert mask_token("hf_1234567890abcdef") == "hf_123...cdef"
    assert redact_secrets("token=hf_AbCdEf1234567890 leaked") == "token=[redacted] leaked"


def test_auth_persistence_precedence_and_preflight(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)

    env_file = tmp_path / ".env"
    env_file.write_text("OTHER_VAR=keepme\n", encoding="utf-8")

    fake_api = FakeHfApi(gated_blocked=True)
    auth = AuthManager(env_file=env_file, api_factory=lambda _t: fake_api)
    recipes = RecipeRegistry().list()

    status0 = auth.check_status(recipes=recipes)
    assert status0.authenticated is False
    assert "tokenType=fineGrained" in status0.prefilled_token_url

    status1 = auth.set_token("hf_validtoken12345678", persist="env", verify=True, recipes=recipes)
    assert status1.authenticated is True
    assert status1.username == "tester"
    assert status1.jobs_available is True
    assert status1.can_read_gated is False
    llama_check = next(m for m in status1.model_access if m.key == "llama")
    assert llama_check.accessible is False
    assert llama_check.consent_url == "https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct"

    # Verify 0600 permissions and preserved unrelated env var
    mode = stat.S_IMODE(env_file.stat().st_mode)
    assert mode == 0o600
    assert "OTHER_VAR=keepme" in env_file.read_text(encoding="utf-8")

    # Memory mode overrides env
    auth.set_token("hf_memorytoken9999999", persist="memory", verify=True, recipes=recipes)
    tok, src = auth.resolve_token()
    assert tok == "hf_memorytoken9999999" and src == "memory"

    # Clear removes memory + env + dotenv
    auth.clear_token()
    assert auth.resolve_token() == (None, "none")
    assert "HF_TOKEN" not in env_file.read_text(encoding="utf-8")
    assert "OTHER_VAR=keepme" in env_file.read_text(encoding="utf-8")


def test_hf_persist_does_not_write_dotenv(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    saved = []
    monkeypatch.setattr("huggingface_hub.login", lambda token, add_to_git_credential=False: saved.append(token))
    env_file = tmp_path / ".env"
    env_file.write_text("OTHER_VAR=keepme\n", encoding="utf-8")
    auth = AuthManager(env_file=env_file, api_factory=lambda _t: FakeHfApi())

    auth.set_token("hf_validtoken12345678", persist="hf", verify=False)

    assert saved == ["hf_validtoken12345678"]
    assert "HF_TOKEN" not in env_file.read_text(encoding="utf-8")
    assert "OTHER_VAR=keepme" in env_file.read_text(encoding="utf-8")


def test_clear_token_also_clears_hf_cache(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    cleared = []
    monkeypatch.setattr("huggingface_hub.logout", lambda: cleared.append(True))
    env_file = tmp_path / ".env"
    env_file.write_text("HF_TOKEN=hf_validtoken12345678\nOTHER_VAR=keepme\n", encoding="utf-8")
    auth = AuthManager(env_file=env_file, api_factory=lambda _t: FakeHfApi())

    auth.clear_token()

    assert cleared == [True]
    assert "HF_TOKEN" not in env_file.read_text(encoding="utf-8")


def test_failed_before_submit_can_retry_same_key(tmp_path: Path):
    store = RunStore(runs_dir=tmp_path / "runs")
    record = RunRecord(
        run_id="mt-qwen-failed1",
        recipe="qwen",
        model_repo="Qwen/Qwen3-0.6B",
        stage="FAILED_BEFORE_SUBMIT",
        timeout_minutes=30,
        admission_usd="5",
        idempotency_key="retry-key",
        created_at=100,
        updated_at=100,
        config={},
    )
    store.upsert(record)
    # Simulate the original claim created during submission.
    with store._connect() as conn:
        conn.execute("INSERT INTO submissions VALUES (?,?,?)", ("retry-key", "fingerprint", 1))

    with pytest.raises(RuntimeError, match="uncertain"):
        store.reserve("retry-key", "fingerprint")

    assert store.reserve("retry-key", "fingerprint", allow_retry_failed=True) is None


def test_uncertain_submission_cannot_retry_same_key(tmp_path: Path):
    store = RunStore(runs_dir=tmp_path / "runs")
    record = RunRecord(
        run_id="mt-qwen-uncertain",
        recipe="qwen",
        model_repo="Qwen/Qwen3-0.6B",
        stage="SUBMISSION_UNCERTAIN",
        timeout_minutes=30,
        admission_usd="5",
        idempotency_key="uncertain-key",
        created_at=100,
        updated_at=100,
        config={},
    )
    store.upsert(record)
    with store._connect() as conn:
        conn.execute("INSERT INTO submissions VALUES (?,?,?)", ("uncertain-key", "fingerprint", 1))

    with pytest.raises(RuntimeError, match="uncertain"):
        store.reserve("uncertain-key", "fingerprint", allow_retry_failed=True)


def test_run_store_receipt_lookup_and_idempotency(tmp_path: Path):
    store = RunStore(runs_dir=tmp_path / "runs")
    rec = RunRecord(
        run_id="mt-qwen-abc1234567",
        recipe="qwen",
        preset_id="qwen-lora-quick",
        model_repo="Qwen/Qwen3-1.7B",
        method="lora",
        backend="peft",
        metric="python",
        flavor="l4x1",
        stage="submitted",
        job_id="job-99",
        timeout_minutes=30,
        admission_usd="5",
        idempotency_key="agent-run-01",
        created_at=100,
        updated_at=100,
        config={"model": "Qwen/Qwen3-1.7B", "metric": "python"},
    )
    saved = store.upsert(rec)
    assert saved.receipt_path and Path(saved.receipt_path).is_file()

    assert store.get("mt-qwen-abc1234567").job_id == "job-99"
    assert store.get("mt-qwen-abc").job_id == "job-99"
    assert store.get("job-99").run_id == "mt-qwen-abc1234567"
    assert store.get(saved.receipt_path).run_id == "mt-qwen-abc1234567"
    assert store.find_by_idempotency_key("agent-run-01").run_id == "mt-qwen-abc1234567"
    assert len(store.list(recipe="qwen")) == 1
