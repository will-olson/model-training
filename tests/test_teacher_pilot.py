import copy
import hashlib
import json
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from model_training.eval.teacher_pilot import prepare
from model_training.eval.validator import load_rows

ROOT = Path(__file__).resolve().parents[1]


def sha(value):
    return hashlib.sha256(value).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode()


def jsonl(rows):
    return b"".join(encode(row) + b"\n" for row in rows)


@pytest.fixture
def pack(tmp_path):
    path = tmp_path / "tool-router"
    shutil.copytree(ROOT / "recipes" / "tool-router", path)
    return path


def frozen(pack):
    return sha((pack / "manifest.json").read_bytes())


def answers_for(pack):
    rows = [json.loads(line) for line in (pack / "pilot.jsonl").read_text().splitlines()]
    answers = [
        {"id": row["id"], "prompt_sha256": sha(row["prompt"].encode()), "answer": row["target"]}
        for row in rows if row["split"] == "train"
    ]
    return rows, answers


def metadata(answers):
    return encode({"model": "offline/model", "revision": "revision-1", "source": "local export",
                   "answers_sha256": sha(answers)})


def run(pack, answers):
    content = jsonl(answers)
    return prepare(pack, frozen(pack), content, metadata(content))


def refreeze(pack, *names):
    path = pack / "manifest.json"
    manifest = json.loads(path.read_text())
    for name in names:
        manifest["sha256"][name] = sha((pack / name).read_bytes())
    path.write_bytes(encode(manifest))


def test_actual_pack_produces_paired_valid_datasets_without_network(pack, tmp_path, monkeypatch):
    original, answers = answers_for(pack)
    answers[0]["answer"] = json.dumps(json.loads(answers[0]["answer"]), indent=2)
    answers[1]["answer"] = '{"action":"not-the-reference"}'

    def blocked(*args, **kwargs):
        raise AssertionError("Network access")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    baseline, teacher, provenance = run(pack, answers)
    baseline_path = tmp_path / "baseline.jsonl"
    teacher_path = tmp_path / "teacher.jsonl"
    baseline_path.write_bytes(baseline)
    teacher_path.write_bytes(teacher)
    baseline_rows = load_rows(baseline_path, "json")
    teacher_rows = load_rows(teacher_path, "json")
    assert baseline_rows == original
    assert len(teacher_rows) == len(baseline_rows) == 1360
    assert [(r["id"], r["split"], r["prompt"]) for r in teacher_rows] == [
        (r["id"], r["split"], r["prompt"]) for r in baseline_rows
    ]
    assert [r for r in teacher_rows if r["split"] == "eval"] == [r for r in original if r["split"] == "eval"]
    assert teacher_rows[0]["target"] == answers[0]["answer"]
    assert teacher_rows[1]["target"] == baseline_rows[1]["target"]
    report = json.loads(provenance)
    assert report["accepted"] == 1199 and report["fallback"] == 1
    assert report["text_changed"] == 1
    assert report["teacher"]["model"] == "offline/model"
    assert report["datasets_sha256"] == {"baseline.jsonl": sha(baseline), "teacher.jsonl": sha(teacher)}
    assert any("not model performance" in warning for warning in report["limitations"])
    assert any("not semantically independent" in warning for warning in report["limitations"])
    assert not ({row["id"] for row in teacher_rows}
                & {json.loads(line)["id"] for line in (pack / "locked.jsonl").read_text().splitlines()})


@pytest.mark.parametrize("kind", ["missing", "locked", "selection", "unknown", "duplicate", "prompt", "case"])
def test_rejects_non_training_missing_or_duplicate_ids(pack, kind):
    rows, answers = answers_for(pack)
    if kind == "missing":
        answers.pop()
    elif kind == "locked":
        answers[0]["id"] = json.loads((pack / "locked.jsonl").read_text().splitlines()[0])["id"]
    elif kind == "selection":
        answers[0]["id"] = next(r["id"] for r in rows if r["split"] == "eval")
    elif kind == "unknown":
        answers[0]["id"] = "missing-id"
    elif kind == "duplicate":
        answers[-1] = copy.deepcopy(answers[0])
    elif kind == "prompt":
        answers[0]["prompt_sha256"] = "0" * 64
    else:
        answers[0]["id"] = answers[0]["id"].upper()
    with pytest.raises(ValueError):
        run(pack, answers)


