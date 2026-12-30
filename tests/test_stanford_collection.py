"""Stanford jobs must not leak into the default Quick launcher."""

import pytest
from fastapi.testclient import TestClient

from model_training.api import create_app
from model_training.guided import menu
from tests.conftest import build_test_service


def job_ids(models):
    return {job["id"] for model in models for job in model["jobs"]}


def test_job_collection_filter(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    svc, api = build_test_service(tmp_path)
    task = svc.registry.get("intent")
    task.collection = "stanford"
    ids = {preset.id for preset in task.presets}

    general = menu(svc)
    stanford = menu(svc, "stanford")
    assert not (ids & job_ids(general))
    assert ids & job_ids(stanford)
    assert all(not model["external"] for model in stanford)
    with pytest.raises(ValueError):
        menu(svc, "unknown")

    client = TestClient(create_app(svc))
    assert ids & job_ids(client.get("/api/v1/guided?collection=stanford").json())
    assert client.get("/api/v1/guided?collection=bad").status_code == 422
    assert not api.submitted_jobs
