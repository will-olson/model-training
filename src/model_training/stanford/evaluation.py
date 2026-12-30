"""Offline, human-scored lecture evaluation; no inference or network access.

API:
    validate_benchmark(records) -> None
    diagnose(record, prediction) -> dict
    compare(records, baseline, candidate, baseline_reviews=None,
            candidate_reviews=None, *, split="locked", task=None,
            bootstrap_draws=1000, seed=42) -> dict

Each record is a mapping with id, task ("lecture-check" or "lecture-advisor"),
split ("train", "selection", or "locked"), course_id, lecture_id, source_id,
source_text, prompt, reference_answer, reference_author, independent_reference
and human_verified (booleans), and a nonempty rubric list of mappings with
unique id and description. A lecture-check record additionally has
expected_verdict ("supported", "contradicted", or "not_covered"). Its
reference_quote is null for not_covered, and a verbatim source substring for
the other verdicts. Advisor records also require a verbatim reference_quote.
Lecture and source IDs must be globally unique identifiers.

Predictions are keyed by record ID and contain answer (text), quote (text or
null), and citations (a list of {source_id, course_id, lecture_id} mappings).
Check predictions also contain verdict. Invalid model verdicts and quotes are
diagnosed, not credited as semantic judgments. Every citation must identify
the exact supplied source and lecture; external citations are not verified.

Reviews, when provided, are keyed by record ID and contain human_verified
(bool), reviewer (nonempty text when verified), and scores (rubric ID to
number in [0, 1]). A verified review must score every rubric item. Omitted or
unverified reviews yield inconclusive results, never an automatic score.
Scores are caller-supplied human judgments, not verified provenance. Paired
aggregation weights each record equally after averaging its rubric scores.
Bootstrap resamples entire lectures, preserving item pairing; intervals are
suppressed below 30 lectures. A separate not_covered verdict-match rate is a
diagnostic, not a human rubric score. Results never make a significance or
pass claim. Select task when a split contains both tasks; all benchmark records
are checked for split leakage before task selection.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping

_VERDICTS = frozenset({"supported", "contradicted", "not_covered"})
_SPLITS = frozenset({"train", "selection", "locked"})
_TASKS = frozenset({"lecture-check", "lecture-advisor"})
_MAX_TEXT = 1_000_000


def _text(value, label, *, identifier=False):
    if not isinstance(value, str) or not value.strip() or len(value) > _MAX_TEXT:
        raise ValueError(f"{label} must be nonempty text")
    if identifier and value != value.strip():
        raise ValueError(f"{label} must not have surrounding whitespace")
    return value


def _mapping(value, label):
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a mapping")
    return value


def _bool(value, label):
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean")
    return value


def _key(value):
    return " ".join(value.casefold().split())


def _quote_matches(quote, source):
    return (
        isinstance(quote, str)
        and bool(quote.strip())
        and "[inaudible]" not in quote.casefold()
        and quote in source
    )


def _validate_record(record):
    _mapping(record, "record")
    for field in ("id", "task", "split", "course_id", "lecture_id", "source_id"):
        _text(record.get(field), field, identifier=True)
    for field in ("source_text", "prompt", "reference_answer", "reference_author"):
        _text(record.get(field), field)
    for field in ("independent_reference", "human_verified"):
        _bool(record.get(field), field)
    if record["task"] not in _TASKS or record["split"] not in _SPLITS:
        raise ValueError("Invalid task or split")
    rubric = record.get("rubric")
    if not isinstance(rubric, list) or not rubric:
        raise ValueError("rubric must be a nonempty list")
    rubric_ids = set()
    for criterion in rubric:
        _mapping(criterion, "rubric criterion")
        criterion_id = _text(criterion.get("id"), "rubric id", identifier=True)
        _text(criterion.get("description"), "rubric description")
        if _key(criterion_id) in rubric_ids:
            raise ValueError("Duplicate rubric ID")
        rubric_ids.add(_key(criterion_id))
    quote = record.get("reference_quote")
    if record["task"] == "lecture-check":
        verdict = record.get("expected_verdict")
        if not isinstance(verdict, str) or verdict not in _VERDICTS:
            raise ValueError("Invalid expected verdict")
        if verdict == "not_covered":
            if quote is not None:
                raise ValueError("not_covered cannot have a reference quote")
            return
    if not _quote_matches(quote, record["source_text"]):
        raise ValueError("Reference quote must be a verbatim, audible source substring")


def validate_benchmark(records):
    """Validate benchmark records and enforce lecture/source split isolation."""
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a nonempty list")
    ids, lectures, sources, texts = set(), {}, {}, {}
    for record in records:
        _validate_record(record)
        record_id = _key(record["id"])
        if record_id in ids:
            raise ValueError("Duplicate record ID")
        ids.add(record_id)
        lecture = _key(record["lecture_id"])
        course = _key(record["course_id"])
        source = _key(record["source_id"])
        split = record["split"]
        if lecture in lectures and lectures[lecture] != (course, split):
            raise ValueError("Lecture appears in multiple courses or splits")
        lectures[lecture] = (course, split)
        source_identity = (lecture, course, split, record["source_text"])
        if source in sources and sources[source] != source_identity:
            raise ValueError("Source ID has inconsistent content, lecture, or split")
        sources[source] = source_identity
        text_key = _key(record["source_text"])
        if text_key in texts and texts[text_key] != (lecture, split):
            raise ValueError("Source text appears in multiple lectures or splits")
        texts[text_key] = (lecture, split)


def diagnose(record, prediction):
    """Return structural diagnostics only; none establishes semantic correctness."""
    _validate_record(record)
    _mapping(prediction, "prediction")
    _text(prediction.get("answer"), "prediction answer")
    quote = prediction.get("quote")
    if quote is not None and (not isinstance(quote, str) or len(quote) > _MAX_TEXT):
        raise ValueError("prediction quote must be text or null")
    citations = prediction.get("citations")
    if not isinstance(citations, list):
        raise ValueError("prediction citations must be a list")
    for citation in citations:
        _mapping(citation, "citation")
        for field in ("source_id", "course_id", "lecture_id"):
            _text(citation.get(field), f"citation {field}", identifier=True)
    citation_valid = bool(citations) and all(
        all(citation[field] == record[field] for field in ("source_id", "course_id", "lecture_id"))
        for citation in citations
    )
    quote_exact = _quote_matches(quote, record["source_text"])
    result = {
        "citation_valid": citation_valid,
        "quote_exact": quote_exact,
        "semantic_correctness": None,
    }
    if record["task"] == "lecture-check":
        verdict = prediction.get("verdict")
        if not isinstance(verdict, str) or len(verdict) > _MAX_TEXT:
            raise ValueError("prediction verdict must be text")
        result["verdict_valid"] = verdict in _VERDICTS
        result["verdict_matches_reference"] = verdict in _VERDICTS and verdict == record["expected_verdict"]
        result["evidence_format_valid"] = (
            quote is None if verdict == "not_covered"
            else quote_exact if verdict in _VERDICTS else False
        )
    else:
        result["evidence_format_valid"] = quote_exact
    return result


def _review(record, review):
    if review is None:
        return None
    _mapping(review, "review")
    verified = _bool(review.get("human_verified"), "review human_verified")
    reviewer = review.get("reviewer")
    if verified or reviewer is not None:
        _text(reviewer, "reviewer")
    scores = review.get("scores", {})
    _mapping(scores, "review scores")
    rubric_ids = {criterion["id"] for criterion in record["rubric"]}
    if not set(scores) <= rubric_ids or (verified and set(scores) != rubric_ids):
        raise ValueError("Review scores must match the rubric")
    for score in scores.values():
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError("Rubric scores must be numbers")
        if not 0 <= score <= 1 or not math.isfinite(score):
            raise ValueError("Rubric scores must be finite numbers in [0, 1]")
    return dict(scores) if verified else None


def compare(records, baseline, candidate, baseline_reviews=None, candidate_reviews=None,
            *, split="locked", task=None, bootstrap_draws=1000, seed=42):
    """Compare matched predictions using verified human rubric scores only."""
    validate_benchmark(records)
    if not isinstance(split, str) or split not in _SPLITS:
        raise ValueError("Invalid split")
    if task is not None and (not isinstance(task, str) or task not in _TASKS):
        raise ValueError("Invalid task")
    if (isinstance(bootstrap_draws, bool) or not isinstance(bootstrap_draws, int)
            or not 1 <= bootstrap_draws <= 100_000):
        raise ValueError("bootstrap_draws must be an integer from 1 to 100000")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    selected = sorted((row for row in records if row["split"] == split
                       and (task is None or row["task"] == task)), key=lambda row: row["id"])
    if not selected:
        raise ValueError("No records in selected split")
    if len({row["task"] for row in selected}) != 1:
        raise ValueError("Evaluate each task separately")
    ids = {row["id"] for row in selected}
    for label, predictions in (("baseline", baseline), ("candidate", candidate)):
        _mapping(predictions, label)
        if set(predictions) != ids:
            raise ValueError(f"{label} predictions must match selected IDs exactly")
    reviews = []
    for label, supplied in (("baseline reviews", baseline_reviews), ("candidate reviews", candidate_reviews)):
        if supplied is None:
            supplied = {}
        _mapping(supplied, label)
        if not set(supplied) <= ids:
            raise ValueError(f"{label} contain unknown IDs")
        reviews.append(supplied)

    items, groups = [], {}
    fully_reviewed = True
    for record in selected:
        row_id = record["id"]
        before_diagnostic = diagnose(record, baseline[row_id])
        after_diagnostic = diagnose(record, candidate[row_id])
        before_scores = _review(record, reviews[0].get(row_id))
        after_scores = _review(record, reviews[1].get(row_id))
        trusted = (record["human_verified"] and record["independent_reference"]
                   and before_scores is not None and after_scores is not None)
        item = {
            "id": row_id, "lecture_id": record["lecture_id"],
            "reference_verdict": record.get("expected_verdict"),
            "baseline_diagnostics": before_diagnostic,
            "candidate_diagnostics": after_diagnostic,
            "baseline_score": None, "candidate_score": None, "delta": None,
            "rubric_deltas": None, "regression": None,
        }
        if trusted:
            before = sum(before_scores.values()) / len(before_scores)
            after = sum(after_scores.values()) / len(after_scores)
            deltas = {key: after_scores[key] - before_scores[key] for key in before_scores}
            item.update(baseline_score=before, candidate_score=after, delta=after - before,
                        rubric_deltas=deltas,
                        regression=any(delta < 0 for delta in deltas.values()))
            groups.setdefault(_key(record["lecture_id"]), []).append((before, after))
        else:
            fully_reviewed = False
        items.append(item)

    result = {
        "task": selected[0]["task"], "split": split, "n": len(selected),
        "lecture_count": len({_key(row["lecture_id"]) for row in selected}),
        "reviewed_n": sum(item["delta"] is not None for item in items),
        "decision": "inconclusive",
        "baseline": None, "candidate": None, "gain": None, "interval_95": None,
        "not_covered_verdict_diagnostic": None,
        "bootstrap": {"unit": "lecture", "draws": bootstrap_draws, "seed": seed},
        "items": items,
        "warnings": [
            "Structural diagnostics do not establish semantic correctness.",
            "Human verification, reference independence, and prediction provenance are caller supplied.",
            "Descriptive comparison only; no significance or pass claim is made.",
        ],
    }
    if not fully_reviewed:
        result["warnings"].append("Missing verified human references or rubric reviews; aggregation withheld.")
        return result

    result["baseline"] = sum(item["baseline_score"] for item in items) / len(items)
    result["candidate"] = sum(item["candidate_score"] for item in items) / len(items)
    result["gain"] = result["candidate"] - result["baseline"]
    missing = [item for item in items if item["reference_verdict"] == "not_covered"]
    if missing:
        result["not_covered_verdict_diagnostic"] = {
            "n": len(missing),
            "baseline": sum(item["baseline_diagnostics"]["verdict_matches_reference"]
                            for item in missing) / len(missing),
            "candidate": sum(item["candidate_diagnostics"]["verdict_matches_reference"]
                             for item in missing) / len(missing),
        }
    if len(groups) < 30:
        result["warnings"].append("Fewer than 30 lectures; bootstrap interval suppressed.")
    else:
        rng = random.Random(seed)
        lectures = [groups[key] for key in sorted(groups)]
        gains = []
        for _ in range(bootstrap_draws):
            sample = rng.choices(lectures, k=len(lectures))
            gains.append(sum(after - before for group in sample for before, after in group)
                         / sum(len(group) for group in sample))
        gains.sort()
        result["interval_95"] = [
            gains[int(0.025 * (len(gains) - 1))],
            gains[int(0.975 * (len(gains) - 1))],
        ]
    return result
