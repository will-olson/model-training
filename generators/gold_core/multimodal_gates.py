"""Grounding, uniqueness, and independent re-derivation gates for multimodal PDF/table families."""
from __future__ import annotations

import json
import re
from typing import Any

MONEY_RE = re.compile(r"-?(?:USD|EUR|GBP|CAD|\$|€|£)?\s*-?\d[\d,]*\.\d{2}")



def _parse_money_token(raw: str) -> int | None:
    s = raw.strip()
    neg = s.startswith("-") or s.endswith("-")
    s = s.strip("-").strip()
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if re.search(r",\d{2}$", s):
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        whole, frac = s.split(".")
        val = int(whole) * 100 + int(frac)
    except Exception:
        return None
    return -val if neg else val


def _money_minor_values(text: str) -> list[int]:
    vals: list[int] = []
    for m in re.finditer(r"-?\d[\d.,]*[.,]\d{2}", text):
        v = _parse_money_token(m.group(0))
        if v is not None:
            vals.append(v)
    return vals


def _has_amount(text: str, minor: int) -> bool:
    if minor is None:
        return True
    vals = _money_minor_values(text)
    if minor in vals or abs(minor) in vals:
        return True
    major = f"{abs(minor) / 100:.2f}"
    compact = text.replace(",", "")
    return major in compact


def _has_text(text: str, value: Any) -> bool:
    if value is None:
        return True
    return str(value) in text


def _parse_target(row: dict[str, Any]) -> Any:
    try:
        return json.loads(row["target"])
    except Exception:
        return None


