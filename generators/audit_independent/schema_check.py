#!/usr/bin/env python3
"""Independent row-schema and determinism checker (does not import repo validator or generator audit)."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from common import iter_jsonl, norm_text

ALLOWED_KEYS = {"id", "split", "prompt", "target", "context", "rejected", "image"}
REQUIRED_KEYS = {"id", "split", "prompt", "target"}
SECRET_RES = [
    re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_schema(path: Path) -> dict:
    ids = set()
    dup_ids = 0
    prompts = set()
    dup_prompts = 0
    missing_req = 0
    extra_cols = Counter()
    bad_splits = Counter()
    splits = Counter()
    oversize = 0
    secret_hits = 0
    total = 0

    with path.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            s = raw.strip()
            if not s:
                continue
            total += 1
            if len(raw.encode("utf-8")) > 32768:
                oversize += 1
            for rx in SECRET_RES:
                if rx.search(raw):
                    secret_hits += 1
                    break
            row = json.loads(s)
            keys = set(row.keys())
            if not REQUIRED_KEYS.issubset(keys):
                missing_req += 1
            for k in keys - ALLOWED_KEYS:
                extra_cols[k] += 1
            rid = str(row.get("id", ""))
            if rid in ids:
                dup_ids += 1
            ids.add(rid)
            np = norm_text(row.get("prompt", ""))
            if np in prompts:
                dup_prompts += 1
            prompts.add(np)
            sp = str(row.get("split", ""))
            splits[sp] += 1
            if sp not in ("train", "eval"):
                bad_splits[sp] += 1

    return {
        "file": str(path),
        "sha256": file_sha256(path),
        "rows": total,
        "splits": dict(splits),
        "missing_required": missing_req,
        "extra_columns": dict(extra_cols),
        "bad_splits_not_train_eval": dict(bad_splits),
        "dup_ids": dup_ids,
        "dup_normalized_prompts": dup_prompts,
        "oversize_gt_32kb": oversize,
        "secret_pattern_hits": secret_hits,
    }


if __name__ == "__main__":
    print(json.dumps([check_schema(Path(a)) for a in sys.argv[1:]], indent=2))
