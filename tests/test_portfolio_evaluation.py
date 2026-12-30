import io
import json
import socket
import subprocess
import sys
import types
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.cli.main import app
from model_training.eval import canonical, digest
from model_training.eval import portfolio


@pytest.fixture
def locked(tmp_path):
    train = [
        {"id": "train-private", "split": "train", "prompt": "Train prompt", "target": "yes"},
        {"id": "selection-private", "split": "eval", "prompt": "Selection prompt", "target": "no"},
    ]
    test = [
        {"id": "test-private-1", "split": "eval", "prompt": "Test prompt one", "target": "yes"},
        {"id": "test-private-2", "split": "eval", "prompt": "Test prompt two", "target": "no"},
    ]
    paths = {name: tmp_path / (name + ".json" if "groups" in name else name + ".jsonl")
             for name in ("test", "train", "test_groups", "train_groups")}
    paths["test"].write_text("".join(canonical(r) + "\n" for r in test))
    paths["train"].write_text("".join(canonical(r) + "\n" for r in train))
    paths["test_groups"].write_text(json.dumps({
        test[0]["id"]: {"family": "test-family-a", "groups": ["missing", "all"]},
        test[1]["id"]: {"family": "test-family-b", "groups": ["unsafe", "all"]},
    }))
    paths["train_groups"].write_text(json.dumps({
        r["id"]: {"family": r["id"] + "-family", "groups": ["all"]} for r in train
    }))
    manifest = {"metric": "exact", **{k + "_sha256": digest(p.read_bytes()) for k, p in paths.items()}}
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    paths["manifest"] = manifest_path
    return paths


def prepare(paths):
    return portfolio.prepare(*(paths[k] for k in ("manifest", "test", "train", "test_groups", "train_groups")))


def refreeze(paths, *names):
    manifest = json.loads(paths["manifest"].read_text())
    for name in names:
        manifest[name + "_sha256"] = digest(paths[name].read_bytes())
    paths["manifest"].write_text(json.dumps(manifest))


def predictions():
    return ({"test-private-1": "no", "test-private-2": "no"},
            {"test-private-1": "yes", "test-private-2": "yes"})


def adapter(paths, tmp_path):
    folder = tmp_path / "adapter"
    folder.mkdir()
    (folder / "adapter_config.json").write_text(json.dumps({
        "base_model_name_or_path": "example/model", "revision": "a" * 40,
        "peft_type": "LORA", "task_type": "CAUSAL_LM",
    }))
    (folder / "adapter_model.safetensors").write_bytes(b"fake weights")
    report = {
        "model": "example/model", "revision": "a" * 40,
        "method": "lora", "backend": "peft", "metric": "exact",
        "template": "task", "limit": 16, "data_sha256": prepare(paths)["training_data_sha256"],
        "artifacts": {name: digest((folder / name).read_bytes())
                      for name in ("adapter_config.json", "adapter_model.safetensors")},
    }
    (folder / "report.json").write_text(json.dumps(report))
    return folder, report


def test_paired_aggregate_group_regressions_and_privacy(locked):
    before, after = predictions()
    result = portfolio.score(prepare(locked), before, after)
    assert (result["n"], result["baseline"], result["candidate"], result["gain"]) == (2, .5, .5, 0)
    assert result["better"] == result["worse"] == 1
    assert result["bootstrap"] == {"draws": 1000, "seed": 42, "unit": "family", "families": 2,
                                   "interval": "95% percentile"}
    assert result["gate"]["decision"] == "inconclusive"
    by_hash = {g["group_sha256"]: g for g in result["groups"]}
    assert by_hash[digest(b"missing")]["gain"] == 1
    assert by_hash[digest(b"unsafe")]["regressions"] == 1
    assert by_hash[digest(b"all")]["n"] == 2
    serialized = json.dumps(result)
    assert "test-private" not in serialized and "Test prompt" not in serialized
    assert "by_id" not in result and "loss" not in result
    assert portfolio.score(prepare(locked), before, after) == result


