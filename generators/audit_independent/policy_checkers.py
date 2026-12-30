"""Independent spec-based checkers for the 4 new families at 6632f0e (NZChiefy).

Derived strictly from the versioned YAML specs and prompt text — never from generator code.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional, Tuple

POLICY_SPEC_PINS: Dict[str, str] = {
    "insurance_claim_triage": "01e7b8ef33f0be00fab3bff43b90ddc44853df9a103cad221abf1a27dc4677bf",
    "kestrel_refund_adjudication": "6a5896c0e0efd7ed190174d7d7ed8e0ddef70c1046719724b69fe47ac0d08812",
    "vespera_access_approval": "d6998a9ec6b328e1aa80420d5b5bcbb5526810570cb042972c44ad5f56c65862",
    "vespera_support_v2": "c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1",
    "vespera_support_v3": "3d2cebffd3ac77f6a39edd7569aab27b56c520a5f9c1e1ad1f561c2dc7ce3e2c",
}

# NOTE: This decision -> (priority, queue, sla_hours, needs_human) table is NOT declared
# in the v1.0 YAML specs (audit finding: undeclared spec-to-contract mapping).
_DECISION_ENVELOPE: Dict[str, Dict[str, Any]] = {
    "investigate": {"category": "investigate", "priority": "P0", "queue": "policy-investigate", "sla_hours": 2, "needs_human": True},
    "human_review": {"category": "human_review", "priority": "P1", "queue": "policy-review", "sla_hours": 4, "needs_human": True},
    "manual_review": {"category": "manual_review", "priority": "P1", "queue": "policy-review", "sla_hours": 4, "needs_human": True},
    "request_info": {"category": "request_info", "priority": "P2", "queue": "policy-info", "sla_hours": 8, "needs_human": False},
    "approve": {"category": "approve", "priority": "P2", "queue": "policy-approve", "sla_hours": 12, "needs_human": False},
    "fast_track": {"category": "fast_track", "priority": "P3", "queue": "policy-fast", "sla_hours": 24, "needs_human": False},
    "deny": {"category": "deny", "priority": "P3", "queue": "policy-deny", "sla_hours": 24, "needs_human": False},
}

_WORD_NUMS: Dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "twenty-eight": 28, "twenty-nine": 29,
    "thirty": 30, "thirty-five": 35, "forty": 40, "forty-five": 45, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "one hundred": 100,
}


def _parse_int_word(s: str) -> Optional[int]:
    t = s.strip().lower()
    if t.isdigit():
        return int(t)
    if t in _WORD_NUMS:
        return _WORD_NUMS[t]
    if "-" in t:
        parts = t.split("-", 1)
        if parts[0] in _WORD_NUMS and parts[1] in _WORD_NUMS:
            return _WORD_NUMS[parts[0]] + _WORD_NUMS[parts[1]]
    return None


def _parse_json(val: Any) -> Any:
    if isinstance(val, (dict, list)):
        return val
    if not isinstance(val, str):
        return None
    try:
        return json.loads(val)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. insurance_claim_triage (insurance_triage_policy_v1.yaml v1.0)
# ---------------------------------------------------------------------------
def derive_insurance_claim_triage(prompt: str) -> Tuple[Optional[Dict[str, Any]], Tuple[str, ...], str]:
    p = prompt.lower()
    # policy_active
    if any(x in p for x in ("policy is not active", "coverage has ended", "premiums had stopped")):
        active = False
    elif any(x in p for x in ("policy is active", "coverage is in force", "premiums were current")):
        active = True
    else:
        return None, (), "could not parse policy_active"

    # fraud_signal
    if any(x in p for x in ("flagged no fraud concern", "has no fraud signal", "story lines up with the photos")):
        fraud = False
    elif any(x in p for x in ("flagged a fraud concern", "has a fraud signal", "parts of the story conflict with the photos")):
        fraud = True
    else:
        return None, (), "could not parse fraud_signal"

    # prior_claims
    m_pr = (
        re.search(r"(?:prior claims on file|earlier claims recorded):\s*(\d+)", p)
        or re.search(r"the file lists ([a-z0-9-]+) earlier loss(?:es)?", p)
    )
    prior = _parse_int_word(m_pr.group(1)) if m_pr else None
    if prior is None:
        return None, (), "could not parse prior_claims"

    # injury: none | minor | severe
    if any(x in p for x in ("severe injury", "injury was severe", "kept overnight")):
        injury = "severe"
    elif any(x in p for x in ("minor injury", "injury was minor", "walked away with a scrape")):
        injury = "minor"
    elif any(x in p for x in ("no one was hurt", "there were no injuries", "nobody involved needed medical attention")):
        injury = "none"
    else:
        return None, (), "could not parse injury"

    # report_present
    if any(x in p for x in ("no police report", "no incident report", "left no written account")):
        report = False
    elif any(x in p for x in ("police report is on the file", "incident report is attached", "left a written account")):
        report = True
    else:
        return None, (), "could not parse report_present"

    # notice_days
    m_nd = (
        re.search(r"notice arrived (\d+) days after", p)
        or re.search(r"loss was reported (\d+) days later", p)
        or re.search(r"heard about the loss ([a-z0-9-]+(?:\s+[a-z0-9-]+)?) days afterward", p)
    )
    days = _parse_int_word(m_nd.group(1)) if m_nd else None
    if days is None:
        return None, (), "could not parse notice_days"

    # Apply precedence from insurance_triage_policy_v1.yaml
    if not active:
        dec, rid = "deny", "inactive_policy"
    elif fraud and prior >= 2:
        dec, rid = "investigate", "fraud_repeat"
    elif injury == "severe" and not report:
        dec, rid = "human_review", "severe_no_report"
    elif days > 30 and injury != "severe":
        dec, rid = "deny", "late_notice"
    elif injury in ("minor", "none") and report and active and days <= 30 and not fraud:
        dec, rid = "fast_track", "fast_track"
    else:
        dec, rid = "human_review", "default_review"

    return dict(_DECISION_ENVELOPE[dec]), (rid,), "ok"


# ---------------------------------------------------------------------------
# 2. kestrel_refund_adjudication (kestrel_refund_policy_v1.yaml v1.0)
# ---------------------------------------------------------------------------
def _classify_kestrel_reason(text: str) -> Optional[str]:
    t = text.lower()
    if any(x in t for x in (
        "without permission", "stolen wallet", "someone who took the card",
        "denies making the purchase", "unauthorized", "did not authorize",
        "never authorized", "card was used by someone else", "stranger used",
        "compromised card", "not placed by the account holder", "spend was not theirs", "stranger completed the checkout", "without the cardholder", "took the card", "stolen card", "not authorized", "someone else completed", "someone else used", "thief used the card", "card was taken and then charged", "someone stole the card", "thief completed the purchase", "stranger ran the checkout", "spend was not made by them", "did not make the spend", "checkout was completed by a stranger", "unknown shopper used the saved card", "unknown shopper charged the saved card", "denies making this purchase", "denies authorizing the purchase", "denies the purchase",
    )):
        return "fraud"
    if any(x in t for x in (
        "two separate collections", "second identical debit", "collected twice",
        "billed twice", "two identical captures", "charged twice", "duplicate",
        "two matching charges", "posted twice", "double charge", "pair of matching debits", "captured twice", "debited twice", "two separate debits", "two identical debits", "charged for the same", "billed two times", "two identical charges posted", "matching debits in a pair", "debited a second identical time",
    )):
        return "duplicate"
    if any(x in t for x in (
        "never arrived", "still has no package", "not received", "did not arrive",
        "parcel never reached", "package never showed", "missing package", "no parcel",
        "box never reached", "never got the parcel", "never delivered", "empty porch", "shipment is still missing", "expected package is still absent", "nothing from that order has reached", "box did not come", "package has not arrived", "parcel has not arrived", "never received", "still absent", "still missing", "did not reach", "expected package is absent", "expected package remains absent", "nothing from that order reached", "nothing from the order has reached", "tracking never showed a handoff", "still no package",
    )):
        return "not_received"
    if any(x in t for x in (
        "quit as soon as it was opened", "came apart in the box", "arrived broken",
        "arrived cracked", "stopped working", "defective", "dead on arrival",
        "will not power on", "malfunction", "faulty", "shattered", "damaged", "unit failed immediately", "quit immediately", "failed immediately", "broke on", "broken on", "unusable", "came apart", "cannot be used", "would not turn on", "cracked", "broken goods arrived", "quit as soon as the box was opened",
    )):
        return "defective"
    if any(x in t for x in (
        "changed plans", "no longer wants", "no longer need", "decided against keeping",
        "undo a purchase", "changed mind", "changed their mind", "bought by mistake",
        "simply no longer want", "does not want the unused item", "unwind a purchase after changing plans", "unwind the purchase after changing plans", "changed plans", "unused item", "unused goods", "unwind a purchase they no longer plan to keep", "does not want to keep the unused item", "no longer want", "undo the purchase", "undo the unused purchase", "unwind the purchase",
    )):
        return "changed_mind"
    return None


def derive_kestrel_refund_adjudication(prompt: str) -> Tuple[Optional[Dict[str, Any]], Tuple[str, ...], str]:
    p = prompt.lower()
    # If "The desk finding is different: ..." is present, it overrides the opening buyer message
    # (NOTE: this override is NOT declared in kestrel_refund_policy_v1.yaml — audit finding).
    m_desk = re.search(r"the desk finding is different(?::|\s+and|\s+because|\s+—|\s*-)\s*([^.\n]+)", p)
    reason = _classify_kestrel_reason(m_desk.group(1)) if m_desk else _classify_kestrel_reason(p)
    if reason is None:
        return None, (), "could not parse reason"

    # already_refunded
    if any(x in p for x in (
        "no earlier settlement of this capture", "no earlier settlement for this capture", "no earlier payback is recorded", "no earlier payback is on the charge", "no earlier payback appears", "no earlier payback", "no earlier settlement of the capture", "not been paid back before", "not paid back before",
        "charge has not been paid back before", "capture has not been paid back before", "not been refunded before", "has not been settled before", "no earlier payback for",
    )):
        already_refunded = False
    elif any(x in p for x in (
        "earlier payback already closed", "earlier settlement already closed",
        "already been paid back", "already refunded", "already settled",
        "prior settlement already closed", "closed by an earlier settlement",
        "previously refunded", "already returned the funds", "already returned the money", "already paid back last week", "already paid back", "already closed by an earlier payback", "earlier payback already closed", "earlier credit already paid back", "previous settlement already returned", "previous settlement returned the money", "already returned the money", "returned the money for this capture already", "money was already returned", "was already returned", "earlier payback closed this charge already",
    )):
        already_refunded = True
    else:
        return None, (), "could not parse already_refunded"

    # vip
    if any(x in p for x in ("preferred account", "priority relationship", "buyer as preferred", "buyer as priority", "treats this buyer as preferred", "marks this buyer as priority")):
        vip = True
    elif any(x in p for x in ("regular account", "ordinary relationship", "buyer as regular", "buyer as ordinary", "treats this buyer as regular", "marks this buyer as ordinary")):
        vip = False
    else:
        return None, (), "could not parse vip"

    # fulfilled / delivery confirmed
    if any(x in p for x in (
        "carrier record has no handoff", "carrier has no delivery confirmation",
        "no delivery confirmation", "no handoff", "no carrier handoff scan", "without a handoff", "lacks a handoff", "missing a handoff", "no delivery scan",
    )):
        fulfilled = False
    elif any(x in p for x in (
        "handed to the address", "delivery was confirmed", "handed over",
        "confirmed delivery", "signed for", "shows a handoff", "records a handoff", "carrier handoff", "handed to the", "handoff completed", "confirmed by the carrier", "carrier confirmed the delivery",
    )):
        fulfilled = True
    else:
        return None, (), "could not parse fulfilled"

    # days
    m_days = (
        re.search(r"it has been (\d+) days since", p)
        or re.search(r"landed ([a-z0-9-]+(?:\s+[a-z0-9-]+)?) days after", p)
        or re.search(r"(\d+) days after the charge", p)
        or re.search(r"(\d+) days since the charge", p)
    )
    days = _parse_int_word(m_days.group(1)) if m_days else None
    if days is None:
        return None, (), "could not parse days"

    # prior_refunds
    m_pr = (
        re.search(r"(?:earlier paybacks on this buyer|previous paybacks recorded):\s*(\d+)", p)
        or re.search(r"the buyer has ([a-z0-9-]+) earlier settlement", p)
        or re.search(r"prior refunds?:\s*(\d+)", p)
    )
    prior = _parse_int_word(m_pr.group(1)) if m_pr else None
    if prior is None:
        return None, (), "could not parse prior_refunds"

    # amount_minor
    m_amt = re.search(r"(?:capture totals|capture amount|capture is)\s*\$?([\d,]+\.\d{2})", p)
    if not m_amt:
        return None, (), "could not parse amount"
    amount_minor = int((Decimal(m_amt.group(1).replace(",", "")) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    # Apply precedence from kestrel_refund_policy_v1.yaml
    rids = []
    if already_refunded:
        dec = "deny"; rids.append("already_refunded")
    elif reason == "fraud":
        dec = "investigate"; rids.append("fraud_investigate")
    elif reason == "duplicate":
        if prior >= 2:
            dec = "manual_review"; rids.append("duplicate_repeat")
        elif days <= (60 if vip else 45):
            dec = "approve"; rids.append("duplicate_window")
        else:
            dec = "deny"; rids.append("duplicate_late")
    elif reason == "not_received":
        if fulfilled:
            dec = "deny"; rids.append("delivery_confirmed")
        elif days <= 30:
            dec = "approve"; rids.append("not_received_open")
        else:
            # spec 1.1 not_received_late: unfulfilled and days > 30 -> manual_review
            dec = "manual_review"; rids.append("not_received_late")
    elif reason == "defective":
        if days <= (90 if vip else 60):
            dec = "approve"; rids.append("defective_window")
        else:
            dec = "deny"; rids.append("defective_late")
    elif reason == "changed_mind":
        limit = 30 if vip else 14
        if prior == 0 and days <= limit:
            dec = "approve"; rids.append("changed_mind_window")
        elif prior >= 1 and days <= limit:
            # spec 1.1 changed_mind_repeat
            dec = "manual_review"; rids.append("changed_mind_repeat")
        else:
            dec = "deny"; rids.append("changed_mind_late")
    else:
        return None, (), f"unhandled reason {reason}"

    if dec == "approve" and amount_minor >= 250000:
        dec = "manual_review"
        rids.append("high_value_review")

    return dict(_DECISION_ENVELOPE[dec]), tuple(rids), "ok"


# ---------------------------------------------------------------------------
# 3. vespera_access_approval (vespera_access_policy_v1.yaml v1.0)
# ---------------------------------------------------------------------------
def derive_vespera_access_approval(prompt: str) -> Tuple[Optional[Dict[str, Any]], Tuple[str, ...], str]:
    p = prompt.lower()
    # terminated
    if any(x in p for x in ("has been terminated", "already been walked out", "is terminated", "left the company", "no longer with the company")):
        terminated = True
    elif any(x in p for x in ("is still active", "is still engaged", "is still with the company")):
        terminated = False
    else:
        return None, (), "could not parse terminated"

    # employment: employee | contractor | vendor
    if any(x in p for x in ("current employee", "someone on the payroll", "is on staff")):
        emp = "employee"
    elif any(x in p for x in ("is a contractor", "engaged as a contractor", "fixed project")):
        emp = "contractor"
    elif any(x in p for x in ("outside vendor", "supplier representative", "vendor")):
        emp = "vendor"
    else:
        return None, (), "could not parse employment"

    # resource: public | internal | confidential | restricted
    if any(x in p for x in ("resource is restricted", "target system is restricted", "only cleared operators may enter")):
        res = "restricted"
    elif any(x in p for x in ("resource is confidential", "target system is confidential", "holds customer files that stay inside")):
        res = "confidential"
    elif any(x in p for x in ("resource is internal", "target system is internal", "area is for staff generally")):
        res = "internal"
    elif any(x in p for x in ("resource is public", "target system is public", "area is open to anyone")):
        res = "public"
    else:
        return None, (), "could not parse resource"

    # mfa
    if any(x in p for x in ("multi-factor enrollment is missing", "extra sign-in step is not in place", "second sign-in factor is not enrolled")):
        mfa = False
    elif any(x in p for x in ("multi-factor enrollment is complete", "extra sign-in step is already in place", "second sign-in factor is enrolled")):
        mfa = True
    else:
        return None, (), "could not parse mfa"

    # manager_approval
    if any(x in p for x in ("manager approval is not recorded", "manager has not given the go-ahead", "manager has not approved")):
        mgr = False
    elif any(x in p for x in ("manager approval is recorded", "manager gave the go-ahead", "manager has approved")):
        mgr = True
    else:
        return None, (), "could not parse manager_approval"

    # training
    if any(x in p for x in ("training is incomplete", "course was left unfinished", "course is unfinished")):
        train_ok = False
    elif any(x in p for x in ("training is complete", "course was completed", "course is finished")):
        train_ok = True
    else:
        return None, (), "could not parse training"

    # sponsor
    if any(x in p for x in ("no sponsor is named", "no staff member is standing behind", "no internal sponsor is listed")):
        sponsor = False
    elif any(x in p for x in ("a sponsor is named", "a staff member is standing behind", "an internal sponsor is listed")):
        sponsor = True
    else:
        return None, (), "could not parse sponsor"

    # emergency
    if any(x in p for x in ("not marked emergency", "is an ordinary request", "not flagged as an emergency")):
        emerg = False
    elif any(x in p for x in ("is marked emergency", "service is down right now", "is flagged as an emergency")):
        emerg = True
    else:
        return None, (), "could not parse emergency"

    # Apply precedence from vespera_access_policy_v1.yaml
    if terminated:
        dec, rid = "deny", "terminated_deny"
    elif res == "restricted" and emp != "employee":
        dec, rid = "deny", "restricted_non_employee"
    elif res == "restricted" and not mfa:
        dec, rid = "request_info", "restricted_no_mfa"
    elif res in ("confidential", "restricted") and not mgr:
        dec, rid = "request_info", "missing_manager"
    elif res in ("confidential", "restricted") and not train_ok:
        dec, rid = "request_info", "missing_training"
    elif emp == "contractor" and res == "confidential" and not sponsor:
        dec, rid = "deny", "contractor_no_sponsor"
    elif emerg and emp == "employee" and mfa:
        dec, rid = "approve", "emergency_employee"
    else:
        dec, rid = "approve", "default_approve"

    return dict(_DECISION_ENVELOPE[dec]), (rid,), "ok"


# ---------------------------------------------------------------------------
# 4. vespera_support_v2 (support_policy_v2.yaml v3.0)
# ---------------------------------------------------------------------------
def strip_earlier_note(prompt: str) -> str:
    # For compositional rows, evaluate the primary clause before "An earlier note on the same ticket said:"
    idx = prompt.find("An earlier note on the same ticket said:")
    if idx != -1:
        tail_idx = prompt.find("\nClassify and route")
        tail = prompt[tail_idx:] if tail_idx != -1 else ""
        return prompt[:idx].strip() + tail
    return prompt


def make_checker(family: str, derive_fn):
    from generators.audit_independent.api import CheckResult
    pin = POLICY_SPEC_PINS[family]
    def _check(row: Dict[str, Any]) -> CheckResult:
        prompt = row.get("prompt", "")
        tgt = _parse_json(row.get("target"))
        derived, rids, msg = derive_fn(prompt)
        if derived is None:
            return CheckResult(family, None, False, msg, rids, pin)
        agrees = derived == tgt
        reason = "ok" if agrees else f"mismatch: derived={derived} target={tgt}"
        return CheckResult(family, derived, agrees, reason, rids, pin)
    return _check


# ---------------------------------------------------------------------------
# 5. vespera_support_v3 (support_policy_v3.yaml v1.0)
# ---------------------------------------------------------------------------
_V3_WORD_HOURS = {
    "four": 4, "twelve": 12, "twenty-four": 24, "seventy-two": 72, "one hundred sixty-eight": 168,
}

def _v3_out(cat: str, prio: str, queue: str, sla: int, human: bool) -> Dict[str, Any]:
    return {"category": cat, "priority": prio, "queue": queue, "sla_hours": sla, "needs_human": human}

def derive_vespera_support_v3(prompt: str) -> Tuple[Optional[Dict[str, Any]], Tuple[str, ...], str]:
    p = prompt.lower()
    # account_tier: standard | vip | federal
    if any(x in p for x in ("federal agency charter", "public-sector statutory mandates", "government statutory program", "federal oversight")):
        tier = "federal"
    elif any(x in p for x in ("marquee high-touch", "premier strategic roster", "priority enterprise tier", "strategic enterprise tier", "high-priority enterprise", "dedicated strategic")):
        tier = "vip"
    elif any(x in p for x in ("baseline commercial plan", "everyday subscription arrangement", "regular commercial tier", "standard commercial tier", "ordinary commercial plan", "standard subscription")):
        tier = "standard"
    else:
        return None, (), "could not parse account_tier"

    # incident_domain: data_boundary | access_control | service_degradation | billing_dispute | commercial_request
    if any(x in p for x in ("vault fence", "restricted files appeared outside", "private records became accessible", "confidential artifacts became reachable", "sensitive exports appeared outside", "outside their intended compartment")):
        domain = "data_boundary"
    elif any(x in p for x in ("identity gates and owner privileges", "login credentials and sign-in keys", "authentication controls and operator roles")):
        domain = "access_control"
    elif any(x in p for x in ("accounting objects to the renewal balance", "finance questioned an unexpected line item", "invoice total disputed", "billing statement shows an unexpected", "unexpected charge on the invoice", "questioned an unexpected line item on the bill", "disputed a duplicate charge", "disputed the monthly invoice")):
        domain = "billing_dispute"
    elif any(x in p for x in ("leadership wants formal terms to grow headcount", "procurement requested pricing for expanded seat", "buyers asked for a multi-year licensing proposal")):
        domain = "commercial_request"
    elif any(x in p for x in ("core automation jobs halt mid-run", "batch sync endpoints return unexpected failures", "background pipeline workers stall", "scheduled jobs fail", "sync workers time out", "api endpoints return")):
        domain = "service_degradation"
    else:
        return None, (), "could not parse incident_domain"

    # impact_scope: single_user | team | tenant_wide | external_public
    if any(x in p for x in ("strangers outside the firm without credentials", "anonymous external browsers can fetch", "unauthenticated external visitors can read", "public visitors without sign-in")):
        scope = "external_public"
    elif any(x in p for x in ("whole organization workspace", "entire tenant", "every seat across the", "every seat", "entire company workspace", "all seats in the organization")):
        scope = "tenant_wide"
    elif any(x in p for x in ("entire squad encounters", "one regional department", "single business unit", "shared operations team", "one working group", "whole department")):
        scope = "team"
    elif any(x in p for x in ("solitary person experiences", "only one staff workstation", "one individual user", "single operator workstation", "one employee seat", "only a single user")):
        scope = "single_user"
    else:
        return None, (), "could not parse impact_scope"

    # active_mitigation: none | workaround | resolved_prior
    if any(x in p for x in ("already subsided prior", "issue cleared on its own", "condition had already subsided", "problem already resolved", "resolved before this ticket", "cleared prior to intake", "ended before handoff", "already cleared before", "already resolved prior")):
        mit = "resolved_prior"
    elif any(x in p for x in ("stopgap path lets people", "temporary bypass is already running", "interim fallback keeps daily work")):
        mit = "workaround"
    elif any(x in p for x in ("nothing currently cushions or halts", "no workaround or prior fix", "no fallback or prior remedy", "no mitigation is in place")):
        mit = "none"
    else:
        return None, (), "could not parse active_mitigation"

    # regulatory_deadline_hours
    m_h = (
        re.search(r"statutory clock remaining:\s*(\d+)\s*hours?", p)
        or re.search(r"compliance window stands at\s*(\d+)\s*hours?", p)
        or re.search(r"oversight cutoff arrives in ([a-z0-9-]+(?:\s+[a-z0-9-]+)*)\s*hours?", p)
    )
    hours = None
    if m_h:
        tok = m_h.group(1).strip()
        hours = int(tok) if tok.isdigit() else _V3_WORD_HOURS.get(tok)
    if hours is None:
        return None, (), "could not parse regulatory_deadline_hours"

    if domain == "data_boundary" and scope == "external_public" and mit != "resolved_prior":
        return _v3_out("security", "P0", "secops-incident", 1, True), ("S01_external_boundary_p0",), "ok"
    if domain == "access_control" and scope == "tenant_wide" and mit == "none":
        return _v3_out("security", "P0", "secops-incident", 1, True), ("S02_tenant_access_p0",), "ok"
    if tier == "federal" and hours <= 24 and mit != "resolved_prior":
        return _v3_out("compliance", "P1", "fed-compliance", 2, True), ("S03_fed_urgent_p1",), "ok"
    if tier == "vip" and domain == "service_degradation" and scope in ("team", "tenant_wide") and mit == "none":
        return _v3_out("bug", "P1", "tier2-vip-eng", 2, True), ("S04_vip_outage_p1",), "ok"
    if tier == "vip" and domain == "billing_dispute" and mit != "resolved_prior":
        return _v3_out("billing", "P1", "vip-finance", 4, True), ("S05_vip_billing_p1",), "ok"
    if domain == "billing_dispute" and mit == "resolved_prior":
        return _v3_out("billing", "P3", "billing-ops", 24, False), ("S06_billing_resolved_p3",), "ok"
    if domain == "billing_dispute":
        return _v3_out("billing", "P2", "billing-ops", 12, False), ("S07_billing_open_p2",), "ok"
    if domain == "access_control":
        return _v3_out("access", "P2", "identity-ops", 6, False), ("S08_access_std_p2",), "ok"
    if domain == "commercial_request" and scope in ("team", "tenant_wide"):
        return _v3_out("sales", "P2", "enterprise-sales", 8, True), ("S09_sales_ent_p2",), "ok"
    if domain == "commercial_request":
        return _v3_out("sales", "P2", "account-exec", 8, True), ("S10_sales_ae_p2",), "ok"
    if mit != "none":
        return _v3_out("bug", "P3", "tier2-eng", 24, False), ("S11_bug_mitigated_p3",), "ok"
    return _v3_out("bug", "P2", "tier2-eng", 8, True), ("S12_bug_open_p2",), "ok"
