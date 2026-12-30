import copy
import hashlib
import json
import socket
import subprocess
import sys

import pytest

from model_training.eval import teacher_import


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode()


def lines(rows):
    return b"".join(encode(row) + b"\n" for row in rows)


def sha(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def inputs():
    def row(id, split, family, reference, target=None):
        return {
            "id": id, "split": split, "prompt": f"Prompt {id}", "family": family,
            "reference": reference, "target": target or reference,
        }

    reference = '{"action":"call","args":{"count":1},"tool":"search"}'
    datasets = {
        "train": [
            row("a", "train", "family-a", reference, '{"tool":"search","args":{"count":1},"action":"call"}'),
            row("b", "train", "family-a", '{"action":"refuse"}', '{"action":"call"}'),
            row("c", "train", "family-c", '{"action":"clarify"}'),
            row("d", "train", "family-d", '{"action":"refuse"}'),
        ],
        "validation": [row("v", "validation", "family-v", '{"action":"clarify"}')],
        "test": [row("t", "test", "family-t", '{"action":"refuse"}')],
    }
    teachers = [
        {"id": "a", "prompt_sha256": sha(b"Prompt a"), "answer": '{"tool":"search","args":{"count":1},"action":"call"}'},
        {"id": "b", "prompt_sha256": sha(b"Prompt b"), "answer": '{"action":"refuse"}'},
        {"id": "c", "prompt_sha256": sha(b"Prompt c"), "answer": '{"action":"refuse"}'},
    ]
    return datasets, teachers


def pack(inputs):
    datasets, teachers = inputs
    data = {split: lines(rows) for split, rows in datasets.items()}
    data["teacher"] = lines(teachers)
    manifest = {
        "task": "tool-router",
        "reference": {"source": "verified-fixture", "revision": "v1"},
        "teacher": {"model": "offline-model", "revision": "v2", "source": "local-file"},
        "sha256": {name: sha(value) for name, value in data.items()},
    }
    return [data[name] for name in ("train", "validation", "test", "teacher")] + [encode(manifest)]


def run(inputs):
    return teacher_import.prepare(*pack(inputs))


def test_import_and_comparison_are_descriptive_and_offline(inputs, monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("network was called")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    result = run(inputs)
    assert [row["id"] for row in result["rows"]] == ["a", "b"]
    assert all(set(row) == {"id", "split", "prompt", "target"} and row["split"] == "train" for row in result["rows"])
    assert result["comparison"]["same"] == 1
    assert result["comparison"]["different_or_invalid"] == 1
    provenance = result["provenance"]
    assert (provenance["teacher_submitted"], provenance["accepted"], provenance["rejected"]) == (3, 2, 1)
    assert provenance["training_without_teacher"] == 1
    assert provenance["teacher"]["revision"] == "v2"
    assert provenance["input_sha256"]["train"] == sha(pack(inputs)[0])
    assert any("not model performance" in warning for warning in provenance["limitations"])
    assert "accuracy" not in json.dumps(result)


@pytest.mark.parametrize("kind", ["id", "prompt", "family", "split", "reference"])
def test_rejects_split_leakage_and_invalid_references(inputs, kind):
    datasets, _ = inputs
    row = datasets["test"][0]
    if kind == "id":
        row["id"] = " A "
    elif kind == "prompt":
        row["prompt"] = "  PROMPT   a "
    elif kind == "family":
        row["family"] = " FAMILY-A "
    elif kind == "split":
        row["split"] = "train"
    else:
        row["reference"] = '{"action":"x","action":"y"}'
    with pytest.raises(ValueError):
        run(inputs)


@pytest.mark.parametrize("id", ["v", "t", "missing", " A "])
def test_rejects_non_training_teacher_ids(inputs, id):
    inputs[1][0]["id"] = id
    with pytest.raises(ValueError, match="training ID"):
        run(inputs)


def test_rejects_duplicate_teacher_id_and_prompt_mismatch(inputs):
    duplicate = copy.deepcopy(inputs)
    duplicate[1].append({**duplicate[1][0], "id": " A "})
    with pytest.raises(ValueError, match="Duplicate teacher"):
        run(duplicate)
    inputs[1][0]["prompt_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="prompt checksum"):
        run(inputs)


@pytest.mark.parametrize("answer", [
    '{"action":"call","args":{"count":true},"tool":"search"}',
    '{"action":"call","args":{"count":1.0},"tool":"search"}',
    '{"action":"call","action":"call","args":{"count":1},"tool":"search"}',
    '{"action":NaN}',
    '{"action":1e999}',
    '["call"]',
    'not json',
])
def test_teacher_answers_must_match_exact_strict_reference(inputs, answer):
    inputs[1][0]["answer"] = answer
    result = run(inputs)
    assert [row["id"] for row in result["rows"]] == ["b"]
    assert result["provenance"]["rejected"] == 2


def test_unparseable_original_is_descriptively_different(inputs):
    inputs[0]["train"][0]["target"] = "not json"
    comparison = run(inputs)["comparison"]
    assert comparison["same"] == 0
    assert comparison["different_or_invalid"] == 2


def test_checksum_and_duplicate_manifest_keys_fail(inputs):
    data = pack(inputs)
    data[0] += b" "
    with pytest.raises(ValueError, match="checksum"):
        teacher_import.prepare(*data)
    data = pack(inputs)
    data[-1] = b'{"task":"tool-router","task":"tool-router"}'
    with pytest.raises(ValueError, match="JSON"):
        teacher_import.prepare(*data)


def test_cli_round_trip_and_failure_produces_no_output(inputs, tmp_path):
    paths = [tmp_path / name for name in ("train", "validation", "test", "teacher", "manifest")]
    for path, data in zip(paths, pack(inputs)):
        path.write_bytes(data)
    command = [sys.executable, "-m", "model_training.eval.teacher_import"]
    for path in paths:
        command.extend(["--" + path.name, str(path)])
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["provenance"]["accepted"] == 2
    paths[2].write_bytes(paths[2].read_bytes() + b" ")
    failure = subprocess.run(command, capture_output=True, text=True, check=False)
    assert failure.returncode == 1
    assert failure.stdout == ""
    assert "Import failed" in failure.stderr
