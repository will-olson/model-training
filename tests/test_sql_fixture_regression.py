"""Regression checks for public SQL execution fixtures."""

import hashlib
import json
from pathlib import Path

import pytest

from model_training.backends.workers.bundler import bundle_worker
from model_training.eval import evaluate, validate_rows
from model_training.eval.task_graders import grade, validated_context
from model_training.eval.task_locked import prepare, score
from model_training.eval.validator import iter_rows


PACK = Path(__file__).resolve().parents[1] / "recipes" / "sql-query"


def answer(query):
    return json.dumps({"sql": query})


def test_all_persisted_fixtures_match_metadata_and_execute():
    manifest = json.loads((PACK / "manifest.json").read_text())
    assert manifest["pilot_evidence_valid"] is True
    assert manifest["version"] == "public-task-v1"
    metadata = json.loads((PACK / "metadata.json").read_text())
    for filename in ("data.jsonl", "pilot.jsonl", "locked.jsonl"):
        for row in iter_rows(PACK / filename):
            context = validated_context("sql", row["context"])
            assert context == metadata[row["id"]]["context"]
            assert grade("sql-query", row["target"], row["target"], context)
            table = context["fixtures"][0]["tables"][0]["name"]
            assert not grade("sql-query", answer(f"DROP TABLE {table}"), row["target"], context)


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_sql_metric_worker_and_locked_scorer_reject_shortcuts(backend):
    manifest_sha = hashlib.sha256((PACK / "manifest.json").read_bytes()).hexdigest()
    prepared = prepare(PACK, manifest_sha)
    rows = prepared["rows"][:8]
    validate_rows(rows, "sql", single=True)
    namespace = {"__name__": "sql_fixture_regression"}
    exec(bundle_worker(backend=backend), namespace)
    candidate = {r["id"]: answer("SELECT 999999") for r in rows}
    expected = dict.fromkeys(candidate, 0)
    assert evaluate(rows, candidate, "sql") == expected
    assert namespace["evaluate"](rows, candidate, "sql") == expected
    report = score({**prepared, "rows": rows, "selection_ids": prepared["selection_ids"]},
                   dict.fromkeys(candidate, "{}"), candidate)
    assert report["candidate"] == 0
    assert report["decision"] == "inconclusive"
    targets = {row["id"]: row["target"] for row in rows}
    assert all(evaluate(rows, targets, "sql").values())
    assert all(namespace["evaluate"](rows, targets, "sql").values())
