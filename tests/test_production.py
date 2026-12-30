import concurrent.futures
import json
import shlex
import subprocess
import sys
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from model_training.backends.course import _build_standalone_course_controller
from model_training.backends.local_smoke import run_local_smoke
from model_training.backends.workers.bundler import bundle_worker
from model_training.cli.main import app
from model_training.eval.validator import profile_rows
from model_training.experiments import Experiment, sweep
from tests.conftest import build_test_service


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    svc, api = build_test_service(tmp_path)
    svc.auth_set("hf_fakeintegration123456", persist="memory", verify=True)
    return svc, api


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_worker_enters_remote(backend, tmp_path):
    script = tmp_path / "worker.py"
    script.write_text(bundle_worker(backend=backend))
    namespace = {"__name__": "worker"}
    exec(script.read_text(), namespace)
    assert callable(namespace["remote"])
    proc = subprocess.run([sys.executable, "-S", script], capture_output=True, text=True)
    assert proc.returncode and "in remote" in proc.stderr


def test_empty_smoke_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout=""))
    with pytest.raises(RuntimeError, match="no verified"):
        run_local_smoke(tmp_path / "out")


def test_roundtrip(live, tmp_path, monkeypatch):
    svc, api = live
    monkeypatch.setattr("model_training.cli.main._svc", lambda: svc)
    path = tmp_path / "custom's folder" / "data.jsonl"
    path.parent.mkdir()
    path.write_bytes(svc.registry.dataset_path("llama").read_bytes())
    plan = svc.plan_job(
        recipe_key="qwen", dataset_path=path, model_id="qwen-small", flavor="a100-large", metric="exact"
    )
    assert plan.model_repo == "Qwen/Qwen3-0.6B"
    assert profile_rows(path, "exact")["data_sha256"] == plan.data_sha256
    result = CliRunner().invoke(app, shlex.split(plan.paid_cli_command)[3:] + ["--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["config"]["manifest"] == plan.manifest
    assert api.submitted_jobs[0]["flavor"] == "a100-large"


def test_compatibility(live):
    svc, api = live
    plan = svc.plan_job(recipe_key="qwen", method="dpo")
    assert plan.dataset.endswith("/preferences.jsonl")
    with pytest.raises(ValueError, match="Unsupported"):
        svc.plan_job(recipe_key="qwen", backend="trl", method="qlora")
    with pytest.raises(ValueError, match="plan ID"):
        svc.submit_job(recipe_key="qwen", paid=True, plan_id=plan.plan_id, idempotency_key="abc")
    assert not api.created_repos


def test_atomic_reservation(live):
    svc, _ = live

    def claim(_):
        try:
            svc.store.reserve("same", "fp")
            return True
        except RuntimeError:
            return False

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(claim, range(20))) == 1
    with pytest.raises(ValueError, match="different"):
        svc.store.reserve("same", "other")


def test_course_admission(live):
    svc, api = live
    args = dict(preset_id="qwen-course-u02", through=0, budget_usd=1)
    plan = svc.plan_job(**args)
    assert plan.quote.estimated_max_usd == pytest.approx(1.385)
    with pytest.raises(ValueError, match="budget"):
        svc.submit_job(**args, plan_id=plan.plan_id, paid=True, idempotency_key="course")
    assert not api.created_repos
    args.update(budget_usd=2)
    plan = svc.plan_job(**args)
    for _ in range(2):
        record = svc.submit_job(**args, plan_id=plan.plan_id, paid=True, idempotency_key="course")
        assert record.config["plan_id"] == plan.plan_id
    assert len(api.submitted_jobs) == 1
    compile(_build_standalone_course_controller(), "course", "exec")


def test_sweep_stops_on_passed_gate(live, monkeypatch):
    svc, api = live
    spec = Experiment(
        recipe_key="qwen",
        budget_usd=5,
        candidates=[{"model_id": "qwen-small"}, {"model_id": "qwen"}],
        stop_on_accept=True,
    )
    preview = sweep(svc, spec)
    monkeypatch.setattr(
        "model_training.experiments.compare",
        lambda svc, runs, gate: [
            {"run": runs[-1], "score": 0.9, "decision": "passed"},
        ],
    )
    result = sweep(svc, spec, paid=True, approval=preview["approval"])
    assert result["selected"] is not None
    assert len(api.submitted_jobs) == 1


def test_sweep_and_cached_export(live):
    svc, api = live
    spec = Experiment(
        recipe_key="qwen", budget_usd=2, candidates=[{"model_id": "qwen-small"}, {"model_id": "qwen"}]
    )
    preview = sweep(svc, spec)
    assert not api.submitted_jobs
    with pytest.raises(ValueError):
        sweep(svc, spec, paid=True, approval="stale")
    for _ in range(2):
        result = sweep(svc, spec, paid=True, approval=preview["approval"])
        assert result["selected"] is None
        assert len(result["ranking"]) == len(api.submitted_jobs) == 2
    record = svc.list_runs()[0]
    from pathlib import Path

    (Path(record.adapter_path) / "adapter_model.safetensors").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="digest"):
        svc.export_run(record.run_id)


