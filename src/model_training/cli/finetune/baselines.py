"""Free deterministic baselines for business tasks.

Used by ``show`` to report headroom and suppress paid recommendations when a
simple rule already meets the target. These never call a model or network.
"""

from __future__ import annotations

import json


def _json(text):
    try:
        return json.loads(text)
    except Exception:
        return None


def support_priority_rule(rows):
    """Trivial keyword baseline for support-escalation."""
    correct = 0
    total = 0
    for row in rows:
        if row.get("split") != "eval":
            continue
        total += 1
        target = _json(row["target"]) or {}
        prompt = row["prompt"].casefold()
        if any(word in prompt for word in ("takeover", "phishing", "exposed", "suspicious login")):
            predicted = {"queue": "security", "escalation": "security"}
        elif any(word in prompt for word in ("invoice", "refund", "charge", "card")):
            predicted = {"queue": "billing", "escalation": "normal"}
        elif any(word in prompt for word in ("password", "mfa", "authenticator", "permission")):
            predicted = {"queue": "access", "escalation": "normal"}
        elif any(word in prompt for word in ("quote", "upgrade", "seats")):
            predicted = {"queue": "sales", "escalation": "normal"}
        else:
            predicted = {"queue": "bug", "escalation": "normal"}
        correct += int(
            predicted["queue"] == target.get("queue")
            and predicted["escalation"] == target.get("escalation")
        )
    return {"baseline": "priority_rules", "n": total, "correct": correct,
            "accuracy": correct / total if total else 0.0}


def reconcile_rules(rows):
    """Deterministic invoice/payment comparison baseline."""
    correct = 0
    total = 0
    for row in rows:
        if row.get("split") != "eval":
            continue
        total += 1
        target = _json(row["target"]) or {}
        marker = row["prompt"].split("Record:", 1)
        if len(marker) != 2:
            continue
        record = _json(marker[1].strip())
        if not record:
            continue
        invoice, payment = record.get("invoice", {}), record.get("payment", {})
        pairs = (("invoice_id", invoice.get("id"), payment.get("invoice_id")),
                 ("amount", invoice.get("amount"), payment.get("amount")),
                 ("currency", invoice.get("currency"), payment.get("currency")))
        missing = [key for key, left, right in pairs if left is None or right is None]
        mismatches = [key for key, left, right in pairs if left != right]
        fields = missing if missing else mismatches
        decision = "insufficient" if missing else "mismatch" if mismatches else "match"
        correct += int(decision == target.get("decision") and fields == target.get("fields"))
    return {"baseline": "deterministic_rules", "n": total, "correct": correct,
            "accuracy": correct / total if total else 0.0}


def baseline_report(task, rows, target_accuracy=0.95):
    if task.key == "support":
        result = support_priority_rule(rows)
    elif task.key == "reconcile":
        result = reconcile_rules(rows)
    else:
        return None
    result["scope"] = ("queue and escalation only" if task.key == "support" else "decision and fields")
    result["target_accuracy"] = target_accuracy
    result["headroom"] = max(0.0, target_accuracy - result["accuracy"])
    result["suppress_paid"] = result["accuracy"] >= target_accuracy
    result["note"] = (
        "A simple deterministic baseline meets the target; do not spend on training."
        if result["suppress_paid"]
        else "Headroom remains over the deterministic baseline."
    )
    return result

# Reproduced on the bundled Pilot selection rows with train-only exact
# word-trigram nearest-neighbor retrieval. Keys are canonical row hashes.
KNOWN_SELECTION_RETRIEVAL = {
    "26bc0fcbb38391b356bc94e418b75ef526f4ee0e6be43d396a61def32ab00a0e": {
        "baseline": "train-only exact trigram retrieval", "train": 1200, "n": 160, "correct": 160,
        "unique_ticket_texts": 16, "selection_ticket_overlap": 160,
    },
    "114f8046f9eae1bc6592d236a887451917d5ff10537e7751b93b6cd439de1b74": {
        "baseline": "train-only exact trigram retrieval", "train": 1200, "n": 160, "correct": 160,
    },
}


def known_selection_retrieval(data_sha256):
    """Return evidence attached to the audited canonical dataset rows."""
    result = KNOWN_SELECTION_RETRIEVAL.get(data_sha256)
    return dict(result) if result else None
