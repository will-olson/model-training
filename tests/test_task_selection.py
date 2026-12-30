import hashlib
import json
from pathlib import Path

import pytest

from model_training.eval.task_selection import select


ROOT = Path(__file__).resolve().parents[1]


def test_selects_only_among_supplied_selection_predictions():
    pack = ROOT / "recipes" / "tool-router"
    checksum = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    rows = [json.loads(line) for line in (pack / "pilot.jsonl").read_text().splitlines()]
    targets = {row["id"]: row["target"] for row in rows if row["split"] == "eval"}
    bad = dict.fromkeys(targets, "{}")
    result = select(pack, checksum, {"plain": bad, "examples": targets})
    assert result["selected"] == "examples"
    assert result["scores"] == {"plain": 0.0, "examples": 1.0}
    assert result["n"] == 160
    with pytest.raises(ValueError, match="selection IDs"):
        select(pack, checksum, {"plain": bad, "missing": {}})