@pytest.mark.parametrize("name", ["test", "train", "test_groups", "train_groups"])
def test_all_inputs_are_frozen(locked, name):
    locked[name].write_bytes(locked[name].read_bytes() + b" ")
    with pytest.raises(ValueError, match="checksum"):
        prepare(locked)


@pytest.mark.parametrize("kind", ["id", "prompt", "family", "bad_target", "train_split", "missing_group"])
def test_split_and_schema_isolation(locked, kind):
    test = [json.loads(line) for line in locked["test"].read_text().splitlines()]
    groups = json.loads(locked["test_groups"].read_text())
    train_groups = json.loads(locked["train_groups"].read_text())
    if kind == "id":
        test[0]["id"] = "train-private"
    elif kind == "prompt":
        test[0]["prompt"] = "  TRAIN   prompt "
    elif kind == "family":
        groups[test[0]["id"]]["family"] = train_groups["train-private"]["family"]
    elif kind == "bad_target":
        test[0]["target"] = ""
    elif kind == "train_split":
        test[0]["split"] = "train"
    else:
        del groups[test[0]["id"]]
    locked["test"].write_text("".join(canonical(r) + "\n" for r in test))
    locked["test_groups"].write_text(json.dumps(groups))
    refreeze(locked, "test", "test_groups")
    with pytest.raises(ValueError):
        prepare(locked)


def test_singleton_test_and_missing_predictions(locked):
    test = locked["test"].read_text().splitlines()[:1]
    locked["test"].write_text(test[0] + "\n")
    groups = json.loads(locked["test_groups"].read_text())
    del groups["test-private-2"]
    locked["test_groups"].write_text(json.dumps(groups))
    refreeze(locked, "test", "test_groups")
    prepared = prepare(locked)
    report = portfolio.score(prepared, {"test-private-1": ""}, {"test-private-1": "yes"})
    assert report["n"] == 1 and report["gain"] == 1
    with pytest.raises(ValueError, match="exactly"):
        portfolio.score(prepared, {}, {"test-private-1": "yes"})


def test_pilot_gate_requires_selection_grouped_interval_and_safety():
    rows = [{"id": f"r{i}", "split": "eval", "prompt": str(i), "target": "yes"}
            for i in range(40)]
    prepared = {
        "test": rows,
        "train": [{"id": "selection", "split": "eval", "target": "yes"}],
        "test_groups": {r["id"]: {"family": r["id"], "groups": ["safety"] if i == 0 else ["other"]}
                        for i, r in enumerate(rows)},
        "manifest": {"metric": "exact", "safety_groups": ["safety"],
                     **{name + "_sha256": "a" * 64
                        for name in ("test", "train", "test_groups", "train_groups")}},
        "manifest_sha256": "b" * 64,
    }
    before = dict.fromkeys((r["id"] for r in rows), "no")
    after = dict.fromkeys(before, "yes")
    assert portfolio.score(prepared, before, after)["gate"]["decision"] == "inconclusive"
    selected = portfolio.select_baseline(prepared, {"weak": {"selection": "no"},
                                                    "strong": {"selection": "yes"}})
    assert selected["selected"] == "strong"
    result = portfolio.score_selected(prepared, {"weak": {"selection": "no"},
                                                 "strong": {"selection": "yes"}},
                                      {"weak": after, "strong": before}, after)
    assert result["gate"]["decision"] == "passed"
    assert not result["gate"]["family_independence_verified"]
    assert result["interval"][0] > 0
    before["r0"], after["r0"] = "yes", "no"
    result = portfolio.score(prepared, before, after, baseline_selection=selected)
    assert result["gate"]["decision"] == "rejected"
    assert result["gate"]["safety_regression"]
    assert portfolio.score(prepared, before, before, baseline_selection=selected)["gate"]["decision"] == "rejected"
    selected["selected"] = "weak"
    assert portfolio.score(prepared, before, after, baseline_selection=selected)["gate"]["decision"] == "inconclusive"


