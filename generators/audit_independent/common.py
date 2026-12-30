#!/usr/bin/env python3
"""Independent audit utilities for model-training data-expansion run.
Written from scratch without reading any generator checker/audit code.
"""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set, Tuple

WS_RE = re.compile(r"\s+")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://\S+")
ISO_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?Z?)?\b")
SLASH_DATE_RE = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
HEX_RE = re.compile(r"\b[0-9a-fA-F]{12,}\b")
CODE_ID_RE = re.compile(r"\b[A-Z]{2,6}[-_][A-Za-z0-9-]{2,}\b")
HASH_ID_RE = re.compile(r"#\d+\b")
CURRENCY_NUM_RE = re.compile(r"(?:[$€£¥]|\b(?:USD|EUR|GBP|CAD|AUD|JPY|CHF)\s?)\d[\d.,]*|\b\d[\d.,]*\s?(?:USD|EUR|GBP|CAD|AUD|JPY|CHF)\b")
NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)*\b")
TOKEN_RE = re.compile(r"[a-z0-9]+")


def norm_text(s: Any) -> str:
    if s is None:
        return ""
    if not isinstance(s, str):
        s = json.dumps(s, sort_keys=True, ensure_ascii=False)
    return WS_RE.sub(" ", s).strip().casefold()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def prompt_skeleton(s: str) -> str:
    if not s:
        return ""
    t = URL_RE.sub("<URL>", s)
    t = EMAIL_RE.sub("<EMAIL>", t)
    t = UUID_RE.sub("<UUID>", t)
    t = ISO_DATE_RE.sub("<DATE>", t)
    t = SLASH_DATE_RE.sub("<DATE>", t)
    t = CURRENCY_NUM_RE.sub("<AMT>", t)
    t = CODE_ID_RE.sub("<ID>", t)
    t = HASH_ID_RE.sub("<ID>", t)
    t = HEX_RE.sub("<HEX>", t)
    t = NUM_RE.sub("<NUM>", t)
    return norm_text(t)


def word_ngrams(s: str, n: int = 5) -> Set[str]:
    toks = TOKEN_RE.findall(norm_text(s))
    if not toks:
        return set()
    if len(toks) < n:
        return {" ".join(toks)}
    return {" ".join(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def iter_jsonl(path: Path) -> Iterable[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{lineno}: invalid JSON: {e}") from e


def diversity_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(rows)
    if n == 0:
        return {
            "rows": 0,
            "unique_skeletons": 0,
            "skeletons_per_row": 0.0,
            "top_skeleton_share": 0.0,
            "top_skeleton_count": 0,
            "distinct_targets": 0,
            "distinct_target_skeletons": 0,
        }
    skel_counts = Counter(prompt_skeleton(str(r.get("prompt", ""))) for r in rows)
    targets = {norm_text(r.get("target", "")) for r in rows}
    target_skels = {prompt_skeleton(str(r.get("target", ""))) for r in rows}
    top_skel, top_cnt = skel_counts.most_common(1)[0]
    return {
        "rows": n,
        "unique_skeletons": len(skel_counts),
        "skeletons_per_row": round(len(skel_counts) / n, 4),
        "top_skeleton_share": round(top_cnt / n, 4),
        "top_skeleton_count": top_cnt,
        "top_skeleton_preview": top_skel[:120],
        "distinct_targets": len(targets),
        "distinct_target_skeletons": len(target_skels),
    }
