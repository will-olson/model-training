"""Oracle phrase-bank lookup with generator access, plus support train-only lookup."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from generators.gold_core.disjoint_other_cores import ACCESS_CORE, INS_CORE
from generators.gold_core.disjoint_refund_cores import REFUND_CORE
from generators.gold_core.migrated_support import SYMPTOMS_BY_SPLIT, TRAIN_HARD_SURFACES
from generators.gold_core.policy_baselines import _target, normalize_wording, train_only_lookup_accuracy
from generators.gold_core.policy_families import solve_access, solve_insurance, solve_refund
from generators.gold_core.support_v2 import solve_composition
from generators.gold_core.support_v3 import V3_CORE, solve_support_v3
from generators.gold_core.migrated_private import _load_spec

NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "eight": 8, "ten": 10,
    "fifteen": 15, "sixteen": 16, "twenty-eight": 28, "twenty-nine": 29,
    "thirty-five": 35, "forty": 40, "fifty": 50, "seventy": 70, "one hundred": 100,
}


def _num_from(text: str, patterns: list[str]) -> int:
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            tok = m.group(1)
            if tok.isdigit():
                return int(tok)
            return NUM.get(tok, 0)
    return 0


def _contains_any(text: str, phrases: list[str]) -> bool:
    return any(normalize_wording(p) in text for p in phrases)


def oracle_refund(prompt: str) -> str:
    text = normalize_wording(prompt)
    scope = text.split("desk finding is different", 1)[1] if "desk finding is different" in text else text
    reason = "changed_mind"
    for split, bank in REFUND_CORE.items():
        for key in ("fraud", "duplicate", "not_received", "defective", "changed_mind"):
            if _contains_any(scope, bank[key]):
                reason = key
    tier = "standard"
    for bank in REFUND_CORE.values():
        if _contains_any(text, bank["vip"]):
            tier = "vip"
    already = any(_contains_any(text, bank["refunded"]) for bank in REFUND_CORE.values())
    fulfilled = any(_contains_any(text, bank["fulfilled"]) for bank in REFUND_CORE.values())
    days = _num_from(text, [r"(?:came|been|landed) ([a-z0-9-]+(?: hundred)?) days", r"(\d+) days"])
    prior = _num_from(text, [r"buyer: ([a-z0-9-]+)", r"recorded: ([a-z0-9-]+)", r"has ([a-z0-9-]+) earlier settlements"])
    m = re.search(r"(\d+\.\d{2})", text)
    amount = int(round(float(m.group(1)) * 100)) if m else 0
    world = {
        "reason": reason,
        "tier": tier,
        "already_refunded": already,
        "fulfilled": fulfilled,
        "days": days,
        "prior_refunds": prior,
        "amount_minor": amount,
        "rendered_facts": [],
    }
    return solve_refund(world, {}).target_json


def oracle_access(prompt: str) -> str:
    text = normalize_wording(prompt)
    def found(key: str) -> bool:
        return any(_contains_any(text, bank[key]) for bank in ACCESS_CORE.values())
    employment = "employee"
    for key in ("employee", "contractor", "vendor"):
        if found(key):
            employment = key
    resource = "internal"
    for key in ("public", "internal", "confidential", "restricted"):
        if found(key):
            resource = key
    world = {
        "employment": employment,
        "resource": resource,
        "terminated": found("terminated"),
        "manager_approved": found("mgr") and not found("no_mgr"),
        "mfa": found("mfa") and not found("no_mfa"),
        "training_complete": found("train_ok") and not found("train_no"),
        "sponsor": found("sponsor") and not found("no_sponsor"),
        "emergency": found("emerg") and not found("no_emerg"),
        "rendered_facts": [],
    }
    return solve_access(world, {}).target_json


def oracle_insurance(prompt: str) -> str:
    text = normalize_wording(prompt)
    def found(key: str) -> bool:
        return any(_contains_any(text, bank[key]) for bank in INS_CORE.values())
    injury = "none"
    for key in ("none", "minor", "severe"):
        if found(key):
            injury = key
    notice = _num_from(text, [r"arrived ([a-z0-9-]+) days", r"reported ([a-z0-9-]+) days", r"loss ([a-z0-9-]+) days"])
    prior = _num_from(text, [r"file: ([a-z0-9-]+)", r"recorded: ([a-z0-9-]+)", r"lists ([a-z0-9-]+) earlier"])
    world = {
        "injury": injury,
        "report_present": found("report") and not found("no_report"),
        "policy_active": not found("inactive"),
        "fraud_signal": found("fraud") and not found("no_fraud"),
        "notice_days": notice,
        "prior_claims": prior,
        "rendered_facts": [],
    }
    return solve_insurance(world, {}).target_json


def _support_phrase_map(splits: list[str], include_hard: bool) -> list[tuple[str, str]]:
    pairs = []
    for split in splits:
        for event, phrases in SYMPTOMS_BY_SPLIT[split].items():
            for phrase in phrases:
                pairs.append((normalize_wording(phrase), event))
    if include_hard:
        for event, phrases in TRAIN_HARD_SURFACES.items():
            for phrase in phrases:
                pairs.append((normalize_wording(phrase), event))
    return pairs


def oracle_support(prompt: str, spec: dict[str, Any], splits: list[str], include_hard: bool) -> str:
    text = normalize_wording(prompt)
    hits = []
    for phrase, event in _support_phrase_map(splits, include_hard):
        if phrase and phrase in text:
            hits.append((text.find(phrase), event, phrase))
    hits.sort()
    if not hits:
        event = "api_error_or_crash"
        secondary = None
    else:
        event = hits[0][1]
        secondary = hits[1][1] if len(hits) > 1 else None
    world = {"event_key": event, "secondary_event": secondary, "account_tag": "", "symptom_phrase": "", "secondary_phrase": "x" if secondary else None}
    # prefix can identify fed/vip when phrase misses
    if "fed-" in text and event not in ("account_takeover", "data_exposure", "fraud_charge"):
        if event != "fed_escalation" and secondary != "fed_escalation":
            pass
    return solve_composition(world, spec).target_json


def oracle_support_v3(prompt: str) -> str:
    text = normalize_wording(prompt)
    def found(key: str) -> bool:
        return any(_contains_any(text, bank[key]) for bank in V3_CORE.values())
    tier = "standard"
    for k in ("standard", "vip", "federal"):
        if found(k):
            tier = k
    domain = "service_degradation"
    for k in ("data_boundary", "access_control", "billing_dispute", "service_degradation", "commercial_request"):
        if found(k):
            domain = k
    scope = "single_user"
    for k in ("single_user", "team", "tenant_wide", "external_public"):
        if found(k):
            scope = k
    mit = "none"
    for k in ("none", "workaround_exists", "resolved_prior"):
        if found(k):
            mit = k
    d_words = {"four": 4, "twelve": 12, "twenty-four": 24, "seventy-two": 72, "one hundred sixty-eight": 168}
    deadline = 72
    m = re.search(r"(?:remaining:|stands at|arrives in)\s+([a-z0-9-]+(?:\s+[a-z0-9-]+){0,3})\s+hours", text)
    if m:
        tok = m.group(1).strip()
        if tok.isdigit():
            deadline = int(tok)
        elif tok in d_words:
            deadline = d_words[tok]
    world = {
        "account_tier": tier,
        "incident_domain": domain,
        "impact_scope": scope,
        "active_mitigation": mit,
        "regulatory_deadline_hours": deadline,
        "rendered_facts": [],
    }
    return solve_support_v3(world, {}).target_json


def score_oracle(family: str, rows: list[dict[str, Any]]) -> float:
    spec, _ = _load_spec("support_policy_v2.yaml")
    ok = 0
    for row in rows:
        if family == "kestrel_refund_adjudication":
            pred = oracle_refund(row["prompt"])
        elif family == "vespera_access_approval":
            pred = oracle_access(row["prompt"])
        elif family == "insurance_claim_triage":
            pred = oracle_insurance(row["prompt"])
        elif family == "vespera_support_v3":
            pred = oracle_support_v3(row["prompt"])
        elif family == "vespera_support_v2":
            pred = oracle_support(row["prompt"], spec, ["train", "selection", "challenge"], True)
        elif family == "vespera_support":
            pred = oracle_support(row["prompt"], spec, ["train", "selection", "challenge"], True)
        else:
            raise KeyError(family)
        if pred == _target(row):
            ok += 1
    return ok / len(rows) if rows else 0.0


def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
