"""Import offline tool-router answers by exact match to supplied references.

Run ``python -m model_training.eval.teacher_import --help`` for the JSONL
formats and invocation. This module never generates answers or contacts a
service. Reference correctness, source provenance and split completeness are
assertions by the operator, not facts established by checksums.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _constant(_value):
    raise ValueError("Non-finite JSON number")


def _json(data):
    try:
        return json.loads(data, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid, non-finite, or duplicate-key JSON") from None


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _key(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _text(value):
    return isinstance(value, str) and bool(_key(value))


def _answer(value):
    """Conservative JSON-object equality; not a substitute for a task grader."""
    if not isinstance(value, str):
        raise ValueError("Answer must be a JSON object encoded as a string")
    parsed = _json(value)
    if not isinstance(parsed, dict):
        raise ValueError("Answer must be a JSON object")
    return _canonical(parsed)


def _rows(data, label):
    try:
        lines = data.decode("utf-8-sig").splitlines()
    except UnicodeError:
        raise ValueError(f"{label} is not UTF-8") from None
    rows = [_json(line) for line in lines if line.strip()]
    if not rows:
        raise ValueError(f"{label} must not be empty")
    return rows


def prepare(train_bytes, validation_bytes, test_bytes, teacher_bytes, manifest_bytes):
    """Validate all inputs and return training rows plus descriptive provenance.

    All arguments are exact file bytes. Validation/test data are required so
    declared IDs, prompts and families can be checked before importing.
    """
    manifest = _json(manifest_bytes)
    if not isinstance(manifest, dict) or set(manifest) != {"task", "reference", "teacher", "sha256"}:
        raise ValueError("Invalid manifest fields")
    if manifest["task"] != "tool-router":
        raise ValueError("Only tool-router is supported")
    for field, names in (("reference", {"source", "revision"}), ("teacher", {"model", "revision", "source"})):
        entry = manifest[field]
        if not isinstance(entry, dict) or set(entry) != names or not all(_text(v) for v in entry.values()):
            raise ValueError(f"Invalid {field} provenance")
    contents = {"train": train_bytes, "validation": validation_bytes, "test": test_bytes, "teacher": teacher_bytes}
    checksums = manifest["sha256"]
    if not isinstance(checksums, dict) or set(checksums) != set(contents):
        raise ValueError("Manifest must pin all four input files")
    if any(not isinstance(value, bytes) for value in contents.values()):
        raise ValueError("Inputs must be file bytes")
    for name, data in contents.items():
        if checksums[name] != _sha(data):
            raise ValueError(f"{name} checksum mismatch")

    all_ids, all_prompts, families = set(), set(), {}
    training = {}
    for split in ("train", "validation", "test"):
        for row in _rows(contents[split], split):
            if not isinstance(row, dict) or set(row) != {"id", "split", "prompt", "family", "reference", "target"}:
                raise ValueError(f"Invalid {split} row fields")
            if row["split"] != split or not all(_text(row[k]) for k in ("id", "prompt", "family", "reference", "target")):
                raise ValueError(f"Invalid {split} row values")
            row_id, prompt, family = (_key(row[k]) for k in ("id", "prompt", "family"))
            if row_id in all_ids:
                raise ValueError("Duplicate ID across inputs")
            if prompt in all_prompts:
                raise ValueError("Duplicate prompt across inputs")
            if family in families and families[family] != split:
                raise ValueError("Family overlaps splits")
            all_ids.add(row_id)
            all_prompts.add(prompt)
            families[family] = split
            try:
                reference = _answer(row["reference"])
            except ValueError:
                raise ValueError(f"Invalid {split} reference") from None
            if split == "train":
                training[row["id"]] = (row, reference)

    accepted, comparisons = [], []
    seen = set()
    for item in _rows(teacher_bytes, "teacher"):
        if not isinstance(item, dict) or set(item) != {"id", "prompt_sha256", "answer"}:
            raise ValueError("Invalid teacher row fields")
        if not _text(item["id"]):
            raise ValueError("Invalid teacher ID")
        normalized = _key(item["id"])
        if normalized in seen:
            raise ValueError("Duplicate teacher ID")
        seen.add(normalized)
        if item["id"] not in training:
            raise ValueError("Teacher ID is not an exact training ID")
        row, reference = training[item["id"]]
        if item["prompt_sha256"] != _sha(row["prompt"].encode("utf-8")):
            raise ValueError("Teacher prompt checksum mismatch")
        try:
            answer = _answer(item["answer"])
        except ValueError:
            continue
        if answer != reference:
            continue
        accepted.append({"id": row["id"], "split": "train", "prompt": row["prompt"], "target": answer})
        try:
            same = _answer(row["target"]) == answer
        except ValueError:
            same = False
        comparisons.append({"id": row["id"], "same_as_original": same})

    return {
        "rows": accepted,
        "comparison": {
            "scope": "accepted training rows only",
            "same": sum(item["same_as_original"] for item in comparisons),
            "different_or_invalid": sum(not item["same_as_original"] for item in comparisons),
            "by_id": comparisons,
        },
        "provenance": {
            "task": manifest["task"],
            "reference": manifest["reference"],
            "teacher": manifest["teacher"],
            "input_sha256": {name: _sha(data) for name, data in contents.items()},
            "manifest_sha256": _sha(manifest_bytes),
            "evaluator": "strict-json-object-reference-equality-v1",
            "teacher_submitted": len(seen),
            "accepted": len(accepted),
            "rejected": len(seen) - len(accepted),
            "training_without_teacher": len(training) - len(seen),
            "limitations": [
                "Reference correctness, provenance and split completeness are supplied, not independently verified.",
                "Disjoint declared IDs, prompts and families do not prove semantic independence or prevent prior exposure.",
                "Training-label comparison is descriptive and is not model performance or evidence of improvement.",
                "Exact reference equality may reject other valid answers; this is not the future task-specific grader.",
            ],
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Offline conservative tool-router teacher-answer importer; writes one JSON result to stdout.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Inputs are UTF-8 JSONL. Dataset rows have exactly:
  {"id":"...", "split":"train|validation|test", "prompt":"...", "family":"...",
   "reference":"{\\"action\\":\\"...\\"}", "target":"{\\"action\\":\\"...\\"}"}
Teacher rows have exactly:
  {"id":"...", "prompt_sha256":"<sha256 of exact UTF-8 prompt>", "answer":"{...}"}
The JSON manifest has exactly:
  {"task":"tool-router", "reference":{"source":"...", "revision":"..."},
   "teacher":{"model":"...", "revision":"...", "source":"..."},
   "sha256":{"train":"...", "validation":"...", "test":"...", "teacher":"..."}}
Hashes are lowercase SHA-256 of exact input file bytes (e.g. shasum -a 256 FILE).
Provide independently verified references and complete held-out splits. Metadata
and checksums do not prove correctness or independence. Only accepted training
rows are returned. The output's comparison is not a performance evaluation.

Example:
  python -m model_training.eval.teacher_import --train train.jsonl \\
    --validation validation.jsonl --test test.jsonl --teacher answers.jsonl \\
    --manifest manifest.json > prepared.json
""",
    )
    for name in ("train", "validation", "test", "teacher", "manifest"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        data = [getattr(args, name).read_bytes() for name in ("train", "validation", "test", "teacher", "manifest")]
        result = prepare(*data)
        print(_canonical(result))
    except (OSError, ValueError, RecursionError):
        print("Import failed: invalid inputs, manifest, or split isolation; no result produced.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
