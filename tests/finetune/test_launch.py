"""All provider operations use the repository Hub double."""

import json
from contextlib import contextmanager
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.finetune import app, launch, verify
from model_training.cli.finetune.catalog import TASKS
from model_training.cli.finetune.value import calculate
from model_training.eval import paired
from tests.conftest import FakeHfApi, build_test_service


class Hub(FakeHfApi):
    def snapshot_download(self, repo_id, *, local_dir, allow_patterns, **kw):
        super().snapshot_download(
            repo_id, local_dir=local_dir, allow_patterns=allow_patterns, **kw
        )
        path = Path(local_dir) / "report.json"
        report = json.loads(path.read_text())
        name = "pilot" if report["manifest"]["preset_id"].endswith("pilot") else "data"
        rows = read_rows(report["recipe"], name)
        ids = [r["id"] for r in rows if r["split"] == "eval"]
        report.update(paired(dict.fromkeys(ids, 0), dict.fromkeys(ids, 1)))
        path.write_text(json.dumps(report))


def read_rows(recipe, name):
    return [
        json.loads(line)
        for line in Path(f"recipes/{recipe}/{name}.jsonl").read_text().splitlines()
    ]


@pytest.fixture
def system(tmp_path, monkeypatch):
    svc, hub = build_test_service(tmp_path, Hub())
    svc.auth_set("hf_fakeintegration123456", persist="memory")
    monkeypatch.setattr(app, "get_service", lambda: svc)
    monkeypatch.setattr(launch, "tty", lambda: True)
    return svc, hub


def invoke(*args, stdin="", code=0):
    out = CliRunner().invoke(app.app, list(args), input=stdin, catch_exceptions=False)
    assert out.exit_code == code, out.output
    return out.output if code else out.stdout


def stub_lecture_corpus(svc, task, monkeypatch):
    """Exercise the launch flow independently of the separately imported corpus."""
    if task.key != "lecture-advisor":
        return
    from model_training.cli.finetune import corpus
    from model_training.cli.finetune.catalog import describe

    hashes = {
        f"{tier}_rows_sha256": describe(svc, task, tier)["data_sha256"]
        for tier in ("quick", "pilot")
    }
    monkeypatch.setattr(corpus, "check", lambda *_args, **_kwargs: hashes)


def test_browse_offline(system, monkeypatch):
    svc, hub = system
    monkeypatch.setattr(svc.auth, "resolve_token", lambda: pytest.fail("token lookup"))
    catalog = json.loads(invoke("list", "--json"))["data"]
    assert [c["task"] for c in catalog] == [
        "sql", "tools", "clauses", "support", "reconcile", "sdk", "lecture-advisor", "reconcile-evidence"
    ]
    assert [c["estimate"] for c in catalog[:3]] == [1.05, 6.3, 6.3]
    assert all("capability" in c for c in catalog)
    assert "Expected" in invoke("show", "clauses")
    for width in (40, 60, 80, 120):
        monkeypatch.setenv("COLUMNS", str(width))
        text = invoke(stdin="1\ne\nb\nq\n")
        assert "Answer a question" in text and "Mistral" in text
        assert max(map(len, text.splitlines())) < width, text
    assert not hub.created_repos


@pytest.mark.parametrize("task", TASKS, ids=lambda task: task.key)
def test_quick(system, task, monkeypatch):
    svc, hub = system
    stub_lecture_corpus(svc, task, monkeypatch)
    plan = json.loads(invoke("quote", task.key, "--json"))["data"]
    assert plan["quote"]["live"] and not hub.created_repos
    out = invoke("run", task.key, stdin="y\nb\n")
    assert "PRIVATE ADAPTER" in out
    record = svc.list_runs()[0]
    assert record.preset_id == task.preset("quick")
    assert len(hub.submitted_jobs) == 1 and len(hub.created_repos) == 2
    key = record.run_id
    assert "Quick samples" in invoke("verify", key, code=5)
    result = json.loads(invoke("result", key, "--json"))["data"]
    assert result["after"] == 32 and result["verification"] is None
    if task.key == "clauses":
        assert result["groups"]["present"]["n"] == 5
        assert result["groups"]["absent"]["n"] == 27
    assert "hf_Super" not in invoke("logs", key)
    assert "Existing plan" in invoke("run", task.key, stdin="b\n")
    assert len(hub.submitted_jobs) == 1
    data = json.loads(
        invoke(
            "value",
            key,
            "--billed",
            "2",
            "--other-cost",
            "1",
            "--realized",
            "6",
            "--volume",
            "100",
            "--per-correct",
            "1",
            "--json",
        )
    )["data"]
    assert data["reported_roi_pct"] == 100 and data["forecast"] is None
    assert json.loads(invoke("runs", "--json"))["data"]["recorded_investment_usd"] == 3


