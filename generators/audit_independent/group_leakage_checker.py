#!/usr/bin/env python3
"""Group-level leakage checker aligned with portfolio.py:117 and task_locked.py:99.

Rule:
- Normalize keys via casefold + whitespace collapse.
- Portfolio packs: split-disjointness key is 'family'; safety/class tags in 'groups' are excluded.
- task_locked packs: split-disjointness key is 'family or group' (catches org_XXX entity tags,
  sql-query/clause-extract SHA-256 content hashes, and locked family IDs).
"""
import json
import re
import sys
from pathlib import Path

REPO = Path("/workspace/mt-audit")
INDEX_PATH = REPO / "audit_tools" / "locked_index.json"
WS_RE = re.compile(r"\s+")

CLASS_TAGS = {
    "access", "billing", "bug", "sales", "security",
    "match", "mismatch", "review", "insufficient",
    "build", "reject_missing", "complete", "not_found",
    "customer", "customer_limit", "customer_status", "invalid_status",
    "limit", "missing_invoice", "retrieve", "status",
}


def norm_key(s: str) -> str:
    return WS_RE.sub(" ", str(s).strip()).casefold()


def check_sidecar(path: Path, recipe: str = "") -> dict:
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    lg = idx.get("locked_groups_by_recipe", {})
    locked_keys = set()
    for r, info in lg.items():
        if recipe and r != recipe:
            continue
        for f in info.get("families", []):
            if f:
                locked_keys.add(norm_key(f))
        for g in info.get("groups", []):
            nk = norm_key(g)
            if nk and nk not in CLASS_TAGS:
                locked_keys.add(nk)

    hits = []
    total = 0

    def inspect_entry(rid: str, meta: dict):
        nonlocal total
        total += 1
        candidates = []
        if meta.get("family"):
            candidates.append(("family", norm_key(meta["family"])))
        if meta.get("group"):
            nk = norm_key(meta["group"])
            if nk not in CLASS_TAGS:
                candidates.append(("group", nk))
        for g in meta.get("groups", []) or []:
            nk = norm_key(g)
            if nk not in CLASS_TAGS:
                candidates.append(("groups", nk))
        for field, val in candidates:
            if val in locked_keys:
                hits.append({"id": rid, "field": field, "key": val})

    if path.suffix == ".jsonl":
        with path.open("r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                inspect_entry(str(obj.get("id", f"row_{i}")), obj)
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for rid, meta in data.items():
                if isinstance(meta, dict):
                    inspect_entry(str(rid), meta)
        elif isinstance(data, list):
            for i, obj in enumerate(data, 1):
                if isinstance(obj, dict):
                    inspect_entry(str(obj.get("id", f"row_{i}")), obj)

    return {
        "file": str(path),
        "recipe_scope": recipe or "ALL",
        "rows_checked": total,
        "locked_group_or_family_leaks": len(hits),
        "samples": hits[:5],
    }


if __name__ == "__main__":
    recipe = ""
    files = []
    for a in sys.argv[1:]:
        if a.startswith("--recipe="):
            recipe = a.split("=", 1)[1]
        else:
            files.append(Path(a))
    print(json.dumps([check_sidecar(f, recipe) for f in files], indent=2))
