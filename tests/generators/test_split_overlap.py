import pytest

from generators.audit_independent.split_overlap import compare


def test_reports_exact_and_near_matches_without_prompts():
    train = [{"id": "t1", "prompt": "Please unlock my mobile banking account"},
             {"id": "t2", "prompt": "Find a missing wire transfer"}]
    selection = [{"id": "s1", "prompt": "  PLEASE unlock my mobile banking account  "},
                 {"id": "s2", "prompt": "Find a missing wire transfer today"},
                 {"id": "s3", "prompt": "I need a new debit card"}]
    report = compare(train, selection, threshold=0.5, include_matches=True)
    assert report["exact_prompt_rows"] == 1
    assert report["near_prompt_rows"] == 2
    assert report["same_id_rows"] == 0
    assert len(report["matches"]) == 2
    assert all("prompt" not in match for match in report["matches"])


def test_invalid_inputs_and_duplicate_ids_fail():
    row = {"id": "a", "prompt": "a valid prompt"}
    with pytest.raises(ValueError, match="Duplicate train IDs"):
        compare([row, row], [row])
    with pytest.raises(ValueError, match="Both train and selection"):
        compare([], [row])
    with pytest.raises(ValueError, match="Threshold"):
        compare([row], [row], threshold=float("nan"))


def test_wordless_prompts_are_not_reported_as_similar():
    row = {"id": "a", "prompt": "?!"}
    with pytest.raises(ValueError, match="no words"):
        compare([row], [{"id": "b", "prompt": "?!"}])