def test_declines(system, monkeypatch):
    _svc, hub = system
    assert "No job submitted" in invoke("run", "tools", stdin="\n")
    assert "No job submitted" in invoke(
        "run", "clauses", "--tier", "pilot", stdin="n\n"
    )
    hub.gated_blocked = True
    assert "access" in invoke("quote", "sql", code=3).lower()
    invoke("run", "tools", "--budget", "0.1", code=3)
    monkeypatch.setattr(launch, "tty", lambda: False)
    invoke("run", "clauses", stdin="y\n", code=3)
    invoke(code=2)
    assert not hub.submitted_jobs and not hub.created_repos


def test_qwen_lecture_shortcut_previews_and_declines(system, monkeypatch):
    svc, hub = system
    from model_training.cli.finetune.catalog import task_for
    stub_lecture_corpus(svc, task_for("lecture-advisor"), monkeypatch)
    out = invoke("lecture", stdin="n\n")
    assert "Qwen3 1.7B" in out and "LIVE QUOTE" in out
    assert "No job submitted" in out and not hub.submitted_jobs


def test_drift(system, monkeypatch):
    _svc, hub = system

    def approve(_):
        hub.model_info = lambda *a, **kw: type("Info", (), {"sha": "c" * 40})
        return True

    monkeypatch.setattr(launch, "confirm", approve)
    invoke("run", "sql", code=3)
    assert not hub.submitted_jobs


def test_pilot_contract_drift_blocks_submission(system, monkeypatch):
    _svc, hub = system
    original = launch.contract
    calls = []

    def changing(*args):
        result = original(*args)
        calls.append(1)
        result["test_manifest"] = len(calls)
        return result

    monkeypatch.setattr(launch, "contract", changing)
    monkeypatch.setattr(launch, "check_machine", lambda *args: True)
    assert "Plan changed" in invoke("run", "tools", "--tier", "pilot", stdin="y\n", code=3)
    assert not hub.submitted_jobs


def test_cancel_and_watch(system, monkeypatch):
    svc, hub = system
    hub.stage = "RUNNING"
    monkeypatch.setattr(launch, "wait_input", lambda seconds: "d")
    assert "Detached" in invoke("run", "sql", stdin="yes\n")
    key = svc.list_runs()[0].run_id
    invoke("cancel", key, stdin="n\n")
    assert not hub.canceled_jobs
    invoke("cancel", key, stdin="y\n")
    assert hub.canceled_jobs
    hub.stage = "COMPLETED"
    assert "PRIVATE ADAPTER" in invoke("watch", key, stdin="b\n")
    assert len(hub.submitted_jobs) == 1


@pytest.mark.parametrize("task", TASKS, ids=lambda task: task.key)
def test_pilot(system, monkeypatch, task):
    svc, _hub = system
    stub_lecture_corpus(svc, task, monkeypatch)
    calls = []

    @contextmanager
    def session(folder, **kw):
        def send(batch):
            calls.append(batch)
            if not batch:
                return {"device": "cpu", "dtype": "float32"}
            if task.evaluator == "grounded":
                from model_training.cli.finetune.evaluators import grounded
                prepared = grounded.prepare(svc, task, svc.store.get(key).config["data_sha256"])
                rows = grounded.selection_rows(prepared) if "selection" in batch else grounded.locked_rows(prepared)
            elif task.evaluator == "portfolio":
                from model_training.cli.finetune.evaluators import portfolio_adapter
                prepared = portfolio_adapter.prepare(svc, task, svc.store.get(key).config["data_sha256"])
                rows = portfolio_adapter.selection_rows(prepared) if "selection" in batch else portfolio_adapter.locked_rows(prepared)
            else:
                rows = read_rows(task.recipe, "pilot" if "selection" in batch else "locked")
                rows = [r for r in rows if r["split"] == "eval"]
            targets = {r["id"]: r["target"] for r in rows}
            prompts = {r["id"]: r["prompt"] for r in rows}
            if "selection" in batch:
                assert batch["selection"]["default"] == prompts
                partial = {
                    k: v if i % 2 == 0 else "{}"
                    for i, (k, v) in enumerate(targets.items())
                }
                outputs = {"default": dict.fromkeys(targets, "{}"), "explicit": partial}
            else:
                assert batch["base"] == {
                    k: v + "\n" + task.instruction for k, v in prompts.items()
                }
                outputs = {"base": dict.fromkeys(targets, "{}"), "adapter": targets}
            worker = verify.bound(svc, svc.store.get(key))[2].get("inference_worker", "unique")
            return {"outputs": outputs, "worker_sha256": worker}

        yield send

    monkeypatch.setattr(verify, "worker_session", session)
    invoke("run", task.key, "--tier", "pilot", stdin="y\ny\nb\n")
    key = svc.list_runs()[0].run_id
    verified = invoke("verify", key, stdin="y\n")
    if task.evaluator in ("portfolio_code", "grounded") or task.key in ("support", "reconcile-evidence"):
        assert "INCONCLUSIVE" in verified
    else:
        assert "PASSED" in verified
    assert len(calls) == 3
    assert "original local verification" in invoke("verify", key)
    assert len(calls) == 3
    sample = json.loads(invoke("examples", key, "--filter", "improved", "--json"))[
        "data"
    ]
    assert sample["total"] in (200, 450) and len(sample["examples"]) == 3
    assert sample["examples"][0]["adapter"] == sample["examples"][0]["reference"]
    assert sample["examples"][0]["baseline"] == "{}"
    result = json.loads(invoke("result", key, "--json"))["data"]["verification"]
    assert result["n"] in (200, 450) and result["prompt"] == "explicit"
    if task.key == "clauses":
        assert result["safety"]["not_found"]["n"] == 147
    data = json.loads(
        invoke(
            "value",
            key,
            "--billed",
            "10",
            "--volume",
            "100",
            "--per-correct",
            "1",
            "--json",
        )
    )["data"]
    if task.evaluator not in ("portfolio_code", "grounded") and task.key not in ("support", "reconcile-evidence"):
        assert data["forecast"]["net_usd"] == 90
    path = svc.store.run_dir(key) / "finetune" / "verification.json"
    assert path.stat().st_mode & 0o077 == 0
    tampered = path.read_text()
    if "passed" in tampered:
        tampered = tampered.replace("passed", "altered")
    else:
        tampered = tampered.replace("inconclusive", "altered")
    path.write_text(tampered)
    invoke("result", key, code=5)


