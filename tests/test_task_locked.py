import hashlib
import json
from pathlib import Path

import pytest

from model_training.eval.task_locked import prepare, score


ROOT = Path(__file__).resolve().parents[1]


def test_locked_scoring_is_descriptive_and_never_promotes_synthetic_pack():
    pack = ROOT / "recipes" / "sql-query"
    checksum = hashlib.sha256((pack / "manifest.json").read_bytes()).hexdigest()
    prepared = prepare(pack, checksum)
    candidate = {row["id"]: row["target"] for row in prepared["rows"]}
    baseline = dict.fromkeys(candidate, "{}")
    result = score(prepared, baseline, candidate)
    assert result["baseline"] == 0
    assert result["candidate"] == 1
    assert result["declared_groups"] >= 40
    assert result["decision"] == "inconclusive"
    with pytest.raises(ValueError, match="exactly"):
        score(prepared, {}, candidate)
    with pytest.raises(ValueError, match="checksum"):
        prepare(pack, "0" * 64)


def test_duplicate_prediction_keys_are_rejected():
    from model_training.eval.task_locked import _json

    with pytest.raises(ValueError, match="Duplicate"):
        _json(b'{"a":"first","a":"second"}')
