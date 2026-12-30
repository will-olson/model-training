import json
import hashlib
from pathlib import Path

import pytest

from model_training.eval import evaluate, validate_rows
from model_training.backends.workers.bundler import bundle_worker
from model_training.eval.task_locked import prepare, score


ROOT = Path(__file__).resolve().parents[1]


def test_sql_metric_scores_equivalent_queries_using_trusted_fixtures():
    context = {"fixtures": [{"table": "sales", "rows": [["a", 9, 1], ["b", 4, 2]]},
                            {"table": "sales", "rows": [["x", 2, 1], ["y", 1, 2]]}]}
    row = {"id": "test", "split": "eval", "prompt": "Sum amounts",
           "target": '{"sql":"SELECT SUM(amount) FROM sales"}',
           "context": json.dumps(context)}
    validate_rows([row], "sql", single=True)
    assert evaluate([row], {"test": '{"sql":"select sum(amount) from sales"}'}, "sql") == {"test": 1}
    assert evaluate([row], {"test": '{"sql":"DROP TABLE sales"}'}, "sql") == {"test": 0}


def test_formula_metric_scores_equivalent_expressions():
    row = {"id": "test", "split": "eval", "prompt": "Compute profit",
           "target": '{"formula":"revenue - cost"}',
           "context": json.dumps({"cases": [{"revenue": 10, "cost": 4}, {"revenue": 20, "cost": 3}]})}
    validate_rows([row], "formula", single=True)
    assert evaluate([row], {"test": '{"formula":"-cost + revenue"}'}, "formula") == {"test": 1}
    assert evaluate([row], {"test": '{"formula":"__import__(\\"os\\")"}'}, "formula") == {"test": 0}


@pytest.mark.parametrize("backend", ["peft", "trl"])
@pytest.mark.parametrize("task,metric,key,alternative", [
    ("sql-query", "sql", "sql", lambda expression: expression + " "),
    ("finance-formula", "formula", "formula", lambda expression: f"({expression}) + 0"),
])
def test_pack_worker_and_locked_grader_agree(backend, task, metric, key, alternative):
    folder = ROOT / "recipes" / task
    prepared = prepare(folder, hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest())
    rows = prepared["rows"][:8]
    predictions = {
        row["id"]: json.dumps({key: alternative(json.loads(row["target"])[key])})
        for row in rows
    }
    namespace = {"__name__": "metric_parity_test"}
    exec(bundle_worker(backend=backend), namespace)
    validate_rows(rows, metric, single=True)
    assert evaluate(rows, predictions, metric) == namespace["evaluate"](rows, predictions, metric)
    assert all(evaluate(rows, predictions, metric).values())
    small_pack = {**prepared, "rows": rows}
    report = score(small_pack, dict.fromkeys(predictions, "{}"), predictions)
    assert report["candidate"] == 1
    assert report["decision"] == "inconclusive"
    assert all(json.loads(row["context"]) == prepared["metadata"][row["id"]]["context"] for row in rows)


@pytest.mark.parametrize("metric,context,target", [
    ("sql", '{"fixtures":[]}', '{"sql":"SELECT 1"}'),
    ("sql", '{"fixtures":[{"table":"x","rows":[["a",1,2]]},{"table":"x","rows":[["a",1,2]]}]}',
     '{"sql":"SELECT 1"}'),
    ("sql", '{"fixtures":[{"table":"x","rows":[["a",1,2]]},{"table":"x","rows":[["b",2,3]]}]}',
     '{"sql":"DROP TABLE x"}'),
    ("formula", '{"cases":[]}', '{"formula":"1"}'),
    ("formula", '{"cases":[{"x":1},{"x":1}]}', '{"formula":"x"}'),
    ("formula", '{"cases":[{"x":1},{"x":2}]}', '{"formula":"x/0"}'),
    ("formula", '{"cases":[{"x":1},{"x":2}],"cases":[{"x":3}]}', '{"formula":"x"}'),
])
def test_validator_rejects_bad_fixtures_and_targets(metric, context, target):
    row = {"id": "test", "split": "eval", "prompt": "Example", "target": target, "context": context}
    with pytest.raises(ValueError):
        validate_rows([row], metric, single=True)
    assert evaluate([row], {"test": target}, metric) == {"test": 0}


def test_missing_context_fails_closed():
    row = {"id": "test", "split": "eval", "prompt": "Example", "target": '{"sql":"SELECT 1"}'}
    with pytest.raises(ValueError):
        validate_rows([row], "sql", single=True)
    assert evaluate([row], {"test": row["target"]}, "sql") == {"test": 0}


