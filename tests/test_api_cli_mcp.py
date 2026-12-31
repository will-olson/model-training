"""Integration tests for FastAPI REST+SSE endpoints, Typer CLI --json contracts, and MCP server."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from model_training.api import create_app
from model_training.cli.main import app as cli_app
from model_training.mcp import create_mcp_server
from tests.conftest import build_test_service


def test_fastapi_endpoints_security_and_sse(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)

    svc, fake = build_test_service(tmp_path)
    app = create_app(svc)
    client = TestClient(app)

    # Static SPA & assets served
    assert client.get("/").status_code == 200
    assert "model-training" in client.get("/").text
    assert client.get("/styles.css").status_code == 200
    assert client.get("/app.js").status_code == 200
    assert client.get("/stanford.js").status_code == 200
    assert client.get("/stanford.css").status_code == 200
    assert client.get("/evaluate.js").status_code == 200
    assert client.get("/quick.js").status_code == 200
    assert client.get("/api.js").status_code == 200
    assert client.get("/assets/qwen-color.svg").status_code == 200

    # Loopback security guard rejects cross-origin mutation and foreign host
    assert client.get("/api/v1/health", headers={"Host": "evil.example.com"}).status_code == 403
    assert (
        client.post(
            "/api/v1/auth/token",
            json={"token": "hf_abc1234567890", "persist": "memory"},
            headers={"Origin": "https://evil.example.com"},
        ).status_code
        == 403
    )

    # Auth status -> connect -> unlocked
    assert client.get("/api/v1/auth/status").json()["authenticated"] is False
    res = client.post(
        "/api/v1/auth/token",
        json={"token": "hf_validtoken12345678", "persist": "memory", "verify": True},
    )
    assert res.status_code == 200
    assert res.json()["username"] == "tester"

    # Recipes & samples
    recipes = client.get("/api/v1/recipes").json()
    assert {"qwen","nemotron","llama","liquid","inkling","intent","tools","invoice"} <= {r["key"] for r in recipes}
    samples = client.get("/api/v1/recipes/qwen/samples?limit=5").json()
    assert len(samples["rows"]) == 5

    # Inline data validation
    val = client.post(
        "/api/v1/data/validate",
        json={
            "recipe": "llama",
            "method": "lora",
            "content": '{"id":"1","split":"train","prompt":"A","target":"billing"}\n{"id":"2","split":"eval","prompt":"B","target":"access"}\n',
            "filename": "custom.jsonl",
        },
    ).json()
    assert val["valid"] is True and val["train_rows"] == 1 and val["eval_rows"] == 1

    # Plan job
    plan = client.post("/api/v1/jobs/plan", json={"preset_id": "qwen-lora-quick"}).json()
    assert plan["quote"]["live"] is True
    assert "--paid" in plan["paid_cli_command"]

    # Run requires paid=true
    assert client.post("/api/v1/jobs/run", json={"preset_id": "qwen-lora-quick", "paid": False}).status_code == 403

    # Paid run + SSE log stream + export + report
    run = client.post(
        "/api/v1/jobs/run",
        json={"preset_id": "qwen-lora-quick", "paid": True, "plan_id": plan["plan_id"], "idempotency_key": "api-run-1"},
    ).json()
    run_id = run["run_id"]
    assert len(client.get("/api/v1/jobs").json()) == 1

    sse = client.get(f"/api/v1/jobs/{run_id}/logs/stream")
    assert sse.status_code == 200
    assert "Measuring baseline" in sse.text
    assert "hf_SuperSecretToken" not in sse.text
    assert "event: done" in sse.text

    exp = client.post(f"/api/v1/jobs/{run_id}/export")
    assert exp.status_code == 200
    rep = client.get(f"/api/v1/jobs/{run_id}/report")
    assert rep.status_code == 200 and rep.json()["gain"] == 0.5

    # Built-in sample report
    assert client.get("/api/v1/eval/example-report").status_code == 200

    # FineTune v1.3.1 shared catalog and evaluation-only routes
    catalog = client.get("/api/v1/finetune/catalog").json()
    assert catalog["version"] == "1.3.1"
    assert {t["key"] for t in catalog["tasks"]} == {
        "sql", "tools", "clauses", "support", "reconcile", "sdk", "lecture-advisor", "reconcile-evidence"
    }
    ergo = [
        o for t in catalog["tasks"] for o in t["offers"] if o["model"] == "ergo"
    ]
    assert ergo and all(o["capability"] == "evaluate" for o in ergo)
    assert all(o["preset"] is None for o in ergo)
    info = client.get("/api/v1/finetune/evaluate/lecture-advisor/ergo").json()
    assert info["capability"] == "evaluate"
    assert info["repo"] == "Amazon-FMR/Ergo"
    assert client.get("/api/v1/finetune/evaluate/sql/ergo").status_code == 404


def test_cli_json_contracts(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)

    svc, _ = build_test_service(tmp_path)
    monkeypatch.setattr("model_training.cli.main.get_service", lambda: svc)

    runner = CliRunner()

    r_list = runner.invoke(cli_app, ["recipes", "list", "--trainable-only", "--json"])
    assert r_list.exit_code == 0
    assert len(json.loads(r_list.stdout)) >= 4

    r_val = runner.invoke(cli_app, ["data", "validate", "--recipe", "nemotron", "--json"])
    assert r_val.exit_code == 0
    assert json.loads(r_val.stdout)["valid"] is True

    r_plan = runner.invoke(cli_app, ["jobs", "plan", "--preset", "nemotron-lora-crm", "--json"])
    assert r_plan.exit_code == 0
    assert json.loads(r_plan.stdout)["recipe"] == "nemotron"

    # Non-interactive token set via stdin
    r_auth = runner.invoke(
        cli_app,
        ["auth", "set", "--stdin", "--persist", "memory", "--json"],
        input="hf_clitoken1234567890",
    )
    assert r_auth.exit_code == 0
    assert json.loads(r_auth.stdout)["username"] == "tester"

    # Paid run via CLI
    r_run = runner.invoke(
        cli_app,
        ["jobs", "run", "--preset", "qwen-lora-quick", "--paid", "--plan-id", svc.plan_job(preset_id="qwen-lora-quick").plan_id, "--idempotency-key", "cli-1", "--json"],
    )
    assert r_run.exit_code == 0
    run_id = json.loads(r_run.stdout)["run_id"]

    r_jobs = runner.invoke(cli_app, ["jobs", "list", "--json"])
    assert r_jobs.exit_code == 0
    assert any(j["run_id"] == run_id for j in json.loads(r_jobs.stdout))

    # Offline score
    r_score = runner.invoke(
        cli_app,
        ["eval", "score", "nemotron", "examples/after.json", "--baseline", "examples/before.json"],
    )
    assert r_score.exit_code == 0
    assert "gain" in json.loads(r_score.stdout)

    r_finetune = runner.invoke(cli_app, ["finetune", "--json"])
    assert r_finetune.exit_code == 0
    payload = json.loads(r_finetune.stdout)
    assert {t["key"] for t in payload["tasks"]} == {
        "sql", "tools", "clauses", "support", "reconcile", "sdk", "lecture-advisor", "reconcile-evidence"
    }

    r_filtered = runner.invoke(
        cli_app, ["finetune", "--task", "lecture-advisor", "--capability", "evaluate", "--json"]
    )
    assert r_filtered.exit_code == 0
    filtered = json.loads(r_filtered.stdout)
    assert len(filtered["tasks"]) == 1
    assert {o["model"] for o in filtered["tasks"][0]["offers"]} == {"ergo", "inkling"}


def test_mcp_server_tools(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)

    svc, _ = build_test_service(tmp_path)
    svc.auth_set("hf_mcptoken1234567890", persist="memory", verify=True)
    mcp = create_mcp_server(svc)

    tool_names = {t.name for t in mcp._tool_manager.list_tools()}
    expected = {
        "auth_status",
        "list_recipes",
        "validate_dataset",
        "plan_job",
        "submit_job",
        "list_jobs",
        "job_status",
        "job_logs",
        "cancel_job",
        "export_job",
        "replay_demo",
        "job_evidence",
        "score_predictions",
        "run_smoke",
        "finetune_catalog",
        "evaluate_external",
    }
    assert expected <= tool_names

    catalog = mcp._tool_manager.get_tool("finetune_catalog").fn()
    assert catalog["version"] == "1.3.1"
    ergo = [
        o for t in catalog["tasks"] for o in t["offers"] if o["model"] == "ergo"
    ]
    assert ergo and all(o["capability"] == "evaluate" for o in ergo)
    external = mcp._tool_manager.get_tool("evaluate_external").fn("lecture-advisor", "ergo")
    assert external["capability"] == "evaluate"
