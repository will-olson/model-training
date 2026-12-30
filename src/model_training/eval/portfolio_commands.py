"""Shared CLI/MCP helpers for unverified portfolio baseline selection."""

import math

from model_training.eval import canonical, digest, portfolio

_WARNING = (
    "The selection report and prediction provenance are unverified; the locked baseline "
    "has not been shown to use the selected prompt or model."
)


def select(prepared, predictions_path):
    """Score supplied selection predictions and retain their provenance caveat."""
    selection = portfolio.select_baseline(prepared, portfolio._json(portfolio._read(predictions_path)))
    return {
        **selection,
        "manifest_sha256": prepared["manifest_sha256"],
        "warnings": [_WARNING, "Best only among the supplied baseline candidates."],
    }


def read_selection(prepared, path):
    """Validate report consistency, not its authorship or prediction provenance."""
    selection = portfolio._json(portfolio._read(path))
    ids = sorted(row["id"] for row in prepared["train"] if row["split"] == "eval")
    scores = selection.get("scores") if isinstance(selection, dict) else None
    valid = (
        bool(ids) and isinstance(scores, dict) and bool(scores)
        and all(isinstance(name, str) and name.strip() and type(value) in (int, float)
                and math.isfinite(value) and 0 <= value <= 1 for name, value in scores.items())
        and selection.get("selection_ids_sha256") == digest(canonical(ids).encode())
        and selection.get("selected") == min(scores, key=lambda name: (-scores[name], name))
        and selection.get("manifest_sha256", prepared["manifest_sha256"]) == prepared["manifest_sha256"]
    )
    if not valid:
        raise ValueError("Invalid baseline-selection report or mismatched selection data")
    return selection


def _unverified(result, selection):
    result["gate"]["selection_report_consistent"] = result["gate"]["baseline_selected_on_selection"]
    result["gate"]["baseline_selected_on_selection"] = None
    result["gate"]["decision"] = "inconclusive"
    result["baseline_selection"] = selection
    result["warnings"].append(_WARNING)
    return result


def score(prepared, baseline_path, candidate_path, selection_path):
    selection = read_selection(prepared, selection_path)
    baseline = portfolio._json(portfolio._read(baseline_path))
    candidate = portfolio._json(portfolio._read(candidate_path))
    result = portfolio.score(prepared, baseline, candidate, baseline_selection=selection)
    return _unverified(result, selection)


def run(prepared, adapter, python, selection_path):
    selection = read_selection(prepared, selection_path)
    predictions, metadata = portfolio.infer(prepared, adapter, python=python)
    result = portfolio.score(
        prepared, predictions["baseline"], predictions["candidate"],
        source="offline local inference", metadata=metadata, baseline_selection=selection,
    )
    return _unverified(result, selection)