def test_value_guardrails():
    info = {
        "volume": 1000,
        "per_correct": 1,
        "extra_per_case": 0.05,
        "billed": 25,
        "other_cost": 5,
    }
    locked = {
        "decision": "passed",
        "gain": 0.25,
        "interval": [0.1, 0.4],
        "exploratory": False,
    }
    assert calculate(info, locked)["forecast"]["break_even_cases"] == 150
    for decision in ("rejected", "inconclusive"):
        assert calculate(info, dict(locked, decision=decision))["forecast"] is None
    assert calculate(info, dict(locked, exploratory=True))["forecast"] is None


def test_interactive_recovery(system, monkeypatch):
    svc, hub = system
    original = hub.snapshot_download

    def unavailable(*args, **kwargs):
        raise ConnectionError("unavailable")

    monkeypatch.setattr(hub, "snapshot_download", unavailable)
    out = invoke(stdin="3\n1\ny\nq\n")
    assert "LIVE QUOTE" in out and "Submitted" in out
    record = svc.list_runs()[0]
    monkeypatch.setattr(hub, "snapshot_download", original)
    assert json.loads(invoke("export", record.run_id, "--json"))["data"]["n"] == 32
    assert len(hub.submitted_jobs) == 1


def test_lost_response(system, monkeypatch):
    _, hub = system

    def uncertain(*args, **kw):
        hub.submitted_jobs.append(kw)
        raise ConnectionError("provider response lost")

    monkeypatch.setattr(hub, "run_uv_job", uncertain)
    assert "uncertain" in invoke("run", "tools", stdin="y\n", code=4)
    invoke("run", "tools", stdin="y\n", code=4)
    assert len(hub.submitted_jobs) == 1


def test_always_empty_clause_baseline(system):
    from model_training.eval import task_locked, task_selection

    svc, _ = system
    task = TASKS[2]
    pack = svc.registry.recipe_dir(task.recipe)
    prepared = task_locked.prepare(pack, task.pin)
    bad = dict.fromkeys(prepared["selection_ids"], "{}")
    selection = task_selection.select(pack, task.pin, {"a": bad, "b": bad})
    ids = [r["id"] for r in prepared["rows"]]
    result, _ = verify.assess(
        prepared,
        {
            "base": dict.fromkeys(ids, "{}"),
            "adapter": dict.fromkeys(ids, '{"quotes":[]}'),
        },
        selection,
    )
    assert result["gain"] > 0.7 and result["decision"] == "rejected"


def test_no_spend_on_offline_or_private_failure(system, monkeypatch):
    _, hub = system
    hub.private = False
    invoke("run", "tools", stdin="yes\n", code=4)
    monkeypatch.setattr(hub, "list_jobs_hardware", list)
    err = json.loads(invoke("quote", "sql", "--json", code=3))
    assert err["ok"] is False and not hub.submitted_jobs
