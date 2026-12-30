"""Numbered launcher and MCP parity without network or paid jobs."""

import json
import shlex
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from model_training.cli.main import app
from model_training.cli import menu
from model_training.guided import filtered_recipes
from model_training.mcp.server import create_mcp_server
from tests.conftest import build_test_service


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    svc, api = build_test_service(tmp_path)
    monkeypatch.setattr("model_training.cli.main._svc", lambda: svc)
    return svc, api


def test_non_terminal_help_and_menu_fail_closed(isolated):
    runner = CliRunner()
    result = runner.invoke(app, [])
    assert result.exit_code == 0 and "Usage:" in result.output
    result = runner.invoke(app, ["menu"], input="q\n")
    assert result.exit_code != 0 and "requires a terminal" in result.output


def test_menu_bad_input_back_quit_and_interrupt(isolated, monkeypatch):
    monkeypatch.setattr(menu, "is_terminal", lambda: True)
    runner = CliRunner()
    result = runner.invoke(app, [], input="invalid\n?\n2\nb\nq\n")
    assert result.exit_code == 0, result.output
    assert "Invalid selection" in result.output and "Choose a model" in result.output
    assert not isolated[1].canceled_jobs
    result = runner.invoke(app, ["menu"], input="2\nq\n")
    assert result.exit_code == 0 and "Error:" not in result.output
    monkeypatch.setattr(menu, "choose", lambda *args: (_ for _ in ()).throw(KeyboardInterrupt()))
    result = runner.invoke(app, ["menu"])
    assert result.exit_code == 0 and "Remote jobs continue" in result.output


def test_token_session_default_hidden_and_error_redacted(isolated, monkeypatch):
    svc, _ = isolated
    monkeypatch.setattr(menu, "is_terminal", lambda: True)
    secret = "unusual-token-not-matching-hf-regex"
    result = CliRunner().invoke(app, ["menu"], input=f"1\n{secret}\nn\nq\n")
    assert result.exit_code == 0 and secret not in result.output
    assert svc.auth.resolve_token() == (secret, "memory")
    assert not svc.auth.env_file.exists()
    help_text = CliRunner().invoke(app, ["auth", "set", "--help"]).output
    assert "--token " not in help_text
    def broken(*args, **kwargs):
        raise ValueError(f"request exposed {secret}")
    monkeypatch.setattr(svc, "auth_set", broken)
    result = CliRunner().invoke(app, ["auth", "set", "--token", secret])
    assert secret not in result.output and "Warning" in result.output


def test_filters_cli_mcp_same_and_no_registry_mutation(isolated):
    svc, _ = isolated
    before = len(svc.registry.get("stripe-invoices").presets)
    result = CliRunner().invoke(app, [
        "recipes", "list", "--model", "qwen-small", "--workflow", "stripe-invoices", "--json"
    ])
    assert result.exit_code == 0, result.output
    cli = json.loads(result.stdout)
    assert len(cli) == 1 and len(cli[0]["presets"]) == 2
    server = create_mcp_server(svc)
    mcp = server._tool_manager.get_tool("list_recipes").fn(
        model="qwen-small", workflow="stripe-invoices"
    )
    assert mcp == cli
    assert len(svc.registry.get("stripe-invoices").presets) == before
    assert filtered_recipes(svc, size="not-a-tier") == []


@pytest.mark.parametrize("workflow", [
    "sql-query", "api-request", "tool-router", "workflow-plan",
    "finance-formula", "clause-extract", "doc-to-json",
])
@pytest.mark.parametrize("size", ["quick", "pilot"])
def test_explicit_tier_filter_preserves_registry(isolated, workflow, size):
    svc, _ = isolated
    original = svc.registry.get(workflow)
    expected = [p.id for p in original.presets if p.tier == size]
    assert expected
    result = CliRunner().invoke(app, ["recipes", "list", "--workflow", workflow, "--size", size, "--json"])
    assert result.exit_code == 0, result.output
    cli = json.loads(result.stdout)
    assert [p["id"] for p in cli[0]["presets"]] == expected
    mcp = create_mcp_server(svc)._tool_manager.get_tool("list_recipes").fn(workflow=workflow, size=size)
    assert cli == mcp
    assert len(original.presets) > len(expected)


def test_mcp_heldout_score_uses_same_evaluator(isolated, monkeypatch):
    from pathlib import Path
    from model_training.eval import portfolio
    calls = []
    monkeypatch.setattr(portfolio, "prepare", lambda *args: calls.append(args) or "prepared")
    monkeypatch.setattr(portfolio, "adapter_config", lambda *args: calls.append(args))
    monkeypatch.setattr(portfolio, "score_files", lambda *args: {"result": "scored", "inputs": list(map(str, args))})
    tool = create_mcp_server(isolated[0])._tool_manager.get_tool("heldout_score").fn
    result = tool("manifest", "test", "train", "test-groups", "train-groups", "baseline", "candidate", "adapter")
    assert calls == [(Path("manifest"), Path("test"), Path("train"), Path("test-groups"), Path("train-groups")),
                     ("prepared", Path("adapter"))]
    assert result["inputs"] == ["prepared", "baseline", "candidate"]


def test_menu_validation_and_plan_commands_execute(isolated, monkeypatch):
    svc, _ = isolated
    monkeypatch.setattr(menu, "is_terminal", lambda: True)
    spec, preset = svc.registry.find_preset("qwen-small-stripe-invoices-quick")
    selections = iter(["validate", "quote", None])
    monkeypatch.setattr(menu, "choose", lambda *args: next(selections))
    from click.testing import CliRunner as ClickRunner
    import click
    @click.command()
    def run_page():
        menu.job_page(svc, spec, preset)
    result = ClickRunner().invoke(run_page)
    assert result.exit_code == 0, result.output
    commands = [shlex.split(line[2:]) for line in result.output.splitlines() if line.startswith("$ ")]
    assert len(commands) == 2
    for parts in commands:
        assert parts[:3] == ["uv", "run", "train"]
        replay = CliRunner().invoke(app, parts[3:])
        assert replay.exit_code == 0, replay.output


def test_paid_gate_requires_live_quote_and_exact_approval(isolated, monkeypatch):
    svc, _ = isolated
    svc.auth_set("example-secret", persist="memory")
    plan = svc.plan_job(preset_id="qwen-small-intent")
    _, preset = svc.registry.find_preset("qwen-small-intent")
    submitted = []
    monkeypatch.setattr(svc, "submit_job", lambda **kwargs: submitted.append(kwargs) or SimpleNamespace(run_id="test"))
    import click
    from click.testing import CliRunner as ClickRunner
    @click.command()
    def run_submit():
        menu._submit(svc, preset, plan)
    runner = ClickRunner()
    assert "No job submitted" in runner.invoke(run_submit, input="yes\n").output
    assert not submitted
    result = runner.invoke(run_submit, input=f"RUN {plan.plan_id}\n")
    assert result.exit_code == 0 and len(submitted) == 1
    assert submitted[0]["plan_id"] == submitted[0]["idempotency_key"] == plan.plan_id
    plan.quote.live = False
    assert "No job submitted" in runner.invoke(run_submit).output
    assert len(submitted) == 1
