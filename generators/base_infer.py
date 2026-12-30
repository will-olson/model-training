"""Offline planner for base-model inference on challenge files.

QUEUE-002: plan zero-shot or policy-in-prompt base evaluation without submitting
a paid job. The plan names the predictions file that generators.base_eval scores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

MODES = ("zero-shot", "policy-in-prompt")
ROOT = Path(__file__).resolve().parents[1]

TASK_POLICY = {
    "support-escalation": ROOT / "generators/rule_specs/support_policy_v2.yaml",
    "doc-to-json": ROOT / "generators/rule_specs/doc_schema_v2.yaml",
    "tool-router": ROOT / "generators/rule_specs/private_tool_catalog_v2.yaml",
    "reconciliation-messy": ROOT / "generators/rule_specs/reconcile_house_rules_v2.yaml",
}
KNOWN_MODELS = {
    "meta-llama/Llama-3.2-3B-Instruct",
    "Qwen/Qwen3-0.6B",
    "nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1",
    "mistralai/Mistral-7B-Instruct-v0.3",
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _load_challenge(path: Path) -> tuple[list[dict[str, Any]] | None, str | None]:
    rows: list[dict[str, Any]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, str(exc)
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            return None, f"malformed JSONL at line {i}"
        if not isinstance(row, dict) or not row.get("id") or "prompt" not in row or "target" not in row:
            return None, f"row {i} is missing id, prompt, or target"
        if row.get("split") == "train":
            return None, f"row {i} is split=train; base eval expects a challenge file"
        rows.append(row)
    if not rows:
        return None, "dataset is empty"
    return rows, None


def _policy_for(task: str, dataset: Path) -> dict[str, Any]:
    # Insurance-claims doc-to-json has no private rule spec; the extraction contract is the prompt itself.
    if task == "doc-to-json" and "insurance_claims" in dataset.as_posix():
        text = "Extract the structured JSON record from the document. Return valid JSON only. Derive payable amounts from printed line items, deductible, and cap when a summary total is absent."
        return {
            "policy_path": None,
            "policy_sha256": _sha256_bytes(text.encode("utf-8")),
            "policy_text": text,
            "policy_source": "inline extraction contract for insurance_claims",
        }
    path = TASK_POLICY[task]
    text = path.read_text(encoding="utf-8")
    return {
        "policy_path": str(path.relative_to(ROOT)),
        "policy_sha256": _sha256_bytes(text.encode("utf-8")),
        "policy_text": text,
        "policy_source": str(path.relative_to(ROOT)),
    }


def plan(task: str, dataset: Path, model: str, mode: str, out: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    digest = _sha256(dataset)
    policy = _policy_for(task, dataset) if mode == "policy-in-prompt" else None
    key_src = f"{task}|{model}|{mode}|{digest}|{dataset.as_posix()}"
    if policy:
        key_src += "|" + policy["policy_sha256"]
    idem = hashlib.sha256(key_src.encode("utf-8")).hexdigest()
    rendered_path = None
    if policy:
        rendered_path = out.with_suffix(".prompts.jsonl")
        rendered_path.parent.mkdir(parents=True, exist_ok=True)
        with rendered_path.open("w", encoding="utf-8") as fh:
            for row in rows:
                prompt = "POLICY:\n" + policy["policy_text"].rstrip() + "\n\nTASK:\n" + str(row["prompt"])
                fh.write(json.dumps({"id": row["id"], "prompt": prompt}, ensure_ascii=False) + "\n")
    result = {
        "task": task,
        "model": model,
        "mode": mode,
        "dataset": str(dataset),
        "dataset_sha256": digest,
        "rows": len(rows),
        "predictions_path": str(out),
        "predictions_format": "JSON object mapping row id to prediction string",
        "idempotency_key": idem,
        "submitted": False,
        "paid": False,
        "inference_ran": False,
        "execution": "offline plan only; submission is disabled and no model weights are loaded",
        "score_command": (
            "uv run --with-requirements generators/requirements.txt python -m generators.base_eval "
            f"--task {task} --dataset {dataset} --model {model} --predictions {out} --json"
        ),
        "note": "Offline plan only. This command does not submit an HF job or load model weights.",
    }
    if policy:
        result.update({
            "policy_path": policy["policy_path"],
            "policy_sha256": policy["policy_sha256"],
            "policy_source": policy["policy_source"],
            "policy_insertion": "Prepend the policy text, then a blank line, then the original prompt. Rendered prompts are written beside the predictions path.",
            "rendered_prompts_path": str(rendered_path),
        })
    else:
        result["policy_insertion"] = "zero-shot uses the dataset prompt unchanged"
    return result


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
    if args.task not in TASK_POLICY:
        print(json.dumps({"error": f"unknown task: {args.task}"}))
        return 2
    if args.model not in KNOWN_MODELS:
        print(json.dumps({"error": f"unknown model: {args.model}"}))
        return 2
    if not args.dataset.exists():
        print(json.dumps({"error": f"dataset not found: {args.dataset}"}))
        return 2
    rows, err = _load_challenge(args.dataset)
    if err:
        print(json.dumps({"error": err}))
        return 2
    family = args.dataset.parent.name
    out = args.out or Path("trial/20261230/base_predictions") / f"{family}-{args.task}-{args.mode}.json"
    result = plan(args.task, args.dataset, args.model, args.mode, out, rows or [])
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
