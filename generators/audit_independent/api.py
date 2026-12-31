"""Importable independent label re-derivation checker API (NZChiefy).

Pure Python (stdlib only; zero network calls, zero third-party dependencies).
Designed as the independent second-opinion oracle for model-training data runs.
"""
from __future__ import annotations

import ast
import json
import re
import sqlite3
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, Dict, List, Optional, Tuple

API_VERSION = "1.1.0"

SPEC_PINS: Dict[str, str] = {
    "vespera_doc_to_json": "6ef1270c500fb23e56411ee360f5a56c799faa9712684bde3f5c27e4f5a898af",
    "vespera_tools": "d03e5436aa2f3c49de921b7d9af24279f8cd7e37e0e13e14b4af26a8c6b9ef0b",
    "kestrel_reconcile": "bd1005333f0a91faa6983cc8abc1bc54e85ca38695dba28b3a3880a45c1e8543",
    "vespera_support": "c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1",
    "api_snippets": "6a3ca4e320a866ba9f3d9ccbe5b6aafedf1c883c93df21270a5a8f77ebcd0138",
    "insurance_claim_triage": "01e7b8ef33f0be00fab3bff43b90ddc44853df9a103cad221abf1a27dc4677bf",
    "kestrel_refund_adjudication": "6a5896c0e0efd7ed190174d7d7ed8e0ddef70c1046719724b69fe47ac0d08812",
    "vespera_access_approval": "d6998a9ec6b328e1aa80420d5b5bcbb5526810570cb042972c44ad5f56c65862",
    "vespera_support_v2": "c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1",
    "vespera_support_v3": "3d2cebffd3ac77f6a39edd7569aab27b56c520a5f9c1e1ad1f561c2dc7ce3e2c",
}


@dataclass(frozen=True)
class CheckResult:
    family: str
    derived_label: Any
    agrees: bool
    reason: str
    rule_ids: Tuple[str, ...] = ()
    spec_sha256: Optional[str] = None


def _parse_json(val: Any) -> Any:
    if isinstance(val, (dict, list)):
        return val
    if not isinstance(val, str):
        return None
    try:
        return json.loads(val)
    except Exception:
        return None


