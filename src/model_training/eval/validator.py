"""Strict dataset schema, duplicate, secret-pattern, and reference-target validator."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from .graders import canonical, normalize
from .task_graders import TASK_METRICS, grade, validated_context

ALLOWED_COLUMNS = {"id", "split", "prompt", "target", "image", "rejected", "context"}
REQUIRED_COLUMNS = {"id", "split", "prompt", "target"}
SECRET_PATTERN = re.compile(
    r"hf_[A-Za-z0-9]{12,}|sk-[a-zA-Z0-9_-]{18,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}"
)
IMAGE_PATTERN = re.compile(r"charts/[a-z0-9_-]+\.png")


def validate_rows(
    rows: list[dict[str, Any]],
    metric: str,
    *,
    method: str = "lora",
    single: bool = False,
    allow_rehearsal: bool = False,
) -> list[dict[str, Any]]:
    ids: set[str] = set()
    prompts: set[str] = set()

    allowed = ALLOWED_COLUMNS | {"history"} if allow_rehearsal else ALLOWED_COLUMNS
    for idx, row in enumerate(rows, 1):
        if (
            not isinstance(row, dict)
            or not REQUIRED_COLUMNS <= row.keys()
            or set(row) - allowed
        ):
            raise ValueError(f"Check columns at row {idx} (required: id, split, prompt, target)")
        if not all(isinstance(v, str) and v.strip() for v in row.values()) or row["split"] not in (
            "train",
            "eval",
        ):
            raise ValueError(f"Invalid values at row {idx}")
        if "image" in row and not IMAGE_PATTERN.fullmatch(row["image"]):
            raise ValueError(f"Invalid image path at row {idx}")
        if "rejected" in row and row["rejected"].strip() == row["target"].strip():
            raise ValueError(f"Identical preference pair at row {idx}")
        prompt_key = " ".join(row["prompt"].casefold().split()) + "|" + row.get("image", "")
        if row["id"] in ids or prompt_key in prompts:
            raise ValueError(f"Duplicate ID or prompt at row {idx}")
        ids.add(row["id"])
        prompts.add(prompt_key)

        encoded = canonical(row)
        if len(encoded) > 32768 or SECRET_PATTERN.search(encoded):
            raise ValueError(f"Oversized row or possible secret at row {idx}")
        try:
            if "history" in row:
                # An explicitly enabled train-only schema. Never relax evaluation
                # or the validator for regular grounded datasets.
                turns = json.loads(row["history"])
                if (metric != "grounded" or method != "lora" or row["split"] != "train"
                        or set(row) != REQUIRED_COLUMNS | {"history"}
                        or not re.fullmatch(r"aux-[a-f0-9]{64}", row["id"])
                        or not isinstance(turns, list) or len(turns) % 2 or len(turns) > 12):
                    raise ValueError("Invalid rehearsal example")
                for i, turn in enumerate(turns):
                    if (not isinstance(turn, dict) or set(turn) != {"role", "content"}
                            or turn["role"] != ("user", "assistant")[i % 2]
                            or not isinstance(turn["content"], str) or not turn["content"].strip()):
                        raise ValueError("Invalid conversation")
            elif metric in TASK_METRICS:
                context = validated_context(metric, row["context"])
                if metric == "grounded" and (
                    context["excerpt"] not in row["prompt"] or context["citation"] not in row["prompt"]
                ):
                    raise ValueError("Grounding excerpt and citation must appear in the prompt")
                if not grade(TASK_METRICS[metric], row["target"], row["target"], context):
                    raise ValueError("Reference does not execute")
            else:
                if "context" in row:
                    raise ValueError("Context is only supported for executable metrics")
                normalize(row["target"], metric)
        except Exception:
            raise ValueError(f"Invalid reference target for metric '{metric}' at row {idx}") from None

    if not single and {r["split"] for r in rows} != {"train", "eval"}:
        raise ValueError("Dataset must contain both 'train' and 'eval' splits")

    if method == "dpo" and any("rejected" not in r for r in rows if r["split"] == "train"):
        raise ValueError("DPO requires a distinct 'rejected' field in every training row")

    return rows


def iter_rows(path):
    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {dataset_path}")
    if dataset_path.suffix.lower() == ".parquet":
        from pyarrow.parquet import ParquetFile
        for batch in ParquetFile(dataset_path).iter_batches(batch_size=1024):
            for row in batch.to_pylist():
                yield {k: v for k, v in row.items() if v is not None}
        return
    with dataset_path.open(encoding="utf-8-sig", newline="") as handle:
        if dataset_path.suffix.lower() == ".csv":
            for row in csv.DictReader(handle):
                yield {k: v for k, v in row.items() if v is not None and v != ""}
        else:
            for line in handle:
                if line.strip():
                    yield json.loads(line)


def load_rows(path: str | Path, metric: str, *, method: str = "lora", allow_rehearsal: bool = False) -> list[dict[str, Any]]:
    return validate_rows(list(iter_rows(path)), metric, method=method, allow_rehearsal=allow_rehearsal)


def profile_rows(path, metric, method="lora", tokenizer=None, answer_limit=128):
    import hashlib
    from collections import Counter
    tok = None
    if tokenizer:
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(str(tokenizer))
    counts = Counter()
    fingerprint = hashlib.sha256()
    seen_ids, prompts = set(), set()
    for row in iter_rows(path):
        validate_rows([row], metric, method=method, single=True)
        fingerprint.update((canonical(row) + "\n").encode())
        prompt = " ".join(row["prompt"].casefold().split()) + "|" + row.get("image", "")
        key = hashlib.sha256(prompt.encode()).digest()
        counts["duplicates"] += int(key in prompts or row["id"] in seen_ids)
        prompts.add(key)
        seen_ids.add(row["id"])
        counts[row["split"]] += 1
        if tok:
            head = len(tok.encode("### Task\n" + row["prompt"] + "\n### Answer\n", add_special_tokens=False).ids)
            tail = max(len(tok.encode(row[k], add_special_tokens=False).ids) + 1
                       for k in ("target", "rejected") if k in row)
            counts["over_limit"] += int(head + tail > 1024 or tail > answer_limit)
            counts["longest"] = max(counts["longest"], head + tail)
    return dict(counts, data_sha256=fingerprint.hexdigest(), both_splits=bool(counts["train"] and counts["eval"]))
