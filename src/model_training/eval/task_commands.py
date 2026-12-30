"""Shared file-based entry points for the seven-task CLI and MCP tools."""

from pathlib import Path

from model_training.eval import task_locked, task_selection


def select_baseline(pack: str | Path, manifest_sha256: str, predictions: str | Path):
    """Rank supplied selection-split predictions without claiming their provenance."""
    data = task_locked._json(Path(predictions).read_bytes())
    return task_selection.select(Path(pack), manifest_sha256, data)


def score_locked(
    pack: str | Path,
    manifest_sha256: str,
    baseline: str | Path,
    candidate: str | Path,
    baseline_selection: str | Path | None = None,
):
    """Score paired locked predictions and apply the pilot pass rule when selection is supplied."""
    prepared = task_locked.prepare(Path(pack), manifest_sha256)
    before = task_locked._json(Path(baseline).read_bytes())
    after = task_locked._json(Path(candidate).read_bytes())
    selection = None
    if baseline_selection is not None:
        selection = task_locked._json(Path(baseline_selection).read_bytes())
    return task_locked.score(prepared, before, after, selection)
