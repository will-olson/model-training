"""Adapter for Stanford grounded lecture tasks (lecture-advisor)."""

import json
from pathlib import Path

from model_training.core.config import RESOURCE_ROOT
from model_training.eval import canonical, digest, task_graders
from model_training.stanford.gate import grouped_verdict

CARDS_PIN = RESOURCE_ROOT / "recipes" / "stanford-cards" / "manifest.sha256"


def prepare(svc, task, expected):
    from model_training.stanford.workspace import frozen

    cards, chunks, splits, manifest, pin = frozen()
    pin_path = CARDS_PIN
    if not pin_path.is_file() or pin != pin_path.read_text().strip():
        raise ValueError("Stanford card manifest differs from the frozen pin.")
    from model_training.stanford.cards import derive_rows

    rows = derive_rows(cards, chunks, splits, manifest, pin, task=task.recipe, purpose="pilot")
    if digest(("\n".join(map(canonical, rows)) + "\n").encode()) != expected:
        raise ValueError("Lecture-advisor pilot rows differ from the frozen cards.")
    locked = derive_rows(cards, chunks, splits, manifest, pin, task=task.recipe, purpose="locked")
    return {
        "pin": pin,
        "rows": locked,
        "selection": [r for r in rows if r["split"] == "eval"],
    }


def selection_rows(prepared):
    return prepared["selection"]


def locked_rows(prepared):
    return prepared["rows"]


def select_with_task(task, prepared, outputs):
    """Select the strongest prompted baseline on selection rows only."""
    rows = prepared["selection"]
    scores = {}
    for name, values in outputs.items():
        if not isinstance(values, dict):
            continue
        passed = 0
        for row in rows:
            context = json.loads(row["context"])
            passed += int(
                task_graders.grade(
                    "lecture-grounded", values.get(row["id"], ""), row["target"], context
                )
            )
        scores[name] = passed / len(rows) if rows else 0.0
    if not scores:
        raise ValueError("No baseline predictions supplied.")
    selected = min(scores, key=lambda n: (-scores[n], n))
    return {
        "selected": selected,
        "scores": scores,
        "selection_ids_sha256": digest(
            canonical(sorted(r["id"] for r in rows)).encode()
        ),
    }


def select(prepared, outputs):
    return select_with_task(None, prepared, outputs)


def score(prepared, outputs, selection, task=None):
    rows = prepared["rows"]
    before, after = outputs["base"], outputs["adapter"]
    flags = {}
    groups = {}
    for row in rows:
        context = json.loads(row["context"])
        pair = [
            int(task_graders.grade("lecture-grounded", text[row["id"]], row["target"], context))
            for text in (before, after)
        ]
        flags[row["id"]] = pair
        variant = row["id"].rsplit("--", 1)[-1]
        stats = groups.setdefault(variant, {"n": 0, "before": 0, "after": 0})
        stats["n"] += 1
        stats["before"] += pair[0]
        stats["after"] += pair[1]
    gate = grouped_verdict(flags)
    n = len(rows)
    baseline = sum(p[0] for p in flags.values()) / n
    candidate = sum(p[1] for p in flags.values()) / n
    decision = {"pass": "passed", "fail": "rejected"}.get(gate["decision"], "inconclusive")
    result = {
        "task": "lecture-advisor",
        "n": n,
        "baseline": baseline,
        "candidate": candidate,
        "gain": candidate - baseline,
        "interval": gate["interval_95"] or [0.0, 0.0],
        "declared_groups": gate["lecture_count"],
        "decision": decision,
        "groups": groups,
        "improved": list(flags.values()).count([0, 1]),
        "regressed": list(flags.values()).count([1, 0]),
        "prompt": selection.get("selected"),
        "prompt_scores": selection.get("scores"),
        "review_status": "ai_drafted_not_human_verified",
        "license": "CC BY-NC-SA 4.0",
        "not_covered": gate.get("not_covered"),
        "distinct_references": len({row["target"] for row in rows}),
    }
    return result, flags


def contract_extras(task):
    return {
        "grader": digest(Path(task_graders.__file__).read_bytes()),
        "selection_code": digest(Path(task_graders.__file__).read_bytes()),
        "gate": digest(Path(task_graders.__file__).read_bytes()),
        "corpus_manifest": CARDS_PIN.read_text().strip(),
    }