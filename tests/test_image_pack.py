import hashlib
import json

import pytest

from model_training.eval.image_pack import create_pack


pytest.importorskip("PIL")


def _dataset(tmp_path):
    rows = [
        {"id": "a", "split": "eval", "prompt": "Invoice total: $12\nReturn JSON.", "target": '{"total":12}'},
        {"id": "b", "split": "eval", "prompt": "Invoice total: $35\nReturn JSON.", "target": '{"total":35}'},
    ]
    path = tmp_path / "locked.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_image_pack_separates_requests_from_answers(tmp_path):
    dataset, checksum = _dataset(tmp_path)
    output = tmp_path / "pack"
    assert create_pack(dataset, checksum, output) == 2
    requests = [json.loads(line) for line in (output / "requests.jsonl").read_text().splitlines()]
    references = json.loads((output / "references.json").read_text())
    assert set(references) == {"a", "b"}
    assert all("target" not in request and (output / request["image"]).is_file() for request in requests)
    assert json.loads((output / "manifest.json").read_text())["source_sha256"] == checksum
    with pytest.raises(FileExistsError):
        create_pack(dataset, checksum, output)


def test_rejects_modified_and_training_datasets(tmp_path):
    dataset, checksum = _dataset(tmp_path)
    with pytest.raises(ValueError, match="checksum"):
        create_pack(dataset, "0" * 64, tmp_path / "bad")
    dataset.write_text(dataset.read_text().replace('"eval"', '"train"'))
    with pytest.raises(ValueError, match="locked eval"):
        create_pack(dataset, hashlib.sha256(dataset.read_bytes()).hexdigest(), tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
