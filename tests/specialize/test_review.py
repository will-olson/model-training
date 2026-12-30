import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.specialize import app
from model_training.eval import paired
from tests.conftest import build_test_service
from tests.test_recommended_cli import RecommendedHub


def invoke(*args, stdin=""):
    return CliRunner().invoke(app.app, list(args), input=stdin, catch_exceptions=False)


@pytest.fixture
def exported(tmp_path, monkeypatch):
    svc, _api = build_test_service(tmp_path, RecommendedHub())
    svc.auth_set("hf_guidedcli1234567890", persist="memory")
    preset = "orchestrator-tool-router-quick"
    plan = svc.plan_job(preset_id=preset)
    run = svc.submit_job(
        preset_id=preset, plan_id=plan.plan_id, paid=True, idempotency_key="test"
    )
    exported = svc.export_run(run.run_id)
    monkeypatch.setattr(app, "get_service", lambda: svc)

    def forbidden(*a, **kw):
        pytest.fail("Review attempted remote access")

    monkeypatch.setattr(svc.auth, "get_api", forbidden)
    monkeypatch.setattr(svc.auth, "resolve_token", forbidden)
    return exported


def test_inspect(exported):
    key = exported.run_id
    result = json.loads(invoke("result", key, "--json").stdout)
    assert result["ok"], result
    data = result["data"]
    assert data["examples_verified"]
    assert data["counts"] == {
        "both-right": 4,
        "regressed": 1,
        "improved": 27,
        "both-wrong": 0,
    }
    assert data["groups"]["call"]["n"] == 16
    filtered = json.loads(
        invoke("cases", key, "--filter", "regressed", "--json").stdout
    )["data"]
    assert len(filtered) == 1 and filtered[0]["reference"]
    assert json.loads(invoke("runs", "--json").stdout)["data"][0]["run_id"] == key
    preview = invoke("challenge", key, "--preview", "--json")
    assert len(json.loads(preview.stdout)["data"]) == 24


def test_legacy_perfect(exported):
    path = Path(exported.report_path)
    (path.parent / ".export.json").unlink()
    raw = json.loads(path.read_text())
    raw.update(paired(dict.fromkeys(raw["by_id"], 0), dict.fromkeys(raw["by_id"], 1)))
    path.write_text(json.dumps(raw))
    out = invoke("result", exported.run_id)
    assert "0/32 → 32/32" in out.stdout
    assert "No spread" in out.stdout


@pytest.mark.parametrize("width", [40, 60, 80, 120])
def test_home(exported, monkeypatch, width):
    monkeypatch.setenv("COLUMNS", str(width))
    monkeypatch.setattr(app, "terminal", lambda: True)
    out = invoke(stdin="\n1\nb\nb\nq\n")
    assert out.exit_code == 0, out.output
    assert "Reference" in out.stdout
    assert not [line for line in out.stdout.splitlines() if len(line) >= width]


def test_tamper(exported):
    Path(exported.report_path).write_text("{}")
    out = invoke("result", exported.run_id, "--json")
    assert out.exit_code == 5
    assert not json.loads(out.stdout)["ok"]


def test_non_tty_and_decline(exported, monkeypatch):
    def forbidden(*args):
        pytest.fail("Unexpected model download")

    monkeypatch.setattr(app, "session", forbidden)
    assert invoke().exit_code == 2
    assert invoke("challenge", exported.run_id, "--local").exit_code != 0
    monkeypatch.setattr(app, "terminal", lambda: True)
    out = invoke("challenge", exported.run_id, "--local", stdin="n\n")
    assert out.exit_code == 0, out.output


def test_try_suggested(exported, monkeypatch):
    from contextlib import contextmanager

    @contextmanager
    def fake_session(folder):
        def infer(prompts):
            assert "Look up account b947." in prompts["request"]
            return {
                "device": "cpu",
                "dtype": "fp32",
                "outputs": {
                    "base": {"request": "invalid"},
                    "adapter": {
                        "request": '{"action":"call","arguments":{"id":"b947"},"tool":"fetch_account"}'
                    },
                },
            }

        yield infer

    monkeypatch.setattr(app, "terminal", lambda: True)
    monkeypatch.setattr(app, "session", fake_session)
    out = invoke("try", exported.run_id, stdin="\ny\n\n")
    assert "Only the adapter passed" in out.stdout


def test_mismatched_dataset_suppresses_examples(exported, monkeypatch):
    from model_training.cli.specialize import results

    monkeypatch.setattr(results, "digest", lambda _: "changed")
    out = invoke("cases", exported.run_id, "--json")
    items = json.loads(out.stdout)["data"]
    assert len(items) == 32
    assert all("prompt" not in row and "reference" not in row for row in items)


def test_quit_from_review(exported, monkeypatch):
    monkeypatch.setattr(app, "terminal", lambda: True)
    out = invoke(stdin="\nq\n")
    assert out.exit_code == 0
    assert out.stdout.count("Local adapter review") == 1
