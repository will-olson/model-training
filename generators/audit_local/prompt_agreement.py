"""Independent label agreement: re-derive labels from the rendered prompt plus the spec.

This does not read the generator hidden state. It reads the rendered prompt,
recovers the stated facts from the surface text, applies the versioned spec,
and compares the result with the stored target.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from generators.gold_core.disjoint_other_cores import ACCESS_CORE, INS_CORE
from generators.gold_core.disjoint_refund_cores import REFUND_CORE


ROOT = Path(__file__).resolve().parents[2]
SPEC_DIR = ROOT / "generators" / "rule_specs"

def _load_v3_core():
    """Load V3 surface cores without importing support_v3 (that module imports faker)."""
    import ast
    src = (ROOT / "generators" / "gold_core" / "support_v3.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    ns = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_ten":
            exec(compile(ast.Module([node], type_ignores=[]), "support_v3", "exec"), ns)
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(n in {"MODS", "BASE_V3"} for n in names):
                exec(compile(ast.Module([node], type_ignores=[]), "support_v3", "exec"), ns)
    core = {"train": {}, "selection": {}, "challenge": {}}
    for sp, items in ns["BASE_V3"].items():
        for k, v in items.items():
            core[sp][k] = ns["_ten"](v, ns["MODS"][sp])
    return core

V3_CORE = _load_v3_core()

NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "eight": 8, "ten": 10,
    "twelve": 12, "fifteen": 15, "sixteen": 16, "twenty-four": 24, "twenty-eight": 28,
    "twenty-nine": 29, "thirty-five": 35, "forty": 40, "fifty": 50, "seventy": 70,
    "seventy-two": 72, "one hundred": 100, "one hundred sixty-eight": 168,
}

SPECS = {
    "kestrel_refund_adjudication": "kestrel_refund_policy_v1.yaml",
    "vespera_access_approval": "vespera_access_policy_v1.yaml",
    "insurance_claim_triage": "insurance_triage_policy_v1.yaml",
    "vespera_support_v3": "support_policy_v3.yaml",
}


def _norm(text: str) -> str:
    p = text.lower()
    p = re.sub(r"[^a-z0-9.\s-]", " ", p)
    for phrase, n in sorted(NUM.items(), key=lambda kv: -len(kv[0])):
        p = re.sub(r"\b" + re.escape(phrase) + r"\b", str(n), p)
    return re.sub(r"\s+", " ", p).strip()


def _has_phrase(text: str, phrase: str) -> bool:
    return _norm(phrase) in text


def _any_core(text: str, banks: dict[str, dict[str, list[str]]], key: str) -> bool:
    for bank in banks.values():
        for phrase in bank.get(key, []):
            if _has_phrase(text, phrase):
                return True
    return False


def _load_spec(family: str) -> dict[str, Any]:
    return yaml.safe_load((SPEC_DIR / SPECS[family]).read_text(encoding="utf-8"))


def _map_decision(spec: dict[str, Any], decision: str) -> dict[str, Any]:
    mapping = spec.get("output_mapping") or {}
    if decision not in mapping:
        raise KeyError(f"decision {decision} missing from output_mapping")
    out = dict(mapping[decision])
    out["needs_human"] = bool(out["needs_human"])
    out["sla_hours"] = int(out["sla_hours"])
    return out


def _canon(obj: Any) -> str:
    if isinstance(obj, str):
        obj = json.loads(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _first_int(text: str, patterns: list[str]) -> int | None:
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            tok = m.group(1)
            if tok.isdigit():
                return int(tok)
            return NUM.get(tok)
    return None


def derive_refund(prompt: str, spec: dict[str, Any]) -> dict[str, Any] | None:
    text = _norm(prompt)
    scope = text
    if "desk finding is different" in text:
        scope = text.split("desk finding is different", 1)[1]
    reason = None
    for key in ("fraud", "duplicate", "not_received", "defective", "changed_mind"):
        if _any_core(scope, REFUND_CORE, key):
            reason = key
            break
    if reason is None:
        return None
    tier = "vip" if _any_core(text, REFUND_CORE, "vip") else "standard"
    already = _any_core(text, REFUND_CORE, "refunded")
    fulfilled = _any_core(text, REFUND_CORE, "fulfilled")
    days = _first_int(text, [r"(?:came|been|landed) (\d+) days", r"(\d+) days"])
    prior = _first_int(text, [
        r"earlier paybacks on this buyer\s+(\d+)",
        r"previous paybacks recorded\s+(\d+)",
        r"buyer has (\d+) earlier settlements",
        r"has (\d+) earlier settlements",
    ])
    m = re.search(r"(\d+\.\d{2})", text)
    amount = int(round(float(m.group(1)) * 100)) if m else 0
    if days is None or prior is None:
        return None
    vip = tier == "vip"
    if already:
        decision = "deny"
    elif reason == "fraud":
        decision = "investigate"
    elif reason == "duplicate":
        if prior >= 2:
            decision = "manual_review"
        elif days <= (60 if vip else 45):
            decision = "approve"
        else:
            decision = "deny"
    elif reason == "not_received":
        if fulfilled:
            decision = "deny"
        elif days <= 30:
            decision = "approve"
        else:
            decision = "manual_review"
    elif reason == "defective":
        decision = "approve" if days <= (90 if vip else 60) else "deny"
    else:
        limit = 30 if vip else 14
        if days <= limit and prior == 0:
            decision = "approve"
        elif days <= limit and prior >= 1:
            decision = "manual_review"
        else:
            decision = "deny"
    if decision == "approve" and amount >= 250000:
        decision = "manual_review"
    return _map_decision(spec, decision)


def derive_access(prompt: str, spec: dict[str, Any]) -> dict[str, Any] | None:
    text = _norm(prompt)
    employment = None
    for key in ("contractor", "vendor", "employee"):
        if _any_core(text, ACCESS_CORE, key):
            employment = key
            break
    resource = None
    for key in ("restricted", "confidential", "public", "internal"):
        if _any_core(text, ACCESS_CORE, key):
            resource = key
            break
    if employment is None or resource is None:
        return None
    terminated = _any_core(text, ACCESS_CORE, "terminated")
    manager = _any_core(text, ACCESS_CORE, "mgr") and not _any_core(text, ACCESS_CORE, "no_mgr")
    mfa = _any_core(text, ACCESS_CORE, "mfa") and not _any_core(text, ACCESS_CORE, "no_mfa")
    training = _any_core(text, ACCESS_CORE, "train_ok") and not _any_core(text, ACCESS_CORE, "train_no")
    sponsor = _any_core(text, ACCESS_CORE, "sponsor") and not _any_core(text, ACCESS_CORE, "no_sponsor")
    emergency = _any_core(text, ACCESS_CORE, "emerg") and not _any_core(text, ACCESS_CORE, "no_emerg")
    sensitive = resource in ("confidential", "restricted")
    if terminated:
        decision = "deny"
    elif resource == "restricted" and employment != "employee":
        decision = "deny"
    elif resource == "restricted" and not mfa:
        decision = "request_info"
    elif sensitive and not manager:
        decision = "request_info"
    elif sensitive and not training:
        decision = "request_info"
    elif employment == "contractor" and resource == "confidential" and not sponsor:
        decision = "deny"
    elif emergency and employment == "employee" and mfa:
        decision = "approve"
    else:
        decision = "approve"
    return _map_decision(spec, decision)


def derive_insurance(prompt: str, spec: dict[str, Any]) -> dict[str, Any] | None:
    text = _norm(prompt)
    injury = None
    for key in ("severe", "minor", "none"):
        if _any_core(text, INS_CORE, key):
            injury = key
            break
    if injury is None:
        return None
    report = _any_core(text, INS_CORE, "report") and not _any_core(text, INS_CORE, "no_report")
    active = not _any_core(text, INS_CORE, "inactive")
    fraud = _any_core(text, INS_CORE, "fraud") and not _any_core(text, INS_CORE, "no_fraud")
    notice = _first_int(text, [r"arrived (\d+) days", r"reported (\d+) days", r"loss (\d+) days", r"(\d+) days"])
    prior = _first_int(text, [
        r"prior claims on file\s+(\d+)",
        r"earlier claims recorded\s+(\d+)",
        r"file lists (\d+) earlier",
        r"lists (\d+) earlier",
    ])
    if notice is None or prior is None:
        return None
    if not active:
        decision = "deny"
    elif fraud and prior >= 2:
        decision = "investigate"
    elif injury == "severe" and not report:
        decision = "human_review"
    elif notice > 30 and injury != "severe":
        decision = "deny"
    elif injury in ("none", "minor") and report and not fraud and notice <= 30:
        decision = "fast_track"
    else:
        decision = "human_review"
    return _map_decision(spec, decision)


V3_TARGETS = {
    "sec_p0": {"category": "security", "priority": "P0", "queue": "secops-incident", "sla_hours": 1, "needs_human": True},
    "fed_p1": {"category": "compliance", "priority": "P1", "queue": "fed-compliance", "sla_hours": 2, "needs_human": True},
    "vip_bug_p1": {"category": "bug", "priority": "P1", "queue": "tier2-vip-eng", "sla_hours": 2, "needs_human": True},
    "vip_bill_p1": {"category": "billing", "priority": "P1", "queue": "vip-finance", "sla_hours": 4, "needs_human": True},
    "bill_p3": {"category": "billing", "priority": "P3", "queue": "billing-ops", "sla_hours": 24, "needs_human": False},
    "bill_p2": {"category": "billing", "priority": "P2", "queue": "billing-ops", "sla_hours": 12, "needs_human": False},
    "access_p2": {"category": "access", "priority": "P2", "queue": "identity-ops", "sla_hours": 6, "needs_human": False},
    "sales_ent_p2": {"category": "sales", "priority": "P2", "queue": "enterprise-sales", "sla_hours": 8, "needs_human": True},
    "sales_ae_p2": {"category": "sales", "priority": "P2", "queue": "account-exec", "sla_hours": 8, "needs_human": True},
    "bug_p3": {"category": "bug", "priority": "P3", "queue": "tier2-eng", "sla_hours": 24, "needs_human": False},
    "bug_p2": {"category": "bug", "priority": "P2", "queue": "tier2-eng", "sla_hours": 8, "needs_human": True},
}


def derive_support_v3(prompt: str, spec: dict[str, Any]) -> dict[str, Any] | None:
    text = _norm(prompt)
    def found(key: str) -> bool:
        return _any_core(text, V3_CORE, key)
    tier = next((k for k in ("federal", "vip", "standard") if found(k)), None)
    domain = next((k for k in ("data_boundary", "access_control", "billing_dispute", "commercial_request", "service_degradation") if found(k)), None)
    scope = next((k for k in ("external_public", "tenant_wide", "team", "single_user") if found(k)), None)
    mit = next((k for k in ("resolved_prior", "workaround_exists", "none") if found(k)), None)
    deadline = _first_int(text, [r"(?:remaining|stands at|arrives in)\s+(\d+)\s+hours", r"(\d+)\s+hours"])
    if None in (tier, domain, scope, mit) or deadline is None:
        return None
    if domain == "data_boundary" and scope == "external_public" and mit != "resolved_prior":
        key = "sec_p0"
    elif domain == "access_control" and scope == "tenant_wide" and mit == "none":
        key = "sec_p0"
    elif tier == "federal" and deadline <= 24 and mit != "resolved_prior":
        key = "fed_p1"
    elif tier == "vip" and domain == "service_degradation" and scope in ("team", "tenant_wide") and mit == "none":
        key = "vip_bug_p1"
    elif tier == "vip" and domain == "billing_dispute" and mit != "resolved_prior":
        key = "vip_bill_p1"
    elif domain == "billing_dispute" and mit == "resolved_prior":
        key = "bill_p3"
    elif domain == "billing_dispute":
        key = "bill_p2"
    elif domain == "access_control":
        key = "access_p2"
    elif domain == "commercial_request" and scope in ("team", "tenant_wide"):
        key = "sales_ent_p2"
    elif domain == "commercial_request":
        key = "sales_ae_p2"
    elif mit != "none":
        key = "bug_p3"
    else:
        key = "bug_p2"
    return dict(V3_TARGETS[key])


DERIVERS = {
    "kestrel_refund_adjudication": derive_refund,
    "vespera_access_approval": derive_access,
    "insurance_claim_triage": derive_insurance,
    "vespera_support_v3": derive_support_v3,
}


def prompt_agreement(family: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    spec = _load_spec(family)
    derive = DERIVERS[family]
    ok = 0
    unparsed = 0
    failures = []
    for row in rows:
        pred = derive(row["prompt"], spec)
        if pred is None:
            unparsed += 1
            if len(failures) < 3:
                failures.append({"id": row.get("id"), "reason": "unparsed"})
            continue
        if _canon(pred) == _canon(row["target"]):
            ok += 1
        elif len(failures) < 3:
            failures.append({"id": row.get("id"), "pred": pred, "target": row["target"]})
    n = len(rows)
    return {
        "source": "rendered_prompt_plus_spec",
        "agreement": round(ok / n, 4) if n else 0.0,
        "ok": ok,
        "n": n,
        "unparsed": unparsed,
        "failures": failures,
    }


def audit_family(family: str, fdir: Path) -> dict[str, Any]:
    def load(name: str) -> list[dict[str, Any]]:
        p = fdir / name
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    te = load("train_eval.jsonl")
    return {
        "family": family,
        "train_eval": prompt_agreement(family, te),
        "challenge": prompt_agreement(family, load("challenge.jsonl")),
        "anchors": prompt_agreement(family, load("gold_anchor_60.jsonl")),
    }