def test_frozen_metadata_must_match_embedded_fixtures(tmp_path):
    source = ROOT / "recipes" / "sql-query"
    pack = tmp_path / "sql-query"
    pack.mkdir()
    for name in ("manifest.json", "pilot.jsonl", "locked.jsonl", "metadata.json"):
        (pack / name).write_bytes((source / name).read_bytes())
    rows = [json.loads(line) for line in (pack / "locked.jsonl").read_text().splitlines()]
    context = json.loads(rows[0]["context"])
    target = context["fixtures"][0]
    if "rows" in target:
        target["rows"][0][1] += 1
    else:
        target["tables"][0]["rows"][0][0] = "changed" if isinstance(target["tables"][0]["rows"][0][0], str) else target["tables"][0]["rows"][0][0] + 1
    rows[0]["context"] = json.dumps(context)
    (pack / "locked.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    manifest = json.loads((pack / "manifest.json").read_text())
    manifest["sha256"]["locked.jsonl"] = hashlib.sha256((pack / "locked.jsonl").read_bytes()).hexdigest()
    (pack / "manifest.json").write_text(json.dumps(manifest))
    checksum = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="context differs"):
        prepare(pack, checksum)


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_bundled_sql_rejects_writes_extensions_and_unbounded_recursion(backend):
    folder = ROOT / "recipes" / "sql-query"
    row = json.loads((folder / "data.jsonl").read_text().splitlines()[-1])
    fixture = json.loads(row["context"])["fixtures"][0]
    table = fixture["table"] if "table" in fixture else fixture["tables"][0]["name"]
    namespace = {"__name__": "metric_parity_test"}
    exec(bundle_worker(backend=backend), namespace)
    for query in (f"DROP TABLE {table}", "SELECT load_extension('x')",
                  "WITH RECURSIVE t(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM t) SELECT SUM(x) FROM t"):
        prediction = {row["id"]: json.dumps({"sql": query})}
        assert evaluate([row], prediction, "sql") == namespace["evaluate"]([row], prediction, "sql") == {row["id"]: 0}


JSON_TASKS = ("api-request", "tool-router", "workflow-plan", "clause-extract", "doc-to-json")
JSON_CASES = [
    ('{"a":1,"b":{"c":[true,null,"x"]}}', '{ "b": {"c": [true, null, "x"]}, "a": 1 }', 1),
    ('{"x":true}', '{"x":1}', 0),
    ('{"x":1}', '{"x":true}', 0),
    ('{"x":1}', '{"x":1.0}', 0),
    ('{"x":1.0}', '{"x":1e0}', 1),
    ('{"text":"a"}', r'{"text":"\u0061"}', 1),
    ('{"x":-0.0}', '{"x":0.0}', 0),
    ('{"x":0}', '{"x":-0}', 1),
    ('{"x":{"y":2}}', '{"x":{"y":2,"y":2}}', 0),
    ('{"x":[1,2]}', '{"x":[2,1]}', 0),
    ('{"x":[{"v":false},3]}', '{"x":[{"v":0},3]}', 0),
    ('{"x":1}', '{"x":1,"x":1}', 0),
    ('{"x":1}', '{"x":NaN}', 0),
    ('{"x":1}', '{"x":Infinity}', 0),
    ('{"x":1}', '{"x":-Infinity}', 0),
    ('{"x":1}', '{"x":1e309}', 0),
    ('{"x":1}', '{"x":1} trailing', 0),
    ('{"x":1}', '[{"x":1}]', 0),
    ('{"x":1}', '{"x":1}' + " " * (8192 - len('{"x":1}')), 1),
    ('{"x":1}', '{"x":1}' + " " * 8192, 0),
    ('{"x":1}', "", 0),
]


@pytest.mark.parametrize("backend", ["peft", "trl"])
@pytest.mark.parametrize("task", JSON_TASKS)
def test_json_task_worker_locked_and_local_parity(backend, task):
    folder = ROOT / "recipes" / task
    prepared = prepare(folder, hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest())
    namespace = {"__name__": "metric_parity_test"}
    exec(bundle_worker(backend=backend), namespace)
    original = prepared["rows"][0]
    for target, prediction, expected in JSON_CASES:
        row = {**original, "target": target}
        predictions = {row["id"]: prediction}
        actual = evaluate([row], predictions, "json")[row["id"]]
        bundled = namespace["evaluate"]([row], predictions, "json")[row["id"]]
        locked = score({**prepared, "rows": [row]}, predictions, predictions)["candidate"]
        assert actual == bundled == locked == expected, (task, target, prediction[:80])


@pytest.mark.parametrize("target", [
    '{"x":NaN}', '{"x":Infinity}', '{"x":1e309}', '{"x":1,"x":1}',
])
def test_json_reference_validation_rejects_nonfinite_and_duplicates(target):
    row = {"id": "test", "split": "eval", "prompt": "Example", "target": target}
    with pytest.raises(ValueError):
        validate_rows([row], "json", single=True)
    assert evaluate([row], {"test": target}, "json") == {"test": 0}


def test_locked_json_tasks_reject_non_object_references(tmp_path):
    source = ROOT / "recipes" / "api-request"
    pack = tmp_path / "api-request"
    pack.mkdir()
    for name in ("manifest.json", "pilot.jsonl", "locked.jsonl", "metadata.json"):
        (pack / name).write_bytes((source / name).read_bytes())
    rows = [json.loads(line) for line in (pack / "locked.jsonl").read_text().splitlines()]
    rows[0]["target"] = "[]"
    (pack / "locked.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    manifest = json.loads((pack / "manifest.json").read_text())
    manifest["sha256"]["locked.jsonl"] = hashlib.sha256((pack / "locked.jsonl").read_bytes()).hexdigest()
    (pack / "manifest.json").write_text(json.dumps(manifest))
    checksum = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="references must be objects"):
        prepare(pack, checksum)
