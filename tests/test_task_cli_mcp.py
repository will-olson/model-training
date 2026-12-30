"""Exercise seven-task CLI and MCP parity using local synthetic fixtures only."""

import hashlib
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.main import app
from model_training.eval.task_locked import TASKS
from model_training.mcp.server import create_mcp_server
from tests.conftest import build_test_service

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("task", sorted(TASKS))
def test_real_task_selection_and_locked_score_parity(task, tmp_path):
    pack = ROOT / "recipes" / task
    digest = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    selection_rows = [json.loads(line) for line in (pack / "pilot.jsonl").read_text().splitlines()]
    locked_rows = [json.loads(line) for line in (pack / "locked.jsonl").read_text().splitlines()]
    selection = {row["id"]: row["target"] for row in selection_rows if row["split"] == "eval"}
    locked = {row["id"]: row["target"] for row in locked_rows}
    selections = tmp_path / "selection.json"
    baseline = tmp_path / "before.json"
    candidate = tmp_path / "after.json"
    selections.write_text(json.dumps({"good": selection, "bad": dict.fromkeys(selection, "{}")}))
    baseline.write_text(json.dumps(dict.fromkeys(locked, "{}")))
    candidate.write_text(json.dumps(locked))
    svc, api = build_test_service(tmp_path)
    mcp = create_mcp_server(svc)

    args = ["--pack", str(pack), "--manifest-sha256", digest]
    selection_result = CliRunner().invoke(app, [
        "eval", "task-select-baseline", *args, "--predictions", str(selections), "--json"
    ])
    assert selection_result.exit_code == 0, selection_result.output
    selected = json.loads(selection_result.stdout)
    tool = mcp._tool_manager.get_tool("task_select_baseline").fn
    assert selected == tool(str(pack), digest, str(selections))
    assert selected["selected"] == "good" and selected["n"] == 160
    assert any("unverified" in warning for warning in selected["warnings"])

    score_result = CliRunner().invoke(app, [
        "eval", "task-locked-score", *args, "--baseline", str(baseline),
        "--candidate", str(candidate), "--json"
    ])
    assert score_result.exit_code == 0, score_result.output
    report = json.loads(score_result.stdout)
    tool = mcp._tool_manager.get_tool("task_locked_score").fn
    assert report == tool(str(pack), digest, str(baseline), str(candidate))
    assert report["decision"] == "inconclusive" and report["n"] == 200
    assert any("unverified" in warning for warning in report["warnings"])
    selection_path = tmp_path / "selection-report.json"
    selection_path.write_text(json.dumps(selected))
    passed = CliRunner().invoke(app, [
        "eval", "task-locked-score", *args, "--baseline", str(baseline),
        "--candidate", str(candidate), "--baseline-selection", str(selection_path), "--json"
    ])
    assert passed.exit_code == 0, passed.output
    scored = json.loads(passed.stdout)
    locked_tool = mcp._tool_manager.get_tool("task_locked_score").fn
    assert scored == locked_tool(str(pack), digest, str(baseline), str(candidate), str(selection_path))
    assert scored["decision"] == "passed"
    assert not api.submitted_jobs


@pytest.mark.parametrize("operation", ["task-select-baseline", "task-locked-score"])
def test_invalid_manifest_is_rejected_by_both_interfaces(operation, tmp_path):
    pack = ROOT / "recipes" / "sql-query"
    file = tmp_path / "predictions.json"
    file.write_text('{"one": {}, "two": {}}')
    svc, _ = build_test_service(tmp_path)
    tools = create_mcp_server(svc)._tool_manager
    if operation == "task-select-baseline":
        extra = ["--predictions", str(file)]
        invoke = lambda: tools.get_tool("task_select_baseline").fn(str(pack), "0" * 64, str(file))
    else:
        extra = ["--baseline", str(file), "--candidate", str(file)]
        invoke = lambda: tools.get_tool("task_locked_score").fn(str(pack), "0" * 64, str(file), str(file))
    result = CliRunner().invoke(app, [
        "eval", operation, "--pack", str(pack), "--manifest-sha256", "0" * 64, *extra, "--json"
    ])
    assert result.exit_code != 0
    assert "checksum mismatch" in json.loads(result.stderr)["error"]
    with pytest.raises(ValueError, match="checksum mismatch"):
        invoke()


def test_duplicate_prediction_keys_fail_closed(tmp_path):
    pack = ROOT / "recipes" / "sql-query"
    digest = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    file = tmp_path / "predictions.json"
    file.write_text('{"same": {}, "same": {}}')
    result = CliRunner().invoke(app, [
        "eval", "task-select-baseline", "--pack", str(pack), "--manifest-sha256", digest,
        "--predictions", str(file), "--json"
    ])
    assert result.exit_code != 0 and "Duplicate JSON key" in json.loads(result.stderr)["error"]
    svc, _ = build_test_service(tmp_path)
    tool = create_mcp_server(svc)._tool_manager.get_tool("task_select_baseline").fn
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        tool(str(pack), digest, str(file))