@pytest.mark.parametrize("name", ["pilot.jsonl", "locked.jsonl", "metadata.json"])
def test_rejects_modified_frozen_pack_bytes(pack, name):
    _, answers = answers_for(pack)
    digest = frozen(pack)
    with (pack / name).open("ab") as file:
        file.write(b" ")
    with pytest.raises(ValueError, match="checksum"):
        prepare(pack, digest, jsonl(answers), metadata(jsonl(answers)))


def test_independent_manifest_and_teacher_pins(pack):
    _, answers = answers_for(pack)
    content = jsonl(answers)
    with pytest.raises(ValueError, match="manifest checksum"):
        prepare(pack, "0" * 64, content, metadata(content))
    with pytest.raises(ValueError, match="provenance"):
        prepare(pack, frozen(pack), content + b" ", metadata(content))


@pytest.mark.parametrize("kind", ["id", "prompt", "group"])
def test_rejects_split_overlap_even_if_pack_hashes_refrozen(pack, kind):
    pilot = [json.loads(line) for line in (pack / "pilot.jsonl").read_text().splitlines()]
    locked = [json.loads(line) for line in (pack / "locked.jsonl").read_text().splitlines()]
    meta = json.loads((pack / "metadata.json").read_text())
    if kind == "id":
        locked[0]["id"] = pilot[0]["id"]
    elif kind == "prompt":
        locked[0]["prompt"] = " " + pilot[0]["prompt"].upper() + " "
    else:
        meta[locked[0]["id"]]["group"] = meta[pilot[0]["id"]]["group"]
    (pack / "locked.jsonl").write_bytes(jsonl(locked))
    (pack / "metadata.json").write_bytes(encode(meta))
    refreeze(pack, "locked.jsonl", "metadata.json")
    with pytest.raises(ValueError):
        run(pack, answers_for(pack)[1])


def test_train_selection_group_overlap_is_rejected(pack):
    pilot, answers = answers_for(pack)
    meta = json.loads((pack / "metadata.json").read_text())
    selection = next(row for row in pilot if row["split"] == "eval")
    meta[selection["id"]]["group"] = meta[pilot[0]["id"]]["group"]
    (pack / "metadata.json").write_bytes(encode(meta))
    refreeze(pack, "metadata.json")
    with pytest.raises(ValueError, match="group overlaps"):
        run(pack, answers)


@pytest.mark.parametrize("bad", [
    '{"action":"refuse","action":"refuse"}',
    '{"action":NaN}',
    '{"action":"refuse","extra":0}',
    "not-json",
])
def test_invalid_answers_fall_back_without_changing_training_set(pack, bad):
    original, answers = answers_for(pack)
    answers[0]["answer"] = bad
    baseline, teacher, report = run(pack, answers)
    assert json.loads(teacher.splitlines()[0]) == original[0]
    assert len(teacher.splitlines()) == len(baseline.splitlines()) == len(original)
    assert json.loads(report)["fallback"] == 1


def test_module_writes_new_private_output_directory_and_refuses_overwrite(pack, tmp_path):
    _, answer_rows = answers_for(pack)
    answers = jsonl(answer_rows)
    input_path, metadata_path = tmp_path / "answers.jsonl", tmp_path / "teacher.json"
    input_path.write_bytes(answers)
    metadata_path.write_bytes(metadata(answers))
    output = tmp_path / "output"
    command = [sys.executable, "-m", "model_training.eval.teacher_pilot",
               "--pack", str(pack), "--manifest-sha256", frozen(pack),
               "--answers", str(input_path), "--teacher-metadata", str(metadata_path),
               "--output-dir", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert len(load_rows(output / "baseline.jsonl", "json")) == 1360
    assert len(load_rows(output / "teacher.jsonl", "json")) == 1360
    before = (output / "provenance.json").read_bytes()
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 1 and (output / "provenance.json").read_bytes() == before
