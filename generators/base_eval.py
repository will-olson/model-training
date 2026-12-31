"""Offline base-eval scorer for challenge-only JSONL datasets.

QUEUE-001: `train eval score` rejects challenge-only files because it requires
both train and eval splits, and model-recipe defaults (exact/python/crm) are not
the task JSON metric. This module scores a predictions file against a challenge
JSONL without calling a paid job and without loading model weights.

Usage:
  uv run --with-requirements generators/requirements.txt python -m generators.base_eval --help
  uv run --with-requirements generators/requirements.txt python -m generators.base_eval \
      --task support-escalation --dataset out/high_roi_private/vespera_support/challenge.jsonl \
      --model meta-llama/Llama-3.2-3B-Instruct --dry-run --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TASK_METRICS = {
    "support-escalation": "json",
    "doc-to-json": "json",
    "tool-router": "json",
    "reconciliation-messy": "json",
}

MODEL_IDS = {
    "llama": "meta-llama/Llama-3.2-3B-Instruct",
    "qwen-small": "Qwen/Qwen3-0.6B",
    "nemotron": "nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1",
    "mistral": "mistralai/Mistral-7B-Instruct-v0.3",
}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _canonical(value: Any) -> Any:
    if isinstance(value, str):
        text = value.strip()
        try:
            return json.loads(text)
        except Exception:
            return text
    return value


def _equal(pred: Any, target: Any) -> bool:
    return _strict_equal(_canonical(pred), _canonical(target))


def _strict_equal(left: Any, right: Any) -> bool:
    """JSON equality: booleans are not equal to numbers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_strict_equal(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_strict_equal(a, b) for a, b in zip(left, right))
    return left == right


def oracle_predictions(rows: list[dict[str, Any]]) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in rows:
        target = row.get("target")
        out[str(row["id"])] = target if isinstance(target, str) else json.dumps(target, sort_keys=True)
    return out


def score_rows(rows: list[dict[str, Any]], predictions: dict[str, Any]) -> dict[str, Any]:
    ids = [str(row["id"]) for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate dataset IDs")
    unknown = set(predictions) - set(ids)
    if unknown:
        raise ValueError("Predictions contain unknown IDs")
    by_id: dict[str, int] = {}
    missing = 0
    passed = 0
    for row in rows:
        rid = str(row["id"])
        if rid not in predictions:
            missing += 1
            by_id[rid] = 0
            continue
        ok = _equal(predictions[rid], row.get("target"))
        by_id[rid] = int(ok)
        passed += int(ok)
    n = len(rows)
    return {
        "n": n,
        "passed": passed,
        "missing_predictions": missing,
        "score": round(passed / n, 6) if n else 0.0,
        "by_id": by_id,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m generators.base_eval",
        description="Offline JSON scoring of base-model predictions on a challenge-only dataset. Does not run inference or submit jobs.",
    )
    ap.add_argument("--task", required=True, choices=sorted(TASK_METRICS), help="Task recipe key. Scoring uses the task JSON metric.")
    ap.add_argument("--dataset", required=True, type=Path, help="Challenge JSONL. Train split is not required.")
    ap.add_argument("--model", required=True, help="Base model id recorded in the report. Weights are not loaded.")
    ap.add_argument("--predictions", type=Path, default=None, help="JSON object mapping row id to prediction string.")
    ap.add_argument("--dry-run", action="store_true", help="Score the dataset targets against themselves. Validates parsing and the JSON metric offline.")
    ap.add_argument("--json", action="store_true", help="Emit JSON.")
    args = ap.parse_args(argv)

    if not args.dataset.exists():
        print(json.dumps({"error": f"dataset not found: {args.dataset}"}))
        return 2
    rows = _read_jsonl(args.dataset)
    if not rows:
        print(json.dumps({"error": "dataset is empty"}))
        return 2

    if args.dry_run:
        predictions = oracle_predictions(rows)
        mode = "dry-run-oracle"
    elif args.predictions is None:
        print(json.dumps({
            "error": "provide --predictions or --dry-run",
            "hint": "This command scores predictions offline. It does not download or run the base model.",
        }))
        return 2
    else:
        def unique_pairs(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate JSON keys in predictions")
                result[key] = value
            return result
        try:
            predictions = json.loads(args.predictions.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
        except (ValueError, OSError) as exc:
            print(json.dumps({"error": str(exc)}))
            return 2
        if not isinstance(predictions, dict):
            print(json.dumps({"error": "predictions must be a JSON object of id -> prediction"}))
            return 2
        mode = "predictions"

    try:
        result = score_rows(rows, predictions)
    except (ValueError, KeyError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    result.update({
        "task": args.task,
        "metric": TASK_METRICS[args.task],
        "model": args.model,
        "dataset": str(args.dataset),
        "mode": mode,
        "splits": sorted({str(r.get("split")) for r in rows}),
        "inference_ran": False,
    })
    print(json.dumps(result if args.json else {k: result[k] for k in result if k != "by_id"}, indent=2))
    return 0 if result["missing_predictions"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
