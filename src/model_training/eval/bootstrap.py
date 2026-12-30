"""Held-out evaluation and 1,000-draw paired bootstrap comparison."""

from __future__ import annotations

import random
from typing import Any

from .graders import normalize
from .task_graders import TASK_METRICS, grade, validated_context


def evaluate(
    rows: list[dict[str, Any]],
    predictions: dict[str, Any],
    metric: str,
) -> dict[str, int]:
    flags: dict[str, int] = {}
    for row in rows:
        if row["split"] != "eval":
            continue
        try:
            value = predictions[row["id"]]
            if metric in TASK_METRICS:
                context = validated_context(metric, row["context"])
                flags[row["id"]] = int(isinstance(value, str) and len(value) <= 32768
                                       and grade(TASK_METRICS[metric], value, row["target"], context))
            else:
                flags[row["id"]] = int(
                    isinstance(value, str)
                    and len(value) <= 32768
                    and normalize(value, metric) == normalize(row["target"], metric)
                )
        except (ValueError, TypeError, SyntaxError, KeyError, RecursionError, AttributeError):
            flags[row["id"]] = 0
    return flags


def paired(baseline_flags: dict[str, int], candidate_flags: dict[str, int]) -> dict[str, Any]:
    if not baseline_flags or baseline_flags.keys() != candidate_flags.keys():
        raise ValueError("Need the same held-out IDs for paired evaluation")
    diffs = [candidate_flags[k] - baseline_flags[k] for k in sorted(baseline_flags)]
    n = len(diffs)
    rng = random.Random(42)
    draws = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(1000))
    return {
        "n": n,
        "baseline": sum(baseline_flags.values()) / n,
        "candidate": sum(candidate_flags.values()) / n,
        "gain": sum(diffs) / n,
        "interval": [draws[25], draws[974]],
        "better": diffs.count(1),
        "tied": diffs.count(0),
        "worse": diffs.count(-1),
        "by_id": {k: [baseline_flags[k], candidate_flags[k]] for k in baseline_flags},
        "warning": (
            "Small sample. Use for workflow checks only."
            if n < 30
            else "Bootstrap over evaluation rows. Check independence."
        ),
    }
