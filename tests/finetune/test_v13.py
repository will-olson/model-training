"""FineTune v1.3.1: model-aware catalog, Ergo evaluation, warm-start, corpus gate."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.finetune import app
from model_training.cli.finetune.catalog import EXTERNAL_OFFERS, TASKS, offers_for, task_for
from model_training.cli.finetune.warmstart import resolve_init_adapter
from tests.conftest import FakeHfApi, build_test_service


@pytest.fixture
def system(tmp_path, monkeypatch):
    svc, hub = build_test_service(tmp_path, FakeHfApi())
    svc.auth_set("hf_fakeintegration123456", persist="memory")
    monkeypatch.setattr(app, "get_service", lambda: svc)
    return svc, hub


def invoke(*args, stdin="", code=0):
    out = CliRunner().invoke(app.app, list(args), input=stdin, catch_exceptions=False)
    assert out.exit_code == code, out.output
    return out.stdout if code == 0 else out.output


def test_seven_task_catalog_and_capabilities(system):
    svc, _ = system
    data = json.loads(invoke("list", "--json"))["data"]
    assert [c["task"] for c in data] == [
        "sql", "tools", "clauses", "support", "reconcile", "sdk", "lecture-advisor", "reconcile-evidence"
    ]
    assert all("capability" in c for c in data)


def test_lecture_advisor_offers_mistral_and_existing_models(system):
    svc, _ = system
    task = task_for("lecture-advisor")
    models = {o.model for o in offers_for(svc, task)}
    assert {"mistral", "qwen", "liquid", "llama", "ergo", "inkling"} <= models
    train = {o.model for o in offers_for(svc, task) if o.capability == "train"}
    evaluate = {o.model for o in offers_for(svc, task) if o.capability == "evaluate"}
    assert "mistral" in train
    assert evaluate == {"ergo", "inkling"}


def test_ergo_is_evaluation_only_for_sdk_and_lecture_advisor(system):
    svc, _ = system
    for key in ("sdk", "lecture-advisor"):
        task = task_for(key)
        offers = [o for o in offers_for(svc, task) if o.model == "ergo"]
        assert offers and all(o.capability == "evaluate" for o in offers)
        assert all(o.preset == "" for o in offers)


def test_ergo_cannot_be_planned_for_training(system):
    svc, _ = system
    with pytest.raises(ValueError, match="Unsupported"):
        svc.plan_job(recipe_key="api-snippets", model_id="ergo")


def test_evaluate_command_returns_pack(system):
    data = json.loads(invoke("evaluate", "lecture-advisor", "--model", "ergo", "--json"))["data"]
    assert data["capability"] == "evaluate"
    assert data["model"] == "ergo"
    assert "pack" in data


def test_mistral_lecture_advisor_presets_exist(system):
    svc, _ = system
    for tier in ("quick", "pilot"):
        spec, preset = svc.registry.find_preset(f"mistral-lecture-advisor-{tier}")
        assert spec.key == "lecture-advisor"
        assert preset.model_id == "mistral"
        assert preset.tier == tier


def test_corpus_gate_validates_real_rows(system):
    from model_training.cli.finetune.corpus import check
    from model_training.cli.finetune.corpus import DEFAULT_OUTPUT

    if not (DEFAULT_OUTPUT / "manifest.json").is_file():
        pytest.skip("Optional integration: import the pinned Stanford corpus first")
    svc, _ = system
    info = check(svc, task_for("lecture-advisor"))
    assert info["cards"] == 615
    assert info["review_status"] == "ai_drafted_not_human_verified"
    assert info["license"] == "CC BY-NC-SA 4.0"
    assert info["quick_rows_sha256"]
    assert info["locked_rows_sha256"]


def test_corpus_gate_fails_closed_when_import_missing(system, monkeypatch, tmp_path):
    from model_training.cli.finetune import corpus

    monkeypatch.setattr(corpus, "DEFAULT_OUTPUT", tmp_path / "missing")
    with pytest.raises(ValueError, match="Lecture corpus is not ready"):
        corpus.check(system[0], task_for("lecture-advisor"))


def test_corpus_rows_have_real_quotes_and_citations(system):
    from model_training.cli.finetune.evaluators import grounded

    svc, _ = system
    task = task_for("lecture-advisor")
    prepared = grounded.prepare(svc, task, _pilot_hash(svc))
    rows = grounded.selection_rows(prepared)
    assert rows
    for row in rows[:20]:
        context = json.loads(row["context"])
        target = json.loads(row["target"])
        assert context["excerpt"] in row["prompt"]
        assert target["citation"] in row["prompt"]
        if target["quote"]:
            assert target["quote"] in context["excerpt"]


def _pilot_hash(svc):
    from model_training.eval import canonical, digest
    from model_training.stanford.cards import derive_rows
    from model_training.stanford.workspace import frozen

    cards, chunks, splits, manifest, pin = frozen()
    rows = derive_rows(cards, chunks, splits, manifest, pin, task="lecture-advisor", purpose="pilot")
    return digest(("\n".join(map(canonical, rows)) + "\n").encode())


def test_warmstart_rejects_mismatched_base(system, tmp_path):
    svc, _ = system
    plan = svc.plan_job(preset_id="mistral-lecture-advisor-quick")
    folder = tmp_path / "adapter"
    folder.mkdir()
    (folder / "adapter_config.json").write_text("{}")
    (folder / "adapter_model.safetensors").write_text("{}")
    (folder / "report.json").write_text(json.dumps({
        "model": "Qwen/Qwen3-1.7B",
        "revision": "a" * 40,
        "manifest": {"settings": {"template": "chat"}},
    }))
    with pytest.raises(ValueError, match="does not match"):
        resolve_init_adapter(svc, plan, str(folder))


def test_warmstart_attaches_lineage(system, tmp_path):
    svc, _ = system
    plan = svc.plan_job(preset_id="mistral-lecture-advisor-quick")
    original_plan_id = plan.plan_id
    folder = tmp_path / "adapter"
    folder.mkdir()
    (folder / "adapter_config.json").write_text("{}")
    (folder / "adapter_model.safetensors").write_text("{}")
    (folder / "report.json").write_text(json.dumps({
        "model": plan.model_repo,
        "revision": plan.manifest["revision"],
        "manifest": {"settings": {"template": "chat"}},
        "lora_r": 8,
        "lora_alpha": 16,
        "target_modules": ["q_proj", "v_proj"],
    }))
    updated = resolve_init_adapter(svc, plan, str(folder))
    assert updated.manifest["init_adapter"]["base_model"] == plan.model_repo
    assert updated.manifest["init_adapter"]["base_revision"] == plan.manifest["revision"]
    assert updated.manifest["init_adapter"]["sha256"]
    assert updated.plan_id != original_plan_id


def test_warmstart_hub_revision_is_adapter_not_base(system, monkeypatch):
    """The adapter repo commit must be used for PeftModel, not the base revision."""
    from model_training.cli.finetune import warmstart

    svc, _ = system
    plan = svc.plan_job(preset_id="mistral-lecture-advisor-quick")
    adapter_sha = "b" * 40
    base_sha = plan.manifest["revision"]
    assert adapter_sha != base_sha

    class Info:
        private = True
        sha = adapter_sha

    class Api:
        def repo_info(self, repo, repo_type="model"):
            return Info()

    monkeypatch.setattr(svc.auth, "resolve_token", lambda: ("hf_fake", "memory"))
    monkeypatch.setattr(svc.auth, "get_api", lambda token: Api())

    def fake_download(repo, filename, revision=None, token=None):
        assert revision == adapter_sha
        folder = Path(svc.store.runs_dir) / "hub-adapter"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / filename
        if filename == "report.json":
            target.write_text(json.dumps({
                "model": plan.model_repo,
                "revision": base_sha,
                "manifest": {"settings": {"template": "chat"}},
            }))
        else:
            target.write_text("{}")
        return str(target)

    monkeypatch.setattr("huggingface_hub.hf_hub_download", fake_download)
    updated = warmstart.resolve_init_adapter(svc, plan, "will-olson/mt-clause-extract-461826afde")
    assert updated.manifest["init_adapter"]["revision"] == adapter_sha
    assert updated.manifest["init_adapter"]["base_revision"] == base_sha


def test_finetune_catalog_api(system):
    svc, _ = system
    payload = svc.finetune_catalog()
    assert payload["version"] == "1.3.1"
    keys = {t["key"] for t in payload["tasks"]}
    assert keys == {"sql", "tools", "clauses", "support", "reconcile", "sdk", "lecture-advisor", "reconcile-evidence"}
    ergo = [
        o for t in payload["tasks"] for o in t["offers"]
        if o["model"] == "ergo"
    ]
    assert ergo and all(o["capability"] == "evaluate" for o in ergo)
    assert all(o["preset"] is None for o in ergo)


def test_external_offers_have_no_training_quote(system):
    svc, _ = system
    for model in ("ergo", "inkling"):
        assert EXTERNAL_OFFERS[model]["repo"]
        with pytest.raises(PermissionError, match="evaluation-only"):
            from model_training.cli.finetune import launch
            launch.quote(svc, task_for("lecture-advisor"), "quick", None, model=model)


def test_support_safety_blocks_missed_critical(system):
    from model_training.cli.finetune.safety import support_gate

    rows = [
        {"id": "a", "target": json.dumps({"queue": "security", "escalation": "security", "reason_code": "x"})},
        {"id": "b", "target": json.dumps({"queue": "billing", "escalation": "normal", "reason_code": "y"})},
    ]
    outputs = {"adapter": {"a": '{"queue":"billing","escalation":"normal","reason_code":"x"}', "b": rows[1]["target"]}}
    result = support_gate(rows, outputs, {"decision": "passed"})
    assert result["decision"] == "rejected"
    assert result["support_safety"]["critical_missed"] == 1
    assert result["support_safety"]["critical_recall"] == 0


def test_reconcile_safety_blocks_false_match(system):
    from model_training.cli.finetune.safety import reconcile_gate

    rows = [
        {"id": "a", "target": '{"decision":"mismatch","fields":["amount"]}'},
        {"id": "b", "target": '{"decision":"match","fields":[]}'},
    ]
    outputs = {"adapter": {"a": '{"decision":"match","fields":[]}', "b": rows[1]["target"]}}
    result = reconcile_gate(rows, outputs, {"decision": "passed"})
    assert result["decision"] == "rejected"
    assert result["reconcile_safety"]["false_matches"] == 1


def test_reconcile_messy_pack_is_valid(system):
    from model_training.eval import validate_rows

    for name in ("data.jsonl", "pilot.jsonl", "locked.jsonl"):
        rows = [json.loads(line) for line in Path("recipes/reconciliation-messy", name).read_text().splitlines()]
        validate_rows(rows, "json", single=(name == "locked.jsonl"))
        assert rows


def test_rollup_command(system):
    data = json.loads(invoke("rollup", "--json"))["data"]
    assert "attempts" in data and "investment_usd" in data