def test_grouped_interval_resamples_families():
    before = dict.fromkeys([f"a{i}" for i in range(100)] + ["b"], 0)
    after = {key: int(key != "b") for key in before}
    groups = {key: {"family": key[0]} for key in before}
    interval, count = portfolio._grouped_interval(before, after, groups)
    assert count == 2 and interval == [0, 1]
    groups["b"]["family"] = " A "
    assert portfolio._grouped_interval(before, after, groups)[1] == 1


def test_training_selection_family_overlap_is_rejected(locked):
    groups = json.loads(locked["train_groups"].read_text())
    groups["selection-private"]["family"] = " TRAIN-PRIVATE-FAMILY "
    locked["train_groups"].write_text(json.dumps(groups))
    refreeze(locked, "train_groups")
    with pytest.raises(ValueError, match="Training and selection families overlap"):
        prepare(locked)


def test_frozen_disjoint_families_can_pass_numeric_gate(locked):
    rows = [{"id": f"case-{i}", "split": "eval", "prompt": f"Case {i}", "target": "yes"}
            for i in range(40)]
    locked["test"].write_text("".join(canonical(row) + "\n" for row in rows))
    locked["test_groups"].write_text(json.dumps({
        row["id"]: {"family": f"claimed-family-{i}", "groups": ["safety"]}
        for i, row in enumerate(rows)
    }))
    manifest = json.loads(locked["manifest"].read_text())
    manifest["safety_groups"] = ["safety"]
    locked["manifest"].write_text(json.dumps(manifest))
    refreeze(locked, "test", "test_groups")
    prepared = prepare(locked)
    selection = portfolio.select_baseline(prepared, {"baseline": {"selection-private": "no"}})
    before = dict.fromkeys((row["id"] for row in rows), "no")
    after = dict.fromkeys(before, "yes")
    result = portfolio.score(prepared, before, after, baseline_selection=selection)
    assert result["bootstrap"]["families"] == 40
    assert result["gate"]["decision"] == "passed"
    assert result["gate"]["families_disjoint"]
    assert not result["gate"]["family_independence_verified"]


def test_duplicate_json_keys_are_rejected(locked):
    with pytest.raises(ValueError):
        portfolio._json(b'{"x": "a", "x": "b"}')


