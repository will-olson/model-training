#!/usr/bin/env python3
"""Independent shortcut probes: majority answer, empty output, always not_covered."""
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List
from common import iter_jsonl, norm_text


def canonical_target(t: Any) -> str:
    if isinstance(t, str):
        s = t.strip()
        if s.startswith("{") or s.startswith("["):
            try:
                return json.dumps(json.loads(s), sort_keys=True, separators=(",", ":"))
            except Exception:
                return norm_text(s)
        return norm_text(s)
    return json.dumps(t, sort_keys=True, separators=(",", ":"))


def probe_file(path: Path, task: str = "") -> Dict[str, Any]:
    rows = list(iter_jsonl(path))
    n = len(rows)
    if n == 0:
        return {"file": str(path), "rows": 0}

    canon_targets = [canonical_target(r.get("target", "")) for r in rows]
    counts = Counter(canon_targets)
    maj_target, maj_cnt = counts.most_common(1)[0]

    # Empty output probe: "" or "{}" or {"quotes":[]}
    empty_exact = sum(1 for c in canon_targets if c in ("", "{}", "[]", '{"quotes":[]}'))

    # Always not_covered probe:
    # Exact match on not_covered string/status OR (for lecture-advisor) empty quote / not_covered in target
    not_covered_exact = 0
    not_covered_semantic = 0
    for r, c in zip(rows, canon_targets):
        if "not_covered" in c.lower() or "not covered" in c.lower():
            not_covered_exact += 1
        try:
            obj = json.loads(r.get("target", "")) if isinstance(r.get("target"), str) else r.get("target")
            if isinstance(obj, dict):
                # lecture-advisor not_covered has quote == ""
                if "quote" in obj and str(obj.get("quote", "")).strip() == "":
                    not_covered_semantic += 1
                elif obj.get("status") == "not_covered" or obj.get("label") == "not_covered":
                    not_covered_semantic += 1
        except Exception:
            pass

    # For support/reconcile/tools, also check majority label on primary decision key
    key_majority = {}
    for key in ("queue", "escalation", "decision", "disposition", "action"):
        vals = []
        for r in rows:
            try:
                obj = json.loads(r.get("target", "")) if isinstance(r.get("target"), str) else r.get("target")
                if isinstance(obj, dict) and key in obj:
                    vals.append(str(obj[key]))
            except Exception:
                pass
        if vals:
            mk, mc = Counter(vals).most_common(1)[0]
            key_majority[key] = {"majority": mk, "rate": round(mc / len(vals), 4), "n": len(vals)}

    return {
        "file": str(path),
        "task": task,
        "rows": n,
        "majority_target_rate": round(maj_cnt / n, 4),
        "majority_target_count": maj_cnt,
        "majority_target_preview": maj_target[:120],
        "empty_output_rate": round(empty_exact / n, 4),
        "always_not_covered_exact_rate": round(not_covered_exact / n, 4),
        "always_not_covered_semantic_rate": round(not_covered_semantic / n, 4),
        "field_majority_rates": key_majority,
    }


if __name__ == "__main__":
    task = ""
    files = []
    for a in sys.argv[1:]:
        if a.startswith("--task="):
            task = a.split("=", 1)[1]
        else:
            files.append(Path(a))
    print(json.dumps([probe_file(f, task) for f in files], indent=2))
