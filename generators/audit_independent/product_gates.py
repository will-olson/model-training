#!/usr/bin/env python3
"""Run repo's real product gates (baselines.py, safety.py, corpus.py) on a generated dataset."""
import json
import sys
from pathlib import Path

from model_training.cli.finetune.baselines import baseline_report
from model_training.cli.finetune.catalog import task_for
from model_training.cli.finetune.safety import apply as safety_apply
from model_training.eval.validator import iter_rows


def run_gates(task_key: str, jsonl_path: Path) -> dict:
    task = task_for(task_key)
    rows = list(iter_rows(jsonl_path))
    out = {
        "task": task_key,
        "file": str(jsonl_path),
        "rows": len(rows),
        "baseline": None,
        "blocking_baseline_ge_95": False,
        "safety_oracle_self_check": None,
    }
    br = baseline_report(task, rows, target_accuracy=0.95)
    if br is not None:
        out["baseline"] = br
        if br.get("accuracy", 0.0) >= 0.95:
            out["blocking_baseline_ge_95"] = True

    # Run safety_apply with oracle predictions (target==target) to verify dataset safety-group structure & critical counts
    if task_key in ("support", "reconcile"):
        oracle_outputs = {"adapter": {r["id"]: r["target"] for r in rows}}
        res = {"decision": "pass"}
        safety_apply(task, rows, oracle_outputs, res)
        out["safety_oracle_self_check"] = res
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: product_gates.py <task_key> <file1.jsonl> [file2.jsonl ...]")
        sys.exit(2)
    task_key = sys.argv[1]
    results = [run_gates(task_key, Path(p)) for p in sys.argv[2:]]
    print(json.dumps(results, indent=2))
