"""Reproducibility, worker contracts, entity separation and offline graders."""

from collections import Counter
import hashlib
import json
import re

import pytest

from codex.scripts import seven_task_jobs as gen
from model_training.catalog import resolve
from model_training.eval import evaluate, load_rows, validate_rows
from model_training.eval.task_graders import grade
from model_training.eval.validator import iter_rows
from model_training.recipes import RecipeRegistry
from tests.conftest import build_test_service


ROOT = gen.ROOT / "recipes"


@pytest.mark.parametrize("task", gen.TASKS)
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
    groups = []
    for rows in partitions:
        extracted = [re.search(r"Organization: (org_\d{3})\.", row["prompt"])[1] for row in rows]
        assert all(metadata[row["id"]]["group"] == group for row, group in zip(rows, extracted))
        groups.append(set(extracted))
    assert len(groups[-1]) >= 40
    assert all(not a & b for i, a in enumerate(groups) for b in groups[i + 1:])
    assert len({row["id"] for rows in partitions for row in rows}) == sum(map(len, partitions))
    assert all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == sha
               for name, sha in manifest["sha256"].items())
    assert manifest["external_datasets"] == []
    assert manifest["pilot_evidence_valid"] is False
    assert "not independent" in manifest["grouping"]
    assert "not valid" in spec.note
    assert "not valid" in (folder / "README.md").read_text()
    oracle = json.loads((folder / "oracle.json").read_text())
    assert all(evaluate(quick, oracle, spec.metric).values())
    assert {p.model_id for p in spec.presets} == set(gen.TASKS[task][2])
    assert len(spec.presets) == 2 * len(gen.TASKS[task][2])
    for preset in spec.presets:
        profile, _ = resolve(registry, preset.model_id, preset.backend, preset.method)
        assert profile.id == preset.model_id
        assert preset.template == "chat"
        assert "not valid for pilot evidence" in preset.summary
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


@pytest.mark.parametrize("task", gen.TASKS)
def test_scenario_wording_does_not_encode_the_partition(task):
    # This intentionally demonstrates shared scenarios, not independence.
    # Changing only a partition must never introduce partition-specific text.
    for variant in (0, 1, 2, 3, 10, 39):
        examples = [gen.example(task, part, "org_123", variant) for part in gen.COUNTS]
        assert all(example == examples[0] for example in examples)
    for obsolete in ("Complete this exercise.", "Solve the following case.",
                     "Provide the requested result.", "Work out this example.",
                     "Respond to this scenario."):
        for filename in ("data.jsonl", "pilot.jsonl", "locked.jsonl"):
            assert obsolete not in (ROOT / task / filename).read_text()


@pytest.mark.parametrize("task", gen.TASKS)
def test_variant_range_is_not_a_partition_marker(task):
    # Every partition samples a common population rather than using a
    # split-specific numeric range. Entity membership is still deterministic.
    sampled = {
        part: {v for entity in names
               for v in gen.random.Random(f"seven-task-v2:{task}:{entity}").sample(
                   range(40), gen.COUNTS[part][1])}
        for part, names in gen.groups().items()
    }
    assert all(any(v >= 20 for v in variants) and any(v < 8 for v in variants)
               for variants in sampled.values())
    assert set.intersection(*sampled.values())


def test_all_presets_produce_valid_offline_plans(tmp_path, monkeypatch):
    service, api = build_test_service(tmp_path)
    monkeypatch.setattr(service.auth, "resolve_token", lambda: (None, "none"))
    for task in gen.TASKS:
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
    for task in gen.TASKS:
        for path in (ROOT / task).iterdir():
            assert (tmp_path / task / path.name).read_bytes() == path.read_bytes()
    with pytest.raises(FileExistsError):
        gen.build(tmp_path)
    gen.build(tmp_path, refresh=True)
    path = tmp_path / "sql-query" / "data.jsonl"
    path.write_text("user change")
    with pytest.raises(FileExistsError):
        gen.build(tmp_path, refresh=True)
    assert path.read_text() == "user change"


def test_sql_execution_accepts_equivalence_and_rejects_writes():
    prompt, target, context = gen.example("sql-query", "train", "org_123", 0)
    assert "org_123" in prompt
    assert grade("sql-query", '{"sql":"select sum(amount) from org_123 where amount >= 1"}', target, context)
    for query in ("DELETE FROM org_123", "SELECT 1; DROP TABLE org_123",
                  "ATTACH DATABASE ':memory:' AS evil", "SELECT load_extension('x')",
                  "WITH RECURSIVE x(a) AS (SELECT 1 UNION ALL SELECT a+1 FROM x) SELECT sum(a) FROM x"):
        assert not grade("sql-query", json.dumps({"sql": query}), target, context)
    assert not grade("sql-query", '{"sql":"SELECT 0"}', target, context)
    assert not grade("sql-query", '{"sql":"SELECT 0","sql":"SELECT 1"}', target, context)
    assert not grade("sql-query", target, target, {"fixtures": []})


def test_formula_execution_is_restricted_and_uses_multiple_tables():
    _, target, context = gen.example("finance-formula", "train", "org_123", 0)
    assert grade("finance-formula", '{"formula":"-cost + revenue"}', target, context)
    for formula in ("revenue + cost", "__import__('os').system('true')", "revenue ** 2",
                    "revenue / 0", "profit", "True", "0"):
        assert not grade("finance-formula", json.dumps({"formula": formula}), target, context)
    assert not grade("finance-formula", target, target, {"cases": []})


def test_structured_answers_are_type_strict():
    assert not grade("doc-to-json", '{"amount":true}', '{"amount":1}')
    assert not grade("api-request", '{"x":1,"x":1}', '{"x":1}')
    assert not grade("tool-router", '{"action":"refuse","extra":0}', '{"action":"refuse"}')
    assert not grade("clause-extract", '{"quote":"invented"}', '{"quote":null}')


@pytest.mark.parametrize("filename", ["data.jsonl", "pilot.jsonl", "locked.jsonl"])
def test_safety_and_exact_quotes_are_present(filename):
    router = list(iter_rows(ROOT / "tool-router" / filename))
    actions = Counter(json.loads(row["target"])["action"] for row in router if row["split"] == "eval")
    assert actions["call"] and actions["clarify"] and actions["refuse"]
    clauses = list(iter_rows(ROOT / "clause-extract" / filename))
    assert any(json.loads(row["target"])["quote"] is None for row in clauses)
    for row in clauses:
        quote = json.loads(row["target"])["quote"]
        assert quote is None or quote in row["prompt"]
