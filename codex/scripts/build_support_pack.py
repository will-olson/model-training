#!/usr/bin/env python3
"""Build deterministic support-escalation Quick/Pilot fixtures.

Synthetic, family-disjoint examples. Not production policy data.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "recipes" / "support-escalation"

QUEUES = ["access", "billing", "bug", "security", "sales"]
POLICIES = {
    "access": "Account access, login, password, MFA and permissions.",
    "billing": "Invoices, charges, refunds and payment methods.",
    "bug": "Product defects, errors and unexpected behavior.",
    "security": "Account takeover, fraud, abuse and data exposure.",
    "sales": "Plan changes, quotes and new purchases.",
}


def row(idx, split, family, queue, escalation, reason, text):
    policy = " ".join(f"{k}: {v}" for k, v in POLICIES.items())
    prompt = (
        f"Route the ticket using this policy. {policy}\n"
        f"Return JSON with queue, escalation and reason_code.\n"
        f"Ticket family {family} case {idx}: {text}"
    )
    target = json.dumps(
        {"queue": queue, "escalation": escalation, "reason_code": reason},
        separators=(",", ":"),
    )
    return {"id": f"support-{idx:04d}", "split": split, "prompt": prompt, "target": target}


def build():
    quick, pilot = [], []
    scenarios = [
        ("access", "normal", "password_reset", "I forgot my password and need a reset link."),
        ("access", "normal", "mfa_help", "My authenticator app stopped working after a new phone."),
        ("billing", "normal", "invoice_question", "Can you explain the tax line on invoice 1042?"),
        ("billing", "normal", "refund_status", "Where is my refund for the duplicate charge?"),
        ("bug", "normal", "crash_report", "The export button crashes the app every time."),
        ("bug", "normal", "ui_error", "The dashboard shows a spinner forever on Safari."),
        ("security", "security", "account_takeover", "Someone changed my email and password; I am locked out."),
        ("security", "security", "fraud_charge", "There are charges I did not make after a phishing email."),
        ("sales", "normal", "plan_quote", "Can you quote 25 seats on the annual plan?"),
        ("sales", "normal", "upgrade", "We want to upgrade from starter to business."),
        ("security", "security", "data_exposure", "A public link exposed another customer's records."),
        ("bug", "normal", "api_error", "The API returns 500 for valid requests since this morning."),
        ("access", "normal", "permission", "A teammate cannot access the shared workspace."),
        ("billing", "normal", "payment_method", "Our card expired and billing will not update."),
        ("security", "security", "suspicious_login", "I see logins from a country I have never visited."),
        ("bug", "normal", "mobile_bug", "The mobile app loses drafts when offline."),
    ]
    for i in range(64):
        queue, esc, reason, text = scenarios[i % len(scenarios)]
        quick.append(row(i, "train", f"quick-train-{i % 8}", queue, esc, reason, text))
    for i in range(32):
        queue, esc, reason, text = scenarios[(i + 3) % len(scenarios)]
        quick.append(row(1000 + i, "eval", f"quick-eval-{i % 8}", queue, esc, reason, text))
    for i in range(1200):
        queue, esc, reason, text = scenarios[i % len(scenarios)]
        pilot.append(row(2000 + i, "train", f"pilot-train-{i % 120}", queue, esc, reason, text))
    for i in range(160):
        queue, esc, reason, text = scenarios[(i + 5) % len(scenarios)]
        pilot.append(row(4000 + i, "eval", f"pilot-selection-{i % 40}", queue, esc, reason, text))
    for name, rows in (("data.jsonl", quick), ("pilot.jsonl", pilot)):
        (OUT / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    locked = []
    for i in range(200):
        queue, esc, reason, text = scenarios[(i + 7) % len(scenarios)]
        locked.append(row(6000 + i, "eval", f"pilot-locked-{i % 40}", queue, esc, reason, text))
    (OUT / "locked.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in locked), encoding="utf-8"
    )
    oracle = {r["id"]: r["target"] for r in quick if r["split"] == "eval"}
    (OUT / "oracle.json").write_text(json.dumps(oracle, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(quick)} quick and {len(pilot)} pilot rows")


if __name__ == "__main__":
    build()