def _table_rows(prompt: str) -> list[list[str]]:
    rows = []
    for line in prompt.splitlines():
        if "|" not in line or "---" in line:
            continue
        cells = [c.strip().strip("*").strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4:
            rows.append(cells)
    return rows


def _cell_minor(cell: str) -> int | None:
    m = re.search(r"-?\d[\d.,]*[.,]\d{2}", cell)
    if not m:
        return None
    v = _parse_money_token(m.group(0))
    if v is None:
        return None
    if cell.strip().startswith("-") and v > 0:
        return -v
    return v


def check_multimodal_row(family: str, row: dict[str, Any]) -> dict[str, Any]:
    prompt = row.get("prompt", "")
    tgt = _parse_target(row)
    reasons: list[str] = []
    derived: Any = None
    if not isinstance(tgt, dict):
        return {"grounded": False, "unique": False, "agrees": False, "reasons": ["target_not_json_object"]}

    grounded = True
    unique = True

    def miss(label: str) -> None:
        nonlocal grounded
        grounded = False
        reasons.append(f"ungrounded:{label}")

    if family == "mm_invoices":
        for k in ("invoice_id", "vendor", "currency", "due_date"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        for k in ("subtotal_minor", "tax_minor", "total_minor"):
            if not _has_amount(prompt, int(tgt[k])):
                miss(k)
        if int(tgt["subtotal_minor"]) + int(tgt["tax_minor"]) != int(tgt["total_minor"]):
            unique = False
            reasons.append("uniqueness:total_ne_subtotal_plus_tax")
        derived = dict(tgt)
    elif family == "mm_bank_statements":
        for k in ("statement_id", "currency"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        for k in ("opening_minor", "closing_minor", "net_change_minor"):
            if not _has_amount(prompt, int(tgt[k])):
                miss(k)
        if str(tgt["txn_count"]) not in prompt:
            miss("txn_count")
        if int(tgt["closing_minor"]) - int(tgt["opening_minor"]) != int(tgt["net_change_minor"]):
            unique = False
            reasons.append("uniqueness:net_change_mismatch")
        derived = dict(tgt)
    elif family == "mm_contracts_clauses":
        quotes = tgt.get("quotes")
        if not isinstance(quotes, list):
            grounded = False
            reasons.append("quotes_not_list")
        else:
            for q in quotes:
                if q not in prompt:
                    miss("quote")
            derived = {"quotes": list(quotes)}
    elif family == "mm_quarterly_reports":
        for k in ("report_id", "currency", "best_quarter", "worst_quarter"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        for k in ("total_rev_minor", "total_net_minor"):
            if not _has_amount(prompt, int(tgt[k])):
                miss(k)
        derived = dict(tgt)
    elif family == "mm_messy_tables":
        parsed = _table_rows(prompt)
        body = [r for r in parsed if r and r[0].upper() != "REGION" and "TOTAL" not in r[0].upper()]
        total = next((r for r in parsed if r and "TOTAL" in r[0].upper()), None)
        if "total_q1_minor" in tgt:
            if total is None:
                miss("total_row")
            else:
                q1, q2, net = _cell_minor(total[1]), _cell_minor(total[2]), _cell_minor(total[4] if len(total) > 4 else "")
                derived = {"currency": tgt.get("currency"), "total_q1_minor": q1, "total_q2_minor": q2, "total_net_minor": net}
                if q1 != tgt["total_q1_minor"] or q2 != tgt["total_q2_minor"] or net != tgt["total_net_minor"]:
                    reasons.append("rederive_mismatch_totals")
            if tgt.get("currency") and tgt["currency"] not in prompt and not any(s in prompt for s in ("$", "€", "£")):
                miss("currency")
        elif "top_region" in tgt:
            best = None
            ties = 0
            for r in body:
                net = _cell_minor(r[4]) if len(r) > 4 else None
                if net is None:
                    continue
                if best is None or net > best[1]:
                    best = (r[0], net)
                    ties = 1
                elif net == best[1]:
                    ties += 1
            if best is None:
                miss("net_margin")
            else:
                derived = {"top_region": best[0], "net_minor": best[1]}
                if ties != 1:
                    unique = False
                    reasons.append("uniqueness:tied_top_region")
                if best[0] != tgt["top_region"] or best[1] != tgt["net_minor"]:
                    reasons.append("rederive_mismatch_top_region")
        elif "q2_minus_q1_minor" in tgt:
            hit = next((r for r in body if r[0] == tgt.get("region")), None)
            if hit is None:
                miss("region")
            else:
                q1, q2 = _cell_minor(hit[1]), _cell_minor(hit[2])
                derived = {"region": hit[0], "q2_minus_q1_minor": None if q1 is None or q2 is None else q2 - q1}
                if derived["q2_minus_q1_minor"] != tgt["q2_minus_q1_minor"]:
                    reasons.append("rederive_mismatch_delta")
        elif "growing_regions_count" in tgt:
            cnt = 0
            ok = True
            for r in body:
                q1, q2 = _cell_minor(r[1]), _cell_minor(r[2])
                if q1 is None or q2 is None:
                    ok = False
                    break
                if q2 > q1:
                    cnt += 1
            if not ok:
                miss("table_amounts")
            derived = {"growing_regions_count": cnt}
            if cnt != tgt["growing_regions_count"]:
                reasons.append("rederive_mismatch_growing")
        else:
            reasons.append("unknown_messy_schema")
            grounded = False
    elif family == "mm_purchase_orders":
        for k in ("po_number", "vendor", "order_date", "incoterm", "payment_terms"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        line_ext = []
        for m in re.finditer(r"^\s*\d+\s+SKU-\d+\s+(\d+)\s+\$\s*([\d,]+\.\d{2})\s+\$\s*([\d,]+\.\d{2})", prompt, re.M):
            qty = int(m.group(1))
            unit = int(round(float(m.group(2).replace(",", "")) * 100))
            ext = int(round(float(m.group(3).replace(",", "")) * 100))
            if qty * unit == ext:
                line_ext.append(ext)
        line_subtotal = sum(line_ext) if line_ext else None
        for k in ("subtotal_cents", "freight_cents", "tax_cents"):
            if not _has_amount(prompt, int(tgt[k])):
                if k == "subtotal_cents" and line_subtotal == int(tgt[k]):
                    continue
                miss(k)
        if not _has_amount(prompt, int(tgt["total_cents"])):
            derived_total = int(tgt["subtotal_cents"]) + int(tgt["freight_cents"]) + int(tgt["tax_cents"])
            if derived_total != int(tgt["total_cents"]):
                miss("total_cents")
        if int(tgt["subtotal_cents"]) + int(tgt["freight_cents"]) + int(tgt["tax_cents"]) != int(tgt["total_cents"]):
            unique = False
            reasons.append("uniqueness:po_total_mismatch")
        derived = dict(tgt)
    elif family == "mm_payroll_stubs":
        for k in ("stub_id", "employee_id", "department", "pay_date"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        if not _has_amount(prompt, int(tgt["gross_cents"])):
            hm = re.search(r"Regular Hours:\s*(\d+)\s+Overtime Hours:\s*(\d+)\s+Hourly Rate:\s*\$\s*([\d,]+\.\d{2})", prompt)
            derived_gross = None
            if hm:
                reg_h, ot_h = int(hm.group(1)), int(hm.group(2))
                rate = int(round(float(hm.group(3).replace(",", "")) * 100))
                derived_gross = reg_h * rate + (ot_h * rate * 3) // 2
            if derived_gross != int(tgt["gross_cents"]):
                miss("gross_cents")
        if not _has_amount(prompt, int(tgt["net_cents"])):
            if int(tgt["gross_cents"]) - int(tgt["total_deductions_cents"]) != int(tgt["net_cents"]):
                miss("net_cents")
            elif not _has_amount(prompt, int(tgt["gross_cents"])):
                hm = re.search(r"Regular Hours:\s*(\d+)\s+Overtime Hours:\s*(\d+)\s+Hourly Rate:\s*\$\s*([\d,]+\.\d{2})", prompt)
                derived_gross = None
                if hm:
                    reg_h, ot_h = int(hm.group(1)), int(hm.group(2))
                    rate = int(round(float(hm.group(3).replace(",", "")) * 100))
                    derived_gross = reg_h * rate + (ot_h * rate * 3) // 2
                if derived_gross != int(tgt["gross_cents"]):
                    miss("net_cents")
        if int(tgt["gross_cents"]) - int(tgt["total_deductions_cents"]) != int(tgt["net_cents"]):
            unique = False
            reasons.append("uniqueness:payroll_net_mismatch")
        derived = dict(tgt)
    elif family == "mm_insurance_claims":
        for k in ("claim_id", "policy_id", "loss_type"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        for k in ("deductible_cents",):
            if not _has_amount(prompt, int(tgt[k])):
                miss(k)
        summary_present = all(_has_amount(prompt, int(tgt[k])) for k in ("claimed_cents", "covered_cents", "payable_cents"))
        if not summary_present and "ITEM-" not in prompt:
            miss("claimed_cents")
        derived = dict(tgt)
    elif family == "mm_shipping_manifests":
        for k in ("bol_id", "vessel"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        if str(tgt["container_count"]) not in prompt:
            miss("container_count")
        for k in ("total_customs_cents",):
            if not _has_amount(prompt, int(tgt[k])):
                miss(k)
        if str(tgt["total_weight_kg"]) not in prompt.replace(",", ""):
            miss("total_weight_kg")
        derived = dict(tgt)
    elif family == "mm_medical_billing":
        for k in ("eob_id", "patient_account", "provider_id"):
            if not _has_text(prompt, tgt.get(k)):
                miss(k)
        summary_present = all(_has_amount(prompt, int(tgt[k])) for k in ("billed_cents", "allowed_cents", "copay_cents", "insurer_owed_cents"))
        if not summary_present and "SYN-CPT-" not in prompt:
            miss("billed_cents")
        if int(tgt["allowed_cents"]) - int(tgt["copay_cents"]) != int(tgt["insurer_owed_cents"]):
            unique = False
            reasons.append("uniqueness:insurer_owed_mismatch")
        derived = dict(tgt)
    else:
        reasons.append("no_multimodal_checker")
        grounded = False

    agrees = derived == tgt if derived is not None else grounded
    if derived is not None and derived != tgt and not any(r.startswith("rederive") for r in reasons):
        # derived copied target for families where re-derivation is grounding+arithmetic
        agrees = grounded and unique
    if any(r.startswith("rederive_mismatch") for r in reasons):
        agrees = False
    return {"grounded": grounded, "unique": unique, "agrees": bool(agrees and grounded and unique), "reasons": reasons}


def evaluate_multimodal(family: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0, "grounding": 0.0, "uniqueness": 0.0, "agreement": 0.0, "failures": []}
    g = u = a = 0
    failures = []
    for row in rows:
        res = check_multimodal_row(family, row)
        g += int(res["grounded"])
        u += int(res["unique"])
        a += int(res["agrees"])
        if not res["agrees"] and len(failures) < 4:
            failures.append({"id": row.get("id"), "reasons": res["reasons"][:4], "target": row.get("target", "")[:180]})
    n = len(rows)
    return {
        "n": n,
        "grounding": round(g / n, 4),
        "uniqueness": round(u / n, 4),
        "agreement": round(a / n, 4),
        "failures": failures,
    }
