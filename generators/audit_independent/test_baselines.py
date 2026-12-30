"""Pytest suite for importable strong baselines & shipping truncation check (N5 | KR1.3)."""
import json
import pytest

from generators.audit_independent.baselines import (
    BASELINES_VERSION,
    STRONG_BASELINE_REGISTRY,
    check_shipping_truncation,
    run_strong_baseline,
)


def test_registry_completeness_and_unknown_family():
    assert BASELINES_VERSION == "1.0.0"
    expected = {
        "kestrel_reconcile", "vespera_doc_to_json", "vespera_tools",
        "vespera_support", "support_escalation",
        "purchase_orders", "payroll_stubs", "insurance_claims", "medical_billing",
        "shipping_manifests",
    }
    assert expected.issubset(STRONG_BASELINE_REGISTRY.keys())
    with pytest.raises(KeyError):
        run_strong_baseline("unknown_family_xyz", [])


def test_kestrel_doc_tools_support_strong_baselines():
    k_row = {
        "id": "t-kch-1",
        "prompt": 'Treasury sweep: open item KCH-STD-1001 due for USD 100.00. Feed: "settled KCH-STD-1001 for USD 99.60".',
        "target": json.dumps({"amount_minor": 9960, "currency": "USD", "disposition": "match", "evidence": "settled KCH-STD-1001 for USD 99.60", "invoice_refs": ["KCH-STD-1001"]}),
    }
    r_k = run_strong_baseline("kestrel_reconcile", [k_row])
    assert r_k["accuracy"] == 1.0 and r_k["n"] == 1 and r_k["fails_70_bar"] is True

    d_row = {
        "id": "t-doc-1",
        "prompt": "Voucher VSP-DOC-1001 for EMEA desk. Posted 2026-07-28. Gross £100.00 GBP.",
        "target": json.dumps({"cost_center": "CC-EU-02", "currency": "GBP", "doc_id": "VSP-DOC-1001", "fiscal_quarter": "FY_Q2", "net_after_withholding_minor": 9500}),
    }
    r_d = run_strong_baseline("vespera_doc_to_json", [d_row])
    assert r_d["accuracy"] == 1.0 and r_d["fails_70_bar"] is True

    t_row = {
        "id": "t-tool-1",
        "prompt": "Retrieve the security event log for acc_us_1234 covering the trailing week.\nRoute under Vespera Private Tool Catalog v3.0.",
        "target": json.dumps({"action": "call", "tool": "vsp_hot_audit_get", "arguments": {"id": "acc_us_1234", "days": 7}}),
    }
    r_t = run_strong_baseline("vespera_tools", [t_row])
    assert r_t["accuracy"] == 1.0 and r_t["fails_70_bar"] is True

    s_row = {
        "id": "t-sup-1",
        "prompt": "Ticket STD-10001: rogue session rotated production OAuth signing key without approval.",
        "target": json.dumps({"category": "security", "needs_human": True, "priority": "P0", "queue": "secops-incident", "sla_hours": 1}),
    }
    for fam in ("vespera_support", "support_escalation"):
        r_s = run_strong_baseline(fam, [s_row])
        assert r_s["accuracy"] == 1.0 and r_s["fails_70_bar"] is True


def test_mm_regex_baselines_and_shipping_truncation():
    po_row = {
        "id": "t-po-1",
        "prompt": "Return valid JSON only.\nPURCHASE ORDER # PO-2026-0001\nVendor: Acme Corp\nOrder Date: 2026-03-01\nIncoterm: FOB\nTerms: Net 30\n1 SKU-100 2 $10.00 $20.00\nSubtotal: $20.00\nFreight: $5.00\nTax: $2.00\nTOTAL DUE: $27.00",
        "target": json.dumps({"doc_type": "purchase_order", "po_number": "PO-2026-0001", "vendor": "Acme Corp", "order_date": "2026-03-01", "incoterm": "FOB", "payment_terms": "Net 30", "line_count": 1, "subtotal_cents": 2000, "freight_cents": 500, "tax_cents": 200, "total_cents": 2700}),
    }
    assert run_strong_baseline("purchase_orders", [po_row])["accuracy"] == 1.0

    # Shipping truncation check: 1 grounded row + 1 truncated row
    ok_ship = {
        "id": "bol-ok",
        "prompt": "ABCD1234567 1234.56 1000 $5,000.00 NO\nEFGH7654321 5678.90 2000 $6,000.00 YES",
        "target": json.dumps({"container_count": 2}),
    }
    trunc_ship = {
        "id": "bol-trunc",
        "prompt": "ABCD1234567 1234.56 1000 $5,000.00 NO",
        "target": json.dumps({"container_count": 3}),
    }
    r_sh = check_shipping_truncation([ok_ship, trunc_ship])
    assert r_sh["n"] == 2 and r_sh["correct"] == 1 and r_sh["truncated_count"] == 1
    assert r_sh["truncated_ids"] == ["bol-trunc"]
    assert r_sh["fails_grounding_gate"] is True