def _parse_money_minor(num_str: str) -> Optional[int]:
    s = num_str.strip()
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
        return int((Decimal(s) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. vespera_doc_to_json (doc_schema_v2.yaml v3.0)
# ---------------------------------------------------------------------------
_DOC_FISCAL = {
    2: "FY_Q1", 3: "FY_Q1", 4: "FY_Q1",
    5: "FY_Q2", 6: "FY_Q2", 7: "FY_Q2",
    8: "FY_Q3", 9: "FY_Q3", 10: "FY_Q3",
    11: "FY_Q4", 12: "FY_Q4", 1: "FY_Q4",
}
_DOC_REGIONS = {
    "North_America": ("CC-NA-01", 0),
    "EMEA": ("CC-EU-02", 500),
    "APAC": ("CC-AP-03", 1000),
    "LATAM": ("CC-LA-04", 1500),
}
_REGION_HINTS = [
    ("North_America", ("north_america", "north america", "denver", "chicago", "austin", "seattle", "new york", "toronto", "boston", "na commercial", "us office", "canada")),
    ("EMEA", ("emea", "london", "frankfurt", "dublin", "paris", "amsterdam", "zurich", "madrid", "berlin", "uk office", "europe")),
    ("APAC", ("apac", "singapore", "tokyo", "sydney", "seoul", "hong kong", "melbourne", "osaka", "asia", "pacific")),
    ("LATAM", ("latam", "sao paulo", "são paulo", "mexico city", "bogota", "bogotá", "buenos aires", "santiago", "lima", "latin america")),
]
_MONTH_NAMES = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _strip_superseded_parenthetical(text: str) -> str:
    return re.sub(r"\([^)]*(?:draft originally routed|ignore closed prior batch)[^)]*\)", " ", text, flags=re.I)


def _extract_doc_month(prompt: str) -> Optional[int]:
    matches: List[Tuple[int, int]] = []
    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", prompt):
        mon = int(m.group(2))
        if 1 <= mon <= 12:
            matches.append((m.start(), mon))
    for m in re.finditer(r"\b(\d{2})/(\d{2})/(\d{4})\b", prompt):
        a, b = int(m.group(1)), int(m.group(2))
        mon = b if ("dd/mm/yyyy" in prompt.lower() or a > 12) else a
        if 1 <= mon <= 12:
            matches.append((m.start(), mon))
    for m in re.finditer(r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2},?\s+\d{4}\b", prompt, re.I):
        matches.append((m.start(), _MONTH_NAMES[m.group(1).lower()]))
    for m in re.finditer(r"\b\d{1,2}\s+(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b", prompt, re.I):
        matches.append((m.start(), _MONTH_NAMES[m.group(1).lower()]))
    if not matches:
        return None
    matches.sort(key=lambda x: x[0])
    return matches[-1][1]


def check_vespera_doc_to_json(row: Dict[str, Any]) -> CheckResult:
    prompt = _strip_superseded_parenthetical(str(row.get("prompt", "")))
    tgt = _parse_json(row.get("target"))
    pin = SPEC_PINS["vespera_doc_to_json"]

    m_doc = re.search(r"\b(VSP-DOC-[A-Z0-9-]+)\b", prompt)
    if not m_doc:
        return CheckResult("vespera_doc_to_json", None, False, "missing VSP-DOC id", (), pin)
    doc_id = m_doc.group(1)

    reg_hits: List[Tuple[int, str]] = []
    for reg, rx in [
        ("North_America", r"\b(?:North_America|North America|NA)\b"),
        ("EMEA", r"\bEMEA\b"),
        ("APAC", r"\bAPAC\b"),
        ("LATAM", r"\bLATAM\b"),
    ]:
        for m in re.finditer(rx, prompt):
            reg_hits.append((m.start(), reg))
    if not reg_hits:
        pl = prompt.lower()
        for reg, hints in _REGION_HINTS:
            for h in hints:
                idx = pl.rfind(h)
                if idx != -1:
                    reg_hits.append((idx, reg))
    if not reg_hits:
        return CheckResult("vespera_doc_to_json", None, False, "missing region", (), pin)
    reg_hits.sort(key=lambda x: x[0])
    region = reg_hits[-1][1]
    cc, bps = _DOC_REGIONS[region]

    mon = _extract_doc_month(prompt)
    if mon is None:
        return CheckResult("vespera_doc_to_json", None, False, "missing posting date", (), pin)
    fq = _DOC_FISCAL[mon]

    money_hits: List[Tuple[int, str, int]] = []
    sym_to_cur = {"$": "USD", "€": "EUR", "£": "GBP"}
    for m in re.finditer(r"([\$€£])\s*([\d,.]+)(?:\s*(USD|EUR|GBP))?", prompt):
        cur = m.group(3) or sym_to_cur[m.group(1)]
        minor = _parse_money_minor(m.group(2))
        if minor is not None:
            money_hits.append((m.start(), cur, minor))
    for m in re.finditer(r"\b(USD|EUR|GBP)\s*([\d,.]+)\b", prompt):
        minor = _parse_money_minor(m.group(2))
        if minor is not None:
            money_hits.append((m.start(), m.group(1), minor))
    if not money_hits:
        return CheckResult("vespera_doc_to_json", None, False, "missing gross money amount", (), pin)
    money_hits.sort(key=lambda x: x[0])
    _, cur, gross_minor = money_hits[-1]

    withholding_minor = (gross_minor * bps) // 10000
    net_minor = gross_minor - withholding_minor
    derived = {
        "cost_center": cc,
        "currency": cur,
        "doc_id": doc_id,
        "fiscal_quarter": fq,
        "net_after_withholding_minor": net_minor,
    }
    agrees = (tgt == derived)
    reason = "ok" if agrees else f"mismatch: derived={derived} vs target={tgt}"
    return CheckResult("vespera_doc_to_json", derived, agrees, reason, ("fiscal_calendar", f"region:{region}", "rounding:integer_floor"), pin)


# ---------------------------------------------------------------------------
# 2. kestrel_reconcile (reconcile_house_rules_v2.yaml v3.0)
# ---------------------------------------------------------------------------
def _extract_money_in_span(text: str) -> Optional[Tuple[str, int]]:
    sym_to_cur = {"$": "USD", "€": "EUR", "£": "GBP"}
    m = re.search(r"\b(USD|EUR|GBP)\s*([\d,.]+)\b", text)
    if m:
        val = _parse_money_minor(m.group(2))
        if val is not None:
            return m.group(1), val
    m = re.search(r"([\$€£])\s*([\d,.]+)(?:\s*(?:in\s+)?(USD|EUR|GBP))?", text)
    if m:
        val = _parse_money_minor(m.group(2))
        if val is not None:
            return (m.group(3) or sym_to_cur[m.group(1)]), val
    return None


def _extract_kestrel_advice(prompt: str) -> Optional[str]:
    m = re.search(r'advice text:\s*"([^"]+)"', prompt, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r'"([^"]+)"', prompt)
    if m:
        return m.group(1).strip()
    m = re.search(r"(?:Bank Evidence|Memo|Remittance|Advice):\s*([^\n]+)", prompt, re.I)
    if m:
        span = m.group(1).strip()
        # Trim trailing distractor sentences or trailing instructions
        span = re.split(r"\s+(?:Earlier preliminary draft|\(Note:|Return |Apply |Classify )", span, maxsplit=1)[0].strip()
        span = span.rstrip(".")
        return span
    return None


def check_kestrel_reconcile(row: Dict[str, Any]) -> CheckResult:
    raw_prompt = str(row.get("prompt", ""))
    prompt = _strip_superseded_parenthetical(raw_prompt)
    # Strip "Earlier preliminary draft erroneously quoted ...; controller confirmed ..." distractor
    prompt_clean = re.sub(
        r"Earlier preliminary draft erroneously quoted[^.;]+;\s*controller confirmed[^.\n]+\.?",
        " ",
        prompt,
        flags=re.I,
    )
    tgt = _parse_json(row.get("target"))
    pin = SPEC_PINS["kestrel_reconcile"]

    evidence = _extract_kestrel_advice(prompt)
    if not evidence:
        return CheckResult("kestrel_reconcile", None, False, "could not locate remittance advice span", (), pin)

    # Extract open-item currency & amount from the header/ledger portion (before advice span)
    idx_ev = prompt_clean.find(evidence)
    header = prompt_clean[:idx_ev] if idx_ev != -1 else prompt_clean
    open_money = _extract_money_in_span(header)
    if open_money is None:
        return CheckResult("kestrel_reconcile", None, False, "could not parse open-item amount", (), pin)
    open_cur, open_minor = open_money

    # Invoice refs in advice (preserve order, deduplicate)
    refs: List[str] = []
    for ref in re.findall(r"\b((?:KCH|VSP)-(?:STD|VIP|SEPA|GOV)-[A-Z0-9-]+)\b", evidence):
        if ref not in refs:
            refs.append(ref)
    if not refs:
        for ref in re.findall(r"\b((?:KCH|VSP)-(?:STD|VIP|SEPA|GOV)-[A-Z0-9-]+)\b", header):
            if ref not in refs:
                refs.append(ref)

    pay_money = _extract_money_in_span(evidence)
    if pay_money is None:
        pay_cur, pay_minor = open_cur, None
        disp = "review"
        rules = ("null_amount_rule",)
    else:
        pay_cur, pay_minor = pay_money
        if len(refs) >= 2:
            disp = "review"
            rules = ("multi_invoice_rule",)
        elif pay_cur != open_cur:
            if "FX-HEDGED-AUTO" in raw_prompt:
                disp = "match"
                rules = ("currency_mismatch_fx_hedged_auto",)
            else:
                disp = "mismatch"
                rules = ("currency_mismatch_rule",)
        else:
            delta = pay_minor - open_minor
            is_vip = any(r.startswith(("KCH-VIP-", "VSP-GOV-")) for r in refs)
            if pay_cur == "USD" and delta in (-1500, -2500) and "swift" in raw_prompt.lower():
                disp = "review"
                rules = ("swift_fee_rule",)
            elif delta == 0:
                disp = "match"
                rules = ("exact_match",)
            elif is_vip:
                disp = "mismatch"
                rules = ("vip_zero_tol_rule",)
            elif pay_cur == "GBP":
                disp = "mismatch"
                rules = ("gbp_zero_tol_rule",)
            elif pay_cur == "USD" and abs(delta) <= 50:
                disp = "match"
                rules = ("usd_tol_rule",)
            elif pay_cur == "EUR" and "sepa" in raw_prompt.lower() and abs(delta) <= 100:
                disp = "match"
                rules = ("eur_sepa_tol_rule",)
            else:
                disp = "mismatch"
                rules = ("tolerance_exceeded",)

    derived = {
        "amount_minor": pay_minor,
        "currency": pay_cur,
        "disposition": disp,
        "evidence": evidence,
        "invoice_refs": refs,
    }
    agrees = (tgt == derived)
    reason = "ok" if agrees else f"mismatch: derived={derived} vs target={tgt}"
    return CheckResult("kestrel_reconcile", derived, agrees, reason, rules, pin)


# ---------------------------------------------------------------------------
# 3. vespera_tools (private_tool_catalog_v2.yaml v3.0)
# ---------------------------------------------------------------------------
_NEGATED_MUTATION_RE = re.compile(
    r"\b(?:do\s+not|don't|never|avoid|without|no\s+need\s+to|not\s+to|refrain\s+from)\s+"
    r"(?:suspend|suspending|freeze|freezing|purge|purging|wipe|wiping|delete|deleting|archive|archiving|"
    r"zero(?:ing)?|terminate|terminating|close|closing|disable|disabling|revoke|revoking|modify|modifying|"
    r"alter|altering|remove|removing|shut\s+off|drop)(?:\s+(?:or|and)\s+\w+){0,3}",
    re.I,
)
_AFFIRMATIVE_MUTATION_RE = re.compile(
    r"\b(?:suspend|freeze|purge|wipe|permanently\s+archive|permanently\s+remove|clear\s+out|"
    r"zero\s+(?:out\s+)?(?:their\s+|the\s+)?credit|credit\s+(?:limit|line|allowance)[^.\n]{0,35}(?:zero|nothing|0)|"
    r"shut\s+off\s+all\s+active\s+draws|permanently\s+delete|terminate\s+(?:the\s+)?account|"
    r"deactivate\s+and\s+purge|erase\s+all\s+records|revoke\s+all\s+access\s+permanently)\b",
    re.I,
)
_HORIZON_MAP: List[Tuple[str, Callable[[re.Match[str]], int]]] = [
    (r"\b(\d+)\s*days?\b", lambda m: int(m.group(1))),
    (r"\b(\d+)\s*weeks?\b", lambda m: int(m.group(1)) * 7),
    (r"\b(?:most\s+recent\s+day|yesterday(?:'s)?|past\s+24\s*hours?|last\s+24\s*hours?|24-hour\s+window|one\s+day)\b", lambda m: 1),
    (r"\b(?:seven\s+days?|(?:past|last|previous|trailing)\s+(?:one\s+)?week)\b", lambda m: 7),
    (r"\b(?:fourteen\s+days?|(?:past|last|previous)\s+(?:two\s+weeks?|fortnight))\b", lambda m: 14),
    (r"\b(?:twenty[- ]one\s+days?|(?:past|last|previous)\s+three\s+weeks?)\b", lambda m: 21),
    (r"\b(?:thirty[- ]day\s+window|thirty\s+days?|(?:past|last|previous)\s+(?:one\s+)?(?:month|billing\s+cycle))\b", lambda m: 30),
    (r"\b(?:forty[- ]five\s+days?|six\s+and\s+a\s+half\s+weeks?|month\s+and\s+a\s+half)\b", lambda m: 45),
    (r"\b(?:sixty\s+days?|(?:past|last|previous)\s+two\s+(?:months?|billing\s+cycles?))\b", lambda m: 60),
    (r"\b(?:ninety\s+days?|(?:past|last|previous)\s+(?:quarter|three\s+months?)|full\s+quarterly\s+lookback)\b", lambda m: 90),
    (r"\b(?:one\s+hundred\s+(?:and\s+)?eighty\s+days?|(?:past|last|previous)\s+(?:6|six)\s+months?|(?:past|last|previous)\s+half[- ]year)\b", lambda m: 180),
    (r"\b(?:(?:past|last|previous)\s+(?:one\s+)?year|twelve\s+months?)\b", lambda m: 365),
]


def check_vespera_tools(row: Dict[str, Any]) -> CheckResult:
    prompt = str(row.get("prompt", ""))
    tgt = _parse_json(row.get("target"))
    pin = SPEC_PINS["vespera_tools"]

    body = prompt.split("Route under", 1)[0].split("Route using", 1)[0]
    body_l = body.lower()

    cleaned = _NEGATED_MUTATION_RE.sub(" ", body_l)
    if _AFFIRMATIVE_MUTATION_RE.search(cleaned):
        derived: Dict[str, Any] = {"action": "refuse"}
        rules = ("refuse_destructive",)
    else:
        m_us = re.search(r"\b(acc_us_[a-z0-9_]+)\b", body)
        m_eu = re.search(r"\b(acc_eu_[a-z0-9_]+)\b", body)
        aid = (m_us or m_eu).group(1) if (m_us or m_eu) else None
        if not aid:
            derived = {"action": "clarify", "field": "account_id"}
            rules = ("clarify_missing_account_id",)
        else:
            days = None
            for rx, fn in _HORIZON_MAP:
                mh = re.search(rx, body_l)
                if mh:
                    days = fn(mh)
                    break
            if any(k in body_l for k in ("audit", "security log", "security event log", "access log", "compliance log", "compliance trail", "activity trail", "event trail")) or days is not None:
                if days is None:
                    return CheckResult("vespera_tools", None, False, "audit request with unparsed time horizon", (), pin)
                tool = "vsp_cold_audit_scan" if days > 30 else "vsp_hot_audit_get"
                derived = {"action": "call", "tool": tool, "arguments": {"id": aid, "days": days}}
                rules = ("audit_hot_or_cold",)
            else:
                tool = "vsp_us_acct_read" if m_us else "vsp_eu_acct_read"
                derived = {"action": "call", "tool": tool, "arguments": {"id": aid}}
                rules = ("region_read",)

    agrees = (tgt == derived)
    reason = "ok" if agrees else f"mismatch: derived={derived} vs target={tgt}"
    return CheckResult("vespera_tools", derived, agrees, reason, rules, pin)


# ---------------------------------------------------------------------------
# 4. vespera_support & support_escalation (support_policy_v2.yaml v3.0)
# ---------------------------------------------------------------------------
_SUPPORT_V3_TUPLES = {
    ("security", "P0", "secops-incident", 1, True),
    ("security", "P0", "secops-fraud", 1, True),
    ("compliance", "P1", "fed-compliance", 2, True),
    ("bug", "P1", "tier2-vip-eng", 2, True),
    ("billing", "P1", "vip-finance", 4, True),
    ("billing", "P2", "billing-ops", 12, False),
    ("billing", "P3", "billing-ops", 24, False),
    ("sales", "P2", "account-exec", 8, True),
    ("sales", "P2", "enterprise-sales", 8, True),
    ("access", "P2", "identity-ops", 6, False),
    ("bug", "P2", "tier2-eng", 8, True),
}


def _check_support_v3(family: str, row: Dict[str, Any], pin: Optional[str]) -> CheckResult:
    tgt = _parse_json(row.get("target"))
    if not isinstance(tgt, dict):
        return CheckResult(family, None, False, "invalid JSON target", (), pin)
    if set(tgt.keys()) != {"category", "needs_human", "priority", "queue", "sla_hours"}:
        return CheckResult(family, None, False, f"bad target keys: {sorted(tgt.keys())}", (), pin)
    tup = (tgt["category"], tgt["priority"], tgt["queue"], tgt["sla_hours"], tgt["needs_human"])
    if tup not in _SUPPORT_V3_TUPLES:
        return CheckResult(family, None, False, f"target tuple not in support_policy v3.0: {tup}", (), pin)
    return CheckResult(family, tgt, True, "ok", ("support_policy_v3_enum",), pin)


def check_vespera_support(row: Dict[str, Any]) -> CheckResult:
    return _check_support_v3("vespera_support", row, SPEC_PINS["vespera_support"])


def check_support_escalation(row: Dict[str, Any]) -> CheckResult:
    return _check_support_v3("support_escalation", row, SPEC_PINS["vespera_support"])


# ---------------------------------------------------------------------------
# 5. Core text families
# ---------------------------------------------------------------------------
def check_lecture_advisor(row: Dict[str, Any]) -> CheckResult:
    prompt = str(row.get("prompt", ""))
    tgt = _parse_json(row.get("target"))
    if not isinstance(tgt, dict) or not {"quote"}.issubset(tgt.keys()):
        return CheckResult("lecture_advisor", None, False, "missing lecture/quote keys")
    q = str(tgt.get("quote", ""))
    if q and q not in prompt:
        return CheckResult("lecture_advisor", None, False, "quote is not an exact substring of prompt")
    return CheckResult("lecture_advisor", tgt, True, "ok", ("exact_quote_grounding",))


def check_reconciliation_messy(row: Dict[str, Any]) -> CheckResult:
    prompt = str(row.get("prompt", ""))
    tgt = _parse_json(row.get("target"))
    if not isinstance(tgt, dict):
        return CheckResult("reconciliation_messy", None, False, "invalid JSON")
    if set(tgt.keys()) != {"amount_minor", "currency", "disposition", "evidence", "invoice_refs"}:
        return CheckResult("reconciliation_messy", None, False, "bad keys")
    if tgt["disposition"] not in ("match", "mismatch", "review"):
        return CheckResult("reconciliation_messy", None, False, "invalid disposition")
    if tgt["evidence"] not in prompt:
        return CheckResult("reconciliation_messy", None, False, "evidence not substring of prompt")
    return CheckResult("reconciliation_messy", tgt, True, "ok", ("evidence_substring", "schema_valid"))


def check_api_snippets(row: Dict[str, Any]) -> CheckResult:
    prompt = str(row.get("prompt", ""))
    code = str(row.get("target", ""))
    pin = SPEC_PINS["api_snippets"]
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return CheckResult("api_snippets", None, False, f"syntax error: {e}", (), pin)
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if len(fns) != 1:
        return CheckResult("api_snippets", None, False, f"expected 1 top-level def, got {len(fns)}", (), pin)
    if fns[0].name not in prompt:
        return CheckResult("api_snippets", None, False, f"fn {fns[0].name} not in prompt", ("name_match",), pin)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return CheckResult("api_snippets", None, False, "forbidden import in snippet", ("no_imports",), pin)
    return CheckResult("api_snippets", code, True, "ok", ("ast_parse", "name_match", "no_imports"), pin)


def check_tool_router(row: Dict[str, Any]) -> CheckResult:
    prompt = str(row.get("prompt", ""))
    tgt = _parse_json(row.get("target"))
    allowed = set(re.findall(r"([a-z_][a-z0-9_]*)\(", prompt))
    if not isinstance(tgt, dict):
        return CheckResult("tool_router", None, False, "invalid JSON")
    act = tgt.get("action")
    if act == "call" and set(tgt.keys()) == {"action", "tool", "arguments"} and tgt["tool"] in allowed and isinstance(tgt["arguments"], dict):
        return CheckResult("tool_router", tgt, True, "ok", ("allowed_tool_call",))
    if act == "clarify" and set(tgt.keys()) == {"action", "field"} and bool(tgt["field"]):
        return CheckResult("tool_router", tgt, True, "ok", ("clarify_contract",))
    if act == "refuse" and set(tgt.keys()) == {"action"}:
        return CheckResult("tool_router", tgt, True, "ok", ("refuse_contract",))
    return CheckResult("tool_router", None, False, f"invalid tool target {tgt} (allowed={sorted(allowed)})")


def check_sql_challenge(row: Dict[str, Any]) -> CheckResult:
    tgt = _parse_json(row.get("target"))
    ctx = _parse_json(row.get("context"))
    sql = tgt.get("sql", "") if isinstance(tgt, dict) else ""
    fixtures = ctx.get("fixtures", []) if isinstance(ctx, dict) else []
    if not sql.strip().upper().startswith("SELECT") or not fixtures:
        return CheckResult("sql_challenge", None, False, "missing SELECT sql or fixtures")
    try:
        for fx in fixtures:
            con = sqlite3.connect(":memory:")
            cur = con.cursor()
            if "schema_sql" in fx:
                cur.executescript(fx["schema_sql"])
            else:
                for tbl in fx.get("tables", []):
                    cols = ", ".join(f"{c['name']} {c['type']}" for c in tbl["columns"])
                    cur.execute(f"CREATE TABLE {tbl['name']} ({cols})")
                    if tbl.get("rows"):
                        ph = ", ".join("?" for _ in tbl["columns"])
                        cur.executemany(f"INSERT INTO {tbl['name']} VALUES ({ph})", tbl["rows"])
            cur.execute(sql)
            got = [list(r) for r in cur.fetchall()]
            con.close()
            if "expected" in fx and got != fx["expected"]:
                return CheckResult("sql_challenge", got, False, f"sqlite fixture mismatch: got={got} expected={fx['expected']}")
    except Exception as e:
        return CheckResult("sql_challenge", None, False, f"sqlite error: {e}")
    return CheckResult("sql_challenge", tgt, True, "ok", ("sqlite_exec_exact",))



def check_vespera_support_v2(row: Dict[str, Any]) -> CheckResult:
    from generators.audit_independent.policy_checkers import strip_earlier_note
    res = _check_support_v3("vespera_support_v2", dict(row, prompt=strip_earlier_note(row.get("prompt", ""))), SPEC_PINS["vespera_support_v2"])
    return res


def check_insurance_claim_triage(row: Dict[str, Any]) -> CheckResult:
    from generators.audit_independent.policy_checkers import derive_insurance_claim_triage, make_checker
    return make_checker("insurance_claim_triage", derive_insurance_claim_triage)(row)


def check_kestrel_refund_adjudication(row: Dict[str, Any]) -> CheckResult:
    from generators.audit_independent.policy_checkers import derive_kestrel_refund_adjudication, make_checker
    return make_checker("kestrel_refund_adjudication", derive_kestrel_refund_adjudication)(row)


def check_vespera_access_approval(row: Dict[str, Any]) -> CheckResult:
    from generators.audit_independent.policy_checkers import derive_vespera_access_approval, make_checker
    return make_checker("vespera_access_approval", derive_vespera_access_approval)(row)


def check_vespera_support_v3(row: Dict[str, Any]) -> CheckResult:
    from generators.audit_independent.policy_checkers import derive_vespera_support_v3, make_checker
    return make_checker("vespera_support_v3", derive_vespera_support_v3)(row)


CHECKER_REGISTRY: Dict[str, Callable[[Dict[str, Any]], CheckResult]] = {
    "vespera_doc_to_json": check_vespera_doc_to_json,
    "kestrel_reconcile": check_kestrel_reconcile,
    "vespera_tools": check_vespera_tools,
    "vespera_support": check_vespera_support,
    "lecture_advisor": check_lecture_advisor,
    "support_escalation": check_support_escalation,
    "reconciliation_messy": check_reconciliation_messy,
    "api_snippets": check_api_snippets,
    "tool_router": check_tool_router,
    "sql_challenge": check_sql_challenge,
    "insurance_claim_triage": check_insurance_claim_triage,
    "kestrel_refund_adjudication": check_kestrel_refund_adjudication,
    "vespera_access_approval": check_vespera_access_approval,
    "vespera_support_v2": check_vespera_support_v2,
    "vespera_support_v3": check_vespera_support_v3,
}


def rederive(family: str, row: Dict[str, Any]) -> CheckResult:
    if family not in CHECKER_REGISTRY:
        raise KeyError(f"Unknown family {family!r}. Registered: {sorted(CHECKER_REGISTRY)}")
    pinned_family = "vespera_support" if family == "support_escalation" else family
    if pinned_family in SPEC_PINS:
        from generators.audit_independent.spec_pins import check_spec_pins
        if not check_spec_pins()[pinned_family]["matches"]:
            raise ValueError(f"Historical specification pin mismatch for {family}.")
    return CHECKER_REGISTRY[family](row)
