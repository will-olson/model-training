"""Strict dataset schema, duplicate, secret-pattern, and reference-target validator."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from .graders import canonical, normalize

ALLOWED_COLUMNS = {"id", "split", "prompt", "target", "image", "rejected"}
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
) -> list[dict[str, Any]]:
    ids: set[str] = set()
    prompts: set[str] = set()

    for idx, row in enumerate(rows, 1):
        if (
            not isinstance(row, dict)
            or not REQUIRED_COLUMNS <= row.keys()
            or set(row) - ALLOWED_COLUMNS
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
            normalize(row["target"], metric)
        except Exception:
            raise ValueError(f"Invalid reference target for metric '{metric}' at row {idx}") from None

    if {r["split"] for r in rows} != {"train", "eval"}:
        raise ValueError("Dataset must contain both 'train' and 'eval' splits")

    if method == "dpo" and any("rejected" not in r for r in rows if r["split"] == "train"):
        raise ValueError("DPO requires a distinct 'rejected' field in every training row")

    return rows


def load_rows(path: str | Path, metric: str, *, method: str = "lora") -> list[dict[str, Any]]:
    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {dataset_path}")
    with dataset_path.open(encoding="utf-8-sig", newline="") as handle:
        if dataset_path.suffix.lower() == ".csv":
            rows = [
                {k: v for k, v in r.items() if v is not None and v != ""}
                for r in csv.DictReader(handle)
            ]
        else:
            rows = [json.loads(line) for line in handle if line.strip()]
    return validate_rows(rows, metric, method=method)
