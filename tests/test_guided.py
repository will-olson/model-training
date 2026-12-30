import io
import json
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from model_training.api import create_app
from model_training.eval import canonical, digest, evaluate, load_rows, paired
from model_training.guided import menu
from tests.conftest import build_test_service


@pytest.fixture
def guided_service(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    return build_test_service(tmp_path)


def test_curated_presets(guided_service):
    svc, api = guided_service
    fixtures = [m for m in menu(svc) if not m["external"]]
    assert {"qwen", "qwen-small", "llama", "nemotron", "orchestrator", "liquid", "mistral"} <= {
        m["id"] for m in fixtures
    }
    for model in fixtures:
        assert len({j["recipe"] for j in model["jobs"]}) >= 3
        for job in model["jobs"]:
            plan = svc.plan_job(preset_id=job["id"])
            assert plan.model_repo == model["repo"]
            assert plan.quote.within_budget and not plan.quote.live
            assert plan.quote.estimated_max_usd == job["estimate"]
            assert (plan.train_rows, plan.eval_rows) == (64, 32)
            rows = load_rows(plan.dataset, plan.metric)
            refs = json.loads(svc.registry.oracle_path(plan.recipe).read_text())
            assert all(evaluate(rows, refs, plan.metric).values())
            assert not any(evaluate(rows, dict.fromkeys(refs, "wrong"), plan.metric).values())
    assert not api.submitted_jobs


def test_external_pack_roundtrip(guided_service):
    svc, api = guided_service
    client = TestClient(create_app(svc))
    models = client.get("/api/v1/guided").json()
    assert {m["id"] for m in models if m["external"]} == {"inkling", "inkling-mini", "ergo"}
    for task in ("inkling", "invoice"):
        url = "/api/v1/guided/inkling-mini/" + task
        archive = zipfile.ZipFile(io.BytesIO(client.get(url + "/pack").content))
        held = [json.loads(line) for line in archive.read("eval.jsonl").splitlines()]
        assert all("target" not in row for row in held)
        assert all(row["image"] in archive.namelist() for row in held if "image" in row)
        predictions = json.loads(archive.read("predictions.json"))
        assert client.post(url + "/score", json=predictions).status_code == 400
        predictions["baseline"] = dict.fromkeys(predictions["baseline"], "wrong")
        predictions["candidate"] = json.loads(svc.registry.oracle_path(task).read_text())
        assert client.post(url + "/score", json=predictions).json()["gain"] == 1
    with pytest.raises(ValueError):
        svc.plan_job(recipe_key="invoice", model_id="inkling-mini")
    assert not api.submitted_jobs


def test_seed_bound_to_plan_and_result(guided_service):
    svc, api = guided_service
    svc.auth_set("hf_fakeintegration123456", persist="memory", verify=True)
    request = dict(preset_id="qwen-small-intent", seed=43)
    plan = svc.plan_job(**request)
    assert plan.plan_id != svc.plan_job(preset_id=request["preset_id"]).plan_id
    assert "--seed 43" in plan.paid_cli_command
    with pytest.raises(ValueError, match="plan ID"):
        svc.submit_job(
            preset_id=request["preset_id"], plan_id=plan.plan_id, paid=True, idempotency_key="trial"
        )
    assert not api.submitted_jobs
    run = svc.submit_job(**request, plan_id=plan.plan_id, paid=True, idempotency_key="trial")
    assert json.loads(api.submitted_jobs[0]["env"]["AP_CONFIG"])["seed"] == 43
    exported = svc.export_run(run.run_id)
    # Fake API supplies only eight rows. A mismatched report must not become evidence.
    client = TestClient(create_app(svc))
    path = "/api/v1/jobs/" + run.run_id + "/evidence"
    assert client.get(path).status_code == 400
    report_file = Path(exported.report_path)
    report = json.loads(report_file.read_text())
    ids = json.loads(svc.registry.oracle_path("intent").read_text())
    report.update(paired(dict.fromkeys(ids, 0), dict.fromkeys(ids, 1)))
    # Exercise backwards compatibility with exports from before commit pinning.
    (report_file.parent / ".export.json").unlink()
    report_file.write_text(json.dumps(report))
    result = client.get(path).json()
    assert digest(canonical(result["manifest"]).encode()) == plan.plan_id
    assert result["gain"] == 1.0 and result["n"] == 32
    assert result["labels"]["ON"] == dict(n=8, before=0, after=8)

    other = dict(preset_id=request["preset_id"], seed=42)
    other_plan = svc.plan_job(**other)
    repeat = svc.submit_job(**other, plan_id=other_plan.plan_id, paid=True, idempotency_key="repeat")
    second_file = Path(svc.export_run(repeat.run_id).report_path)
    second = json.loads(second_file.read_text())
    second.update(paired(dict.fromkeys(ids, 0), dict.fromkeys(ids, 1)))
    (second_file.parent / ".export.json").unlink()
    second_file.write_text(json.dumps(second))
    assert client.get(path).json()["related_runs"] == [dict(run_id=repeat.run_id, seed=42, gain=1.0)]
    second["candidate"] = 0
    second_file.write_text(json.dumps(second))
    assert client.get(path).json()["related_runs"] == []


def test_published_pilot(guided_service):
    svc, _ = guided_service
    jobs = [j for m in menu(svc) if not m["external"] for j in m["jobs"] if j["pilot"]]
    assert [j["id"] for j in jobs] == ["qwen-small-intent"]
    pilot = jobs[0]["pilot"]
    plan = svc.plan_job(preset_id=pilot["preset"])
    assert plan.model_repo == pilot["model"]
    assert plan.data_sha256 == pilot["data_sha256"]
    assert {r["seed"] for r in pilot["runs"]} == {42, 43}
    assert [trial["labels"]["DOWN"]["after"] for trial in pilot["runs"]] == [3, 0]
    for trial in pilot["runs"]:
        flags = trial["by_id"]
        assert digest(canonical(sorted(flags)).encode()) == plan.manifest["eval_ids_sha256"]
        expected = paired({k: v[0] for k, v in flags.items()}, {k: v[1] for k, v in flags.items()})
        assert all(trial[k] == v for k, v in expected.items())
