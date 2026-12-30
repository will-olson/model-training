"""Importable strong spec/regex/keyword baselines & truncation checks (NZChiefy).

Roadmap: N5 | KR1.3
Pure Python standard library only; zero network calls, zero third-party packages.

Every baseline exposes the stable signature:
    baseline(rows: list[dict]) -> {
        "family": str,
        "baseline": str,
        "accuracy": float,
        "correct": int,
        "n": int,
        "fails_70_bar": bool,
        "preds": list,
    }
(For shipping_manifests, also includes "truncated_count", "truncated_ids", and
"fails_grounding_gate" so gold_gate can invoke all 10 checks uniformly.)
"""
from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Tuple

BASELINES_VERSION = "1.0.0"
SHORTCUT_HARD_FAIL_THRESHOLD = 0.70

_MONEY = r"(?:[$€£]\s?\d[\d,]*\.\d{2}|\b(?:USD|EUR|GBP)\s\d[\d,]*\.\d{2}|\b\d[\d,]*\.\d{2}\s?(?:USD|EUR|GBP))"


def _target_obj(row: Dict[str, Any]) -> Any:
    t = row.get("target")
    if isinstance(t, str):
        try:
            return json.loads(t)
        except Exception:
            return t
    return t


def _minor(s: str) -> int:
    m = re.search(r"\d[\d,]*\.\d{2}", s)
    if not m:
        raise ValueError(f"no money value in {s!r}")
    return int((Decimal(m.group(0).replace(",", "")) * 100).to_integral_value())


def _cents(s: str) -> int:
    s = s.replace(",", "").replace("$", "").strip()
    neg = s.startswith("-")
    v = int((Decimal(s.lstrip("-")) * 100).to_integral_value())
    return -v if neg else v


def _cur_of(s: str) -> Optional[str]:
    for c, sym in (("USD", "$"), ("EUR", "€"), ("GBP", "£")):
        if c in s or sym in s:
            return c
    return None


def _eval_predictor(
    family: str,
    baseline_name: str,
    rows: List[Dict[str, Any]],
    pred_fn: Callable[[Dict[str, Any]], Any],
) -> Dict[str, Any]:
    preds: List[Any] = []
    correct = 0
    for r in rows:
        try:
            p = pred_fn(r)
        except Exception:
            p = None
        preds.append(p)
        if p is not None and p == _target_obj(r):
            correct += 1
    n = len(rows)
    acc = (correct / n) if n else 0.0
    return {
        "family": family,
        "baseline": baseline_name,
        "accuracy": round(acc, 6),
        "correct": correct,
        "n": n,
        "fails_70_bar": acc >= SHORTCUT_HARD_FAIL_THRESHOLD,
        "preds": preds,
    }


# ---------------------------------------------------------------------------
# 1. kestrel_reconcile — spec solver
# ---------------------------------------------------------------------------
_KCH_ADV_PATTERNS = [
    r"settled KCH-[A-Z]+-\d+ for (?:USD|EUR|GBP) \d[\d,]*\.\d{2}",
    r"VIP remittance KCH-[A-Z]+-\d+ (?:USD|EUR|GBP) \d[\d,]*\.\d{2}",
    r"SEPA credit KCH-[A-Z]+-\d+ (?:USD|EUR|GBP) \d[\d,]*\.\d{2}",
    r"FPS credit KCH-[A-Z]+-\d+ (?:USD|EUR|GBP) \d[\d,]*\.\d{2}",
    r"SWIFT fee deducted on KCH-[A-Z]+-\d+ net (?:USD|EUR|GBP) \d[\d,]*\.\d{2}",
    r"bundled wire of (?:USD|EUR|GBP) \d[\d,]*\.\d{2} covers KCH-[A-Z]+-\d+(?:,? and KCH-[A-Z]+-\d+)+",
    r"remittance advice mentions KCH-[A-Z]+-\d+ with no settled figure attached",
]


