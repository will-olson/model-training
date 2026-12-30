import hashlib
import json

import pytest

from model_training.eval import canonical, digest
from model_training.service import held_snapshots
from tests.conftest import build_test_service


def test_held_rows_block_file_copy_and_uploaded_data(tmp_path, monkeypatch):
    svc, _ = build_test_service(tmp_path)
    rows = [
        {"id": "a", "split": "train", "prompt": "Route one", "target": "access"},
        {"id": "b", "split": "eval", "prompt": "Route two", "target": "billing"},
    ]
    fingerprint = digest(''.join(canonical(row) + '\n' for row in rows).encode())
    monkeypatch.setattr(held_snapshots, "CANONICAL_HELD", {fingerprint: "fixture"})
    copied = tmp_path / "copied.jsonl"
    copied.write_text(''.join(json.dumps(row, indent=None) + '\n' for row in rows))
    for arguments in ({"dataset_path": copied}, {"rows_override": rows}):
        with pytest.raises(ValueError, match="Held research dataset"):
            svc.plan_job(recipe_key="llama", **arguments)


def test_raw_only_snapshot_is_detected_by_bytes(tmp_path, monkeypatch):
    copied = tmp_path / "copy.jsonl"
    copied.write_bytes(b"historical fixture")
    monkeypatch.setattr(held_snapshots, "RAW_HELD", {hashlib.sha256(copied.read_bytes()).hexdigest(): "fixture"})
    with pytest.raises(ValueError, match="Held research dataset"):
        held_snapshots.refuse_held_snapshot("different canonical digest", copied)
    held_snapshots.refuse_held_snapshot("different canonical digest")
