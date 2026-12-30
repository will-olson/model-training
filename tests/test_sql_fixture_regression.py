"""Regression checks for SQL counterexamples in generated task packs."""

import hashlib
import json
import re
from pathlib import Path

import pytest

from codex.scripts import seven_task_jobs as gen
from model_training.backends.workers.bundler import bundle_worker
from model_training.eval import evaluate, validate_rows
from model_training.eval.task_graders import grade, validated_context
from model_training.eval.task_locked import prepare, score
from model_training.eval.validator import iter_rows


PACK = Path(__file__).resolve().parents[1] / "recipes" / "sql-query"


def answer(query):
    return json.dumps({"sql": query})


def assert_fixture_design(context, threshold):
    fixtures = context["fixtures"]
    assert [len(fixture["rows"]) for fixture in fixtures] == [3, 5, 2, 4]
    assert [sum(row[1] >= threshold for row in fixture["rows"]) for fixture in fixtures] == [2, 3, 0, 1]
    for fixture in (fixtures[0], fixtures[1], fixtures[3]):
        assert any(row[1] < threshold for row in fixture["rows"])
        assert any(row[1] >= threshold for row in fixture["rows"])
    assert all(row[1] < threshold for row in fixtures[2]["rows"])
    assert any(row[1] == threshold for row in fixtures[3]["rows"])


@pytest.mark.parametrize("variant", range(40))
def test_all_generated_query_types_reject_shortcuts(variant):
    prompt, target, context = gen.example("sql-query", "train", "org_123", variant)
    threshold = variant + 1
    assert f"amount at least {threshold}" in prompt
    assert_fixture_design(validated_context("sql", json.dumps(context)), threshold)
    sql = json.loads(target)["sql"]
    first_rows = context["fixtures"][0]["rows"]
    included = [row for row in first_rows if row[1] >= threshold]
    first_result = [
        sum(row[1] for row in included), max(row[1] for row in included),
        len(included), sum(row[2] for row in included),
    ][variant % 4]
    omitted = sql.rsplit(" WHERE ", 1)[0]
    exclusive = sql.replace(">=", ">")
    assert grade("sql-query", target, target, context)
    for wrong in (omitted, exclusive, "SELECT 3", f"SELECT {first_result}"):
        assert not grade("sql-query", answer(wrong), target, context), wrong


def test_all_persisted_fixtures_match_metadata_and_are_inconclusive():
    manifest = json.loads((PACK / "manifest.json").read_text())
    assert manifest["pilot_evidence_valid"] is False
    metadata = json.loads((PACK / "metadata.json").read_text())
    for filename in ("data.jsonl", "pilot.jsonl", "locked.jsonl"):
        for row in iter_rows(PACK / filename):
            threshold = int(re.search(r"amount at least (\d+)", row["prompt"])[1])
            context = validated_context("sql", row["context"])
            assert context == metadata[row["id"]]["context"]
            assert_fixture_design(context, threshold)


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_sql_metric_worker_and_locked_scorer_reject_shortcuts(backend):
    manifest_sha = hashlib.sha256((PACK / "manifest.json").read_bytes()).hexdigest()
    prepared = prepare(PACK, manifest_sha)
    # One locked row for each of SUM(amount), MAX(amount), COUNT and SUM(quantity).
    representatives = {}
    for row in prepared["rows"]:
        query = json.loads(row["target"])["sql"]
        operation = query.split(" FROM ", 1)[0]
        representatives.setdefault(operation, row)
    assert len(representatives) == 4
    rows = list(representatives.values())
    validate_rows(rows, "sql", single=True)
    namespace = {"__name__": "sql_fixture_regression"}
    exec(bundle_worker(backend=backend), namespace)
    for candidate in (
        {r["id"]: answer(json.loads(r["target"])["sql"].rsplit(" WHERE ", 1)[0]) for r in rows},
        {r["id"]: answer("SELECT 3") for r in rows},
        {r["id"]: answer(json.loads(r["target"])["sql"].replace(">=", ">")) for r in rows},
    ):
        expected = dict.fromkeys(candidate, 0)
        assert evaluate(rows, candidate, "sql") == expected
        assert namespace["evaluate"](rows, candidate, "sql") == expected
        report = score({**prepared, "rows": rows}, dict.fromkeys(candidate, "{}"), candidate)
        assert report["candidate"] == 0
        assert report["decision"] == "inconclusive"
    targets = {row["id"]: row["target"] for row in rows}
    assert all(evaluate(rows, targets, "sql").values())
    assert all(namespace["evaluate"](rows, targets, "sql").values())
