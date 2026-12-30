import hashlib
import json
from pathlib import Path

import pytest

from model_training.eval.task_locked import prepare, score
from model_training.eval.task_selection import select


ROOT = Path(__file__).resolve().parents[1]


def test_locked_scoring_can_pass_with_selection_evidence():
    pack = ROOT / "recipes" / "sql-query"
    checksum = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    prepared = prepare(pack, checksum)
    candidate = {row["id"]: row["target"] for row in prepared["rows"]}
    baseline = dict.fromkeys(candidate, "{}")
    selection_rows = [json.loads(line) for line in (pack / "pilot.jsonl").read_text().splitlines()]
    selection = {row["id"]: row["target"] for row in selection_rows if row["split"] == "eval"}
    chosen = select(pack, checksum, {"good": selection, "bad": dict.fromkeys(selection, "{}")})
    descriptive = score(prepared, baseline, candidate)
    assert descriptive["baseline"] == 0
    assert descriptive["candidate"] == 1
    assert descriptive["declared_groups"] >= 40
    assert descriptive["decision"] == "inconclusive"
    result = score(prepared, baseline, candidate, chosen)
    assert result["decision"] == "passed"
    with pytest.raises(ValueError, match="exactly"):
        score(prepared, {}, candidate)
    with pytest.raises(ValueError, match="checksum"):
        prepare(pack, "0" * 64)


def test_duplicate_prediction_keys_are_rejected():
    from model_training.eval.task_locked import _json

    with pytest.raises(ValueError, match="Duplicate"):
        _json(b'{"a":"first","a":"second"}')
