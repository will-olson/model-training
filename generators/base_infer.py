"""Offline planner for base-model inference on challenge files.

QUEUE-002: plan zero-shot or policy-in-prompt base evaluation without submitting
a paid job. The plan names the predictions file that generators.base_eval scores.

  uv run --with-requirements generators/requirements.txt python -m generators.base_infer \
      --task support-escalation --dataset <challenge.jsonl> --model <id> \
      --mode zero-shot --dry-run --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

MODES = ("zero-shot", "policy-in-prompt")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _count(path: Path) -> int:
    return sum(1 for line in path.open(encoding="utf-8") if line.strip())


def plan(task: str, dataset: Path, model: str, mode: str, out: Path) -> dict[str, Any]:
    digest = _sha256(dataset)
    key_src = f"{task}|{model}|{mode}|{digest}|{dataset.as_posix()}"
    idem = hashlib.sha256(key_src.encode("utf-8")).hexdigest()
    return {
        "task": task,
        "model": model,
        "mode": mode,
        "dataset": str(dataset),
        "dataset_sha256": digest,
        "rows": _count(dataset),
        "predictions_path": str(out),
        "predictions_format": "JSON object mapping row id to prediction string",
        "idempotency_key": idem,
        "submitted": False,
        "paid": False,
        "inference_ran": False,
        "score_command": (
            "uv run --with-requirements generators/requirements.txt python -m generators.base_eval "
            f"--task {task} --dataset {dataset} --model {model} --predictions {out} --json"
        ),
        "note": "Offline plan only. This command does not submit an HF job or load model weights.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m generators.base_infer", description="Plan base-model inference offline. Does not submit jobs.")
    ap.add_argument("--task", required=True)
    ap.add_argument("--dataset", required=True, type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--mode", choices=MODES, required=True)
    ap.add_argument("--out", type=Path, default=None, help="Predictions JSON path to record in the plan.")
    ap.add_argument("--dry-run", action="store_true", help="Required for offline planning. No job is submitted.")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not args.dry_run:
        print(json.dumps({"error": "refusing to submit; pass --dry-run for an offline plan", "submitted": False}))
        return 2
    if not args.dataset.exists():
        print(json.dumps({"error": f"dataset not found: {args.dataset}"}))
        return 2
    out = args.out or Path("trial/20261230/base_predictions") / f"{args.task}-{args.mode}.json"
    result = plan(args.task, args.dataset, args.model, args.mode, out)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
