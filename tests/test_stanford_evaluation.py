import copy
import importlib.util
from pathlib import Path

import pytest

# The independently developed package initializer may depend on unfinished modules.
_path = Path(__file__).resolve().parents[1] / "src/model_training/stanford/evaluation.py"
_spec = importlib.util.spec_from_file_location("stanford_evaluation", _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
compare, diagnose, validate_benchmark = (
    _module.compare, _module.diagnose, _module.validate_benchmark
)


def record(row_id="one", *, lecture="lecture-1", split="locked", verdict="supported",
           task="lecture-check"):
    source = f"Passage for {lecture}. The measured value is 5."
    row = {
        "id": row_id,
        "task": task,
        "split": split,
        "course_id": "course-1",
        "lecture_id": lecture,
        "source_id": f"source-{lecture}",
        "source_text": source,
        "prompt": "What does this passage say?",
        "reference_answer": "An independently written answer.",
        "reference_author": "author",
        "independent_reference": True,
        "human_verified": True,
        "reference_quote": "The measured value is 5.",
        "rubric": [
            {"id": "accuracy", "description": "Correctly interpret the passage."},
            {"id": "coverage", "description": "Address the question completely."},
        ],
    }
    if task == "lecture-check":
        row["expected_verdict"] = verdict
        if verdict == "not_covered":
            row["reference_quote"] = None
    return row


def prediction(row, *, quote="The measured value is 5.", verdict="supported"):
    return {
        "answer": "A model answer.",
        "quote": quote,
        "verdict": verdict,
        "citations": [
            {key: row[key] for key in ("source_id", "course_id", "lecture_id")}
        ],
    }


def review(accuracy=1, coverage=1, *, verified=True):
    return {
        "human_verified": verified,
        "reviewer": "reviewer",
        "scores": {"accuracy": accuracy, "coverage": coverage},
    }


def test_invalid_reference_quotes_and_not_covered_fake_quote_rejected():
    row = record()
    for bad_quote in ("The measured value is 6.", "", "measured value is 5!"):
        bad = {**row, "reference_quote": bad_quote}
        with pytest.raises(ValueError, match="quote"):
            validate_benchmark([bad])
    bad = record(verdict="not_covered")
    bad["reference_quote"] = "The measured value is 5."
    with pytest.raises(ValueError, match="not_covered"):
        validate_benchmark([bad])


def test_diagnostics_do_not_confuse_verbatim_quotes_with_meaning():
    row = record()
    result = diagnose(row, prediction(row, verdict="contradicted"))
    assert result["quote_exact"] and result["citation_valid"]
    assert result["evidence_format_valid"]
    assert not result["verdict_matches_reference"]
    assert result["semantic_correctness"] is None
    result = diagnose(row, prediction(row, quote="The measured value is 6."))
    assert not result["quote_exact"]
    assert not result["evidence_format_valid"]
    invalid = diagnose(row, prediction(row, verdict="unknown"))
    assert not invalid["verdict_valid"]
    assert not invalid["evidence_format_valid"]


def test_missing_evidence_and_citations():
    row = record(verdict="not_covered")
    result = diagnose(row, prediction(row, quote=None, verdict="not_covered"))
    assert result["verdict_matches_reference"]
    assert result["evidence_format_valid"] and not result["quote_exact"]
    fake = diagnose(row, prediction(row, verdict="not_covered"))
    assert fake["quote_exact"] and not fake["evidence_format_valid"]
    wrong = diagnose(row, prediction(row, verdict="supported"))
    assert wrong["evidence_format_valid"] and not wrong["verdict_matches_reference"]
    no_evidence = diagnose(record(), prediction(row, quote=None, verdict="supported"))
    assert not no_evidence["evidence_format_valid"]
    pred = prediction(row, quote=None, verdict="not_covered")
    pred["citations"][0]["lecture_id"] = "wrong"
    assert not diagnose(row, pred)["citation_valid"]
    pred = prediction(row, quote=None, verdict="not_covered")
    pred["citations"].append({"source_id": "fake", "course_id": "x", "lecture_id": "x"})
    assert not diagnose(row, pred)["citation_valid"]


def test_advisor_quote_and_citation_are_diagnostics_only():
    row = record(task="lecture-advisor")
    pred = prediction(row)
    assert diagnose(row, pred)["evidence_format_valid"]
    pred["quote"] = "fabricated"
    assert not diagnose(row, pred)["evidence_format_valid"]
    assert diagnose(row, pred)["semantic_correctness"] is None


def test_lecture_source_and_text_split_isolation():
    train = record("train", split="train")
    heldout = record("test", split="locked")
    with pytest.raises(ValueError, match="Lecture"):
        validate_benchmark([train, heldout])
    heldout = record("test", lecture="lecture-2")
    validate_benchmark([train, heldout])
    heldout["source_id"] = train["source_id"]
    with pytest.raises(ValueError, match="Source ID"):
        validate_benchmark([train, heldout])
    heldout["source_id"] = "other"
    heldout["source_text"] = train["source_text"]
    with pytest.raises(ValueError, match="Source text"):
        validate_benchmark([train, heldout])


def test_unreviewed_or_nonindependent_is_inconclusive():
    row = record()
    pred = {row["id"]: prediction(row)}
    for before, after in ((None, None), ({"one": review(verified=False)}, {"one": review()}),
                          ({"one": review()}, None)):
        result = compare([row], pred, pred, before, after)
        assert result["decision"] == "inconclusive"
        assert result["gain"] is None and result["reviewed_n"] == 0
    row["human_verified"] = False
    result = compare([row], pred, pred, {"one": review()}, {"one": review()})
    assert result["gain"] is None
    row["human_verified"] = True
    row["independent_reference"] = False
    assert compare([row], pred, pred, {"one": review()}, {"one": review()})["gain"] is None


def test_paired_aggregation_and_rubric_level_regressions():
    rows = [record("a"), record("b", lecture="lecture-2", verdict="not_covered")]
    before = {"a": prediction(rows[0]), "b": prediction(rows[1], quote=None, verdict="not_covered")}
    after = copy.deepcopy(before)
    # Human scores are the only semantic ground truth, including for bad diagnostics.
    after["a"]["quote"] = "incorrect quote"
    baseline_reviews = {"a": review(1, 0), "b": review(0, 0)}
    candidate_reviews = {"a": review(0, 1), "b": review(1, 1)}
    result = compare(rows, before, after, baseline_reviews, candidate_reviews)
    assert result["baseline"] == 0.25
    assert result["candidate"] == 0.75
    assert result["gain"] == 0.5
    assert result["items"][0]["delta"] == 0
    assert result["items"][0]["regression"]
    assert result["items"][0]["rubric_deltas"]["accuracy"] == -1
    assert not result["items"][0]["candidate_diagnostics"]["quote_exact"]
    assert result["items"][1]["reference_verdict"] == "not_covered"
    assert result["not_covered_verdict_diagnostic"] == {
        "n": 1, "baseline": 1.0, "candidate": 1.0
    }
    assert result["interval_95"] is None and result["decision"] == "inconclusive"


def test_bootstrap_is_deterministic_and_clustered_by_lecture():
    rows = []
    for i in range(30):
        rows.append(record(f"{i:02}", lecture=f"lecture-{i}"))
    rows.append(record("extra", lecture="lecture-0"))
    baseline = {r["id"]: prediction(r) for r in rows}
    reviews_before = {r["id"]: review(0, 0) for r in rows}
    reviews_after = {r["id"]: review(int(r["lecture_id"] == "lecture-0"), 0) for r in rows}
    kwargs = dict(bootstrap_draws=200, seed=7)
    first = compare(rows, baseline, baseline, reviews_before, reviews_after, **kwargs)
    second = compare(list(reversed(rows)), baseline, baseline, reviews_before, reviews_after, **kwargs)
    assert first["interval_95"] == second["interval_95"]
    assert first["lecture_count"] == 30
    assert first["bootstrap"]["unit"] == "lecture"
    assert first["gain"] == pytest.approx(1 / 31)
    assert first["interval_95"] is not None
    assert first["decision"] == "inconclusive"


@pytest.mark.parametrize("bad_score", [True, float("nan"), float("inf"), -0.1, 1.1, "1", 10 ** 400])
def test_invalid_human_scores_rejected(bad_score):
    row = record()
    pred = {"one": prediction(row)}
    with pytest.raises(ValueError, match="scores"):
        compare([row], pred, pred, {"one": review(bad_score)}, {"one": review()})


def test_reject_incomplete_reviews_and_mismatched_predictions():
    row = record()
    pred = {"one": prediction(row)}
    bad = review()
    del bad["scores"]["accuracy"]
    with pytest.raises(ValueError, match="rubric"):
        compare([row], pred, pred, {"one": bad}, {"one": review()})
    with pytest.raises(ValueError, match="selected IDs"):
        compare([row], {}, pred)
    with pytest.raises(ValueError, match="unknown IDs"):
        compare([row], pred, pred, {"extra": review()})


def test_task_selection_checks_full_benchmark_isolation():
    check = record("check")
    advisor = record("advisor", task="lecture-advisor")
    pred = {"check": prediction(check)}
    with pytest.raises(ValueError, match="each task"):
        compare([check, advisor], pred, pred)
    result = compare([check, advisor], pred, pred, task="lecture-check")
    assert result["task"] == "lecture-check" and result["n"] == 1
    leaking = record("train", split="train", task="lecture-advisor")
    with pytest.raises(ValueError, match="Lecture"):
        compare([check, advisor, leaking], pred, pred, task="lecture-check")