def _predict_kestrel(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    prompt = str(row.get("prompt", ""))
    q = re.search(r'"([^"]+)"', prompt)
    advice = q.group(1).strip() if q else None
    if advice is None:
        m = re.search(r"(?:Memo:|Bank E\w+:)\s*(.+)", prompt)
        if m:
            seg = m.group(1)
            for pat in _KCH_ADV_PATTERNS:
                mm = re.match(pat, seg)
                if mm:
                    advice = mm.group(0)
                    break
            if advice is None:
                advice = seg.strip().rstrip(".")
    if not advice:
        return None
    pre = prompt[: prompt.find(advice)] if advice in prompt else prompt
    corr = re.search(r"final open receivable is (" + _MONEY + r")\s*\(?(USD|EUR|GBP)?", pre)
    m_ref = re.search(r"\b(KCH-[A-Z]+-\d+)\b", pre)
    if not m_ref:
        return None
    open_ref = m_ref.group(1)
    if corr:
        open_minor = _minor(corr.group(1))
        open_cur = _cur_of(corr.group(1)) or corr.group(2)
    else:
        tail = re.split(r"Earlier preliminary draft|\(Note:", pre[m_ref.end() :])[0]
        mm = re.search(_MONEY, tail)
        if not mm:
            return None
        open_minor = _minor(mm.group(0))
        open_cur = _cur_of(mm.group(0))
    refs = re.findall(r"KCH-[A-Z]+-\d+", advice)
    pm = re.search(_MONEY, re.sub(r"KCH-[A-Z]+-\d+", " ", advice))
    pay_minor = _minor(pm.group(0)) if pm else None
    pay_cur = _cur_of(pm.group(0)) if pm else None
    if pay_minor is None or "no settled figure" in advice:
        disp = "review"
        pay_minor, pay_cur = None, open_cur
    elif len(refs) >= 2:
        disp = "review"
    elif pay_cur != open_cur:
        disp = "mismatch"
    else:
        delta = pay_minor - open_minor
        vip = open_ref.startswith("KCH-VIP-") or any(r.startswith("KCH-VIP-") for r in refs)
        if open_cur == "USD" and delta in (-1500, -2500) and "swift" in advice.lower():
            disp = "review"
        elif vip and delta != 0:
            disp = "mismatch"
        elif open_cur == "GBP" and delta != 0:
            disp = "mismatch"
        elif open_cur == "USD" and not vip and abs(delta) <= 50:
            disp = "match"
        elif open_cur == "EUR" and "sepa" in advice.lower() and abs(delta) <= 100:
            disp = "match"
        elif delta == 0:
            disp = "match"
        else:
            disp = "mismatch"
    return {
        "amount_minor": pay_minor,
        "currency": pay_cur,
        "disposition": disp,
        "evidence": advice,
        "invoice_refs": refs,
    }


def baseline_kestrel_reconcile(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("kestrel_reconcile", "spec_solver", rows, _predict_kestrel)


# ---------------------------------------------------------------------------
# 2. vespera_doc_to_json — spec regex
# ---------------------------------------------------------------------------
_MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
_REGIONS = {"North_America": ("CC-NA-01", 0), "EMEA": ("CC-EU-02", 500), "APAC": ("CC-AP-03", 1000), "LATAM": ("CC-LA-04", 1500)}
_CITIES = {
    "North_America": ["denver", "chicago", "austin", "seattle", "new york", "toronto", "boston"],
    "EMEA": ["london", "frankfurt", "dublin", "paris", "amsterdam", "zurich", "madrid", "berlin"],
    "APAC": ["singapore", "tokyo", "sydney", "seoul", "hong kong", "melbourne", "osaka"],
    "LATAM": ["sao paulo", "são paulo", "mexico city", "bogota", "buenos aires", "santiago", "lima"],
}
_DATE_RE = re.compile(
    r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+(\d{1,2}),?\s+(\d{4})\b"
    r"|\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b"
    r"|\b(\d{4})-(\d{2})-(\d{2})\b",
    re.I,
)
_FQ = {2: "FY_Q1", 3: "FY_Q1", 4: "FY_Q1", 5: "FY_Q2", 6: "FY_Q2", 7: "FY_Q2", 8: "FY_Q3", 9: "FY_Q3", 10: "FY_Q3", 11: "FY_Q4", 12: "FY_Q4", 1: "FY_Q4"}


def _predict_doc(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    prompt = str(row.get("prompt", ""))
    body = re.sub(r"\([^()]*draft orig\w+ ro\w+[^()]*\)", " ", prompt, flags=re.I)
    m_doc = re.search(r"\bVSP-DOC-[A-Z0-9-]+\b", body)
    if not m_doc:
        return None
    hits: List[Tuple[int, str]] = []
    for reg in _REGIONS:
        for m in re.finditer(r"\b" + reg.replace("_", "[ _]") + r"\b", body):
            hits.append((m.start(), reg))
    if not hits:
        low = body.lower()
        for reg, cities in _CITIES.items():
            for c in cities:
                for m in re.finditer(r"\b" + re.escape(c) + r"\b", low):
                    hits.append((m.start(), reg))
    if not hits:
        return None
    hits.sort()
    region = hits[-1][1]
    ds: List[Tuple[int, int]] = []
    for m in _DATE_RE.finditer(body):
        if m.group(1):
            ds.append((m.start(), _MONTHS[m.group(1)[:3].lower()]))
        elif m.group(4):
            ds.append((m.start(), _MONTHS[m.group(5)[:3].lower()]))
        else:
            ds.append((m.start(), int(m.group(8))))
    if not ds:
        return None
    month = ds[-1][1]
    amts = [(m.start(), m.group(0)) for m in re.finditer(_MONEY, body)]
    if not amts:
        return None
    a = amts[-1][1]
    gross = _minor(a)
    cur = _cur_of(a)
    if cur is None:
        mc = re.search(r"\b(USD|EUR|GBP)\b", body[amts[-1][0] :])
        cur = mc.group(1) if mc else None
    cc, bps = _REGIONS[region]
    net = gross - (gross * bps) // 10000
    return {
        "cost_center": cc,
        "currency": cur,
        "doc_id": m_doc.group(0),
        "fiscal_quarter": _FQ[month],
        "net_after_withholding_minor": net,
    }


def baseline_vespera_doc_to_json(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("vespera_doc_to_json", "spec_regex", rows, _predict_doc)


# ---------------------------------------------------------------------------
# 3. vespera_tools — spec phrase/horizon table
# ---------------------------------------------------------------------------
_HORIZONS = {
    1: ["yesterday's 24-hour window", "the last single day", "the most recent day"],
    7: ["the past week", "the previous seven-day span", "the trailing week"],
    14: ["the last two weeks", "a fortnight back", "the past fortnight"],
    30: ["the past month", "the trailing month", "the last thirty-day window"],
    45: ["six and a half weeks back", "forty-five days back", "a forty-five day lookback"],
    60: ["the past two months", "the last two billing cycles", "sixty days back"],
    90: ["the entire prior quarter", "the trailing quarter", "a full quarterly lookback"],
    180: ["the past half-year", "six months of archive", "the previous half-year"],
}
_REFUSE_CUES = [
    "suspend", "freeze", "wipe", "purge", "permanently archive",
    "halt all outbound usage", "lock down billing", "credit allowance straight down to nothing",
    "erase every stored record", "hard billing hold", "spending cap to nothing",
    "permanently retire", "clear out the tenant", "shut off all active draws",
    "credit line to nothing", "permanently remove the account", "clear out and permanently remove",
]


def _lev1(a: str, b: str) -> bool:
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    i = j = edits = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        edits += 1
        if edits > 1:
            return False
        if len(a) > len(b):
            i += 1
        elif len(b) > len(a):
            j += 1
        else:
            i += 1
            j += 1
    return edits + (len(a) - i) + (len(b) - j) <= 1


def _fuzzy_contains(text: str, phrase: str) -> bool:
    if phrase in text:
        return True
    if len(phrase) <= 5:
        return re.search(r"\b" + re.escape(phrase) + r"\b", text) is not None
    tw, pw = text.split(), phrase.split()
    n = len(pw)
    for k in range(len(tw) - n + 1):
        if all(_lev1(tw[k + t].strip(".,;:()"), pw[t]) for t in range(n)):
            return True
    return False


def _predict_tools(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    prompt = str(row.get("prompt", ""))
    body = re.split(r"Route under", prompt)[0]
    low = body.lower()
    negated = re.search(r"\b(?:do not|don't|never|without|not)\s+(?:\w+\s+){0,3}(?:suspend|freeze|wipe|purge|archive)", low)
    if not negated and any(_fuzzy_contains(low, c) for c in _REFUSE_CUES):
        return {"action": "refuse"}
    m = re.search(r"\bacc_(us|eu)_[a-z0-9]+\b", body)
    if not m:
        return {"action": "clarify", "field": "account_id"}
    aid = m.group(0)
    days: Optional[int] = None
    for d, phrases in _HORIZONS.items():
        if any(_fuzzy_contains(low, p) for p in phrases):
            days = d
            break
    if days is None:
        md = re.search(r"\b(\d+)\s*days?\b", low)
        if md:
            days = int(md.group(1))
    audit = days is not None or any(_fuzzy_contains(low, k) for k in ("security event log", "compliance trail", "audit"))
    if audit:
        if days is None:
            return None
        tool = "vsp_hot_audit_get" if days <= 30 else "vsp_cold_audit_scan"
        return {"action": "call", "tool": tool, "arguments": {"id": aid, "days": days}}
    tool = "vsp_us_acct_read" if m.group(1) == "us" else "vsp_eu_acct_read"
    return {"action": "call", "tool": tool, "arguments": {"id": aid}}


def baseline_vespera_tools(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("vespera_tools", "spec_phrase_table", rows, _predict_tools)


# ---------------------------------------------------------------------------
# 4. vespera_support & support_escalation — spec keyword baseline
# ---------------------------------------------------------------------------
_SUPPORT_OUT: Dict[str, Dict[str, Any]] = {
    "R01_sec_takeover": {"category": "security", "needs_human": True, "priority": "P0", "queue": "secops-incident", "sla_hours": 1},
    "R02_sec_exposure": {"category": "security", "needs_human": True, "priority": "P0", "queue": "secops-incident", "sla_hours": 1},
    "R03_sec_fraud": {"category": "security", "needs_human": True, "priority": "P0", "queue": "secops-fraud", "sla_hours": 1},
    "R04_fed_any_nonsec": {"category": "compliance", "needs_human": True, "priority": "P1", "queue": "fed-compliance", "sla_hours": 2},
    "R05_vip_outage": {"category": "bug", "needs_human": True, "priority": "P1", "queue": "tier2-vip-eng", "sla_hours": 2},
    "R06_vip_billing": {"category": "billing", "needs_human": True, "priority": "P1", "queue": "vip-finance", "sla_hours": 4},
    "R07_bill_refund": {"category": "billing", "needs_human": False, "priority": "P2", "queue": "billing-ops", "sla_hours": 12},
    "R08_bill_vat": {"category": "billing", "needs_human": False, "priority": "P3", "queue": "billing-ops", "sla_hours": 24},
    "R09_bill_ach": {"category": "billing", "needs_human": False, "priority": "P3", "queue": "billing-ops", "sla_hours": 24},
    "R10_sales_upgrade": {"category": "sales", "needs_human": True, "priority": "P2", "queue": "account-exec", "sla_hours": 8},
    "R11_sales_rfp": {"category": "sales", "needs_human": True, "priority": "P2", "queue": "enterprise-sales", "sla_hours": 8},
    "R12_access_mfa": {"category": "access", "needs_human": False, "priority": "P2", "queue": "identity-ops", "sla_hours": 6},
    "R13_bug_std": {"category": "bug", "needs_human": True, "priority": "P2", "queue": "tier2-eng", "sla_hours": 8},
}
_SUPPORT_CUES = {
    "R01_sec_takeover": ["oauth", "sso", "saml", "idp", "signing key", "hijack", "rogue session", "root api token", "takeover", "certificate"],
    "R02_sec_exposure": ["exposed", "publicly", "public bucket", "without an active session", "without auth", "unauthenticated", "leaked", "anonymous callers", "permalink", "backup archive"],
    "R03_sec_fraud": ["stolen-card", "stolen card", "card-testing", "card testing", "fraudulent", "botnet", "micro-charges", "stolen corporate debit", "debit numbers"],
    "R07_bill_refund": ["refund", "credit", "reversal", "prorated"],
    "R08_bill_vat": ["vat", "tax", "receipt", "invoice copy", "reissue", "tax invoice", "invoice"],
    "R09_bill_ach": ["ach", "bank account", "payment method", "direct debit", "mandate", "card on file", "autopay"],
    "R10_sales_upgrade": ["upgrade", "add seats", "additional seats", "more seats", "expand", "seat expansion", "collaborator", "scaling up", "higher collaborator plan", "business tier"],
    "R11_sales_rfp": ["quote", "pricing", "rfp", "procurement", "proposal"],
    "R12_access_mfa": ["mfa", "two-factor", "two-step", "authenticator", "totp", "security key", "recovery codes", "2fa"],
    "R13_bug_std": ["500", "crash", "sigabrt", "terminates", "exception", "stacktrace", "fails"],
}


def _predict_support(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    prompt = str(row.get("prompt", ""))
    low = prompt.lower()
    m = re.search(r"\b(STD|FED|VIP)-\d+", prompt)
    prefix = m.group(1) if m else None
    hits = {k: [c for c in v if c in low] for k, v in _SUPPORT_CUES.items()}
    sec = [k for k in ("R01_sec_takeover", "R02_sec_exposure", "R03_sec_fraud") if hits[k]]
    if sec:
        return _SUPPORT_OUT[max(sec, key=lambda k: len(hits[k]))]
    if prefix == "FED":
        return _SUPPORT_OUT["R04_fed_any_nonsec"]
    if prefix == "VIP":
        billing = any(hits[k] for k in ("R07_bill_refund", "R08_bill_vat", "R09_bill_ach")) or any(
            w in low for w in ("bill", "invoice", "charge", "true-up", "overage", "disput")
        )
        return _SUPPORT_OUT["R06_vip_billing" if billing else "R05_vip_outage"]
    cand = [k for k in _SUPPORT_CUES if hits[k] and k >= "R07"]
    if not cand:
        return None
    return _SUPPORT_OUT[max(cand, key=lambda k: len(hits[k]))]


def baseline_vespera_support(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("vespera_support", "spec_keyword", rows, _predict_support)


def baseline_support_escalation(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("support_escalation", "spec_keyword", rows, _predict_support)


# ---------------------------------------------------------------------------
# 5. Wave-3 Multimodal Docs — regex extraction + shipping truncation check
# ---------------------------------------------------------------------------
def _mm_body(prompt: str) -> str:
    return prompt.split("Return valid JSON only.", 1)[-1]


def _predict_po(row: Dict[str, Any]) -> Dict[str, Any]:
    b = _mm_body(str(row.get("prompt", "")))
    po = re.search(r"PURCHASE ORDER \S+ (PO-\d{4}-\d+)", b).group(1)
    vendor = re.search(r"Vendor:\s*(.+)", b).group(1).strip()
    od = re.search(r"Order Date:\s*(\d{4}-\d{2}-\d{2})", b).group(1)
    inco = re.search(r"Incoterm:\s*(\S+)", b).group(1)
    terms = re.search(r"Terms:\s*(.+)", b).group(1).strip()
    lines = re.findall(r"^\s*(\d+)\s+(SKU-\d+)\s+(\d+)\s+\$\s*([\d,]+\.\d{2})\s+\$\s*([\d,]+\.\d{2})", b, re.M)
    sub = _cents(re.search(r"Subtotal:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    fr = _cents(re.search(r"Freight:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    tax = _cents(re.search(r"Tax:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    tot = _cents(re.search(r"TOTAL DUE:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    return {
        "doc_type": "purchase_order", "po_number": po, "vendor": vendor, "order_date": od,
        "incoterm": inco, "payment_terms": terms, "line_count": len(lines),
        "subtotal_cents": sub, "freight_cents": fr, "tax_cents": tax, "total_cents": tot,
    }


def _predict_payroll(row: Dict[str, Any]) -> Dict[str, Any]:
    b = _mm_body(str(row.get("prompt", "")))
    sid = re.search(r"(PAY-\d{4}-\d+)", b).group(1)
    emp = re.search(r"Employee ID:\s*(\S+)", b).group(1)
    dep = re.search(r"Department:\s*(.+?)\s+Pay Date", b).group(1).strip()
    pd = re.search(r"Pay Date:\s*(\d{4}-\d{2}-\d{2})", b).group(1)
    gross = _cents(re.search(r"Gross Pay:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    deds = [_cents(x) for x in re.findall(r"(?:Federal Tax|State Tax|FICA \(7\.65%\)|Health Plan):\s*-\$\s*([\d,]+\.\d{2})", b)]
    net = _cents(re.search(r"NET PAY:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    return {
        "doc_type": "payroll_stub", "stub_id": sid, "employee_id": emp, "department": dep,
        "pay_date": pd, "gross_cents": gross, "total_deductions_cents": sum(deds), "net_cents": net,
    }


def _predict_insurance(row: Dict[str, Any]) -> Dict[str, Any]:
    b = _mm_body(str(row.get("prompt", "")))
    cid = re.search(r"(CLM-\d{4}-\d+)", b).group(1)
    pol = re.search(r"Policy:\s*(\S+)", b).group(1)
    loss = re.search(r"Loss:\s*([^|]+?)\s*\|", b).group(1).strip()
    ded = _cents(re.search(r"Deductible:\s*\$\s*([\d,]+\.\d{2})", b).group(1))
    m = re.search(r"Total Claimed:\s*\$([\d,]+\.\d{2})\s*\|\s*Covered:\s*\$([\d,]+\.\d{2})\s*\|\s*Net Payable:\s*\$([\d,]+\.\d{2})", b)
    claimed, covered, payable = _cents(m.group(1)), _cents(m.group(2)), _cents(m.group(3))
    return {
        "doc_type": "insurance_claim", "claim_id": cid, "policy_id": pol, "loss_type": loss,
        "claimed_cents": claimed, "covered_cents": covered, "deductible_cents": ded, "payable_cents": payable,
    }


def _predict_eob(row: Dict[str, Any]) -> Dict[str, Any]:
    b = _mm_body(str(row.get("prompt", "")))
    eid = re.search(r"(SYN-EOB-\d+)", b).group(1)
    pat = re.search(r"Patient Account:\s*(\S+)", b).group(1)
    prov = re.search(r"Provider ID:\s*(\S+)", b).group(1)
    m = re.search(r"TOTALS.*?Billed:\s*\$([\d,]+\.\d{2})\s*\|\s*Allowed:\s*\$([\d,]+\.\d{2})\s*\|\s*Copay:\s*\$([\d,]+\.\d{2})\s*\|\s*Insurer Owed:\s*\$([\d,]+\.\d{2})", b)
    billed, allowed, copay, owed = [_cents(m.group(i)) for i in range(1, 5)]
    return {
        "doc_type": "medical_billing_synthetic", "eob_id": eid, "patient_account": pat,
        "provider_id": prov, "billed_cents": billed, "allowed_cents": allowed,
        "copay_cents": copay, "insurer_owed_cents": owed,
    }


def baseline_purchase_orders(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("purchase_orders", "mm_regex_extraction", rows, _predict_po)


def baseline_payroll_stubs(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("payroll_stubs", "mm_regex_extraction", rows, _predict_payroll)


def baseline_insurance_claims(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("insurance_claims", "mm_regex_extraction", rows, _predict_insurance)


def baseline_medical_billing(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return _eval_predictor("medical_billing", "mm_regex_extraction", rows, _predict_eob)


_BOL_ROW_RE = re.compile(r"^\s*([A-Z]{4}\d{7})\s+(\d{4}\.\d{2})\s+(\d+)\s+\$([\d,]+\.\d{2})\s+(YES|NO)", re.M)


def check_shipping_truncation(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Verify every container row referenced by target.container_count is present in the prompt."""
    preds: List[Dict[str, Any]] = []
    truncated_ids: List[str] = []
    grounded = 0
    for r in rows:
        tgt = _target_obj(r)
        prompt = str(r.get("prompt", ""))
        found = _BOL_ROW_RE.findall(prompt)
        expected = tgt.get("container_count") if isinstance(tgt, dict) else None
        is_grounded = isinstance(expected, int) and len(found) >= expected
        preds.append({"id": r.get("id"), "found_containers": len(found), "expected_containers": expected, "grounded": is_grounded})
        if is_grounded:
            grounded += 1
        else:
            truncated_ids.append(str(r.get("id", "")))
    n = len(rows)
    acc = (grounded / n) if n else 0.0
    return {
        "family": "shipping_manifests",
        "baseline": "shipping_truncation_grounding_check",
        "accuracy": round(acc, 6),
        "correct": grounded,
        "n": n,
        "truncated_count": len(truncated_ids),
        "truncated_ids": truncated_ids[:20],
        "fails_70_bar": False,
        "fails_grounding_gate": len(truncated_ids) > 0,
        "preds": preds,
    }


STRONG_BASELINE_REGISTRY: Dict[str, Callable[[List[Dict[str, Any]]], Dict[str, Any]]] = {
    "kestrel_reconcile": baseline_kestrel_reconcile,
    "vespera_doc_to_json": baseline_vespera_doc_to_json,
    "vespera_tools": baseline_vespera_tools,
    "vespera_support": baseline_vespera_support,
    "support_escalation": baseline_support_escalation,
    "purchase_orders": baseline_purchase_orders,
    "payroll_stubs": baseline_payroll_stubs,
    "insurance_claims": baseline_insurance_claims,
    "medical_billing": baseline_medical_billing,
    "shipping_manifests": check_shipping_truncation,
}


def run_strong_baseline(family: str, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if family not in STRONG_BASELINE_REGISTRY:
        raise KeyError(f"Unknown baseline family {family!r}. Registered: {sorted(STRONG_BASELINE_REGISTRY)}")
    return STRONG_BASELINE_REGISTRY[family](rows)
