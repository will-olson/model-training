"""Shared mock Hugging Face API and isolated service fixtures."""

from __future__ import annotations

import inspect
import hashlib
from pathlib import Path
from types import SimpleNamespace as N

from huggingface_hub import HfApi

from model_training.core.auth import AuthManager
from model_training.recipes import RecipeRegistry
from model_training.service import TrainingService
from model_training.state import RunStore


class FakeHfApi:
    """In-memory HfApi double that validates real huggingface_hub method signatures."""

    def __init__(self, *, private: bool = True, gated_blocked: bool = False) -> None:
        self.private = private
        self.gated_blocked = gated_blocked
        self.created_repos: list[tuple[str, str]] = []
        self.submitted_jobs: list[dict] = []
        self.canceled_jobs: list[str] = []
        self.stage = "COMPLETED"
        self.logs = [
            "Measuring baseline",
            "epoch 1 step 8 loss 0.42110",
            "Using secret hf_SuperSecretToken1234567890 in debug line",
            "Complete n=8 gain=+0.2500",
        ]

    def whoami(self):
        return {"name": "tester", "fullname": "Test User"}

    def list_jobs_hardware(self):
        return [
            N(name="l4x1", unit_label="minute", unit_cost_usd=0.03),
            N(name="a100-large", unit_label="minute", unit_cost_usd=0.04),
            N(name="h200", unit_label="minute", unit_cost_usd=0.20),
            N(name="h200x2", unit_label="minute", unit_cost_usd=0.40),
            N(name="cpu-basic", unit_label="minute", unit_cost_usd=0.001),
        ]

    def model_info(self, repo_id: str, **kw):
        return N(sha="a" * 40)

    def auth_check(self, repo_id: str, **kw):
        if self.gated_blocked and "meta-llama" in repo_id:
            raise PermissionError("Gated model access required")

    def create_repo(self, *args, **kw):
        inspect.signature(HfApi.create_repo).bind(self, *args, **kw)
        assert kw["private"] is True and kw["exist_ok"] is False
        self.created_repos.append((args[0] if args else kw["repo_id"], kw["repo_type"]))

    def repo_info(self, *args, **kw):
        return N(private=self.private, sha="c" * 40)

    def upload_file(self, **kw):
        return N(oid="b" * 40)

    def create_commit(self, **kw):
        return N(oid="d" * 40)

    def run_job(self, *args, **kw):
        inspect.signature(HfApi.run_job).bind(self, *args, **kw)
        job_id = f"job-{len(self.submitted_jobs) + 1}"
        self.submitted_jobs.append(kw)
        return N(id=job_id, url=f"https://huggingface.co/jobs/tester/{job_id}")

    def run_uv_job(self, script, *args, **kw):
        inspect.signature(HfApi.run_uv_job).bind(self, script, *args, **kw)
        source = str(script)
        if not source.startswith(("http://", "https://")):
            source = Path(script).read_text(encoding="utf-8")
            compile(source, "bundled_worker", "exec")
        job_id = f"job-{len(self.submitted_jobs) + 1}"
        self.submitted_jobs.append({"script": source, **kw})
        return N(id=job_id, url=f"https://huggingface.co/jobs/tester/{job_id}")

    def inspect_job(self, *, job_id: str, **kw):
        return N(
            id=job_id,
            status=N(stage=self.stage),
            url=f"https://huggingface.co/jobs/tester/{job_id}",
        )

    def fetch_job_logs(self, *, job_id: str, **kw):
        return list(self.logs)

    def cancel_job(self, *, job_id: str, **kw):
        self.canceled_jobs.append(job_id)

    def snapshot_download(self, repo_id: str, *, local_dir: str, allow_patterns, **kw):
        cfg_json = self.submitted_jobs[-1]["env"]["AP_CONFIG"]
        import json

        cfg = json.loads(cfg_json)
        report = {
            **cfg,
            "artifacts": {name: hashlib.sha256(b"{}").hexdigest()
                          for name in allow_patterns if name != "report.json"},
            "n": 8,
            "baseline": 0.25,
            "candidate": 0.75,
            "gain": 0.5,
            "interval": [0.125, 0.875],
            "better": 4,
            "tied": 4,
            "worse": 0,
            "by_id": {f"row-{i}": [0, 1] if i < 4 else [1, 1] for i in range(8)},
            "warning": "Small sample. Use for workflow checks only.",
            "loss": [1.8, 1.2, 0.7, 0.4],
        }
        for name in allow_patterns:
            target = Path(local_dir) / name
            if name == "report.json":
                target.write_text(json.dumps(report), encoding="utf-8")
            else:
                target.write_text("{}", encoding="utf-8")


def build_test_service(tmp_path: Path, fake_api: FakeHfApi | None = None) -> tuple[TrainingService, FakeHfApi]:
    api = fake_api or FakeHfApi()
    env_file = tmp_path / ".env"
    auth = AuthManager(env_file=env_file, api_factory=lambda _tok: api)
    store = RunStore(runs_dir=tmp_path / "runs")
    registry = RecipeRegistry()
    return TrainingService(registry=registry, auth=auth, store=store), api
