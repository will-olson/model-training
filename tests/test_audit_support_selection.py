import json
import pytest

from codex.scripts.audit_support_selection import audit


def row(key, split, text, target):
    return {"id": key, "split": split, "prompt": f"Policy\nTicket family x case 1: {text}",
            "target": json.dumps(target)}


def test_detects_text_and_reference_overlap_even_with_formatting_changes():
    target = {"queue": "billing", "escalation": "normal"}
    rows = [row("t1", "train", "Refund please", target),
            row("t2", "train", "Reset password", {"queue": "access"}),
            row("e1", "eval", "REFUND   PLEASE", target),
            row("e2", "eval", "New issue", {"queue": "bug"})]
    report = audit(rows)
    assert report["selection_text_overlap"] == 1
    assert report["selection_text_and_target_overlap"] == 1
    assert report["train_unique_ticket_texts"] == 2


def test_refuses_unrecognized_format_and_duplicate_ids():
    rows = [row("a", "train", "hello", {}), row("b", "eval", "hello", {})]
    rows[1]["prompt"] = "different format"
    with pytest.raises(ValueError, match="Unexpected ticket format"):
        audit(rows)
    rows[1] = row("a", "eval", "hello", {})
    with pytest.raises(ValueError, match="duplicate"):
        audit(rows)


def test_nonobject_rows_and_targets_are_rejected():
    with pytest.raises(ValueError, match="JSON object for each row"):
        audit(["not a row"])
    rows = [row("a", "train", "hello", []), row("b", "eval", "hello", {})]
    with pytest.raises(ValueError, match="Invalid JSON target"):
        audit(rows)
