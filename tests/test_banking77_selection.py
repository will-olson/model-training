from collections import Counter

import pytest

from codex.scripts.banking77_selection import build_rows


def test_stratified_selection_is_deterministic_and_disjoint():
    records = [{"text": f"label {label} utterance {i}", "label": label}
               for label in range(77) for i in range(20)]
    rows = build_rows(records)
    assert rows == build_rows(records)
    assert Counter(row["split"] for row in rows) == {"train": 1200, "eval": 160}
    assert len({row["id"] for row in rows}) == len(rows)
    assert len({row["target"] for row in rows if row["split"] == "eval"}) == 77


def test_missing_classes_are_rejected():
    with pytest.raises(ValueError, match="77 labels"):
        build_rows([{"text": "hello", "label": 0}])
