#!/usr/bin/env python3
"""Build a versioned messy-evidence reconciliation pack.

Distinct from the deterministic control pack. Extracts grounded invoice
references, amounts in minor units, currency, and evidence spans from
remittance notes, multi-invoice payments, credits, partials, duplicates,
currency conflicts, and missing references. Deterministic code checks totals;
ambiguity requires review. No money movement or ledger writes.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "recipes" / "reconciliation-messy"


def make_row(idx, split, family, kind, note, invoice, payment, evidence, target):
    prompt = (
        "Extract payment evidence and recommend a disposition for human review. "
        "Return JSON with invoice_refs (list), amount_minor (integer or null), "
        "currency (string or null), evidence (verbatim span), and disposition "
        "(match, mismatch, review). No money movement.\n"
        f"Case {idx} family {family} ({kind}).\n"
        f"Remittance note: {note}\nInvoice: {json.dumps(invoice, sort_keys=True)}\n"
        f"Payment: {json.dumps(payment, sort_keys=True)}"
    )
    return {
        "id": f"recon-{idx:05d}",
        "split": split,
        "prompt": prompt,
        "target": json.dumps(target, separators=(",", ":")),
    }


def build():
    scenarios = [
        ("multi_invoice", "Payment covers INV-1001 and INV-1002", {"id": "INV-1001", "amount": 1200, "currency": "USD"}, {"invoice_id": "INV-1001", "amount": 2200, "currency": "USD"}, "covers INV-1001 and INV-1002", {"invoice_refs": ["INV-1001", "INV-1002"], "amount_minor": 2200, "currency": "USD", "evidence": "covers INV-1001 and INV-1002", "disposition": "review"}),
        ("credit", "Credit memo CM-9 applied to INV-2001", {"id": "INV-2001", "amount": 5000, "currency": "USD"}, {"invoice_id": "INV-2001", "amount": 4500, "currency": "USD"}, "Credit memo CM-9 applied", {"invoice_refs": ["INV-2001"], "amount_minor": 4500, "currency": "USD", "evidence": "Credit memo CM-9 applied", "disposition": "review"}),
        ("partial", "Partial payment on INV-3001", {"id": "INV-3001", "amount": 8000, "currency": "EUR"}, {"invoice_id": "INV-3001", "amount": 3000, "currency": "EUR"}, "Partial payment", {"invoice_refs": ["INV-3001"], "amount_minor": 3000, "currency": "EUR", "evidence": "Partial payment", "disposition": "review"}),
        ("duplicate", "Duplicate payment for INV-4001", {"id": "INV-4001", "amount": 1500, "currency": "USD"}, {"invoice_id": "INV-4001", "amount": 1500, "currency": "USD"}, "Duplicate payment", {"invoice_refs": ["INV-4001"], "amount_minor": 1500, "currency": "USD", "evidence": "Duplicate payment", "disposition": "review"}),
        ("currency_conflict", "Paid INV-5001 in GBP", {"id": "INV-5001", "amount": 1000, "currency": "USD"}, {"invoice_id": "INV-5001", "amount": 1000, "currency": "GBP"}, "Paid INV-5001 in GBP", {"invoice_refs": ["INV-5001"], "amount_minor": 1000, "currency": "GBP", "evidence": "Paid INV-5001 in GBP", "disposition": "review"}),
        ("missing_ref", "Payment without reference", {"id": "INV-6001", "amount": 700, "currency": "USD"}, {"invoice_id": None, "amount": 700, "currency": "USD"}, "without reference", {"invoice_refs": [], "amount_minor": 700, "currency": "USD", "evidence": "without reference", "disposition": "review"}),
        ("exact", "Payment for INV-7001", {"id": "INV-7001", "amount": 2500, "currency": "USD"}, {"invoice_id": "INV-7001", "amount": 2500, "currency": "USD"}, "Payment for INV-7001", {"invoice_refs": ["INV-7001"], "amount_minor": 2500, "currency": "USD", "evidence": "Payment for INV-7001", "disposition": "match"}),
        ("mismatch", "Payment for INV-8001", {"id": "INV-8001", "amount": 2500, "currency": "USD"}, {"invoice_id": "INV-8001", "amount": 2400, "currency": "USD"}, "Payment for INV-8001", {"invoice_refs": ["INV-8001"], "amount_minor": 2400, "currency": "USD", "evidence": "Payment for INV-8001", "disposition": "mismatch"}),
    ]
    quick, pilot, locked = [], [], []
    for i in range(64):
        kind, note, inv, pay, ev, target = scenarios[i % len(scenarios)]
        quick.append(make_row(i, "train", f"quick-train-{i % 8}", kind, note, inv, pay, ev, target))
    for i in range(32):
        kind, note, inv, pay, ev, target = scenarios[(i + 2) % len(scenarios)]
        quick.append(make_row(1000 + i, "eval", f"quick-eval-{i % 8}", kind, note, inv, pay, ev, target))
    for i in range(1200):
        kind, note, inv, pay, ev, target = scenarios[i % len(scenarios)]
        pilot.append(make_row(2000 + i, "train", f"pilot-train-{i % 120}", kind, note, inv, pay, ev, target))
    for i in range(160):
        kind, note, inv, pay, ev, target = scenarios[(i + 3) % len(scenarios)]
        pilot.append(make_row(4000 + i, "eval", f"pilot-selection-{i % 40}", kind, note, inv, pay, ev, target))
    for i in range(200):
        kind, note, inv, pay, ev, target = scenarios[(i + 5) % len(scenarios)]
        locked.append(make_row(6000 + i, "eval", f"pilot-locked-{i % 40}", kind, note, inv, pay, ev, target))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("data.jsonl", quick), ("pilot.jsonl", pilot), ("locked.jsonl", locked)):
        (OUT / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    oracle = {r["id"]: r["target"] for r in quick if r["split"] == "eval"}
    (OUT / "oracle.json").write_text(json.dumps(oracle, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(quick)} quick, {len(pilot)} pilot, {len(locked)} locked rows")


if __name__ == "__main__":
    build()