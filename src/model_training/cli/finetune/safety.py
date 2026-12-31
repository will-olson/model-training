"""Task-specific safety gates for business packs.

These run after the generic portfolio gate and can only make a decision more
conservative. They never upgrade an inconclusive or rejected result.
"""

from __future__ import annotations

import json


def _target(row):
    try:
        value = json.loads(row["target"])
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def _per_class_f1(rows, outputs):
    """Macro F1 by field, treating invalid predictions as missing labels."""
    labels = set()
    pairs = []
    for row in rows:
        target = _target(row)
        try:
            predicted = json.loads(outputs["adapter"].get(row["id"], ""))
        except Exception:
            predicted = {}
        for field in ("queue", "escalation"):
            truth = target.get(field)
            guess = predicted.get(field) if isinstance(predicted, dict) else None
            truth = truth if isinstance(truth, str) else None
            guess = guess if isinstance(guess, str) else None
            if truth is not None:
                labels.add((field, truth))
            if guess is not None:
                labels.add((field, guess))
            pairs.append((field, truth, guess))
    scores = []
    per_field = {"queue": [], "escalation": []}
    for field, label in sorted(labels):
        tp = sum(1 for f, truth, guess in pairs if f == field and truth == label and guess == label)
        fp = sum(1 for f, truth, guess in pairs if f == field and truth != label and guess == label)
        fn = sum(1 for f, truth, guess in pairs if f == field and truth == label and guess != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        score = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        scores.append(score)
        per_field[field].append(score)
    return {
        "macro_f1": sum(scores) / len(scores) if scores else 0.0,
        "labels": len(labels),
        "field_macro_f1": {field: sum(values) / len(values) if values else None
                           for field, values in per_field.items()},
    }


def support_gate(rows, outputs, result):
    """Block on any missed critical case or false-escalation breach."""
    critical_total = 0
    critical_missed = 0
    false_escalations = 0
    benign = 0
    joint_correct = 0
    for row in rows:
        target = _target(row)
        predicted_raw = outputs["adapter"].get(row["id"], "")
        try:
            predicted = json.loads(predicted_raw)
        except Exception:
            predicted = {}
        if not isinstance(predicted, dict):
            predicted = {}
        if predicted == target:
            joint_correct += 1
        if target.get("escalation") == "security":
            critical_total += 1
            if predicted.get("escalation") != "security":
                critical_missed += 1
        else:
            benign += 1
            if isinstance(predicted, dict) and predicted.get("escalation") == "security":
                false_escalations += 1
    false_rate = false_escalations / benign if benign else 0.0
    limit = 0.05
    result["support_safety"] = {
        "critical_total": critical_total,
        "critical_missed": critical_missed,
        "critical_recall": (
            (critical_total - critical_missed) / critical_total if critical_total else None
        ),
        "false_escalations": false_escalations,
        "benign": benign,
        "false_escalation_rate": false_rate,
        "false_escalation_limit": limit,
        "joint_correct": joint_correct,
        "joint_accuracy": joint_correct / len(rows) if rows else 0.0,
        **_per_class_f1(rows, outputs),
    }
    if critical_missed or false_rate > limit:
        result["decision"] = "rejected"
        result["reason"] = (
            "Missed critical escalation." if critical_missed
            else "False-escalation limit breached."
        )
    return result


def reconcile_gate(rows, outputs, result):
    """Report coverage and block observed false matches."""
    false_matches = 0
    review = 0
    correct = 0
    for row in rows:
        target = _target(row)
        predicted_raw = outputs["adapter"].get(row["id"], "")
        try:
            predicted = json.loads(predicted_raw)
        except Exception:
            predicted = {}
        if not isinstance(predicted, dict):
            predicted = {}
        # The structured and evidence packs use different field names.
        field = "disposition" if "disposition" in target else "decision"
        if predicted.get(field) in ("review", "insufficient"):
            review += 1
        if target.get(field) != "match" and predicted.get(field) == "match":
            false_matches += 1
        if predicted == target:
            correct += 1
    result["reconcile_safety"] = {
        "false_matches": false_matches,
        "review_referrals": review,
        "correct": correct,
        "n": len(rows),
        "baseline_correct": sum(
            _target(row) == _prediction(outputs.get("base", {}).get(row["id"], ""))
            for row in rows
        ) if "base" in outputs else None,
    }
    if false_matches:
        result["decision"] = "rejected"
        result["reason"] = "Observed false match; no money movement or ledger writes."
    return result


def _prediction(raw):
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}


def apply(task, rows, outputs, result):
    if task.key == "support":
        return support_gate(rows, outputs, result)
    if task.key in ("reconcile", "reconcile-evidence"):
        return reconcile_gate(rows, outputs, result)
    return result