def test_catalog_plans(live):
    svc, _ = live
    for task in svc.capabilities()["tasks"]:
        for model in svc.capabilities()["models"]:
            if not model.get("methods"):
                continue  # evaluation-only models cannot be planned for training
            assert svc.plan_job(recipe_key=task, model_id=model["id"]).model_repo == model["repo"]


def test_sdk_status_and_recovery(live):
    from huggingface_hub import JobStage

    svc, api = live
    plan = svc.plan_job(recipe_key="qwen")
    record = svc.submit_job(recipe_key="qwen", plan_id=plan.plan_id, paid=True, idempotency_key="recover")
    api.stage = JobStage.COMPLETED
    assert svc.get_run(record.run_id).stage == "COMPLETED"
    # Simulate loss of the remote response before persisting the job ID.
    with svc.store._connect() as conn:
        conn.execute("UPDATE runs SET job_id=NULL, stage='submitting'")
    api.list_jobs = lambda labels: [SimpleNamespace(id="job-1")] if labels["run"] == record.run_id else []
    recovered = svc.list_runs(sync=True)[0]
    assert recovered.stage == "COMPLETED" and recovered.job_id == "job-1"
    assert len(api.submitted_jobs) == 1


def test_independent_task(tmp_path):
    from model_training.catalog import profiles
    from model_training.recipes import RecipeRegistry

    task = tmp_path / "recipes" / "classify"
    model = tmp_path / "catalog" / "models"
    model.mkdir(parents=True)
    task.mkdir(parents=True)
    (model / "small.yaml").write_text("id: small\nrepo: org/small\n")
    (task / "recipe.yaml").write_text(
        "key: classify\ndefault_model: small\nname: Labels\nlogo: label.svg\ndomain: tickets\n"
        "metric: exact\ntask: Route\ngoal: Match\nnote: Test\n"
    )
    registry = RecipeRegistry(tmp_path / "recipes")
    assert registry.get("classify").repo == "org/small"
    assert list(profiles(registry)) == ["small"]


def test_course_prices_each_child(live):
    svc, _ = live
    plan = svc.plan_job(preset_id="qwen-course-full", sha="b" * 40)
    assert not plan.quote.within_budget
    assert plan.quote.estimated_max_usd == pytest.approx(
        1.38 + sum(float(step.get("max_usd", 0)) for step in plan.course_steps)
    )


def test_replan_and_fork(live):
    from model_training.experiments import replan
    svc, _ = live
    plan = svc.plan_job(recipe_key="qwen")
    run = svc.submit_job(recipe_key="qwen", plan_id=plan.plan_id, paid=True, idempotency_key="fork")
    assert replan(svc, run.run_id)["changed_fields"] == []
    assert replan(svc, run.run_id, epochs=4)["changed_fields"] == ["epochs"]


def test_continuous_metrics():
    from model_training.eval.metrics import field_f1, macro_f1
    assert macro_f1([("a", "a"), ("b", "a")]) == pytest.approx(1/3)
    assert field_f1([('{"x":1,"y":2}', '{"x":1}')]) == pytest.approx(2/3)
    assert field_f1([('{"x":1}', 'invalid')]) == 0
