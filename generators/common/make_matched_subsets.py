"""Create size-matched Quick (64/32) and Pilot (exact recipe row counts) subsets for fair old-vs-new ablations."""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

TASKS = [
    ("support_escalation", "support-escalation"),
    ("tool_router", "tool-router"),
    ("reconciliation_messy", "reconciliation-messy"),
    ("lecture_advisor", "lecture-advisor"),
    ("api_snippets", "api-snippets"),
]

summary = {}
for gen_dir, recipe_key in TASKS:
    p_path = REPO_ROOT / "recipes" / recipe_key / "pilot.jsonl"
    p_rows = [json.loads(l) for l in p_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    p_train_n = sum(1 for r in p_rows if r["split"] == "train")
    p_eval_n = sum(1 for r in p_rows if r["split"] == "eval")

    out_dir = REPO_ROOT / "out" / "text" / gen_dir
    src_rows = [json.loads(l) for l in (out_dir / "train_eval.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tr = [r for r in src_rows if r["split"] == "train"]
    ev = [r for r in src_rows if r["split"] == "eval"]

    quick = tr[:64] + ev[:32]
    pilot = tr[: min(p_train_n, len(tr))] + ev[: min(p_eval_n, len(ev))]

    (out_dir / "train_quick_matched.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in quick) + "\n", encoding="utf-8")
    (out_dir / "train_pilot_matched.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in pilot) + "\n", encoding="utf-8")
    summary[gen_dir] = {
        "recipe": recipe_key,
        "quick_matched": {"train": sum(1 for r in quick if r["split"] == "train"), "eval": sum(1 for r in quick if r["split"] == "eval")},
        "pilot_matched": {"train": sum(1 for r in pilot if r["split"] == "train"), "eval": sum(1 for r in pilot if r["split"] == "eval")},
        "recipe_pilot_target": {"train": p_train_n, "eval": p_eval_n},
    }
print(json.dumps(summary, indent=2))
