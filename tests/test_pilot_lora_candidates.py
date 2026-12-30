"""Explicit pilot LoRA candidates and offline target validation."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from pydantic import ValidationError
from typer.testing import CliRunner

from model_training.backends.local import train_local
from model_training.backends.workers.bundler import bundle_worker
from model_training.backends.workers.lora_targets import validate_lora_targets
from model_training.catalog import LoraOverride
from model_training.cli.main import app
from model_training.experiments import Experiment, replan, sweep
from tests.conftest import build_test_service

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "experiments" / "qwen-small-doc-to-json-pilot.yaml"
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


@pytest.fixture
def service(tmp_path, monkeypatch):
    svc, api = build_test_service(tmp_path)
    monkeypatch.setattr(svc.auth, "resolve_token", lambda: (None, "none"))
    return svc, api


def test_pilot_selection_configuration_seals_both_candidates(service):
    svc, api = service
    spec = Experiment.model_validate(yaml.safe_load(CONFIG.read_text()))
    result = sweep(svc, spec)
    first, second = result["plans"]
    baseline, alternate = first["settings"], second["settings"]
    assert first["data_sha256"] == second["data_sha256"]
    assert first["eval_ids_sha256"] == second["eval_ids_sha256"]
    assert first["train_rows"] == second["train_rows"] == 1200
    assert first["eval_rows"] == second["eval_rows"] == 160
    assert baseline["template"] == alternate["template"] == "chat"
    assert (baseline["lora_r"], baseline["target_modules"]) == (8, ["q_proj", "v_proj"])
    assert (alternate["lora_r"], alternate["lora_alpha"], alternate["target_modules"]) == (16, 32, TARGETS)
    assert alternate["lora_override"]["target_modules"] == TARGETS
    assert first != second
    changed = spec.model_copy(deep=True)
    changed.candidates[1].lora_override.r = 32
    assert sweep(svc, changed)["approval"] != result["approval"]
    assert not api.submitted_jobs


def test_experiment_cli_previews_same_sealed_configuration(service, monkeypatch):
    svc, api = service
    monkeypatch.setattr("model_training.cli.main._svc", lambda: svc)
    result = CliRunner().invoke(app, ["experiments", "sweep", str(CONFIG)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["plans"][1]["settings"]["lora_r"] == 16
    assert not api.submitted_jobs


def test_explicit_chat_for_custom_dataset_and_model(service):
    svc, _ = service
    dataset = ROOT / "recipes" / "doc-to-json" / "pilot.jsonl"
    legacy = svc.plan_job(recipe_key="doc-to-json", model_id="qwen-small", dataset_path=dataset)
    chat = svc.plan_job(recipe_key="doc-to-json", model_id="qwen-small", dataset_path=dataset,
                        template_override="chat")
    assert legacy.manifest["settings"]["template"] == "task"
    assert any("No preset selected" in warning for warning in legacy.warnings)
    assert chat.manifest["settings"]["template"] == "chat"
    assert chat.manifest["settings"]["template_override"] == "chat"
    assert chat.plan_id != legacy.plan_id
    assert "--template-override chat" in chat.cli_command
    assert "--template-override chat" in chat.paid_cli_command
    with pytest.raises(ValueError, match="Unsupported prompt"):
        svc.plan_job(recipe_key="doc-to-json", template_override="unknown")


def test_preset_cannot_be_silently_applied_to_another_model(service):
    svc, _ = service
    spec = Experiment.model_validate({
        "recipe_key": "doc-to-json", "budget_usd": 25,
        "candidates": [{"model_id": "liquid", "preset_id": "qwen-small-doc-to-json-pilot"}],
    })
    with pytest.raises(ValueError, match="preset must match"):
        sweep(svc, spec)


def test_local_custom_training_template_is_explicit(service, monkeypatch, capsys):
    svc, api = service
    captured = []

    def fake_run(*args, **kwargs):
        captured.append(json.loads(kwargs["env"]["AP_CONFIG"]))
        raise RuntimeError("stopped before launching")

    monkeypatch.setattr("model_training.backends.local.subprocess.run", fake_run)
    args = (svc, "doc-to-json", "qwen-small", "a" * 40, None, "peft", "lora", 2)
    with pytest.raises(RuntimeError, match="stopped"):
        train_local(*args)
    assert captured[-1]["template"] == "task"
    assert "cannot select a preset template" in capsys.readouterr().err
    with pytest.raises(RuntimeError, match="stopped"):
        train_local(*args, template_override="chat")
    assert captured[-1]["template"] == "chat"
    assert captured[-1]["template_override"] == "chat"
    assert not api.submitted_jobs


def test_selection_rejects_mismatched_model_or_template(service):
    svc, _ = service
    spec = Experiment.model_validate(yaml.safe_load(CONFIG.read_text()))
    spec.dataset_path = str(ROOT / "recipes" / "doc-to-json" / "pilot.jsonl")
    spec.candidates[1].template_override = "task"
    with pytest.raises(ValueError, match="same model"):
        sweep(svc, spec)
    spec.candidates[1].template_override = None
    spec.candidates[1].preset_id = None
    spec.candidates[1].model_id = "liquid"
    with pytest.raises(ValueError, match="same model"):
        sweep(svc, spec)


def test_selection_is_distinct_from_pilot_pass(service, monkeypatch):
    svc, api = service
    spec = Experiment.model_validate(yaml.safe_load(CONFIG.read_text()))
    plan_job = svc.plan_job

    def fake_live_plan(**kwargs):
        plan = plan_job(**kwargs)
        plan.quote.live = True
        return plan

    completed = []
    monkeypatch.setattr(svc, "plan_job", fake_live_plan)
    monkeypatch.setattr(
        svc, "submit_job",
        lambda **kwargs: SimpleNamespace(run_id=f"fake-{len(completed)}"),
    )

    def fake_wait(run_id):
        completed.append(run_id)
        return SimpleNamespace(run_id=run_id, stage="COMPLETED")

    monkeypatch.setattr(svc, "wait_for_run", fake_wait)
    monkeypatch.setattr(svc, "export_run", lambda run_id: None)
    monkeypatch.setattr(
        "model_training.experiments.compare",
        lambda svc, runs, gate: [
            {"run": run_id, "score": (0.7 if run_id == "fake-1" else 0.6),
             "decision": "inconclusive"}
            for run_id in reversed(runs)
        ],
    )
    preview = sweep(svc, spec)
    result = sweep(svc, spec, paid=True, approval=preview["approval"])
    assert result["selection"]["run"] == "fake-1"
    assert result["selection"]["selection_ids_sha256"] == result["plans"][0]["eval_ids_sha256"]
    assert "not a locked test" in result["selection"]["warning"]
    assert result["selected"] is None
    assert not api.submitted_jobs


@pytest.mark.parametrize("changes", [
    {"r": 0}, {"r": True}, {"alpha": 0}, {"target_modules": []},
    {"target_modules": ["q_proj", "q_proj"]}, {"target_modules": [".*"]},
    {"target_modules": ["model.q_proj"]}, {"extra": True},
])
def test_invalid_override_rejected(changes):
    override = {"r": 16, "alpha": 32, "target_modules": TARGETS}
    override.update(changes)
    with pytest.raises(ValidationError):
        LoraOverride.model_validate(override)


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_explicit_targets_fail_closed_in_bundled_workers(backend, monkeypatch):
    class Linear:
        pass

    class Model:
        def __init__(self, names, invalid=None):
            self.names = names
            self.invalid = invalid

        def named_modules(self):
            return [(f"model.layers.0.{name}", object() if name == self.invalid else Linear())
                    for name in self.names]

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(nn=SimpleNamespace(Linear=Linear)))
    config = {
        "lora_override": {"r": 16, "alpha": 32, "target_modules": TARGETS},
        "lora_r": 16, "lora_alpha": 32, "target_modules": TARGETS,
    }
    namespace = {"__name__": "standalone"}
    exec(bundle_worker(backend=backend), namespace)
    for validate in (validate_lora_targets, namespace["validate_lora_targets"]):
        validate(Model(TARGETS), config)
        validate(Model([]), {})  # Legacy jobs remain unchanged.
        with pytest.raises(ValueError, match="Missing LoRA target"):
            validate(Model(TARGETS[:-1]), config)
        with pytest.raises(ValueError, match="linear modules"):
            validate(Model(TARGETS, invalid="q_proj"), config)
        with pytest.raises(ValueError, match="differ"):
            validate(Model(TARGETS), {**config, "lora_r": 8})


def test_replan_preserves_explicit_candidate_settings(service, monkeypatch):
    svc, _ = service
    override = {"r": 16, "alpha": 32, "target_modules": TARGETS}
    plan = svc.plan_job(recipe_key="doc-to-json", model_id="qwen-small",
                        template_override="chat", lora_override=override)
    run = SimpleNamespace(run_id="fake", kind="adapter", recipe=plan.recipe, config={"manifest": plan.manifest})
    monkeypatch.setattr(svc, "get_run", lambda *args, **kwargs: run)
    result = replan(svc, "fake")
    assert result["changed_fields"] == []
    assert result["plan"]["plan_id"] == plan.plan_id
