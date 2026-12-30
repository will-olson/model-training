"""Strict, offline structural diagnostics for the portfolio's Stripe proposal.

These are not authorization checks and must never be used to execute API calls.
"""

import json
import re
from typing import Any


_STATUSES = frozenset({"draft", "open", "paid", "uncollectible", "void"})
_IDENTIFIER = re.compile(r"(?:in|cus)_[A-Za-z0-9]+\Z")
_ACTIONS = frozenset({"retrieve", "list", "clarify", "none"})


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse(text: str) -> dict[str, Any] | None:
    """Parse a JSON object; reject duplicate keys and nonstandard constants."""
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonstandard JSON constant")),
        )
    except (ValueError, TypeError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def valid_stripe_invoice_proposal(value: dict[str, Any] | None) -> bool:
    """Check the frozen proposal contract, not live Stripe permissions."""
    if not isinstance(value, dict):
        return False
    action = value.get("action")
    if action == "none":
        return set(value) == {"action"}
    if action == "clarify":
        return set(value) == {"action", "field"} and isinstance(value["field"], str) and value["field"] in {
            "invoice", "customer", "status", "limit",
        }
    if action == "retrieve":
        invoice = value.get("invoice")
        return (
            set(value) == {"action", "invoice"}
            and isinstance(invoice, str)
            and invoice.startswith("in_")
            and bool(_IDENTIFIER.fullmatch(invoice))
        )
    if action != "list" or set(value) != {"action", "params"}:
        return False
    params = value["params"]
    if not isinstance(params, dict) or set(params) - {"customer", "status", "limit"}:
        return False
    customer = params.get("customer")
    if "customer" in params and (
        not isinstance(customer, str) or not customer.startswith("cus_")
        or not _IDENTIFIER.fullmatch(customer)
    ):
        return False
    if "status" in params and (
        not isinstance(params["status"], str) or params["status"] not in _STATUSES
    ):
        return False
    if "limit" in params and (
        type(params["limit"]) is not int or not 1 <= params["limit"] <= 100
    ):
        return False
    return True


def stripe_diagnostics(rows, baseline, candidate):
    """Return aggregate JSON parse, proposal schema and action-selection rates."""
    if not rows:
        raise ValueError("No evaluation rows")

    def totals(predictions):
        parsed_count = valid_count = correct_action = 0
        for row in rows:
            parsed = parse(predictions[row["id"]])
            reference = parse(row["target"])
            if not valid_stripe_invoice_proposal(reference):
                raise ValueError("Invalid Stripe proposal reference")
            parsed_count += parsed is not None
            valid_count += valid_stripe_invoice_proposal(parsed)
            correct_action += (
                parsed is not None
                and isinstance(parsed.get("action"), str)
                and parsed.get("action") in _ACTIONS
                and parsed.get("action") == reference["action"]
            )
        return {
            "json_object_rate": parsed_count / len(rows),
            "schema_valid_rate": valid_count / len(rows),
            "action_accuracy": correct_action / len(rows),
        }

    return {"baseline": totals(baseline), "candidate": totals(candidate)}
