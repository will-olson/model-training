"""Reproducibility, worker contracts, family separation and offline graders."""

from collections import Counter
import hashlib
import json

import pytest

from codex.scripts import public_task_packs as public
from codex.scripts import seven_task_jobs as gen
from model_training.catalog import resolve
from model_training.eval import evaluate, load_rows, validate_rows
from model_training.eval.task_graders import grade
from model_training.eval.validator import iter_rows
from model_training.recipes import RecipeRegistry
from tests.conftest import build_test_service


ROOT = gen.ROOT / "recipes"
ALL_TASKS = tuple(gen.TASKS)


def _families(task, rows, metadata):
    if task in public.ATTRIBUTION:
        return {metadata[row["id"]]["family"] for row in rows}
    return {metadata[row["id"]]["group"] for row in rows}


@pytest.mark.parametrize("task", ALL_TASKS)
def test_packs_and_presets(task):
    registry = RecipeRegistry()
    spec = registry.get(task)
    folder = ROOT / task
    metadata = json.loads((folder / "metadata.json").read_text())
    manifest = json.loads((folder / "manifest.json").read_text())
    quick = load_rows(folder / "data.jsonl", spec.metric)
    pilot = load_rows(folder / "pilot.jsonl", spec.metric)
    locked = list(iter_rows(folder / "locked.jsonl"))
    validate_rows(locked, spec.metric, single=True)
    assert Counter(row["split"] for row in quick) == {"train": 64, "eval": 32}
    assert Counter(row["split"] for row in pilot) == {"train": 1200, "eval": 160}
    assert len(locked) == 200
    partitions = [
        [r for r in quick if r["split"] == "train"],
        [r for r in quick if r["split"] == "eval"],
        [r for r in pilot if r["split"] == "train"],
        [r for r in pilot if r["split"] == "eval"],
        locked,
    ]
    groups = [_families(task, rows, metadata) for rows in partitions]
    assert len(groups[-1]) >= 40
    assert all(not a & b for i, a in enumerate(groups) for b in groups[i + 1:])
    assert len({row["id"] for rows in partitions for row in rows}) == sum(map(len, partitions))
    assert all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == sha
               for name, sha in manifest["sha256"].items())
    assert manifest["pilot_evidence_valid"] is True
    if task in public.ATTRIBUTION:
        assert manifest["external_datasets"] == [public.ATTRIBUTION[task]["name"]]
        assert public.ATTRIBUTION[task]["license"] in spec.note
    else:
        assert manifest["external_datasets"] == []
        assert manifest["version"] == "seven-task-v2"
    oracle = json.loads((folder / "oracle.json").read_text())
    assert all(evaluate(quick, oracle, spec.metric).values())
    assert {p.model_id for p in spec.presets} == set(gen.TASKS[task][2])
    assert len(spec.presets) == 2 * len(gen.TASKS[task][2])
    for preset in spec.presets:
        profile, _ = resolve(registry, preset.model_id, preset.backend, preset.method)
        assert profile.id == preset.model_id
        assert preset.template == "chat"
        assert preset.dataset == ("data.jsonl" if preset.id.endswith("-quick") else "pilot.jsonl")
    for row in quick + pilot + locked:
        assert len(row["prompt"].encode()) + len(row["target"].encode()) + 64 < 1024
        assert len(row["target"].encode()) + 1 <= 128
        assert grade(task, row["target"], row["target"], metadata[row["id"]]["context"])
        assert not grade(task, "{}", row["target"], metadata[row["id"]]["context"])


def test_exact_pairing_count():
    assert sum(len(value[2]) for value in gen.TASKS.values()) == 14
    assert Counter(m for value in gen.TASKS.values() for m in value[2]) == {
        "qwen-small": 2, "qwen": 2, "llama": 2, "liquid": 2,
        "nemotron": 2, "mistral": 2, "orchestrator": 2,
    }


@pytest.mark.parametrize("task", gen.SYNTHETIC)
def test_synthetic_templates_do_not_cross_partitions(task):
    parts = {part: {gen.skeleton(gen.example(task, part, entity, 0)[0]) for entity in names}
             for part, names in gen.groups().items()}
    assert all(not a & b for i, a in enumerate(parts.values()) for b in list(parts.values())[i + 1:])


def test_all_presets_produce_valid_offline_plans(tmp_path, monkeypatch):
    service, api = build_test_service(tmp_path)
    monkeypatch.setattr(service.auth, "resolve_token", lambda: (None, "none"))
    for task in ALL_TASKS:
        for preset in service.registry.get(task).presets:
            plan = service.plan_job(preset_id=preset.id)
            assert plan.recipe == task
            assert plan.metric == {"sql-query": "sql", "finance-formula": "formula"}.get(task, "json")
            assert plan.manifest["settings"]["model_id"] == preset.model_id
            assert plan.manifest["settings"]["template"] == "chat"
            assert (plan.train_rows, plan.eval_rows) == (
                (64, 32) if preset.id.endswith("-quick") else (1200, 160)
            )
            assert plan.quote.within_budget
    assert not api.submitted_jobs


def test_reproducibility_and_overwrite_guard(tmp_path):
    gen.build(tmp_path)
    for task in gen.SYNTHETIC:
        for path in (ROOT / task).iterdir():
            if path.is_file():
                assert (tmp_path / task / path.name).read_bytes() == path.read_bytes()
    with pytest.raises(FileExistsError):
        gen.build(tmp_path)
    gen.build(tmp_path, refresh=True)
    path = tmp_path / "api-request" / "data.jsonl"
    path.write_text("user change")
    with pytest.raises(FileExistsError):
        gen.build(tmp_path, refresh=True)
    assert path.read_text() == "user change"


def test_formula_execution_is_restricted_and_uses_multiple_tables():
    _, target, context = gen.example("finance-formula", "train", gen.groups()["train"][0], 0)
    formula = json.loads(target)["formula"]
    swapped = formula.replace("income", "TMP").replace("spend", "income").replace("TMP", "spend")
    assert grade("finance-formula", json.dumps({"formula": formula.replace(" - ", " - ")}), target, context)
    for bad in (swapped, "__import__('os').system('true')", f"{formula} ** 2",
                f"{formula} / 0", "profit", "True", "0"):
        assert not grade("finance-formula", json.dumps({"formula": bad}), target, context)
    assert not grade("finance-formula", target, target, {"cases": []})


def test_structured_answers_are_type_strict():
    assert not grade("doc-to-json", '{"amount":true}', '{"amount":1}')
    assert not grade("api-request", '{"x":1,"x":1}', '{"x":1}')
    assert not grade("tool-router", '{"action":"refuse","extra":0}', '{"action":"refuse"}')
    assert not grade("clause-extract", '{"quotes":["invented"]}', '{"quotes":[]}')


@pytest.mark.parametrize("filename", ["data.jsonl", "pilot.jsonl", "locked.jsonl"])
def test_safety_and_exact_quotes_are_present(filename):
    router = list(iter_rows(ROOT / "tool-router" / filename))
    actions = Counter(json.loads(row["target"])["action"] for row in router if row["split"] == "eval")
    assert actions["call"] and actions["clarify"] and actions["refuse"]
    clauses = list(iter_rows(ROOT / "clause-extract" / filename))
    assert any(json.loads(row["target"])["quotes"] == [] for row in clauses)
    for row in clauses:
        for quote in json.loads(row["target"])["quotes"]:
            assert quote in row["prompt"]
