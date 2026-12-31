from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from model_training.cli.finetune import verify


def test_interrupted_locked_inference_reserves_exposure(tmp_path, monkeypatch):
    task = SimpleNamespace(evaluator="locked", pin="pack", recipe="recipe")
    report = tmp_path / "report.json"
    report.write_text("{}")
    record = SimpleNamespace(run_id="run", report_path=report)
    svc = SimpleNamespace(store=SimpleNamespace(runs_dir=tmp_path),
                          auth=SimpleNamespace(resolve_token=lambda: (None, None)))
    approved = {"data": "hash", "prompts": {"default": ""}}
    adapter = SimpleNamespace(
        locked_rows=lambda _: [{"id": "locked", "prompt": "x", "target": "y"}],
        selection_rows=lambda _: [{"id": "selection", "prompt": "x"}],
        select_with_task=lambda *_: {"selected": "default"},
    )
    monkeypatch.setattr(verify, "bound", lambda *_: (task, tmp_path, approved))
    monkeypatch.setattr(verify, "review", lambda *_: {"folder": str(tmp_path)})
    monkeypatch.setattr(verify, "saved", lambda *_: None)
    monkeypatch.setattr(verify, "for_task", lambda _: adapter)
    monkeypatch.setattr(verify, "frozen", lambda *_: None)
    monkeypatch.setattr(verify, "preflight", lambda *_: "ready")

    @contextmanager
    def session(*_args, **_kwargs):
        def send(batch):
            if "selection" in batch:
                return {"outputs": {}, "worker_sha256": "worker"}
            assert (tmp_path / "locked-pack").exists()
            raise RuntimeError("worker interrupted")
        yield send

    monkeypatch.setattr(verify, "worker_session", session)
    with pytest.raises(RuntimeError, match="interrupted"):
        verify.verify(svc, record, lambda _: True)
    assert (tmp_path / "locked-pack").exists()


def test_mismatched_inference_worker_stops_before_locked_exposure(tmp_path, monkeypatch):
    task = SimpleNamespace(evaluator="grounded", pin="pack", recipe="recipe")
    report = tmp_path / "report.json"
    report.write_text("{}")
    record = SimpleNamespace(run_id="run", report_path=report)
    svc = SimpleNamespace(store=SimpleNamespace(runs_dir=tmp_path),
                          auth=SimpleNamespace(resolve_token=lambda: (None, None)))
    approved = {"data": "hash", "prompts": {"default": ""}, "inference_worker": "expected"}
    adapter = SimpleNamespace(locked_rows=lambda _: [{"id": "locked", "prompt": "x"}],
                              selection_rows=lambda _: [{"id": "selection", "prompt": "x"}])
    monkeypatch.setattr(verify, "bound", lambda *_: (task, tmp_path, approved))
    monkeypatch.setattr(verify, "review", lambda *_: {"folder": str(tmp_path)})
    monkeypatch.setattr(verify, "saved", lambda *_: None)
    monkeypatch.setattr(verify, "for_task", lambda _: adapter)
    monkeypatch.setattr(verify, "frozen", lambda *_: None)
    monkeypatch.setattr(verify, "preflight", lambda *_: "ready")

    @contextmanager
    def session(*_args, **_kwargs):
        yield lambda _: {"outputs": {}, "worker_sha256": "changed"}

    monkeypatch.setattr(verify, "worker_session", session)
    with pytest.raises(ValueError, match="Inference worker differs"):
        verify.verify(svc, record, lambda _: True)
    assert not (tmp_path / "locked-pack").exists()