def test_adapter_verification(locked, tmp_path):
    folder, report = adapter(locked, tmp_path)
    assert portfolio.adapter_config(prepare(locked), folder)["revision"] == "a" * 40
    (folder / "adapter_model.safetensors").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="checksum"):
        portfolio.adapter_config(prepare(locked), folder)
    (folder / "adapter_model.safetensors").write_bytes(b"fake weights")
    report["revision"] = "main"
    (folder / "report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="revision"):
        portfolio.adapter_config(prepare(locked), folder)


@pytest.mark.parametrize("field", ["eval_ids_sha256", "train_groups_sha256", "data_sha256"])
def test_adapter_manifest_checks_available_provenance(locked, tmp_path, field):
    folder, report = adapter(locked, tmp_path)
    report["manifest"] = {field: "b" * 64}
    report["plan_id"] = digest(canonical(report["manifest"]).encode())
    (folder / "report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="manifest"):
        portfolio.adapter_config(prepare(locked), folder)


def test_local_generation_private_child_and_paired_rows(locked, tmp_path, monkeypatch):
    folder, report = adapter(locked, tmp_path)
    before, after = predictions()
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, json.dumps({"baseline": before, "candidate": after}), "")

    monkeypatch.setattr(portfolio.subprocess, "run", run)
    monkeypatch.setenv("HF_TOKEN", "secret-that-must-not-be-inherited")
    result = portfolio.generate(prepare(locked), folder)
    command, kwargs = calls[0]
    payload = json.loads(kwargs["input"])
    assert [r["id"] for r in payload["rows"]] == list(before)
    assert all(set(r) == {"id", "prompt"} for r in payload["rows"])
    assert payload["config"]["revision"] == report["revision"]
    assert payload["config"]["limit"] == 16
    assert kwargs["env"]["HF_HUB_OFFLINE"] == "1"
    assert "HF_TOKEN" not in kwargs["env"]
    assert result["generation"]["do_sample"] is False
    assert "test-private" not in json.dumps(result)


def test_failed_worker_does_not_expose_output(locked, tmp_path, monkeypatch):
    folder, _ = adapter(locked, tmp_path)
    monkeypatch.setattr(portfolio.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "raw", "secret"))
    with pytest.raises(ValueError, match="Offline inference failed") as error:
        portfolio.generate(prepare(locked), folder)
    assert "secret" not in str(error.value)


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_inference_worker_reuses_rows_and_settings_without_training(backend, monkeypatch):
    from model_training.backends.workers import peft_worker, trl_worker

    calls = []
    generation_config = types.SimpleNamespace(to_dict=lambda: {"do_sample": False})
    base = types.SimpleNamespace(generation_config=generation_config)
    adapted = types.SimpleNamespace(generation_config=generation_config)
    tokenizer = object()
    payload = {
        "config": {"model": "example/model", "revision": "a" * 40, "limit": 16, "backend": backend},
        "adapter": "/adapter",
        "rows": [{"id": "a", "prompt": "one"}, {"id": "b", "prompt": "two"}],
    }

    def generate(model, tok, prompt, limit):
        assert tok is tokenizer
        calls.append((model, prompt, limit))
        with pytest.raises(RuntimeError, match="Network disabled"):
            socket.create_connection(("example.org", 443))
        return "answer"

    def load(model, path, **kwargs):
        assert model is base and path == "/adapter"
        assert kwargs == {"local_files_only": True, "is_trainable": False}
        return adapted

    output = io.StringIO()
    with monkeypatch.context() as patch:
        for name in ("connect", "connect_ex"):
            patch.setattr(socket.socket, name, getattr(socket.socket, name))
        for name in ("create_connection", "getaddrinfo"):
            patch.setattr(socket, name, getattr(socket, name))
        patch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
        patch.setattr(sys, "stdout", output)
        patch.setattr(sys, "stderr", io.StringIO())
        patch.setitem(sys.modules, "torch", types.SimpleNamespace(manual_seed=lambda seed: None))
        patch.setitem(sys.modules, "peft", types.SimpleNamespace(
            PeftModel=types.SimpleNamespace(from_pretrained=load)))
        patch.setattr(peft_worker, "base_model", lambda config: (base, tokenizer))
        patch.setattr(peft_worker if backend == "peft" else trl_worker, "generate", generate)
        portfolio._worker()
    assert calls == [(base, "one", 16), (base, "two", 16),
                     (adapted, "one", 16), (adapted, "two", 16)]
    assert json.loads(output.getvalue()) == {
        "baseline": {"a": "answer", "b": "answer"},
        "candidate": {"a": "answer", "b": "answer"},
    }


def test_cli_score_and_failure_are_aggregate_only(locked, tmp_path):
    before, after = predictions()
    for name, value in (("baseline", before), ("candidate", after)):
        locked[name] = tmp_path / (name + ".json")
        locked[name].write_text(json.dumps(value))
    args = ["eval", "heldout-score"]
    for name in ("manifest", "test", "train", "test_groups", "train_groups", "baseline", "candidate"):
        args.extend(["--" + name.replace("_", "-"), str(locked[name])])
    result = CliRunner().invoke(app, [*args, "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["n"] == 2
    assert "test-private" not in result.output
    locked["candidate"].write_text("{}")
    result = CliRunner().invoke(app, [*args, "--json"])
    assert result.exit_code != 0 and "test-private" not in result.output
